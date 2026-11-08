/* Ayabot-Enhanced WebUI v2 · 系统用户页（归属：res-dev；adminOnly）
 *
 * 接口：
 *   列表  GET    /api/admin/users                    → {users:{用户名:{role,allowed_rooms}}}
 *   新建  POST   /api/admin/users                    {username,password,role,allowed_rooms}
 *   修改  PUT    /api/admin/users/{username}         {password?,role?,allowed_rooms?}
 *   删除  DELETE /api/admin/users/{username}         （后端禁止删除 admin 这个内置账号）
 *   房间  GET    /api/rooms                          → {rooms:[{room_id,bot_name,room_name}]}（白名单候选项）
 *
 * 角色说明：admin 能看所有房间与全部设置；user 只能看 allowed_rooms 里的房间（留空 = 没有房间可用）。
 * 只要是删除、重置密码这类不可撤销的动作，一律二次确认。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var BUILTIN_ADMIN = 'admin'; // 后端硬编码：这个账号不能被删除

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;

    var root = null;
    var users = [];
    var rooms = [];
    var phase = 'loading';
    var listErr = '';
    var keyword = '';
    var roleFilter = 'all';

    function loadAll() {
      phase = 'loading';
      listErr = '';
      render();
      return Promise.all([fetchUsers(), fetchRooms()]).then(function () {
        phase = 'ready';
        render();
      });
    }

    function fetchUsers() {
      return api.get('/api/admin/users').then(function (res) {
        users = normalizeUsers(res);
      }, function (e) {
        phase = 'error';
        listErr = errText(e);
        render();
      });
    }

    function fetchRooms() {
      return api.get('/api/rooms').then(function (res) {
        rooms = (res && res.rooms) || [];
      }, function () {
        rooms = []; // 房间列表拿不到不阻塞用户管理，只是白名单选项变少
      });
    }

    /** 后端返回的是 {用户名:{role,allowed_rooms}}，mock/旧版可能给数组，两种都接住 */
    function normalizeUsers(res) {
      var raw = res && res.users;
      var out = [];
      if (!raw) return out;
      if (Array.isArray(raw)) {
        raw.forEach(function (u) {
          if (u && u.username) out.push({ username: u.username, role: u.role || 'user', allowed_rooms: u.allowed_rooms || [] });
        });
      } else {
        Object.keys(raw).forEach(function (name) {
          var u = raw[name] || {};
          out.push({ username: name, role: u.role || 'user', allowed_rooms: u.allowed_rooms || [] });
        });
      }
      out.sort(function (a, b) {
        if (a.role !== b.role) return a.role === 'admin' ? -1 : 1;
        return a.username.localeCompare(b.username, 'zh-CN');
      });
      return out;
    }

    function errText(e) { return (e && e.message) || String(e || '未知错误'); }

    /** ui.confirm 的 body 只吃字符串，删除确认里要放 DOM（受影响房间清单），用 dialog 自己拼 */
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

    function currentUser() {
      var st = (ctx && ctx.state) || AYA.state || {};
      if (st.username) return String(st.username);
      if (st.user && st.user.username) return String(st.user.username);
      return '';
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
          h('h2', { text: '系统用户' }),
          h('p', { class: 'res-sub', text: '谁能登录这套后台、能管哪些房间。管理员可看全部内容；普通用户只看得到被授权的房间。' })
        ]),
        h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', onclick: function () { loadAll().then(function () { ui.toast('已刷新'); }); } }, [ui.svg('refresh', 15), '刷新']),
          h('button', { class: 'btn primary', onclick: function () { editUser(null); } }, [ui.svg('plus', 15), '新建用户'])
        ])
      ]);
    }

    function stats() {
      var admins = users.filter(function (u) { return u.role === 'admin'; }).length;
      var limited = users.filter(function (u) { return u.role !== 'admin' && (u.allowed_rooms || []).length; }).length;
      var none = users.filter(function (u) { return u.role !== 'admin' && !(u.allowed_rooms || []).length; }).length;
      return h('div', { class: 'grid g-4 res-stats' }, [
        h('div', { class: 'stat' }, [h('span', { text: '用户总数' }), h('b', { class: 'num', text: ui.fmt.num(users.length) }), h('i', { text: '含内置管理员' })]),
        h('div', { class: 'stat' }, [h('span', { text: '管理员' }), h('b', { class: 'num', text: ui.fmt.num(admins) }), h('i', { text: '可访问全部房间' })]),
        h('div', { class: 'stat' }, [h('span', { text: '受限用户' }), h('b', { class: 'num', text: ui.fmt.num(limited) }), h('i', { text: '已分配房间白名单' })]),
        h('div', { class: 'stat' }, [h('span', { text: '无房间用户' }), h('b', { class: 'num', text: ui.fmt.num(none) }), h('i', { class: none ? 'down' : '', text: none ? '登录后看不到任何房间' : '不存在' })])
      ]);
    }

    function listCard() {
      var card = h('div', { class: 'card' });
      var sp = h('div', { class: 'sp' });
      if (phase === 'ready' && users.length) {
        var search = ui.input({ value: keyword, placeholder: '搜索用户名…', class: 'inp inp-sm' });
        search.addEventListener('input', ui.debounce(function () { keyword = search.value.trim(); bodySwap(); }, 160));
        sp.appendChild(search);
        sp.appendChild(ui.select([
          { value: 'all', label: '全部角色' },
          { value: 'admin', label: '管理员' },
          { value: 'user', label: '普通用户' }
        ], roleFilter, {
          class: 'inp inp-sm', onchange: function (e) { roleFilter = e.target.value; bodySwap(); }
        }));
      }
      card.appendChild(h('header', {}, [h('h3', { text: '用户列表' }), sp]));
      card.appendChild(bodyNode());
      return card;
    }

    var bodyHolder = null;
    function bodyNode() {
      bodyHolder = h('div', { class: 'card-body-slot' });
      fillBody();
      return bodyHolder;
    }
    function bodySwap() { fillBody(); }
    function fillBody() {
      if (!bodyHolder) return;
      ui.clear(bodyHolder);
      if (phase === 'loading') { bodyHolder.appendChild(ui.skeleton(4)); return; }
      if (phase === 'error') {
        bodyHolder.appendChild(h('div', { class: 'empty' }, [
          h('div', { class: 'empty-ic' }, ui.svg('alert', 22)),
          h('p', { class: 'empty-t', text: '用户列表加载失败' }),
          h('p', { class: 'empty-h', text: listErr }),
          h('div', { class: 'btnrow' }, h('button', { class: 'btn primary', onclick: loadAll }, [ui.svg('refresh', 15), '重试']))
        ]));
        return;
      }
      var rows = filtered();
      if (!users.length) {
        bodyHolder.appendChild(h('div', { class: 'empty' }, [
          h('div', { class: 'empty-ic' }, ui.svg('users', 22)),
          h('p', { class: 'empty-t', text: '还没有其他用户' }),
          h('p', { class: 'empty-h', text: '给同事开一个普通用户，并只授权他要管的房间。' }),
          h('div', { class: 'btnrow' }, h('button', { class: 'btn primary', onclick: function () { editUser(null); } }, [ui.svg('plus', 15), '新建用户']))
        ]));
        return;
      }
      if (!rows.length) {
        bodyHolder.appendChild(h('div', { class: 'empty' }, [
          h('div', { class: 'empty-ic' }, ui.svg('search', 22)),
          h('p', { class: 'empty-t', text: '没有匹配的用户' }),
          h('p', { class: 'empty-h', text: '换个用户名关键词，或把角色筛选切回「全部角色」。' }),
          h('div', { class: 'btnrow' }, h('button', {
            class: 'btn', onclick: function () { keyword = ''; roleFilter = 'all'; render(); }
          }, '清空筛选'))
        ]));
        return;
      }
      bodyHolder.appendChild(h('div', { class: 'tblwrap' }, ui.table([
        { label: '用户', render: userCell },
        { label: '角色', render: roleCell },
        { label: '可访问房间', render: roomsCell },
        { label: '操作', align: 'right', render: opsCell }
      ], rows)));
    }

    function filtered() {
      return users.filter(function (u) {
        if (roleFilter !== 'all' && u.role !== roleFilter) return false;
        if (keyword && u.username.toLowerCase().indexOf(keyword.toLowerCase()) < 0) return false;
        return true;
      });
    }

    function userCell(u) {
      var me = currentUser();
      return h('div', { class: 'acct' }, [
        h('span', { class: 'acct-av', text: ui.initials(u.username) }),
        h('div', { class: 'acct-txt' }, [
          h('b', { text: u.username }),
          h('span', { class: 'acct-id' }, [
            u.username === BUILTIN_ADMIN ? h('span', { class: 'badge acc', text: '内置账号' }) : null,
            me && u.username === me ? h('span', { class: 'badge', text: '当前登录' }) : null
          ])
        ])
      ]);
    }

    function roleCell(u) {
      return ui.badge(u.role === 'admin' ? '管理员' : '普通用户', u.role === 'admin' ? 'acc' : '');
    }

    function roomsCell(u) {
      if (u.role === 'admin') return h('span', { class: 'dim2', text: '全部房间（管理员不受白名单限制）' });
      var ids = u.allowed_rooms || [];
      if (!ids.length) return h('span', { class: 'dim2', text: '未授权任何房间' });
      return h('div', { class: 'chips' }, ids.map(function (id) {
        return h('span', { class: 'chipmini', title: '房间 ' + id }, [ui.svg('rooms', 12), h('span', { text: roomLabel(id) })]);
      }));
    }

    function roomLabel(id) {
      for (var i = 0; i < rooms.length; i++) {
        if (String(rooms[i].room_id) === String(id)) return rooms[i].room_name || rooms[i].bot_name || String(id);
      }
      return String(id);
    }

    function opsCell(u) {
      var me = currentUser();
      var isMe = me && u.username === me;
      return h('div', { class: 'btnrow ops-right' }, [
        h('button', { class: 'btn sm', onclick: function () { editUser(u); } }, '编辑'),
        h('button', { class: 'btn sm', onclick: function () { editUser(u, true); } }, '重置密码'),
        h('button', {
          class: 'btn sm danger',
          disabled: u.username === BUILTIN_ADMIN,
          title: u.username === BUILTIN_ADMIN ? '内置管理员账号不能删除' : '',
          onclick: function () { removeUser(u, isMe); }
        }, '删除')
      ]);
    }

    /* ── 编辑（含改密码） ────────────────────────────────────── */
    /** u 为 null = 新建；focusPass = 从「重置密码」进来，直接聚焦密码框 */
    function editUser(u, focusPass) {
      var isNew = !u;
      var nameInp = ui.input({ value: u ? u.username : '', placeholder: '英文/数字，例如 hana', maxlength: 32, disabled: !isNew });
      var passInp = ui.input({ type: 'password', placeholder: isNew ? '至少 4 位' : '留空表示不修改密码' });
      if (focusPass && !isNew) passInp.placeholder = '输入新密码即可重置，留空表示不改';
      var roleSel = ui.select([
        { value: 'user', label: '普通用户（只看被授权的房间）' },
        { value: 'admin', label: '管理员（可看全部房间与设置）' }
      ], u ? u.role : 'user', {
        onchange: function () { syncRooms(); }
      });
      var picked = {};
      ((u && u.allowed_rooms) || []).forEach(function (id) { picked[String(id)] = true; });

      var roomBox = h('div', { class: 'picklist' });
      function paintRooms() {
        ui.clear(roomBox);
        if (!rooms.length) {
          roomBox.appendChild(h('p', { class: 'fhint', text: '没有读到房间列表（可能是后端未就绪），保存时白名单会保持为空。' }));
          return;
        }
        rooms.forEach(function (r) {
          var id = String(r.room_id);
          var cb = h('input', {
            type: 'checkbox', checked: !!picked[id],
            onchange: function () { if (cb.checked) picked[id] = true; else delete picked[id]; }
          });
          roomBox.appendChild(h('label', { class: 'checkline pick' }, [
            cb,
            h('span', {}, [
              h('b', { text: r.room_name || r.bot_name || id }),
              h('span', { class: 'acct-id num', text: '房间 ' + id })
            ])
          ]));
        });
      }
      paintRooms();

      var roomField = ui.field('可访问房间（白名单）', h('div', {}, [
        h('div', { class: 'btnrow pick-actions' }, [
          h('button', { class: 'btn sm', onclick: function () { rooms.forEach(function (r) { picked[String(r.room_id)] = true; }); paintRooms(); } }, '全选'),
          h('button', { class: 'btn sm', onclick: function () { Object.keys(picked).forEach(function (k) { delete picked[k]; }); paintRooms(); } }, '清空')
        ]),
        roomBox
      ]), '不勾选则用户登录后看不到任何房间；管理员角色忽略这个白名单。');

      function syncRooms() { roomField.classList.toggle('off', roleSel.value === 'admin'); }

      var body = h('div', {}, [
        ui.field('用户名', nameInp, isNew ? '创建后不能改名' : '用户名不可修改'),
        isNew
          ? ui.field('初始密码', passInp, '至少 4 位（后端硬限制），创建后请让对方自行修改')
          : ui.field('重置密码', passInp, '不填就保持原密码；填了即重置，至少 4 位。重置后旧密码立刻失效'),
        ui.field('角色', roleSel),
        roomField
      ]);
      if (!isNew) {
        body.insertBefore(h('div', { class: 'res-callout' }, [
          ui.svg('key', 15),
          h('span', { text: focusPass ? '把下面的「重置密码」填好再保存，即可让该用户换一个新密码。' : '改密码和改权限都在这里：密码留空表示不动，角色与白名单随时可调。' })
        ]), body.firstChild);
      }
      setTimeout(syncRooms, 0);

      ui.dialog({
        title: isNew ? '新建用户' : (focusPass ? '重置密码 · ' + u.username : '编辑用户 · ' + u.username),
        body: body,
        okText: isNew ? '创建' : (focusPass ? '确认重置' : '保存'),
        wide: true,
        onOpen: function () { setTimeout(function () { (isNew || focusPass ? passInp : nameInp).focus(); }, 40); }
      }).then(function (ok) {
        if (!ok) return;
        var payload = { role: roleSel.value, allowed_rooms: Object.keys(picked) };
        var pass = String(passInp.value || '');
        if (isNew) {
          var name = String(nameInp.value || '').trim();
          if (!name) { ui.toast('用户名不能为空', 'warn'); return; }
          if (pass.length < 4) { ui.toast('密码至少 4 位', 'warn'); return; }
          payload.username = name;
          payload.password = pass;
          api.post('/api/admin/users', payload).then(function () {
            ui.toast('已创建用户 ' + name);
            loadAll();
          }, function (e) { ui.toast('创建失败：' + errText(e), 'err'); });
          return;
        }
        if (pass && pass.length < 4) { ui.toast('密码至少 4 位', 'warn'); return; }
        if (pass) payload.password = pass;
        api.put('/api/admin/users/' + encodeURIComponent(u.username), payload).then(function () {
          ui.toast('已保存 ' + u.username + (pass ? '（密码已更新）' : ''));
          loadAll();
        }, function (e) { ui.toast('保存失败：' + errText(e), 'err'); });
      });
    }

    /* ── 删除 ────────────────────────────────────────────────── */
    function removeUser(u, isMe) {
      var roomsN = (u.allowed_rooms || []).length;
      dangerConfirm('删除用户（不可撤销）', h('div', { class: 'dlgtext' }, [
        h('p', {}, ['将删除用户 ', h('b', { text: u.username }), '。']),
        h('p', { class: 'danger-note', text: roomsN
          ? '影响：该用户的房间白名单（' + roomsN + ' 个房间）会一并删除，对方将无法再登录。'
          : '影响：该账号将无法再登录后台。' }),
        isMe ? h('p', { class: 'danger-note', text: '注意：这是你当前登录的账号，删掉后你会立刻失去管理权限。' }) : null,
        h('p', { class: 'hint', text: '此操作不可撤销。若只是想收回权限，建议先改成普通用户并清空白名单。' })
      ]), '确认删除').then(function (ok) {
        if (!ok) return;
        api.del('/api/admin/users/' + encodeURIComponent(u.username)).then(function () {
          ui.toast('已删除用户 ' + u.username);
          loadAll();
        }, function (e) { ui.toast('删除失败：' + errText(e), 'err'); });
      });
    }

    return {
      html: '<div class="res-page"></div>',
      mount: function (node) {
        root = node;
        render();
        loadAll();
      }
    };
  }

  AYA.registerPage({
    key: 'users',
    label: '系统用户',
    group: '资源',
    icon: 'users',
    adminOnly: true,
    order: 62,
    view: view
  });
})();
