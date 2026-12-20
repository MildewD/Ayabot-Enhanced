/* Ayabot WebUI v2 · 房间控制台（归属：rooms-dev）
 *
 * 路由：go('room', {id})  →  ctx.route.params.id
 * 四个子视图用页内标签切换（不弹窗堆叠）：
 *   ① 送礼排行  GET  /api/rooms/{id}/ranking?rStart&rEnd&rType=all|gift|blindbox
 *              点用户 → GET /api/rooms/{id}/user_dates?uid= · GET /api/rooms/{id}/user_gifts?uid&date&gift_type
 *   ② 礼物导出  GET  /api/rooms/{id}/export_all?date_from&date_to&gift_type&sort&uid
 *   ③ 数据管理  GET  /api/rooms/{id}/api_config · POST .../api_toggle · POST .../api_regenerate
 *              POST /api/rooms/{id}/delete_old {date,type}
 *   ④ 运行日志  GET  /api/rooms/{id}/log?lines=500 · POST .../log/clear · GET .../log/export
 * 房间信息：GET /api/rooms（找当前这间）· GET /api/rooms/{id}/config（唤醒词 / 模型 / 弹幕保留）
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var TABS = [
    { key: 'ranking', label: '送礼排行' },
    { key: 'export', label: '礼物导出' },
    { key: 'data', label: '数据管理' },
    { key: 'log', label: '运行日志' }
  ];
  var LINE_CHOICES = [200, 500, 1000, 2000];
  var LOG_POLL_MS = 4000;

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;
    var route = (ctx && ctx.route) || {};
    var params = route.params || {};
    var roomId = String(params.id || params.room_id || '');
    /* 别的页面可以带 tab 过来（如总览的「看日志」→ go('room',{id,tab:'log'})），
       也可以带 rankmode=guards 直接落在「上舰记录」。 */
    var tab = (function () {
      var want = String(params.tab || params.panel || 'ranking');
      for (var i = 0; i < TABS.length; i++) if (TABS[i].key === want) return want;
      return 'ranking';
    })();
    var rankMode = String(params.rankmode || params.rank_mode || '') === 'guards' ? 'guards' : 'gift';

    var root = null, drawer = null, timer = 0;
    var shell = { phase: 'loading', err: '', rooms: [], room: null, cfg: null };
    var rank = { phase: 'idle', err: '', rows: [], start: '', end: '', type: 'all', mode: rankMode, guards: [], totals: null };
    var exp = { phase: 'idle', err: '', rows: [], start: '', end: '', type: 'all' };
    var expCal = { picked: [], dates: [], loaded: false };
    /* 排行的日期选择与「礼物导出」用同一套内联日历（用户要求两处一致）；
     * 状态与 expCal 对称，dates 同样来自 GET /api/rooms/{id}/all_dates（懒加载）。 */
    var rankCal = { picked: [], dates: [], loaded: false };
    var png = { busy: false, items: [], msg: '', stat: '', key: '', downloaded: false };
    /* 「显示金额」开关（旧版 eShowPrice，默认开）：同时控制页面摘要与 canvas 出图，
     * 出图是独立绘制的，所以必须显式传进 drawSheet，否则会出现「预览藏了、图里还有」。 */
    var expMoney = { on: readMoneyPref() };

    function readMoneyPref() {
      try { return localStorage.getItem('aya_rm_show_money') !== '0'; } catch (e) { return true; }
    }
    function saveMoneyPref(on) {
      try { localStorage.setItem('aya_rm_show_money', on ? '1' : '0'); } catch (e) { /* 隐私模式忽略 */ }
    }
    /* 「选完就出图」的待办标记：'preview' = 只生成并预览、不下载（下载永远由按钮决定）。
     * 日历确定 / 切类型 / 清除日期 都会置位，数据加载完成时消费掉。 */
    var zoomPending = false;
    var data = { phase: 'idle', err: '', cfg: null, busy: '', showKey: false };
    var log = { phase: 'idle', err: '', lines: [], total: 0, auto: false, stick: true, n: 500, busy: false };

    /* ── 小工具 ───────────────────────────────────────────────── */
    function errText(e) { return (e && (e.message || String(e))) || '未知错误'; }
    function url(path) { return '/api/rooms/' + encodeURIComponent(roomId) + path; }
    function title() {
      var r = shell.room;
      return (r && (r.room_name || r.bot_name)) || ('房间 ' + (roomId || '—'));
    }
    function normArr(res, key) {
      if (!res) return [];
      if (Array.isArray(res)) return res;
      if (key && Array.isArray(res[key])) return res[key];
      return [];
    }
    function copyText(text) { return ui.copy ? ui.copy(text, '已复制到剪贴板') : null; }
    function downloadText(name, text, mime) {
      var blob = new Blob(['\ufeff' + text], { type: mime || 'text/plain;charset=utf-8' });
      var a = document.createElement('a');
      var obj = URL.createObjectURL(blob);
      a.href = obj; a.download = name;
      document.body.appendChild(a); a.click(); document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(obj); }, 4000);
    }
    function goRooms() {
      if (ctx && typeof ctx.go === 'function') { ctx.go('rooms'); return; }
      location.hash = '#/rooms';
    }

    /* ── 房间本身 ─────────────────────────────────────────────── */
    function loadRoom() {
      shell.phase = 'loading'; render();
      api.get('/api/rooms').then(function (res) {
        shell.rooms = (res && res.rooms) || [];
        shell.room = findRoom();
        shell.phase = 'ready';
        render();
        loadConfig();
      }, function (e) {
        shell.phase = 'error'; shell.err = errText(e); render();
      });
    }

    function findRoom() {
      for (var i = 0; i < shell.rooms.length; i++) {
        if (String(shell.rooms[i].room_id) === roomId) return shell.rooms[i];
      }
      return null;
    }

    function loadConfig() {
      if (!roomId) return;
      api.get(url('/config')).then(function (cfg) {
        shell.cfg = cfg || null; render();
      }, function () { /* 配置拿不到只是右栏少几行，不打扰用户 */ });
    }

    /* ── ① 送礼排行 / 上舰记录 ────────────────────────────────── */
    function loadRanking() {
      rank.phase = 'loading'; rank.err = ''; render();
      if (rank.mode === 'guards') {
        api.get(url('/guards'), { rStart: rank.start, rEnd: rank.end, limit: 200 }).then(function (res) {
          rank.guards = normArr(res, 'items');
          rank.totals = (res && res.totals) || null;
          rank.phase = 'ready'; render();
        }, function (e) {
          rank.phase = 'error'; rank.err = errText(e); render();
        });
        return;
      }
      api.get(url('/ranking'), { rStart: rank.start, rEnd: rank.end, rType: rank.type }).then(function (res) {
        rank.rows = normArr(res, 'ranking');
        rank.phase = 'ready'; render();
      }, function (e) {
        rank.phase = 'error'; rank.err = errText(e); render();
      });
    }

    function openUser(row) {
      var st = { dates: [], date: '', phase: 'loading', err: '', rows: [] };
      var bodyBox = h('div', { class: 'rm-form' });
      drawer = ui.drawer({ title: '礼物明细 · ' + (row.uname || row.uid), sub: 'UID ' + row.uid, body: bodyBox });

      function paint() {
        ui.clear(bodyBox);
        if (st.phase === 'loading') { bodyBox.appendChild(ui.spinner('正在读取明细…')); return; }
        if (st.phase === 'error') {
          bodyBox.appendChild(ui.empty('明细加载失败', st.err, h('button', { class: 'btn sm', text: '重试', onclick: load })));
          return;
        }
        var sel = ui.select(st.dates.map(function (d) { return { value: d, label: d }; }), st.date);
        sel.addEventListener('change', function () { st.date = sel.value; load(); });
        bodyBox.appendChild(ui.field('日期', sel, '只列出这个用户有记录的日期'));
        if (!st.rows.length) {
          bodyBox.appendChild(ui.empty('这一天没有礼物记录', '换一个日期看看'));
          return;
        }
        var sum = 0, num = 0;
        var rows = st.rows.map(function (g) {
          sum += Number(g.actual_value) || 0;
          num += Number(g.gift_num) || 0;
          return g;
        });
        bodyBox.appendChild(ui.table([
          { key: 'ts', label: '时间', width: '22%', render: function (g) { return h('span', { class: 'num', text: ui.fmt.time(g.ts) }); } },
          { key: 'gift_name', label: '礼物' },
          { key: 'gift_num', label: '数量', align: 'right', render: function (g) { return h('span', { class: 'num', text: '×' + ui.fmt.num(g.gift_num) }); } },
          { key: 'actual_value', label: '价值', align: 'right', render: function (g) { return h('span', { class: 'num', text: ui.fmt.money(g.actual_value) }); } },
          {
            key: 'is_blind_box', label: '类型', render: function (g) {
              return ui.badge(g.is_blind_box ? '盲盒' : '礼物', g.is_blind_box ? 'acc' : '');
            }
          }
        ], rows));
        bodyBox.appendChild(h('p', { class: 'rm-note', text: '共 ' + rows.length + ' 笔 · ' + num + ' 件 · 合计 ' + ui.fmt.money(sum) }));
      }

      function load() {
        st.phase = 'loading'; paint();
        var chain = st.dates.length
          ? Promise.resolve(st.dates)
          : api.get(url('/user_dates'), { uid: row.uid }).then(function (res) { return normArr(res, 'dates'); });
        chain.then(function (dates) {
          st.dates = dates || [];
          if (!st.dates.length) { st.phase = 'ready'; st.rows = []; paint(); return null; }
          if (st.dates.indexOf(st.date) < 0) st.date = rank.end && st.dates.indexOf(rank.end) >= 0 ? rank.end : st.dates[st.dates.length - 1];
          return api.get(url('/user_gifts'), { uid: row.uid, date: st.date, gift_type: rank.type });
        }).then(function (res) {
          if (res === null) return;
          st.rows = normArr(res, 'gifts');
          st.phase = 'ready'; paint();
        }, function (e) {
          st.phase = 'error'; st.err = errText(e); paint();
        });
      }

      paint();
      load();
    }

    function rankingBody() {
      if (rank.phase === 'idle') return ui.skeleton(5);
      if (rank.phase === 'loading') return ui.skeleton(5);
      if (rank.phase === 'error') {
        return ui.empty('排行加载失败', rank.err, h('button', { class: 'btn sm', text: '重试', onclick: loadRanking }));
      }
      if (!rank.rows.length) {
        return ui.empty('这个区间没有送礼记录', '换个日期区间或类型（全部 / 礼物 / 盲盒）再查一次。');
      }
      var sum = 0;
      rank.rows.forEach(function (r) { sum += Number(r.total) || 0; });
      var t = ui.table([
        { key: 'i', label: '#', width: '56px', align: 'center', render: function (r, i) { return h('span', { class: 'rm-rank' + (i < 3 ? ' top' : ''), text: String(i + 1) }); } },
        { key: 'uname', label: '用户', render: function (r) { return userName(r); } },
        { key: 'total', label: '礼物总额', align: 'right', render: function (r) { return h('span', { class: 'num', text: ui.fmt.money(r.total) }); } },
        { key: 'total_profit', label: '净收益', align: 'right', render: function (r) { return h('span', { class: 'num', text: ui.fmt.money(r.total_profit) }); } },
        { key: 'act', label: '明细', align: 'right', render: function (r) { return h('button', { class: 'btn sm ghost', text: '看礼物' }); } }
      ], rank.rows, { rowClass: function () { return 'clickable'; }, onRow: function (r) { openUser(r); } });
      return h('div', {}, [
        h('div', { class: 'tblwrap' }, t),
        h('p', { class: 'rm-note', text: '共 ' + rank.rows.length + ' 位用户 · 礼物总额 ' + ui.fmt.money(sum) + ' · 点任意一行看这人的礼物明细' })
      ]);
    }

    function userName(r) {
      return h('div', { class: 'rm-user' }, [
        h('span', { class: 'rm-ava', text: ui.initials(r.uname) }),
        h('span', { class: 'who' }, [
          h('b', { text: r.uname || '未知用户' }),
          h('span', { text: 'UID ' + r.uid })
        ])
      ]);
    }

    /* ── 上舰记录（大航海） ──────────────────────────────────── */
    var GUARD_NAMES = { 1: '总督', 2: '提督', 3: '舰长' };
    function guardName(g) {
      return g.guard_name || GUARD_NAMES[Number(g.guard_level)] || '大航海';
    }
    function guardKind(g) {
      var lv = Number(g.guard_level);
      if (lv === 1) return 'warn';
      if (lv === 2) return 'acc';
      return '';
    }

    /* 大航海的 value 单位是「电池」，10 电池 = 1 元；财富侧礼物是 total_coin/1000（金瓜子），两边口径不同。
       旧版表格列头写的是「价值(电池)」，v2 换成金额就要 /10，否则大 10 倍。 */
    function guardYuan(v) { return (Number(v) || 0) / 10; }

    function guardBody() {
      if (rank.phase === 'idle') return ui.skeleton(5);
      if (rank.phase === 'loading') return ui.skeleton(5);
      if (rank.phase === 'error') {
        return ui.empty('上舰记录加载失败', rank.err, h('button', { class: 'btn sm', text: '重试', onclick: loadRanking }));
      }
      if (!rank.guards.length) {
        return ui.empty('本区间没有上舰记录', '换个日期区间再查一次；上舰记录来自 B站大航海事件。');
      }
      /* 按开通时间倒序（ts 是事件时间，最贴合「谁刚上舰」） */
      var rows = rank.guards.slice().sort(function (a, b) { return Number(b.ts) - Number(a.ts); });
      var t = ui.table([
        { key: 'uname', label: '用户', render: function (g) { return userName(g); } },
        {
          key: 'guard_level', label: '大航海', width: '110px',
          render: function (g) { return ui.badge(guardName(g), guardKind(g)); }
        },
        {
          key: 'months', label: '开通月数', align: 'right', width: '110px',
          render: function (g) { return h('span', { class: 'num', text: '×' + ui.fmt.num(g.months || 1) + ' 月' }); }
        },
        {
          key: 'value', label: '金额', align: 'right', width: '110px',
          render: function (g) { return h('span', { class: 'num', text: g.value ? ui.fmt.money(guardYuan(g.value)) : '—' }); }
        },
        {
          key: 'ts', label: '开通时间', align: 'right', width: '160px',
          render: function (g) { return h('span', { class: 'num', text: ui.fmt.date(g.ts) + ' ' + ui.fmt.time(g.ts) }); }
        }
      ], rows);
      return h('div', {}, [
        h('div', { class: 'tblwrap' }, t),
        h('p', { class: 'rm-note', text: guardSummary(rows) })
      ]);
    }

    function guardSummary(rows) {
      var t = rank.totals || {};
      var value = Number(t.value) || 0;
      if (!value) rows.forEach(function (g) { value += Number(g.value) || 0; });
      var parts = ['共 ' + rows.length + ' 条上舰记录'];
      var c = Number(t.captain) || 0, m = Number(t.commander) || 0, g2 = Number(t.governor) || 0;
      if (c || m || g2) parts.push('舰长 ' + c + ' · 提督 ' + m + ' · 总督 ' + g2);
      parts.push('合计 ' + ui.fmt.money(guardYuan(value)));
      return parts.join(' · ');
    }

    /* ── ② 礼物导出 ───────────────────────────────────────────── */
    /* PNG 成品图：纯 <canvas> 2D 手绘，零依赖、无 CDN（旧版用 modern-screenshot，SPEC §1 禁止）。
     * 头像 / 礼物图标统一走同源 /api/proxy_image?url=，onerror 与超时都退回手绘占位；
     * drawImage 一律 try/catch —— 否则一旦画布被跨域图污染，toBlob 会抛 SecurityError。 */
    function loadExport() {
      exp.phase = 'loading'; exp.err = ''; render();
      api.get(url('/export_all'), { date_from: exp.start, date_to: exp.end, gift_type: exp.type, sort: 'ts' }).then(function (res) {
        exp.rows = normArr(res, 'gifts');
        exp.phase = 'ready'; render();
        /* 用户点「确定」/ 切类型后：数据到位就**生成并预览**，但不下载任何文件 —— 下载只由按钮触发。 */
        if (zoomPending) {
          zoomPending = false;
          if (!exp.rows.length) {
            ui.toast('这个区间没有可导出的礼物记录，换个日期或类型再试', 'warn');
          } else {
            exportPng({ download: false });
          }
        }
      }, function (e) {
        zoomPending = false;
        exp.phase = 'error'; exp.err = errText(e); render();
      });
    }

    function csvOf(rows) {
      function cell(v) { return '"' + String(v === undefined || v === null ? '' : v).replace(/"/g, '""') + '"'; }
      var head = ['时间', 'UID', '用户', '礼物', '数量', '价值(元)', '类型'];
      var out = [head.map(cell).join(',')];
      rows.forEach(function (g) {
        out.push([
          ui.fmt.date(g.ts) + ' ' + ui.fmt.time(g.ts), g.uid, g.uname, g.gift_name,
          g.gift_num, g.actual_value, g.is_blind_box ? '盲盒' : '礼物'
        ].map(cell).join(','));
      });
      return out.join('\r\n');
    }

    /* 导出结果区：这里只放「导出」相关的东西。
     * 礼物明细表故意不放 —— 想看礼物去「送礼排行」，导出页只负责出文件。
     * 出图与下载是分开的：确定/切类型 = 生成并预览（不落盘）；下载只由「导出 PNG 图」按钮触发。 */
    function exportBody() {
      if (exp.phase === 'idle') {
        return h('div', { class: 'rm-pad' }, h('p', { class: 'rm-hint', text:
          '先在日历里选日期并点「确定」，图片会显示在这里；点「导出 PNG 图」可保存到本地。' }));
      }
      if (exp.phase === 'loading') return ui.skeleton(5);
      if (exp.phase === 'error') {
        return ui.empty('导出数据加载失败', exp.err, h('button', { class: 'btn sm', text: '重试', onclick: loadExport }));
      }
      if (!exp.rows.length) {
        return h('div', { class: 'rm-pad' }, ui.empty('这个区间没有可导出的礼物记录',
          '换个日期区间，或换个类型（全部 / 礼物 / 盲盒）再点「确定」。'));
      }
      var sum = 0, num = 0, users = {};
      exp.rows.forEach(function (g) {
        sum += Number(g.actual_value) || 0;
        num += Number(g.gift_num) || 0;
        users[String(g.uid)] = 1;
      });
      return h('div', {}, [
        h('div', { class: 'rm-pad', style: { paddingBottom: '0' } }, h('div', { class: 'rm-bar' }, [
          h('span', { class: 'rm-hint', text: '可导出：' + exp.rows.length + ' 条记录 · ' +
            Object.keys(users).length + ' 位用户 · ' + num + ' 件' +
            (expMoney.on ? ' · 礼物总额 ' + ui.fmt.money(sum) : ' · 金额已隐藏') +
            '（明细请看「送礼排行」）' }),
          h('span', { class: 'grow' }),
          h('button', {
            class: 'btn primary', disabled: png.busy, onclick: onExportClick
          }, [ui.svg('gift', 15), png.busy ? '正在生成…' : '导出 PNG 图'])
        ])),
        pngPreview()
      ]);
    }

    /* ── ③ 数据管理 ───────────────────────────────────────────── */
    function loadApi() {
      data.phase = 'loading'; data.err = ''; render();
      api.get(url('/api_config')).then(function (res) {
        data.cfg = res || {};
        data.phase = 'ready'; render();
      }, function (e) {
        data.phase = 'error'; data.err = errText(e); render();
      });
    }

    function toggleApi() {
      var on = !!(data.cfg && (data.cfg.api_enabled !== undefined ? data.cfg.api_enabled : data.cfg.enabled));
      var act = on ? '关闭' : '开启';
      ui.confirm({
        title: act + '外部 API',
        body: on ? '关闭后，外部程序带密钥也调不通这个房间的数据接口。密钥会保留，重新开启即可继续用。'
          : '开启后会生成（或沿用）一个访问密钥，外部程序凭它读取这个房间的统计接口。',
        okText: '确认' + act
      }).then(function (ok) {
        if (!ok) return;
        data.busy = 'toggle'; render();
        api.post(url('/api_toggle'), {}).then(function (res) {
          data.busy = '';
          ui.toast((res && res.message) || ('已' + act + ' API'));
          loadApi();
        }, function (e) { data.busy = ''; render(); ui.toast(act + '失败：' + errText(e), 'err'); });
      });
    }

    function regenApi() {
      ui.confirm({
        title: '重新生成 API 密钥',
        body: '旧密钥会立刻失效，已经在用它的外部程序需要换成新密钥。',
        okText: '重新生成',
        danger: true
      }).then(function (ok) {
        if (!ok) return;
        data.busy = 'regen'; render();
        api.post(url('/api_regenerate'), {}).then(function () {
          data.busy = '';
          ui.toast('密钥已重新生成');
          loadApi();
        }, function (e) { data.busy = ''; render(); ui.toast('生成失败：' + errText(e), 'err'); });
      });
    }

    function apiEnabled() {
      return !!(data.cfg && (data.cfg.api_enabled !== undefined ? data.cfg.api_enabled : data.cfg.enabled));
    }
    function apiKey() {
      if (!data.cfg) return '';
      return data.cfg.full_key || data.cfg.api_token || data.cfg.key || '';
    }
    function apiUrlText() {
      var c = data.cfg || {};
      return c.api_url || (location.origin + '/api/external/user_stats?room_id=' + roomId);
    }

    function keyRow(label, value) {
      return h('div', { class: 'rm-key', style: { marginBottom: '8px' } }, [
        h('span', { class: 'lbl', style: { flex: 'none' }, text: label }),
        h('code', { title: value, text: value || '—' }),
        h('button', {
          class: 'icon-btn', title: '复制', 'aria-label': '复制',
          onclick: function () { copyText(value || ''); }
        }, ui.svg('key', 15))
      ]);
    }

    function apiCard() {
      var card = h('div', { class: 'card' });
      card.appendChild(h('div', { class: 'rm-cardhead' }, [
        h('h3', { text: '外部 API' }),
        h('div', { class: 'sp' }, [
          ui.badge(data.phase === 'ready' ? (apiEnabled() ? '已开启' : '未开启') : '读取中…', apiEnabled() ? 'ok' : ''),
          h('button', { class: 'btn sm', onclick: loadApi }, [ui.svg('refresh', 14), '刷新'])
        ])
      ]));
      var body = h('div', { class: 'rm-pad' });
      if (data.phase === 'loading') { body.appendChild(ui.spinner('正在读取接口配置…')); }
      else if (data.phase === 'error') { body.appendChild(ui.empty('接口配置读取失败', data.err, h('button', { class: 'btn sm', text: '重试', onclick: loadApi }))); }
      else {
        var key = apiKey();
        var shown = data.showKey || !key ? (key || '（还没有密钥，开启 API 时会自动生成）') : (key.slice(0, 6) + '••••••••' + key.slice(-4));
        body.appendChild(keyRow('接口地址', apiUrlText()));
        body.appendChild(h('div', { class: 'rm-key', style: { marginBottom: '10px' } }, [
          h('span', { class: 'lbl', style: { flex: 'none' }, text: '访问密钥' }),
          h('code', { title: key, text: shown }),
          h('button', {
            class: 'icon-btn', title: data.showKey ? '隐藏' : '显示', 'aria-label': '显示密钥',
            onclick: function () { data.showKey = !data.showKey; render(); }
          }, ui.svg(data.showKey ? 'x' : 'search', 15)),
          h('button', {
            class: 'icon-btn', title: '复制', 'aria-label': '复制密钥',
            onclick: function () { copyText(key || ''); }
          }, ui.svg('key', 15))
        ]));
        body.appendChild(h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', disabled: data.busy === 'toggle', onclick: toggleApi },
            [ui.svg('sliders', 15), apiEnabled() ? '关闭 API' : '开启 API']),
          h('button', { class: 'btn danger', disabled: data.busy === 'regen', onclick: regenApi },
            [ui.svg('refresh', 15), '重新生成密钥'])
        ]));
        body.appendChild(h('p', { class: 'rm-hint', style: { marginTop: '10px' }, text: '外部程序请求时带上这个密钥即可读取本房间的统计接口；密钥泄露随时可以重新生成。' }));
      }
      card.appendChild(body);
      return card;
    }

    function cleanCard() {
      var card = h('div', { class: 'card' });
      card.appendChild(h('div', { class: 'rm-cardhead' }, [h('h3', { text: '清理旧数据' })]));
      var dInp = ui.input({ type: 'date', class: 'inp date', value: ui.fmt.daysAgo(30) });
      var tSel = ui.select([
        { value: 'gift', label: '只清礼物记录' },
        { value: 'danmaku', label: '只清弹幕记录' },
        { value: 'all', label: '礼物 + 弹幕都清' }
      ], 'gift');
      var body = h('div', { class: 'rm-pad' }, [
        h('div', { class: 'rm-bar', style: { marginBottom: '12px' } }, [
          h('span', { class: 'lbl', text: '删除' }), dInp,
          h('span', { class: 'lbl', text: '及更早的' }), tSel
        ]),
        h('div', { class: 'rm-warn' }, [
          ui.svg('alert', 15),
          h('span', { text: '删除后无法恢复：排行、导出与弹幕分析都不再包含这些记录。日期含当天，请留出足够的保留期。' })
        ]),
        h('div', { class: 'btnrow', style: { marginTop: '12px' } }, [
          h('button', {
            class: 'btn danger',
            onclick: function () {
              if (!dInp.value) { ui.toast('先选一个日期', 'warn'); return; }
              var typeText = tSel.options[tSel.selectedIndex].text;
              ui.confirm({
                title: '确认清理旧数据',
                body: '将删除「' + dInp.value + '」及更早的' + typeText + '。',
                hint: '不可撤销，建议先做一次 SQLite 备份。',
                okText: '确认删除',
                danger: true
              }).then(function (ok) {
                if (!ok) return;
                api.post(url('/delete_old'), { date: dInp.value, type: tSel.value }).then(function (res) {
                  var g = (res && res.deleted_gifts) || 0;
                  var d = (res && res.deleted_danmaku) || 0;
                  ui.toast('已清理：礼物 ' + g + ' 条 · 弹幕 ' + d + ' 条');
                }, function (e) { ui.toast('清理失败：' + errText(e), 'err'); });
              });
            }
          }, [ui.svg('x', 15), '清理旧数据'])
        ])
      ]);
      card.appendChild(body);
      return card;
    }

    function dataBody() {
      if (data.phase === 'idle') return ui.skeleton(4);
      return h('div', { class: 'rm-grid2' }, [apiCard(), cleanCard()]);
    }

    /* ── ④ 运行日志 ───────────────────────────────────────────── */
    /* 自动刷新只重画日志内容区（logHost），不整页 render()：
       以前 4 秒一次 ui.clear(root)，正在操作的下拉/开关会被重建、滚动也被重置。 */
    var logHost = null;

    function loadLog(silent) {
      if (!silent) { log.phase = 'loading'; render(); }
      log.busy = true;
      api.get(url('/log'), { lines: log.n }).then(function (res) {
        log.lines = linesOf(res);
        log.total = (res && res.total) || log.lines.length;
        log.phase = 'ready'; log.err = ''; log.busy = false;
        if (silent && logHost && logHost.isConnected && tab === 'log') {
          paintLog();
        } else {
          render();
          if (log.stick) stickToBottom();
        }
      }, function (e) {
        log.phase = 'error'; log.err = errText(e); log.busy = false;
        if (silent && logHost && logHost.isConnected && tab === 'log') paintLog();
        else render();
      });
    }

    /** 只重画日志内容区；保留滚动位置（stick 时贴底） */
    function paintLog() {
      if (!logHost) return;
      var oldPre = logHost.querySelector('.rm-log');
      var oldScroll = oldPre ? oldPre.scrollTop : 0;
      var oldHeight = oldPre ? oldPre.scrollHeight : 0;
      ui.clear(logHost);
      logHost.appendChild(logBody());
      var pre = logHost.querySelector('.rm-log');
      if (!pre) return;
      if (log.stick) { pre.scrollTop = pre.scrollHeight; return; }
      if (oldScroll > 0) {
        var delta = pre.scrollHeight - oldHeight;
        pre.scrollTop = Math.max(0, oldScroll + (delta > 0 ? delta : 0));
      }
    }

    function linesOf(res) {
      if (!res) return [];
      if (Array.isArray(res)) return res.map(String);
      if (Array.isArray(res.lines)) return res.lines.map(String);
      if (typeof res.log === 'string') return res.log.split('\n');
      return [];
    }

    function stickToBottom() {
      var pre = ui.el('.rm-log', root || document);
      if (pre) pre.scrollTop = pre.scrollHeight;
    }

    function ensureTimer() {
      if (timer) { clearInterval(timer); timer = 0; }
      if (tab === 'log' && log.auto) {
        timer = setInterval(function () { if (tab === 'log' && log.auto) loadLog(true); }, LOG_POLL_MS);
      }
    }

    function lineClass(s) {
      if (/\b(ERROR|CRITICAL|FATAL|Traceback)\b/i.test(s)) return 'l-err';
      if (/\bWARN(ING)?\b/i.test(s)) return 'l-warn';
      if (/\bDEBUG\b/i.test(s) || /^\s*$/.test(s)) return 'l-dim';
      return '';
    }

    function logBody() {
      if (log.phase === 'idle') return ui.spinner('正在读取日志…');
      if (log.phase === 'loading') return ui.spinner('正在读取日志…');
      if (log.phase === 'error') {
        return ui.empty('日志读取失败', log.err, h('button', { class: 'btn sm', text: '重试', onclick: function () { loadLog(); } }));
      }
      if (!log.lines.length) {
        return ui.empty('日志还是空的', '机器人启动后这里会实时出现运行日志。文件位置：rooms/' + roomId + '/bot.log');
      }
      var pre = h('pre', { class: 'code logview rm-log' });
      log.lines.forEach(function (s) {
        pre.appendChild(h('span', { class: lineClass(s), text: s }));
        pre.appendChild(document.createTextNode('\n'));
      });
      return pre;
    }

    function clearLog() {
      ui.confirm({
        title: '清空运行日志',
        body: 'bot.log 会被立刻截断，当前内容不再保留（机器人继续写新日志）。',
        hint: '想留档的话先点「导出日志」。',
        okText: '确认清空',
        danger: true
      }).then(function (ok) {
        if (!ok) return;
        api.post(url('/log/clear'), {}).then(function () {
          ui.toast('日志已清空');
          log.lines = []; log.total = 0; render();
        }, function (e) { ui.toast('清空失败：' + errText(e), 'err'); });
      });
    }

    /* ── 子视图切换 / 渲染 ────────────────────────────────────── */
    function switchTab(key) {
      if (tab === key) return;
      tab = key;
      ensureTimer();
      render();
    }

    function render() {
      if (!root) return;
      ui.clear(root);
      root.appendChild(head());
      if (!roomId) { root.appendChild(noRoomState()); return; }
      if (shell.phase === 'loading') { root.appendChild(ui.skeleton(4)); return; }
      root.appendChild(h('div', { class: 'grid g-main' }, [mainCol(), sideCol()]));
      ensureTabData();
    }

    /** 当前标签第一次进入时拉一次数据。放在 render 之后，避免在渲染过程中嵌套 render。
     *  导出页例外：它等用户点「确定」才载入（用户要求「我按了才跑」）。 */
    function ensureTabData() {
      if (!roomId || shell.phase !== 'ready') return;
      if (tab === 'ranking' && rank.phase === 'idle') loadRanking();
      else if (tab === 'data' && data.phase === 'idle') loadApi();
      else if (tab === 'log') { if (log.phase === 'idle') loadLog(); else ensureTimer(); }
    }

    function head() {
      var r = shell.room;
      var meta = [];
      meta.push('ID ' + (roomId || '—'));
      if (r) {
        meta.push('UID ' + (r.anchor_uid || '—'));
        meta.push('端口 ' + (r.port || '—'));
      }
      return h('div', { class: 'rm-detail' }, [
        h('div', {}, [
          h('h2', { text: title() }),
          h('div', { class: 'rm-meta', text: meta.join(' · ') })
        ]),
        h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', onclick: goRooms }, [ui.svg('left', 15), '回机架']),
          h('button', { class: 'btn', onclick: function () { loadRoom(); } }, [ui.svg('refresh', 15), '刷新'])
        ])
      ]);
    }

    function noRoomState() {
      var box = h('div', { class: 'card' });
      box.appendChild(h('div', { class: 'rm-cardhead' }, [h('h3', { text: '没有指定房间' })]));
      var inner = h('div', { class: 'rm-pad' });
      if (shell.phase === 'loading') inner.appendChild(ui.spinner('正在读取房间列表…'));
      else if (!shell.rooms.length) inner.appendChild(ui.empty('还没有房间', '先去「房间机架」新建一个房间。',
        h('button', { class: 'btn primary', text: '去房间机架', onclick: goRooms })));
      else {
        var grid = h('div', { class: 'btnrow' });
        shell.rooms.forEach(function (r) {
          grid.appendChild(h('button', {
            class: 'btn', text: r.room_name || r.room_id,
            onclick: function () {
              if (ctx && typeof ctx.go === 'function') ctx.go('room', { id: String(r.room_id) });
              else location.hash = '#/room/' + encodeURIComponent(String(r.room_id));
            }
          }));
        });
        inner.appendChild(h('p', { class: 'rm-hint', text: '从下面选一间进控制台：' }));
        inner.appendChild(grid);
      }
      box.appendChild(inner);
      return box;
    }

    function tabsNode() {
      var card = h('div', { class: 'card' });
      var bar = h('div', { class: 'rm-cardhead' });
      var seg = h('div', { class: 'seg' });
      TABS.forEach(function (t) {
        seg.appendChild(h('button', {
          class: tab === t.key ? 'on' : '', text: t.label,
          onclick: function () { switchTab(t.key); }
        }));
      });
      bar.appendChild(seg);
      card.appendChild(bar);
      if (tab === 'ranking') card.appendChild(rankPanel());
      if (tab === 'export') card.appendChild(exportPanel());
      if (tab === 'log') card.appendChild(logToolbar());
      if (tab === 'log') {
        logHost = h('div', { class: 'log-host' });
        logHost.appendChild(bodyOfTab());
        card.appendChild(logHost);
      } else {
        logHost = null;
        card.appendChild(bodyOfTab());
      }
      return card;
    }

    /** 送礼排行 / 上舰记录 两个视图共用同一套日期控件，这里只切数据源 */
    function rankModeSeg() {
      var seg = h('div', { class: 'seg rm-rank-mode' });
      [['gift', '送礼排行'], ['guards', '上舰记录']].forEach(function (t) {
        seg.appendChild(h('button', {
          class: rank.mode === t[0] ? 'on' : '', text: t[1],
          onclick: function () {
            if (rank.mode === t[0]) return;
            rank.mode = t[0];
            reloadRanking();
          }
        }));
      });
      return seg;
    }

    function reloadRanking() { rank.phase = 'idle'; loadRanking(); }
    function reloadExport() { exp.phase = 'idle'; loadExport(); }

    /** 排行的日期筛选：与「礼物导出」同一套内联日历（多选 → 取首尾为区间）。
     *  送礼排行与上舰记录共用这一份 rankCal；类型 seg 只在送礼排行模式显示。 */
    function rankPanel() {
      if (!rankCal.loaded) { rankCal.loaded = true; loadCalDates(rankCal); }
      var isGuards = rank.mode === 'guards';
      var seg = isGuards ? null : (function () {
        var s = h('div', { class: 'seg rm-rank-type' });
        [['all', '全部'], ['gift', '礼物'], ['blindbox', '盲盒']].forEach(function (t) {
          s.appendChild(h('button', {
            class: rank.type === t[0] ? 'on' : '', text: t[1],
            onclick: function () {
              if (rank.type === t[0]) return;
              rank.type = t[0];
              reloadRanking();          // 切类型自动重查（与导出切类型即重载一致）
            }
          }));
        });
        return s;
      })();
      var cal = ui.calendar({
        value: rankCal.picked,
        hasData: function (d) { return rankCal.dates.indexOf(d) >= 0; },
        onDone: function (list) {
          rankCal.picked = list;
          applyRankPicked();            // 确定 = 直接重查，不需要再点「查询」
        }
      });
      var head = h('div', { class: 'rm-cardhead' }, [
        h('h3', { text: '日期筛选' }),
        rankModeSeg(),
        isGuards ? null : h('span', { class: 'lbl', text: '类型' }),
        seg,
        h('span', { class: 'grow' }),
        h('span', { class: 'lbl', text: rankRangeText() }),
        h('button', {
          class: 'btn sm ghost', onclick: function () { rankCal.picked = []; applyRankPicked(); }
        }, [ui.svg('x', 14), '清除日期'])
      ]);
      var panel = h('div', { class: 'rm-pad rm-calpanel' }, cal.node);
      return h('div', { style: { borderBottom: '1px solid var(--line)' } }, [head, panel]);
    }

    function rankRangeText() {
      if (!rankCal.picked.length) return '未选日期 = 全部时间';
      var s = rankCal.picked.slice().sort();
      return '已选 ' + s.length + ' 天 · 按 ' + s[0] + ' ~ ' + s[s.length - 1] + ' 区间取数';
    }

    /** 多选取首尾为区间（后端 ranking / guards 只认 rStart / rEnd） */
    function applyRankPicked() {
      var s = rankCal.picked.slice().sort();
      rank.start = s.length ? s[0] : '';
      rank.end = s.length ? s[s.length - 1] : '';
      reloadRanking();
    }

    function exportActions() {
      return h('span', { class: 'btnrow' }, [
        h('button', {
          class: 'btn sm primary', disabled: png.busy, onclick: onExportClick
        }, [ui.svg('gift', 14), png.busy ? '正在生成…' : '导出 PNG 图']),
        h('button', {
          class: 'btn sm', onclick: function () {
            if (!exp.rows.length) { ui.toast('先查询出数据再下载', 'warn'); return; }
            downloadText('ayabot_gifts_' + roomId + '.json', JSON.stringify(exp.rows, null, 2), 'application/json;charset=utf-8');
            ui.toast('已导出 ' + exp.rows.length + ' 条 JSON');
          }
        }, [ui.svg('down', 14), 'JSON']),
        h('button', {
          class: 'btn sm', onclick: function () {
            if (!exp.rows.length) { ui.toast('先查询出数据再下载', 'warn'); return; }
            downloadText('ayabot_gifts_' + roomId + '.csv', csvOf(exp.rows), 'text/csv;charset=utf-8');
            ui.toast('已导出 ' + exp.rows.length + ' 条 CSV');
          }
        }, [ui.svg('down', 14), 'CSV'])
      ]);
    }

    /* ── PNG 成品图（canvas 手绘） ───────────────────────────── */
    var PNG_W = 1600;          // 逻辑宽度（三列后必须同步加宽，否则昵称可用宽度只剩 ~166px，稍长的名字就被截）
    var PNG_DPR = 2;           // 放大 2 倍防糊
    var PNG_ROWS_PER_PAGE = 20;// 每张图 20 **行**；一行 3 张卡片 → 每张最多 60 位用户
    var PNG_COLS = 3;          // 一行三张卡片（用户要求：感觉还有余量，改成三张）
    var PNG_MAX_TS = 10;       // 最多 10 条礼物（超过 10 种才用「等 N 种礼物」那一格）

    /** 按用户聚合，排序：大航海优先 → 总价值降序 → 首次时间升序 */
    function pngGroups() {
      var map = {}, order = [];
      exp.rows.forEach(function (g) {
        var key = String(g.uid);
        if (!map[key]) {
          map[key] = {
            uid: g.uid, uname: g.uname || ('UID ' + g.uid), avatar: g.avatar || '',
            guard_level: Number(g.guard_level) || 0, total: 0, num: 0, first: Number(g.ts) || 0, gifts: []
          };
          order.push(key);
        }
        var u = map[key];
        u.total += Number(g.actual_value) || 0;
        u.num += Number(g.gift_num) || 0;
        if (!u.avatar && g.avatar) u.avatar = g.avatar;
        if (Number(g.guard_level) > u.guard_level) u.guard_level = Number(g.guard_level);
        u.first = Math.min(u.first || Number(g.ts) || 0, Number(g.ts) || 0);
        u.gifts.push({
          name: g.gift_name || '礼物', num: Number(g.gift_num) || 0,
          value: Number(g.actual_value) || 0, icon: g.gift_icon || '', blind: !!g.is_blind_box
        });
      });
      var list = order.map(function (k) { return map[k]; });
      list.forEach(function (u) {
        u.gifts.sort(function (a, b) { return b.value - a.value; });
      });
      list.sort(function (a, b) {
        if (!!b.guard_level !== !!a.guard_level) return b.guard_level ? 1 : -1;   // 大航海优先
        if (b.total !== a.total) return b.total - a.total;                        // 再按总价值
        return a.first - b.first;                                                // 最后按时间
      });
      return list;
    }

    /** 同源代理加载图片；失败/超时返回 null，交给占位绘制。
     *  gate 控制并发、cache 按 url 去重（人气票/粉丝团灯牌这类图标大量重复，
     *  不去重的话 63 位用户能压出几百个 /api/proxy_image 请求，proxy 一慢就整片退化成占位） */
    function makeGate(limit) {
      var queue = [], active = 0;
      function pump() {
        if (active >= limit || !queue.length) return;
        var job = queue.shift();
        active++;
        job.run().then(job.resolve, job.resolve).then(function () { active--; pump(); });
      }
      return function (run) {
        return new Promise(function (resolve) {
          queue.push({ run: run, resolve: resolve });
          pump();
        });
      };
    }

    function loadImg(src, ctx) {
      if (!src) return Promise.resolve(null);
      var cache = ctx.cache;
      if (cache[src]) return cache[src];
      var pr = ctx.gate(function () {
        return new Promise(function (resolve) {
          var img = new Image();
          var done = false;
          var t = setTimeout(function () { if (!done) { done = true; resolve(null); } }, 8000);
          img.crossOrigin = 'anonymous';
          img.onload = function () { if (!done) { done = true; clearTimeout(t); resolve(img); } };
          img.onerror = function () { if (!done) { done = true; clearTimeout(t); resolve(null); } };
          img.src = '/api/proxy_image?url=' + encodeURIComponent(src);
        });
      }).then(function (img) {
        if (img) ctx.ok++; else ctx.fail++;
        return img;
      });
      cache[src] = pr;
      return pr;
    }

    /** 礼物图标占位：画个小方块 + 礼物名首字，跟「破图/空白」区分得开 */
    function drawGiftPlaceholder(ctx, x, y, name, ctxFont) {
      ctx.fillStyle = '#22303C';
      roundRect(ctx, x, y, 18, 18, 4);
      ctx.fill();
      ctx.fillStyle = '#7E8F9C';
      ctx.font = '600 11px ' + ctxFont;
      var ch = String(name || '礼').trim().charAt(0) || '礼';
      ctx.fillText(ch, x + 4.5, y + 13.5);
    }

    function roundRect(ctx, x, y, w, h, r) {
      ctx.beginPath();
      ctx.moveTo(x + r, y);
      ctx.arcTo(x + w, y, x + w, y + h, r);
      ctx.arcTo(x + w, y + h, x, y + h, r);
      ctx.arcTo(x, y + h, x, y, r);
      ctx.arcTo(x, y, x + w, y, r);
      ctx.closePath();
    }

    function guardLabel(lv) { return { 1: '总督', 2: '提督', 3: '舰长' }[lv] || ''; }

    /** 画一张图，返回 canvas。
     *  布局：一行三张卡片（PNG_COLS=3），每张卡片内部两行 ——
     *  第一行 头像 + 昵称/UID + 大航海徽标 …… 右端每人合计；第二行 礼物清单占满卡宽。 */
    function drawSheet(list, pageNo, pageCount, allUsers) {
      var ctxFont = '"PingFang SC", "Microsoft YaHei", system-ui, sans-serif';
      var margin = 44, colGap = 24;
      var cardW = Math.floor((PNG_W - margin * 2 - colGap * (PNG_COLS - 1)) / PNG_COLS);   // 488
      var cardH = 214, rowGap = 8, rowH = cardH + rowGap;
      var headH = 118, footH = 58;
      var W = PNG_W;
      var rows = Math.ceil(list.length / PNG_COLS);
      var H = headH + rows * rowH + 10 + footH;
      var cv = document.createElement('canvas');
      cv.width = W * PNG_DPR;
      cv.height = H * PNG_DPR;
      var ctx = cv.getContext('2d');
      ctx.scale(PNG_DPR, PNG_DPR);

      /* 背景 */
      ctx.fillStyle = '#0B1116';
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = '#131C23';
      roundRect(ctx, 24, 24, W - 48, H - 48, 16);
      ctx.fill();
      ctx.strokeStyle = '#22303C';
      ctx.lineWidth = 1;
      ctx.stroke();

      /* 标题区 */
      ctx.fillStyle = '#E6EDF3';
      ctx.font = '600 30px ' + ctxFont;
      ctx.textBaseline = 'alphabetic';
      ctx.fillText(title(), 56, 82);
      ctx.font = '400 15px ' + ctxFont;
      ctx.fillStyle = '#7E8F9C';
      var range = (exp.start || exp.end) ? ((exp.start || '最早') + ' ~ ' + (exp.end || '今天')) : '全部时间';
      ctx.fillText('礼物明细 · ' + range + ' · 导出时间 ' + ui.fmt.date(Date.now()) + ' ' + ui.fmt.time(Date.now()), 56, 112);
      ctx.textAlign = 'right';
      if (expMoney.on) {
        /* 金额不画时留白，不动右侧布局 —— 两种模式下卡片宽度与右列对齐保持一致 */
        ctx.fillStyle = '#5EEAD4';
        ctx.font = '600 22px ' + ctxFont;
        ctx.fillText(ui.fmt.money(pngTotal()), W - 56, 96);
        ctx.font = '400 13px ' + ctxFont;
        ctx.fillStyle = '#7E8F9C';
        ctx.fillText('礼物总额', W - 56, 116);
      }
      ctx.textAlign = 'left';

      /* 卡片：一行 PNG_COLS 张，按行推进 */
      list.forEach(function (u, idx) {
        var col = idx % PNG_COLS, row = Math.floor(idx / PNG_COLS);
        var x = margin + col * (cardW + colGap);
        var y = headH + 8 + row * rowH;

        ctx.fillStyle = '#182430';
        roundRect(ctx, x, y, cardW, cardH, 12);
        ctx.fill();

        /* 头像（缩小到 r=20，给第一行留出横向空间） */
        var av = u._avatarImg;
        var cx = x + 34, cy = y + 34, ar = 20;
        ctx.save();
        ctx.beginPath();
        ctx.arc(cx, cy, ar, 0, Math.PI * 2);
        ctx.closePath();
        ctx.clip();
        var drew = false;
        if (av) {
          try { ctx.drawImage(av, cx - ar, cy - ar, ar * 2, ar * 2); drew = true; } catch (e) { drew = false; }
        }
        if (!drew) {
          ctx.fillStyle = '#22303C';
          roundRect(ctx, cx - ar, cy - ar, ar * 2, ar * 2, ar);
          ctx.fill();
          ctx.fillStyle = '#7E8F9C';
          ctx.font = '600 15px ' + ctxFont;
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(ui.initials(u.uname), cx, cy + 1);
          ctx.textAlign = 'left';
          ctx.textBaseline = 'alphabetic';
        }
        ctx.restore();

        /* 第一行右端：每人合计（收窄，给昵称与徽标让位） */
        var totalW = 132;
        var rightEdge = x + cardW - 14;
        var nameRight = expMoney.on ? (rightEdge - totalW) : rightEdge;

        /* 昵称：徽标占位后再按像素截断 */
        var tx = x + 64;
        var lv = guardLabel(u.guard_level);
        ctx.font = '600 17px ' + ctxFont;
        var lvW = lv ? (ctx.measureText(lv).width + 26) : 0;
        var nickMax = Math.max(40, nameRight - tx - lvW - 8);
        ctx.fillStyle = '#E6EDF3';
        ctx.fillText(clipByWidth(ctx, u.uname, nickMax), tx, y + 30);
        ctx.fillStyle = '#55636E';
        ctx.font = '400 12px ' + ctxFont;
        ctx.fillText('UID ' + u.uid, tx, y + 49);

        if (lv) {
          ctx.font = '600 12px ' + ctxFont;
          var bw = ctx.measureText(lv).width + 22;
          var bx = tx + nickMax + 8;
          var lcolor = u.guard_level === 1 ? '#F5B942' : u.guard_level === 2 ? '#5EEAD4' : '#3FD68C';
          ctx.fillStyle = 'rgba(94,234,212,.12)';
          roundRect(ctx, bx, y + 14, bw, 22, 11);
          ctx.fill();
          ctx.strokeStyle = lcolor;
          ctx.lineWidth = 1;
          ctx.stroke();
          ctx.fillStyle = lcolor;
          ctx.fillText(lv, bx + 11, y + 30);
        }

        if (expMoney.on) {
          ctx.textAlign = 'right';
          ctx.fillStyle = '#E6EDF3';
          ctx.font = '600 16px ' + ctxFont;
          ctx.fillText(ui.fmt.money(u.total), rightEdge, y + 30);
          ctx.fillStyle = '#55636E';
          ctx.font = '400 11px ' + ctxFont;
          ctx.fillText(u.gifts.length + ' 种 · ' + ui.fmt.num(u.num) + ' 件', rightEdge, y + 49);
          ctx.textAlign = 'left';
        } else {
          /* 金额关掉时仍显示件数，位置与开启时一致，布局不塌 */
          ctx.textAlign = 'right';
          ctx.fillStyle = '#55636E';
          ctx.font = '400 11px ' + ctxFont;
          ctx.fillText(u.gifts.length + ' 种 · ' + ui.fmt.num(u.num) + ' 件', rightEdge, y + 30);
          ctx.textAlign = 'left';
        }

        /* 第二行：礼物清单占满卡宽，2 列 × 5 行（最多 10 条），行距 26 */
        var padX = 18;
        var gx = x + padX;
        var giftColW = Math.floor((cardW - padX * 2) / 2);      // 每格 = (卡宽 - 左右内边距) / 2；488 卡宽下约 226
        var more = u.gifts.length > PNG_MAX_TS;
        var shown = u.gifts.slice(0, more ? PNG_MAX_TS - 1 : PNG_MAX_TS);
        shown.forEach(function (g, i) {
          var gc = i % 2, gr = Math.floor(i / 2);
          var gxx = gx + gc * giftColW, gyy = y + 80 + gr * 26;
          if (g._iconImg) {
            try { ctx.drawImage(g._iconImg, gxx, gyy - 13, 17, 17); } catch (e) { g._iconFailed = true; }
          }
          if (!g._iconImg || g._iconFailed) drawGiftPlaceholder(ctx, gxx, gyy - 13, g.name, ctxFont);
          /* 数量后缀先量宽，剩下的才是礼物名可用宽度 —— 否则中英文混排会压到隔壁列 */
          ctx.fillStyle = '#B9C6D1';
          ctx.font = '400 12.5px ' + ctxFont;
          var suffix = ' ×' + ui.fmt.num(g.num);
          var avail = giftColW - 22 - ctx.measureText(suffix).width - 8;
          ctx.fillText(clipByWidth(ctx, g.name, avail) + suffix, gxx + 22, gyy);
        });
        if (more) {
          ctx.fillStyle = '#7E8F9C';
          ctx.font = '400 12px ' + ctxFont;
          ctx.fillText('等 ' + u.gifts.length + ' 种礼物', gx + giftColW, y + 80 + 4 * 26);
        }
      });

      /* 底栏汇总 */
      var footY = H - footH + 6;
      ctx.strokeStyle = '#22303C';
      ctx.beginPath();
      ctx.moveTo(44, footY);
      ctx.lineTo(W - 44, footY);
      ctx.stroke();
      ctx.fillStyle = '#7E8F9C';
      ctx.font = '400 14px ' + ctxFont;
      ctx.fillText('共 ' + allUsers + ' 位用户' +
        (expMoney.on ? ' · 礼物总额 ' + ui.fmt.money(pngTotal()) : '') +
        ' · 记录 ' + ui.fmt.num(exp.rows.length) + ' 条 · 本页 ' + list.length + ' 位', 56, H - 26);
      ctx.textAlign = 'right';
      ctx.fillText('Ayabot WebUI v2 · 第 ' + pageNo + '/' + pageCount + ' 张', W - 56, H - 26);
      ctx.textAlign = 'left';
      return cv;
    }

    function pngTotal() {
      var sum = 0;
      exp.rows.forEach(function (g) { sum += Number(g.actual_value) || 0; });
      return sum;
    }

    function clip(s, n) {
      s = String(s === undefined || s === null ? '' : s);
      return s.length > n ? s.slice(0, n) + '…' : s;
    }

    /** 按像素宽度截断（中英文混排时按字符数截会越列，见 18-export-png-image 的压字问题） */
    function clipByWidth(ctx, text, maxW) {
      var s = String(text === undefined || text === null ? '' : text);
      if (maxW <= 0) return '';
      if (ctx.measureText(s).width <= maxW) return s;
      var t = s;
      while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1);
      return t + '…';
    }

    /** 出图：逐页受控加载图片（并发闸门 + 同 url 去重）→ 绘制 → 预览。
     *  opts.download === false 时**只生成并预览、不下载任何文件**（日历「确定」走这条）；
     *  不传参数 = 生成 + 下载（「导出 PNG 图」按钮走这条）。 */
    function exportPng(opts) {
      var download = !opts || opts.download !== false;
      if (png.busy) return;
      if (!exp.rows.length) {
        /* 正常路径下用户已经点过「确定」；走到这里说明还没载入数据 */
        ui.toast('先在日历里选日期并点「确定」，图片会显示在这里', 'warn');
        return;
      }
      var probe = document.createElement('canvas');
      if (!probe.getContext || !probe.getContext('2d')) { ui.toast('当前环境不支持 canvas 出图', 'err'); return; }
      png.busy = true; png.msg = download ? '正在准备图片…' : '正在生成预览…';
      png.items = []; png.stat = ''; render();

      var users = pngGroups();
      var pages = [];
      var perPage = PNG_ROWS_PER_PAGE * PNG_COLS;   // 20 行 × 2 列 = 每张图最多 40 位
      for (var i = 0; i < users.length; i += perPage) pages.push(users.slice(i, i + perPage));

      /* 只加载真正要画的图：并发 ≤6、同 url 去重、逐页加载（不再把全量图一次压出去） */
      var ctxLoad = { gate: makeGate(6), cache: {}, ok: 0, fail: 0 };

      function loadPage(list) {
        var jobs = [];
        list.forEach(function (u) {
          jobs.push(loadImg(u.avatar, ctxLoad).then(function (img) { u._avatarImg = img; }));
          u.gifts.slice(0, PNG_MAX_TS).forEach(function (g) {
            if (g._iconImg !== undefined) return;               // 同一礼物对象不重复排队
            jobs.push(loadImg(g.icon, ctxLoad).then(function (img) { g._iconImg = img || null; }));
          });
        });
        return Promise.all(jobs);
      }

      var canvases = [];
      var chain = Promise.resolve();
      pages.forEach(function (list, idx) {
        chain = chain.then(function () {
          png.msg = '正在加载图片…（第 ' + (idx + 1) + '/' + pages.length + ' 张）';
          render();
          return loadPage(list);
        }).then(function () {
          canvases.push(drawSheet(list, idx + 1, pages.length, users.length));
        });
      });

      return chain.then(function () {
        png.msg = '正在生成 PNG…';
        render();
        return canvases;
      }).then(function (canvasList) {
        var results = canvasList.map(function (cv, idx) {
          return new Promise(function (resolve) {
            function useUrl(url) { resolve({ url: url, idx: idx, canvas: cv }); }
            try {
              if (cv.toBlob) {
                cv.toBlob(function (blob) {
                  if (blob) useUrl(URL.createObjectURL(blob));
                  else { try { useUrl(cv.toDataURL('image/png')); } catch (e) { useUrl(''); } }
                }, 'image/png');
              } else {
                useUrl(cv.toDataURL('image/png'));
              }
            } catch (e) {
              /* 图片都走同源代理且 drawImage 有 try/catch，正常不会走到这里 */
              try { useUrl(cv.toDataURL('image/png')); } catch (e2) { useUrl(''); }
            }
          });
        });
        return Promise.all(results);
      }).then(function (items) {
        png.busy = false;
        png.items = items.filter(function (x) { return x.url; });
        /* 记住这批图对应的筛选条件：条件没变时，按钮直接下载已有图，不必重新画几秒 */
        png.key = png.items.length ? expKey() : '';
        png.downloaded = download;      // 预览区标题按模式分岔，别写死「已下载」
        /* 失败率可观测：占位多了要明确告诉用户，别让人以为导出「成功」 */
        var total = ctxLoad.ok + ctxLoad.fail;
        var dupNote = '去重后实际请求 ' + Object.keys(ctxLoad.cache).length + ' 张';
        png.stat = '图片 ' + ctxLoad.ok + ' 张正常 / ' + ctxLoad.fail + ' 张用了占位（' + dupNote + '）';
        png.msg = png.items.length
          ? ('已生成 ' + png.items.length + ' 张 PNG（' + users.length + ' 位用户）· ' + png.stat)
          : '生成失败，请重试';
        render();
        if (!png.items.length) { ui.toast('PNG 生成失败，请重试', 'err'); return; }
        if (download) downloadAll();
        if (ctxLoad.fail && total && ctxLoad.fail / total > 0.3) {
          ui.toast((download ? '已生成并下载 ' : '已生成 ') + png.items.length +
            ' 张 PNG，但有 ' + ctxLoad.fail + ' 张图标/头像没取到（已用占位）', 'warn');
        } else if (download) {
          ui.toast('已生成并下载 ' + png.items.length + ' 张 PNG（' + png.stat + '）', 'ok');
        } else {
          ui.toast('已生成 ' + png.items.length + ' 张 PNG，需要保存时点「导出 PNG 图」', 'ok');
        }
      }, function () {
        png.busy = false; png.msg = '生成失败，请重试'; render();
        ui.toast('PNG 生成失败，请重试', 'err');
      });
    }

    /** 当前筛选条件标识：条件没变就不必重新出图 */
    function expKey() {
      /* |3col 是版式版本号：换了布局就不该命中旧缓存（旧图尺寸不同） */
      return exp.start + '|' + exp.end + '|' + exp.type + '|' + (expMoney.on ? 'm1' : 'm0') + '|3col';
    }

    /** 把已生成的图下载到本地（唯一会写下载目录的地方） */
    function downloadAll() {
      png.items.forEach(function (it) {
        downloadUrl(it.url, 'ayabot_gifts_' + roomId +
          (exp.start || exp.end ? '_' + (exp.start || '') + '_' + (exp.end || '') : '') +
          (png.items.length > 1 ? '_p' + (it.idx + 1) : '') + '.png');
      });
    }

    /** 「导出 PNG 图」按钮：同条件已生成过就直接下载，避免再等几秒重画 */
    function onExportClick() {
      if (png.busy) return;
      if (!exp.rows.length) {
        ui.toast('先在日历里选日期并点「确定」，图片会显示在这里', 'warn');
        return;
      }
      if (png.items.length && png.key === expKey()) {
        downloadAll();
        png.downloaded = true;      // 走缓存直接下载，预览区标题也要变成「已下载」
        render();
        ui.toast('已下载 ' + png.items.length + ' 张 PNG', 'ok');
        return;
      }
      exportPng();
    }

    function downloadUrl(url, name) {
      var a = document.createElement('a');
      a.href = url; a.download = name;
      document.body.appendChild(a); a.click(); document.body.removeChild(a);
    }

    function pngPreview() {
      if (png.busy) {
        return h('div', { class: 'rm-pad' }, ui.spinner(png.msg || '正在生成 PNG…'));
      }
      if (!png.items.length) {
        return h('div', { class: 'rm-pad' }, h('p', { class: 'rm-hint', text: png.msg ||
          '在日历里选好日期后点「确定」，图片会直接显示在下面；需要保存到本地时点「导出 PNG 图」。' }));
      }
      var box = h('div', { class: 'rm-pad rm-pngbox' });
      box.appendChild(h('p', { class: 'rm-hint', style: { marginBottom: '10px' },
        text: png.msg + (png.downloaded ? ' · 已下载，下面是预览：' : ' · 下面是预览，点「导出 PNG 图」可保存到本地：') }));
      png.items.forEach(function (it) {
        box.appendChild(h('figure', { class: 'rm-pngfig' }, [
          h('img', { src: it.url, alt: '礼物明细 PNG 第 ' + (it.idx + 1) + ' 张' }),
          h('figcaption', {
            class: 'rm-hint',
            text: '第 ' + (it.idx + 1) + ' 张 · ' + PNG_W + '×' + (it.canvas.height / PNG_DPR) + ' px'
          })
        ]));
      });
      return box;
    }

    /* 导出筛选：页面内联面板（不弹窗套弹窗）+ 共享的多选日历
     * 后端 export_all 只认 date_from/date_to 区间，所以多选日期取最早~最晚为区间，
     * 界面上把这一点写清楚，避免用户以为中间被跳过的日子不会导出。
     * 确定 = 生成并预览；下载由「导出 PNG 图」按钮决定。
     * 切类型 / 清除日期 同样只重新生成预览，不下载。 */
    function exportPanel() {
      if (!expCal.loaded) { expCal.loaded = true; loadAllDates(); }
      var seg = h('div', { class: 'seg rm-exp-type' });
      [['all', '全部'], ['gift', '礼物'], ['blindbox', '盲盒']].forEach(function (t) {
        seg.appendChild(h('button', {
          class: exp.type === t[0] ? 'on' : '', text: t[1],
          onclick: function () {
            if (exp.type === t[0]) return;
            exp.type = t[0];
            zoomPending = 'preview';     // 换类型也重新生成并预览，不下载
            reloadExport();
          }
        }));
      });
      var cal = ui.calendar({
        value: expCal.picked,
        hasData: function (d) { return expCal.dates.indexOf(d) >= 0; },
        onDone: function (list) {
          expCal.picked = list;
          zoomPending = 'preview';     // 确定 = 生成并预览，不下载文件
          applyPicked();
        }
      });
      var head = h('div', { class: 'rm-cardhead' }, [
        h('h3', { text: '导出筛选' }),
        exportActions(),          /* 主操作（导出 PNG）放前面，窄容器也不会被挤出视口 */
        h('span', { class: 'lbl', text: '类型' }), seg,
        ui.switch(expMoney.on, function (on) {
          expMoney.on = on;
          saveMoneyPref(on);          /* 记住用户选择，别每次进页面都重置 */
          png.items = [];             /* 金额模式变了，旧图作废 */
          png.key = '';
          if (exp.phase === 'ready' && exp.rows.length) exportPng({ download: false });
          else render();
        }, '显示金额'),
        h('span', { class: 'grow' }),
        h('span', { class: 'lbl', text: rangeText() }),
        h('button', {
          class: 'btn sm ghost', onclick: function () {
            expCal.picked = [];
            zoomPending = 'preview';     // 清空日期 = 重新生成预览（全部时间），不下载
            applyPicked();
          }
        }, [ui.svg('x', 14), '清除日期'])
      ]);
      var panel = h('div', { class: 'rm-pad rm-calpanel' }, cal.node);
      return h('div', { style: { borderBottom: '1px solid var(--line)' } }, [head, panel]);
    }

    function rangeText() {
      if (!expCal.picked.length) return '未选日期 = 全部时间';
      var s = expCal.picked.slice().sort();
      var a = s[0], b = s[s.length - 1];
      return '已选 ' + s.length + ' 天 · 按 ' + a + ' ~ ' + b + ' 区间取数';
    }

    function applyPicked() {
      var s = expCal.picked.slice().sort();
      exp.start = s.length ? s[0] : '';
      exp.end = s.length ? s[s.length - 1] : '';
      reloadExport();
    }

    function loadAllDates() {
      loadCalDates(expCal);
    }

    /** 把「有数据的日期」拉进指定的日历状态（导出 / 排行共用同一个接口） */
    function loadCalDates(state) {
      api.get(url('/all_dates')).then(function (res) {
        state.dates = Array.isArray(res) ? res : ((res && res.dates) || []);
        render();
      }, function () { state.dates = []; });
    }

    function logToolbar() {
      var sel = ui.select(LINE_CHOICES.map(function (n) { return { value: String(n), label: n + ' 行' }; }), String(log.n));
      sel.addEventListener('change', function () { log.n = Number(sel.value) || 500; loadLog(); });
      return h('div', { class: 'rm-cardhead' }, [
        h('span', { class: 'lbl', text: '读取末尾' }), sel,
        ui.switch(log.auto, function (on) { log.auto = on; ensureTimer(); if (on) loadLog(true); }, '自动刷新'),
        ui.switch(log.stick, function (on) { log.stick = on; if (on) stickToBottom(); }, '自动滚到底'),
        h('span', { class: 'grow' }),
        h('button', { class: 'btn sm', onclick: function () { loadLog(); } }, [ui.svg('refresh', 14), '刷新']),
        h('button', { class: 'btn sm', onclick: function () { api.download(url('/log/export'), 'bot_' + roomId + '.log').then(function () { ui.toast('日志已开始下载'); }, function (e) { ui.toast('导出失败：' + errText(e), 'err'); }); } }, [ui.svg('down', 14), '导出']),
        h('button', { class: 'btn sm danger', onclick: clearLog }, [ui.svg('x', 14), '清空'])
      ]);
    }

    function bodyOfTab() {
      var wrap = h('div', {});
      if (tab === 'ranking') wrap.appendChild(rank.mode === 'guards' ? guardBody() : rankingBody());
      else if (tab === 'export') wrap.appendChild(exportBody());
      else if (tab === 'data') wrap.appendChild(dataBody());
      else wrap.appendChild(logBody());
      return wrap;
    }

    function mainCol() {
      var col = h('div', {});
      col.appendChild(tabsNode());
      return col;
    }

    function sideCol() {
      var r = shell.room;
      var card = h('div', { class: 'card rm-insp' });
      var hb = (r && r.heartbeat) || {};
      var cfg = shell.cfg || {};
      var feats = cfg.features || {};
      var llm = cfg.llm || {};
      card.appendChild(h('div', { class: 'hd' }, [
        h('b', { text: title() }),
        h('span', {
          class: 'rm-hb',
          text: r ? (r.status === 'running' ? '运行中 · 最后心跳 ' + (hb.ts ? ui.fmt.ago(r.heartbeat_age) : '未知') : '已停止')
            : '房间不在列表里（可能已被删除）'
        })
      ]));
      var kv = h('div', { class: 'kv' });
      function row(k, v, mono) {
        if (v === undefined || v === null || v === '') return;
        kv.appendChild(h('div', {}, [h('dt', { text: k }), h('dd', { class: mono ? 'mono' : '', title: String(v), text: String(v) })]));
      }
      row('直播间号', r && r.room_display_id, true);
      row('主播 UID', r && r.anchor_uid, true);
      row('机器人', r && r.bot_name, true);
      row('登录账号', r && (r.account_nick || r.account_uid));
      row('状态', r ? statusText(r) : '');
      row('AI 唤醒词', llm.wake_word);
      row('模型', llm.model);
      /* 保留天数走共享口径：0 = 永久保留（后端 days > 0 才清理）。
       * 以前这里手写 `(x || '—')`，0 会被当成 falsy 显示「— 天」，中文里极易读成「一天」。 */
      row('弹幕记录', feats.danmaku_log_enabled === undefined ? '' :
        (feats.danmaku_log_enabled ? '开启 · ' + ui.fmt.retention(feats.danmaku_retention_days) : '关闭'));
      row('进房欢迎', feats.welcome_enabled === undefined ? '' : (feats.welcome_enabled ? '开启' : '关闭'));
      card.appendChild(kv);

      var acts = h('div', { class: 'acts' });
      if (r && r.status === 'running') {
        acts.appendChild(h('button', {
          class: 'btn', onclick: function () { runRoomAction(r, 'restart'); }
        }, [ui.svg('refresh', 15), '重启']));
        acts.appendChild(h('button', {
          class: 'btn', onclick: function () { runRoomAction(r, 'stop'); }
        }, [ui.svg('stop', 15), '停止']));
      } else if (r) {
        acts.appendChild(h('button', {
          class: 'btn primary', onclick: function () { runRoomAction(r, 'start'); }
        }, [ui.svg('play', 15), '启动机器人']));
      }
      card.appendChild(acts);

      var col = h('div', { class: 'grid', style: { gap: '14px' } }, [card]);
      if (tab === 'ranking' && rank.mode === 'gift' && rank.phase === 'ready' && rank.rows.length) col.appendChild(rankChartCard());
      if (tab === 'ranking' && rank.mode === 'guards' && rank.phase === 'ready' && rank.guards.length) col.appendChild(guardChartCard());
      return col;
    }

    /** 上舰等级分布（纯 DOM 条形，不引图表库） */
    function guardChartCard() {
      var byLevel = { 1: 0, 2: 0, 3: 0 };
      rank.guards.forEach(function (g) {
        var lv = Number(g.guard_level);
        if (byLevel[lv] === undefined) byLevel[lv] = 0;
        byLevel[lv]++;
      });
      var data = [1, 2, 3].filter(function (lv) { return byLevel[lv]; }).map(function (lv) {
        return { label: GUARD_NAMES[lv], value: byLevel[lv] };
      });
      var card = h('div', { class: 'card' });
      card.appendChild(h('div', { class: 'rm-cardhead' }, [
        h('h3', { text: '大航海分布' }),
        h('div', { class: 'sp' }, h('span', { class: 'muted', text: '共 ' + rank.guards.length + ' 次' }))
      ]));
      var box = h('div', { class: 'rm-pad' });
      box.appendChild(ui.bars(data, { compact: true }));
      card.appendChild(box);
      return card;
    }

    /** 排行条形图（纯 DOM，用 ui.bars；不引图表库） */
    function rankChartCard() {
      var card = h('div', { class: 'card' });
      var top = rank.rows.slice(0, 8);
      card.appendChild(h('div', { class: 'rm-cardhead' }, [
        h('h3', { text: '排行分布' }),
        h('div', { class: 'sp' }, h('span', { class: 'muted', text: 'TOP ' + top.length }))
      ]));
      var box = h('div', { class: 'rm-pad' });
      box.appendChild(ui.bars(top.map(function (r) {
        return { label: r.uname || ('UID ' + r.uid), value: Number(r.total) || 0 };
      }), { compact: true, money: true }));
      card.appendChild(box);
      return card;
    }

    function statusText(r) {
      if (r.status === 'running' && r.auth_status === 'needs_login') return '运行中 · 待登录';
      if (r.recent_crash) return '最近崩溃';
      return r.status === 'running' ? '运行中' : '已停止';
    }

    function runRoomAction(r, kind) {
      var label = kind === 'restart' ? '重启' : kind === 'stop' ? '停止' : '启动';
      api.post('/api/rooms/' + encodeURIComponent(r.room_id) + '/' + kind, {}).then(function (res) {
        if (res && res.ok === false) throw new Error('后端返回失败');
        ui.toast('已' + label + '：' + title());
        loadRoom();
      }, function (e) { ui.toast(label + '失败：' + errText(e), 'err'); });
    }

    return {
      html: '<div class="rm-page"></div>',
      mount: function (node) {
        root = node;
        render();
        loadRoom();
        /* 深链直接进「礼物导出」时，先把可导出数据载入 —— 否则该页初始 exp.phase='idle'
         * 只显示一句「先在日历里选日期」，用户会以为没数据（实际是没加载）。
         * 排行视图同理：它自带 idle→loadRanking 的时机，这里只补 export。 */
        if (tab === 'export' && exp.phase === 'idle') loadExport();
      },
      unmount: function () {
        if (timer) { clearInterval(timer); timer = 0; }
        if (drawer) { drawer.close(); drawer = null; }
      }
    };
  }

  AYA.registerPage({
    key: 'room',
    label: '房间控制台',
    group: '监控',
    icon: 'gauge',
    order: 21,
    view: view
  });
})();
