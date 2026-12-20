/* Ayabot-Enhanced WebUI v2 · 外壳
 * 归属：shell-dev。依赖 lead 提供的 api.js / ui.js（不要在本文件里改它们）。
 * 产品身份：这是 Ayabot-Enhanced 改版（上游为 yujianke100/ayabot），界面文案统一用 Ayabot-Enhanced。
 * 职责：登录态探测 / 侧栏导航 / 顶栏（标题+面包屑+机器人总状态+用户菜单）/ 哈希路由 / 命令面板 / 明暗主题。
 *
 * 加载顺序：api.js → ui.js → shell.js → pages/*.js。
 * 页面模块文件末尾调用 AYA.registerPage({...}) 注册；外壳在 DOMContentLoaded 后启动，
 * 因此所有页面模块都已注册完毕。
 */
(function () {
  'use strict';

  var AYA = (window.AYA = window.AYA || {});
  if (!AYA.ui || !AYA.api) return; // 地基没加载就先别动，避免半成品界面

  var ui = AYA.ui;
  var api = AYA.api;
  var h = ui.h;
  var fmt = ui.fmt;

  var THEME_KEY = 'ayabot.theme';
  var REMEMBER_KEY = 'ayabot.login.remember';
  var DEFAULT_PAGE = 'overview';
  /* 正式产品身份：改版仓库 MildewD/Ayabot-Enhanced。界面所有品牌字样都取这里，
     以后改名只动这一处。 */
  var BRAND = 'Ayabot-Enhanced';

  /* ══ 状态 ══════════════════════════════════════════════════════ */
  var state = {
    authed: false,
    username: '',
    role: '',
    roleKnown: false,
    mustReset: false,
    rooms: [],
    theme: 'dark',
    route: { name: DEFAULT_PAGE, params: {} },
    mounted: false,
    version: null
  };

  var booted = false;
  var waiters = [];       // AYA.ready(fn) 订阅者
  var currentUnmount = null;
  var pollTimer = null;

  /* ══ 页面注册表 ════════════════════════════════════════════════ */
  var pages = [];
  AYA.pages = pages;

  var GROUP_ORDER = { '监控': 1, '配置': 2, '资源': 3, '系统': 4 };

  function normPage(def) {
    return {
      key: String(def.key),
      label: def.label || def.key,
      group: def.group || '其他',
      icon: def.icon || 'dots',
      adminOnly: !!def.adminOnly,
      order: def.order === undefined ? 100 : Number(def.order),
      view: def.view
    };
  }

  /** 注册页面：{key,label,group,icon,adminOnly,order,view} */
  AYA.registerPage = function (def) {
    if (!def || !def.key) return;
    var p = normPage(def);
    for (var i = 0; i < pages.length; i++) {
      if (pages[i].key === p.key) { pages[i] = p; if (state.mounted) renderNav(); return p; }
    }
    pages.push(p);
    if (state.mounted) renderNav();
    return p;
  };

  function sortedPages() {
    return pages.slice().sort(function (a, b) {
      var ga = GROUP_ORDER[a.group] || 9, gb = GROUP_ORDER[b.group] || 9;
      if (ga !== gb) return ga - gb;
      if (a.group !== b.group) return a.group < b.group ? -1 : 1;
      if (a.order !== b.order) return a.order - b.order;
      return a.label < b.label ? -1 : 1;
    });
  }

  function pageByKey(key) {
    for (var i = 0; i < pages.length; i++) if (pages[i].key === key) return pages[i];
    return null;
  }

  /** 非管理员隐藏 adminOnly 页面；角色未知（刷新后无本地缓存）时按可见处理，后端仍会二次鉴权 */
  function visiblePages() {
    return sortedPages().filter(function (p) {
      if (!p.adminOnly) return true;
      return !state.roleKnown || state.role === 'admin';
    });
  }

  /* ══ 记住账号密码 ══════════════════════════════════════════════ */
  /* 存在浏览器 localStorage 里（本机、明文）。WebView2 的用户数据目录在
     data/webview，属于本机数据；公用电脑请不要勾选。 */
  function loadRemembered() {
    try {
      var raw = localStorage.getItem(REMEMBER_KEY);
      if (!raw) return null;
      var obj = JSON.parse(raw);
      if (!obj || !obj.username || !obj.password) return null;
      return {
        username: String(obj.username),
        password: decodeURIComponent(escape(atob(String(obj.password))))
      };
    } catch (e) { return null; }
  }

  function saveRemembered(username, password) {
    try {
      localStorage.setItem(REMEMBER_KEY, JSON.stringify({
        username: String(username || ''),
        password: btoa(unescape(encodeURIComponent(String(password || ''))))
      }));
    } catch (e) { /* 隐私模式忽略 */ }
  }

  function clearRemembered() {
    try { localStorage.removeItem(REMEMBER_KEY); } catch (e) { /* 忽略 */ }
  }

  /* ══ 主题 ══════════════════════════════════════════════════════ */
  function savedTheme() {
    try { return localStorage.getItem(THEME_KEY) || ''; } catch (e) { return ''; }
  }

  function applyTheme(t, silent) {
    state.theme = t === 'light' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', state.theme);
    try { localStorage.setItem(THEME_KEY, state.theme); } catch (e) { /* 隐私模式忽略 */ }
    if (!silent && state.mounted) { renderUserMenu(); ui.toast(state.theme === 'light' ? '已切换到亮色主题' : '已切换到暗色主题'); }
  }

  function toggleTheme() { applyTheme(state.theme === 'light' ? 'dark' : 'light'); }

  /* ══ 哈希路由 ══════════════════════════════════════════════════ */
  function parseHash() {
    var raw = String(location.hash || '').replace(/^#\/?/, '');
    var qi = raw.indexOf('?');
    var path = qi >= 0 ? raw.slice(0, qi) : raw;
    var query = qi >= 0 ? raw.slice(qi + 1) : '';
    var seg = path.split('/').filter(function (s) { return s !== ''; });
    var name = seg[0] || DEFAULT_PAGE;
    var params = {};
    if (name === 'room' && seg[1]) params.id = decodeURIComponent(seg[1]);
    if (query) {
      query.split('&').forEach(function (kv) {
        if (!kv) return;
        var i = kv.indexOf('=');
        var k = decodeURIComponent(i < 0 ? kv : kv.slice(0, i));
        var v = i < 0 ? '' : decodeURIComponent(kv.slice(i + 1));
        params[k] = v;
      });
    }
    return { name: name, params: params, path: path };
  }

  function buildHash(name, params) {
    params = params || {};
    var hash = '#/' + name;
    if (name === 'room' && params.id) hash += '/' + encodeURIComponent(params.id);
    var extra = [];
    for (var k in params) {
      if (!params.hasOwnProperty(k) || k === 'id') continue;
      var v = params[k];
      if (v === undefined || v === null || v === '') continue;
      extra.push(encodeURIComponent(k) + '=' + encodeURIComponent(v));
    }
    if (extra.length) hash += '?' + extra.join('&');
    return hash;
  }

  /** 跳转：go('room', {id:'22758799'}) */
  function go(name, params) {
    var hash = buildHash(name, params);
    if (location.hash === hash) renderRoute();
    else location.hash = hash;
  }

  /* ══ 顶栏 / 内容区渲染 ═════════════════════════════════════════ */
  function appShellNode() {
    var rail = h('aside', { class: 'rail', id: 'rail' }, [
      h('div', { class: 'brand' }, [
        h('div', { class: 'mark', text: 'AE' }),
        h('div', {}, [h('b', { text: BRAND }), h('span', { text: 'Console v2' })])
      ]),
      h('div', { class: 'scroll' }, [h('nav', { id: 'nav', 'aria-label': '主导航' })]),
      h('div', { class: 'railfoot', id: 'railfoot' })
    ]);

    var top = h('header', { class: 'top' }, [
      h('button', {
        class: 'icon-btn rail-toggle', 'aria-label': '展开导航',
        onclick: function () { var app = ui.el('.app'); if (app) app.classList.toggle('rail-open'); }
      }, ui.svg('dots', 16)),
      h('div', { class: 'titles' }, [
        h('h1', { id: 'ptitle', text: '运行总览' }),
        h('nav', { class: 'crumbs', id: 'crumbs', 'aria-label': '面包屑' })
      ]),
      h('div', { class: 'spacer' }),
      h('button', {
        class: 'cmdk', id: 'cmdk-btn', type: 'button', 'aria-label': '打开命令面板',
        onclick: function () { openPalette(); }
      }, [ui.svg('search', 14), h('span', { text: '搜索页面 / 房间 / 配置项' }), h('kbd', { text: shortcutLabel() })]),
      h('span', { class: 'chip', id: 'health', text: '状态检查中…' }),
      h('div', { class: 'um', id: 'um' })
    ]);

    return h('div', { class: 'app' }, [
      h('div', { class: 'rail-scrim', onclick: function () { var app = ui.el('.app'); if (app) app.classList.remove('rail-open'); } }),
      rail,
      h('div', { class: 'main' }, [top, h('div', { class: 'view', id: 'view' })])
    ]);
  }

  function shortcutLabel() {
    var mac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || '');
    return mac ? '⌘ K' : 'Ctrl K';
  }

  function mountApp() {
    var app = document.getElementById('app');
    if (!app) return;
    ui.clear(app);
    app.appendChild(appShellNode());
    state.mounted = true;
    document.addEventListener('keydown', onGlobalKey);
    document.addEventListener('click', onDocClick, true);
    document.addEventListener('visibilitychange', onVisibility);
    // 顺序要紧：先把 state.route 解析出来（renderRoute 内部会做），再画导航，
    // 否则首次进入 #/system 这种深链时导航会高亮成默认页。
    state.route = parseHash();
    renderRailFoot();
    renderUserMenu();
    renderHealth();
    renderNav();
    loadVersion();
  }

  /* ── 侧栏导航 ───────────────────────────────────────────────── */
  function navBadge(key) {
    if (key === 'rooms') {
      var n = state.rooms.length;
      return n ? String(n) : '';
    }
    return '';
  }

  function renderNav() {
    var nav = document.getElementById('nav');
    if (!nav) return;
    ui.clear(nav);
    var list = visiblePages();
    var groups = [];
    list.forEach(function (p) { if (groups.indexOf(p.group) < 0) groups.push(p.group); });
    if (!groups.length) {
      nav.appendChild(h('p', { class: 'nav-empty', text: '还没有已注册的页面' }));
      return;
    }
    // 兜底：首帧 state.route 可能还没写（挂载顺序 / 直接深链进入），自己解析一次哈希，
    // 避免导航高亮退化成默认页。
    var cur = (state.route && state.route.name) ? state.route.name : parseHash().name;
    var active = cur === 'room' ? 'room' : cur;
    groups.forEach(function (g) {
      var box = h('div', { class: 'navgroup' }, [h('p', { text: g })]);
      list.filter(function (p) { return p.group === g; }).forEach(function (p) {
        var on = p.key === active;
        var badge = navBadge(p.key);
        box.appendChild(h('button', {
          class: 'navlink' + (on ? ' on' : ''),
          type: 'button',
          'aria-current': on ? 'page' : null,
          onclick: function () {
            var app = ui.el('.app'); if (app) app.classList.remove('rail-open');
            go(p.key);
          }
        }, [ui.svg(p.icon, 16), h('span', { text: p.label }), badge ? h('em', { text: badge }) : null]));
      });
      nav.appendChild(box);
    });
  }

  function renderRailFoot() {
    var el = document.getElementById('railfoot');
    if (!el) return;
    ui.clear(el);
    el.appendChild(h('div', { class: 'rf-brand' }, [h('b', { text: BRAND }), h('span', { text: location.host || '本地预览' })]));
    el.appendChild(h('div', { text: versionText() }));
  }

  /** 版本号可能自带 v 前缀（后端返回 v1.2.5），统一成「版本 v1.2.5」而不是「版本 vv1.2.5」 */
  function withV(v) {
    var s = String(v === undefined || v === null || v === '' ? '—' : v);
    return /^v/i.test(s) ? s : 'v' + s;
  }

  function versionText() {
    if (!state.version) return '版本读取中…';
    var v = state.version;
    if (v.error) return '版本 ' + withV(v.current);
    return '版本 ' + withV(v.current) + (v.has_update ? ' · 有新版本 ' + withV(v.latest) : ' · 已是最新');
  }

  function loadVersion() {
    api.get('/api/update/check').then(function (v) {
      state.version = v || {};
      renderRailFoot();
      renderPaletteStatic();
    }, function () { state.version = { current: '—' }; renderRailFoot(); });
  }

  /* ── 机器人总状态 ───────────────────────────────────────────── */
  function healthInfo() {
    var rooms = state.rooms || [];
    var total = rooms.length;
    var running = rooms.filter(function (r) { return r.status === 'running'; }).length;
    var crashed = rooms.filter(function (r) { return r.recent_crash; }).length;
    var needLogin = rooms.filter(function (r) { return r.auth_status === 'needs_login'; }).length;
    var stale = rooms.filter(function (r) {
      return r.status === 'running' && (r.heartbeat_age === undefined || r.heartbeat_age > 90);
    }).length;
    if (!total) return { kind: '', text: '暂无房间', title: '还没有房间，去「房间机架」新建一个' };
    if (crashed) return { kind: 'bad', text: crashed + ' 个房间刚崩溃', title: '最近 15 分钟内有崩溃记录' };
    if (needLogin) return { kind: 'warn', text: needLogin + ' 个房间待扫码', title: 'B 站凭证失效，需要重新扫码登录' };
    if (stale) return { kind: 'warn', text: stale + ' 个房间心跳异常', title: '心跳超过 90 秒未更新' };
    if (running) return { kind: 'live', text: '机器人在线 ' + running + '/' + total, title: running + ' 个房间正在运行' };
    return { kind: '', text: '全部已停止', title: '共 ' + total + ' 个房间，当前都没在跑' };
  }

  function renderHealth() {
    var el = document.getElementById('health');
    if (!el) return;
    var info = healthInfo();
    el.className = 'chip' + (info.kind ? ' ' + info.kind : '');
    el.title = info.title || '';
    ui.clear(el);
    el.appendChild(h('span', { class: 'dotmark', text: '●' }));
    el.appendChild(h('span', { text: info.text }));
  }

  /* ── 用户菜单 ───────────────────────────────────────────────── */
  function renderUserMenu() {
    var host = document.getElementById('um');
    if (!host) return;
    ui.clear(host);
    var pop = h('div', { class: 'um-pop hidden', role: 'menu' });

    pop.appendChild(h('div', { class: 'um-head' }, [
      h('b', { text: state.username || '未登录' }),
      h('span', { class: 'badge' + (state.role === 'admin' ? ' acc' : ''), text: state.role || '未知角色' })
    ]));
    pop.appendChild(menuItem('key', '修改密码', function () { closePop(); openPasswordDialog(false); }));
    pop.appendChild(menuItem(state.theme === 'light' ? 'moon' : 'sun',
      state.theme === 'light' ? '切换到暗色主题' : '切换到亮色主题',
      function () { closePop(); toggleTheme(); }));
    pop.appendChild(h('div', { class: 'um-sep' }));
    pop.appendChild(menuItem('logout', '退出登录', function () { closePop(); logout(); }, 'danger'));

    var btn = h('button', {
      class: 'um-btn', type: 'button', 'aria-haspopup': 'menu', 'aria-expanded': 'false',
      onclick: function (e) {
        e.stopPropagation();
        var open = pop.classList.contains('hidden');
        closeAllPops();
        if (open) { pop.classList.remove('hidden'); btn.setAttribute('aria-expanded', 'true'); }
      }
    }, [
      h('span', { class: 'um-av', text: ui.initials(state.username || 'A') }),
      h('span', { class: 'um-name', text: state.username || '未登录' }),
      ui.svg('down', 13)
    ]);

    function closePop() { pop.classList.add('hidden'); btn.setAttribute('aria-expanded', 'false'); }
    host.appendChild(btn);
    host.appendChild(pop);
  }

  function menuItem(icon, label, onClick, kind) {
    return h('button', {
      class: 'um-item' + (kind ? ' ' + kind : ''), type: 'button', role: 'menuitem', onclick: onClick
    }, [ui.svg(icon, 15), h('span', { text: label })]);
  }

  function closeAllPops() {
    ui.els('.um-pop').forEach(function (p) { p.classList.add('hidden'); });
    ui.els('.um-btn').forEach(function (b) { b.setAttribute('aria-expanded', 'false'); });
  }

  function onDocClick(e) {
    if (!e.target.closest || !e.target.closest('.um')) closeAllPops();
  }

  /* ══ 路由渲染 ══════════════════════════════════════════════════ */
  function setTitle(title, crumbs) {
    var t = document.getElementById('ptitle');
    var c = document.getElementById('crumbs');
    if (t) t.textContent = title;
    // 标签页标题跟着页面走；只加品牌后缀，不覆盖 lead 在 index.html 定的 <title>
    document.title = (title ? title + ' · ' : '') + BRAND;
    if (!c) return;
    ui.clear(c);
    (crumbs || []).forEach(function (item, i) {
      if (i) c.appendChild(ui.svg('right', 12));
      c.appendChild(h('span', { class: item.strong ? 'cb-strong' : '', text: item.text }));
    });
  }

  function roomById(id) {
    for (var i = 0; i < state.rooms.length; i++) {
      if (String(state.rooms[i].room_id) === String(id)) return state.rooms[i];
    }
    return null;
  }

  function renderRoute() {
    if (!state.authed) { mountLogin(); return; }
    var route = parseHash();
    state.route = route;
    if (route.name === 'login') { go(route.params.next || DEFAULT_PAGE); return; }

    var page = pageByKey(route.name);
    var view = document.getElementById('view');
    if (!view) return;
    if (currentUnmount) { try { currentUnmount(); } catch (e) { /* 页面自己清理失败不阻塞 */ } currentUnmount = null; }
    ui.clear(view);

    // 面包屑与标题
    if (route.name === 'room') {
      var room = roomById(route.params.id);
      setTitle(room ? (room.room_name || room.bot_name || '房间控制台') : '房间控制台', [
        { text: '房间机架' }, { text: '#' + (route.params.id || '—'), strong: true }
      ]);
    } else if (page) {
      setTitle(page.label, [{ text: page.group }, { text: page.label, strong: true }]);
    } else {
      setTitle('未找到页面', [{ text: '404', strong: true }]);
    }

    if (!page) {
      view.appendChild(ui.empty(
        '页面「' + route.name + '」还没注册',
        '可能是该模块尚未开发完成，或链接写错了。回到运行总览看看。',
        h('button', { class: 'btn primary', text: '回到运行总览', onclick: function () { go(DEFAULT_PAGE); } })
      ));
      return;
    }
    if (page.adminOnly && state.roleKnown && state.role !== 'admin') {
      view.appendChild(ui.empty('需要管理员权限', '当前账号是「' + state.role + '」，这个页面只对管理员开放。'));
      return;
    }
    if (typeof page.view !== 'function') {
      view.appendChild(ui.empty('页面「' + page.label + '」缺少 view()', '模块注册了页面但没给渲染函数。'));
      return;
    }

    var ctx = {
      api: api, ui: ui, state: state, route: route, go: go,
      shell: { refreshRooms: refreshRooms, setTitle: setTitle, openPalette: openPalette }
    };
    try {
      var out = page.view(ctx);
      var mountedHost = null;
      if (typeof out === 'string') {
        view.innerHTML = out;
      } else if (out && (out.node || out.html !== undefined)) {
        // 支持三种返回：{html, mount} / {node, mount} / 纯 HTML 字符串
        if (out.node) { view.appendChild(out.node); }
        else if (typeof out.html === 'string') { view.innerHTML = out.html; }
        else if (out.html) { view.appendChild(out.html); }
        mountedHost = out.host || view;
      } else {
        view.appendChild(ui.empty('页面「' + page.label + '」没有内容', 'view() 需要返回 {html, mount}、{node, mount} 或 HTML 字符串。'));
        return;
      }
      if (out && typeof out.mount === 'function') {
        var un = out.mount(mountedHost || view);
        if (typeof un === 'function') currentUnmount = un;
        else if (out && typeof out.unmount === 'function') currentUnmount = out.unmount;
      }
    } catch (err) {
      view.appendChild(ui.empty('页面渲染失败', String(err && err.message || err),
        h('button', { class: 'btn', text: '重试', onclick: function () { renderRoute(); } })));
      if (window.console) console.error('[shell] 页面渲染失败', page.key, err);
    }
  }

  function onHashChange() {
    closePalette();
    closeAllPops();
    renderRoute();
    renderNav();
  }

  /* ══ 登录态 ════════════════════════════════════════════════════ */
  function showBootSpinner() {
    var app = document.getElementById('app');
    if (!app) return;
    ui.clear(app);
    app.appendChild(ui.spinner('正在检查登录状态…'));
  }

  function mountError(err) {
    var app = document.getElementById('app');
    if (!app) return;
    ui.clear(app);
    var box = h('div', { class: 'login-wrap' }, [
      h('div', { class: 'login-card' }, [
        h('div', { class: 'mark', text: 'A' }),
        h('h1', { text: '连不上 WebUI 服务' }),
        h('p', { class: 'sub', text: String(err && err.message || err || '未知错误') }),
        h('button', { class: 'btn primary wide', text: '重试', onclick: function () { boot2(); } })
      ])
    ]);
    app.appendChild(box);
  }

  var loginEls = null;

  function mountLogin() {
    var app = document.getElementById('app');
    if (!app) return;
    closePalette();
    state.mounted = false;
    ui.clear(app);

    var errBox = h('div', { class: 'login-err hidden' });
    var saved = loadRemembered();
    var userInput = ui.input({ id: 'lg-user', name: 'username', autocomplete: 'username', placeholder: '用户名' });
    var passInput = ui.input({ id: 'lg-pass', name: 'password', type: 'password', autocomplete: 'current-password', placeholder: '密码' });
    var rememberOn = !!saved;
    var rememberBox = ui.switch(rememberOn, function (on) { rememberOn = !!on; }, '记住账号和密码');
    if (saved) {
      userInput.value = saved.username;
      passInput.value = saved.password;
    }
    var submit = h('button', { class: 'btn primary wide lg', type: 'submit', text: '登录' });
    var form = h('form', { class: 'login-form', onsubmit: onSubmit }, [
      errBox,
      ui.field('用户名', userInput),
      ui.field('密码', passInput),
      h('div', { class: 'login-remember' }, [rememberBox]),
      submit
    ]);

    var card = h('div', { class: 'login-card' }, [
      h('div', { class: 'mark', text: 'AE' }),
      h('h1', { text: BRAND }),
      h('p', { class: 'sub', text: '直播机器人控制台 · 登录后管理房间与配置' }),
      form,
      h('div', { class: 'login-note' }, [
        h('div', { text: '账号来自 config.yaml 或「系统用户」。' }),
        h('div', { text: '首次登录的默认密码必须改掉才能继续使用。' })
      ])
    ]);

    app.appendChild(h('div', { class: 'login-wrap' }, [card]));
    loginEls = { errBox: errBox, submit: submit, userInput: userInput, passInput: passInput, form: form };
    setTimeout(function () { if (userInput.value) passInput.focus(); else userInput.focus(); }, 40);

    function onSubmit(e) {
      e.preventDefault();
      var u = userInput.value.trim();
      var p = passInput.value;
      if (!u || !p) { showLoginError('请填写用户名和密码'); return; }
      errBox.classList.add('hidden');
      submit.disabled = true;
      submit.textContent = '登录中…';
      api.post('/api/login', { username: u, password: p }).then(function (data) {
        submit.disabled = false;
        submit.textContent = '登录';
        state.authed = true;
        state.username = (data && data.username) || u;
        state.role = (data && data.role) || 'user';
        state.roleKnown = true;
        state.mustReset = !!(data && data.must_reset_password);
        if (rememberOn) saveRemembered(u, p); else clearRemembered();
        try { sessionStorage.removeItem('ayabot.loggedout'); } catch (e) { /* 忽略 */ }
        ui.toast('欢迎回来，' + state.username);
        enterApp();
      }, function (err) {
        submit.disabled = false;
        submit.textContent = '登录';
        var msg = String(err && err.message || err);
        if (err && err.code === 403) msg = '用户名或密码不正确';
        showLoginError(msg);
        passInput.value = '';
        passInput.focus();
      });
    }
  }

  function showLoginError(msg) {
    if (!loginEls) return;
    loginEls.errBox.textContent = msg;
    loginEls.errBox.classList.remove('hidden');
  }

  /* ── 改密（含首次登录强制） ─────────────────────────────────── */
  function passwordForm(forced) {
    var oldI = ui.input({ type: 'password', autocomplete: 'current-password', placeholder: forced ? '默认密码' : '当前密码' });
    var newI = ui.input({ type: 'password', autocomplete: 'new-password', placeholder: '至少 4 位' });
    var repI = ui.input({ type: 'password', autocomplete: 'new-password', placeholder: '再输一次' });
    var nameI = ui.input({ value: state.username, placeholder: '用户名' });
    var errBox = h('div', { class: 'login-err hidden' });
    var body = h('div', {}, [
      errBox,
      forced ? h('p', { class: 'dlgtext-lead', text: '这是首次登录（或密码已被重置），必须设置新密码才能继续。' }) : null,
      ui.field('原密码', oldI, forced ? 'config.yaml 里的默认密码' : null),
      ui.field('新密码', newI, '至少 4 位，建议 10 位以上'),
      ui.field('确认新密码', repI),
      ui.field('用户名', nameI, '改用户名可选；留空表示不改')
    ]);
    return {
      body: body,
      read: function () {
        var o = oldI.value, n = newI.value, r = repI.value;
        if (!o || !n) throw new Error('原密码和新密码都要填');
        if (n.length < 4) throw new Error('新密码至少 4 位');
        if (n !== r) throw new Error('两次输入的新密码不一致');
        return { old_password: o, new_password: n, new_username: nameI.value.trim() === state.username ? '' : nameI.value.trim() };
      },
      onError: function (msg) { errBox.textContent = msg; errBox.classList.remove('hidden'); }
    };
  }

  function openPasswordDialog(forced) {
    var f = passwordForm(forced);
    dialog().then(function (v) {
      if (v !== 'save') { if (forced) forcePasswordDialog(); return; }
      var payload;
      try { payload = f.read(); } catch (e) { f.onError(e.message); if (forced) forcePasswordDialog(); return; }
      api.post('/api/user/password', payload).then(function (res) {
        state.mustReset = false;
        if (res && res.new_username) state.username = res.new_username;
        clearRemembered();
        renderUserMenu();
        ui.toast('密码已更新');
      }, function (err) {
        f.onError(String(err && err.message || err));
        if (forced) forcePasswordDialog();
      });
    });

    function dialog() {
      return ui.dialog({
        title: forced ? '首次登录 · 请修改密码' : '修改密码',
        body: f.body,
        persistent: forced,
        actions: forced
          ? [{ text: '保存新密码', value: 'save', primary: true }]
          : [{ text: '取消', value: false }, { text: '保存', value: 'save', primary: true }]
      });
    }
  }

  /** 强制改密：关掉就再弹一次，直到改成功 */
  function forcePasswordDialog() {
    if (!state.mustReset) return;
    ui.dialog({
      title: '首次登录 · 请修改密码',
      body: buildForcedBody(),
      persistent: true,
      actions: [{ text: '保存新密码', value: 'save', primary: true }]
    }).then(function (v) {
      if (v !== 'save') { forcePasswordDialog(); return; }
      var st = forcedState;
      var payload;
      try { payload = st.read(); } catch (e) { st.onError(e.message); forcePasswordDialog(); return; }
      api.post('/api/user/password', payload).then(function (res) {
        state.mustReset = false;
        if (res && res.new_username) state.username = res.new_username;
        clearRemembered();
        renderUserMenu();
        ui.toast('密码已更新，请记住新密码');
      }, function (err) {
        st.onError(String(err && err.message || err));
        forcePasswordDialog();
      });
    });
  }

  var forcedState = null;
  function buildForcedBody() {
    var f = passwordForm(true);
    forcedState = f;
    return f.body;
  }

  function logout() {
    // 后端没有 /api/logout 路由（旧版也是前端本地清会话），所以这里不发请求，
    // 避免在控制台留 404。会话 cookie 是 httponly，JS 清不掉，服务端会按超时自然失效。
    state.authed = false;
    state.mounted = false;
    state.username = '';
    state.role = '';
    state.roleKnown = false;
    state.rooms = [];
    state.mustReset = false;
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
    document.removeEventListener('keydown', onGlobalKey);
    document.removeEventListener('click', onDocClick, true);
    document.removeEventListener('visibilitychange', onVisibility);
    // 主动退出时不让自动登录把人又拉回来（记住的账号密码仍保留在登录框里）
    try { sessionStorage.setItem('ayabot.loggedout', '1'); } catch (e) { /* 忽略 */ }
    location.hash = '#/login';
    mountLogin();
    ui.toast('已退出登录（浏览器端会话已结束）');
  }

  /* ══ 命令面板 ══════════════════════════════════════════════════ */
  var CONFIG_TERMS = [
    { label: '进房欢迎', kw: 'welcome_enabled', page: 'settings', keys: 'welcome 欢迎 进房' },
    { label: '礼物感谢', kw: 'thanks_enabled', page: 'settings', keys: 'thanks 感谢 礼物' },
    { label: '盲盒查询', kw: 'blindbox_enabled', page: 'settings', keys: 'blindbox 盲盒' },
    { label: '上舰欢迎', kw: 'guard_welcome_enabled', page: 'settings', keys: 'guard 舰长 大航海' },
    { label: '定时消息', kw: 'periodic_message_enabled', page: 'settings', keys: 'periodic 定时 循环' },
    { label: '弹幕记录', kw: 'danmaku_log_enabled', page: 'settings', keys: 'danmaku 弹幕 记录' },
    { label: '关键词回复', kw: 'keyword_reply', page: 'settings', keys: 'keyword 关键词 回复' },
    { label: '关键词过滤', kw: 'keyword_filter', page: 'settings', keys: 'filter 过滤 屏蔽' },
    { label: 'AI 回复 / 唤醒词', kw: 'llm', page: 'settings', keys: 'llm ai 唤醒词 模型 提示词' },
    { label: '冷却时间', kw: 'cooldown', page: 'settings', keys: 'cooldown 冷却 间隔' },
    { label: '发送限流', kw: 'rate_limit', page: 'settings', keys: 'rate limit 限流 队列 重试' },
    { label: '机器人名称', kw: 'bot_name', page: 'settings', keys: 'bot name 机器人 名称' },
    { label: '直播间号', kw: 'room_display_id', page: 'settings', keys: 'room 直播间 房间号' },
    { label: 'WebUI 端口', kw: 'web_ui', page: 'settings', keys: 'port 端口 host webui' },
    { label: '运行参数 / 时区', kw: 'runtime', page: 'settings', keys: 'runtime 时区 日志级别 poll' },
    { label: '礼物保留天数', kw: 'gift_retention_days', page: 'settings', keys: 'retention 保留 天数' },
    { label: 'UID 黑名单', kw: 'uid_blacklist', page: 'settings', keys: 'uid blacklist 黑名单' },
    { label: '点赞 / 分享 / 关注答谢', kw: 'like_thanks_enabled', page: 'settings', keys: 'like share follow 点赞 分享 关注' },
    { label: 'PK 战报', kw: 'pk_report_enabled', page: 'settings', keys: 'pk 战报' },
    { label: '未开播也运行', kw: 'run_when_not_live', page: 'settings', keys: 'run 未开播 无人直播' },
    { label: 'B站账号 / 扫码登录', kw: 'accounts', page: 'accounts', keys: 'bili 账号 扫码 登录 cookie' },
    { label: '系统用户', kw: 'users', page: 'users', keys: 'user 用户 权限 角色' },
    { label: '更新检查', kw: 'update', page: 'system', keys: 'update 更新 版本' },
    { label: '重启 WebUI / 全部机器人', kw: 'restart', page: 'system', keys: 'restart 重启' }
  ];

  var paletteEl = null;
  var paletteItems = [];
  var paletteSel = 0;

  function paletteSource(q) {
    var items = [];
    var query = String(q || '').trim().toLowerCase();

    visiblePages().forEach(function (p) {
      items.push({
        kind: '页面', label: p.label, meta: p.group, icon: p.icon,
        search: (p.label + ' ' + p.key + ' ' + p.group).toLowerCase(),
        run: function () { go(p.key); }
      });
    });
    (state.rooms || []).forEach(function (r) {
      var name = r.room_name || r.bot_name || ('房间 ' + r.room_id);
      var st = r.status === 'running' ? '运行中' : r.status === 'stopped' ? '已停止' : (r.status || '');
      items.push({
        kind: '房间', label: name, meta: '#' + r.room_id + (st ? ' · ' + st : ''), icon: 'rooms',
        search: (name + ' ' + r.room_id + ' ' + (r.bot_name || '') + ' ' + (r.account_nick || '')).toLowerCase(),
        run: function () { go('room', { id: r.room_id }); }
      });
    });
    CONFIG_TERMS.forEach(function (t) {
      items.push({
        kind: '配置项', label: t.label, meta: t.kw, icon: 'sliders',
        search: (t.label + ' ' + t.kw + ' ' + (t.keys || '')).toLowerCase(),
        run: function () {
          if (pageByKey(t.page)) go(t.page, { kw: t.kw });
          else go(DEFAULT_PAGE);
        }
      });
    });
    if (!query) return items.slice(0, 24);

    var scored = [];
    items.forEach(function (it) {
      var s = it.search;
      var i = s.indexOf(query);
      if (i < 0) return;
      var score = (s.indexOf(query) === 0 ? 0 : 1) * 100 + i;
      if (it.label.toLowerCase().indexOf(query) >= 0) score -= 50;
      scored.push({ it: it, score: score });
    });
    scored.sort(function (a, b) { return a.score - b.score; });
    return scored.slice(0, 40).map(function (x) { return x.it; });
  }

  function openPalette() {
    if (!state.authed || (paletteEl && paletteEl.parentNode)) return;
    var input = h('input', {
      type: 'text', id: 'cmdk-input', placeholder: '搜索页面、房间、配置项…', 'aria-label': '命令面板搜索',
      role: 'combobox', autocomplete: 'off', 'aria-controls': 'cmdk-list',
      oninput: function () { fillList(input.value); },
      onkeydown: onPaletteKey
    });
    var list = h('div', { class: 'cmdk-list', id: 'cmdk-list', role: 'listbox' });
    var panel = h('div', { class: 'cmdk-panel', role: 'dialog', 'aria-modal': 'true' }, [input, list]);
    var ovl = h('div', { class: 'cmdk-ovl', onmousedown: function (e) { if (e.target === ovl) closePalette(); } }, [panel]);
    document.body.appendChild(ovl);
    paletteEl = ovl;
    fillList('');
    setTimeout(function () { input.focus(); }, 20);

    function fillList(q) {
      paletteItems = paletteSource(q);
      paletteSel = 0;
      ui.clear(list);
      if (!paletteItems.length) {
        list.appendChild(h('div', { class: 'cmdk-empty', text: '没有匹配项，试试「房间」「欢迎」「限流」' }));
        return;
      }
      paletteItems.forEach(function (it, i) {
        var row = h('div', {
          class: 'cmdk-item' + (i === paletteSel ? ' sel' : ''), role: 'option',
          onclick: function () { pick(i); },
          onmousemove: function () { select(i); }
        }, [
          ui.svg(it.icon || 'dots', 15),
          h('span', { class: 'cmd-label', text: it.label }),
          h('span', { class: 'meta', text: it.kind + (it.meta ? ' · ' + it.meta : '') })
        ]);
        list.appendChild(row);
      });
    }

    function select(i) {
      paletteSel = Math.max(0, Math.min(i, paletteItems.length - 1));
      Array.prototype.forEach.call(list.children, function (c, idx) {
        if (c.classList) c.classList.toggle('sel', idx === paletteSel);
      });
      var cur = list.children[paletteSel];
      if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: 'nearest' });
    }

    function pick(i) {
      var it = paletteItems[i];
      if (!it) return;
      closePalette();
      it.run();
    }

    function onPaletteKey(e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); select(paletteSel + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); select(paletteSel - 1); }
      else if (e.key === 'Enter') { e.preventDefault(); pick(paletteSel); }
      else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closePalette(); }
      else if (e.key === 'Tab') { e.preventDefault(); }
    }
  }

  function closePalette() {
    if (paletteEl && paletteEl.parentNode) paletteEl.parentNode.removeChild(paletteEl);
    paletteEl = null;
  }

  function renderPaletteStatic() { /* 版本等静态项变化时无需重建，打开时现取 */ }

  /* ══ 全局事件 ══════════════════════════════════════════════════ */
  function onGlobalKey(e) {
    if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K')) {
      e.preventDefault();
      if (paletteEl) closePalette(); else openPalette();
      return;
    }
    if (e.key === 'Escape') {
      if (paletteEl) { closePalette(); return; }
      var app = ui.el('.app');
      if (app) app.classList.remove('rail-open');
      closeAllPops();
    }
  }

  function onVisibility() {
    if (document.visibilityState === 'visible' && state.authed) refreshRooms();
  }

  /** 刷新房间列表（顶栏状态 + 侧栏徽标 + 命令面板都用它） */
  function refreshRooms() {
    return api.get('/api/rooms').then(function (res) {
      state.rooms = (res && res.rooms) || [];
      renderHealth();
      renderNav();
      return state.rooms;
    }, function (err) {
      if (err && err.code === 401) {
        // 会话过期：有记住的账号密码就自动重新登录，否则回登录页
        autoLogin().then(function (ok) {
          if (ok) { state.mounted = true; renderRoute(); renderNav(); return; }
          state.authed = false;
          mountLogin();
        });
      }
      return state.rooms;
    });
  }

  /* 房间状态 60 秒兜底刷新（页面自己也可以更勤地刷） */
  function startPoll() {
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(function () {
      if (state.authed && document.visibilityState !== 'hidden') refreshRooms();
    }, 60000);
  }

  /* ══ 启动 ══════════════════════════════════════════════════════ */
  /** 取调试/深链开关：?x=1 或 #/page?x=1 都支持（后者方便静态预览直接贴链接） */
  function flag(name) {
    var v = null;
    try { v = new URLSearchParams(location.search).get(name); } catch (e) { v = null; }
    if (v === null || v === undefined || v === '') {
      var p = parseHash().params;
      v = p && p[name] !== undefined ? p[name] : null;
    }
    return v;
  }

  function queryFlag(name) { return flag(name); }

  /** 用记住的账号密码自动登录；成功返回 Promise<true>，没记住或失败返回 Promise<false> */
  function autoLogin() {
    try { if (sessionStorage.getItem('ayabot.loggedout') === '1') return Promise.resolve(false); } catch (e) { /* 忽略 */ }
    var saved = loadRemembered();
    if (!saved) return Promise.resolve(false);
    return api.post('/api/login', { username: saved.username, password: saved.password }).then(function (data) {
      state.authed = true;
      state.username = (data && data.username) || saved.username;
      state.role = (data && data.role) || 'user';
      state.roleKnown = true;
      state.mustReset = !!(data && data.must_reset_password);
      return true;
    }, function () {
      return false;
    });
  }

  /** 登录成功后把外壳挂起来（手动登录与自动登录共用） */
  function enterApp() {
    mountApp();
    var back = parseHash().name;
    go(back && back !== 'login' ? back : DEFAULT_PAGE);
    startPoll();
    if (queryFlag('palette') === '1') openPalette();
    flushWaiters();
    if (state.mustReset) forcePasswordDialog();
  }

  function boot2() {
    var app = document.getElementById('app');
    if (!app) return;
    var forcedLogin = queryFlag('login') === '1' || parseHash().name === 'login';
    if (forcedLogin) { mountLogin(); return; }
    showBootSpinner();
    api.get('/api/rooms').then(function (res) {
      state.rooms = (res && res.rooms) || [];
      state.authed = true;
      // 刷新页面时拿不到本地用户信息，用 cookie 会话探测结果先占位，用户名稍后由 /api/rooms 之外的入口补
      if (!state.username) { state.username = queryFlag('u') || '已登录'; state.role = ''; state.roleKnown = false; }
      mountApp();
      renderRoute();
      startPoll();
      if (queryFlag('palette') === '1') openPalette();
      flushWaiters();
    }, function (err) {
      if (err && err.code === 401) {
        // 会话过期（或重启后内存会话丢失）→ 有记住的账号密码就自动登录
        autoLogin().then(function (ok) {
          if (ok) {
            ui.toast('欢迎回来，' + state.username);
            enterApp();
            return;
          }
          mountLogin();
          flushWaiters();
        });
        return;
      }
      mountError(err);
    });
  }

  function flushWaiters() {
    var list = waiters.slice();
    waiters = [];
    list.forEach(function (fn) { try { fn(state); } catch (e) { if (window.console) console.error(e); } });
  }

  /** AYA.ready：外壳入口。无参调用 = 启动外壳；传函数 = 订阅「外壳已挂载」。 */
  AYA.ready = function (fn) {
    if (typeof fn === 'function') {
      if (booted && state.mounted) fn(state); else waiters.push(fn);
      return;
    }
    if (booted) return;
    booted = true;
    var qTheme = queryFlag('theme');
    applyTheme(qTheme || savedTheme() || 'dark', true);
    window.addEventListener('hashchange', onHashChange);
    boot2();
  };

  AYA.go = go;
  AYA.shell = {
    state: state, go: go, refreshRooms: refreshRooms, applyTheme: applyTheme,
    toggleTheme: toggleTheme, openPalette: openPalette, pages: pages,
    healthInfo: healthInfo
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { AYA.ready(); });
  else AYA.ready();
})();
