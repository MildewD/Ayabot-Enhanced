/* Ayabot WebUI v2 · 回复模板库（归属：config-dev）
 *
 * 接口（与 SPEC.md §3 一致）：
 *   列表   GET    /api/templates            → 真实后端 {llm_templates:[…], bot_templates:[…]}；预览 mock 是 {llm:[…], bot:[…]}
 *                                            每项 {name, config}（mock 里叫 data，读取时两种都认）
 *   新建   POST   /api/templates            {type:'llm'|'bot', name, config}  —— 同名覆盖
 *   删除   DELETE /api/templates            {type, name}
 *   导入   GET    /api/rooms/{id}/config    → 取 .llm 或 .features 当模板内容
 *   应用   POST   /api/llm_config           （AI 模板，全局生效）
 *          POST   /api/rooms/{id}/config    {features: …}（机器人模板，只并这几段，不动其它字段）
 *   房间   GET    /api/rooms
 *
 * 模板内容是什么：
 *   AI 模板   = config_to_dict 的 llm 段（enabled/provider/api_key/base_url/model/wake_word/…/context）
 *   机器人模板 = config_to_dict 的 features 段（54 个开关与模板字段）
 * 应用接口都是「按段浅合并」，所以模板里没有的字段不会被清空 —— 这是模板敢直接套用的前提。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var TYPES = [
    {
      key: 'llm', field: 'llm', label: 'AI 回复模板', icon: 'key',
      desc: '一套 AI 连接与人设（provider / base_url / model / 唤醒词 / 人设 / 上下文）。应用到全局 AI 配置，所有房间共用。',
      empty: '还没有 AI 模板。把常用的一套人设存下来，换房间就不用重填。'
    },
    {
      key: 'bot', field: 'bot', label: '机器人配置模板', icon: 'sliders',
      desc: '一套机器人功能开关（欢迎、感谢、盲盒、PK、定时消息、过滤名单…）。应用到某个房间时只并这些字段，不动房间其它配置。',
      empty: '还没有机器人模板。从一个调好的房间导入，就能一键复制到别的房间。'
    }
  ];

  var FORMAT_HINT = {
    llm: 'AI 模板的字段名与 config_to_dict 的 llm 段一致：enabled / provider / api_key / base_url / model / wake_word / temperature / top_p / max_tokens / system_prompt / context。',
    bot: '机器人模板的字段名与 config_to_dict 的 features 段一致：welcome_enabled / welcome_template / blindbox_enabled / keyword_reply 之外的 54 个开关与模板字段。'
  };

  function s(v) { return v === null || v === undefined ? '' : String(v); }

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;

    var root = null;
    var S = { phase: 'loading', err: '', llm: [], bot: [], rooms: [], busy: '' };

    function errText(e) { return (e && (e.message || String(e))) || '未知错误'; }
    function listOf(key) { return key === 'llm' ? S.llm : S.bot; }
    function setList(key, arr) { if (key === 'llm') S.llm = arr; else S.bot = arr; }

    /* ── 数据 ───────────────────────────────────────────────── */
    function load() {
      S.phase = 'loading';
      render();
      return Promise.all([
        api.get('/api/templates').then(function (res) { return res || {}; }, function (e) { throw e; }),
        api.get('/api/rooms').then(function (res) { return (res && res.rooms) || []; }, function () { return []; })
      ]).then(function (out) {
        var res = out[0];
        // 真实后端用 llm_templates/bot_templates，预览 mock 用 llm/bot，两种都认
        var llm = res.llm_templates || res.llm || [];
        var bot = res.bot_templates || res.bot || [];
        S.llm = (Array.isArray(llm) ? llm : []).map(norm);
        S.bot = (Array.isArray(bot) ? bot : []).map(norm);
        S.rooms = out[1];
        S.phase = 'ready';
        render();
      }, function (e) {
        S.phase = 'error';
        S.err = errText(e);
        render();
      });
    }

    function norm(t) {
      var cfg = (t && (t.config || t.data)) || {};
      return { name: s(t && t.name), config: cfg && typeof cfg === 'object' ? cfg : {} };
    }

    function countKeys(cfg) { return Object.keys(cfg || {}).length; }

    function keysText(cfg, max) {
      var ks = Object.keys(cfg || {});
      if (!ks.length) return '空模板';
      var head = ks.slice(0, max || 4).join(' · ');
      return ks.length > (max || 4) ? head + ' …（共 ' + ks.length + ' 项）' : head;
    }

    /* ── 保存 / 删除 ────────────────────────────────────────── */
    function saveTemplate(type, name, config) {
      return api.post('/api/templates', { type: type, name: name, config: config }).then(function (res) {
        if (res && res.ok === false) throw new Error('后端拒绝了保存');
        return true;
      });
    }

    function deleteTemplate(t) {
      return ui.confirm({
        title: '删除模板「' + t.name + '」',
        body: FORMAT_HINT[t.type === 'llm' ? 'llm' : 'bot'] ? '删除后无法恢复；已经应用到房间的配置不受影响。' : '删除后无法恢复。',
        okText: '删除', danger: true
      }).then(function (ok) {
        if (!ok) return;
        S.busy = t.type + ':' + t.name;
        render();
        return api.del('/api/templates', { type: t.type, name: t.name }).then(function () {
          S.busy = '';
          ui.toast('模板已删除', 'ok');
          return load();
        }, function (e) {
          S.busy = '';
          ui.toast('删除失败：' + errText(e), 'err');
          render();
        });
      });
    }

    /* ── 新建 ───────────────────────────────────────────────── */
    function openCreate(typeKey) {
      var meta = TYPES.filter(function (t) { return t.key === typeKey; })[0];
      var nameInp = ui.input({ placeholder: typeKey === 'llm' ? '例如：毒舌人设 / 温柔客服' : '例如：深夜档 / 抽奖活动' });
      var srcSel = ui.select([
        { value: 'room', label: '从房间导入（推荐）' },
        { value: 'global', label: typeKey === 'llm' ? '采用当前全局 AI 配置' : '采用默认空模板' }
      ], 'room');
      var roomSel = ui.select(S.rooms.map(function (r) {
        return { value: r.room_id, label: '#' + r.room_id + ' ' + (r.room_name || r.bot_name || '') };
      }), S.rooms.length ? S.rooms[0].room_id : '');
      var keepKey = h('input', { type: 'checkbox' });
      var msgNode = h('p', { class: 'cfg-hint' });
      var busy = false;

      function syncSrc() {
        var byRoom = srcSel.value === 'room';
        roomSel.disabled = !byRoom;
        roomSel.classList.toggle('hidden', !byRoom);
        keepKey.parentNode.classList.toggle('hidden', !(byRoom && typeKey === 'llm'));
      }
      srcSel.addEventListener('change', syncSrc);
      setTimeout(syncSrc, 0);

      var body = h('div', {}, [
        ui.field('模板名称', nameInp, '同名会覆盖已有模板'),
        ui.field('来源', srcSel),
        ui.field('房间', roomSel, typeKey === 'llm' ? 'AI 模板取这个房间的 llm 段' : '机器人模板取这个房间的 features 段'),
        h('label', { class: 'checkline' }, [keepKey, h('span', { text: '把 API Key 一起存进模板（不建议：模板会明文保存密钥）' })]),
        msgNode
      ]);

      return ui.dialog({
        title: '新建' + meta.label,
        wide: true,
        body: body,
        actions: [
          { text: '取消', value: null },
          {
            text: '创建', primary: true, value: '__ok__'
          }
        ],
        onOpen: function (dlg, done) {
          var foot = dlg.querySelector('.dlgfoot .btn.primary');
          foot.addEventListener('click', function (ev) {
            ev.preventDefault();
            ev.stopImmediatePropagation();
            if (busy) return;
            var name = s(nameInp.value).trim();
            if (!name) { ui.toast('请填模板名称', 'err'); nameInp.focus(); return; }
            busy = true;
            foot.disabled = true;
            foot.textContent = '读取中…';
            msgNode.textContent = '';
            var get = srcSel.value === 'room' && roomSel.value
              ? api.get('/api/rooms/' + encodeURIComponent(roomSel.value) + '/config')
              : (typeKey === 'llm' ? api.get('/api/llm_config') : Promise.resolve({}));
            get.then(function (cfg) {
              var config;
              if (srcSel.value === 'room') config = (typeKey === 'llm' ? cfg.llm : cfg.features) || {};
              else config = typeKey === 'llm' ? (cfg || {}) : {};
              config = JSON.parse(JSON.stringify(config || {}));
              if (typeKey === 'llm' && !keepKey.checked) delete config.api_key;
              if (!Object.keys(config).length) throw new Error('这个来源没有可导入的配置');
              return saveTemplate(typeKey, name, config);
            }).then(function () {
              done(name);
              ui.toast('模板「' + name + '」已保存', 'ok');
              load();
            }, function (e) {
              busy = false;
              foot.disabled = false;
              foot.textContent = '创建';
              msgNode.textContent = '创建失败：' + errText(e);
              msgNode.style.color = 'var(--bad)';
            });
          }, true);
        }
      });
    }

    /* ── 详情 / 编辑 ────────────────────────────────────────── */
    function openDetail(typeKey, tpl) {
      var meta = TYPES.filter(function (t) { return t.key === typeKey; })[0];
      var nameInp = ui.input({ value: tpl.name });
      var rows = [];
      var listBox = h('div', { class: 'lst' });
      var cfg = JSON.parse(JSON.stringify(tpl.config || {}));

      function valueText(v) {
        if (typeof v === 'string') return v;
        try { return JSON.stringify(v); } catch (e) { return String(v); }
      }
      function parseValue(txt) {
        var t = s(txt);
        if (t === '') return '';
        try { return JSON.parse(t); } catch (e) { return t; }
      }

      function redraw() {
        ui.clear(listBox);
        var ks = Object.keys(cfg);
        if (!ks.length) listBox.appendChild(h('p', { class: 'lst-empty', text: '这个模板是空的，加一个字段再保存。' }));
        ks.forEach(function (k, i) {
          var card = h('div', { class: 'lst-item' });
          card.appendChild(h('header', {}, [
            h('b', { text: k }), h('span', { class: 'sp' }),
            h('button', {
              class: 'icon-btn', type: 'button', title: '删除这个字段', 'aria-label': '删除这个字段',
              onclick: function () { delete cfg[k]; redraw(); }
            }, ui.svg('x', 14))
          ]));
          var body = h('div', { class: 'lst-f' });
          var cell = h('div', { class: 'full' });
          cell.appendChild(h('span', { class: 'lst-lab', text: '值（字符串直接写，对象/数组写 JSON）' }));
          var ta = h('textarea', {
            class: 'inp', rows: 2, value: valueText(cfg[k]),
            oninput: function (e) { cfg[k] = parseValue(e.target.value); }
          });
          cell.appendChild(ta);
          body.appendChild(cell);
          card.appendChild(body);
          listBox.appendChild(card);
        });
      }
      redraw();

      var newKey = ui.input({ placeholder: 'features.welcome_enabled 这类字段名（或 llm.model）' });
      var addRow = h('div', { class: 'cfg-inline' }, [
        newKey,
        h('button', {
          class: 'btn sm', type: 'button', text: '添加字段',
          onclick: function () {
            var k = s(newKey.value).trim();
            if (!k) { ui.toast('先填字段名', 'warn'); return; }
            if (k.indexOf('.') >= 0) { ui.toast('这里填平铺字段名，不带点号（模板本身是某一层的内容）', 'warn'); return; }
            if (Object.prototype.hasOwnProperty.call(cfg, k)) { ui.toast('字段已存在', 'warn'); return; }
            cfg[k] = '';
            newKey.value = '';
            redraw();
          }
        }, [ui.svg('plus', 13), h('span', { text: ' 添加' })])
      ]);

      var body = h('div', {}, [
        ui.field('模板名称', nameInp),
        h('p', { class: 'cfg-hint', text: FORMAT_HINT[meta.field] }),
        listBox,
        h('div', { class: 'lst-sub' }, [h('h4', { text: '新增字段' }), addRow])
      ]);

      var busy = false;
      return ui.dialog({
        title: meta.label + ' · ' + tpl.name,
        wide: true,
        body: body,
        actions: [
          { text: '关闭', value: null },
          { text: '复制 JSON', value: '__copy__' },
          { text: '保存', primary: true, value: '__save__' }
        ],
        onOpen: function (dlg, done) {
          var foot = dlg.querySelector('.dlgfoot');
          foot.addEventListener('click', function (ev) {
            var btn = ev.target.closest ? ev.target.closest('.btn') : null;
            if (!btn) return;
            var label = (btn.textContent || '').trim();
            if (label === '复制 JSON') {
              ev.preventDefault();
              ev.stopImmediatePropagation();
              ui.copy(JSON.stringify(cfg, null, 2), '模板 JSON 已复制');
              return;
            }
            if (label !== '保存') return;
            ev.preventDefault();
            ev.stopImmediatePropagation();
            if (busy) return;
            var name = s(nameInp.value).trim();
            if (!name) { ui.toast('模板名称不能为空', 'err'); return; }
            if (!Object.keys(cfg).length) { ui.toast('空模板没有意义，至少加一个字段', 'err'); return; }
            busy = true;
            btn.disabled = true;
            saveTemplate(typeKey, name, cfg).then(function () {
              done(name);
              ui.toast('模板「' + name + '」已保存', 'ok');
              load();
            }, function (e) {
              busy = false;
              btn.disabled = false;
              ui.toast('保存失败：' + errText(e), 'err');
            });
          }, true);
        }
      });
    }

    /* ── 应用到房间 ─────────────────────────────────────────── */
    function openApply(typeKey, tpl) {
      var meta = TYPES.filter(function (t) { return t.key === typeKey; })[0];
      if (typeKey === 'llm') {
        return ui.confirm({
          title: '应用 AI 模板「' + tpl.name + '」',
          body: '会把模板里的 ' + countKeys(tpl.config) + ' 项写进全局 AI 配置（未包含的字段保持原样，API Key 不受影响）。保存后即时生效，所有房间共用。',
          okText: '应用到全局'
        }).then(function (ok) {
          if (!ok) return;
          S.busy = typeKey + ':' + tpl.name;
          render();
          return api.post('/api/llm_config', tpl.config).then(function () {
            S.busy = '';
            ui.toast('已应用到全局 AI 配置', 'ok');
            render();
          }, function (e) {
            S.busy = '';
            ui.toast('应用失败：' + errText(e), 'err');
            render();
          });
        });
      }

      if (!S.rooms.length) { ui.toast('还没有房间可以应用', 'err'); return; }
      var roomSel = ui.select(S.rooms.map(function (r) {
        return { value: r.room_id, label: '#' + r.room_id + ' ' + (r.room_name || r.bot_name || '') };
      }), S.rooms[0].room_id);
      var restartChk = h('input', { type: 'checkbox' });

      var body = h('div', {}, [
        ui.field('目标房间', roomSel),
        h('p', { class: 'cfg-hint', text: '模板里的 ' + countKeys(tpl.config) + ' 项会合并进这个房间的 features 段，房间其它配置不动。' }),
        h('label', { class: 'checkline' }, [restartChk, h('span', { text: '应用后顺手重启这个房间（不勾选则只写配置，等下次重启生效）' })])
      ]);

      return ui.dialog({
        title: '应用机器人模板「' + tpl.name + '」',
        wide: true,
        body: body,
        actions: [{ text: '取消', value: null }, { text: '应用', primary: true, value: '__go__' }],
        onOpen: function (dlg, done) {
          var btn = dlg.querySelector('.dlgfoot .btn.primary');
          var busy = false;
          btn.addEventListener('click', function (ev) {
            ev.preventDefault();
            ev.stopImmediatePropagation();
            if (busy) return;
            busy = true;
            btn.disabled = true;
            var rid = roomSel.value;
            api.post('/api/rooms/' + encodeURIComponent(rid) + '/config', { features: tpl.config }).then(function (res) {
              if (res && res.ok === false) throw new Error('后端拒绝了这次写入');
              ui.toast('已应用到房间 #' + rid, 'ok');
              if (restartChk.checked) {
                btn.textContent = '重启中…';
                return api.post('/api/rooms/' + encodeURIComponent(rid) + '/restart').then(function () {
                  ui.toast('房间 #' + rid + ' 正在重启', 'ok');
                  if (ctx && ctx.shell && ctx.shell.refreshRooms) ctx.shell.refreshRooms();
                }, function (e) {
                  ui.toast('配置已写入，但重启失败：' + errText(e), 'err');
                });
              }
            }).then(function () {
              busy = false;
              done(true);
            }, function (e) {
              busy = false;
              btn.disabled = false;
              btn.textContent = '应用';
              ui.toast('应用失败：' + errText(e), 'err');
            });
          }, true);
        }
      });
    }

    /* ── 渲染 ───────────────────────────────────────────────── */
    function itemNode(typeKey, t) {
      var busy = S.busy === typeKey + ':' + t.name;
      var acts = [];
      acts.push(h('button', { class: 'btn sm ghost', type: 'button', text: '详情', onclick: function () { openDetail(typeKey, t); } }));
      acts.push(h('button', {
        class: 'btn sm', type: 'button', text: typeKey === 'llm' ? '应用到全局' : '应用到房间',
        disabled: busy, onclick: function () { openApply(typeKey, t); }
      }));
      acts.push(h('button', {
        class: 'btn sm danger', type: 'button', text: busy ? '…' : '删除', disabled: busy,
        onclick: function () { deleteTemplate({ type: typeKey, name: t.name, config: t.config }); }
      }));
      return h('div', { class: 'tpl-item' }, [
        h('div', { class: 'mark' }, ui.svg(typeKey === 'llm' ? 'key' : 'sliders', 15)),
        h('div', { class: 'meta' }, [
          h('b', { text: t.name }),
          h('span', { text: countKeys(t.config) + ' 项 · ' + keysText(t.config) })
        ]),
        h('div', { class: 'acts' }, acts)
      ]);
    }

    function cardNode(meta) {
      var items = listOf(meta.field);
      var body = h('div', { class: 'tpl-body' });
      if (S.phase === 'loading') body.appendChild(ui.skeleton(2));
      else if (!items.length) {
        body.appendChild(ui.empty('暂无' + meta.label, meta.empty,
          h('button', { class: 'btn primary', type: 'button', text: '新建模板', onclick: function () { openCreate(meta.key); } })));
      } else {
        items.forEach(function (t) { body.appendChild(itemNode(meta.key, t)); });
      }
      return h('section', { class: 'card' }, [
        h('div', { class: 'tpl-head' }, [
          ui.svg(meta.icon, 15), h('h2', { text: meta.label }),
          ui.badge(items.length ? items.length + ' 个' : '空', items.length ? 'acc' : ''),
          h('span', { class: 'sp', style: { flex: '1' } }),
          h('button', {
            class: 'btn sm primary', type: 'button',
            onclick: function () { openCreate(meta.key); }
          }, [ui.svg('plus', 13), h('span', { text: ' 新建' })])
        ]),
        h('p', { class: 'gdesc', text: meta.desc }),
        body
      ]);
    }

    function render() {
      if (!root) return;
      ui.clear(root);
      if (S.phase === 'error') {
        root.appendChild(ui.empty('读取模板失败', S.err,
          h('button', { class: 'btn primary', type: 'button', text: '重试', onclick: load })));
        return;
      }
      var head = h('div', { class: 'cfg-head' }, [
        h('div', {}, [
          h('b', { text: '回复模板库' }),
          h('span', { class: 'cfg-hitn', text: ' · 把调好的配置存成模板，换房间一键套用' })
        ]),
        h('span', { class: 'grow' }),
        h('button', { class: 'btn sm ghost', type: 'button', text: '刷新', onclick: function () { load(); } })
      ]);
      root.appendChild(head);
      root.appendChild(h('div', { class: 'tpl-page' }, [
        h('div', { class: 'tpl-grid' }, TYPES.map(cardNode)),
        h('div', { class: 'card' }, [
          h('div', { class: 'tpl-head' }, [ui.svg('alert', 15), h('h2', { text: '两套模板的区别' })]),
          h('div', { class: 'tpl-body' }, [
            h('p', { class: 'cfg-hint', text: FORMAT_HINT.llm }),
            h('p', { class: 'cfg-hint', text: FORMAT_HINT.bot }),
            h('p', { class: 'cfg-hint', text: '模板存在 data/templates.json。同名新建会覆盖旧模板；删除模板不会影响已经应用到房间的配置。' })
          ])
        ])
      ]));
    }

    return {
      html: '<div class="tpl-root"></div>',
      mount: function (mountNode) {
        root = mountNode.querySelector('.tpl-root') || mountNode;
        render();
        load();
      }
    };
  }

  AYA.registerPage({
    key: 'templates',
    label: '回复模板',
    group: '配置',
    icon: 'bookmark',
    order: 42,
    view: view
  });
})();
