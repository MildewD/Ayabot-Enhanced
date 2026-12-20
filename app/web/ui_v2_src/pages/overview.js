/* Ayabot-Enhanced WebUI v2 · 运行总览
 * 归属：shell-dev。数据来自 GET /api/rooms、GET /api/danmaku_stats，
 * 收益取各房间今日排行榜 total_profit（GET /api/rooms/{id}/ranking），
 * 常用开关摘要取 GET /api/general_config。
 */
(function () {
  'use strict';

  var AYA = window.AYA;
  if (!AYA || !AYA.ui || !AYA.registerPage) return;

  var ui = AYA.ui;
  var h = ui.h;
  var fmt = ui.fmt;

  var REFRESH_MS = 30000;      // 自动刷新间隔
  var MAX_RANKING_ROOMS = 8;   // 今日收益最多查几个房间，避免一次打太多请求
  var STALE_SEC = 90;          // 心跳超过多久算异常

  var FILTERS = [
    { key: 'all', label: '全部' },
    { key: 'running', label: '运行中' },
    { key: 'attention', label: '需要处理' },
    { key: 'stopped', label: '已停止' }
  ];

  /* ── 小工具 ─────────────────────────────────────────────────── */
  function text(v) { return v === undefined || v === null || v === '' ? '—' : String(v); }

  function shortUid(uid) {
    var s = String(uid || '');
    if (!s) return '';
    return s.length > 8 ? s.slice(0, 4) + '…' + s.slice(-4) : s;
  }

  function roomName(r) { return r.room_name || r.bot_name || ('房间 ' + r.room_id); }

  function isRunning(r) { return r.status === 'running'; }

  function needsAttention(r) {
    return r.auth_status === 'needs_login' || !!r.recent_crash || !isRunning(r)
      || (isRunning(r) && (r.heartbeat_age === undefined || r.heartbeat_age > STALE_SEC));
  }

  function statusChip(r) {
    var map = {
      running: { cls: 'live', txt: '运行中' },
      stopped: { cls: 'off', txt: '已停止' },
      starting: { cls: 'warn', txt: '启动中' },
      error: { cls: 'bad', txt: '异常' }
    };
    var m = map[r.status] || { cls: 'idle', txt: text(r.status) };
    if (r.status === 'running' && r.auth_status === 'needs_login') { m = { cls: 'warn', txt: '运行中 · 待登录' }; }
    else if (r.status === 'running' && r.recent_crash) { m = { cls: 'bad', txt: '运行中 · 刚崩溃' }; }
    else if (r.status === 'running' && (r.heartbeat_age === undefined || r.heartbeat_age > STALE_SEC)) { m = { cls: 'warn', txt: '运行中 · 心跳异常' }; }
    return h('span', { class: 'state ' + m.cls, text: m.txt });
  }

  function queueCapOf(cfg, runningCount) {
    var per = cfg && cfg.rate_limit && Number(cfg.rate_limit.max_queue_size);
    if (!isFinite(per) || per <= 0) per = 50;
    return per * Math.max(1, runningCount);
  }

  function crashNote(info) {
    if (!info) return '无可用的崩溃详情';
    var bits = [];
    if (info.reason) bits.push(String(info.reason));
    if (info.exit_code !== undefined && info.exit_code !== null) bits.push('退出码 ' + info.exit_code);
    if (info.ts) bits.push(fmt.date(info.ts) + ' ' + fmt.time(info.ts));
    return bits.join(' · ') || '无可用的崩溃详情';
  }

  /* ── 数据加载 ───────────────────────────────────────────────── */
  function sumProfit(ranking) {
    if (!ranking || !ranking.length) return 0;
    var s = 0, hit = false;
    ranking.forEach(function (row) {
      var v = Number(row && row.total_profit);
      if (isFinite(v)) { s += v; hit = true; }
    });
    return hit ? s : 0;
  }

  function load(ctx) {
    var day = fmt.today();
    return ctx.api.get('/api/rooms').then(function (res) {
      var rooms = (res && res.rooms) || [];
      var running = rooms.filter(isRunning).slice(0, MAX_RANKING_ROOMS);
      var moneyJobs = running.map(function (r) {
        return ctx.api.get('/api/rooms/' + encodeURIComponent(r.room_id) + '/ranking', {
          rStart: day, rEnd: day, rType: 'all'
        }).then(function (d) { return sumProfit(d && d.ranking); }, function () { return null; });
      });
      return Promise.all([
        Promise.all(moneyJobs),
        ctx.api.get('/api/danmaku_stats', { date_from: day, date_to: day })
          .then(function (d) { return (d && d.stats) || null; }, function () { return null; }),
        ctx.api.get('/api/general_config')
          .then(function (d) { return d || null; }, function () { return null; })
      ]).then(function (out) {
        var profits = out[0] || [];
        var got = profits.filter(function (v) { return v !== null; });
        return {
          rooms: rooms,
          profit: got.length ? got.reduce(function (a, b) { return a + b; }, 0) : null,
          profitRooms: got.length,
          stats: out[1],
          cfg: out[2],
          at: Date.now()
        };
      });
    });
  }

  /* ── 视图片段 ───────────────────────────────────────────────── */
  function kpiRow(data) {
    var rooms = data.rooms;
    var running = rooms.filter(isRunning);
    var queued = 0, hasQueued = false;
    running.forEach(function (r) {
      var q = r.heartbeat && Number(r.heartbeat.queued);
      if (isFinite(q)) { queued += q; hasQueued = true; }
    });
    var cap = queueCapOf(data.cfg, running.length);
    var qPct = Math.min(100, Math.round((queued / cap) * 100));
    var stopped = rooms.length - running.length;

    var money = data.profit === null ? '—' : fmt.money(data.profit);
    var moneySub = data.profit === null
      ? (running.length ? '今日排行榜没有返回数据' : '没有运行中的房间')
      : data.profitRooms + ' 个房间的今日礼物收益';

    var danTotal = data.stats ? data.stats.total : null;
    var danSub = data.stats
      ? (data.stats.users ? '去重 ' + fmt.num(data.stats.users) + ' 人发言' : '今日累计记录')
      : '暂无弹幕统计';

    return h('section', { class: 'grid g-4 ov-kpi' }, [
      h('div', { class: 'stat' }, [
        h('span', { text: '今日收益' }),
        h('b', { class: 'num', text: money }),
        h('i', { class: data.profit === null ? '' : 'up', text: moneySub })
      ]),
      h('div', { class: 'stat' }, [
        h('span', { text: '在线房间' }),
        h('b', { class: 'num', text: running.length + ' / ' + rooms.length }),
        h('i', { text: stopped ? stopped + ' 个未运行' : (rooms.length ? '全部在跑' : '还没有房间') })
      ]),
      h('div', { class: 'stat' }, [
        h('span', { text: '今日弹幕' }),
        h('b', { class: 'num', text: danTotal === null ? '—' : fmt.num(danTotal) }),
        h('i', { text: danSub })
      ]),
      h('div', { class: 'stat' }, [
        h('span', { text: '发送队列' }),
        h('b', { class: 'num', text: hasQueued ? queued + ' / ' + cap : '—' }),
        h('i', {
          class: qPct > 70 ? 'down' : (hasQueued ? 'up' : ''),
          text: hasQueued ? (qPct > 70 ? '排队偏多 ' + qPct + '%' : '通畅 ' + qPct + '%') : '心跳未上报队列'
        })
      ])
    ]);
  }

  function rackCard(data, view) {
    var card = h('section', { class: 'card ov-rack' });
    var seg = h('div', { class: 'seg' });
    FILTERS.forEach(function (f) {
      seg.appendChild(h('button', {
        class: view.filter === f.key ? 'on' : '', type: 'button', text: f.label,
        onclick: function () { view.filter = f.key; paint(); syncSeg(); }
      }));
    });
    function syncSeg() {
      Array.prototype.forEach.call(seg.children, function (b, i) {
        b.className = FILTERS[i].key === view.filter ? 'on' : '';
      });
    }

    var stamp = h('span', { class: 'ov-stamp', text: '更新于 ' + fmt.time(data.at) });
    var body = h('div', { class: 'ov-rack-body' });

    card.appendChild(h('header', {}, [
      h('h2', { text: '房间机架' }),
      stamp,
      h('div', { class: 'sp' }, [
        seg,
        h('button', {
          class: 'btn sm', type: 'button', title: '重新读取',
          onclick: function (e) { e.currentTarget.disabled = true; view.reload(); }
        }, [ui.svg('refresh', 13), h('span', { text: '刷新' })])
      ])
    ]));
    card.appendChild(body);

    function rows() {
      return data.rooms.filter(function (r) {
        if (view.filter === 'running') return isRunning(r);
        if (view.filter === 'stopped') return !isRunning(r);
        if (view.filter === 'attention') return needsAttention(r);
        return true;
      });
    }

    function paint() {
      var list = rows();
      ui.clear(body);
      if (!data.rooms.length) {
        body.appendChild(ui.empty('还没有房间', '先到「房间机架」新建一个房间，再回来这里看运行情况。',
          h('button', {
            class: 'btn primary', type: 'button', text: '去新建房间',
            onclick: function () { view.ctx.go('rooms'); }
          })));
        return;
      }
      if (!list.length) {
        body.appendChild(ui.empty('这个筛选下没有房间', '换个筛选条件，或先处理上面列出的异常项。'));
        return;
      }
      var cols = [
        {
          key: 'room', label: '房间', width: '30%', render: function (r) {
            return h('div', { class: 'rname' }, [
              h('b', { text: roomName(r) }),
              h('small', { text: 'UID ' + text(r.anchor_uid) + ' · 端口 ' + text(r.port) })
            ]);
          }
        },
        {
          key: 'status', label: '状态', render: function (r) {
            var box = h('div', { class: 'ov-cell-stack' }, [statusChip(r)]);
            if (r.status_note) box.appendChild(h('small', { text: r.status_note }));
            else if (r.auth_reason) box.appendChild(h('small', { text: r.auth_reason }));
            return box;
          }
        },
        {
          key: 'account', label: '账号', render: function (r) {
            if (!r.account_nick && !r.account_uid) return h('span', { class: 'muted', text: '未绑定' });
            return h('div', { class: 'rname' }, [
              h('span', { text: text(r.account_nick) }),
              h('small', { text: shortUid(r.account_uid) })
            ]);
          }
        },
        {
          key: 'queue', label: '队列', render: function (r) {
            var q = r.heartbeat && Number(r.heartbeat.queued);
            if (!isFinite(q)) return h('span', { class: 'dim2', text: '—' });
            var per = queueCapOf(data.cfg, 1);
            var pct = Math.min(100, Math.round((q / per) * 100));
            return h('div', { class: 'ov-queue' }, [
              h('span', { class: 'meter' }, [h('i', { style: { width: Math.max(pct, q > 0 ? 4 : 0) + '%' } })]),
              h('b', { class: 'num', text: q + '/' + per })
            ]);
          }
        },
        {
          key: 'hb', label: '心跳', align: 'right', render: function (r) {
            if (!isRunning(r)) return h('span', { class: 'dim2', text: '—' });
            var age = r.heartbeat_age;
            var cls = age === undefined || age > STALE_SEC ? 'bad' : (age > 30 ? 'warn' : 'ok');
            return h('span', { class: 'num badge ' + (cls === 'ok' ? '' : cls), text: fmt.ago(age) });
          }
        }
      ];
      var t = ui.table(cols, list, {
        onRow: function (r) { view.ctx.go('room', { id: r.room_id }); }
      });
      t.classList.add('clickable');
      body.appendChild(h('div', { class: 'tblwrap' }, [t]));
    }

    paint();
    return card;
  }

  function attentionItems(rooms) {
    var out = [];
    rooms.forEach(function (r) {
      var name = roomName(r);
      if (r.auth_status === 'needs_login') {
        out.push({ w: 0, kind: 'warn', icon: 'key', title: name + ' 需要扫码登录',
          note: r.auth_reason || 'B 站凭证失效，机器人无法收发弹幕',
          act: { text: '去处理', go: ['room', { id: r.room_id }] } });
      } else if (r.recent_crash) {
        out.push({ w: 1, kind: 'bad', icon: 'alert', title: name + ' 刚刚崩溃',
          note: crashNote(r.crash_info),
          act: { text: '看日志', go: ['room', { id: r.room_id, tab: 'log' }] } });
      } else if (isRunning(r) && (r.heartbeat_age === undefined || r.heartbeat_age > STALE_SEC)) {
        out.push({ w: 2, kind: 'warn', icon: 'clock', title: name + ' 心跳停了',
          note: '最后一次心跳 ' + fmt.ago(r.heartbeat_age) + '，可能已经卡住',
          act: { text: '看日志', go: ['room', { id: r.room_id, tab: 'log' }] } });
      } else if (!isRunning(r)) {
        out.push({ w: 3, kind: '', icon: 'stop', title: name + ' 已停止',
          note: '等待你决定是否重新开播',
          act: { text: '去启动', go: ['room', { id: r.room_id }] } });
      }
    });
    out.sort(function (a, b) { return a.w - b.w; });
    return out;
  }

  function attentionCard(data, view) {
    var items = attentionItems(data.rooms);
    var card = h('section', { class: 'card ov-attn' });
    card.appendChild(h('header', {}, [
      h('h2', { text: '需要处理' }),
      h('span', { class: 'badge' + (items.length ? ' warn' : ''), text: items.length ? String(items.length) : '0' }),
      h('div', { class: 'sp' }, [h('span', { class: 'ov-stamp', text: items.length ? '按紧急程度排序' : '一切正常' })])
    ]));
    if (!items.length) {
      card.appendChild(ui.empty('没有待处理事项', '所有房间状态正常，继续摸鱼吧。'));
      return card;
    }
    var box = h('div', { class: 'attn-list' });
    items.forEach(function (it) {
      box.appendChild(h('div', { class: 'attn-row' + (it.kind ? ' ' + it.kind : '') }, [
        h('span', { class: 'attn-ic' }, ui.svg(it.icon, 15)),
        h('div', { class: 'attn-txt' }, [
          h('b', { text: it.title }),
          h('small', { text: it.note })
        ]),
        h('button', {
          class: 'btn sm', type: 'button', text: it.act.text,
          onclick: function () { view.ctx.go(it.act.go[0], it.act.go[1]); }
        })
      ]));
    });
    card.appendChild(box);
    return card;
  }

  /* 可写的开关：path 是「写回时用的键路径」，读值从同一路径取。
     只开放能安全做浅合并的段：
       - features.*  → update_config_from_dict 里是 features.update(...)，只传改动键，其余键与顶层字段原样保留；
       - llm.enabled → llm.update(...)，同理。
     关键词回复（keyword_reply）在后端是**整段赋值**（existing["features"]["keyword_reply"] = raw[...]），
     只传一个 enabled 会把用户的全部规则抹掉，所以它保持只读展示，要改去「机器人配置」页。 */
  var SWITCHES = [
    { label: '进房欢迎', path: 'features.welcome_enabled' },
    { label: '礼物感谢', path: 'features.thanks_enabled' },
    { label: '盲盒查询', path: 'features.blindbox_enabled' },
    { label: '上舰欢迎', path: 'features.guard_welcome_enabled' },
    {
      label: '定时消息', path: 'features.periodic_message_enabled',
      extra: function (cfg) {
        var s = Number((cfg.features || {}).periodic_message_interval_seconds);
        return isFinite(s) && s > 0 ? Math.round(s / 60) + ' 分钟' : '';
      }
    },
    {
      label: '弹幕记录', path: 'features.danmaku_log_enabled',
      // 保留天数用共享口径：0（及负数）= 永久保留，别自己再写一遍 0 的判断
      extra: function (cfg) { return ui.fmt.retention((cfg.features || {}).danmaku_retention_days); }
    },
    {
      label: 'AI 回复', path: 'llm.enabled',
      extra: function (cfg) {
        var m = (cfg.llm || {}).model;
        return m ? String(m).split('/').pop() : '';
      }
    }
  ];

  function readPath(obj, path) {
    var cur = obj;
    var parts = path.split('.');
    for (var i = 0; i < parts.length; i++) {
      if (cur === null || cur === undefined || typeof cur !== 'object') return undefined;
      cur = cur[parts[i]];
    }
    return cur;
  }

  /** 只带改动键的载荷：{features:{k:v}} / {llm:{k:v}} —— 绝不能整份回传 */
  function payloadFor(path, value) {
    var parts = path.split('.');
    var body = {};
    if (parts.length === 1) { body[parts[0]] = value; return body; }
    var inner = {};
    inner[parts[1]] = value;
    body[parts[0]] = inner;
    return body;
  }

  function roomsForPicker(data) {
    var rooms = data.rooms || [];
    var running = rooms.filter(isRunning);
    return running.concat(rooms.filter(function (r) { return !isRunning(r); }));
  }

  function hasPage(key) {
    var list = (AYA.pages || []);
    for (var i = 0; i < list.length; i++) if (list[i].key === key) return true;
    return false;
  }

  function sparkCard(data) {
    var card = h('section', { class: 'card ov-spark' });
    var hourly = data.stats && data.stats.hourly;
    card.appendChild(h('header', {}, [
      h('h2', { text: '今日弹幕分布' }),
      h('div', { class: 'sp' }, [h('span', { class: 'ov-stamp', text: hourly ? '按小时' : '无数据' })])
    ]));
    if (!hourly || !hourly.length) {
      card.appendChild(ui.empty('暂无分布数据', '等房间里跑起弹幕记录后，这里会显示每小时的热度。'));
      return card;
    }
    var max = Math.max.apply(null, hourly.map(function (v) { return Number(v) || 0; }).concat([1]));
    var total = hourly.reduce(function (a, b) { return a + (Number(b) || 0); }, 0);
    var spark = h('div', { class: 'spark' });
    hourly.forEach(function (v, i) {
      var val = Number(v) || 0;
      var pct = Math.max(2, Math.round((val / max) * 100));
      spark.appendChild(h('i', {
        class: val >= max * 0.7 ? 'hot' : '',
        style: { height: pct + '%' },
        title: (i < 10 ? '0' + i : i) + ':00 · ' + fmt.num(val) + ' 条'
      }));
    });
    card.appendChild(h('div', { class: 'pad' }, [
      spark,
      h('div', { class: 'spark-axis' }, [h('span', { text: '00:00' }), h('span', { text: '12:00' }), h('span', { text: '23:00' })]),
      h('p', { class: 'ov-note', text: '今日累计 ' + fmt.num(total) + ' 条，峰值出现在 ' + peakHour(hourly, max) + '。' })
    ]));
    return card;
  }

  function peakHour(hourly, max) {
    var idx = 0;
    hourly.forEach(function (v, i) { if ((Number(v) || 0) > (Number(hourly[idx]) || 0)) idx = i; });
    return (idx < 10 ? '0' + idx : idx) + ':00';
  }

  /* ── 页面 ───────────────────────────────────────────────────── */
  AYA.registerPage({
    key: 'overview',
    label: '运行总览',
    group: '监控',
    icon: 'gauge',
    order: 10,
    view: function (ctx) {
      var view = { ctx: ctx, filter: 'all', alive: true, timer: null };
      var root = h('div', { class: 'ov' });

      /* 骨架只建一次，自动刷新只换数据区：
         以前每 30 秒 ui.clear(root) 把整页（含常用开关的房间下拉）重建一遍，
         正在操作时会被打断、下拉被重置、焦点丢失。 */
      function build(data) {
        ui.clear(root);
        var kpi = h('div', {});
        root.appendChild(kpi);
        var rack = h('div', {});
        var attn = h('div', {});
        var sw = h('div', {});
        var spark = h('div', {});
        root.appendChild(h('div', { class: 'grid g-main' }, [
          h('div', { class: 'grid ov-col' }, [rack, attn]),
          h('aside', { class: 'grid ov-side' }, [
            sw, spark,
            h('p', { class: 'ov-legend', text: '点表格里的任意一行进入房间控制台；数据每 ' + (REFRESH_MS / 1000) + ' 秒自动刷新一次。' })
          ])
        ]));
        view.slots = { kpi: kpi, rack: rack, attn: attn, sw: sw, spark: spark };
        paint(data);
      }

      function paint(data) {
        if (!view.alive || !view.slots) return;
        var s = view.slots;
        ui.clear(s.kpi); s.kpi.appendChild(kpiRow(data));
        ui.clear(s.rack); s.rack.appendChild(rackCard(data, view));
        ui.clear(s.attn); s.attn.appendChild(attentionCard(data, view));
        ui.clear(s.spark); s.spark.appendChild(sparkCard(data));
        paintSwitches(data);
      }

      /* 常用开关单独维护：房间下拉只建一次，之后只刷新开关行 */
      var swBuilt = false;
      var swRefs = null;

      function paintSwitches(data) {
        var host = view.slots.sw;
        var list = roomsForPicker(data);
        if (!list.length) {
          ui.clear(host);
          host.appendChild(h('section', { class: 'card ov-switches' }, [
            h('header', {}, [h('h2', { text: '常用开关' })]),
            ui.empty('还没有房间', '新建房间后，这里可以一键开关常用功能。')
          ]));
          swBuilt = false; swRefs = null;
          return;
        }
        if (!swBuilt || !swRefs || !swRefs.picker.isConnected) {
          var card = h('section', { class: 'card ov-switches' });
          if (!view.cfgRoomId || !list.some(function (r) { return String(r.room_id) === String(view.cfgRoomId); })) {
            view.cfgRoomId = String(list[0].room_id);
          }
          var picker = ui.select(
            list.map(function (r) {
              return { value: String(r.room_id), label: roomName(r) + (isRunning(r) ? '' : '（已停止）') };
            }),
            view.cfgRoomId,
            { class: 'inp sm', 'aria-label': '选择要配置的房间' }
          );
          picker.addEventListener('change', function () {
            view.cfgRoomId = picker.value;
            loadSwitchConfig();
          });
          var status = h('span', { class: 'ov-stamp' });
          var reloadBtn = h('button', {
            class: 'btn sm', type: 'button', title: '重新读取该房间配置',
            onclick: function () { loadSwitchConfig(); }
          }, [ui.svg('refresh', 13), h('span', { text: '刷新' })]);
          var goCfg = h('button', {
            class: 'btn sm', type: 'button', text: '去配置',
            onclick: function () {
              if (AYA.pages && hasPage('settings')) view.ctx.go('settings', { id: view.cfgRoomId });
              else view.ctx.go('room', { id: view.cfgRoomId });
            }
          });
          card.appendChild(h('header', {}, [
            h('h2', { text: '常用开关' }), status,
            h('div', { class: 'sp' }, [picker, reloadBtn, goCfg])
          ]));
          var box = h('div', { class: 'feat-list' });
          var foot = h('div', { class: 'ov-swfoot' });
          card.appendChild(box); card.appendChild(foot);
          ui.clear(host); host.appendChild(card);
          swRefs = { card: card, picker: picker, status: status, box: box, foot: foot, sig: '' };
          swBuilt = true;
          loadSwitchConfig();
        } else {
          /* 房间列表可能变了（新建/删除）→ 同步选项，但保留当前选择 */
          var cur = view.cfgRoomId;
          var opts = list.map(function (r) { return String(r.room_id) + '|' + roomName(r) + (isRunning(r) ? '' : '（已停止）'); }).join(';');
          if (swRefs.optSig !== opts) {
            swRefs.optSig = opts;
            ui.clear(swRefs.picker);
            list.forEach(function (r) {
              swRefs.picker.appendChild(h('option', { value: String(r.room_id), text: roomName(r) + (isRunning(r) ? '' : '（已停止）') }));
            });
            swRefs.picker.value = cur;
          }
        }
      }

      function loadSwitchConfig() {
        var refs = swRefs;
        if (!refs) return;
        var rid = view.cfgRoomId;
        refs.status.textContent = '读取中…';
        if (!refs.box.firstChild) refs.box.appendChild(ui.skeleton(4));
        view.ctx.api.get('/api/rooms/' + encodeURIComponent(rid) + '/config').then(function (cfg) {
          if (String(view.cfgRoomId) !== String(rid) || swRefs !== refs) return;
          refs.status.textContent = '真实值 · 房间 ' + rid;
          paintSwitchRows(refs, cfg || {});
        }, function (err) {
          if (String(view.cfgRoomId) !== String(rid) || swRefs !== refs) return;
          ui.clear(refs.box);
          refs.status.textContent = '读取失败';
          refs.box.appendChild(ui.empty('读不到这个房间的配置', String(err && err.message || err),
            h('button', { class: 'btn sm', type: 'button', text: '重试', onclick: function () { loadSwitchConfig(); } })));
        });
      }

      function paintSwitchRows(refs, cfg) {
        ui.clear(refs.box);
        ui.clear(refs.foot);
        SWITCHES.forEach(function (s) {
          var on = !!readPath(cfg, s.path);
          var row = h('div', { class: 'feat-row' });
          var sw = ui.switch(on, function (next) { commit(row, sw, s, on, next, cfg); });
          var extra = typeof s.extra === 'function' ? (s.extra(cfg) || '') : '';
          row.appendChild(h('span', { class: 'feat-lb', text: s.label }));
          row.appendChild(h('span', { class: 'feat-ex', text: extra }));
          row.appendChild(sw);
          refs.box.appendChild(row);
        });
        var kr = cfg.keyword_reply || {};
        var krOn = !!kr.enabled;
        var n = (kr.rules || []).length;
        refs.box.appendChild(h('div', { class: 'feat-row ro' }, [
          h('span', { class: 'feat-lb', text: '关键词回复' }),
          h('span', { class: 'feat-ex', text: n ? n + ' 条规则' : '' }),
          h('span', { class: 'badge' + (krOn ? ' acc' : ''), text: krOn ? '开' : '关' }),
          h('span', { class: 'feat-ro', text: '去配置页改' })
        ]));
        refs.foot.appendChild(h('span', { class: 'ov-note', text: '改动写入该房间的配置，需重启房间后生效（旧版同样如此）。' }));
        refs.foot.appendChild(h('button', {
          class: 'btn sm', type: 'button',
          onclick: function (e) {
            var btn = e.currentTarget;
            btn.disabled = true;
            btn.textContent = '重启中…';
            view.ctx.api.post('/api/rooms/' + encodeURIComponent(view.cfgRoomId) + '/restart').then(function () {
              ui.toast('已请求重启「' + view.cfgRoomId + '」，开关随后生效');
              btn.disabled = false;
              btn.textContent = '重启此机器人';
            }, function (err) {
              ui.toast('重启失败：' + String(err && err.message || err), 'err');
              btn.disabled = false;
              btn.textContent = '重启此机器人';
            });
          },
          text: '重启此机器人'
        }));
      }

      /** 乐观更新 + pending 禁用 + 失败回滚 */
      function commit(row, sw, spec, wasOn, next, cfg) {
        if (row.classList.contains('pending')) return;
        row.classList.add('pending');
        sw.classList.add('busy');
        var inputs = row.querySelectorAll('input');
        Array.prototype.forEach.call(inputs, function (i) { i.disabled = true; });

        view.ctx.api.post('/api/rooms/' + encodeURIComponent(view.cfgRoomId) + '/config', payloadFor(spec.path, next))
          .then(function () {
            row.classList.remove('pending');
            sw.classList.remove('busy');
            Array.prototype.forEach.call(inputs, function (i) { i.disabled = false; });
            ui.toast('已' + (next ? '开启' : '关闭') + '「' + spec.label + '」· 重启后生效');
          }, function (err) {
            Array.prototype.forEach.call(inputs, function (i) { i.checked = wasOn; i.disabled = false; });
            sw.classList.remove('busy');
            row.classList.remove('pending');
            ui.toast('保存失败，已还原：' + String(err && err.message || err), 'err');
          });
      }

      function fail(err) {
        if (!view.alive) return;
        ui.clear(root);
        view.slots = null; swBuilt = false; swRefs = null;
        root.appendChild(ui.empty('读取运行数据失败', String(err && err.message || err),
          h('button', { class: 'btn primary', type: 'button', text: '重试', onclick: function () { boot(); } })));
      }

      function boot() {
        ui.clear(root);
        view.slots = null; swBuilt = false; swRefs = null;
        root.appendChild(ui.skeleton(6));
        load(ctx).then(function (data) { build(data); }, fail);
      }

      view.reload = boot;

      return {
        node: root,
        mount: function () {
          boot();
          view.timer = setInterval(function () {
            if (view.alive && document.visibilityState !== 'hidden') {
              load(ctx).then(function (data) { if (view.slots) paint(data); else build(data); }, function () { /* 轮询失败保留旧画面 */ });
            }
          }, REFRESH_MS);
          return function unmount() {
            view.alive = false;
            if (view.timer) clearInterval(view.timer);
          };
        }
      };
    }
  });
})();
