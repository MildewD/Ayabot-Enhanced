/* Ayabot-Enhanced WebUI v2 · B站账号页（归属：res-dev）
 *
 * 接口：
 *   列表      GET    /api/bili_accounts                 → {accounts:[{uid,nickname,has_credential,linked_rooms:[{room_id,bot_name|room_name}]}]}
 *   扫码新增  POST   /api/bili_login/start              → {ok,session_id,qr_image,qr_url}
 *             GET    /api/bili_login/status?session_id= → {state:waiting|scanned|done|timeout|expired|error}
 *             POST   /api/bili_login/save               {session_id} → {ok,message|error}
 *   改昵称    POST   /api/bili_accounts/{uid}/nickname  {nickname} → {ok,nickname}
 *   凭证校验  POST   /api/bili_accounts/{uid}/verify    → {valid,error?}
 *   删除      DELETE /api/bili_accounts/{uid}           → {ok}（后端会解除所有房间关联）
 *
 * 破坏性操作只有「删除账号」，一律走二次确认，并写清会解除哪些房间的关联。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var POLL_MS = 2000; // 状态轮询间隔
  /* 扫码流程有两套接口，都能扫码，但落盘位置不同：
   *   account（主用）: POST /api/bili_accounts → GET /api/bili_accounts/status → POST /api/bili_accounts/save
   *                    凭据写进 accounts/<uid>/credential.json，登录后账号会出现在本页列表里。
   *   login（兜底）  : POST /api/bili_login/start → GET /api/bili_login/status → POST /api/bili_login/save
   *                    凭据写进 data/credential.json，是历史接口，仅在主接口不可用时兜一下。
   * 二维码硬超时：account 60 秒、login 沿用 B站 的 180 秒，倒计时按实际那套走。 */
  var FLOWS = {
    account: { start: '/api/bili_accounts', status: '/api/bili_accounts/status', save: '/api/bili_accounts/save', ttl: 60 },
    login: { start: '/api/bili_login/start', status: '/api/bili_login/status', save: '/api/bili_login/save', ttl: 180 }
  };

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;
    var drawer = null;

    var root = null;
    var accounts = [];
    var phase = 'loading';   // loading | ready | error
    var listErr = '';
    var verifyMap = {};      // uid → {state:'ok'|'bad'|'busy', text}
    var batch = null;        // 一键检测进度 {done, total}
    var poll = { on: false, session: '', left: 0, state: '', timer: 0 };

    /** 头像文字：中文取前 2 字（「夜航的备用号」→ 夜航），英文/数字取前 2 位 */
    function av(name) {
      var s = String(name || '').trim().replace(/^UID[:：]/i, '');
      if (!s) return '?';
      if (/^\d+$/.test(s)) return s.slice(-2);
      return /[\u4e00-\u9fa5]/.test(s) ? s.slice(0, 2) : s.slice(0, 2).toUpperCase();
    }

    /* ── 数据 ─────────────────────────────────────────────────── */
    function load() {
      phase = 'loading';
      listErr = '';
      render();
      return api.get('/api/bili_accounts').then(function (res) {
        accounts = (res && res.accounts) || [];
        phase = 'ready';
        render();
      }, function (e) {
        phase = 'error';
        listErr = errText(e);
        render();
      });
    }

    function errText(e) {
      if (!e) return '未知错误';
      return e.message || String(e);
    }

    /** ui.confirm 的 body 只吃字符串，这里要放 DOM（房间清单），所以用 dialog 自己拼危险确认 */
    function dangerConfirm(title, bodyNode, okText) {
      return ui.dialog({
        title: title,
        body: bodyNode,
        actions: [
          { text: '取消', value: false },
          { text: okText, value: true, danger: true }
        ]
      }).then(function (v) { return v === true; });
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
      return h('div', { class: 'res-head' }, [
        h('div', {}, [
          h('h2', { text: 'B站账号' }),
          h('p', { class: 'res-sub', text: '机器人登录 B 站所用的凭据。一个账号可以同时被多个房间使用，删除前请确认没有房间还在用它。' })
        ]),
        h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', onclick: function () { load(); ui.toast('已刷新账号列表'); } }, [ui.svg('refresh', 15), '刷新']),
          h('button', {
            class: 'btn',
            disabled: !!(batch && batch.running) || phase !== 'ready' || !accounts.length,
            onclick: verifyAll
          }, [ui.svg('shield', 15), batch && batch.running ? ('验证中 ' + batch.done + '/' + batch.total) : '一键检测所有账号']),
          h('button', { class: 'btn primary', onclick: scanFlow }, [ui.svg('plus', 15), '扫码添加账号'])
        ])
      ]);
    }

    function stats() {
      var withCred = accounts.filter(function (a) { return a.has_credential; }).length;
      var rooms = {};
      accounts.forEach(function (a) {
        (a.linked_rooms || []).forEach(function (r) { rooms[String(r.room_id)] = 1; });
      });
      var used = Object.keys(rooms).length;
      var idle = accounts.filter(function (a) { return !(a.linked_rooms || []).length; }).length;
      return h('div', { class: 'grid g-4 res-stats' }, [
        stat('账号总数', ui.fmt.num(accounts.length), accounts.length ? '已保存在本机' : '还没有账号'),
        stat('凭证可用', ui.fmt.num(withCred), withCred === accounts.length ? '全部可用' : (accounts.length - withCred) + ' 个缺少凭证文件', withCred === accounts.length ? '' : 'warn'),
        stat('已关联房间', ui.fmt.num(used), used ? '被这些房间使用中' : '暂无房间使用'),
        stat('空闲账号', ui.fmt.num(idle), idle ? '未关联任何房间' : '没有空闲账号')
      ]);
    }

    function stat(label, value, note, kind) {
      return h('div', { class: 'stat' }, [
        h('span', { text: label }),
        h('b', { class: 'num', text: value }),
        h('i', { class: kind === 'warn' ? 'down' : '', text: note || '' })
      ]);
    }

    function listCard() {
      var card = h('div', { class: 'card' });
      card.appendChild(h('header', {}, [
        h('h3', { text: '账号列表' }),
        h('div', { class: 'sp' }, h('span', { class: 'muted', text: phase === 'ready' ? accounts.length + ' 个账号' : '' }))
      ]));
      if (batch && (batch.running || batch.total)) card.appendChild(batchStrip());
      var body;
      if (phase === 'loading') body = ui.skeleton(4);
      else if (phase === 'error') body = errState();
      else if (!accounts.length) body = emptyState();
      else body = h('div', { class: 'tblwrap acct-tbl' }, table());
      card.appendChild(body);
      return card;
    }

    /** 一键检测进度条：验证中 n/N + 有效/失效计数 */
    function batchStrip() {
      var b = batch;
      var pct = b.total ? Math.round((b.done / b.total) * 100) : 0;
      return h('div', { class: 'batch-strip' + (b.running ? ' on' : '') }, [
        h('span', { class: 'batch-k', text: b.running ? '验证中 ' + b.done + '/' + b.total : '检测完成 ' + b.total + ' 个' }),
        h('span', { class: 'meter batch-meter' }, h('i', { style: { width: pct + '%' } })),
        h('span', { class: 'batch-v' }, [
          h('span', { class: 'badge ok', text: '有效 ' + b.ok }),
          h('span', { class: 'badge bad', text: '失效 ' + b.bad })
        ])
      ]);
    }

    function errState() {
      return h('div', { class: 'empty' }, [
        h('div', { class: 'empty-ic' }, ui.svg('alert', 22)),
        h('p', { class: 'empty-t', text: '账号列表加载失败' }),
        h('p', { class: 'empty-h', text: listErr }),
        h('div', { class: 'btnrow' }, h('button', { class: 'btn primary', onclick: load }, [ui.svg('refresh', 15), '重试']))
      ]);
    }

    function emptyState() {
      return h('div', { class: 'empty' }, [
        h('div', { class: 'empty-ic' }, ui.svg('user', 22)),
        h('p', { class: 'empty-t', text: '还没有登录过 B站 账号' }),
        h('p', { class: 'empty-h', text: '扫码登录后，机器人才能发言、收发弹幕。登录凭据只保存在本机。' }),
        h('div', { class: 'btnrow' }, h('button', { class: 'btn primary', onclick: scanFlow }, [ui.svg('plus', 15), '扫码添加账号']))
      ]);
    }

    function table() {
      return ui.table([
        { label: '账号', render: nickCell },
        { label: '凭证', render: credCell },
        { label: '已关联房间', render: roomsCell },
        { label: '操作', align: 'right', render: opsCell }
      ], accounts);
    }

    function nickCell(a) {
      return h('div', { class: 'acct' }, [
        h('span', { class: 'acct-av', text: av(a.nickname || a.uid) }),
        h('div', { class: 'acct-txt' }, [
          h('b', { text: a.nickname || '未命名账号' }),
          h('span', { class: 'acct-id num', text: 'UID ' + a.uid }),
          // 窄屏会隐藏「凭证 / 已关联房间」两列，这里把同样的信息折叠进账号单元格
          h('span', { class: 'acct-meta' }, [
            credCell(a),
            h('span', { class: 'acct-meta-rooms', text: roomNames(a) || '未关联房间' })
          ])
        ])
      ]);
    }

    /** 关联房间名，逗号连成一行（窄屏折叠展示用） */
    function roomNames(a) {
      return (a.linked_rooms || []).map(function (r) {
        return String(r.room_name || r.bot_name || r.room_id);
      }).join('、');
    }

    function credCell(a) {
      var v = verifyMap[a.uid];
      var row = h('div', { class: 'cred-cell' });
      if (!a.has_credential) row.appendChild(ui.badge('缺少凭证', 'warn'));
      else if (v && v.state === 'ok') row.appendChild(ui.badge('有效', 'ok'));
      else if (v && v.state === 'bad') row.appendChild(ui.badge('失效', 'bad'));
      else if (v && v.state === 'busy') row.appendChild(ui.badge('检测中…', 'acc'));
      else row.appendChild(ui.badge('未验证', ''));   // 三态：有效 / 失效 / 未验证
      if (v && v.text) row.appendChild(h('span', { class: 'cred-note', text: v.text }));
      return row;
    }

    function roomsCell(a) {
      var rooms = a.linked_rooms || [];
      if (!rooms.length) return h('span', { class: 'dim2', text: '未关联' });
      return h('div', { class: 'chips' }, rooms.map(function (r) {
        var name = r.room_name || r.bot_name || r.room_id;
        return h('span', { class: 'chipmini', title: '房间 ' + r.room_id }, [
          ui.svg('rooms', 12),
          h('span', { text: String(name) })
        ]);
      }));
    }

    function opsCell(a) {
      return h('div', { class: 'btnrow ops-right' }, [
        h('button', { class: 'btn sm', onclick: function () { verify(a); } }, '校验'),
        h('button', { class: 'btn sm', onclick: function () { rename(a); } }, '改昵称'),
        h('button', { class: 'btn sm danger', onclick: function () { remove(a); } }, '删除')
      ]);
    }

    /* ── 单个账号操作 ─────────────────────────────────────────── */
    /** 单账号校验；返回 Promise<bool>（批量检测复用它） */
    function checkOne(a) {
      verifyMap[a.uid] = { state: 'busy', text: '' };
      render();
      return api.post('/api/bili_accounts/' + encodeURIComponent(a.uid) + '/verify').then(function (res) {
        var ok = !!(res && res.valid);
        verifyMap[a.uid] = { state: ok ? 'ok' : 'bad', text: ok ? 'B站 返回有效' : (res && res.error) || '凭证已失效，请重新扫码' };
        render();
        return ok;
      }, function (e) {
        verifyMap[a.uid] = { state: 'bad', text: errText(e) };
        render();
        return false;
      });
    }

    function verify(a) {
      checkOne(a).then(function (ok) {
        ui.toast(ok ? '凭证有效' : '凭证无效：' + (verifyMap[a.uid].text || ''), ok ? 'ok' : 'err');
      });
    }

    /** 一键检测：串行跑完所有账号，按钮上带 n/N 进度（逐个发请求，避免把 B站 接口打风控） */
    function verifyAll() {
      if (batch && batch.running) return;
      var list = accounts.slice();
      batch = { running: true, done: 0, total: list.length, ok: 0, bad: 0 };
      render();
      var i = 0;
      function step() {
        if (i >= list.length) {
          batch.running = false;
          var res = batch;
          render();
          ui.toast('检测完成：' + res.ok + ' 个有效 / ' + res.bad + ' 个失效', res.bad ? 'warn' : 'ok');
          return;
        }
        var a = list[i++];
        batch.done = i - 1;
        render();
        checkOne(a).then(function (ok) {
          if (ok) batch.ok++; else batch.bad++;
          batch.done = i;
          render();
          step();
        });
      }
      step();
    }

    function rename(a) {
      var inp = ui.input({ value: a.nickname || '', maxlength: 40, placeholder: '例如：路牌' });
      ui.dialog({
        title: '修改账号昵称',
        body: h('div', {}, [
          h('div', { class: 'dlgtext' }, h('p', { text: '昵称只用于后台显示，不影响 B站 账号本身。UID ' + a.uid + ' 不变。' })),
          ui.field('显示昵称', inp, '留空无法保存，最长 40 字')
        ]),
        okText: '保存',
        onOpen: function (dlg) { setTimeout(function () { inp.focus(); inp.select(); }, 40); }
      }).then(function (ok) {
        if (!ok) return;
        var name = String(inp.value || '').trim();
        if (!name) { ui.toast('昵称不能为空', 'warn'); return; }
        api.post('/api/bili_accounts/' + encodeURIComponent(a.uid) + '/nickname', { nickname: name }).then(function () {
          ui.toast('昵称已更新为「' + name + '」');
          load();
        }, function (e) { ui.toast('保存失败：' + errText(e), 'err'); });
      });
    }

    function remove(a) {
      var rooms = a.linked_rooms || [];
      var names = rooms.map(function (r) { return (r.room_name || r.bot_name || r.room_id) + '（' + r.room_id + '）'; });
      var body = h('div', { class: 'dlgtext' }, [
        h('p', {}, ['将删除账号 ', h('b', { text: a.nickname || a.uid }), ' （UID ' + a.uid + '）。']),
        rooms.length
          ? h('p', { class: 'danger-note', text: '影响：会解除下列 ' + rooms.length + ' 个房间与该账号的关联，这些房间将因缺少账号而无法正常启动：' })
          : h('p', { class: 'danger-note', text: '影响：该账号当前没有被任何房间关联，删除后仅移除本地凭据文件。' }),
        rooms.length ? h('ul', { class: 'danger-list' }, names.map(function (n) { return h('li', { text: n }); })) : null,
        h('p', { class: 'hint', text: '本地凭据文件会被一并删除，此操作不可撤销。需要恢复时只能重新扫码登录。' })
      ]);
      dangerConfirm('删除 B站 账号（不可撤销）', body, '确认删除').then(function (ok) {
        if (!ok) return;
        api.del('/api/bili_accounts/' + encodeURIComponent(a.uid)).then(function () {
          ui.toast('已删除账号 ' + (a.nickname || a.uid));
          load();
        }, function (e) { ui.toast('删除失败：' + errText(e), 'err'); });
      });
    }

    /* ── 扫码新增（抽屉 + 轮询 + 倒计时） ─────────────────────── */
    function scanFlow() {
      if (drawer) return;
      var state = { session: '', qrImg: '', qrUrl: '', left: FLOWS.login.ttl, ttl: FLOWS.login.ttl, phase: 'starting', msg: '正在向 B站 申请二维码…' };
      var bodyNode = h('div', { class: 'qr-wrap' });
      var timer = 0;

      stopPoll();
      function paint() { ui.clear(bodyNode); paintQr(bodyNode, state); }

      drawer = ui.drawer({
        title: '扫码添加 B站 账号',
        sub: '用手机 B站 App 扫码 → 在手机上确认登录',
        body: bodyNode,
        actions: [{ text: '关闭', onClick: function (close) { close(); } }],
        onClose: function () { cleanup(); }
      });
      paint();

      function cleanup() {
        stopPoll();
        if (timer) { clearInterval(timer); timer = 0; }
        drawer = null;
      }

      function stopPoll() {
        poll.on = false;
        if (poll.timer) { clearTimeout(poll.timer); poll.timer = 0; }
      }

      function countdown() {
        if (timer) clearInterval(timer);
        timer = setInterval(function () {
          if (state.phase === 'done' || state.phase === 'timeout' || state.phase === 'error') return;
          state.left = Math.max(0, state.left - 1);
          if (state.left === 0) { state.phase = 'timeout'; state.msg = '二维码已过期，请重新生成'; stopPoll(); }
          paint();
        }, 1000);
      }

      function start() {
        state.phase = 'starting';
        state.msg = '正在向 B站 申请二维码…';
        paint();
        api.post(FLOWS.account.start, {}).then(function (res) {
          if (!res || !res.session_id) throw new Error((res && res.error) || '未拿到会话');
          return { res: res, flow: FLOWS.account };
        }).catch(function (e) {
          // 主接口不可用时退回 /api/bili_login/*（同一套扫码，凭据落到 data/）。
          // 兜底也失败时，报「主接口的原始原因」——那才是真正该修的地方，
          // 不要用兜底接口的错误把主因盖掉。
          return api.post(FLOWS.login.start).then(function (res) {
            if (!res || !res.session_id) throw new Error((res && res.error) || '未拿到会话');
            return { res: res, flow: FLOWS.login };
          }).catch(function () {
            throw (e instanceof Error ? e : new Error(errText(e)));
          });
        }).then(function (r) {
          state.session = r.res.session_id;
          state.qrImg = r.res.qr_image || '';
          state.qrUrl = r.res.qr_url || '';
          state.ttl = r.flow.ttl;
          state.left = r.flow.ttl;
          state.flow = r.flow;
          state.phase = 'waiting';
          state.msg = '等待手机扫码';
          paint();
          countdown();
          nextPoll(400);
        }).catch(function (e) {
          state.phase = 'error';
          state.msg = '申请二维码失败：' + errText(e);
          paint();
        });
      }

      function nextPoll(delay) {
        if (state.phase === 'done' || state.phase === 'timeout' || state.phase === 'error' || !state.session) return;
        poll.on = true;
        poll.timer = setTimeout(pollOnce, delay === undefined ? POLL_MS : delay);
      }

      function pollOnce() {
        if (!poll.on || !state.session) return;
        var flow = state.flow || FLOWS.login;
        api.get(flow.status, { session_id: state.session }).then(function (res) {
          var st = (res && res.state) || 'waiting';
          if (st === 'waiting') { state.phase = 'waiting'; state.msg = '等待手机扫码'; }
          else if (st === 'scanned') { state.phase = 'scanned'; state.msg = '已扫码，请在手机上确认登录'; }
          else if (st === 'done') { state.phase = 'done'; state.msg = '扫码成功，可以保存凭据了'; }
          else if (st === 'timeout' || st === 'expired') { state.phase = 'timeout'; state.msg = '二维码已过期，请重新生成'; }
          else if (st === 'error') { state.phase = 'error'; state.msg = '查询状态出错：' + ((res && res.message) || '未知错误'); }
          paint();
          if (state.phase === 'waiting' || state.phase === 'scanned') nextPoll();
        }, function (e) {
          state.msg = '状态查询失败，正在重试（' + errText(e) + '）';
          paint();
          nextPoll(3000);
        });
      }

      function save() {
        if (state.phase !== 'done' || !state.session) return;
        state.msg = '正在保存凭据…';
        state.phase = 'saving';
        paint();
        var flow = state.flow || FLOWS.login;
        api.post(flow.save, { session_id: state.session }).then(function (res) {
          if (res && res.ok === false) { throw new Error((res && res.error) || '保存失败'); }
          ui.toast('凭据已保存' + (res && res.nickname ? '：' + res.nickname : ''));
          if (drawer) drawer.close();
          load();
        }, function (e) {
          state.phase = 'error';
          state.msg = '保存失败：' + errText(e);
          paint();
        });
      }

      function paintQr(box, s) {
        box.appendChild(h('div', { class: 'qr-frame' + (s.phase === 'done' ? ' ok' : '') }, [
          s.qrImg
            ? h('img', { class: 'qr-img', src: s.qrImg, alt: 'B站 登录二维码', width: 208, height: 208 })
            : h('div', { class: 'qr-ph' }, s.phase === 'starting' ? ui.spinner('申请中…') : ui.svg('alert', 26)),
          s.phase === 'done' ? h('div', { class: 'qr-done' }, ui.svg('check', 30)) : null
        ]));

        var side = h('div', { class: 'qr-side' });
        side.appendChild(h('div', { class: 'qr-state' }, [
          ui.badge(stateText(s.phase), stateKind(s.phase)),
          h('span', { class: 'qr-msg', text: s.msg })
        ]));
        side.appendChild(h('div', { class: 'qr-count' }, [
          h('span', { class: 'muted', text: '剩余有效时间' }),
          h('b', { class: 'num', text: mmss(s.left) }),
          h('span', { class: 'meter' }, h('i', { style: { width: Math.round((s.left / (s.ttl || 180)) * 100) + '%' } }))
        ]));
        side.appendChild(h('ol', { class: 'qr-steps' }, [
          h('li', { text: '打开手机 B站 App，进入「我的 → 扫一扫」' }),
          h('li', { text: '扫描左侧二维码，在手机上点击确认登录' }),
          h('li', { text: '状态变成「扫码成功」后，点下面的保存凭据' })
        ]));
        if (s.qrUrl) {
          side.appendChild(h('div', { class: 'qr-link' }, [
            h('span', { class: 'qr-link-k', text: '登录链接' }),
            h('code', { class: 'qr-link-v', text: s.qrUrl, title: s.qrUrl })
          ]));
        }
        side.appendChild(h('div', { class: 'btnrow' }, [
          h('button', {
            class: 'btn primary',
            disabled: s.phase !== 'done',
            onclick: save
          }, [ui.svg('check', 15), '保存凭据']),
          h('button', {
            class: 'btn',
            disabled: s.phase === 'starting' || s.phase === 'saving',
            onclick: start
          }, [ui.svg('refresh', 15), s.phase === 'timeout' || s.phase === 'error' ? '重新生成二维码' : '换一张二维码'])
        ]));
        if (s.phase === 'done') {
          side.appendChild(h('p', { class: 'fhint', text: '扫码结果保存在本机，不会上传到任何第三方服务。' }));
        }
        box.appendChild(side);
      }

      function stateText(p) {
        if (p === 'starting') return '申请中';
        if (p === 'waiting') return '等待扫码';
        if (p === 'scanned') return '已扫码待确认';
        if (p === 'done') return '扫码成功';
        if (p === 'saving') return '保存中';
        if (p === 'timeout') return '已过期';
        return '出错';
      }

      function stateKind(p) {
        if (p === 'done') return 'ok';
        if (p === 'scanned' || p === 'saving') return 'acc';
        if (p === 'timeout' || p === 'error') return 'bad';
        return '';
      }

      function mmss(sec) {
        var s = Math.max(0, Math.round(sec));
        var m = Math.floor(s / 60);
        return (m < 10 ? '0' + m : m) + ':' + (s % 60 < 10 ? '0' + (s % 60) : s % 60);
      }

      start();
    }

    return {
      html: '<div class="res-page"></div>',
      mount: function (node) {
        root = node;
        render();
        load();
      },
      unmount: function () { if (drawer) drawer.close(); }
    };
  }

  AYA.registerPage({
    key: 'accounts',
    label: 'B站账号',
    group: '资源',
    icon: 'user',
    order: 61,
    view: view
  });
})();
