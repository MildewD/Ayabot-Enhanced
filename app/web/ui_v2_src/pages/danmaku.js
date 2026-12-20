/* Ayabot WebUI v2 · 实时弹幕（归属：rooms-dev）
 *
 * 接口（全部带 room_id，与 SPEC.md §3 一致）：
 *   GET /api/rooms                          → 房间下拉
 *   GET /api/danmaku_log?room_id&limit&offset&date_from&date_to&asc&keyword&start_ts&end_ts
 *   GET /api/danmaku_stats?room_id&date_from&date_to&keyword&start_ts&end_ts
 *   GET /api/danmaku_users?room_id&date_from&date_to&keyword&start_ts&end_ts
 *   GET /api/danmaku_sessions?room_id&date_from&date_to&keyword&gap_sec&start_ts&end_ts
 *
 * 真后端 / 预览 mock 的字段名不同（rows/items、content/text、distinct_users/users、
 * hours[{hour,count}]/hourly[]），这里统一在 norm* 里抹平，页面只用抹平后的结构。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var PAGE_SIZE = 100;
  /* 轮询拆两档：后端限流是 60 请求/分/IP（server.py:482），
   * 4 个接口同频轮询会直接撞线（原来 3s × 4 = 80/分 → 429 → 失败了又 3s 重试，形成"断了又好"的循环）。
   * 按数据变化速度拆开：流水/统计变化快（5s），用户列表与场次列表几乎不变（30s）。
   * 稳态 = 60000/5000×2 + 60000/30000×2 = 24 + 4 = 28 次/分，留 32 次余量给切页/改筛选/切房间的即时加载。 */
  var FAST_MS = 5000;      // danmaku_log + danmaku_stats
  var SLOW_MS = 30000;     // danmaku_users + danmaku_sessions
  var SLOW_OFFSET_MS = 2500; // 慢档错开半个档位，避免两个定时器同一瞬间齐发 4 个请求
  var MAX_BACKOFF_MS = 60000; // 撞 429 后的退避上限
  var GAP_CHOICES = [
    { value: '1800', label: '间隔 30 分钟切一场' },
    { value: '7200', label: '间隔 2 小时切一场' },
    { value: '14400', label: '间隔 4 小时切一场（默认）' }
  ];

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;

    var root = null, timer = 0;
    var rooms = [];
    var phase = 'loading';        // loading | ready | error
    var err = '';
    var roomId = '';
    var flt = { dates: [], keyword: '', gap: '14400', session: -1 };
    var cal = { open: false, dates: [] };       // dates = 后端回的有弹幕日期（日历上打点）
    var stat = { phase: 'idle', data: null };
    var users = [];
    var sessions = [];
    var feed = { phase: 'idle', err: '', rows: [], total: 0, offset: 0, live: true, busy: false };
    /* 页面骨架只建一次（buildReady），轮询只更新数据区：
       els 存各处容器节点，避免每次刷新 ui.clear(root) 把输入框/日历/滚动位置一起清掉。 */
    var els = null;
    var feedSig = '';
    var sessSig = '';

    /* ── 小工具 ───────────────────────────────────────────────── */
    function errText(e) { return (e && (e.message || String(e))) || '未知错误'; }

    /** 多选日期 → 后端只认区间，取最早/最晚（界面里写明） */
    function dateFrom() { return flt.dates.length ? flt.dates.slice().sort()[0] : ''; }
    function dateTo() { var s = flt.dates.slice().sort(); return s.length ? s[s.length - 1] : ''; }

    function tsRange() {
      if (flt.session >= 0 && sessions[flt.session]) {
        return { st: String(sessions[flt.session].start), en: String(sessions[flt.session].end) };
      }
      return { st: '', en: '' };
    }

    function baseParams() {
      var r = tsRange();
      return {
        room_id: roomId, date_from: dateFrom(), date_to: dateTo(), keyword: flt.keyword,
        start_ts: r.st, end_ts: r.en
      };
    }

    function rowsOf(res) {
      var rows = (res && (res.rows || res.items)) || [];
      return rows.map(function (r) {
        return {
          id: r.id, ts: r.ts, uid: r.uid, uname: r.uname,
          text: r.content !== undefined && r.content !== null ? r.content : (r.text || r.msg || '')
        };
      });
    }

    function hoursOf(res) {
      var s = (res && res.stats) || null;
      var out = [];
      for (var i = 0; i < 24; i++) out.push(0);
      var src = s && (s.hours || s.hourly);
      if (!Array.isArray(src)) return out;
      if (src.length === 24 && typeof src[0] === 'number') return src.map(function (n) { return Number(n) || 0; });
      src.forEach(function (x) {
        var hh = Number(x.hour !== undefined ? x.hour : x.h);
        var c = Number(x.count !== undefined ? x.count : x.c);
        if (hh >= 0 && hh < 24) out[hh] = c || 0;
      });
      return out;
    }

    function statsOf(res) {
      var s = (res && res.stats) || null;
      if (!s) return null;
      var top = (s.top_users || s.top || []).map(function (t) {
        return { uid: t.uid, uname: t.uname, count: Number(t.count !== undefined ? t.count : (t.n || 0)) };
      });
      return {
        total: Number(s.total || 0),
        users: Number(s.distinct_users !== undefined ? s.distinct_users : (s.users || 0)),
        top: top,
        hours: hoursOf(res)
      };
    }

    function usersOf(res) {
      var list = (res && (res.users || res.items)) || [];
      return list.map(function (u) {
        return { uid: u.uid, uname: u.uname, count: Number(u.count !== undefined ? u.count : (u.n || 0)) };
      });
    }

    function sessionsOf(res) {
      var list = (res && res.sessions) || [];
      return list.map(function (s, i) {
        return { index: s.index === undefined ? i : s.index, start: s.start, end: s.end, count: Number(s.count || 0) };
      });
    }

    /* 轮询：快档（流水 + 统计）与慢档（用户 + 场次）分开，页面不可见时整体暂停。
     * 撞到 429 时不再按原频率硬撞 —— 就地降速（退避）并只提示一次。 */
    var fastTimer = 0, slowTimer = 0;
    var backoffMs = 0;          // >0 表示正处于降速状态
    var warned429 = false;

    function canPoll() {
      return feed.live && !document.hidden;
    }

    function stopTimer() {
      if (fastTimer) { clearInterval(fastTimer); fastTimer = 0; }
      if (slowTimer) { clearInterval(slowTimer); slowTimer = 0; }
    }

    /** 快档间隔：正常 FAST_MS；降速期间取退避值（上限 MAX_BACKOFF_MS） */
    function fastDelay() { return backoffMs || FAST_MS; }

    function ensureTimer() {
      stopTimer();
      if (!canPoll()) return;
      fastTimer = setInterval(function () { if (canPoll()) loadFast(true); }, fastDelay());
      slowTimer = setInterval(function () { if (canPoll()) loadSlow(); }, SLOW_MS);
      /* 起步也错开：立刻拉一次快档（用户正看着），慢档延后半个档位 */
      setTimeout(function () { if (canPoll()) loadSlow(); }, SLOW_OFFSET_MS);
    }

    /** 撞限流：降速 + 只提示一次，避免用户看到"断了又恢复"的循环却不知原因 */
    function onRateLimited(e) {
      if (!e || e.code !== 429) return false;
      backoffMs = Math.min(backoffMs ? backoffMs * 2 : FAST_MS * 2, MAX_BACKOFF_MS);
      if (!warned429) {
        warned429 = true;
        ui.toast('刷新太频繁，已自动降速到每 ' + Math.round(backoffMs / 1000) + ' 秒一次', 'warn');
      }
      if (fastTimer) ensureTimer();
      return true;
    }

    /** 恢复：某次请求成功后逐步回到正常频率 */
    function onOk() {
      if (!backoffMs) return;
      backoffMs = 0;
      warned429 = false;
      if (fastTimer || slowTimer) ensureTimer();
    }

    /* ── 数据 ─────────────────────────────────────────────────── */
    function loadRooms() {
      phase = 'loading'; render();
      api.get('/api/rooms').then(function (res) {
        rooms = (res && res.rooms) || [];
        var keep = null;
        rooms.forEach(function (r) { if (String(r.room_id) === roomId) keep = r; });
        if (!keep && rooms.length) roomId = String(rooms[0].room_id);
        phase = 'ready';
        render();
        if (roomId) { loadAll(); loadDates(); }
      }, function (e) {
        phase = 'error'; err = errText(e); render();
      });
    }

    function loadAll(silent) {
      if (!roomId) return;
      loadFast(silent);
      loadSlow();
    }

    /** 快档：弹幕流水 + 统计（实时感靠这两个） */
    function loadFast(silent) {
      if (!roomId) return;
      loadStats(silent);
      loadFeed(silent);
    }

    /** 慢档：用户下拉与场次下拉（几乎不变，30s 一次就够） */
    function loadSlow() {
      if (!roomId) return;
      loadUsers();
      loadSessions();
    }

    /** 有弹幕的日期（用于日历打点），房间作用域接口，返回裸数组 */
    function loadDates() {
      if (!roomId) return;
      api.get('/api/rooms/' + encodeURIComponent(roomId) + '/danmaku/dates').then(function (res) {
        cal.dates = Array.isArray(res) ? res : ((res && res.dates) || []);
        if (els && els.calPanel) paintCalendarHint();
      }, function () { cal.dates = []; });
    }

    function loadStats(silent) {
      if (!silent) { stat.phase = 'loading'; paintStats(); }
      api.get('/api/danmaku_stats', baseParams()).then(function (res) {
        stat.data = statsOf(res);
        stat.phase = 'ready'; paintStats(); onOk();
      }, function (e) {
        /* 限流时保留上一次的数据，别把页面清成错误态（那正是用户看到的"断开"） */
        if (onRateLimited(e)) return;
        stat.phase = 'error'; stat.data = null; paintStats();
      });
    }

    function loadUsers() {
      api.get('/api/danmaku_users', baseParams()).then(function (res) {
        users = usersOf(res); paintTop();
      }, function (e) { if (onRateLimited(e)) return; users = []; paintTop(); });
    }

    function loadSessions() {
      var p = baseParams();
      p.gap_sec = flt.gap;
      api.get('/api/danmaku_sessions', p).then(function (res) {
        sessions = sessionsOf(res);
        if (flt.session >= sessions.length) flt.session = -1;
        paintSessions();
      }, function () { sessions = []; paintSessions(); });
    }

    function loadFeed(silent) {
      if (!silent) { feed.phase = 'loading'; paintFeed(); }
      feed.busy = true;
      var p = baseParams();
      p.limit = PAGE_SIZE;
      p.offset = feed.offset;
      p.asc = 0;
      api.get('/api/danmaku_log', p).then(function (res) {
        feed.rows = rowsOf(res);
        feed.total = Number((res && res.total) || feed.rows.length);
        feed.phase = 'ready'; feed.err = ''; feed.busy = false;
        paintFeed();
      }, function (e) {
        feed.phase = 'error'; feed.err = errText(e); feed.busy = false; paintFeed();
      });
    }

    /* ── 渲染 ───────────────────────────────────────────────────
     * 关键：骨架只建一次（buildReady），轮询回来只调 paint* 改数据区。
     * 以前每次轮询都 ui.clear(root) 重画整页，正在输入的关键词、日历、
     * 列表滚动位置全被清掉 —— 直播中根本没法操作。 */
    function render() {
      if (!root) return;
      if (phase !== 'ready' || !rooms.length) {
        ui.clear(root);
        els = null;
        root.appendChild(head());
        if (phase === 'loading') { root.appendChild(ui.skeleton(4)); return; }
        if (phase === 'error') {
          root.appendChild(ui.empty('房间列表加载失败', err, h('button', { class: 'btn sm', text: '重试', onclick: loadRooms })));
          return;
        }
        root.appendChild(ui.empty('还没有房间', '弹幕记录按房间存放，先在「房间机架」建一个房间。',
          h('button', { class: 'btn primary', text: '去房间机架', onclick: gotoRooms })));
        return;
      }
      /* 房间变了才重建骨架；否则只刷新数据区 */
      if (!els || els.roomId !== roomId) buildReady();
      paintAll();
    }

    function buildReady() {
      ui.clear(root);
      feedSig = ''; sessSig = '';
      var e = { roomId: roomId };
      els = e;

      root.appendChild(head());

      /* 筛选卡：整张卡只在骨架里建一次，之后永不重建 */
      var filterCard = h('div', { class: 'card', style: { marginBottom: '14px' } });
      filterCard.appendChild(filters(e));
      e.filterCard = filterCard;
      e.calWrap = h('div', {});
      filterCard.appendChild(e.calWrap);
      root.appendChild(filterCard);

      e.stats = h('div', { class: 'grid g-4 rm-stats' });
      root.appendChild(e.stats);

      /* 弹幕流水卡 */
      var feedCard = h('div', { class: 'card' });
      e.feedBadge = ui.badge(feed.live ? '实时' : '已暂停', feed.live ? 'ok' : '');
      e.feedTotal = h('span', { class: 'muted' });
      feedCard.appendChild(h('div', { class: 'rm-cardhead' }, [
        h('h3', { text: '弹幕流水' }),
        h('div', { class: 'sp' }, [
          e.feedBadge, e.feedTotal,
          h('button', { class: 'btn sm', onclick: function () { loadFeed(); } }, [ui.svg('refresh', 14), '刷新'])
        ])
      ]));
      e.feedBody = h('div', {});
      feedCard.appendChild(e.feedBody);

      /* 右栏两张卡：只换内容区 */
      var hoursCardEl = h('div', { class: 'card' });
      hoursCardEl.appendChild(h('div', { class: 'rm-cardhead' }, [
        h('h3', { text: '逐小时分布' }),
        h('div', { class: 'sp' }, h('span', { class: 'muted', text: '0 – 23 时' }))
      ]));
      e.hours = h('div', {});
      hoursCardEl.appendChild(e.hours);

      var topCardEl = h('div', { class: 'card' });
      topCardEl.appendChild(h('div', { class: 'rm-cardhead' }, [
        h('h3', { text: 'TOP 发言者' }),
        h('div', { class: 'sp' }, h('span', { class: 'muted', text: users.length ? ui.fmt.num(users.length) + ' 位用户' : '' }))
      ]));
      e.top = h('div', {});
      topCardEl.appendChild(e.top);

      var side = h('div', { class: 'grid', style: { gap: '14px' } }, [hoursCardEl, topCardEl]);
      root.appendChild(h('div', { class: 'grid g-main' }, [feedCard, side]));

      paintCalendar();
    }

    function paintAll() {
      paintStats();
      paintFeed();
      paintHours();
      paintTop();
      paintSessions();
    }

    function gotoRooms() {
      if (ctx && typeof ctx.go === 'function') { ctx.go('rooms'); return; }
      location.hash = '#/rooms';
    }

    function roomName() {
      for (var i = 0; i < rooms.length; i++) {
        if (String(rooms[i].room_id) === roomId) return rooms[i].room_name || rooms[i].bot_name || roomId;
      }
      return roomId || '—';
    }

    function head() {
      return h('div', { class: 'rm-head' }, [
        h('div', {}, [
          h('h2', { text: '实时弹幕' }),
          h('p', { class: 'rm-sub', text: '按房间看弹幕流水与分布。可以按日期、关键词筛选，也可以直接跳到某一场直播看。' })
        ]),
        h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', onclick: function () { loadAll(); } }, [ui.svg('refresh', 15), '刷新']),
          ui.switch(feed.live, function (on) {
            feed.live = on; ensureTimer();
            if (els && els.feedBadge) {
              els.feedBadge.textContent = on ? '实时' : '已暂停';
              els.feedBadge.className = 'badge' + (on ? ' ok' : '');
            }
            if (on) loadAll(true);
          }, '实时刷新')
        ])
      ]);
    }

    function filters(e) {
      var sel = ui.select(rooms.map(function (r) {
        return { value: String(r.room_id), label: (r.room_name || r.bot_name || r.room_id) + ' · ' + r.room_id };
      }), roomId);
      sel.className = 'inp';
      sel.addEventListener('change', function () {
        roomId = sel.value;
        flt.session = -1;
        flt.dates = [];
        feed.offset = 0;
        render();           // 换房间：重建骨架
        loadAll();
        loadDates();
      });

      var kw = ui.input({ class: 'inp kw', placeholder: '关键词（用户或内容）', value: flt.keyword });
      e.kwInput = kw;

      var sess = ui.select([{ value: '-1', label: '全部时间（不按场次）' }].concat(sessions.map(function (s, i) {
        return { value: String(i), label: sessionLabel(s, i) };
      })), String(flt.session));
      e.sessSel = sess;
      sess.addEventListener('change', function () {
        flt.session = Number(sess.value);
        feed.offset = 0;
        loadAll();
      });

      var gap = ui.select(GAP_CHOICES, flt.gap);
      e.gapSel = gap;
      gap.addEventListener('change', function () { flt.gap = gap.value; loadSessions(); });

      function apply() {
        flt.keyword = String(kw.value || '').trim();
        flt.session = -1; feed.offset = 0;
        if (e.sessSel) e.sessSel.value = '-1';
        loadAll();
      }
      kw.addEventListener('keydown', function (ev) { if (ev.key === 'Enter') apply(); });

      var dateBtn = h('button', {
        class: 'btn sm ghost',
        onclick: function () { cal.open = !cal.open; paintCalendar(); }
      }, [ui.svg('clock', 14)]);
      e.dateBtn = dateBtn;

      var bar = h('div', { class: 'rm-cardhead' }, [
        h('span', { class: 'lbl', text: '房间' }), sel,
        kw,
        h('button', { class: 'btn sm', onclick: apply }, [ui.svg('search', 14), '筛选']),
        dateBtn,
        h('span', { class: 'grow' }),
        h('span', { class: 'lbl', text: '按场次' }), sess,
        gap,
        h('button', { class: 'btn sm', onclick: exportCsv }, [ui.svg('down', 14), '导出弹幕']),
        h('button', { class: 'btn sm danger', onclick: clearDanmaku }, [ui.svg('x', 14), '清空记录'])
      ]);
      return bar;
    }

    function paintCalendar() {
      if (!els || !els.dateBtn) return;
      var label = cal.open ? '收起日历' : ('选日期' + (flt.dates.length ? ' · ' + flt.dates.length + ' 天' : ''));
      var btn = els.dateBtn;
      while (btn.firstChild) btn.removeChild(btn.firstChild);
      btn.appendChild(ui.svg('clock', 14));
      btn.appendChild(document.createTextNode(label));

      ui.clear(els.calWrap);
      if (cal.open) els.calWrap.appendChild(calendarPanel());
    }

    function paintCalendarHint() {
      if (!els || !els.calWrap) return;
      if (cal.open) paintCalendar();   // 有数据日期打点变了，重画日历面板
    }

    /** 日期多选（共享 AYA.ui.calendar）＋ 有数据的日期打点；后端只认区间，取首尾 */
    function calendarPanel() {
      var box = h('div', { class: 'rm-pad rm-calpanel' });
      box.appendChild(h('p', { class: 'rm-hint', style: { marginBottom: '10px' }, text: dateHint() }));
      var c = ui.calendar({
        value: flt.dates,
        hasData: function (d) { return cal.dates.indexOf(d) >= 0; },
        onDone: function (list) {
          flt.dates = list; flt.session = -1; feed.offset = 0;
          if (els && els.sessSel) els.sessSel.value = '-1';
          paintCalendar();
          loadAll();
        }
      });
      box.appendChild(c.node);
      box.appendChild(h('div', { class: 'btnrow', style: { marginTop: '10px' } }, [
        h('button', {
          class: 'btn sm ghost', onclick: function () {
            flt.dates = []; flt.session = -1; feed.offset = 0;
            if (els && els.sessSel) els.sessSel.value = '-1';
            paintCalendar(); loadAll();
          }
        }, '清除日期'),
        h('button', {
          class: 'btn sm ghost', onclick: function () {
            flt.dates = cal.dates.slice(); flt.session = -1; feed.offset = 0;
            if (els && els.sessSel) els.sessSel.value = '-1';
            paintCalendar(); loadAll();
          }
        }, '全选有记录的日期')
      ]));
      return box;
    }

    function dateHint() {
      if (!flt.dates.length) return '未选日期 = 全部时间（蓝点 = 这天有弹幕记录）';
      var s = flt.dates.slice().sort();
      return '已选 ' + s.length + ' 天 · 查询与导出按 ' + s[0] + ' ~ ' + s[s.length - 1] + ' 区间取数';
    }

    /** 导出弹幕：后端只认日期区间，CSV 由后端生成，直接下载 */
    function exportCsv() {
      var url = '/api/rooms/' + encodeURIComponent(roomId) + '/danmaku/export' +
        api.qs({ date_from: dateFrom(), date_to: dateTo(), asc: 1 });
      var name = 'danmaku_' + roomId + (flt.dates.length ? '_' + dateFrom() + '_' + dateTo() : '') + '.csv';
      api.download(url, name).then(function () {
        ui.toast('弹幕已开始下载（' + (flt.dates.length ? '已选日期区间' : '全部时间') + '）');
      }, function (e) { ui.toast('导出失败：' + errText(e), 'err'); });
    }

    /** 清空弹幕记录：不可恢复，走二次确认 */
    function clearDanmaku() {
      var scope = flt.dates.length
        ? '已选 ' + flt.dates.length + ' 天（' + dateFrom() + ' ~ ' + dateTo() + '）'
        : '这个房间的全部';
      ui.confirm({
        title: '清空弹幕记录',
        body: '将删除' + scope + '弹幕记录，不可恢复；送礼与盲盒数据不受影响。',
        hint: '想留档的话先点「导出弹幕」。',
        okText: '确认清空',
        danger: true
      }).then(function (ok) {
        if (!ok) return;
        var url = '/api/rooms/' + encodeURIComponent(roomId) + '/danmaku/clear' +
          api.qs({ date_from: dateFrom(), date_to: dateTo() });
        api.del(url).then(function (res) {
          ui.toast('已清空弹幕记录' + (res && res.deleted !== undefined ? '：删除 ' + res.deleted + ' 条' : ''));
          feed.offset = 0;
          loadAll();
          loadDates();
        }, function (e) { ui.toast('清空失败：' + errText(e), 'err'); });
      });
    }

    function sessionLabel(s, i) {
      function d(t) {
        var dt = new Date(Number(t) * 1000);
        function p(x) { return x < 10 ? '0' + x : String(x); }
        return p(dt.getMonth() + 1) + '-' + p(dt.getDate()) + ' ' + p(dt.getHours()) + ':' + p(dt.getMinutes());
      }
      return '第 ' + (i + 1) + ' 场 · ' + d(s.start) + ' → ' + d(s.end) + ' · ' + ui.fmt.num(s.count) + ' 条';
    }

    function statTile(label, value, note, bad) {
      return h('div', { class: 'stat' }, [
        h('span', { text: label }),
        h('b', { class: 'num', text: value }),
        h('i', { class: bad ? 'down' : '', text: note || '' })
      ]);
    }

    function paintStats() {
      if (!els || !els.stats) return;
      var s = stat.data;
      var peak = { hour: -1, count: 0 };
      if (s) s.hours.forEach(function (c, i) { if (c > peak.count) peak = { hour: i, count: c }; });
      ui.clear(els.stats);
      els.stats.appendChild(statTile('弹幕总数', s ? ui.fmt.num(s.total) : '—', s && s.total ? '当前筛选范围内' : '这个筛选没有记录'));
      els.stats.appendChild(statTile('去重用户', s ? ui.fmt.num(s.users) : '—', s ? (s.users ? '发过言的人数' : '还没有人发言') : '统计读取中'));
      els.stats.appendChild(statTile('场次', sessions.length ? ui.fmt.num(sessions.length) : '—', sessions.length ? '按间隔自动切分' : '这个范围内没有场次'));
      els.stats.appendChild(statTile('峰值时段', s && peak.hour >= 0 ? peak.hour + ':00' : '—', s && peak.count ? '这一小时 ' + ui.fmt.num(peak.count) + ' 条' : '暂无分布数据'));
    }

    function paintFeed() {
      if (!els || !els.feedBody) return;
      els.feedTotal.textContent = feed.total ? '共 ' + ui.fmt.num(feed.total) + ' 条' : '';
      /* 数据没变就不重画：避免 5 秒一次的无谓重绘打断阅读/滚动 */
      var sig = feed.phase + '|' + feed.offset + '|' + feed.total + '|' + (feed.err || '') + '|' +
        feed.rows.map(function (r) { return r.id; }).join(',') + '|' + flt.keyword;
      if (sig === feedSig) return;
      feedSig = sig;

      var oldStream = els.feedBody.querySelector('.rm-stream');
      var oldScroll = oldStream ? oldStream.scrollTop : 0;
      var oldHeight = oldStream ? oldStream.scrollHeight : 0;

      ui.clear(els.feedBody);
      if (feed.phase === 'loading') { els.feedBody.appendChild(ui.skeleton(6)); return; }
      if (feed.phase === 'error') {
        els.feedBody.appendChild(ui.empty('弹幕加载失败', feed.err, h('button', { class: 'btn sm', text: '重试', onclick: function () { loadFeed(); } })));
        return;
      }
      if (!feed.rows.length) {
        els.feedBody.appendChild(ui.empty('这个筛选下没有弹幕', '换个日期或关键词；也可能这个房间还没开播过。',
          h('button', {
            class: 'btn sm', text: '清空筛选',
            onclick: function () {
              flt.dates = []; flt.keyword = ''; flt.session = -1; feed.offset = 0;
              if (els.kwInput) els.kwInput.value = '';
              if (els.sessSel) els.sessSel.value = '-1';
              paintCalendar();
              loadAll();
            }
          })));
        return;
      }
      var stream = h('div', { class: 'rm-stream' });
      feed.rows.forEach(function (r) { stream.appendChild(dmRow(r)); });
      els.feedBody.appendChild(stream);
      els.feedBody.appendChild(pager());

      /* 还原滚动位置；新弹幕插到顶部导致内容下移时，补偿差值保持视觉不跳 */
      if (oldScroll > 0) {
        var delta = stream.scrollHeight - oldHeight;
        stream.scrollTop = Math.max(0, oldScroll + (delta > 0 ? delta : 0));
      }
    }

    function dmRow(r) {
      return h('div', { class: 'rm-dm' }, [
        h('span', { class: 't', text: ui.fmt.time(r.ts) }),
        h('span', { class: 'u', title: (r.uname || '') + ' · UID ' + r.uid, text: r.uname || ('UID ' + r.uid) }),
        h('span', { class: 'c' }, highlight(r.text, flt.keyword))
      ]);
    }

    /** 关键词高亮：只用文本节点，不拼 HTML，避免弹幕内容注入 */
    function highlight(text, kw) {
      var s = String(text === undefined || text === null ? '' : text);
      if (!kw) return [document.createTextNode(s)];
      var low = s.toLowerCase(), k = kw.toLowerCase();
      var out = [], i = 0;
      while (i < s.length) {
        var at = low.indexOf(k, i);
        if (at < 0) { out.push(document.createTextNode(s.slice(i))); break; }
        if (at > i) out.push(document.createTextNode(s.slice(i, at)));
        out.push(h('mark', { text: s.slice(at, at + kw.length) }));
        i = at + kw.length;
      }
      return out;
    }

    function pager() {
      var from = feed.total ? feed.offset + 1 : 0;
      var to = feed.offset + feed.rows.length;
      return h('div', { class: 'rm-pager' }, [
        h('span', { class: 'muted', text: from + '–' + to + (feed.total ? ' / ' + ui.fmt.num(feed.total) : '') }),
        h('span', { class: 'grow' }),
        h('button', {
          class: 'btn sm', disabled: feed.offset <= 0,
          onclick: function () { feed.offset = Math.max(0, feed.offset - PAGE_SIZE); loadFeed(); }
        }, [ui.svg('left', 14), '上一页']),
        h('button', {
          class: 'btn sm', disabled: feed.total ? (to >= feed.total) : (feed.rows.length < PAGE_SIZE),
          onclick: function () { feed.offset += PAGE_SIZE; loadFeed(); }
        }, ['下一页', ui.svg('right', 14)])
      ]);
    }

    function paintHours() {
      if (!els || !els.hours) return;
      ui.clear(els.hours);
      if (stat.phase === 'loading' && !stat.data) { els.hours.appendChild(ui.skeleton(2)); return; }
      if (!stat.data) {
        els.hours.appendChild(ui.empty('还没有分布数据', '选个有弹幕的日期看看'));
        return;
      }
      var hours = stat.data.hours || [];
      var max = Math.max.apply(null, hours.concat([1]));
      var box = h('div', { class: 'rm-hours' });
      hours.forEach(function (c, i) {
        var pct = Math.round((c / max) * 100);
        box.appendChild(h('div', {
          class: 'rm-hour' + (c > 0 ? ' on' : '') + (c === max && c > 0 ? ' peak' : ''),
          title: i + ' 时 · ' + ui.fmt.num(c) + ' 条'
        }, [
          /* 只给够高的柱子标数值，避免 24 小时全标时数字挤成一团 */
          h('em', { text: c && pct >= 40 ? String(c) : '' }),
          h('i', { style: { height: Math.max(pct, c > 0 ? 4 : 2) + '%' } }),
          h('span', { text: i % 3 === 0 ? String(i) : '' })
        ]));
      });
      els.hours.appendChild(box);
    }

    function paintTop() {
      if (!els || !els.top) return;
      ui.clear(els.top);
      if (stat.phase === 'loading' && !stat.data) { els.top.appendChild(ui.skeleton(3)); return; }
      var top = (stat.data && stat.data.top && stat.data.top.length ? stat.data.top : users).slice(0, 10);
      if (!top.length) {
        els.top.appendChild(ui.empty('还没有发言记录', '这个筛选范围内没有人发过弹幕'));
        return;
      }
      var list = h('div', { class: 'rm-pad' });
      list.appendChild(ui.bars(top.map(function (u) {
        return { label: u.uname || ('UID ' + u.uid), value: u.count };
      }), { compact: true }));
      els.top.appendChild(list);
      els.top.appendChild(h('p', { class: 'rm-note', text: '点「筛选」旁边的关键词框可以搜某个人的发言' }));
    }

    /** 场次下拉的选项跟着 sessions 变；重建 option 但保留当前选中项 */
    function paintSessions() {
      if (!els || !els.sessSel) return;
      var sig = JSON.stringify(sessions) + '|' + flt.session;
      if (sig === sessSig) return;
      sessSig = sig;
      var sel = els.sessSel;
      var cur = String(flt.session);
      while (sel.firstChild) sel.removeChild(sel.firstChild);
      sel.appendChild(h('option', { value: '-1', text: '全部时间（不按场次）' }));
      sessions.forEach(function (s, i) {
        sel.appendChild(h('option', { value: String(i), text: sessionLabel(s, i) }));
      });
      sel.value = cur;
      paintStats();   // 「场次」数字在统计条里
    }

    return {
      html: '<div class="rm-page"></div>',
      mount: function (node) {
        root = node;
        render();
        loadRooms();
        ensureTimer();
      },
      unmount: function () { stopTimer(); els = null; }
    };
  }

  AYA.registerPage({
    key: 'danmaku',
    label: '实时弹幕',
    group: '监控',
    icon: 'chat',
    order: 22,
    view: view
  });
})();
