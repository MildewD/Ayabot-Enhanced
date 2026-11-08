/* Ayabot WebUI v2 · UI 工具库
 * 归属：lead。其他人不要改；需要新组件请发消息说「名字 / 入参 / 返回」。
 * 依赖：无。所有 DOM 都靠 document.createElement，不用 innerHTML 拼用户数据。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});
  var SVGNS = 'http://www.w3.org/2000/svg';

  /** 创建元素：h('div', {class:'x'}, [child, 'text']) */
  function h(tag, attrs, children) {
    var node = document.createElement(tag);
    set(node, attrs);
    append(node, children);
    return node;
  }

  function set(node, attrs) {
    if (!attrs) return node;
    for (var k in attrs) {
      if (!attrs.hasOwnProperty(k)) continue;
      var v = attrs[k];
      if (v === null || v === undefined || v === false) continue;
      if (k === 'class' || k === 'className') node.className = v;
      else if (k === 'text') node.textContent = v;
      else if (k === 'html') node.innerHTML = v;
      else if (k === 'style' && typeof v === 'object') { for (var s in v) if (v.hasOwnProperty(s)) node.style[s] = v[s]; }
      else if (k.slice(0, 2) === 'on' && typeof v === 'function') node.addEventListener(k.slice(2).toLowerCase(), v);
      else if (k === 'value') node.value = v;
      else if (k === 'checked' || k === 'disabled' || k === 'selected') node[k] = !!v;
      else if (k === 'dataset' && typeof v === 'object') { for (var d in v) if (v.hasOwnProperty(d)) node.dataset[d] = v[d]; }
      else node.setAttribute(k, v === true ? '' : v);
    }
    return node;
  }

  function append(node, children) {
    if (children === null || children === undefined || children === false) return node;
    if (Array.isArray(children)) { children.forEach(function (c) { append(node, c); }); return node; }
    if (children instanceof Node) { node.appendChild(children); return node; }
    node.appendChild(document.createTextNode(String(children)));
    return node;
  }

  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function clear(node) { while (node && node.firstChild) node.removeChild(node.firstChild); return node; }
  function el(sel, root) { return (root || document).querySelector(sel); }
  function els(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  /* ── 图标：内联 SVG，stroke=currentColor ─────────────────────── */
  var PATHS = {
    gauge: 'M12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4Zm0 0 4-4M3.6 19a9 9 0 1 1 16.8 0',
    rooms: 'M3 21h18M5 21V7l7-4 7 4v14M9 21v-5h6v5',
    chat: 'M21 12a8 8 0 0 1-11.6 7.1L4 21l1.9-5.4A8 8 0 1 1 21 12Z',
    sliders: 'M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4',
    bookmark: 'M6 4h12v17l-6-4-6 4V4Z',
    user: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-8 8a8 8 0 0 1 16 0',
    users: 'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 9a7 7 0 0 1 14 0M17 11a3 3 0 1 0 0-6M18 20a6 6 0 0 0-3-5.2',
    shield: 'M12 3l8 3v6c0 5-3.4 8.2-8 9-4.6-.8-8-4-8-9V6l8-3Z',
    gift: 'M20 12v9H4v-9M2 7h20v5H2zM12 7v14M12 7S10.5 3 8 3.5 8 7 8 7M12 7s1.5-4 4-3.5S16 7 16 7',
    search: 'M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16Zm10 2-4.3-4.3',
    refresh: 'M21 12a9 9 0 1 1-3-6.7M21 4v5h-5',
    play: 'M7 4l13 8-13 8V4Z',
    stop: 'M6 6h12v12H6z',
    x: 'M6 6l12 12M18 6L6 18',
    check: 'M4 12.5l5 5L20 6.5',
    plus: 'M12 5v14M5 12h14',
    down: 'M12 5v14M6 13l6 6 6-6',
    up: 'M12 19V5M6 11l6-6 6 6',
    right: 'M9 6l6 6-6 6',
    left: 'M15 6l-6 6 6 6',
    more: 'M12 6h.01M12 12h.01M12 18h.01',
    terminal: 'M4 4h16v16H4zM8 9l3 3-3 3M13 15h4',
    key: 'M15 7a4 4 0 1 0 3.4 6H21l-2 2 2 2-3 1-1-3h-1a4 4 0 0 1-1-8Z',
    clock: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-13v5l3.5 2',
    alert: 'M12 3l9.5 17H2.5L12 3Zm0 6v5m0 3h.01',
    sun: 'M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10Zm0-14v2m0 14v2M3 12h2m14 0h2M5.6 5.6l1.4 1.4m10 10 1.4 1.4m0-12.8-1.4 1.4m-10 10-1.4 1.4',
    moon: 'M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z',
    logout: 'M15 12H4m0 0 4-4m-4 4 4 4M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4',
    dots: 'M5 12h.01M12 12h.01M19 12h.01'
  };

  function svg(name, size) {
    var s = size || 16;
    var node = document.createElementNS(SVGNS, 'svg');
    node.setAttribute('viewBox', '0 0 24 24');
    node.setAttribute('width', s);
    node.setAttribute('height', s);
    node.setAttribute('fill', 'none');
    node.setAttribute('stroke', 'currentColor');
    node.setAttribute('stroke-width', '1.7');
    node.setAttribute('stroke-linecap', 'round');
    node.setAttribute('stroke-linejoin', 'round');
    node.setAttribute('aria-hidden', 'true');
    var p = document.createElementNS(SVGNS, 'path');
    p.setAttribute('d', PATHS[name] || PATHS.more);
    node.appendChild(p);
    return node;
  }

  /* ── 格式化 ─────────────────────────────────────────────────── */
  var fmt = {
    num: function (n, digits) {
      var v = Number(n);
      if (!isFinite(v)) return '—';
      return v.toLocaleString('zh-CN', { minimumFractionDigits: digits || 0, maximumFractionDigits: digits === undefined ? 0 : digits });
    },
    money: function (n) {
      var v = Number(n);
      if (!isFinite(v)) return '—';
      return '¥ ' + v.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    },
    pct: function (n) { var v = Number(n); return isFinite(v) ? Math.round(v * 100) + '%' : '—'; },
    date: function (ts) {
      if (!ts) return '—';
      var d = typeof ts === 'number' ? new Date(ts * (ts < 1e12 ? 1000 : 1)) : new Date(ts);
      if (isNaN(d.getTime())) return String(ts);
      function p(x) { return x < 10 ? '0' + x : '' + x; }
      return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
    },
    time: function (ts) {
      if (!ts) return '—';
      var d = typeof ts === 'number' ? new Date(ts * (ts < 1e12 ? 1000 : 1)) : new Date(ts);
      if (isNaN(d.getTime())) return String(ts);
      function p(x) { return x < 10 ? '0' + x : '' + x; }
      return p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds());
    },
    ago: function (sec) {
      var s = Number(sec);
      if (!isFinite(s)) return '—';
      if (s < 5) return '刚刚';
      if (s < 60) return Math.round(s) + ' 秒前';
      if (s < 3600) return Math.round(s / 60) + ' 分钟前';
      if (s < 86400) return Math.round(s / 3600) + ' 小时前';
      return Math.round(s / 86400) + ' 天前';
    },
    dur: function (sec) {
      var s = Math.max(0, Math.round(Number(sec) || 0));
      var hh = Math.floor(s / 3600), mm = Math.floor((s % 3600) / 60);
      if (hh) return hh + ' 小时 ' + mm + ' 分';
      if (mm) return mm + ' 分 ' + (s % 60) + ' 秒';
      return s + ' 秒';
    },
    today: function () { return fmt.date(Date.now()); },
    daysAgo: function (n) { return fmt.date((Date.now() - n * 86400000)); },
    /**
     * 保留天数（弹幕 / 礼物）的显示口径，**唯一来源**。
     *
     * 为什么要单独一个函数：这个语义被两个页面各写各的判断，写歪了两次 ——
     *   房间控制台右栏：`(0 || '—')` → 0 是 falsy 被当空，显示成「保留 — 天」
     *                   （而「—」在中文里极易被读成「一」，看起来像"保留一天"）
     *   运行总览：`d > 0 ? '保留 N 天' : ''` → 0 时什么都不显示
     * 而后端与配置页的约定是 **0 = 永久保留**（`storage.py` 里 `if days > 0` 才清理）。
     * 以后要改措辞，只改这里。
     *
     * @param {*} days 保留天数（可能为 0 / undefined / null / 字符串数字）
     * @returns {string} 「永久保留」或「保留 N 天」；无法判断时返回空串
     */
    retention: function (days) {
      if (days === undefined || days === null || days === '') return '';
      var d = Number(days);
      if (!isFinite(d)) return '';
      if (d <= 0) return '永久保留';          // 0（以及防御性地兼容负数）= 不自动清理
      return '保留 ' + fmt.num(d) + ' 天';
    }
  };

  function initials(name) {
    var s = String(name || '').trim();
    if (!s) return '?';
    return /[\u4e00-\u9fa5]/.test(s) ? s.slice(-2) : s.slice(0, 2).toUpperCase();
  }

  function debounce(fn, ms) {
    var t;
    return function () {
      var self = this, args = arguments;
      clearTimeout(t);
      t = setTimeout(function () { fn.apply(self, args); }, ms || 200);
    };
  }

  /* ── Toast ──────────────────────────────────────────────────── */
  function toastLayer() {
    var l = el('#aya-toasts');
    if (!l) { l = h('div', { id: 'aya-toasts', class: 'toasts' }); document.body.appendChild(l); }
    return l;
  }

  function toast(msg, kind, ms) {
    var l = toastLayer();
    var node = h('div', { class: 'toast ' + (kind || 'ok') }, [
      svg(kind === 'err' ? 'alert' : kind === 'warn' ? 'alert' : 'check', 15),
      h('span', { text: msg })
    ]);
    l.appendChild(node);
    setTimeout(function () {
      node.classList.add('out');
      setTimeout(function () { if (node.parentNode) node.parentNode.removeChild(node); }, 260);
    }, ms || (kind === 'err' ? 4800 : 2600));
    return node;
  }

  /* ── 对话框：Promise 版 confirm / 表单 modal ─────────────────── */
  function dialog(opts) {
    var o = opts || {};
    return new Promise(function (resolve) {
      var overlay = h('div', { class: 'ovl' });
      var body = h('div', { class: 'dlgbody' });
      if (typeof o.body === 'string') body.innerHTML = o.body;
      else if (o.body) body.appendChild(o.body);

      var actions = h('div', { class: 'dlgfoot' });
      var decided = false;
      function done(v) {
        if (decided) return;
        decided = true;
        document.removeEventListener('keydown', onKey, true);
        if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
        resolve(v);
      }
      (o.actions || [{ text: '取消', value: false }, { text: o.okText || '确定', value: true, primary: true }])
        .forEach(function (a) {
          actions.appendChild(h('button', {
            class: 'btn' + (a.primary ? ' primary' : '') + (a.danger ? ' danger' : ''),
            text: a.text,
            onclick: function () { done(a.value === undefined ? true : a.value); }
          }));
        });

      var dlg = h('div', { class: 'dlg' + (o.wide ? ' wide' : ''), role: 'dialog', 'aria-modal': 'true' }, [
        h('header', {}, [h('h3', { text: o.title || '' }),
          h('button', { class: 'icon-btn', 'aria-label': '关闭', onclick: function () { done(false); } }, svg('x', 16))]),
        body
      ]);
      if (o.actions !== false) dlg.appendChild(actions);
      overlay.appendChild(dlg);
      function onKey(e) { if (e.key === 'Escape') { e.stopPropagation(); done(false); } }
      document.addEventListener('keydown', onKey, true);
      overlay.addEventListener('mousedown', function (e) { if (e.target === overlay && !o.persistent) done(false); });
      document.body.appendChild(overlay);
      var first = dlg.querySelector('input,select,textarea,button.primary');
      if (first) setTimeout(function () { first.focus(); }, 30);
      if (o.onOpen) o.onOpen(dlg, done);
    });
  }

  function confirmDialog(o) {
    o = o || {};
    // body 允许字符串或 DOM 节点（踩过：只吃字符串时，传节点会渲染成 [object HTMLDivElement]）
    var bodyNode = h('div', { class: 'dlgtext' }, [
      o.body instanceof Node ? o.body : h('p', { text: o.body || '' }),
      o.hint ? h('p', { class: 'hint', text: o.hint }) : null
    ]);
    return dialog({
      title: o.title || '确认操作',
      wide: !!o.wide,
      body: bodyNode,
      okText: o.okText || '确定',
      actions: [
        { text: o.cancelText || '取消', value: false },
        { text: o.okText || '确定', value: true, primary: !o.danger, danger: !!o.danger }
      ]
    }).then(function (v) { return v === true; });
  }

  /** 右侧抽屉：返回 {close(), node, setBody(node)} */
  function drawer(o) {
    o = o || {};
    var overlay = h('div', { class: 'ovl right' });
    var bodyNode = h('div', { class: 'drwbody' });
    function put(c) { clear(bodyNode); if (typeof c === 'string') bodyNode.innerHTML = c; else if (c) bodyNode.appendChild(c); }
    put(o.body);

    var foot = h('div', { class: 'drwfoot' });
    (o.actions || []).forEach(function (a) {
      foot.appendChild(h('button', {
        class: 'btn' + (a.primary ? ' primary' : ''),
        text: a.text,
        onclick: function () { a.onClick && a.onClick(api_close); }
      }));
    });

    var panel = h('aside', { class: 'drw', role: 'dialog', 'aria-modal': 'true' }, [
      h('header', {}, [
        h('div', {}, [h('h3', { text: o.title || '' }), o.sub ? h('p', { class: 'sub', text: o.sub }) : null]),
        h('button', { class: 'icon-btn', 'aria-label': '关闭', onclick: function () { api_close(); } }, svg('x', 16))
      ]),
      bodyNode,
      (o.actions && o.actions.length) ? foot : null
    ]);
    overlay.appendChild(panel);
    function onKey(e) { if (e.key === 'Escape') { e.stopPropagation(); api_close(); } }
    document.addEventListener('keydown', onKey, true);
    overlay.addEventListener('mousedown', function (e) { if (e.target === overlay) api_close(); });
    document.body.appendChild(overlay);

    var closed = false;
    function api_close() {
      if (closed) return;
      closed = true;
      document.removeEventListener('keydown', onKey, true);
      if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
      if (o.onClose) o.onClose();
    }
    return { close: api_close, node: panel, setBody: put };
  }

  /* ── 常用片段 ───────────────────────────────────────────────── */
  function field(label, control, hint) {
    return h('label', { class: 'field' }, [
      h('span', { class: 'flabel', text: label }),
      control,
      hint ? h('span', { class: 'fhint', text: hint }) : null
    ]);
  }

  function input(attrs) { return h('input', Object.assign({ class: 'inp', type: 'text' }, attrs || {})); }

  function select(options, value, attrs) {
    var s = h('select', Object.assign({ class: 'inp' }, attrs || {}));
    (options || []).forEach(function (o) {
      var opt = h('option', { value: o.value, text: o.label });
      if (String(o.value) === String(value)) opt.selected = true;
      s.appendChild(opt);
    });
    return s;
  }

  function switchBox(checked, onChange, label) {
    var inp = h('input', { type: 'checkbox', checked: !!checked, onchange: function () { onChange && onChange(inp.checked); } });
    var sw = h('span', { class: 'sw' });
    return h('label', { class: 'switch' }, [inp, sw, label ? h('span', { text: label }) : null]);
  }

  function badge(text, kind) { return h('span', { class: 'badge' + (kind ? ' ' + kind : ''), text: text }); }

  function emptyState(title, hint, action) {
    return h('div', { class: 'empty' }, [
      h('div', { class: 'empty-ic' }, svg('search', 22)),
      h('p', { class: 'empty-t', text: title || '暂无数据' }),
      hint ? h('p', { class: 'empty-h', text: hint }) : null,
      action || null
    ]);
  }

  function spinner(label) {
    return h('div', { class: 'spinner-wrap' }, [h('span', { class: 'spinner' }), h('span', { text: label || '加载中…' })]);
  }

  /** 骨架屏：rows 行 */
  function skeleton(rows) {
    var box = h('div', { class: 'skel' });
    for (var i = 0; i < (rows || 4); i++) box.appendChild(h('div', { class: 'skel-row' }));
    return box;
  }

  /** 表格渲染：cols = [{key,label,width,render(row)|string,align,sortable}] */
  function table(cols, rows, opts) {
    opts = opts || {};
    var t = h('table', { class: 'tbl' });
    var thead = h('thead');
    var tr = h('tr');
    cols.forEach(function (c) {
      tr.appendChild(h('th', {
        style: c.width ? { width: c.width } : null,
        class: (c.align === 'right' ? 'ta-r' : c.align === 'center' ? 'ta-c' : '') + (c.sortable ? ' sortable' : ''),
        text: c.label,
        onclick: c.sortable ? function () { opts.onSort && opts.onSort(c.key); } : null
      }));
    });
    thead.appendChild(tr);
    t.appendChild(thead);
    var tb = h('tbody');
    (rows || []).forEach(function (r, i) {
      var row = h('tr', { class: opts.rowClass ? opts.rowClass(r, i) : null, onclick: opts.onRow ? function () { opts.onRow(r, i); } : null });
      cols.forEach(function (c) {
        var v = c.render ? c.render(r, i) : r[c.key];
        var td = h('td', { class: c.align === 'right' ? 'ta-r' : c.align === 'center' ? 'ta-c' : '' });
        if (v instanceof Node) td.appendChild(v); else td.textContent = v === undefined || v === null || v === '' ? '—' : String(v);
        row.appendChild(td);
      });
      tb.appendChild(row);
    });
    t.appendChild(tb);
    return t;
  }

  /** 迷你柱状图（纯 DOM，无图表库）。data=[{label,value}] */
  function bars(data, opts) {
    opts = opts || {};
    var max = Math.max.apply(null, data.map(function (d) { return Number(d.value) || 0; }).concat([1]));
    var wrap = h('div', { class: 'bars' + (opts.compact ? ' compact' : '') });
    data.forEach(function (d) {
      var pct = Math.round(((Number(d.value) || 0) / max) * 100);
      wrap.appendChild(h('div', { class: 'bar-row' }, [
        h('span', { class: 'bar-l', text: d.label }),
        h('span', { class: 'bar-t' }, [h('i', { style: { width: Math.max(pct, 1) + '%' } })]),
        h('b', { class: 'bar-v num', text: opts.money ? fmt.money(d.value) : fmt.num(d.value) })
      ]));
    });
    return wrap;
  }

  /* ── 共享组件 1：参数化「列表编辑器」抽屉 ───────────────────────
   * 旧版把 9 个结构同构的编辑弹窗各写一份（UID 欢迎 / 关键词规则 / UID 黑名单 /
   * 关键词屏蔽 / 欢迎多模板 / 荣耀欢迎多模板 / 大航海欢迎多模板 / 定时消息多模板 / 签文编辑），
   * 字段名与校验不一致，改一处要改九处。这里统一成一个组件，由调用方给字段描述。
   *
   * opts: {
   *   title, sub,
   *   items: 初始条目数组（会被浅拷贝，取消不改原数组）,
   *   fields: [{key, label, type:'text'|'textarea'|'number'|'select'|'switch'|'time-range',
   *             options?, placeholder?, hint?, width?, min?, max?}],
   *   blank: () => ({}) 新条目模板（默认按 fields 造空值）,
   *   itemTitle: (item, i) => string  条目标题（默认「第 N 条」）,
   *   validate: (item, i) => string|null  返回错误文案则阻止保存,
   *   emptyText, addText
   * }
   * 返回 Promise<array|null>：保存返回新数组，取消返回 null。
   */
  function listEditor(opts) {
    var o = opts || {};
    var fields = o.fields || [];
    var items = (o.items || []).map(function (it) { return Object.assign({}, it); });
    var listBox = h('div', { class: 'le-list' });

    function blank() {
      if (o.blank) return o.blank();
      var b = {};
      fields.forEach(function (f) {
        b[f.key] = f.type === 'number' ? 0 : f.type === 'switch' ? false : f.type === 'time-range' ? { time_start: 0, time_end: 23 } : '';
      });
      return b;
    }

    function control(f, item, onChange) {
      var v = item[f.key];
      if (f.type === 'textarea') {
        return h('textarea', { class: 'inp', rows: 2, placeholder: f.placeholder || '', value: v == null ? '' : v, oninput: function (e) { onChange(e.target.value); } });
      }
      if (f.type === 'number') {
        return h('input', { class: 'inp', type: 'number', min: f.min, max: f.max, value: v == null ? '' : v, oninput: function (e) { onChange(e.target.value === '' ? '' : Number(e.target.value)); } });
      }
      if (f.type === 'switch') {
        return switchBox(!!v, onChange);
      }
      if (f.type === 'select') {
        return select(f.options || [], v, { onchange: function (e) { onChange(e.target.value); } });
      }
      if (f.type === 'time-range') {
        // 两种用法：
        //   ① 默认（key 是中性名，如 'time'）→ 值整体写在 item[key] = {time_start, time_end}
        //   ② f.flat = true（key 就是起始字段名，如 'time_start'）→ 拍平成 item[key] / item[f.endKey]
        //      这条是为避免「按 key:'time_start' 写出来变成 time_start:{time_start,time_end}」的坑。
        var flat = !!f.flat;
        var endKey = f.endKey || (f.key.indexOf('start') >= 0 ? f.key.replace('start', 'end') : f.key + '_end');
        var pick = function (item) {
          if (flat) {
            return { time_start: item[f.key] == null ? 0 : item[f.key], time_end: item[endKey] == null ? 23 : item[endKey] };
          }
          var o = item[f.key];
          return o && typeof o === 'object' ? o : { time_start: 0, time_end: 23 };
        };
        var emit = function (item, range) {
          if (flat) { item[f.key] = range.time_start; item[endKey] = range.time_end; }
          else item[f.key] = range;
        };
        var tr = pick(item);
        var wrap = h('div', { class: 'le-range' });
        var s = h('input', { class: 'inp', type: 'number', min: 0, max: 23, value: tr.time_start == null ? 0 : tr.time_start });
        var e2 = h('input', { class: 'inp', type: 'number', min: 0, max: 23, value: tr.time_end == null ? 23 : tr.time_end });
        var sync = function () {
          emit(item, { time_start: Number(s.value || 0), time_end: Number(e2.value || 0) });
          onChange(item[f.key]);
        };
        s.addEventListener('input', sync);
        e2.addEventListener('input', sync);
        wrap.appendChild(h('span', { class: 'le-range-l', text: '时段' }));
        wrap.appendChild(s);
        wrap.appendChild(h('span', { class: 'le-range-sep', text: '—' }));
        wrap.appendChild(e2);
        wrap.appendChild(h('span', { class: 'le-range-suf', text: '点' }));
        return wrap;
      }
      return input({ value: v == null ? '' : v, placeholder: f.placeholder || '', oninput: function (e) { onChange(e.target.value); } });
    }

    function renderList() {
      clear(listBox);
      if (!items.length) {
        listBox.appendChild(h('p', { class: 'le-empty', text: o.emptyText || '还没有条目，点下面的按钮加一条。' }));
        return;
      }
      items.forEach(function (item, i) {
        var card = h('div', { class: 'le-item' });
        card.appendChild(h('header', {}, [
          h('b', { text: o.itemTitle ? o.itemTitle(item, i) : '第 ' + (i + 1) + ' 条' }),
          h('button', {
            class: 'icon-btn', title: '删除这条', 'aria-label': '删除',
            onclick: function () { items.splice(i, 1); renderList(); }
          }, svg('x', 14))
        ]));
        var body = h('div', { class: 'le-fields' });
        fields.forEach(function (f) {
          var row = h('div', { class: 'le-field' + (f.width === 'full' ? ' full' : '') });
          row.appendChild(h('span', { class: 'le-label', text: f.label }));
          row.appendChild(control(f, item, function (val) { item[f.key] = val; if (o.onChange) o.onChange(items); }));
          if (f.hint) row.appendChild(h('span', { class: 'fhint', text: f.hint }));
          body.appendChild(row);
        });
        card.appendChild(body);
        listBox.appendChild(card);
      });
    }

    renderList();
    var bodyNode = h('div', { class: 'le-wrap' }, [
      listBox,
      h('button', { class: 'btn ghost wide', text: o.addText || '＋ 添加一条', onclick: function () { items.push(blank()); renderList(); } })
    ]);

    return dialog({
      title: o.title || '编辑列表',
      body: bodyNode,
      wide: true,
      actions: [
        { text: '取消', value: null },
        { text: o.okText || '保存', value: '__ok__', primary: true }
      ],
      onOpen: function (dlg, done) {
        // 把「保存」接上校验：不通过就留在窗里，别把用户改的东西丢掉。
        // 用捕获阶段 + stopImmediatePropagation 盖掉 dialog 自带的那个 handler（同元素上更早注册）。
        var foot = dlg.querySelector('.dlgfoot .btn.primary');
        if (!foot) return;
        foot.addEventListener('click', function (ev) {
          ev.preventDefault();
          ev.stopImmediatePropagation();
          if (o.validate) {
            for (var i = 0; i < items.length; i++) {
              var msg = o.validate(items[i], i);
              if (msg) { toast('第 ' + (i + 1) + ' 条：' + msg, 'err'); return; }
            }
          }
          done(items);
        }, true);
      }
    }).then(function (v) {
      return Array.isArray(v) ? v : null;
    });
  }

  /* ── 共享组件 2：日期多选日历 ─────────────────────────────────
   * 「礼物导出」与弹幕记录两处功能完全相同（旧版因复制导致「只有弹幕页有全选当月」之类不同步）。
   * opts: { value: string[] , hasData: (ymd)=>bool, onDone(dates) }
   * 返回 { node, get(), set() }，可嵌进抽屉或弹层。
   */
  function calendar(opts) {
    var o = opts || {};
    var selected = {};
    (o.value || []).forEach(function (d) { selected[d] = true; });
    var cursor = new Date();
    if ((o.value || []).length) {
      var d0 = new Date((o.value || [])[0]);
      if (!isNaN(d0.getTime())) cursor = d0;
    }
    var panel = h('div', { class: 'cal' });
    var gridBox = h('div', { class: 'cal-grid' });
    var headText = h('b', { class: 'cal-title' });

    function ymd(y, m, d) {
      function p(x) { return x < 10 ? '0' + x : '' + x; }
      return y + '-' + p(m + 1) + '-' + p(d);
    }

    function render() {
      clear(gridBox);
      var y = cursor.getFullYear(), m = cursor.getMonth();
      headText.textContent = y + ' 年 ' + (m + 1) + ' 月';
      ['一', '二', '三', '四', '五', '六', '日'].forEach(function (w) {
        gridBox.appendChild(h('span', { class: 'cal-w', text: w }));
      });
      var first = new Date(y, m, 1);
      var lead = (first.getDay() + 6) % 7;   // 周一为一周之始
      var days = new Date(y, m + 1, 0).getDate();
      for (var i = 0; i < lead; i++) gridBox.appendChild(h('span', { class: 'cal-pad' }));
      for (var d = 1; d <= days; d++) {
        var key = ymd(y, m, d);
        var cls = 'cal-d';
        if (o.hasData && o.hasData(key)) cls += ' has';
        if (selected[key]) cls += ' on';
        gridBox.appendChild(h('button', {
          class: cls, text: String(d), title: key,
          onclick: (function (k) {
            return function () { if (selected[k]) delete selected[k]; else selected[k] = true; render(); if (o.onPick) o.onPick(Object.keys(selected)); };
          })(key)
        }));
      }
    }

    function keys() { return Object.keys(selected).sort(); }

    function monthKeys() {
      var y = cursor.getFullYear(), m = cursor.getMonth(), out = [], days = new Date(y, m + 1, 0).getDate();
      for (var d = 1; d <= days; d++) out.push(ymd(y, m, d));
      return out;
    }

    panel.appendChild(h('div', { class: 'cal-head' }, [
      h('button', { class: 'icon-btn', 'aria-label': '上一月', onclick: function () { cursor = new Date(cursor.getFullYear(), cursor.getMonth() - 1, 1); render(); } }, svg('left', 15)),
      headText,
      h('button', { class: 'icon-btn', 'aria-label': '下一月', onclick: function () { cursor = new Date(cursor.getFullYear(), cursor.getMonth() + 1, 1); render(); } }, svg('right', 15))
    ]));
    panel.appendChild(gridBox);
    panel.appendChild(h('div', { class: 'cal-foot' }, [
      h('button', { class: 'btn sm ghost', text: '全选当月', onclick: function () { monthKeys().forEach(function (k) { selected[k] = true; }); render(); } }),
      h('button', { class: 'btn sm ghost', text: '清除', onclick: function () { selected = {}; render(); } }),
      o.showDone === false ? null : h('button', {
        class: 'btn sm primary', text: '确定',
        onclick: function () { o.onDone && o.onDone(keys()); }
      })
    ]));
    render();

    return { node: panel, get: keys, set: function (arr) { selected = {}; (arr || []).forEach(function (d) { selected[d] = true; }); render(); } };
  }

  /* ── 复制到剪贴板 ───────────────────────────────────────────── */
  function copyText(text, okMsg) {
    var s = String(text == null ? '' : text);
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = s; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); toast(okMsg || '已复制', 'ok'); }
      catch (e) { toast('复制失败，请手动选择', 'warn'); }
      document.body.removeChild(ta);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(s).then(function () { toast(okMsg || '已复制', 'ok'); }, fallback);
    } else fallback();
  }

  AYA.ui = {
    h: h, set: set, esc: esc, clear: clear, el: el, els: els,
    svg: svg, fmt: fmt, initials: initials, debounce: debounce,
    toast: toast, dialog: dialog, confirm: confirmDialog, drawer: drawer,
    field: field, input: input, select: select, switch: switchBox,
    badge: badge, empty: emptyState, spinner: spinner, skeleton: skeleton,
    table: table, bars: bars,
    listEditor: listEditor, calendar: calendar, copy: copyText
  };
})();
