/* Ayabot-Enhanced WebUI v2 · 系统与更新页（归属：res-dev；adminOnly）
 *
 * 接口：
 *   版本检查  GET  /api/update/check[?force=1] → {ok,current,latest,has_update,changelog,page_url,
 *                                                published_at,downloads,recommended,meta_source,cached,cache_age,elapsed_ms}
 *   更新日志  GET  /api/update/changelog?version= → {ok,version,name,body,published_at}
 *   重启机器人 POST /api/restart_all_bots → {ok,count}
 *   重启 WebUI POST /api/restart          → {ok,message}
 *   房间 / 账号数 GET /api/rooms · GET /api/bili_accounts
 *   保留策略  GET  /api/general_config → {features:{gift_retention_days,danmaku_retention_days,danmaku_log_enabled,danmaku_log_max_entries}}
 *
 * 页面里就两个破坏性操作：重启全部机器人、重启 WebUI。
 * 两个都必须「打字确认」才会真正发请求，重启 WebUI 还要写清页面会短暂断开。
 *
 * 品牌与仓库口径：本产品是 Ayabot-Enhanced 改版（github.com/MildewD/Ayabot-Enhanced）。
 * 后端 _UPDATE_REPO 已指向改版仓库、并移除了 Gitee 通道；页面这边额外做一层清洗，
 * 万一后端还是旧进程/旧缓存把上游地址吐回来，也不会把用户导去上游原版。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var BRAND = 'Ayabot-Enhanced';
  var REPO_SLUG = 'github.com/MildewD/Ayabot-Enhanced';
  var REPO_URL = 'https://github.com/MildewD/Ayabot-Enhanced';
  var REPO_PATH = 'MildewD/Ayabot-Enhanced'; // 只认这个仓库的链接（带镜像前缀的也算）
  var CONFIRM_WORD = '重启'; // 强确认要求输入的中文词，防止误点

  /** 链接是否指向改版仓库：白名单判定，比逐个拉黑错误地址更稳 */
  function pointsToRepo(url) {
    return String(url || '').indexOf(REPO_PATH) >= 0;
  }

  /** 更新检查结果清洗：只留下指向改版仓库的链接，顺带丢掉 Gitee 线路 */
  function sanitizeUpdate(d) {
    if (!d || typeof d !== 'object') return d;
    var out = d;
    // page_url 必须指向改版仓库；为空或指别处就不给按钮（不写死任何兜底地址）
    if (!pointsToRepo(out.page_url)) out.page_url = '';
    if (out.meta_source && /gitee/i.test(String(out.meta_source))) out.meta_source = '';
    if (out.recommended && (!pointsToRepo(out.recommended.url) || /gitee/i.test(String(out.recommended.name || '')))) {
      out.recommended = null;
    }
    if (out.downloads && out.downloads.length) {
      out.downloads = out.downloads.filter(function (x) {
        return x && pointsToRepo(x.url) && !/gitee/i.test(String(x.name || ''));
      });
    }
    return out;
  }

  /** 仓库有没有 Release：拿不到 page_url 且没有发布日期，就当成「还没发过版」 */
  function hasRelease(d) {
    if (!d || d.ok === false) return false;
    return !!(d.page_url || d.published_at) && !!(d.latest || d.current);
  }

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;

    var root = null;
    var phase = 'loading';
    var errMsg = '';
    var upd = null;        // /api/update/check 的结果
    var updErr = '';
    var checking = false;
    var rooms = [];
    var accounts = [];
    var genCfg = null;
    var busy = '';         // 正在执行的操作名

    function load() {
      phase = 'loading';
      render();
      return Promise.all([
        api.get('/api/update/check').then(function (r) { upd = sanitizeUpdate(r); updErr = ''; }, function (e) { updErr = errText(e); }),
        api.get('/api/rooms').then(function (r) { rooms = (r && r.rooms) || []; }, function () { rooms = []; }),
        api.get('/api/bili_accounts').then(function (r) { accounts = (r && r.accounts) || []; }, function () { accounts = []; }),
        api.get('/api/general_config').then(function (r) { genCfg = r; }, function () { genCfg = null; })
      ]).then(function () {
        phase = 'ready';
        render();
      });
    }

    function errText(e) { return (e && e.message) || String(e || '未知错误'); }

    /* ── 渲染 ─────────────────────────────────────────────────── */
    function render() {
      if (!root) return;
      ui.clear(root);
      root.appendChild(head());
      root.appendChild(h('div', { class: 'grid g-main sys-main' }, [
        h('div', { class: 'grid' }, [versionCard(), runtimeCard(), retentionCard()]),
        h('div', { class: 'grid' }, [restartCard(), infoCard()])
      ]));
    }

    function head() {
      return h('div', { class: 'res-head' }, [
        h('div', {}, [
          h('h2', { text: '系统与更新' }),
          h('p', { class: 'res-sub', text: '版本、数据规模与重启入口。本后台是 ' + BRAND + ' 改版；重启会中断正在跑的机器人，请先确认没有正在进行的活动。' })
        ]),
        h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', disabled: checking || phase === 'loading', onclick: function () { load(); } }, [ui.svg('refresh', 15), '刷新']),
          h('button', { class: 'btn primary', disabled: checking, onclick: function () { checkUpdate(true); } }, [ui.svg('down', 15), checking ? '检查中…' : '检查更新'])
        ])
      ]);
    }

    /* ── 版本卡片 ─────────────────────────────────────────────── */
    function versionCard() {
      var card = h('div', { class: 'card' });
      card.appendChild(h('header', {}, [
        h('h3', { text: '版本' }),
        h('div', { class: 'sp' }, upd && upd.cached ? h('span', { class: 'badge', text: '缓存 ' + ui.fmt.num(upd.cache_age || 0) + ' 秒' }) : null)
      ]));
      var pad = h('div', { class: 'pad' });

      if (phase === 'loading') { pad.appendChild(ui.skeleton(3)); card.appendChild(pad); return card; }

      if (!upd || upd.ok === false || !hasRelease(upd)) {
        // 两种「查不到」要分开说：仓库本来就没有 Release ≠ 网络/镜像不通。
        // 后端 ok:false 时会用 error 文案区分（server.py 里有两套说法），这里据此分类。
        var rawErr = String((upd && upd.error) || updErr || '');
        var noRelease = /还没有发布过\s*Release|尚无\s*Release|no release/i.test(rawErr);
        var reason = noRelease
          ? '改版仓库还没有发布过版本，属于正常情况'
          : (rawErr || '没有连上镜像源，稍后再试即可（不影响本地功能）');
        pad.appendChild(h('div', { class: 'ver-row' }, [
          h('div', { class: 'ver-cur' }, [
            h('span', { class: 'res-k', text: '当前版本' }),
            h('b', { class: 'ver-num num', text: (upd && upd.current) || '—' })
          ]),
          h('div', { class: 'ver-arrow' }, ui.svg('right', 18)),
          h('div', { class: 'ver-new' }, [
            h('span', { class: 'res-k', text: '最新版本' }),
            h('b', { class: 'ver-num num', text: '暂无' })
          ])
        ]));
        pad.appendChild(h('div', { class: 'sys-line' }, [
          ui.badge(noRelease ? '仓库尚无 Release' : '暂时查不到', noRelease ? 'acc' : ''),
          h('span', { class: 'muted', text: reason })
        ]));
        pad.appendChild(h('p', { class: 'fhint', text: '本版本以本地源码为准；改版仓库发布 Release 后，这里会自动显示新版本号与更新说明。' }));
        pad.appendChild(h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', onclick: function () { checkUpdate(true); } }, [ui.svg('refresh', 15), noRelease ? '重新检查' : '重试']),
          h('a', { class: 'btn', href: REPO_URL + '/releases', target: '_blank', rel: 'noreferrer noopener' }, '查看改版仓库发布页'),
          h('button', { class: 'btn', onclick: function () { openChangelog((upd && upd.current) || ''); } }, [ui.svg('bookmark', 15), '查看更新日志'])
        ]));
        pad.appendChild(repoLine());
        card.appendChild(pad);
        return card;
      }

      pad.appendChild(h('div', { class: 'ver-row' }, [
        h('div', { class: 'ver-cur' }, [
          h('span', { class: 'res-k', text: '当前版本' }),
          h('b', { class: 'ver-num num', text: upd.current || '—' })
        ]),
        h('div', { class: 'ver-arrow' }, ui.svg('right', 18)),
        h('div', { class: 'ver-new' }, [
          h('span', { class: 'res-k', text: '最新版本' }),
          h('b', { class: 'ver-num num', text: upd.latest || '—' })
        ])
      ]));

      var has = !!upd.has_update;
      pad.appendChild(h('div', { class: 'sys-line' }, [
        ui.badge(has ? '有新版本可用' : '已是最新', has ? 'warn' : 'ok'),
        upd.meta_source ? h('span', { class: 'muted', text: '来源 ' + upd.meta_source }) : null,
        upd.published_at ? h('span', { class: 'muted', text: '发布于 ' + String(upd.published_at).slice(0, 10) }) : null
      ]));

      if (has && upd.recommended && upd.recommended.name) {
        pad.appendChild(h('p', { class: 'fhint', text: '推荐下载线路：' + upd.recommended.name + '（点击检查更新会重新测速）' }));
      }

      pad.appendChild(h('div', { class: 'btnrow' }, [
        h('button', { class: 'btn', onclick: function () { openChangelog(upd.latest || upd.current); } }, [ui.svg('bookmark', 15), '查看更新日志']),
        // 只用后端给的 page_url；后端已指向改版仓库，为空时不给死链（不写死任何地址）
        upd.page_url ? h('a', { class: 'btn', href: upd.page_url, target: '_blank', rel: 'noreferrer noopener' }, '打开发布页') : null
      ]));
      pad.appendChild(repoLine());
      card.appendChild(pad);
      return card;
    }

    /** 「本版本」来源行：恒指向 Ayabot-Enhanced 改版仓库 */
    function repoLine() {
      return h('div', { class: 'repo-line' }, [
        ui.svg('bookmark', 14),
        h('span', { class: 'repo-k', text: '本版本' }),
        h('a', {
          class: 'repo-a', href: REPO_URL, target: '_blank', rel: 'noreferrer noopener',
          title: '本版本源码、功能说明、常见问题'
        }, BRAND + ' · ' + REPO_SLUG),
        h('span', { class: 'repo-note', text: '本版本源码、功能说明、常见问题' })
      ]);
    }

    function checkUpdate(force) {
      if (checking) return;
      checking = true;
      var silent = upd && upd.ok;
      if (!silent) { phase = 'loading'; }
      render();
      api.get('/api/update/check', force ? { force: 1 } : {}).then(function (r) {
        upd = sanitizeUpdate(r); updErr = ''; checking = false; phase = 'ready';
        render();
        // 用户仓库可能 0 release：提示要诚实，别报错也别假装「已是最新」
        if (!hasRelease(upd)) {
          var e2 = String((upd && upd.error) || '');
          ui.toast(/还没有发布过\s*Release|尚无\s*Release|no release/i.test(e2)
            ? '改版仓库还没有发布 Release，当前以本地版本为准'
            : '暂时查不到版本信息，稍后可重试', 'warn');
        } else if (upd.has_update) {
          ui.toast('发现新版本 ' + upd.latest, 'warn');
        } else {
          ui.toast('当前已是最新版本');
        }
      }, function (e) {
        updErr = errText(e); checking = false; phase = 'ready';
        render();
        ui.toast('检查更新失败：' + updErr, 'err');
      });
    }

    /* ── 更新日志抽屉（自写 markdown 精简渲染，不引外部库） ─────── */
    function openChangelog(version) {
      var ver = String(version || '').replace(/^v/i, '');
      var box = h('div', { class: 'md-body' }, ui.spinner('正在加载更新日志…'));
      var drw = ui.drawer({
        title: '更新日志' + (ver ? ' · v' + ver : ''),
        sub: ver ? '版本 v' + ver : '最新发布',
        body: box,
        actions: [{ text: '关闭', onClick: function (close) { close(); } }]
      });
      api.get('/api/update/changelog', { version: ver }).then(function (r) {
        ui.clear(box);
        if (!r || r.ok === false || !r.body) {
          box.appendChild(h('div', { class: 'empty' }, [
            h('div', { class: 'empty-ic' }, ui.svg('bookmark', 22)),
            h('p', { class: 'empty-t', text: '改版仓库还没有发布更新说明' }),
            h('p', { class: 'empty-h', text: '这是正常情况：仓库目前没有 Release/Tag。源码与说明可直接看 ' + REPO_SLUG + '。' }),
            h('div', { class: 'btnrow' }, h('a', {
              class: 'btn', href: REPO_URL, target: '_blank', rel: 'noreferrer noopener'
            }, '打开改版仓库'))
          ]));
          return;
        }
        if (r.name) box.appendChild(h('h4', { class: 'md-h1', text: r.name }));
        if (r.published_at) box.appendChild(h('p', { class: 'fhint', text: '发布于 ' + String(r.published_at).slice(0, 10) }));
        renderMarkdown(box, String(r.body));
      }, function (e) {
        ui.clear(box);
        box.appendChild(h('div', { class: 'empty' }, [
          h('div', { class: 'empty-ic' }, ui.svg('alert', 22)),
          h('p', { class: 'empty-t', text: '更新日志加载失败' }),
          h('p', { class: 'empty-h', text: errText(e) })
        ]));
      });
      return drw;
    }

    /** 只认标题/列表/引用/代码块四种结构，其余按段落；全部走 textContent，不拼 HTML */
    function renderMarkdown(host, text) {
      var lines = String(text).replace(/\r\n?/g, '\n').split('\n');
      var list = null, code = null, para = null;
      function flush() {
        if (list) { list = null; }
        if (para) { para = null; }
      }
      lines.forEach(function (raw) {
        var line = raw.replace(/\s+$/, '');
        if (code !== null) {
          if (/^```/.test(line)) { code = null; }
          else { code.textContent += line + '\n'; }
          return;
        }
        if (/^```/.test(line)) { flush(); code = h('pre', { class: 'code md-code' }); host.appendChild(code); return; }
        if (/^#{1,6}\s+/.test(line)) { flush(); host.appendChild(h('h4', { class: 'md-h', text: line.replace(/^#{1,6}\s+/, '') })); return; }
        if (/^\s*([-*+]|\d+\.)\s+/.test(line)) {
          if (!list) { para = null; list = h('ul', { class: 'md-list' }); host.appendChild(list); }
          list.appendChild(h('li', { text: line.replace(/^\s*([-*+]|\d+\.)\s+/, '') }));
          return;
        }
        if (/^>\s?/.test(line)) { flush(); host.appendChild(h('blockquote', { class: 'md-quote', text: line.replace(/^>\s?/, '') })); return; }
        if (!line.trim()) { flush(); return; }
        if (!para) { para = h('p', { class: 'md-p' }); host.appendChild(para); }
        else { para.textContent += ' '; }
        para.textContent += line;
      });
    }

    /* ── 运行规模 ─────────────────────────────────────────────── */
    function runtimeCard() {
      var running = rooms.filter(function (r) { return r.status === 'running'; }).length;
      var withCred = accounts.filter(function (a) { return a.has_credential; }).length;
      var linked = {};
      accounts.forEach(function (a) { (a.linked_rooms || []).forEach(function (r) { linked[String(r.room_id)] = 1; }); });
      var noAcct = rooms.filter(function (r) { return !r.account_uid; }).length;
      var card = h('div', { class: 'card' });
      card.appendChild(h('header', {}, [
        h('h3', { text: '运行规模' }),
        h('div', { class: 'sp' }, h('span', { class: 'muted', text: '来自房间与账号接口' }))
      ]));
      var pad = h('div', { class: 'pad' });
      if (phase === 'loading') pad.appendChild(ui.skeleton(3));
      else {
        pad.appendChild(h('div', { class: 'grid g-3' }, [
          miniStat('房间数', rooms.length, running + ' 个运行中'),
          miniStat('账号数', accounts.length, withCred + ' 个凭证可用'),
          miniStat('未绑定账号房间', noAcct, noAcct ? '这些房间启动会失败' : '全部已绑定', noAcct ? 'warn' : '')
        ]));
        pad.appendChild(h('div', { class: 'sys-note' }, [
          ui.svg('rooms', 14),
          h('span', { text: Object.keys(linked).length + ' 个房间正在使用 B站 账号；账号被删除会连带解除这些房间的关联。' })
        ]));
      }
      card.appendChild(pad);
      return card;
    }

    function miniStat(label, value, note, kind) {
      return h('div', { class: 'ministat' }, [
        h('span', { class: 'res-k', text: label }),
        h('b', { class: 'num', text: ui.fmt.num(value) }),
        h('i', { class: kind === 'warn' ? 'down' : '', text: note || '' })
      ]);
    }

    /* ── 数据保留策略 ─────────────────────────────────────────── */
    function retentionCard() {
      var f = (genCfg && genCfg.features) || {};
      var gift = f.gift_retention_days;
      var dm = f.danmaku_retention_days;
      var dmOn = f.danmaku_log_enabled;
      var maxEntries = f.danmaku_log_max_entries;
      var card = h('div', { class: 'card' });
      card.appendChild(h('header', {}, [
        h('h3', { text: '数据保留策略' }),
        h('div', { class: 'sp' }, h('span', { class: 'muted', text: '全局默认值' }))
      ]));
      var body = h('div', { class: 'pad' });
      if (phase === 'loading') body.appendChild(ui.skeleton(3));
      else if (!genCfg) {
        body.appendChild(h('div', { class: 'empty' }, [
          h('div', { class: 'empty-ic' }, ui.svg('clock', 20)),
          h('p', { class: 'empty-t', text: '读不到全局配置' }),
          h('p', { class: 'empty-h', text: '保留策略来自 /api/general_config，接口不可用时无法展示。' }),
          h('div', { class: 'btnrow' }, h('button', { class: 'btn', onclick: load }, [ui.svg('refresh', 15), '重试']))
        ]));
      } else {
        /* 保留天数口径统一走 ui.fmt.retention()：0（及负数）= 永久保留。
         * 后端 storage.py 用 `if days > 0` 才清理，所以 0 绝不能说成「保留 0 天」。
         *
         * 字段缺失（脏配置/接口没给）与「显式 0」必须区分开：
         *   显式 0   → 永久保留（这是后端真实行为）
         *   字段缺失 → 说「默认 X 天」，也就是 config.py 里真正的默认值。
         * 原写法把 undefined 也说成「永久保留」，那是在替后端编一个它没承诺的行为；
         * 而且「永久保留」是需要提醒用户的状态，拿它当缺省显示会误导。 */
        var giftText = gift === undefined || gift === null || gift === ''
          ? '默认 733 天'
          : (ui.fmt.retention(gift) || '永久保留');
        var dmText = dmOn === false
          ? '未开启记录'
          : (dm === undefined || dm === null || dm === ''
            ? '默认 15 天'
            : (ui.fmt.retention(dm) || '保留 15 天'));
        // 弹幕上限同理：storage.py 是 `if max_entries > 0` 才裁剪，0 = 不限制
        var dmMissing = dm === undefined || dm === null || dm === '';
        var maxMissing = maxEntries === undefined || maxEntries === null || maxEntries === '';
        var maxText = maxMissing
          ? '默认 10000 条'
          : (Number(maxEntries) <= 0 ? '不限制（不自动裁剪）' : ui.fmt.num(maxEntries) + ' 条');

        body.appendChild(retRow('礼物 / 盲盒记录', giftText,
          '机器人启动时自动清理过期数据；0 表示永久保存',
          !giftText.indexOf('默认') ? 'warn' : (Number(gift) === 0 ? 'warn' : '')));
        body.appendChild(retRow('弹幕记录', dmText,
          dmOn === false
            ? '弹幕记录开关关闭时此配置不生效，也不会主动删旧数据'
            : (dmMissing ? '接口没返回该字段，这里显示的是程序默认值'
              : (Number(dm) === 0 ? '0 表示永久保存，不会自动清理旧弹幕' : '按天清理，超过天数的弹幕会被删除')),
        dmOn === false || Number(dm) === 0 || dmMissing ? 'warn' : ''));
        body.appendChild(retRow('单个房间弹幕上限', maxText,
          maxMissing ? '接口没返回该字段，这里显示的是程序默认值'
            : (Number(maxEntries) <= 0 ? '0 表示不限制，只受磁盘空间约束' : '超过上限后按时间顺序淘汰最早的记录')));
        body.appendChild(h('p', { class: 'fhint', text: '这些是全局默认值；每个房间可以在「机器人配置」里单独覆盖。' }));
      }
      card.appendChild(body);
      return card;
    }

    function retRow(label, value, hint, kind) {
      return h('div', { class: 'ret-row' }, [
        h('div', { class: 'ret-txt' }, [
          h('span', { class: 'res-k', text: label }),
          h('span', { class: 'fhint', text: hint })
        ]),
        h('b', { class: 'ret-val' + (kind === 'warn' ? ' warn' : ''), text: value })
      ]);
    }

    /* ── 重启（强确认） ───────────────────────────────────────── */
    function restartCard() {
      var card = h('div', { class: 'card danger-card' });
      card.appendChild(h('header', {}, [h('h3', { text: '重启' }), h('div', { class: 'sp' }, ui.badge('破坏性操作', 'bad'))]));
      var pad = h('div', { class: 'pad' });

      pad.appendChild(h('div', { class: 'danger-block' }, [
        h('div', { class: 'res-k', text: '重启全部机器人' }),
        h('p', { class: 'fhint', text: '依次重启所有正在运行的房间进程。重启期间这些房间不会响应弹幕和礼物，正在进行的 PK、盲盒统计会中断。' }),
        h('div', { class: 'btnrow' }, h('button', {
          class: 'btn danger', disabled: !!busy, onclick: restartAllBots
        }, [ui.svg('refresh', 15), busy === 'allbots' ? '重启中…' : '重启全部机器人']))
      ]));

      pad.appendChild(h('div', { class: 'divider' }));

      pad.appendChild(h('div', { class: 'danger-block' }, [
        h('div', { class: 'res-k', text: '重启 WebUI' }),
        h('p', { class: 'fhint', text: '重启后台服务进程本身。这个页面会短暂断开，几秒后需要手动刷新才能继续使用。' }),
        h('div', { class: 'btnrow' }, h('button', {
          class: 'btn danger', disabled: !!busy, onclick: restartWebUI
        }, [ui.svg('refresh', 15), busy === 'webui' ? '重启中…' : '重启 WebUI']))
      ]));

      card.appendChild(pad);
      return card;
    }

    function infoCard() {
      var card = h('div', { class: 'card' });
      card.appendChild(h('header', {}, [h('h3', { text: '界面信息' })]));
      var pad = h('div', { class: 'pad' });
      pad.appendChild(kv('页面版本', BRAND + ' · WebUI v2'));
      // 右栏只有 312px，显示「仓库名」而不是整串 URL（href 仍是完整地址），避免从词中间硬断
      pad.appendChild(kvLink('本版本来源', REPO_PATH, REPO_URL));
      pad.appendChild(kv('当前登录', loginName()));
      pad.appendChild(kv('更新检查', upd && upd.ok ? (upd.cached ? '命中缓存' : '刚刚测得') + ' · ' + ui.fmt.num(upd.elapsed_ms || 0) + ' ms' : '未获取'));
      pad.appendChild(kv('账号数 / 房间数', ui.fmt.num(accounts.length) + ' / ' + ui.fmt.num(rooms.length)));
      pad.appendChild(h('p', { class: 'fhint', text: '旧版页面（/）保持原样，功能一个不少；这里只呈现新后台的入口与状态。' }));
      card.appendChild(pad);
      return card;
    }

    function kv(k, v) {
      return h('div', { class: 'kv-row' }, [h('span', { class: 'res-k', text: k }), h('b', { class: 'kv-v', text: v })]);
    }

    function kvLink(k, v, href) {
      return h('div', { class: 'kv-row' }, [
        h('span', { class: 'res-k', text: k }),
        h('a', { class: 'kv-v kv-a', href: href, target: '_blank', rel: 'noreferrer noopener', text: v })
      ]);
    }

    function loginName() {
      var st = (ctx && ctx.state) || AYA.state || {};
      if (st.username) return String(st.username) + (st.role === 'admin' ? '（管理员）' : '');
      if (st.user && st.user.username) return String(st.user.username);
      return '—';
    }

    /* 强确认：必须把 CONFIRM_WORD 打进去，「确定」才可点 */
    function strongConfirm(o) {
      var inp = ui.input({ placeholder: '在这里输入「' + CONFIRM_WORD + '」', autocomplete: 'off' });
      var okBtn = { text: o.okText || '确认执行', value: true, primary: false, danger: true };
      var wrap = h('div', {}, [
        h('div', { class: 'dlgtext' }, o.body),
        ui.field('确认词', inp, '这是不可撤销的操作，需要手动输入确认词才能继续')
      ]);
      return ui.dialog({
        title: o.title,
        body: wrap,
        persistent: true,       // 不点按钮关不掉，避免误触遮罩直接执行/取消
        actions: [
          { text: '取消', value: false },
          okBtn
        ],
        onOpen: function (node) {
          var btns = node.querySelectorAll('.dlgfoot .btn');
          var btn = btns[btns.length - 1];
          if (btn) {
            btn.disabled = true;
            inp.addEventListener('input', function () { btn.disabled = inp.value.trim() !== CONFIRM_WORD; });
            inp.addEventListener('keydown', function (e) { if (e.key === 'Enter' && !btn.disabled) btn.click(); });
          }
          setTimeout(function () { inp.focus(); }, 40);
        }
      }).then(function (v) { return v === true; });
    }

    function restartAllBots() {
      strongConfirm({
        title: '重启全部机器人（不可撤销当前任务）',
        okText: '确认重启全部',
        body: [
          h('p', {}, ['将对所有 ', h('b', { text: String(rooms.filter(function (r) { return r.status === 'running'; }).length) }), ' 个正在运行的房间执行重启。']),
          h('p', { class: 'danger-note', text: '影响：重启期间这些房间不会响应弹幕与礼物事件，未落库的统计数据可能丢失。' }),
          h('p', { class: 'hint', text: '如果只想重启某一个房间，请到「房间机架」里对该房间单独操作。' })
        ]
      }).then(function (ok) {
        if (!ok) return;
        busy = 'allbots';
        render();
        api.post('/api/restart_all_bots').then(function (r) {
          busy = '';
          render();
          ui.toast('已下发重启指令' + (r && r.count !== undefined ? '（' + r.count + ' 个房间）' : ''), 'warn');
          load();
        }, function (e) {
          busy = '';
          render();
          ui.toast('重启失败：' + errText(e), 'err');
        });
      });
    }

    function restartWebUI() {
      strongConfirm({
        title: '重启 WebUI（页面会短暂断开）',
        okText: '确认重启 WebUI',
        body: [
          h('p', { text: '将重启后台服务进程。' }),
          h('p', { class: 'danger-note', text: '影响：这个页面会立刻断开连接，几秒内无法访问后台；重启完成后需要手动刷新页面。' }),
          h('p', { class: 'hint', text: '机器人进程不受影响，正在直播的房间会继续运行。' })
        ]
      }).then(function (ok) {
        if (!ok) return;
        busy = 'webui';
        render();
        api.post('/api/restart').then(function (r) {
          busy = '';
          render();
          ui.toast((r && r.message) || '已下发重启指令，页面可能随时断开', 'warn');
        }, function (e) {
          busy = '';
          render();
          // 服务重启时请求本身失败是正常现象，不要吓唬用户
          ui.toast('重启指令已发出（服务正在断开：' + errText(e) + '），稍后刷新页面', 'warn');
        });
      });
    }

    return {
      html: '<div class="res-page"></div>',
      mount: function (node) {
        root = node;
        render();
        load();
      }
    };
  }

  AYA.registerPage({
    key: 'system',
    label: '系统与更新',
    group: '资源',
    icon: 'shield',
    adminOnly: true,
    order: 63,
    view: view
  });
})();
