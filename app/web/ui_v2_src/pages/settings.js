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

  /** 多模板列表的字段规格（内联编辑器与共享 listEditor 共用一套）
   *  ph 让各类感谢的占位符提示各自不同，避免全都写着"欢迎 …"。 */
  function tplFields(ph) {
    return [
      { key: 'text', label: '模板内容', type: 'textarea', width: 'full', placeholder: ph || '欢迎 {uname} 来到直播间~' },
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
      key: 'base', label: '基础', domain: 'sys', icon: 'rooms', desc: '机器人身份与直播间标识。改完要重启房间服务才生效。',
      items: [
        { p: 'bot_name', label: '机器人名称', ph: 'ayabot', hint: '弹幕与日志里显示的名字' },
        { p: 'room_display_id', t: 'number', label: '直播间短号', hint: '直播间地址栏里的数字短号' },
        { p: 'anchor_uid', t: 'number', label: '主播 UID', hint: 'B 站用户 ID，用于识别主播本人发言' }
      ]
    },
    {
      key: 'limit', label: '限流与冷却', domain: 'sys', icon: 'clock', desc: '发太快会被 B 站风控，这里决定节奏。',
      sections: [
        {
          key: 'send', label: '发送节奏', open: false,
          items: [
            { p: 'rate_limit.send_interval_seconds', t: 'number', label: '发送间隔（秒）', step: '0.1', hint: '两条消息之间的最小间隔，1.2 左右比较稳' },
            { p: 'rate_limit.reply_delay_seconds', t: 'number', label: '回复延迟（秒）', step: '0.1', hint: '收到弹幕后等多久再回，稍等显得像真人' },
            { p: 'rate_limit.retry_count', t: 'number', label: '失败重试次数' },
            { p: 'rate_limit.max_queue_size', t: 'number', label: '发送队列上限', hint: '队列超过这个长度会丢弃最早的待发消息' }
          ]
        },
        {
          key: 'cd', label: '同一用户冷却', open: false,
          items: [
            { p: 'cooldown.welcome_user_seconds', t: 'number', label: '同一用户欢迎冷却（秒）', hint: '0 = 不限制' },
            { p: 'cooldown.thanks_user_seconds', t: 'number', label: '同一用户感谢冷却（秒）', hint: '0 = 不限制，礼物多时建议 30 以上' }
          ]
        }
      ]
    },
    {
      key: 'greet', label: '欢迎与感谢', icon: 'chat', domain: 'greet', full: true,
      desc: '进房、送礼、点赞、转发、关注、上舰的自动回复。{uname} 是用户名，{gift_name} 是礼物名。',
      /* 24 项拆成 3 个小节，默认全部收起：进页面先看到清单，而不是七屏文本框。
         单条模板已并入列表（config._merge_single_into_list），所以这里
         每类只剩一个表格，不再有「单条 + 多模板」两份重复。 */
      sections: [
        {
          key: 'in', label: '进房与连接', open: false,
          items: [
            { p: 'features.welcome_enabled', t: 'switch', label: '进房欢迎' },
            { p: 'features.connected_message_enabled', t: 'switch', label: '开播连接提示', hint: '机器人连上直播间时发一条' },
            { p: 'features.connected_message', t: 'textarea', label: '连接提示文案' }
          ]
        },
        {
          key: 'gift', label: '礼物与大航海', open: false,
          items: [
        { p: 'features.thanks_enabled', t: 'switch', label: '礼物感谢' },
        {
          p: 'features.thanks_templates_list', t: 'list', label: '礼物感谢文案', wide: true,
          sub: '多条按时段随机挑一条；可用 {uname} {gift_name} {gift_num}',
          defaultText: '感谢 {uname} 送出的 {gift_name} x{gift_num}',
          empty: '还没有文案，点下面加一条。',
          fields: tplFields('感谢 {uname} 送出的 {gift_name} x{gift_num}'), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
          validate: tplValidate, le: { fields: tplFields('感谢 {uname} 送出的 {gift_name} x{gift_num}') }
        },
        { p: 'features.guard_thanks_enabled', t: 'switch', label: '大航海感谢', hint: '开通/续费舰长、提督、总督时感谢' },
        {
          p: 'features.guard_thanks_templates_list', t: 'guardlist', label: '大航海感谢文案', wide: true,
          hint: '每个等级可配多条，按时段随机挑一条',
          defaults: {
            captain: '感谢 {uname} 开通舰长 x{months}',
            commander: '感谢 {uname} 开通提督 x{months}',
            governor: '感谢 {uname} 开通总督 x{months}'
          }
        }
          ]
        },
        {
          key: 'react', label: '点赞 / 转发 / 关注', open: false,
          items: [
        { p: 'features.like_thanks_enabled', t: 'switch', label: '点赞感谢' },
        {
          p: 'features.like_thanks_templates_list', t: 'list', label: '点赞感谢文案', wide: true,
          sub: '多条按时段随机挑一条',
          defaultText: '感谢 {uname} 的点赞~',
          empty: '还没有文案，点下面加一条。',
          fields: tplFields('感谢 {uname} 的点赞~'), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
          validate: tplValidate, le: { fields: tplFields('感谢 {uname} 的点赞~') }
        },
        { p: 'features.share_thanks_enabled', t: 'switch', label: '转发感谢' },
        {
          p: 'features.share_thanks_templates_list', t: 'list', label: '转发感谢文案', wide: true,
          sub: '多条按时段随机挑一条',
          defaultText: '感谢分享直播间~',
          empty: '还没有文案，点下面加一条。',
          fields: tplFields('感谢分享直播间~'), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
          validate: tplValidate, le: { fields: tplFields('感谢分享直播间~') }
        },
        { p: 'features.follow_thanks_enabled', t: 'switch', label: '关注感谢' },
        {
          p: 'features.follow_thanks_templates_list', t: 'list', label: '关注感谢文案', wide: true,
          sub: '多条按时段随机挑一条',
          defaultText: '感谢 {uname} 的关注~',
          empty: '还没有文案，点下面加一条。',
          fields: tplFields('感谢 {uname} 的关注~'), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
          validate: tplValidate, le: { fields: tplFields('感谢 {uname} 的关注~') }
        },
        { p: 'features.use_chinese_numbers', t: 'switch', label: '数字转中文（局部）', hint: '盲盒等回复里的数字转成中文，绕开数字风控' },
        { p: 'features.use_chinese_numbers_global', t: 'switch', label: '数字转中文（全局）', hint: '所有回复都转，覆盖上面的局部开关' }
          ]
        }
      ]
    },
    {
      key: 'adv', label: '进阶欢迎', domain: 'greet', icon: 'gift', full: true, desc: '多模板、按时段随机、大航海与荣耀等级专属欢迎。',
      sections: [
        {
          key: 'guard', label: '大航海专属欢迎', open: false,
          items: [
            { p: 'features.guard_welcome_enabled', t: 'switch', label: '大航海进房欢迎', hint: '舰长/提督/总督进房时的专属欢迎，优先级高于普通欢迎' },
            {
              p: 'features.guard_welcome_templates_list', t: 'guardlist', label: '大航海欢迎文案', wide: true,
              hint: '每个等级可配多条，按时段随机挑一条',
              defaults: {
                captain: '欢迎舰长 {uname} 登船~',
                commander: '欢迎提督 {uname} 登船~',
                governor: '欢迎总督 {uname} 登船~'
              }
            }
          ]
        },
        {
          key: 'multi', label: '进房欢迎多模板', open: false,
          items: [
            {
              p: 'features.welcome_templates_list', t: 'list', label: '进房欢迎文案', wide: true,
              sub: '每条可设生效时段，机器人每次随机选一条当前时段生效的；不配则用下面的默认',
              defaultText: '欢迎 {uname} 来到直播间~',
              empty: '还没有文案，点下面加一条。',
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
            }
          ]
        },
        {
          key: 'honor', label: '荣耀等级欢迎', open: false,
          items: [
            { p: 'features.honor_welcome_enabled', t: 'switch', label: '荣耀等级欢迎', hint: '粉丝勋章等级达标的用户进房时专属欢迎' },
            { p: 'features.honor_welcome_min_level', t: 'number', label: '荣耀等级门槛', hint: '粉丝勋章等级 ≥ 此值时触发' },
            {
              p: 'features.honor_welcome_templates_list', t: 'list', label: '荣耀欢迎文案', wide: true,
              sub: '多条按时段随机',
              defaultText: '欢迎荣耀{uname}进入直播间~', empty: '还没有文案，点下面加一条。',
              fields: tplFields(), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
              validate: tplValidate, le: { fields: tplFields() }
            }
          ]
        }
      ]
    },
    {
      key: 'periodic', label: '定时消息', domain: 'greet', icon: 'clock', desc: '每隔一段时间自动发一条，用来提醒关注/引导互动。',
      sections: [
        {
          key: 'sw', label: '开关与节奏', open: false,
          items: [
            { p: 'features.periodic_message_enabled', t: 'switch', label: '定时消息' },
            { p: 'features.periodic_message_interval_seconds', t: 'number', label: '间隔（秒）', hint: '600 = 10 分钟' }
          ]
        },
        {
          key: 'tpl', label: '消息内容', open: false,
          items: [
            {
              p: 'features.periodic_messages_list', t: 'list', label: '定时消息文案', wide: true,
              sub: '多条按时段随机挑一条',
              defaultText: '点个关注不迷路~',
              empty: '还没有文案，点下面加一条。',
              fields: tplFields(), blank: tplBlank, inItem: tplIn, outItem: tplOut, itemTitle: tplTitle,
              validate: tplValidate, le: { fields: tplFields() }
            }
          ]
        }
      ]
    },
    {
      key: 'blindbox', label: '盲盒', domain: 'inter', icon: 'gift', desc: '盲盒统计与玻璃心模式（亏损时隐藏真实收益）。{count} 个数、{cost} 花费、{profit} 收益。',
      sections: [
        {
          key: 'main', label: '统计与玻璃心', open: false,
          items: [
            { p: 'features.blindbox_enabled', t: 'switch', label: '盲盒统计' },
            { p: 'features.blindbox_glassheart_enabled', t: 'switch', label: '玻璃心模式', hint: '开出的盲盒亏损时，用下面这句话搪塞过去' },
            { p: 'features.blindbox_glassheart_reply', label: '玻璃心回复', ph: '服务器繁忙，请稍后重试' }
          ]
        },
        {
          key: 'merge', label: '连发合并', open: false,
          items: [
            {
              p: 'features.blindbox_merge_enabled', t: 'switch', label: '合并连开的盲盒',
              hint: '连开 N 个盲盒时不再逐条感谢，停手后只发一条「文案 + 这波总盈亏」。既避免刷屏，也降低触发频率风控的概率'
            },
            {
              p: 'features.blindbox_merge_window_seconds', t: 'number', label: '静默多久后结算（秒）', min: 1,
              hint: '连送期间会一直顺延，停手满这么多秒才发。建议 6~10 秒'
            },
            {
              p: 'features.blindbox_merge_template', t: 'textarea', label: '合并文案',
              ph: '感谢 {uname} 送出的 {gift_name} x{gift_num}，{count} 连开，合计 {profit}电池',
              hint: '可用 {uname} {gift_name} {gift_num}（总件数）{count}（连开次数）{cost} 总花费 {actual} 总开出 {profit} 净盈亏'
            }
          ]
        },
        {
          key: 'reply', label: '回复文案', open: false,
          items: [
            { p: 'features.blindbox_no_gift', label: '无送礼记录时的回复' },
            { p: 'features.blindbox_no_blindbox', label: '有送礼但无盲盒时的回复' },
            { p: 'features.blindbox_result_today', t: 'textarea', label: '今日战报模板', ph: '今日盲盒共{count}个，花费{cost}，收益{profit}' },
            { p: 'features.blindbox_result_monthly', t: 'textarea', label: '本月战报模板', ph: '本月盲盒共{count}个，花费{cost}，收益{profit}' }
          ]
        }
      ]
    },
    {
      key: 'pk', label: 'PK 与其它事件', domain: 'sys', icon: 'shield', desc: 'PK 开始/结束播报，以及未开播时是否继续运行。',
      sections: [
        {
          key: 'pk', label: 'PK 播报', open: false,
          items: [
            { p: 'features.pk_report_enabled', t: 'switch', label: 'PK 开始播报' },
            { p: 'features.pk_report_template', t: 'textarea', label: 'PK 开始模板', ph: 'PK开始！对手{opponent}，{fans}粉，{guards}，{audience}观众，贡献{score}' },
            { p: 'features.pk_end_report_enabled', t: 'switch', label: 'PK 结束播报', hint: '默认关闭：胜负判定易受 B 站接口波动影响' },
            { p: 'features.pk_end_template', t: 'textarea', label: 'PK 结束模板', ph: '{result} 我方分数{score}' }
          ]
        },
        {
          key: 'misc', label: '其它', open: false,
          items: [
            { p: 'features.run_when_not_live', t: 'switch', label: '未开播也保持运行', hint: '未开播也连着弹幕服务器（测试用，开启后不会自动断连）' }
          ]
        }
      ]
    },
    {
      key: 'data', label: '弹幕与数据', domain: 'data', icon: 'terminal', desc: '记录了多久、留多少，影响弹幕页与排行榜能看到的历史。',
      sections: [
        {
          key: 'dm', label: '弹幕记录', open: false,
          items: [
            { p: 'features.danmaku_log_enabled', t: 'switch', label: '弹幕记录', hint: '关掉后不再记新弹幕；已有弹幕不会因此被删除（下面的天数与条数上限都不再生效）' },
            {
              p: 'features.danmaku_log_max_entries', t: 'number', label: '最多保存条数', min: 0, ph: '0（不限制）',
              hint: '0 = 不限制（默认，只受磁盘空间约束）。填了正数才按条数封顶：每记一条就删掉最旧的。和下面的「保留天数」是两个独立维度，任一为 0 则该维度不限制'
            },
            {
              p: 'features.danmaku_retention_days', t: 'number', label: '弹幕保留天数', min: 0, max: 3650,
              hint: '0 = 永久保留（默认 15 天）。注意：上面的「弹幕记录」开关关掉时，本项不生效，已有弹幕不会被删除'
            }
          ]
        },
        {
          key: 'ret', label: '礼物数据', open: false,
          items: [
            {
              p: 'features.gift_retention_days', t: 'number', label: '礼物数据保留天数', min: 0, max: 3650,
              hint: '0 = 永久保存（默认 733 天，约 2 年）。清理在机器人启动时执行，超过天数的礼物与上舰记录会被删除'
            }
          ]
        }
      ]
    },
    {
      key: 'kw', label: '关键词回复', domain: 'inter', icon: 'chat', desc: '命中关键词就自动回复，不走 AI。规则可增删改，支持限定 UID 与包含/精确匹配。',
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
      key: 'filter', label: '过滤与名单', domain: 'inter', icon: 'shield', desc: '黑名单、屏蔽词，以及给单个用户开小灶。',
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
      key: 'fortune', label: '自定义签文', domain: 'inter', icon: 'bookmark', desc: '#抽签 命令的签文内容。每个等级可填多条，抽签时随机选一条，留空用默认。',
      items: [
        { p: 'custom_fortunes', t: 'fortune', label: '签文', wide: true }
      ]
    },
    {
      key: 'runtime', label: '运行参数', domain: 'sys', icon: 'sliders', desc: '轮询节奏、日志、WebUI 绑定地址，以及指令前缀相关的开关。',
      sections: [
        {
          key: 'core', label: '运行与日志', open: false,
          items: [
            { p: 'runtime.poll_interval_seconds', t: 'number', label: '轮询间隔（秒）' },
            { p: 'runtime.timezone', label: '时区', ph: 'Asia/Shanghai', hint: '影响定时消息与签文的时段判断' },
            { p: 'runtime.log_level', t: 'select', label: '日志级别', options: OPTS.logLevel },
            {
              p: 'features.danmaku_max_chars', t: 'number', label: '单条字数上限', min: 0,
              hint: '0 = 不截断（默认），长度交给 B站 自己判断。填数字才截断，且会在标点处断开、不会把字切一半。除非确定被拒收，否则留 0'
            }
          ]
        },
        {
          key: 'cmd', label: '指令触发方式', open: false,
          items: [
            { p: 'features.allow_bare_commands', t: 'switch', label: '允许不带 # 的指令', hint: '不加 # 也能触发 #签到 之类的指令' },
            { p: 'features.llm_bare_trigger', t: 'switch', label: 'AI 免 # 前缀唤醒', hint: '弹幕开头就是唤醒词即触发 AI' },
            { p: 'features.llm_keyword_trigger', t: 'switch', label: '包含唤醒词即触发 AI', hint: '需要先打开上面的「AI 免 # 前缀唤醒」' }
          ]
        },
        {
          key: 'web', label: 'WebUI 绑定', open: false,
          items: [
            { p: 'web_ui.host', label: 'WebUI 监听地址', ph: '0.0.0.0', hint: '改了要重启服务才生效' },
            { p: 'web_ui.port', t: 'number', label: 'WebUI 端口' },
            { p: 'web_ui.api_domain', label: 'API 域名', ph: 'https://example.com', hint: '给外部调用用的地址，留空则用本机地址' }
          ]
        }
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
      { p: 'llm.system_prompt', t: 'textarea', label: '人设（system_prompt）', rows: 4,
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

  /* 四个域：把 12 个分组按「他现在想干什么」重新归类，
     左栏点域 = 只显示这个域的组，不必滚过全部 78 项。 */
  var DOMAINS = [
    { key: 'all', label: '全部', icon: 'dots' },
    { key: 'greet', label: '迎宾', icon: 'chat', desc: '谁进来了、送了礼、点了赞，机器人说什么' },
    { key: 'inter', label: '互动', icon: 'gift', desc: '关键词、屏蔽、签文、盲盒这类按事件触发的回复' },
    { key: 'data', label: '数据', icon: 'terminal', desc: '弹幕与礼物记录留多久、留多少' },
    { key: 'sys', label: '系统', icon: 'sliders', desc: '身份、限流、运行参数、PK 播报' }
  ];

  /* 分节折叠状态：sessionStorage 记住，刷新后还保持上次展开的样子。
     键名带版本号 v2：2026-12-09 把所有小节改成默认收起，
     不换键的话老用户浏览器里缓存的"全展开"会盖掉新默认值。 */
  var SEC_STORE_KEY = 'ayabot.v2.cfgSections.v2';
  var _secCache = null;
  function _secLoad() {
    if (_secCache) return _secCache;
    try { _secCache = JSON.parse(sessionStorage.getItem(SEC_STORE_KEY) || '{}') || {}; }
    catch (e) { _secCache = {}; }
    return _secCache;
  }
  function secOpen(groupKey, secKey, dflt) {
    var m = _secLoad()[groupKey];
    if (!m || !(secKey in m)) return dflt;
    return !!m[secKey];
  }
  function secSet(groupKey, secKey, open) {
    var m = _secLoad();
    if (!m[groupKey]) m[groupKey] = {};
    m[groupKey][secKey] = !!open;
    try { sessionStorage.setItem(SEC_STORE_KEY, JSON.stringify(m)); } catch (e) { /* 隐私模式忽略 */ }
  }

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
      hitN: 0, flashPath: '',
      domain: 'all',        // 当前域：all | greet | inter | data | sys
      devView: false        // 开发者视图：显示每行的 config_to_dict 键名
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

    /* ── 列表字段：表格行 + 单条编辑弹窗 ────────────────────────
     * 以前一条一个卡片、每条都撑开输入框：14 条要翻好几屏，还看不出实际
     * 发出去是什么样。改成表格 —— 一行一条，左原文右效果，点行才编辑。 */
    var SAMPLE_VARS = {
      uname: '小明', uid: '123456', gift_name: '小心心', gift_num: '3',
      months: '1', guard_type: '舰长', guard_name: '舰长', level: '3',
      price: '198', value: '198000', count: '12', cost: '360', profit: '+20',
      opponent: '对家', fans: '1234', guards: '5', audience: '88',
      score: '100', result: '胜利'
    };
    /* 把 {占位符} 换成示例值，让人一眼看到实际会发出去的句子 */
    function sampleRender(text) {
      return s(text).replace(/\{([a-zA-Z_]+)\}/g, function (m, k) {
        var v = SAMPLE_VARS[k.toLowerCase()];
        return v === undefined ? m : v;
      });
    }

    function inlineList(o) {
      var items = o.items;
      var wrap = h('div', { class: 'trow-wrap' });
      var cnt = h('span', { class: 'cnt' });

      var hasText = o.fields.some(function (f) { return f.key === 'text'; });
      var timeField = null;
      o.fields.forEach(function (f) { if (f.type === 'time-range') timeField = f; });
      /* 只有真含占位符时才开「效果」列，否则原文与效果完全一样，白占地方 */
      var showSay = hasText && items.some(function (it) { return s(it.text).indexOf('{') >= 0; });
      var mainKey = hasText ? 'text' : (o.fields[0] && o.fields[0].key);

      function commit() { o.onCommit(items); redraw(); }

      function cellText(f, it) {
        var v = it[f.key === undefined ? mainKey : f.key];
        if (f.type === 'time-range') {
          var t = it[f.key] || {};
          var a = hour(t.time_start, 0), b = hour(t.time_end, 23);
          return (a === 0 && b === 23) ? '全天' : (a + ' — ' + b + ' 点');
        }
        if (Array.isArray(v)) return v.length ? v.join(' / ') : '—';
        return s(v) || '—';
      }

      /* 次信息：不属于主列/时段的其它字段，压成一行小字挂主列下方 */
      function extrasOf(it) {
        return o.fields.filter(function (f) {
          return f.key !== mainKey && f !== timeField && f.key !== 'text' && f.key !== 'uid';
        }).map(function (f) {
          var v = cellText(f, it);
          return v === '—' ? null : f.label + ' ' + v;
        }).filter(Boolean);
      }

      function openEdit(idx) {
        var draft = clone(items[idx]);
        var body = h('div', { class: 'trow-edit' });
        o.fields.forEach(function (f) {
          var isLong = f.width === 'full' || f.type === 'textarea' || f.type === 'json';
          var cell = h('div', { class: 'trow-edit-f' + (isLong ? ' full' : '') });
          cell.appendChild(h('span', { class: 'lst-lab', text: f.label }));
          cell.appendChild(ctl(f, draft[f.key], function (v) { draft[f.key] = v; }));
          body.appendChild(cell);
        });
        ui.dialog({
          title: '编辑第 ' + (idx + 1) + ' 条' + (o.title ? ' · ' + o.title : ''),
          body: body, wide: true,
          actions: [{ text: '取消', value: false }, { text: '保存', value: true, primary: true }]
        }).then(function (ok) {
          if (!ok) return;
          var msg = o.validate ? o.validate(draft, idx) : null;
          if (msg) { ui.toast(msg, 'err'); return; }
          items[idx] = draft;
          commit();
        });
      }

      function redraw() {
        ui.clear(wrap);
        cnt.textContent = items.length + ' 条';
        /* 内置默认文案：编号 00，单独一行常驻在最上面。
           它不占用户条目的编号（01 起），也不写进配置——
           这样「内置兜底」和「我配的文案」一眼分得清，不会互相覆盖。 */
        var showDefault = !!o.defaultText && !o.hideDefaultRow;

        if (!items.length && !showDefault) {
          wrap.appendChild(h('p', { class: 'lst-empty', text: o.empty || '还没有条目，点下面按钮加一条。' }));
          return;
        }

        var cols = ['40px', 'minmax(0,1fr)'];
        var heads = ['#', hasText ? '模板原文' : ((o.fields[0] && o.fields[0].label) || '内容')];
        if (showSay || showDefault) { cols.push('minmax(0,1fr)'); heads.push('实际发送效果'); }
        if (timeField) { cols.push('104px'); heads.push('生效时段'); }
        cols.push('64px'); heads.push('');

        var tbl = h('div', { class: 'trow-tbl' });
        tbl.style.setProperty('--tcols', cols.join(' '));
        tbl.appendChild(h('div', { class: 'trow-hd' }, heads.map(function (t) {
          return h('span', { text: t });
        })));

        /* ── 00 默认行（只读）── */
        if (showDefault) {
          var dRow = h('div', { class: 'trow trow-default' });
          dRow.appendChild(h('span', { class: 'idx', text: '00' }));
          dRow.appendChild(h('div', { class: 'main' }, [
            h('span', { class: 'txt', text: o.defaultText }),
            h('em', { class: 'extra', text: '内置默认 · 你自己配了文案后就不再使用' })
          ]));
          if (showSay || showDefault) {
            dRow.appendChild(h('span', { class: 'say', text: sampleRender(o.defaultText) }));
          }
          if (timeField) dRow.appendChild(h('span', { class: 'tm', text: '全天' }));
          dRow.appendChild(h('span', { class: 'acts' }));
          tbl.appendChild(dRow);
        }

        items.forEach(function (it, i) {
          var row = h('div', { class: 'trow' });
          row.appendChild(h('span', { class: 'idx', text: ('0' + (i + 1)).slice(-2) }));

          var extra = extrasOf(it);
          row.appendChild(h('div', { class: 'main' }, [
            h('span', { class: 'txt', text: cellText({ key: mainKey }, it) }),
            extra.length ? h('em', { class: 'extra', text: extra.join(' · ') }) : null
          ]));

          if (showSay) {
            row.appendChild(h('span', { class: 'say', text: sampleRender(it.text) || '—' }));
          }
          if (timeField) {
            row.appendChild(h('span', { class: 'tm', text: cellText(timeField, it) }));
          }

          row.appendChild(h('span', { class: 'acts' }, [
            h('button', {
              class: 'icon-btn', type: 'button', title: '编辑这条', 'aria-label': '编辑这条',
              onclick: function () { openEdit(i); }
            }, ui.svg('sliders', 14)),
            h('button', {
              class: 'icon-btn del', type: 'button', title: '删除这条', 'aria-label': '删除这条',
              onclick: function () { items.splice(i, 1); commit(); }
            }, ui.svg('x', 14))
          ]));

          tbl.appendChild(row);
        });

        wrap.appendChild(tbl);
      }
      redraw();

      var actsKids = [];
      actsKids.push(h('button', {
        class: 'btn sm ghost', type: 'button',
        onclick: function () { items.push(o.blank()); commit(); openEdit(items.length - 1); }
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
              commit();
            });
          }
        }, [ui.svg('bookmark', 13), h('span', { text: ' 批量编辑' })]));
      }
      actsKids.push(cnt);
      return h('div', {}, [wrap, h('div', { class: 'lst-actions' }, actsKids)]);
    }

    /* ── 各类型字段 ─────────────────────────────────────────── */
    function listField(item, obj, path, onDirty) {
      var raw = getPath(obj, path);
      var items = (Array.isArray(raw) ? raw : []).map(function (r) { return item.inItem(r); });
      return inlineList({
        items: items, fields: item.fields, blank: item.blank, title: item.label, sub: item.sub,
        empty: item.empty, itemTitle: item.itemTitle, validate: item.validate,
        defaultText: item.defaultText,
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
        /* 等级名 + 键名。键名归「开发者视图」管，平时不占地方。 */
        var head = h('h4', {}, [
          h('span', { text: lv.label }),
          h('em', { class: 'cfg-path', text: path + '.' + lv.key })
        ]);
        sub.appendChild(head);
        var items = (Array.isArray(raw[lv.key]) ? raw[lv.key] : []).map(tplIn);
        sub.appendChild(inlineList({
          items: items, fields: tplFields(), blank: tplBlank, title: lv.label + (item.label || '欢迎模板'),
          sub: item.sub || '按时段随机挑一条', empty: lv.label + '还没有多模板。', itemTitle: tplTitle, validate: tplValidate,
          /* 每个等级各自的 00 默认行 */
          defaultText: (item.defaults || {})[lv.key],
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
      /* 只有「结构复杂、横着才看得清」的控件才占满整行。
         textarea 曾经也被强制 span2，结果中文短文案被拉成一米长的输入框，
         一屏只放得下 4 项 —— 正是这次要治的「从头看到尾」。 */
      var fullRow = item.wide === true || item.t === 'list' || item.t === 'rules' ||
        item.t === 'guardlist' || item.t === 'guardmap' || item.t === 'uidmap' || item.t === 'fortune';
      var el = h('div', { class: 'cfg-row' + (isSwitch ? ' is-sw' : fullRow ? ' span2' : '') });
      el.dataset.path = path;

      var labelNode = h('span', { class: 'cfg-label' });
      var pathNode = h('code', { class: 'cfg-path' });
      /* hint 收进标签旁的 ? 图标：直接铺在控件下方每条要多吃 20px，
         24 条一组的页面就是这么被撑长的。悬停/聚焦才显示。 */
      var hintIcon = null;
      if (item.hint) {
        hintIcon = h('span', {
          class: 'cfg-q', tabindex: '0', role: 'note', 'aria-label': item.hint, title: item.hint
        }, [h('span', { class: 'mark', text: '?' }), h('span', { class: 'tip', text: item.hint })]);
        hintIcon._tipText = item.hint;
      }
      /* 键名默认不显示：78 行每行挂一条 features.xxx 是开发者视角泄漏进界面。
         需要核对字段名时开「开发者视图」，或者悬停该行。 */
      var head = h('div', { class: 'cfg-row-hd' }, [labelNode, hintIcon, pathNode]);

      var body;
      if (isSwitch) {
        var swl = h('div', { class: 'cfg-swl' }, [head]);
        /* hint 统一由下面那段公共代码渲染并登记（要参与搜索高亮），这里不能再来一遍，
           否则开关行的提示会重复出现两行。 */
        el.appendChild(h('div', { class: 'cfg-sw' }, [
          h('span', { class: 'cfg-lamp' + (val ? ' on' : ''), 'aria-hidden': 'true' }),
          swl,
          ui.switch(!!val, function (on) {
            setPath(obj, path, on); onDirty();
            var lamp = el.querySelector('.cfg-lamp');
            if (lamp) lamp.classList.toggle('on', !!on);
          })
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
        /* hint 已经在标签旁以 ? 图标呈现，不再在控件下方铺一行 */
      }

      var rec = { el: el, item: item, path: path, texts: [] };
      rec.texts.push(txt(labelNode, item.label || path));
      rec.texts.push(txt(pathNode, path));
      /* hint 的文字进了 tooltip，搜索高亮要作用在 .tip 上 */
      if (hintIcon) rec.texts.push(txt(hintIcon.querySelector('.tip'), item.hint));
      rec.hay = [item.label || '', path, item.hint || '', item.sub || '', pane.label || ''].join(' ').toLowerCase();
      return rec;
    }

    /* ── 面板（一组字段 + 搜索过滤）──────────────────────────── */
    /* 组可以带 sections（如「欢迎与感谢」的分节），带 sections 的组
       按小节折叠渲染；不带的就跟以前一样平铺。
       关键：开关和它的文案输入框必须落在同一列，否则两列排下去
       开关在左、文案在右，眼睛得左右来回跳。 */
    /* 单列排布：一项一格，不再把相邻项合并 —— 合并出来的「开关 + 文案」
       在单列里本来就该上下相邻，多包一层反而打乱横线。 */
    function splitItems(items) {
      return items.map(function (it) { return [it]; });
    }

    function isFullRow(it) {
      return it.wide === true || it.t === 'list' || it.t === 'rules' ||
        it.t === 'guardlist' || it.t === 'guardmap' || it.t === 'uidmap' || it.t === 'fortune';
    }

    /* 按 cell 渲染一格（可能是 1 个或 2 个 item）。
       span2 只在「本身是全宽控件」或「表单项 + 它的多个兄弟」时用；
       普通一项（含开关、单条文案）就占半列，两列并排，密度才上得来。 */
    function renderCell(cell, obj, pathOf, onDirty, grec, sections, pane, grid) {
      var needFull = cell.some(function (it) { return isFullRow(it); });
      var wrap = h('div', { class: 'cfg-cell' + (needFull ? ' span2' : '') });
      cell.forEach(function (item) {
        var p = pathOf(item.p);
        var rec = row(item, obj, p, onDirty, grec);
        if (sections) {
          rec.secKey = sections.key;
          rec.secRec = sections.rec;
          sections.rec.rows.push(rec);
          rec.hay += ' ' + sections.label.toLowerCase();
        }
        grec.rows.push(rec);
        pane.rows.push(rec);
        wrap.appendChild(rec.el);
      });
      grid.appendChild(wrap);
    }

    /* 粗略行高估算：一个列表编辑器比六个开关还高，只数字段会让配平彻底跑偏 */
    function estRowH(it) {
      if (it.t === 'list' || it.t === 'rules' || it.t === 'guardlist' ||
          it.t === 'guardmap' || it.t === 'uidmap' || it.t === 'fortune') return 150;
      if (it.t === 'switch') return 44;
      if (it.t === 'textarea') return 96;
      return 56;
    }

    function buildPane(groups, obj, pathOf, onDirty) {
      var pane = { groups: [], rows: [], texts: [], q: '' };
      /* 布局 = 若干「段」。每段要么是两栏（两条独立的 flex 列并排堆），
         要么是一张整行卡片（文案类分组，表格长文案需要整行宽度）。
         不用单层 grid 自动流：行高由同行最高的卡片决定，普通卡片和
         整行卡片混排时会在中间留出大片空白（实测空过 290px）。 */
      var main = h('div', {});
      var loadA = 0, loadB = 0;
      var HEAD_H = 96;
      var rowA = null, rowB = null;   /* 当前两栏段 */

      function ensureRow() {
        if (rowA) return;
        rowA = h('div', { class: 'cfg-col' });
        rowB = h('div', { class: 'cfg-col' });
        main.appendChild(h('div', { class: 'cfg-flow' }, [rowA, rowB]));
        loadA = 0; loadB = 0;
      }
      function closeRow() { rowA = null; rowB = null; }

      groups.forEach(function (g) {
        var grec = { key: g.key, label: g.label, rows: [], items: g.items,
                     domain: g.domain || 'sys', secs: [] };

        /* 把组切成若干「块」，每块可单独落栏；巨无霸组因此能被拆到两栏 */
        var blocks = [];
        if (g.sections && g.sections.length) {
          g.sections.forEach(function (sd) {
            var open = secOpen(g.key, sd.key, sd.open !== false);
            var wrap = h('div', { class: 'cfg-sec' + (open ? '' : ' shut') });
            var headBtn = h('button', {
              class: 'cfg-sec-hd', type: 'button', 'aria-expanded': open ? 'true' : 'false'
            }, [
              h('span', { class: 'caret' }, ui.svg('right', 13)),
              h('span', { class: 'txt', text: sd.label }),
              h('em', { class: 'cnt', text: String(sd.items.length) })
            ]);
            headBtn.addEventListener('click', function () {
              var shut = !wrap.classList.contains('shut');
              wrap.classList.toggle('shut', shut);
              headBtn.setAttribute('aria-expanded', shut ? 'false' : 'true');
              secSet(g.key, sd.key, !shut);
            });
            var grid = h('div', { class: 'cfg-cols' });
            var secRec = { key: sd.key, group: g.key, dfltOpen: sd.open !== false,
                           rows: [], el: wrap, btn: headBtn,
                           count: headBtn.querySelector('.cnt') };
            splitItems(sd.items).forEach(function (cell) {
              renderCell(cell, obj, pathOf, onDirty, grec,
                { key: sd.key, rec: secRec, label: sd.label }, pane, grid);
            });
            wrap.appendChild(headBtn);
            wrap.appendChild(grid);
            grec.sections = grec.sections || [];
            grec.sections.push(secRec);
            blocks.push({
              node: wrap,
              weight: sd.items.reduce(function (n, it) { return n + estRowH(it); }, 0) + 48
            });
          });
        } else {
          var cols = h('div', { class: 'cfg-cols' });
          splitItems(g.items).forEach(function (cell) {
            renderCell(cell, obj, pathOf, onDirty, grec, null, pane, cols);
          });
          blocks.push({
            node: cols,
            weight: (g.items || []).reduce(function (n, it) { return n + estRowH(it); }, 0)
          });
        }

        /* 整组落栏，不跨栏拆开 —— 同一组的字段必须待在一起，
           否则「迎宾」被劈成两半，读起来反而断。配平只按整组重量来做。 */
        var totalH = blocks.reduce(function (n, b) { return n + b.weight; }, 0) + HEAD_H;
        var sec = h('section', { class: 'cfg-group', id: 'cfg-g-' + g.key });
        sec.dataset.group = g.key;
        sec.appendChild(h('header', {}, [
          ui.svg(g.icon, 15),
          h('h3', { text: g.label }),
          h('span', { class: 'gtag', text: g.key })
        ]));
        if (g.desc) sec.appendChild(h('p', { class: 'gdesc', text: g.desc }));
        var body = h('div', { class: 'cfg-body' });
        blocks.forEach(function (b) { body.appendChild(b.node); });
        sec.appendChild(body);
        /* full = 整行卡片（文案类分组）：先结束当前两栏段，单独占一段 */
        if (g.full) {
          closeRow();
          sec.classList.add('cfg-group-full');
          main.appendChild(sec);
        } else {
          ensureRow();
          if (loadA <= loadB) { rowA.appendChild(sec); loadA += totalH; }
          else { rowB.appendChild(sec); loadB += totalH; }
        }
        grec.sec = sec;
        grec.secs = [sec];

        pane.groups.push(grec);
      });
      pane.node = main;
      return pane;
    }

    function anchorList(pane, onJump) {
      var nav = h('nav', { class: 'cfg-side' });

      /* 域切换：进页面第一件事是「我要改哪一类」，不是「滚到第几屏」 */
      var dom = h('div', { class: 'cfg-domains', role: 'tablist' });
      DOMAINS.forEach(function (d) {
        dom.appendChild(h('button', {
          class: 'cfg-domain' + (S.domain === d.key ? ' on' : ''), type: 'button',
          dataset: { d: d.key }, role: 'tab',
          'aria-selected': S.domain === d.key ? 'true' : 'false',
          title: d.desc || '',
          onclick: function () { setDomain(d.key); }
        }, [ui.svg(d.icon, 13), h('span', { text: d.label })]));
      });
      nav.appendChild(dom);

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
        /* 域过滤：不在当前域的组整个隐藏（"全部" 域不过滤）。
           一组可能被拆到两栏，所有卡片都要同步隐藏。 */
        var inDomain = !S.domain || S.domain === 'all' || g.domain === S.domain;
        var hideAll = !vis.length || !inDomain;
        (g.secs || [g.sec]).forEach(function (n) { if (n) n.classList.toggle('hidden', hideAll); });
        if (g.anchor) {
          g.anchor.classList.toggle('hidden', hideAll);
          if (g.count) g.count.textContent = ql ? (vis.length + '/' + g.rows.length) : String(g.rows.length);
        }
        /* 小节：把没命中的行藏起来，命中就自动展开（搜索不该被折叠挡住） */
        (g.sections || []).forEach(function (s) {
          var sv = s.rows.filter(function (r) { return !r.el.classList.contains('hidden'); });
          if (ql && !sv.length) { s.el.classList.add('hidden'); }
          else {
            s.el.classList.remove('hidden');
            /* 有搜索命中就展开；否则回到用户自己设的折叠状态 */
            var shut = ql ? false : !secOpen(g.key, s.key, s.dfltOpen);
            s.el.classList.toggle('shut', shut);
            var hd = s.el.querySelector('.cfg-sec-hd');
            if (hd) hd.setAttribute('aria-expanded', shut ? 'false' : 'true');
          }
          if (s.count) s.count.textContent = ql ? (sv.length + '/' + s.rows.length) : String(s.rows.length);
        });
      });
      S.hitN = hits;
      if (hitN) hitN.textContent = ql ? ('命中 ' + hits + ' 项') : '';
      S.flashPath = '';
    }

    /* 切换域：只显示该域的分组，并回到顶部 */
    function setDomain(key) {
      if (S.domain === key) return;
      S.domain = key;
      if (panes[S.tab]) applyFilter(panes[S.tab], S.q);
      setActiveDomain(key);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function setActiveDomain(key) {
      if (!active) return;
      active.querySelectorAll('.cfg-domain').forEach(function (b) {
        b.classList.toggle('on', b.dataset.d === key);
      });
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
      /* 开发者视图：把每行右侧的 config_to_dict 键名挂出来。平时不显示。 */
      var devBtn = h('button', {
        class: 'cfg-dev' + (S.devView ? ' on' : ''), type: 'button',
        title: '显示每个字段对应的配置键名', 'aria-pressed': S.devView ? 'true' : 'false',
        onclick: function () {
          S.devView = !S.devView;
          document.body.classList.toggle('cfg-dev', S.devView);
          devBtn.classList.toggle('on', S.devView);
          devBtn.setAttribute('aria-pressed', S.devView ? 'true' : 'false');
        }
      }, [h('span', { text: '键名' })]);
      return h('div', { class: 'cfg-head' }, [left, pick, h('span', { class: 'grow' }), search, devBtn]);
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
