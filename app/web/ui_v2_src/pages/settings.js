/* Ayabot WebUI v2 · 机器人配置 + AI 回复（归属：config-dev）
 *
 * 解决旧版痛点：70+ 配置项被塞进 8 个弹窗，找一项要挨个点开。
 * 这一版改成：左侧分组锚点 + 顶部字段搜索（输入即过滤、命中高亮、回车定位）+ 内联列表编辑，
 * 全程不离开页面就能改完，底部固定「保存 / 保存并重启」。
 *
 * 接口（与 SPEC.md §3 一致）：
 *   读房间配置   GET    /api/rooms/{id}/config      → config_to_dict() 的完整对象
 *   存房间配置   POST   /api/rooms/{id}/config      ← 必须回传整份对象（后端是覆盖写）
 *   重启房间     POST   /api/rooms/{id}/restart
 *   房间列表     GET    /api/rooms
 *   全局 AI 配置 GET    /api/llm_config             → {enabled,provider,api_key,base_url,model,wake_word,
 *                                                      temperature,top_p,max_tokens,system_prompt,context{...}}
 *   存全局 AI    POST   /api/llm_config
 *   试一句       POST   /api/llm_test               {text} → {reply}
 *   导出 / 导入  GET    /api/llm_config/export · POST /api/llm_config/import
 *
 * 字段表（SCHEMA）里的每个 p 都是 app/config.py::config_to_dict 的叶子键路径，
 * 一个不多、一个不少 —— 少一个键，保存时那一项就会被后端的默认值顶掉。
 * 核对命令见交付回执（把 SCHEMA 的路径抽出来和 config_to_dict 的键做 diff）。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  /* ══ 选项表 ════════════════════════════════════════════════════ */
  var OPTS = {
    provider: [{ value: 'openai', label: 'OpenAI 兼容（多数厂商）' }, { value: 'anthropic', label: 'Anthropic 格式' }],
    ctxMode: [{ value: 'isolated', label: '按用户隔离' }, { value: 'merged', label: '所有用户合并' }],
    ctxContent: [{ value: 'llm_only', label: '只记 AI 对话' }, { value: 'all', label: '记所有弹幕' }],
    logLevel: [
      { value: 'DEBUG', label: 'DEBUG · 详细' }, { value: 'INFO', label: 'INFO · 常规' },
      { value: 'WARNING', label: 'WARNING · 只报异常' }, { value: 'ERROR', label: 'ERROR · 只报错误' }
    ],
    matchMode: [{ value: 'contains', label: '包含即命中' }, { value: 'exact', label: '完全相等' }],
    filterAction: [{ value: 'block', label: '拦截不发送' }, { value: 'censor', label: '命中不回复（仅记录）' }]
  };

  function num(v, d) { var n = Number(v); return isFinite(n) ? n : d; }
  function hour(v, d) { var n = Math.round(Number(v)); return isFinite(n) ? Math.min(23, Math.max(0, n)) : d; }
  function s(v) { return v === null || v === undefined ? '' : String(v); }

  /** 多模板列表的字段规格（内联编辑器与共享 listEditor 共用一套） */
  function tplFields() {
    return [
      { key: 'text', label: '模板内容', type: 'textarea', width: 'full', placeholder: '欢迎 {uname} 来到直播间~' },
      { key: 'time', label: '生效时段', type: 'time-range', width: 'full' }
    ];
  }
  function tplBlank() { return { text: '', time: { time_start: 0, time_end: 23 } }; }
  function tplIn(r) { return { text: s(r && r.text), time: { time_start: hour(r && r.time_start, 0), time_end: hour(r && r.time_end, 23) } }; }
  function tplOut(it) {
    return { text: s(it.text), time_start: hour(it.time && it.time.time_start, 0), time_end: hour(it.time && it.time.time_end, 23) };
  }
  function tplTitle(it, i) { return it.text ? String(it.text).slice(0, 18) : '第 ' + (i + 1) + ' 条'; }
  function tplValidate(it) { return s(it.text).trim() ? null : '模板内容不能为空'; }

  /* ══ 字段表 ════════════════════════════════════════════════════
   * t: switch|text|textarea|number|select|secret|list|guardlist|uidmap|guardmap|fortune|json
   * wide: 占满整行；hint 显示在控件下方；ph 占位符
   */
  var SCHEMA = [
    {
      key: 'base', label: '基础', icon: 'rooms', desc: '机器人身份与直播间标识。改完要重启房间服务才生效。',
      items: [
        { p: 'bot_name', label: '机器人名称', ph: 'ayabot', hint: '弹幕与日志里显示的名字' },
        { p: 'room_display_id', t: 'number', label: '直播间短号', hint: '直播间地址栏里的数字短号' },
        { p: 'anchor_uid', t: 'number', label: '主播 UID', hint: 'B 站用户 ID，用于识别主播本人发言' }
      ]
    },
    {
      key: 'limit', label: '限流与冷却', icon: 'clock', desc: '发太快会被 B 站风控，这里决定节奏。',
      items: [
        { p: 'rate_limit.send_interval_seconds', t: 'number', label: '发送间隔（秒）', step: '0.1', hint: '两条消息之间的最小间隔，1.2 左右比较稳' },
        { p: 'rate_limit.reply_delay_seconds', t: 'number', label: '回复延迟（秒）', step: '0.1', hint: '收到弹幕后等多久再回，稍等显得像真人' },
        { p: 'rate_limit.retry_count', t: 'number', label: '失败重试次数' },
        { p: 'rate_limit.max_queue_size', t: 'number', label: '发送队列上限', hint: '队列超过这个长度会丢弃最早的待发消息' },
        { p: 'cooldown.welcome_user_seconds', t: 'number', label: '同一用户欢迎冷却（秒）', hint: '0 = 不限制' },
        { p: 'cooldown.thanks_user_seconds', t: 'number', label: '同一用户感谢冷却（秒）', hint: '0 = 不限制，礼物多时建议 30 以上' }
      ]
    },
    {
      key: 'greet', label: '欢迎与感谢', icon: 'chat', desc: '进房、送礼、点赞、转发、关注、上舰的自动回复。{uname} 是用户名，{gift_name} 是礼物名。',
      items: [
        { p: 'features.welcome_enabled', t: 'switch', label: '进房欢迎' },
        { p: 'features.welcome_template', t: 'textarea', label: '欢迎文案', wide: true, ph: '欢迎 {uname} 来到直播间~' },
        { p: 'features.connected_message_enabled', t: 'switch', label: '开播连接提示', hint: '机器人连上直播间时发一条' },
        { p: 'features.connected_message', t: 'textarea', label: '连接提示文案', wide: true },
        { p: 'features.thanks_enabled', t: 'switch', label: '礼物感谢' },
        { p: 'features.thanks_template', t: 'textarea', label: '礼物感谢文案', wide: true, ph: '感谢 {uname} 送出的 {gift_name} x{gift_num}' },
        { p: 'features.guard_thanks_enabled', t: 'switch', label: '大航海感谢', hint: '开通/续费舰长、提督、总督时感谢' },
        { p: 'features.guard_thanks_template_captain', t: 'textarea', label: '舰长感谢', wide: true },
        { p: 'features.guard_thanks_template_commander', t: 'textarea', label: '提督感谢', wide: true },
        { p: 'features.guard_thanks_template_governor', t: 'textarea', label: '总督感谢', wide: true },
        { p: 'features.guard_thanks_template_default', t: 'textarea', label: '其它大航海感谢', wide: true, ph: '感谢 {uname} 的大航海 ({guard_type}) x{months}' },
        { p: 'features.like_thanks_enabled', t: 'switch', label: '点赞感谢' },
        { p: 'features.like_thanks_template', label: '点赞感谢文案', ph: '感谢 {uname} 的点赞~' },
        { p: 'features.share_thanks_enabled', t: 'switch', label: '转发感谢' },
        { p: 'features.share_thanks_template', label: '转发感谢文案', ph: '感谢分享直播间~' },
        { p: 'features.follow_thanks_enabled', t: 'switch', label: '关注感谢' },
        { p: 'features.follow_thanks_template', label: '关注感谢文案', ph: '感谢 {uname} 的关注~' },
        { p: 'features.use_chinese_numbers', t: 'switch', label: '数字转中文（局部）', hint: '盲盒等回复里的数字转成中文，绕开数字风控' },
        { p: 'features.use_chinese_numbers_global', t: 'switch', label: '数字转中文（全局）', hint: '所有回复都转，覆盖上面的局部开关' }
      ]
    },
    {
      key: 'adv', label: '进阶欢迎', icon: 'gift', desc: '多模板、按时段随机、大航海与荣耀等级专属欢迎。',
      items: [
        { p: 'features.guard_welcome_enabled', t: 'switch', label: '大航海进房欢迎', hint: '舰长/提督/总督进房时的专属欢迎，优先级高于普通欢迎' },
        { p: 'features.guard_welcome_templates', t: 'guardmap', label: '大航海欢迎（单条）', wide: true, hint: '每个等级一条，留空则用普通欢迎' },
        {
          p: 'features.guard_welcome_templates_list', t: 'guardlist', label: '大航海欢迎（多模板）', wide: true,
          hint: '每个等级可配多条，按时段随机挑一条；有内容时覆盖上面的单条'
        },
        {
          p: 'features.welcome_templates_list', t: 'list', label: '进房欢迎（多模板）', wide: true,
          sub: '每条可设生效时段，机器人每次随机选一条当前时段生效的；留空则用上面的单条模板',
          empty: '还没有多模板，加一条就会覆盖单条欢迎文案。',
          fields: tplFields(), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
          validate: tplValidate, le: { fields: tplFields() }
        },
        {
          p: 'features.welcome_templates_for_uids', t: 'uidmap', label: '指定 UID 专属欢迎', wide: true,
          sub: '给特定用户单独的欢迎文案，优先于通用模板',
          fields: [
            { key: 'uid', label: '用户 UID', type: 'number' },
            { key: 'template', label: '专属欢迎文案', type: 'textarea', width: 'full' }
          ]
        },
        { p: 'features.honor_welcome_enabled', t: 'switch', label: '荣耀等级欢迎', hint: '粉丝勋章等级达标的用户进房时专属欢迎' },
        { p: 'features.honor_welcome_min_level', t: 'number', label: '荣耀等级门槛', hint: '粉丝勋章等级 ≥ 此值时触发' },
        { p: 'features.honor_welcome_template', t: 'textarea', label: '荣耀欢迎文案', wide: true, ph: '欢迎荣耀{uname}进入直播间~' },
        {
          p: 'features.honor_welcome_templates_list', t: 'list', label: '荣耀欢迎（多模板）', wide: true,
          sub: '多条按时段随机', empty: '还没有多模板。',
          fields: tplFields(), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
          validate: tplValidate, le: { fields: tplFields() }
        }
      ]
    },
    {
      key: 'periodic', label: '定时消息', icon: 'clock', desc: '每隔一段时间自动发一条，用来提醒关注/引导互动。',
      items: [
        { p: 'features.periodic_message_enabled', t: 'switch', label: '定时消息' },
        { p: 'features.periodic_message_interval_seconds', t: 'number', label: '间隔（秒）', hint: '600 = 10 分钟' },
        { p: 'features.periodic_message_template', t: 'textarea', label: '单条文案', wide: true, ph: '点个关注不迷路~' },
        {
          p: 'features.periodic_messages_list', t: 'list', label: '多模板轮播', wide: true,
          sub: '多条按时段随机，有内容时覆盖上面的单条',
          empty: '还没有多模板，加一条就会覆盖单条文案。',
          fields: tplFields(), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
          validate: tplValidate, le: { fields: tplFields() }
        }
      ]
    },
    {
      key: 'blindbox', label: '盲盒', icon: 'gift', desc: '盲盒统计与玻璃心模式（亏损时隐藏真实收益）。{count} 个数、{cost} 花费、{profit} 收益。',
      items: [
        { p: 'features.blindbox_enabled', t: 'switch', label: '盲盒统计' },
        { p: 'features.blindbox_glassheart_enabled', t: 'switch', label: '玻璃心模式', hint: '开出的盲盒亏损时，用下面这句话搪塞过去' },
        { p: 'features.blindbox_glassheart_reply', label: '玻璃心回复', ph: '服务器繁忙，请稍后重试' },
        { p: 'features.blindbox_no_gift', label: '无送礼记录时的回复' },
        { p: 'features.blindbox_no_blindbox', label: '有送礼但无盲盒时的回复' },
        { p: 'features.blindbox_result_today', t: 'textarea', label: '今日战报模板', wide: true, ph: '今日盲盒共{count}个，花费{cost}，收益{profit}' },
        { p: 'features.blindbox_result_monthly', t: 'textarea', label: '本月战报模板', wide: true, ph: '本月盲盒共{count}个，花费{cost}，收益{profit}' }
      ]
    },
    {
      key: 'pk', label: 'PK 与其它事件', icon: 'shield', desc: 'PK 开始/结束播报，以及未开播时是否继续运行。',
      items: [
        { p: 'features.pk_report_enabled', t: 'switch', label: 'PK 开始播报' },
        { p: 'features.pk_report_template', t: 'textarea', label: 'PK 开始模板', wide: true, ph: 'PK开始！对手{opponent}，{fans}粉，{guards}，{audience}观众，贡献{score}' },
        { p: 'features.pk_end_report_enabled', t: 'switch', label: 'PK 结束播报', hint: '默认关闭：胜负判定易受 B 站接口波动影响' },
        { p: 'features.pk_end_template', t: 'textarea', label: 'PK 结束模板', wide: true, ph: '{result} 我方分数{score}' },
        { p: 'features.run_when_not_live', t: 'switch', label: '未开播也保持运行', hint: '未开播也连着弹幕服务器（测试用，开启后不会自动断连）' }
      ]
    },
    {
      key: 'data', label: '弹幕与数据', icon: 'terminal', desc: '记录了多久、留多少，影响弹幕页与排行榜能看到的历史。',
      items: [
        { p: 'features.danmaku_log_enabled', t: 'switch', label: '弹幕记录', hint: '关掉后不再记新弹幕；已有弹幕不会因此被删除（下面的天数与条数上限都不再生效）' },
        {
          p: 'features.danmaku_log_max_entries', t: 'number', label: '最多保存条数', min: 0, ph: '0（不限制）',
          hint: '0 = 不限制（默认，只受磁盘空间约束）。填了正数才按条数封顶：每记一条就删掉最旧的。和下面的「保留天数」是两个独立维度，任一为 0 则该维度不限制'
        },
        {
          p: 'features.danmaku_retention_days', t: 'number', label: '弹幕保留天数', min: 0, max: 3650,
          hint: '0 = 永久保留（默认 15 天）。注意：上面的「弹幕记录」开关关掉时，本项不生效，已有弹幕不会被删除'
        },
        {
          p: 'features.gift_retention_days', t: 'number', label: '礼物数据保留天数', min: 0, max: 3650,
          hint: '0 = 永久保存（默认 733 天，约 2 年）。清理在机器人启动时执行，超过天数的礼物与上舰记录会被删除'
        }
      ]
    },
    {
      key: 'kw', label: '关键词回复', icon: 'chat', desc: '命中关键词就自动回复，不走 AI。规则可增删改，支持限定 UID 与包含/精确匹配。',
      items: [
        { p: 'keyword_reply.enabled', t: 'switch', label: '关键词自动回复' },
        { p: 'keyword_reply.cooldown', t: 'number', label: '同一关键词冷却（秒）' },
        {
          p: 'keyword_reply.rules', t: 'rules', label: '回复规则', wide: true,
          sub: '每条规则可限定生效时段，只在时段内回复；留空 0 → 23 表示全天生效',
          empty: '还没有规则，加一条试试。',
          hint: '跨天写法：22 → 6 表示 22:00 到次日 06:00。时段是每条规则自己的字段（time_start / time_end），保存时随规则一起提交'
        }
      ]
    },
    {
      key: 'filter', label: '过滤与名单', icon: 'shield', desc: '黑名单、屏蔽词，以及给单个用户开小灶。',
      items: [
        {
          p: 'features.uid_blacklist', t: 'list', label: 'UID 黑名单', wide: true,
          sub: '名单里的用户，弹幕一律无视（不影响礼物记录）',
          empty: '黑名单是空的。',
          fields: [
            { key: 'uid', label: '用户 UID', type: 'number' },
            { key: 'time', label: '生效时段', type: 'time-range', width: 'full' }
          ],
          blank: function () { return { uid: 0, time: { time_start: 0, time_end: 23 } }; },
          inItem: function (r) { return { uid: num(r && r.uid, 0), time: { time_start: hour(r && r.time_start, 0), time_end: hour(r && r.time_end, 23) } }; },
          outItem: function (it) { return { uid: num(it.uid, 0), time_start: hour(it.time && it.time.time_start, 0), time_end: hour(it.time && it.time.time_end, 23) }; },
          itemTitle: function (it, i) { return it.uid ? 'UID ' + it.uid : '第 ' + (i + 1) + ' 条'; },
          validate: function (it) { return num(it.uid, 0) > 0 ? null : 'UID 必须是数字'; },
          le: { fields: [
            { key: 'uid', label: '用户 UID', type: 'number' },
            { key: 'time', label: '生效时段', type: 'time-range', width: 'full' }
          ] }
        },
        {
          p: 'features.keyword_filter', t: 'list', label: '关键词屏蔽', wide: true,
          sub: '限制机器人发送包含这些词的弹幕',
          empty: '还没有屏蔽词。',
          fields: [
            { key: 'keyword', label: '关键词', type: 'text', width: 'full' },
            { key: 'match_mode', label: '匹配方式', type: 'select', options: OPTS.matchMode },
            { key: 'action', label: '命中后', type: 'select', options: OPTS.filterAction }
          ],
          blank: function () { return { keyword: '', match_mode: 'contains', action: 'block' }; },
          inItem: function (r) { return { keyword: s(r && r.keyword), match_mode: s(r && r.match_mode) || 'contains', action: s(r && r.action) || 'block' }; },
          outItem: function (it) { return { keyword: s(it.keyword), match_mode: s(it.match_mode) || 'contains', action: s(it.action) || 'block' }; },
          itemTitle: function (it, i) { return s(it.keyword) || '第 ' + (i + 1) + ' 条'; },
          validate: function (it) { return s(it.keyword).trim() ? null : '关键词不能为空'; },
          le: { fields: [
            { key: 'keyword', label: '关键词', type: 'text', width: 'full' },
            { key: 'match_mode', label: '匹配方式', type: 'select', options: OPTS.matchMode },
            { key: 'action', label: '命中后', type: 'select', options: OPTS.filterAction }
          ] }
        },
        {
          p: 'features.uid_configs', t: 'list', label: 'UID 独立配置', wide: true,
          sub: '给单个用户单独指定欢迎文案与关键词规则',
          empty: '还没有独立配置。',
          fields: [
            { key: 'uid', label: '用户 UID', type: 'number' },
            { key: 'welcome_template', label: '专属欢迎文案', type: 'text', width: 'full' },
            { key: 'keyword_rules', label: '专属关键词规则（JSON 数组）', type: 'json', width: 'full', ph: '[{"keywords":["点歌"],"reply":"想听什么？"}]' }
          ],
          blank: function () { return { uid: 0, welcome_template: '', keyword_rules: '[]' }; },
          inItem: function (r) {
            return {
              uid: num(r && r.uid, 0), welcome_template: s(r && r.welcome_template),
              keyword_rules: jsonText(r && r.keyword_rules)
            };
          },
          outItem: function (it) {
            return { uid: num(it.uid, 0), welcome_template: s(it.welcome_template), keyword_rules: jsonParse(it.keyword_rules) };
          },
          itemTitle: function (it, i) { return it.uid ? 'UID ' + it.uid : '第 ' + (i + 1) + ' 条'; },
          validate: function (it) { return num(it.uid, 0) > 0 ? null : 'UID 必须是数字'; }
        }
      ]
    },
    {
      key: 'fortune', label: '自定义签文', icon: 'bookmark', desc: '#抽签 命令的签文内容。每个等级可填多条，抽签时随机选一条，留空用默认。',
      items: [
        { p: 'custom_fortunes', t: 'fortune', label: '签文', wide: true }
      ]
    },
    {
      key: 'runtime', label: '运行参数', icon: 'sliders', desc: '轮询节奏、日志、WebUI 绑定地址，以及指令前缀相关的开关。',
      items: [
        { p: 'runtime.poll_interval_seconds', t: 'number', label: '轮询间隔（秒）' },
        { p: 'runtime.timezone', label: '时区', ph: 'Asia/Shanghai', hint: '影响定时消息与签文的时段判断' },
        { p: 'runtime.log_level', t: 'select', label: '日志级别', options: OPTS.logLevel },
        { p: 'features.allow_bare_commands', t: 'switch', label: '允许不带 # 的指令', hint: '不加 # 也能触发 #签到 之类的指令' },
        { p: 'features.llm_bare_trigger', t: 'switch', label: 'AI 免 # 前缀唤醒', hint: '弹幕开头就是唤醒词即触发 AI' },
        { p: 'features.llm_keyword_trigger', t: 'switch', label: '包含唤醒词即触发 AI', hint: '需要先打开上面的「AI 免 # 前缀唤醒」' },
        { p: 'web_ui.host', label: 'WebUI 监听地址', ph: '0.0.0.0', hint: '改了要重启服务才生效' },
        { p: 'web_ui.port', t: 'number', label: 'WebUI 端口' },
        { p: 'web_ui.api_domain', label: 'API 域名', ph: 'https://example.com', hint: '给外部调用用的地址，留空则用本机地址' }
      ]
      /* 这里刻意不放 llm.* —— 那些人设/模型字段统一在「AI 回复」标签里改。
         同一个字段开两个入口，正是「改了不生效 / 不知道改的是哪份」的源头。 */
    }
  ];

  /** 房间级 llm.* 字段（路径与 config_to_dict 的 llm.* 完全一致） */
  function LLM_ROOM_ITEMS() {
    return [
      { p: 'llm.enabled', t: 'switch', label: '启用 AI 回复' },
      { p: 'llm.provider', t: 'select', label: '接口格式', options: OPTS.provider },
      { p: 'llm.base_url', label: 'Base URL', ph: 'https://api.siliconflow.cn/v1', wide: true },
      { p: 'llm.model', label: '模型名', ph: 'deepseek-ai/DeepSeek-V4.1-Flash' },
      { p: 'llm.wake_word', label: '唤醒词', ph: 'ayabot', hint: '弹幕发送 #唤醒词 内容 触发' },
      { p: 'llm.api_key', t: 'secret', label: 'API Key', wide: true },
      { p: 'llm.temperature', t: 'number', label: 'temperature', step: '0.1', hint: '0~2，越高越随机' },
      { p: 'llm.top_p', t: 'number', label: 'top_p', step: '0.05', hint: '0~1，采样范围' },
      { p: 'llm.max_tokens', t: 'number', label: 'max_tokens', hint: '单次回复长度上限' },
      { p: 'llm.system_prompt', t: 'textarea', label: '人设（system_prompt）', wide: true, rows: 4,
        hint: '这个房间的机器人说话就是这个口径。保存后需重启该房间才生效 —— 想先看效果就点右边的「试一句」。' },
      { p: 'llm.context.enabled', t: 'switch', label: '对话上下文' },
      { p: 'llm.context.mode', t: 'select', label: '上下文隔离方式', options: OPTS.ctxMode },
      { p: 'llm.context.content', t: 'select', label: '记哪些内容', options: OPTS.ctxContent },
      { p: 'llm.context.max_messages', t: 'number', label: '上下文保留条数' }
    ];
  }

  /* AI 回复页（房间级 llm 段）：字段名与 config_to_dict 的 llm.* 一致。
   * 为什么读房间而不是全局：房间机器人是独立子进程，启动时读 rooms/<id>/config.yaml 的 llm 段
   * （app/main.py --room → load_config），启动后不再重读；根 config.yaml 只在新建房间时当模板复制过去。
   * 以前这里读写全局 /api/llm_config，于是「界面改了人设、机器人答的还是旧的」——两处不是同一份配置。 */
  var LLM_GROUPS = [
    { key: 'aic', label: '连接与鉴权', icon: 'key', desc: '本房间机器人真正会用的那份配置。没 Key 也能用：魔搭 ModelScope 手机号注册每天送 2000 次调用。', items: null },
    { key: 'aig', label: '生成参数', icon: 'sliders', desc: '唤醒词决定怎么触发；温度/top_p 决定回复有多放飞。', items: null },
    { key: 'aip', label: '人设与上下文', icon: 'chat', desc: '人设写得越具体，回复越像你要的那个人。改完记得保存并重启本房间。', items: null }
  ];
  (function fillLlmGroups() {
    var all = LLM_ROOM_ITEMS();
    var byPath = {};
    all.forEach(function (it) { byPath[it.p] = it; });
    var pick = function (keys) {
      return keys.map(function (k) {
        var it = byPath['llm.' + k];
        return { p: 'llm.' + k, t: it.t, label: it.label, hint: it.hint, ph: it.ph, options: it.options, step: it.step, rows: it.rows, wide: it.wide };
      });
    };
    LLM_GROUPS[0].items = pick(['enabled', 'provider', 'base_url', 'api_key', 'model']);
    LLM_GROUPS[1].items = pick(['wake_word', 'temperature', 'top_p', 'max_tokens']);
    LLM_GROUPS[2].items = pick(['system_prompt', 'context.enabled', 'context.mode', 'context.content', 'context.max_messages']);
  })();

  var FORTUNE_KEYS = [
    { key: 'daiji', label: '大吉', ph: '今天运气爆棚！' },
    { key: 'zhongji', label: '中吉', ph: '运势不错~' },
    { key: 'xiaoji', label: '小吉', ph: '平稳的一天~' },
    { key: 'moji', label: '末吉', ph: '平淡是福~' },
    { key: 'xiong', label: '凶', ph: '今天低调行事~' },
    { key: 'daxiong', label: '大凶', ph: '吃顿好的安慰自己~' }
  ];
  var GUARD_LEVELS = [
    { key: 'captain', label: '舰长' },
    { key: 'commander', label: '提督' },
    { key: 'governor', label: '总督' }
  ];

  /* ══ 路径读写 ══════════════════════════════════════════════════ */
  function getPath(obj, path) {
    var seg = String(path).split('.'), v = obj, i;
    for (i = 0; i < seg.length; i++) {
      if (v === null || v === undefined) return undefined;
      v = v[seg[i]];
    }
    return v;
  }
  function setPath(obj, path, val) {
    var seg = String(path).split('.'), v = obj, i, k;
    for (i = 0; i < seg.length - 1; i++) {
      k = seg[i];
      if (v[k] === null || typeof v[k] !== 'object') v[k] = {};
      v = v[k];
    }
    v[seg[seg.length - 1]] = val;
  }
  function jsonText(v) {
    try { return JSON.stringify(v === undefined || v === null ? [] : v); } catch (e) { return '[]'; }
  }
  function jsonParse(t) {
    try { var v = JSON.parse(String(t === undefined || t === null || t === '' ? '[]' : t)); return v; } catch (e) { return null; }
  }
  function clone(o) { try { return JSON.parse(JSON.stringify(o)); } catch (e) { return o; } }

  /* ══ 页面 ══════════════════════════════════════════════════════ */
  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;
    var route = (ctx && ctx.route) || { name: 'settings', params: {} };

    var S = {
      phase: 'loading',        // loading | ready | error
      err: '',
      rooms: [],
      roomId: s(route.params.id),
      tab: route.params.tab === 'llm' ? 'llm' : 'config',
      q: s(route.params.q),
      cfg: null, cfgSnap: '',
      llmReveal: false,
      busy: false,
      testText: '', testReply: '', testBusy: false,
      hitN: 0, flashPath: ''
    };

    var root = null, panes = {}, active = null, node = null;
    var lastHash = location.hash;

    /* ── 小工具 ─────────────────────────────────────────────── */
    function errText(e) { return (e && (e.message || String(e))) || '未知错误'; }
    /* 「AI 回复」页与「机器人配置」页共用同一份房间配置和同一个当前房间 ——
       两个标签只读同一份 S.cfg，不另开一套状态，避免"我到底改的是哪个房间"。 */
    function llmOf() { return (S.cfg && S.cfg.llm) || {}; }
    function isDirtyCfg() { return !!S.cfg && JSON.stringify(S.cfg) !== S.cfgSnap; }
    function dirty() { return isDirtyCfg(); }

    function marked(text, q) {
      var str = s(text);
      if (!q) return ui.esc(str);
      var lower = str.toLowerCase(), ql = q.toLowerCase(), out = '', i = 0;
      if (!ql) return ui.esc(str);
      while (i <= str.length) {
        var k = lower.indexOf(ql, i);
        if (k < 0) { out += ui.esc(str.slice(i)); break; }
        out += ui.esc(str.slice(i, k)) + '<mark>' + ui.esc(str.slice(k, k + ql.length)) + '</mark>';
        i = k + ql.length;
      }
      return out;
    }

    function txt(nodeEl, text) {
      var holder = { node: nodeEl, text: s(text) };
      nodeEl.textContent = holder.text;
      return holder;
    }

    /* ── 控件（内联版）───────────────────────────────────────── */
    function ctl(f, val, onChange) {
      /* 两套字段措辞都要吃：SCHEMA 里写的是 t:'number'，而传给 AYA.ui.listEditor 的
         规格用的是 type:'number'（我复用同一份 specs）。以前只认 f.type，
         结果 SCHEMA 里那 31 个 t:'number' 字段全被渲染成文本框（min/max/step 也一起丢了）。 */
      var t = f.type || f.t || 'text';
      if (t === 'switch') return ui.switch(!!val, onChange);
      if (t === 'textarea') {
        return h('textarea', {
          class: 'inp', rows: f.rows || 2, placeholder: f.ph || '', value: s(val),
          oninput: function (e) { onChange(e.target.value); }
        });
      }
      if (t === 'number') {
        var numInp = h('input', {
          class: 'inp', type: 'number', min: f.min, max: f.max, step: f.step || null,
          placeholder: f.ph || '', value: val === null || val === undefined || val === '' ? '' : val,
          oninput: function (e) { onChange(e.target.value === '' ? '' : Number(e.target.value)); }
        });
        /* min/max 只写在标签上是「建议」，手打仍能塞进负数；而 gift_days > 0 / danmaku_days > 0
           这种守卫会把负数当成永久保留 —— 属于无意义输入。所以失焦时兜一次夹取。 */
        if (f.min !== undefined || f.max !== undefined) {
          numInp.addEventListener('change', function () {
            var raw = numInp.value;
            if (raw === '') return;
            var v = Number(raw);
            if (!isFinite(v)) { numInp.value = ''; onChange(''); return; }
            var c = v;
            if (f.min !== undefined && c < f.min) c = f.min;
            if (f.max !== undefined && c > f.max) c = f.max;
            if (c !== v) {
              numInp.value = c;
              onChange(c);
              ui.toast('已按允许范围调整为 ' + c, 'warn');
            }
          });
        }
        return numInp;
      }
      if (t === 'select') return ui.select(f.options || [], val, { onchange: function (e) { onChange(e.target.value); } });
      if (t === 'time-range') {
        var v0 = (val && typeof val === 'object') ? val : { time_start: 0, time_end: 23 };
        var wrap = h('div', { class: 'rng' });
        var a = h('input', { class: 'inp', type: 'number', min: 0, max: 23, value: hour(v0.time_start, 0) });
        var b = h('input', { class: 'inp', type: 'number', min: 0, max: 23, value: hour(v0.time_end, 23) });
        function push() { onChange({ time_start: hour(a.value, 0), time_end: hour(b.value, 23) }); }
        a.addEventListener('input', push); b.addEventListener('input', push);
        wrap.appendChild(h('span', { class: 'rng-l', text: '时段' }));
        wrap.appendChild(a);
        wrap.appendChild(h('span', { class: 'rng-sep', text: '—' }));
        wrap.appendChild(b);
        wrap.appendChild(h('span', { class: 'rng-suf', text: '点' }));
        return wrap;
      }
      if (t === 'json') {
        var ta = h('textarea', {
          class: 'inp', rows: 2, placeholder: f.ph || '', value: s(val),
          oninput: function (e) {
            var ok = !s(e.target.value).trim() || jsonParse(e.target.value) !== null;
            e.target.style.borderColor = ok ? '' : 'var(--bad)';
            if (!ok && !e.target._warned) { e.target._warned = true; ui.toast('这段 JSON 还不合法，保存时会按空规则处理', 'warn'); }
            if (ok) e.target._warned = false;
            onChange(e.target.value);
          }
        });
        return ta;
      }
      if (t === 'secret') {
        var box = h('div', { class: 'cfg-inline' });
        var inp = h('input', {
          class: 'inp', type: S.llmReveal ? 'text' : 'password', placeholder: f.ph || 'sk-...', value: s(val),
          oninput: function (e) { onChange(e.target.value); }
        });
        box.appendChild(inp);
        box.appendChild(h('button', {
          class: 'btn sm ghost', type: 'button', text: S.llmReveal ? '隐藏' : '显示',
          onclick: function () { S.llmReveal = !S.llmReveal; inp.type = S.llmReveal ? 'text' : 'password'; this.textContent = S.llmReveal ? '隐藏' : '显示'; }
        }));
        if (f.uid) {
          box.appendChild(h('button', {
            class: 'btn sm ghost', type: 'button', text: '复制', onclick: function () { ui.copy(s(val), '已复制'); }
          }));
        }
        return box;
      }
      return h('input', { class: 'inp', type: 'text', placeholder: f.ph || '', value: s(val), oninput: function (e) { onChange(e.target.value); } });
    }

    /* ── 内联列表 + 共享 listEditor ──────────────────────────── */
    function inlineList(o) {
      var items = o.items;
      var box = h('div', { class: 'lst' });
      var cnt = h('span', { class: 'cnt', text: items.length + ' 条' });

      function commit() { o.onCommit(items); cnt.textContent = items.length + ' 条'; }

      function itemNode(it, i) {
        var card = h('div', { class: 'lst-item' });
        var titleNode = h('b', { text: o.itemTitle ? o.itemTitle(it, i) : '第 ' + (i + 1) + ' 条' });
        card.appendChild(h('header', {}, [
          titleNode,
          h('span', { class: 'sp' }),
          h('button', {
            class: 'icon-btn', type: 'button', title: '删除这条', 'aria-label': '删除这条',
            onclick: function () { items.splice(i, 1); commit(); redraw(); }
          }, ui.svg('x', 14))
        ]));
        var body = h('div', { class: 'lst-f' });
        o.fields.forEach(function (f) {
          var cell = h('div', { class: f.width === 'full' ? 'full' : '' });
          cell.appendChild(h('span', { class: 'lst-lab', text: f.label }));
          cell.appendChild(ctl(f, it[f.key], function (v) {
            it[f.key] = v;
            commit();
            /* 标题跟着内容走：改关键词或时段时，条目标题要当场反映，否则用户看不到自己设的时段 */
            if (o.itemTitle) titleNode.textContent = o.itemTitle(it, i);
          }));
          body.appendChild(cell);
        });
        card.appendChild(body);
        return card;
      }
      function redraw() {
        ui.clear(box);
        if (!items.length) box.appendChild(h('p', { class: 'lst-empty', text: o.empty || '还没有条目，点下面按钮加一条。' }));
        items.forEach(function (it, i) { box.appendChild(itemNode(it, i)); });
      }
      redraw();

      var actsKids = [];
      actsKids.push(h('button', {
        class: 'btn sm ghost', type: 'button',
        onclick: function () { items.push(o.blank()); commit(); redraw(); }
      }, [ui.svg('plus', 13), h('span', { text: ' 添加一条' })]));
      if (o.le) {
        actsKids.push(h('button', {
          class: 'btn sm ghost', type: 'button',
          onclick: function () {
            var spec = {
              title: o.title || '编辑列表', sub: o.sub || '改完点保存', items: clone(items),
              fields: o.le.fields, addText: '＋ 添加一条', emptyText: o.empty,
              itemTitle: o.itemTitle, validate: o.validate
            };
            ui.listEditor(spec).then(function (res) {
              if (!res) return;
              items.length = 0;
              res.forEach(function (x) { items.push(o.le.in ? o.le.in(x) : x); });
              commit(); redraw();
            });
          }
        }, [ui.svg('sliders', 13), h('span', { text: ' 大窗编辑' })]));
      }
      actsKids.push(cnt);
      return h('div', {}, [box, h('div', { class: 'lst-actions' }, actsKids)]);
    }

    /* ── 各类型字段 ─────────────────────────────────────────── */
    function listField(item, obj, path, onDirty) {
      var raw = getPath(obj, path);
      var items = (Array.isArray(raw) ? raw : []).map(function (r) { return item.inItem(r); });
      return inlineList({
        items: items, fields: item.fields, blank: item.blank, title: item.label, sub: item.sub,
        empty: item.empty, itemTitle: item.itemTitle, validate: item.validate,
        le: item.le ? { fields: item.le.fields, in: null } : null,
        onCommit: function (list) {
          /* 空列表写回 null（不是 []）：config.py 的 _normalize_template_list /
             uid_blacklist / keyword_filter 都以 null 表示「没配」，写成 [] 会把语义变味。 */
          setPath(obj, path, list.length ? list.map(function (it) { return item.outItem(it); }) : null);
          onDirty();
        }
      });
    }

    function guardListField(item, obj, path, onDirty) {
      var raw = getPath(obj, path) || {};
      var wrap = h('div', {});
      GUARD_LEVELS.forEach(function (lv) {
        var sub = h('div', { class: 'lst-sub' });
        var head = h('h4', {}, [h('span', { text: lv.label }), h('em', { text: 'guard_welcome_templates_list.' + lv.key })]);
        sub.appendChild(head);
        var items = (Array.isArray(raw[lv.key]) ? raw[lv.key] : []).map(tplIn);
        sub.appendChild(inlineList({
          items: items, fields: tplFields(), blank: tplBlank, title: lv.label + '欢迎模板',
          sub: '按时段随机挑一条', empty: lv.label + '还没有多模板。', itemTitle: tplTitle, validate: tplValidate,
          le: { fields: tplFields(), in: null },
          onCommit: function (list) {
            var cur = getPath(obj, path);
            if (!cur || typeof cur !== 'object') cur = {};
            cur[lv.key] = list.map(tplOut);
            setPath(obj, path, cur);
            onDirty();
          }
        }));
        wrap.appendChild(sub);
      });
      return wrap;
    }

    function guardMapField(item, obj, path, onDirty) {
      var raw = getPath(obj, path) || {};
      var wrap = h('div', { class: 'lst-f' });
      GUARD_LEVELS.forEach(function (lv) {
        var cell = h('div', { class: 'full' });
        cell.appendChild(h('span', { class: 'lst-lab', text: lv.label + '欢迎文案' }));
        cell.appendChild(ctl({ type: 'textarea', ph: lv.label + '进房时的专属欢迎' }, raw[lv.key], function (v) {
          var cur = getPath(obj, path);
          if (!cur || typeof cur !== 'object') cur = {};
          cur[lv.key] = v;
          setPath(obj, path, cur);
          onDirty();
        }));
        wrap.appendChild(cell);
      });
      return wrap;
    }

    function uidMapField(item, obj, path, onDirty) {
      var raw = getPath(obj, path) || {};
      var items = Object.keys(raw).map(function (k) { return { uid: num(k, 0), template: s(raw[k]) }; });
      return inlineList({
        items: items, fields: item.fields, title: item.label, sub: item.sub, empty: item.empty,
        blank: function () { return { uid: 0, template: '' }; },
        itemTitle: function (it, i) { return it.uid ? 'UID ' + it.uid : '第 ' + (i + 1) + ' 条'; },
        validate: function (it) { return num(it.uid, 0) > 0 && s(it.template).trim() ? null : 'UID 与欢迎文案都要填'; },
        le: { fields: item.fields, in: null },
        onCommit: function (list) {
          var out = {};
          list.forEach(function (it) { if (num(it.uid, 0) > 0 && s(it.template).trim()) out[String(num(it.uid, 0))] = s(it.template); });
          setPath(obj, path, Object.keys(out).length ? out : null);
          onDirty();
        }
      });
    }

    function rulesField(item, obj, path, onDirty) {
      var raw = getPath(obj, path);
      var items = (Array.isArray(raw) ? raw : []).map(function (r) {
        return {
          keywords: (r && Array.isArray(r.keywords)) ? r.keywords.slice() : [],
          reply: s(r && r.reply),
          match_mode: s(r && r.match_mode) || 'contains',
          allowed_uids: (r && Array.isArray(r.allowed_uids)) ? r.allowed_uids.slice() : [],
          /* 时段：internal 形状统一成 {time_start,time_end}，只在收尾处铺平成两个顶层键 */
          time: { time_start: hour(r && r.time_start, 0), time_end: hour(r && r.time_end, 23) }
        };
      });
      var fields = [
        { key: 'keywords', label: '关键词（逗号分隔）', type: 'csv', width: 'full', ph: '吃了吗, 吃饭了吗' },
        { key: 'reply', label: '回复内容', type: 'textarea', width: 'full', rows: 2 },
        { key: 'match_mode', label: '匹配方式', type: 'select', options: OPTS.matchMode },
        { key: 'allowed_uids', label: '限定 UID（留空 = 所有人）', type: 'csvnum', ph: '12003, 99881' },
        { key: 'time', label: '生效时段', type: 'time-range', width: 'full', hint: '跨天写法：22 → 6 表示 22:00 到次日 06:00' }
      ];
      return inlineList({
        items: items, fields: fields, title: item.label, sub: item.sub, empty: item.empty,
        blank: function () { return { keywords: [], reply: '', match_mode: 'contains', allowed_uids: [], time: { time_start: 0, time_end: 23 } }; },
        itemTitle: function (it, i) {
          var who = it.keywords.length ? it.keywords.join(' / ') : '第 ' + (i + 1) + ' 条';
          var t = it.time || {};
          var all = hour(t.time_start, 0) === 0 && hour(t.time_end, 23) === 23;
          return who + (all ? '' : '（' + hour(t.time_start, 0) + '→' + hour(t.time_end, 23) + ' 点）');
        },
        validate: function (it) { return it.keywords.length && s(it.reply).trim() ? null : '关键词与回复都要填'; },
        le: {
          fields: [
            { key: 'keywords', label: '关键词', type: 'text', width: 'full', placeholder: '多个关键词用逗号分隔' },
            { key: 'reply', label: '回复内容', type: 'textarea', width: 'full' },
            { key: 'match_mode', label: '匹配方式', type: 'select', options: OPTS.matchMode },
            { key: 'allowed_uids', label: '限定 UID', type: 'text', placeholder: '留空 = 所有人' },
            /* 注意：AYA.ui.listEditor 的 time-range 会把值写成 item[f.key] = {time_start,time_end}，
               所以这里用中性的 key='time'（写 'time_start' 会变成嵌套对象），出窗时再拍平。 */
            { key: 'time', label: '生效时段', type: 'time-range', width: 'full' }
          ],
          in: function (x) {
            var t = (x && typeof x.time === 'object' && x.time) || {};
            return {
              keywords: splitCsv(x.keywords), reply: s(x.reply), match_mode: s(x.match_mode) || 'contains',
              allowed_uids: splitCsv(x.allowed_uids).map(Number).filter(function (n) { return isFinite(n) && n > 0; }),
              time: {
                time_start: hour(t.time_start !== undefined ? t.time_start : x.time_start, 0),
                time_end: hour(t.time_end !== undefined ? t.time_end : x.time_end, 23)
              }
            };
          }
        },
        onCommit: function (list) {
          /* rules 在 config_to_dict 里是整值输出、后端整段替换 → 每条必须给全 6 个键，
             否则 rules[] 里缺 time_start/time_end 的条目会被后端补成全天（那就是丢配置）。 */
          setPath(obj, path, list.map(function (it) {
            var t = it.time || {};
            return {
              keywords: it.keywords.slice(),
              reply: s(it.reply),
              match_mode: s(it.match_mode) || 'contains',
              allowed_uids: it.allowed_uids.length ? it.allowed_uids.slice() : null,
              time_start: hour(t.time_start, 0),
              time_end: hour(t.time_end, 23)
            };
          }));
          onDirty();
        }
      });
    }

    function fortuneField(item, obj, path, onDirty) {
      var raw = getPath(obj, path) || {};
      var wrap = h('div', {});
      FORTUNE_KEYS.forEach(function (fk) {
        var sub = h('div', { class: 'lst-sub' });
        sub.appendChild(h('h4', {}, [h('span', { text: fk.label }), h('em', { text: 'custom_fortunes.' + fk.key })]));
        var items = (Array.isArray(raw[fk.key]) ? raw[fk.key] : []).map(function (x) { return { text: s(x) }; });
        sub.appendChild(inlineList({
          items: items,
          fields: [{ key: 'text', label: '签文内容', type: 'textarea', width: 'full', ph: fk.ph }],
          blank: function () { return { text: '' }; }, title: fk.label + '签文', empty: fk.label + '还没有自定义签文，留空用默认。',
          itemTitle: function (it, i) { return s(it.text) ? String(it.text).slice(0, 18) : '第 ' + (i + 1) + ' 条'; },
          validate: function (it) { return s(it.text).trim() ? null : '签文不能为空'; },
          le: {
            fields: [{ key: 'text', label: '签文内容', type: 'textarea', width: 'full', placeholder: fk.ph }],
            in: function (x) { return { text: s(x.text) }; }
          },
          onCommit: function (list) {
            var cur = getPath(obj, path);
            if (!cur || typeof cur !== 'object') cur = {};
            var arr = list.map(function (it) { return s(it.text); }).filter(function (t) { return t.trim(); });
            if (arr.length) cur[fk.key] = arr; else delete cur[fk.key];
            setPath(obj, path, cur);
            onDirty();
          }
        }));
        wrap.appendChild(sub);
      });
      return wrap;
    }

    function splitCsv(v) {
      return s(v).split(/[,，;；\s]+/).map(function (x) { return x.trim(); }).filter(Boolean);
    }

    /* csv / csvnum 需要包一层（内联控件用数组存值） */
    var baseCtl = ctl;
    ctl = function (f, val, onChange) {
      if (f.type === 'csv') {
        return h('input', {
          class: 'inp', type: 'text', placeholder: f.ph || '多个值用逗号分隔', value: (val || []).join(', '),
          oninput: function (e) { onChange(splitCsv(e.target.value)); }
        });
      }
      if (f.type === 'csvnum') {
        return h('input', {
          class: 'inp', type: 'text', placeholder: f.ph || '留空 = 所有人', value: (val || []).join(', '),
          oninput: function (e) {
            onChange(splitCsv(e.target.value).map(Number).filter(function (n) { return isFinite(n) && n > 0; }));
          }
        });
      }
      return baseCtl(f, val, onChange);
    };

    /* ── 一行字段 ───────────────────────────────────────────── */
    function row(item, obj, path, onDirty, pane) {
      var val = getPath(obj, path);
      var isSwitch = item.t === 'switch';
      var wide = item.wide || isSwitch === false && (item.t === 'textarea' || item.t === 'list' || item.t === 'rules' || item.t === 'guardlist' || item.t === 'guardmap' || item.t === 'uidmap' || item.t === 'fortune');
      var el = h('div', { class: 'cfg-row' + (isSwitch ? '' : wide ? ' span2' : '') });
      el.dataset.path = path;

      var labelNode = h('span', { class: 'cfg-label' });
      var pathNode = h('code', { class: 'cfg-path' });
      var head = h('div', { class: 'cfg-row-hd' }, [labelNode, pathNode]);

      var body;
      if (isSwitch) {
        var swl = h('div', { class: 'cfg-swl' }, [head]);
        /* hint 统一由下面那段公共代码渲染并登记（要参与搜索高亮），这里不能再来一遍，
           否则开关行的提示会重复出现两行。 */
        el.appendChild(h('div', { class: 'cfg-sw' }, [
          swl,
          ui.switch(!!val, function (on) { setPath(obj, path, on); onDirty(); })
        ]));
        body = el;
      } else {
        el.appendChild(head);
        var c;
        if (item.t === 'list') c = listField(item, obj, path, onDirty);
        else if (item.t === 'rules') c = rulesField(item, obj, path, onDirty);
        else if (item.t === 'guardlist') c = guardListField(item, obj, path, onDirty);
        else if (item.t === 'guardmap') c = guardMapField(item, obj, path, onDirty);
        else if (item.t === 'uidmap') c = uidMapField(item, obj, path, onDirty);
        else if (item.t === 'fortune') c = fortuneField(item, obj, path, onDirty);
        else c = ctl(item, val, function (v) { setPath(obj, path, v); onDirty(); });
        el.appendChild(c);
        body = el;
      }
      if (item.hint) {
        var hintNode = h('p', { class: 'cfg-hint' });
        el.appendChild(hintNode);
        el._hint = hintNode;
      }
      if (item.sub && item.t !== 'list' && item.t !== 'rules') el.appendChild(h('p', { class: 'cfg-hint', text: item.sub }));

      var rec = { el: el, item: item, path: path, texts: [] };
      rec.texts.push(txt(labelNode, item.label || path));
      rec.texts.push(txt(pathNode, path));
      if (el._hint) rec.texts.push(txt(el._hint, item.hint));
      rec.hay = [item.label || '', path, item.hint || '', item.sub || '', pane.group.label].join(' ').toLowerCase();
      return rec;
    }

    /* ── 面板（一组字段 + 搜索过滤）──────────────────────────── */
    function buildPane(groups, obj, pathOf, onDirty) {
      var pane = { groups: [], rows: [], texts: [], q: '' };
      var main = h('div', {});
      groups.forEach(function (g) {
        var sec = h('section', { class: 'cfg-group', id: 'cfg-g-' + g.key });
        sec.appendChild(h('header', {}, [ui.svg(g.icon, 15), h('h3', { text: g.label }), h('span', { class: 'gtag', text: g.key }) ]));
        if (g.desc) sec.appendChild(h('p', { class: 'gdesc', text: g.desc }));
        var body = h('div', { class: 'cfg-body' });
        var cols = h('div', { class: 'cfg-cols' });
        var grec = { key: g.key, label: g.label, sec: sec, rows: [], items: g.items };
        var groupPane = { group: g, texts: [] };
        g.items.forEach(function (item) {
          var p = pathOf(item.p);
          var rec = row(item, obj, p, onDirty, groupPane);
          grec.rows.push(rec);
          pane.rows.push(rec);
          cols.appendChild(rec.el);
        });
        body.appendChild(cols);
        sec.appendChild(body);
        main.appendChild(sec);
        pane.groups.push(grec);
      });
      pane.node = main;
      return pane;
    }

    function anchorList(pane, onJump) {
      var nav = h('nav', { class: 'cfg-side' });
      pane.groups.forEach(function (g) {
        var cnt = h('em', { text: String(g.rows.length) });
        var btn = h('button', {
          class: 'cfg-anchor', type: 'button', dataset: { g: g.key },
          onclick: function () { onJump(g); }
        }, [ui.svg(g.items && g.items[0] ? gIcon(g) : 'dots', 14), h('span', { text: g.label }), cnt]);
        g.anchor = btn; g.count = cnt;
        nav.appendChild(btn);
      });
      return nav;
      function gIcon() { return 'dots'; }
    }

    /* ── 过滤 / 高亮 / 定位 ─────────────────────────────────── */
    function applyFilter(pane, q) {
      q = s(q).trim();
      pane.q = q;
      var ql = q.toLowerCase(), hits = 0;
      pane.rows.forEach(function (r) {
        var hit = !ql || r.hay.indexOf(ql) >= 0;
        r.el.classList.toggle('hidden', !hit);
        if (hit) hits++;
        var flash = S.flashPath && r.path === S.flashPath;
        if (flash) r.el.classList.add('flash');
        r.texts.forEach(function (t) {
          if (hit && ql) t.node.innerHTML = marked(t.text, q);
          else t.node.textContent = t.text;
        });
      });
      pane.groups.forEach(function (g) {
        var vis = g.rows.filter(function (r) { return !r.el.classList.contains('hidden'); });
        g.sec.classList.toggle('hidden', !vis.length);
        if (g.anchor) g.anchor.classList.toggle('hidden', !vis.length);
        if (g.count) g.count.textContent = ql ? (vis.length + '/' + g.rows.length) : String(g.rows.length);
      });
      S.hitN = hits;
      if (hitN) hitN.textContent = ql ? ('命中 ' + hits + ' 项') : '';
      S.flashPath = '';
    }

    function jumpTo(g) {
      var top = g.sec.getBoundingClientRect().top + window.pageYOffset - 116;
      window.scrollTo({ top: top < 0 ? 0 : top, behavior: 'smooth' });
      setActiveAnchor(g.key);
    }

    function setActiveAnchor(key) {
      if (!active) return;
      active.querySelectorAll('.cfg-anchor').forEach(function (b) { b.classList.toggle('on', b.dataset.g === key); });
    }

    function spy() {
      if (!active || S.tab === 'llm') return;
      var groups = panes[S.tab].groups, best = null;
      groups.forEach(function (g) {
        if (g.sec.classList.contains('hidden')) return;
        var top = g.sec.getBoundingClientRect().top;
        if (top <= 130) best = g;
      });
      if (!best && groups.length) best = groups.filter(function (g) { return !g.sec.classList.contains('hidden'); })[0];
      if (best) setActiveAnchor(best.key);
    }

    /* ── 底部保存栏 ─────────────────────────────────────────── */
    var barState = null;

    function touch() {
      if (!barState) return;
      var d = dirty();
      barState.textContent = d ? '有未保存的改动' : '已保存';
      barState.className = 'state ' + (d ? 'dirty' : 'ok');
      if (saveBtn) saveBtn.disabled = !d || S.busy;
      if (saveReBtn) saveReBtn.disabled = !d || S.busy || !S.roomId;
      if (reloadBtn) reloadBtn.disabled = !d || S.busy;
    }

    var saveBtn = null, saveReBtn = null, reloadBtn = null, hitN = null;

    /* ── 校验 ───────────────────────────────────────────────── */
    function validatePane(pane) {
      for (var i = 0; i < pane.rows.length; i++) {
        var r = pane.rows[i];
        if (r.item.t === 'list' || r.item.t === 'rules' || r.item.t === 'uidmap') {
          var raw = getPath(S.cfg, r.path);
          var arr = Array.isArray(raw) ? raw : [];
          for (var j = 0; j < arr.length; j++) {
            var it = r.item.inItem ? r.item.inItem(arr[j]) : arr[j];
            var msg = r.item.validate ? r.item.validate(it, j) : null;
            if (msg) return r.item.label + ' 第 ' + (j + 1) + ' 条：' + msg;
          }
        }
        if (r.item.t === 'list' && r.item.p === 'features.uid_configs') {
          var raw2 = getPath(S.cfg, r.path);
          (Array.isArray(raw2) ? raw2 : []).forEach(function (x, k) {
            if (jsonParse(jsonText(x && x.keyword_rules)) === null && s(x && x.keyword_rules) !== '') {
              return 'UID 独立配置 第 ' + (k + 1) + ' 条的 JSON 不合法';
            }
          });
        }
      }
      return null;
    }

    /* ── 数据 ───────────────────────────────────────────────── */
    function loadRooms() {
      S.phase = 'loading';
      render();
      return api.get('/api/rooms').then(function (res) {
        S.rooms = (res && res.rooms) || [];
        if (S.roomId && !S.rooms.some(function (r) { return String(r.room_id) === String(S.roomId); })) S.roomId = '';
        if (!S.roomId && S.rooms.length) S.roomId = String(S.rooms[0].room_id);
        if (!S.roomId) { S.phase = 'ready'; render(); return; }
        return loadCfg();
      }, function (e) {
        S.phase = 'error'; S.err = errText(e); render();
      });
    }

    function loadCfg() {
      if (!S.roomId) { S.phase = 'ready'; render(); return Promise.resolve(); }
      S.phase = 'loading'; render();
      return api.get('/api/rooms/' + encodeURIComponent(S.roomId) + '/config').then(function (cfg) {
        S.cfg = cfg && typeof cfg === 'object' ? cfg : {};
        S.cfgSnap = JSON.stringify(S.cfg);
        S.phase = 'ready';
        render();
      }, function (e) {
        S.phase = 'error'; S.err = errText(e); render();
      });
    }

    /* ── 保存 ───────────────────────────────────────────────── */
    function saveCfg() {
      if (!S.roomId) { ui.toast('请先选择房间', 'warn'); return Promise.resolve(false); }
      var miss = validatePane(panes.config);
      if (miss) { ui.toast(miss, 'err'); return Promise.resolve(false); }
      S.busy = true; touch();
      var payload = S.cfg;
      return api.post('/api/rooms/' + encodeURIComponent(S.roomId) + '/config', payload).then(function (res) {
        if (res && res.ok === false) throw new Error('后端拒绝了这次保存');
        S.cfgSnap = JSON.stringify(S.cfg);
        S.busy = false; touch();
        ui.toast('房间配置已保存', 'ok');
        return true;
      }, function (e) {
        S.busy = false; touch();
        ui.toast('保存失败：' + errText(e), 'err');
        return false;
      });
    }

    function saveAndRestart() {
      return ui.confirm({
        title: '保存并重启房间服务',
        body: '保存配置后会重启 #' + S.roomId + ' 的机器人进程。重启期间弹幕会短暂断开（约几秒），B 站登录态不受影响。',
        okText: '保存并重启'
      }).then(function (ok) {
        if (!ok) return;
        return saveCfg().then(function (done) {
          if (!done) return;
          S.busy = true; touch();
          return api.post('/api/rooms/' + encodeURIComponent(S.roomId) + '/restart').then(function () {
            S.busy = false; touch();
            ui.toast('已保存，房间服务正在重启', 'ok');
            if (ctx && ctx.shell && ctx.shell.refreshRooms) ctx.shell.refreshRooms();
          }, function (e) {
            S.busy = false; touch();
            ui.toast('配置已保存，但重启失败：' + errText(e), 'err');
          });
        });
      });
    }

    /** 保存「AI 回复」页：只提交 llm 段里改过的键。
     * 后端对 llm 是 existing["llm"].update(...) 浅合并，单键提交安全，不会误伤同段其它字段。
     * 坑：api_key 在界面上是掩码显示，用户没动过就绝不能回传，否则会把真 key 覆写成 sk-••••。 */
    function saveLlm() {
      if (!S.roomId) { ui.toast('请先选择房间', 'warn'); return Promise.resolve(false); }
      var cur = llmOf();
      var base = {};
      try { base = (JSON.parse(S.cfgSnap) || {}).llm || {}; } catch (e) { base = {}; }
      var patch = {};
      Object.keys(cur).forEach(function (k) {
        if (JSON.stringify(cur[k]) !== JSON.stringify(base[k])) patch[k] = cur[k];
      });
      if (cur.api_key === base.api_key) delete patch.api_key;
      if (!Object.keys(patch).length) { ui.toast('没有改动需要保存', 'warn'); return Promise.resolve(false); }
      S.busy = true; touch();
      return api.post('/api/rooms/' + encodeURIComponent(S.roomId) + '/config', { llm: patch }).then(function (res) {
        if (res && res.ok === false) throw new Error('后端拒绝了这次保存');
        S.cfgSnap = JSON.stringify(S.cfg);
        S.busy = false; touch();
        ui.toast('已保存到房间 ' + roomLabel() + ' 的配置，需重启该房间后生效', 'ok', 5200);
        return true;
      }, function (e) {
        S.busy = false; touch();
        ui.toast('保存失败：' + errText(e), 'err');
        return false;
      });
    }

    function roomLabel() {
      var r = S.rooms.filter(function (x) { return String(x.room_id) === String(S.roomId); })[0];
      return r ? (r.room_name || r.bot_name || ('#' + S.roomId)) : ('#' + S.roomId);
    }

    /** 重启本房间（用户要求：只提示 + 手动点，不自动重启） */
    function restartRoom() {
      if (!S.roomId) return;
      var label = roomLabel();
      return ui.confirm({
        title: '重启房间「' + label + '」',
        body: '重启会断开这个房间的机器人进程几秒再拉起，重启后新的人设/参数才生效。B 站登录态不受影响。',
        okText: '重启'
      }).then(function (ok) {
        if (!ok) return;
        S.busy = true; touch();
        api.post('/api/rooms/' + encodeURIComponent(S.roomId) + '/restart').then(function () {
          S.busy = false; touch();
          ui.toast('房间「' + label + '」正在重启，稍等几秒后新配置生效', 'ok', 4200);
          if (ctx && ctx.shell && ctx.shell.refreshRooms) ctx.shell.refreshRooms();
        }, function (e) {
          S.busy = false; touch();
          ui.toast('重启失败：' + errText(e), 'err');
        });
      });
    }

    /* ── 试一句 ─────────────────────────────────────────────── */
    function runTest() {
      var t = s(S.testText).trim();
      if (!t) { ui.toast('先输入一句测试内容', 'warn'); return; }
      if (!S.roomId) { ui.toast('请先选择房间', 'warn'); return; }
      S.testBusy = true; S.testReply = ''; render();
      /* 必须带 room_id（测机器人真正用的那份）+ overrides（界面上还没保存的编辑值），
         否则会出现「这里测着对、机器人答的还是旧的」。api_key 是掩码就不覆盖。 */
      var cur = llmOf();
      var ov = {};
      ['system_prompt', 'provider', 'base_url', 'model', 'temperature', 'top_p', 'max_tokens'].forEach(function (k) {
        if (cur[k] !== undefined && cur[k] !== '') ov[k] = cur[k];
      });
      api.post('/api/llm_test', { room_id: S.roomId, text: t, overrides: ov }).then(function (res) {
        S.testBusy = false;
        S.testReply = (res && (res.reply || res.text)) || ('后端没有返回回复内容：' + JSON.stringify(res || {}).slice(0, 200));
        render();
      }, function (e) {
        S.testBusy = false; S.testReply = '调用失败：' + errText(e); render();
      });
    }

    function exportLlm() {
      api.download('/api/llm_config/export', 'llm_config.json').then(function () {
        ui.toast('已导出 llm_config.json', 'ok');
      }, function (e) { ui.toast('导出失败：' + errText(e), 'err'); });
    }

    function importLlm() {
      var pick = h('input', { type: 'file', accept: '.json,application/json', style: { display: 'none' } });
      pick.addEventListener('change', function () {
        var f = pick.files && pick.files[0];
        if (!f) return;
        var rd = new FileReader();
        rd.onload = function () {
          var data;
          try { data = JSON.parse(String(rd.result)); } catch (e) { ui.toast('JSON 解析失败', 'err'); return; }
          api.post('/api/llm_config/import', data).then(function () {
            ui.toast('已写入全局默认值（仅影响以后新建的房间）', 'ok');
            return Promise.resolve();
          }, function (e) { ui.toast('导入失败：' + errText(e), 'err'); });
        };
        rd.readAsText(f);
      });
      document.body.appendChild(pick);
      pick.click();
      setTimeout(function () { if (pick.parentNode) pick.parentNode.removeChild(pick); }, 1000);
    }

    /* ── 渲染 ───────────────────────────────────────────────── */
    function tabBtn(key, label, badge) {
      return h('button', {
        class: 'cfg-tabs-b' + (S.tab === key ? ' on' : ''), type: 'button',
        onclick: function () { switchTab(key); }
      }, [h('span', { text: label }), badge ? h('b', { text: badge }) : null]);
    }

    function switchTab(key) {
      if (S.tab === key) return;
      S.tab = key;
      S.flashPath = '';
      /* 两个标签读同一份房间配置，所以不需要额外拉数据；房间没加载好时补一次 */
      if (!S.cfg && S.roomId) loadCfg();
      syncHash();
      render();
    }

    function syncHash() {
      try {
        var hash = '#/settings' + (S.roomId ? '?id=' + encodeURIComponent(S.roomId) + (S.tab === 'llm' ? '&tab=llm' : '') : (S.tab === 'llm' ? '?tab=llm' : ''));
        history.replaceState(null, '', hash);
        lastHash = hash;
      } catch (e) { /* 忽略 */ }
    }

    function headNode() {
      var tabs = h('div', { class: 'cfg-tabs' }, [
        tabBtn('config', '机器人配置'),
        tabBtn('llm', 'AI 回复')
      ]);
      var left = h('div', { class: 'cfg-head-l' }, [tabs]);
      var pick = null;
      if (S.rooms.length) {
        var sel = ui.select(S.rooms.map(function (r) {
          return { value: r.room_id, label: '#' + r.room_id + ' ' + (r.room_name || r.bot_name || '') };
        }), S.roomId, { onchange: function (e) { changeRoom(e.target.value); } });
        pick = h('label', { class: 'cfg-pick' }, [h('span', { text: '房间' }), sel]);
      }

      var inp = h('input', {
        type: 'search', value: S.q, placeholder: S.tab === 'llm' ? '搜索 AI 配置项：model / 温度 / 上下文…' : '搜索配置项：盲盒 / 冷却 / wake_word…',
        oninput: function (e) { S.q = e.target.value; if (panes[S.tab]) applyFilter(panes[S.tab], S.q); },
        onkeydown: function (e) {
          if (e.key === 'Enter') { e.preventDefault(); firstHit(); }
          if (e.key === 'Escape') { S.q = ''; e.target.value = ''; if (panes[S.tab]) applyFilter(panes[S.tab], ''); }
        }
      });
      hitN = h('span', { class: 'cfg-hitn' });
      var search = h('div', { class: 'cfg-search' }, [
        ui.svg('search', 14), inp,
        h('button', {
          class: 'clear', type: 'button', 'aria-label': '清空搜索', title: '清空',
          onclick: function () { S.q = ''; inp.value = ''; if (panes[S.tab]) applyFilter(panes[S.tab], ''); inp.focus(); }
        }, ui.svg('x', 13)),
        hitN
      ]);
      return h('div', { class: 'cfg-head' }, [left, pick, h('span', { class: 'grow' }), search]);
    }

    function firstHit() {
      var pane = panes[S.tab];
      if (!pane) return;
      var hit = pane.rows.filter(function (r) { return !r.el.classList.contains('hidden'); })[0];
      if (!hit) { ui.toast('没有匹配的配置项', 'warn'); return; }
      S.flashPath = hit.path;
      hit.el.classList.remove('flash');
      void hit.el.offsetWidth;
      hit.el.classList.add('flash');
      var g = pane.groups.filter(function (x) { return x.rows.indexOf(hit) >= 0; })[0];
      var top = hit.el.getBoundingClientRect().top + window.pageYOffset - 130;
      window.scrollTo({ top: top < 0 ? 0 : top, behavior: 'smooth' });
      if (g) setActiveAnchor(g.key);
    }

    function changeRoom(id) {
      if (id === S.roomId) return;
      var go2 = function () { S.roomId = id; syncHash(); loadCfg(); };
      if (isDirtyCfg()) {
        ui.confirm({ title: '还有未保存的改动', body: '切换到其它房间会丢掉这些改动，要放弃吗？', okText: '放弃并切换', danger: true })
          .then(function (ok) { if (ok) { S.cfg = null; go2(); } else render(); });
      } else go2();
    }

    function barNode() {
      barState = h('span', { class: 'state', text: '' });
      var isLlm = S.tab === 'llm';
      saveBtn = h('button', {
        class: 'btn primary', type: 'button', text: isLlm ? '保存 AI 配置' : '保存',
        onclick: function () { if (isLlm) saveLlm(); else saveCfg(); }
      });
      saveReBtn = isLlm ? null : h('button', {
        class: 'btn', type: 'button', text: '保存并重启',
        onclick: function () { saveAndRestart(); }
      });
      reloadBtn = h('button', {
        class: 'btn ghost', type: 'button', text: '放弃改动',
        onclick: function () {
          ui.confirm({ title: '放弃未保存的改动', body: '会重新从服务端读取配置。', okText: '放弃', danger: true }).then(function (ok) {
            if (!ok) return;
            loadCfg().then(touch);
          });
        }
      });
      var note = h('span', { class: 'state', text: isLlm ? '保存到房间配置；需重启该房间才生效' : '多数开关即时生效；监听地址/端口要重启' });
      return h('div', { class: 'cfg-bar' }, [barState, h('span', { class: 'sp' }), note, reloadBtn, saveReBtn, saveBtn]);
    }

    function errorNode(msg, retry) {
      return ui.empty('读取配置失败', msg, h('button', { class: 'btn primary', type: 'button', text: '重试', onclick: retry }));
    }

    function render() {
      if (!root) return;
      ui.clear(root);
      root.appendChild(headNode());

      if (S.tab === 'config') {
        if (S.phase === 'loading') { root.appendChild(ui.skeleton(6)); return; }
        if (S.phase === 'error') { root.appendChild(errorNode(S.err, loadCfg)); return; }
        if (!S.rooms.length) {
          root.appendChild(ui.empty('还没有任何房间', '配置是按房间存的，先去「房间机架」建一个房间。',
            h('button', { class: 'btn primary', type: 'button', text: '去房间机架', onclick: function () { if (ctx && ctx.go) ctx.go('rooms'); } })));
          return;
        }
        panes.config = buildPane(SCHEMA, S.cfg || {}, function (p) { return p; }, touch);
        var layout = h('div', { class: 'cfg-layout' }, [
          (function () {
            var side = anchorList(panes.config, jumpTo);
            side.appendChild(h('p', { class: 'cfg-sidetitle', text: '分组' }));
            side.appendChild(h('div', { class: 'cfg-sidefoot' }, [
              h('div', {}, [h('b', { text: String(panes.config.rows.length) }), ' 个配置项 · ', String(panes.config.groups.length), ' 个分组']),
              h('div', { text: '对着字段名核对：每行右侧灰字就是 config_to_dict 的键。' })
            ]));
            active = side;
            return side;
          })(),
          panes.config.node
        ]);
        root.appendChild(layout);
        root.appendChild(barNode());
        applyFilter(panes.config, S.q);
      } else {
        /* AI 回复：同样是这份房间配置，只是取 llm 段 */
        if (S.phase === 'loading') { root.appendChild(ui.skeleton(5)); return; }
        if (S.phase === 'error') { root.appendChild(errorNode(S.err, loadCfg)); return; }
        if (!S.rooms.length) {
          root.appendChild(ui.empty('还没有任何房间', 'AI 配置是按房间存在的，先去「房间机架」建一个房间。',
            h('button', { class: 'btn primary', type: 'button', text: '去房间机架', onclick: function () { if (ctx && ctx.go) ctx.go('rooms'); } })));
          return;
        }
        panes.llm = buildPane(LLM_GROUPS, S.cfg || {}, function (p) { return p; }, touch);
        var grid = h('div', { class: 'ai-grid' }, [
          h('div', {}, [panes.llm.node, aiGlobalCard()]),
          aiSide()
        ]);
        root.appendChild(h('div', { class: 'cfg-layout' }, [
          (function () {
            var side = anchorList(panes.llm, jumpTo);
            side.appendChild(h('p', { class: 'cfg-sidetitle', text: '分组' }));
            side.appendChild(h('div', { class: 'cfg-sidefoot' }, [
              h('div', {}, [h('b', { text: String(panes.llm.rows.length) }), ' 个配置项']),
              h('div', { text: '当前房间：' + roomLabel() }),
              h('div', { text: '改动保存后需重启该房间才生效。' })
            ]));
            active = side;
            return side;
          })(),
          grid
        ]));
        root.appendChild(barNode());
        applyFilter(panes.llm, S.q);
      }
      touch();
    }

    function aiSide() {
      var cfg = llmOf();
      var keyLen = s(cfg.api_key).length;
      var testBtn = h('button', {
        class: 'btn primary', type: 'button', text: S.testBusy ? '测试中…' : '试一句',
        disabled: S.testBusy, onclick: runTest
      });
      var tInp = h('input', {
        class: 'inp', type: 'text', placeholder: '今晚吃什么', value: S.testText,
        oninput: function (e) { S.testText = e.target.value; },
        onkeydown: function (e) { if (e.key === 'Enter') runTest(); }
      });
      var out = h('div', { class: 'try-out' + (S.testReply && S.testReply.indexOf('失败') === 0 ? ' err' : '') });
      if (S.testBusy) out.textContent = '正在请求模型…';
      else if (S.testReply) out.textContent = S.testReply;
      else out.appendChild(h('span', { class: 'ask', text: '用当前房间已保存的配置试；界面上还没保存的改动也会一起带过去（overrides），所以可以先试再存。' }));

      var trig = h('div', { class: 'cfg-trigger' }, [
        h('span', { text: '当前触发方式：' }),
        h('code', { text: '#' + (s(cfg.wake_word) || 'ayabot') + ' 内容' }),
        cfg.enabled ? ui.badge('AI 已启用', 'ok') : ui.badge('AI 已关闭', 'warn')
      ]);

      return h('aside', { class: 'ai-side' }, [
        h('div', { class: 'card' }, [
          h('header', {}, [ui.svg('play', 15), h('h3', { text: '试一句' }), h('span', { class: 'sp' }),
            ui.badge('房间 #' + S.roomId, 'acc')]),
          h('div', { class: 'pad' }, [
            h('div', { class: 'cfg-inline' }, [tInp, testBtn]),
            out,
            h('p', { class: 'cfg-hint', text: '测的是房间「' + roomLabel() + '」这份配置（带上未保存的编辑值），不是全局默认值。' })
          ])
        ]),
        h('div', { class: 'card' }, [
          h('header', {}, [ui.svg('refresh', 15), h('h3', { text: '生效方式' })]),
          h('div', { class: 'pad' }, [
            h('p', { class: 'cfg-note', text: '保存只改配置文件，不会自动重启。新的人设/参数要等这个房间的机器人重启后才生效 —— 重启会断开几秒。' }),
            h('div', { class: 'btnrow' }, [
              h('button', {
                class: 'btn', type: 'button', text: '重启此房间 #' + S.roomId,
                disabled: S.busy || !S.roomId, onclick: restartRoom
              })
            ])
          ])
        ]),
        h('div', { class: 'card' }, [
          h('header', {}, [ui.svg('key', 15), h('h3', { text: '当前生效值' })]),
          h('div', { class: 'pad' }, [
            h('dl', { class: 'cfg-kv' }, [
              h('dt', { text: 'provider' }), h('dd', { text: s(cfg.provider) || '—' }),
              h('dt', { text: 'model' }), h('dd', { text: s(cfg.model) || '—' }),
              h('dt', { text: 'base_url' }), h('dd', { text: s(cfg.base_url) || '—' }),
              h('dt', { text: 'api_key' }), h('dd', { text: keyLen ? (s(cfg.api_key).slice(0, 5) + '••••' + s(cfg.api_key).slice(-4) + '（' + keyLen + ' 位）') : '未设置' }),
              h('dt', { text: '上下文' }), h('dd', { text: (cfg.context && cfg.context.enabled ? '开' : '关') + ' · ' + s(cfg.context && cfg.context.mode) + ' · 保留 ' + s(cfg.context && cfg.context.max_messages) + ' 条' }),
              h('dt', { text: '来源文件' }), h('dd', { text: 'rooms/' + S.roomId + '/config.yaml' })
            ]),
            trig
          ])
        ])
      ]);
    }

    /** 全局 llm 配置：只当「新建房间时的初始默认值」，不参与当前生效的人设 */
    function aiGlobalCard() {
      return h('div', { class: 'card cfg-secondary' }, [
        h('header', {}, [ui.svg('down', 15), h('h3', { text: '全局默认值（新建房间时复制）' }),
          h('span', { class: 'sp' }),
          ui.badge('不影响已有房间', 'warn')]),
        h('div', { class: 'pad' }, [
          h('p', { class: 'cfg-note', text: '这些值只用于「新建房间」时生成房间配置（app/main.py --room init 从根 config.yaml 复制）。改这里不会影响任何已经在跑的房间 —— 要改某个房间的说话方式，用上面的选择器切到那个房间再改。' }),
          h('div', { class: 'btnrow' }, [
            h('button', { class: 'btn', type: 'button', text: '导出全局默认值', onclick: exportLlm }),
            h('button', { class: 'btn', type: 'button', text: '导入全局默认值', onclick: importLlm })
          ])
        ])
      ]);
    }

    /* ── 未保存离开提示 ─────────────────────────────────────── */
    var bypass = false, pendingTarget = '';
    function askLeave(msg) {
      return ui.confirm({ title: '还有未保存的改动', body: msg, okText: '放弃改动并离开', danger: true });
    }
    function onClickCapture(e) {
      if (bypass || !dirty()) return;
      var t = e.target;
      if (!t || !t.closest) return;
      var nav = t.closest('.navlink, .cmdk-item, a[href^="#"]');
      if (!nav || nav.dataset.cfgIgnore) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      askLeave('离开这一页会丢掉未保存的配置。').then(function (ok) {
        if (!ok) return;
        bypass = true;
        try { nav.click(); } finally { setTimeout(function () { bypass = false; }, 60); }
      });
    }
    function onHashChange() {
      var cur = location.hash;
      if (cur === lastHash) return;
      if (bypass || !dirty()) { lastHash = cur; return; }
      var want = cur;
      location.hash = lastHash;
      pendingTarget = want;
      askLeave('离开这一页会丢掉未保存的配置。').then(function (ok) {
        if (!ok) { pendingTarget = ''; return; }
        bypass = true; lastHash = want;
        location.hash = want;
        setTimeout(function () { bypass = false; }, 60);
      });
    }
    function onBeforeUnload(e) {
      if (!dirty()) return;
      e.preventDefault();
      e.returnValue = '有未保存的配置改动';
      return e.returnValue;
    }

    var raf = 0;
    function onScroll() {
      if (raf) return;
      raf = requestAnimationFrame(function () { raf = 0; spy(); });
    }

    return {
      html: '<div class="cfg-page"></div>',
      mount: function (mountNode) {
        root = mountNode.querySelector('.cfg-page') || mountNode;
        document.addEventListener('click', onClickCapture, true);
        window.addEventListener('hashchange', onHashChange);
        window.addEventListener('beforeunload', onBeforeUnload);
        window.addEventListener('scroll', onScroll, { passive: true });
        loadRooms();  // 两个标签共用同一份房间配置（含 llm 段）
        return function unmount() {
          document.removeEventListener('click', onClickCapture, true);
          window.removeEventListener('hashchange', onHashChange);
          window.removeEventListener('beforeunload', onBeforeUnload);
          window.removeEventListener('scroll', onScroll);
          if (raf) cancelAnimationFrame(raf);
        };
      }
    };
  }

  AYA.registerPage({
    key: 'settings',
    label: '机器人配置',
    group: '配置',
    icon: 'sliders',
    order: 41,
    view: view
  });
})();
