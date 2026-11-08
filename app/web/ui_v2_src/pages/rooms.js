/* Ayabot WebUI v2 · 房间机架（归属：rooms-dev）
 *
 * 接口（与 SPEC.md §3 一致）：
 *   列表    GET    /api/rooms
 *   新建    POST   /api/rooms   {anchor_uid,room_display_id,room_name,account_uid,llm_template,bot_template}
 *   启停    POST   /api/rooms/{id}/start · /stop · /restart
 *   删除    DELETE /api/rooms/{id}
 *   改名    POST   /api/rooms/{id}/config   {room_name}
 *   昵称    GET    /api/bilibili/user_info?mid=
 *   账号    GET    /api/bili_accounts
 *   模板    GET    /api/templates
 *
 * 注意：后端 POST /api/rooms 只认 anchor_uid / room_display_id / room_name / port，
 * 因此抽屉里选的账号与模板会在创建成功后补一次 POST /api/rooms/{id}/config 写入，
 * 失败只提示、不回滚房间。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var FILTERS = [
    { key: 'all', label: '全部' },
    { key: 'running', label: '运行中' },
    { key: 'stopped', label: '已停止' },
    { key: 'attention', label: '需处理' }
  ];

  /* 机器人模板里允许回写的顶层键（后端 update_config_from_dict 认识的） */
  var CFG_KEYS = ['cooldown', 'rate_limit', 'features', 'keyword_reply', 'custom_fortunes', 'runtime', 'llm', 'web_ui'];

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;

    var root = null;
    var drawer = null;
    var tiles = [];      // 行内操作的按钮引用（用于禁用）
    var busy = {};       // room_id → 正在执行的操作
    var rooms = [];
    var phase = 'loading';   // loading | ready | error
    var listErr = '';
    var filter = 'all';

    /* ── 小工具 ───────────────────────────────────────────────── */
    function errText(e) { return (e && (e.message || String(e))) || '未知错误'; }

    function goRoom(id) {
      if (ctx && typeof ctx.go === 'function') { ctx.go('room', { id: String(id) }); return; }
      location.hash = '#room/' + encodeURIComponent(String(id));
    }

    function nameOf(r) { return r.room_name || r.bot_name || ('房间 ' + r.room_id); }

    /** 状态徽标的文案与色调（运行中 / 已停止 / 运行中·待登录 / 最近崩溃） */
    function status(r) {
      var running = r.status === 'running';
      if (running && r.auth_status === 'needs_login') {
        return { text: '运行中 · 待登录', cls: 'warn', note: r.auth_reason || 'B站凭证需要重新扫码' };
      }
      if (r.recent_crash) {
        var c = r.crash_info || {};
        return { text: '最近崩溃', cls: 'bad', note: (c.reason || '运行中异常退出') + (c.exit_code !== undefined ? '（退出码 ' + c.exit_code + '）' : '') };
      }
      if (running) return { text: '运行中', cls: 'live', note: r.status_note || '' };
      return { text: '已停止', cls: 'off idle', note: '' };
    }

    function match(r) {
      if (filter === 'running') return r.status === 'running';
      if (filter === 'stopped') return r.status !== 'running';
      if (filter === 'attention') return r.status === 'running' && r.auth_status === 'needs_login' || !!r.recent_crash;
      return true;
    }

    function visible() { return rooms.filter(match); }

    function count(key) {
      var old = filter; filter = key;
      var n = visible().length; filter = old;
      return n;
    }

    /* ── 数据 ─────────────────────────────────────────────────── */
    function load(silent) {
      if (!silent && !rooms.length) { phase = 'loading'; render(); }
      return api.get('/api/rooms').then(function (res) {
        rooms = (res && res.rooms) || [];
        phase = 'ready'; listErr = '';
        render();
      }, function (e) {
        if (!rooms.length) phase = 'error';
        listErr = errText(e);
        render();
      });
    }

    /** 启停重启：restart 会返回 {ok:false} 表示失败 */
    function doAction(r, kind) {
      var label = kind === 'restart' ? '重启' : kind === 'stop' ? '停止' : '启动';
      busy[r.room_id] = label;
      render();
      api.post('/api/rooms/' + encodeURIComponent(r.room_id) + '/' + kind, {}).then(function (res) {
        delete busy[r.room_id];
        if (res && res.ok === false) throw new Error('后端返回失败');
        ui.toast('已' + label + '：' + nameOf(r));
        load(true);
      }, function (e) {
        delete busy[r.room_id];
        render();
        ui.toast(label + '失败：' + errText(e), 'err');
      });
    }

    function doDelete(r) {
      ui.confirm({
        title: '删除房间 · ' + nameOf(r),
        body: '会先停掉机器人，然后连房间目录一起清掉：config.yaml、bot.log、送礼与弹幕统计数据都不再保留。',
        hint: '这一步不可撤销。只想暂停的话请用「停止」。',
        okText: '确认删除',
        danger: true
      }).then(function (ok) {
        if (!ok) return;
        busy[r.room_id] = '删除';
        render();
        api.del('/api/rooms/' + encodeURIComponent(r.room_id)).then(function () {
          delete busy[r.room_id];
          ui.toast('已删除房间：' + nameOf(r));
          load(true);
        }, function (e) {
          delete busy[r.room_id];
          render();
          ui.toast('删除失败：' + errText(e), 'err');
        });
      });
    }

    function doRename(r) {
      var inp = ui.input({ value: r.room_name || '', maxlength: 40, placeholder: '房间显示名' });
      ui.dialog({
        title: '改房间名',
        body: h('div', {}, [
          ui.field('房间名', inp, '只改后台里显示的名字，不影响直播间号与机器人配置。'),
          h('p', { class: 'rm-hint', text: '当前：' + nameOf(r) })
        ]),
        okText: '保存'
      }).then(function (v) {
        if (v !== true) return;
        var nm = String(inp.value || '').trim();
        if (!nm) { ui.toast('房间名不能为空', 'warn'); return; }
        if (nm === (r.room_name || '')) { ui.toast('房间名没有变化'); return; }
        api.post('/api/rooms/' + encodeURIComponent(r.room_id) + '/config', { room_name: nm }).then(function () {
          r.room_name = nm;
          ui.toast('已改名：' + nm);
          load(true);
        }, function (e) { ui.toast('改名失败：' + errText(e), 'err'); });
      });
    }

    function moreMenu(r) {
      var close = null;
      ui.dialog({
        title: '更多操作 · ' + nameOf(r),
        body: h('div', { class: 'rm-menu' }, [
          h('button', { class: 'btn wide', onclick: function () { close(false); goRoom(r.room_id); } }, [ui.svg('gauge', 15), '打开房间控制台']),
          h('button', { class: 'btn wide', onclick: function () { close(false); doRename(r); } }, [ui.svg('sliders', 15), '改房间名']),
          h('button', { class: 'btn wide danger', onclick: function () { close(false); doDelete(r); } }, [ui.svg('x', 15), '删除房间（清掉房间数据）'])
        ]),
        actions: false,
        onOpen: function (dlg, done) { close = done; }
      });
    }

    /* ── 新建房间抽屉 ─────────────────────────────────────────── */
    function openCreate() {
      var uidInp = ui.input({ type: 'number', min: '1', placeholder: '例如 13951554' });
      var nick = h('span', { text: '填好 UID 后离开输入框会自动查昵称' });
      var found = h('div', { class: 'rm-found' }, [ui.svg('user', 14), nick]);
      var ridInp = ui.input({ type: 'number', min: '1', placeholder: '例如 22758799' });
      var nameInp = ui.input({ maxlength: 40, placeholder: '留空则用主播昵称' });
      var acctSel = ui.select([{ value: '', label: '暂不绑定（稍后可在配置里选）' }], '');
      var llmSel = ui.select([{ value: '', label: '不使用模板' }], '');
      var botSel = ui.select([{ value: '', label: '不使用模板' }], '');
      var msg = h('p', { class: 'rm-hint', text: '' });
      var anchorName = '';
      var llmMap = {}, botMap = {};

      var body = h('div', { class: 'rm-form' }, [
        ui.field('主播 UID', uidInp, 'B站用户 UID，创建后不可改'),
        found,
        ui.field('直播间号', ridInp, '房间目录与端口都按它生成，创建后不可改'),
        ui.field('房间名', nameInp, '留空则自动取主播昵称'),
        ui.field('机器人账号', acctSel, '来自「B站账号」页，可以留空'),
        ui.field('AI 模板', llmSel, '决定人设与模型参数，来自「回复模板」页'),
        ui.field('机器人模板', botSel, '决定开关与限流等预设'),
        msg
      ]);

      drawer = ui.drawer({
        title: '新建房间',
        sub: '创建后可以在「房间控制台」继续细调',
        body: body,
        actions: [
          { text: '取消', onClick: function (c) { c(); } },
          { text: '创建房间', primary: true, onClick: function (c) { submit(c); } }
        ]
      });

      function fill(sel, opts) {
        ui.clear(sel);
        opts.forEach(function (o) { sel.appendChild(h('option', { value: o.value, text: o.label })); });
      }

      uidInp.addEventListener('blur', function () {
        var mid = String(uidInp.value || '').trim();
        if (!mid) { found.className = 'rm-found'; nick.textContent = '填好 UID 后离开输入框会自动查昵称'; return; }
        found.className = 'rm-found';
        nick.textContent = '正在查询昵称…';
        api.get('/api/bilibili/user_info', { mid: mid }).then(function (res) {
          if (res && res.code !== undefined && res.code !== 0) throw new Error(res.message || 'B站没有返回这个人');
          var nm = (res && (res.name || res.nickname)) ||
            (res && res.data && res.data.card && res.data.card.name) || '';
          if (!nm) throw new Error('没有取到昵称');
          anchorName = nm;
          found.className = 'rm-found ok';
          nick.textContent = '主播昵称：' + nm;
          if (!nameInp.value) nameInp.placeholder = nm;
        }, function (e) {
          found.className = 'rm-found bad';
          nick.textContent = '查询失败：' + errText(e) + '（不填房间名也行，后端创建时会再试一次）';
        });
      });

      api.get('/api/bili_accounts').then(function (res) {
        var list = (res && res.accounts) || [];
        if (!list.length) return;
        fill(acctSel, [{ value: '', label: '暂不绑定（稍后可在配置里选）' }].concat(list.map(function (a) {
          return { value: String(a.uid), label: (a.nickname || a.uid) + (a.has_credential ? '' : '（缺凭证）') };
        })));
      }, function () { /* 账号列表拿不到就不阻塞建房 */ });

      api.get('/api/templates').then(function (res) {
        var llm = (res && (res.llm_templates || res.llm)) || [];
        var bot = (res && (res.bot_templates || res.bot)) || [];
        if (llm.length) {
          fill(llmSel, [{ value: '', label: '不使用模板' }].concat(llm.map(function (t, i) {
            var v = 'llm-' + i;
            llmMap[v] = t.config || t.data || t;
            return { value: v, label: t.name || ('模板 ' + (i + 1)) };
          })));
        }
        if (bot.length) {
          fill(botSel, [{ value: '', label: '不使用模板' }].concat(bot.map(function (t, i) {
            var v = 'bot-' + i;
            botMap[v] = t.config || t.data || t;
            return { value: v, label: t.name || ('模板 ' + (i + 1)) };
          })));
        }
      }, function () { /* 模板库拿不到也不阻塞 */ });

      /** 账号 / 模板回写：后端建房接口不认这些字段，所以补一次 config */
      function applyExtras(id, payload) {
        var patch = {};
        if (payload.account_uid) patch.account_uid = payload.account_uid;
        if (payload.llm_template && llmMap[payload.llm_template]) patch.llm = llmMap[payload.llm_template];
        var bot = payload.bot_template && botMap[payload.bot_template];
        if (bot) CFG_KEYS.forEach(function (k) { if (bot[k] !== undefined && bot[k] !== null) patch[k] = bot[k]; });
        if (!Object.keys(patch).length) return Promise.resolve('');
        return api.post('/api/rooms/' + encodeURIComponent(id) + '/config', patch).then(function () {
          return '';
        }, function (e) {
          return '账号 / 模板没写进去（' + errText(e) + '），可以到房间控制台再设';
        });
      }

      function submit(close) {
        var anchor = String(uidInp.value || '').trim();
        var rid = String(ridInp.value || '').trim();
        if (!anchor) { msg.textContent = '请填写主播 UID'; uidInp.focus(); return; }
        if (!rid) { msg.textContent = '请填写直播间号'; ridInp.focus(); return; }
        var payload = {
          anchor_uid: Number(anchor) || anchor,
          room_display_id: Number(rid) || rid,
          room_name: String(nameInp.value || '').trim() || anchorName || '',
          account_uid: acctSel.value || '',
          llm_template: llmSel.value || '',
          bot_template: botSel.value || ''
        };
        msg.textContent = '正在创建…';
        api.post('/api/rooms', payload).then(function (res) {
          var newId = String((res && (res.room_id || res.room_display_id)) || rid);
          return applyExtras(newId, payload).then(function (warn) {
            close();
            ui.toast('房间已创建：' + (payload.room_name || newId) + (warn ? '（' + warn + '）' : ''), warn ? 'warn' : 'ok');
            load(true);
          });
        }, function (e) { msg.textContent = '创建失败：' + errText(e); });
      }
    }

    /* ── 渲染 ─────────────────────────────────────────────────── */
    function render() {
      if (!root) return;
      ui.clear(root);
      root.appendChild(head());
      root.appendChild(stats());
      root.appendChild(listCard());
    }

    function head() {
      return h('div', { class: 'rm-head' }, [
        h('div', {}, [
          h('h2', { text: '房间机架' }),
          h('p', { class: 'rm-sub', text: '所有房间的启停与健康状态。点一行进房间控制台；删除会连同房间的配置与统计数据一起清掉。' })
        ]),
        h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', onclick: function () { load(); } }, [ui.svg('refresh', 15), '刷新']),
          h('button', { class: 'btn primary', onclick: openCreate }, [ui.svg('plus', 15), '新建房间'])
        ])
      ]);
    }

    function stat(label, value, note, bad) {
      return h('div', { class: 'stat' }, [
        h('span', { text: label }),
        h('b', { class: 'num', text: value }),
        h('i', { class: bad ? 'down' : '', text: note || '' })
      ]);
    }

    function stats() {
      var running = 0, login = 0, crash = 0, live = 0;
      rooms.forEach(function (r) {
        var hb = r.heartbeat || {};
        if (r.status === 'running') {
          running++;
          if (hb.live_status === 1) live++;
          if (r.auth_status === 'needs_login') login++;
        }
        if (r.recent_crash) crash++;
      });
      return h('div', { class: 'grid g-4 rm-stats' }, [
        stat('房间总数', ui.fmt.num(rooms.length), rooms.length ? '磁盘上已配置' : '还没有房间'),
        stat('运行中', ui.fmt.num(running), running ? (live + ' 个正在直播') : (rooms.length ? '全部已停止' : '—')),
        stat('待登录', ui.fmt.num(login), login ? '需要重新扫码登录' : '凭证状态正常', login > 0),
        stat('最近崩溃', ui.fmt.num(crash), crash ? '15 分钟内有崩溃记录' : '15 分钟内无异常', crash > 0)
      ]);
    }

    function listCard() {
      var card = h('div', { class: 'card' });
      var seg = h('div', { class: 'seg' });
      FILTERS.forEach(function (f) {
        seg.appendChild(h('button', {
          class: filter === f.key ? 'on' : '',
          text: f.label + ' ' + count(f.key),
          onclick: function () { filter = f.key; render(); }
        }));
      });
      card.appendChild(h('header', {}, [
        h('h3', { text: '房间列表' }),
        h('div', { class: 'sp' }, seg)
      ]));

      if (phase === 'loading' && !rooms.length) card.appendChild(ui.skeleton(5));
      else if (phase === 'error' && !rooms.length) card.appendChild(errState());
      else if (!rooms.length) card.appendChild(emptyState());
      else if (!visible().length) card.appendChild(ui.empty('这个筛选下没有房间', '当前筛选：' + filterLabel(), h('button', {
        class: 'btn sm', text: '看全部', onclick: function () { filter = 'all'; render(); }
      })));
      else card.appendChild(h('div', { class: 'tblwrap' }, tbl()));
      return card;
    }

    function filterLabel() {
      for (var i = 0; i < FILTERS.length; i++) if (FILTERS[i].key === filter) return FILTERS[i].label;
      return filter;
    }

    function errState() {
      return h('div', { class: 'empty' }, [
        h('div', { class: 'empty-ic' }, ui.svg('alert', 22)),
        h('p', { class: 'empty-t', text: '房间列表加载失败' }),
        h('p', { class: 'empty-h', text: listErr }),
        h('button', { class: 'btn sm', onclick: function () { load(); } }, [ui.svg('refresh', 14), '重试'])
      ]);
    }

    function emptyState() {
      return ui.empty('还没有房间', '把第一个机器人接进来：填 B站主播 UID 和直播间号就行。',
        h('button', { class: 'btn primary', onclick: openCreate }, [ui.svg('plus', 15), '＋ 新建房间']));
    }

    function tbl() {
      var t = h('table', { class: 'tbl clickable' });
      var tr = h('tr');
      [
        { label: '房间', w: '25%' },
        { label: '状态', w: '16%' },
        { label: '机器人账号', w: '16%' },
        { label: '心跳', w: '12%' },
        { label: '队列', w: '13%' },
        { label: '操作', w: '18%', right: true }
      ].forEach(function (c) {
        tr.appendChild(h('th', { style: c.w ? { width: c.w } : null, class: c.right ? 'ta-r' : '', text: c.label }));
      });
      t.appendChild(h('thead', {}, tr));
      var tb = h('tbody');
      visible().forEach(function (r) { tb.appendChild(row(r)); });
      t.appendChild(tb);
      return t;
    }

    function row(r) {
      var s = status(r);
      var hb = r.heartbeat || {};
      var tr = h('tr', { onclick: function () { goRoom(r.room_id); } });

      tr.appendChild(h('td', {}, h('div', { class: 'rm-room' }, [
        h('b', { text: nameOf(r) }),
        h('span', { text: 'UID ' + (r.anchor_uid || '—') + ' · 端口 ' + (r.port || '—') + ' · ID ' + r.room_id })
      ])));

      var stCell = h('td', {}, h('span', { class: 'state ' + s.cls, text: s.text }));
      if (s.note) stCell.appendChild(h('div', { class: 'rm-hb' }, h('span', { text: s.note })));
      tr.appendChild(stCell);

      tr.appendChild(h('td', {}, h('div', { class: 'rm-acct' }, [
        h('span', { style: { fontFamily: 'var(--sans)', color: 'var(--ink-2)', fontSize: '12.5px' }, text: r.account_nick || (r.account_uid ? '未命名账号' : '未绑定') }),
        r.account_uid ? h('span', { text: String(r.account_uid).slice(0, 6) + '…' + String(r.account_uid).slice(-4) }) : null
      ])));

      var hbCell = h('td', {}, h('div', { class: 'rm-hb' }, [
        h('span', { style: { fontFamily: 'var(--sans)', color: 'var(--ink-2)', fontSize: '12px' }, text: r.status === 'running' && hb.ts ? ui.fmt.ago(r.heartbeat_age) : '—' }),
        hb.live_status === 1 ? ui.badge('直播中', 'ok') : (hb.live_status === 0 ? h('span', { text: '未开播' }) : null)
      ]));
      tr.appendChild(hbCell);

      var queued = Number(hb.queued || 0);
      var maxQ = Number((r.rate_limit && r.rate_limit.max_queue_size) || 50) || 50;
      tr.appendChild(h('td', {}, h('div', { class: 'rm-queue' }, [
        h('span', { class: 'meter' }, h('i', { style: { width: Math.min(100, Math.round(queued / maxQ * 100)) + '%' } })),
        h('b', { class: 'num', style: { fontSize: '11.5px', color: 'var(--ink-2)' }, text: queued + '/' + maxQ })
      ])));

      var acts = h('div', { class: 'rm-acts' });
      if (busy[r.room_id]) {
        acts.appendChild(h('span', { class: 'muted', text: busy[r.room_id] + '中…' }));
      } else {
        function b(label, cls, fn) {
          return h('button', {
            class: 'btn sm ' + (cls || ''), text: label,
            onclick: function (e) { e.stopPropagation(); fn(); }
          });
        }
        if (r.status === 'running') {
          acts.appendChild(b('重启', 'ghost', function () { doAction(r, 'restart'); }));
          acts.appendChild(b('停止', 'ghost', function () { doAction(r, 'stop'); }));
        } else {
          acts.appendChild(b('启动', 'primary', function () { doAction(r, 'start'); }));
        }
        acts.appendChild(b('控制台', '', function () { goRoom(r.room_id); }));
        acts.appendChild(h('button', {
          class: 'icon-btn rm-more', 'aria-label': '更多操作', title: '更多操作',
          onclick: function (e) { e.stopPropagation(); moreMenu(r); }
        }, ui.svg('more', 16)));
      }
      tr.appendChild(h('td', {}, acts));
      return tr;
    }

    return {
      html: '<div class="rm-page"></div>',
      mount: function (node) {
        root = node;
        render();
        load();
      },
      unmount: function () { if (drawer) { drawer.close(); drawer = null; } }
    };
  }

  AYA.registerPage({
    key: 'rooms',
    label: '房间机架',
    group: '监控',
    icon: 'rooms',
    order: 20,
    view: view
  });
})();
