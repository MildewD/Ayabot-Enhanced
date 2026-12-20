"""Ayabot WebUI v2 页面（构建产物，请勿手改）。

由 scripts/build_ui_v2.py 从 app/web/ui_v2_src/ 生成。
改页面请改源码目录，然后重新运行构建脚本。

为什么单独一个模块：server.py 已经一万多行，新版页面独立成文件，
旧版 / 路由的那份内嵌 HTML 保持原样不动。
"""

from __future__ import annotations

UI_V2_HTML: str = r"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ayabot-Enhanced 控制台</title>
<link rel="icon" href="/icon-192.png" sizes="any">
<style>
/* ══ styles.css ══ */
/* Ayabot WebUI v2 · 设计系统
 * 归属：lead。页面负责人请写 styles/<自己的>.css，不要改这个文件。
 * 方向：暗色机架控制台 —— 深底、单一高亮色（青）、状态灯语义、数字等宽对齐。
 * 所有颜色必须走变量；明暗两套在 :root / [data-theme="light"]。
 */

:root {
  --bg: #0B1116;
  --bg-2: #0E161C;
  --panel: #131C23;
  --panel-2: #182430;
  --panel-3: #1D2A34;
  --line: #22303C;
  --line-soft: #1A252E;
  --ink: #E6EDF3;
  --ink-2: #B9C6D1;
  --dim: #8FA0AD;
  --dim-2: #6E7C88;
  --acc: #5EEAD4;
  --acc-ink: #06121A;
  --acc-soft: rgba(94, 234, 212, .12);
  --acc-line: #1E4C46;
  --blue: #3B82F6;
  --ok: #3FD68C;
  --ok-soft: rgba(63, 214, 140, .12);
  --warn: #F5B942;
  --warn-soft: rgba(245, 185, 66, .13);
  --bad: #F2675F;
  --bad-soft: rgba(242, 103, 95, .13);
  --shadow: 0 1px 0 rgba(255, 255, 255, .02), 0 8px 24px -12px rgba(0, 0, 0, .7);
  --r-sm: 6px; --r: 9px; --r-lg: 12px;
  --sans: "PingFang SC", "Microsoft YaHei", "Segoe UI", system-ui, sans-serif;
  --mono: "JetBrains Mono", "Cascadia Mono", Consolas, ui-monospace, monospace;
  --rail-w: 216px;
}

[data-theme="light"] {
  --bg: #F4F6F8;
  --bg-2: #FFFFFF;
  --panel: #FFFFFF;
  --panel-2: #F1F4F7;
  --panel-3: #E7ECF1;
  --line: #DCE3E9;
  --line-soft: #EAEFF3;
  --ink: #131A20;
  --ink-2: #3A4753;
  --dim: #63717E;
  --dim-2: #93A0AC;
  --acc: #0E9488;
  --acc-ink: #FFFFFF;
  --acc-soft: rgba(14, 148, 136, .10);
  --acc-line: #9FD8D1;
  --blue: #2563EB;
  --ok: #12905F;
  --ok-soft: rgba(18, 144, 95, .10);
  --warn: #A96A05;
  --warn-soft: rgba(169, 106, 5, .10);
  --bad: #C63A32;
  --bad-soft: rgba(198, 58, 50, .09);
  --shadow: 0 1px 0 rgba(16, 24, 40, .03), 0 10px 24px -16px rgba(16, 24, 40, .35);
}

* { box-sizing: border-box; }
html, body { height: 100%; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font: 400 13px/1.55 var(--sans);
  -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility;
}
a { color: inherit; }
button, input, select, textarea { font: inherit; color: inherit; }
.num { font-family: var(--mono); font-variant-numeric: tabular-nums; letter-spacing: -.01em; }
.ta-r { text-align: right; } .ta-c { text-align: center; }
.muted { color: var(--dim); }
.dim2 { color: var(--dim-2); }
.nowrap { white-space: nowrap; }
.mono { font-family: var(--mono); }
.hidden { display: none !important; }

::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: var(--panel-3); border-radius: 8px; border: 2px solid transparent; background-clip: content-box; }
::-webkit-scrollbar-thumb:hover { background: #2C3D4A; background-clip: content-box; }
::-webkit-scrollbar-track { background: transparent; }

:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; border-radius: 4px; }

/* ══ 外壳 ══════════════════════════════════════════════════════ */
.app { display: grid; grid-template-columns: var(--rail-w) 1fr; min-height: 100vh; }

.rail {
  background: var(--bg-2); border-right: 1px solid var(--line);
  display: flex; flex-direction: column; position: sticky; top: 0; height: 100vh; overflow: hidden;
}
.brand { display: flex; align-items: center; gap: 10px; padding: 16px 14px 14px; }
.brand .mark {
  width: 28px; height: 28px; border-radius: 8px; flex: none; display: grid; place-items: center;
  background: var(--acc); color: var(--acc-ink);
  font-weight: 800; font-size: 13px; letter-spacing: -.03em;
}
.brand b { font-size: 14px; letter-spacing: .01em; display: block; }
.brand span { font-size: 11px; color: var(--dim); }
.rail .scroll { flex: 1; overflow-y: auto; padding: 0 10px 12px; }
.navgroup { padding-top: 12px; }
.navgroup > p {
  margin: 0; padding: 0 8px 6px; font-size: 11px;
  color: var(--dim);
}
.navlink {
  display: flex; align-items: center; gap: 9px; padding: 7px 9px; border-radius: var(--r);
  color: var(--dim); text-decoration: none; cursor: pointer; border: 0; background: transparent;
  width: 100%; text-align: left; font-size: 12.5px; transition: background .12s, color .12s;
}
.navlink:hover { background: var(--panel); color: var(--ink-2); }
.navlink.on { background: var(--acc-soft); color: var(--ink); font-weight: 600; box-shadow: inset 2px 0 0 var(--acc); }
.navlink svg { flex: none; opacity: .9; }
.navlink em { margin-left: auto; font-style: normal; font-size: 11px; color: var(--dim-2); }
.railfoot { border-top: 1px solid var(--line); padding: 10px 14px 12px; font-size: 11px; color: var(--dim-2); line-height: 1.7; }
.railfoot b { color: var(--dim); font-weight: 500; }

.main { display: flex; flex-direction: column; min-width: 0; }
.top {
  display: flex; align-items: center; gap: 12px; padding: 11px 20px;
  border-bottom: 1px solid var(--line); background: var(--bg-2);
  position: sticky; top: 0; z-index: 30;
}
.top h1 { font-size: 14px; font-weight: 600; margin: 0; letter-spacing: .01em; }
.top .crumbs { display: flex; align-items: center; gap: 6px; color: var(--dim-2); font-size: 12px; }
.top .spacer { flex: 1; }
.cmdk {
  display: flex; align-items: center; gap: 8px; background: var(--panel); border: 1px solid var(--line);
  border-radius: var(--r); padding: 6px 10px; color: var(--dim); font-size: 12px; cursor: pointer;
  min-width: 220px;
}
.cmdk:hover { border-color: var(--acc-line); color: var(--ink-2); }
.cmdk kbd {
  margin-left: auto; border: 1px solid var(--line); border-radius: 4px; padding: 0 5px;
  font-size: 10px; font-family: var(--mono); color: var(--dim);
}
.chip {
  display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--line);
  border-radius: var(--r); padding: 5px 10px; font-size: 11.5px; color: var(--dim);
  background: var(--panel); cursor: default;
}
.chip.live { color: var(--ok); border-color: var(--acc-line); background: var(--ok-soft); }
.chip.warn { color: var(--warn); border-color: #5A4416; background: var(--warn-soft); }
.chip.bad { color: var(--bad); border-color: #5A2B28; background: var(--bad-soft); }
.chip.click { cursor: pointer; }
.chip.click:hover { border-color: var(--acc-line); color: var(--ink-2); }

.view { padding: 18px 20px 40px; min-width: 0; }

/* ══ 通用块 ════════════════════════════════════════════════════ */
.grid { display: grid; gap: 14px; }
.g-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.g-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.g-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.g-main { grid-template-columns: minmax(0, 1fr) 312px; align-items: start; }
@media (max-width: 1180px) { .g-main { grid-template-columns: minmax(0, 1fr); } .g-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 780px) { .g-2, .g-3, .g-4 { grid-template-columns: minmax(0, 1fr); } }

.card { background: var(--panel); border: 1px solid var(--line); border-radius: var(--r-lg); box-shadow: var(--shadow); overflow: hidden; }
.card > header { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border-bottom: 1px solid var(--line); }
.card > header h2, .card > header h3 { margin: 0; font-size: 12.5px; font-weight: 600; letter-spacing: .02em; }
.card > header .sp { margin-left: auto; display: flex; align-items: center; gap: 7px; }
.card .pad { padding: 14px; }
.card .pad-t { padding: 12px 14px 0; }
.card .pad-b { padding: 0 14px 14px; }
.card .divider { height: 1px; background: var(--line); }

.stat { background: var(--panel); border: 1px solid var(--line); border-radius: var(--r-lg); padding: 13px 14px; }
.stat > span { font-size: 11.5px; color: var(--dim); letter-spacing: .04em; }
.stat > b { display: block; font-size: 22px; margin-top: 6px; font-weight: 600; }
.stat > i { font-style: normal; font-size: 11.5px; color: var(--dim); }
.stat > i.up { color: var(--ok); } .stat > i.down { color: var(--bad); }

/* ══ 按钮 ══════════════════════════════════════════════════════ */
.btn {
  display: inline-flex; align-items: center; gap: 6px; justify-content: center;
  border: 1px solid var(--line); background: var(--panel-2); color: var(--ink-2);
  border-radius: var(--r); padding: 6px 11px; font-size: 12px; cursor: pointer;
  transition: background .12s, border-color .12s, color .12s, transform .06s; white-space: nowrap;
}
.btn:hover { border-color: var(--acc-line); color: var(--ink); }
.btn:active { transform: translateY(1px); }
.btn:disabled { opacity: .45; cursor: not-allowed; transform: none; }
.btn.primary { background: var(--acc); border-color: var(--acc); color: var(--acc-ink); font-weight: 600; }
.btn.primary:hover { filter: brightness(1.06); color: var(--acc-ink); }
.btn.ghost { background: transparent; }
.btn.danger { color: var(--bad); border-color: #4A2724; background: transparent; }
.btn.danger:hover { background: var(--bad-soft); color: var(--bad); }
.btn.sm { padding: 4px 9px; font-size: 11.5px; }
.btn.lg { padding: 8px 15px; font-size: 13px; }
.btn.wide { width: 100%; }
.icon-btn {
  display: inline-grid; place-items: center; width: 28px; height: 28px; border-radius: 8px;
  border: 1px solid transparent; background: transparent; color: var(--dim); cursor: pointer;
}
.icon-btn:hover { background: var(--panel-2); color: var(--ink); border-color: var(--line); }
.btnrow { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }

.seg { display: inline-flex; border: 1px solid var(--line); border-radius: var(--r); overflow: hidden; background: var(--panel-2); }
.seg button { border: 0; background: transparent; color: var(--dim); padding: 5px 11px; font-size: 11.5px; cursor: pointer; }
.seg button + button { border-left: 1px solid var(--line); }
.seg button.on { background: var(--acc); color: var(--acc-ink); font-weight: 600; }

/* ══ 表单 ══════════════════════════════════════════════════════ */
.inp, select.inp, textarea.inp {
  width: 100%; background: var(--bg-2); border: 1px solid var(--line); border-radius: var(--r);
  padding: 7px 10px; font-size: 12.5px; color: var(--ink); transition: border-color .12s, box-shadow .12s;
}
.inp:hover { border-color: var(--panel-3); }
.inp:focus { outline: none; border-color: var(--acc); box-shadow: 0 0 0 3px var(--acc-soft); }
.inp::placeholder { color: var(--dim-2); }
textarea.inp { min-height: 76px; resize: vertical; line-height: 1.6; }
select.inp { cursor: pointer; }
.field { display: block; margin-bottom: 12px; }
.field .flabel { display: block; font-size: 11.5px; color: var(--dim); margin-bottom: 5px; }
.field .fhint { display: block; font-size: 11px; color: var(--dim-2); margin-top: 5px; }
.frow { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px; }
.frow-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 14px; }
@media (max-width: 720px) { .frow, .frow-3 { grid-template-columns: minmax(0, 1fr); } }

.switch { display: inline-flex; align-items: center; gap: 9px; cursor: pointer; font-size: 12.5px; user-select: none; }
.switch input { position: absolute; opacity: 0; pointer-events: none; }
.switch .sw { width: 30px; height: 17px; border-radius: 10px; background: var(--panel-3); position: relative; flex: none; transition: background .15s; }
.switch .sw::after {
  content: ""; position: absolute; top: 2px; left: 2px; width: 13px; height: 13px; border-radius: 50%;
  background: var(--dim); transition: left .15s, background .15s;
}
.switch input:checked + .sw { background: var(--acc-line); }
.switch input:checked + .sw::after { left: 15px; background: var(--acc); }
.switch input:focus-visible + .sw { outline: 2px solid var(--acc); outline-offset: 2px; }
.switch.on-row { width: 100%; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid var(--line-soft); }
.switch.on-row:last-child { border-bottom: 0; }

.checkline { display: flex; align-items: flex-start; gap: 9px; font-size: 12.5px; color: var(--ink-2); cursor: pointer; padding: 6px 0; }
.checkline input { margin: 2px 0 0; accent-color: var(--acc); }

/* ══ 表格 ══════════════════════════════════════════════════════ */
.tblwrap { overflow-x: auto; }
.tbl { width: 100%; border-collapse: collapse; }
.tbl th {
  font-size: 11px; color: var(--dim);
  text-align: left; font-weight: 500; padding: 9px 12px; border-bottom: 1px solid var(--line);
  position: sticky; top: 0; background: var(--panel); z-index: 1; white-space: nowrap;
}
.tbl th.sortable { cursor: pointer; user-select: none; }
.tbl th.sortable:hover { color: var(--dim); }
.tbl td { padding: 10px 12px; border-bottom: 1px solid var(--line-soft); font-size: 12.5px; vertical-align: middle; }
.tbl tbody tr:last-child td { border-bottom: 0; }
.tbl tbody tr:hover td { background: var(--panel-2); }
.tbl tbody tr.sel td { background: var(--acc-soft); }
.tbl.clickable tbody tr { cursor: pointer; }

.badge {
  display: inline-flex; align-items: center; gap: 5px; font-size: 11px; border-radius: 20px;
  padding: 2px 8px; border: 1px solid var(--line); color: var(--dim); background: var(--panel-2);
}
.badge.ok { color: var(--ok); border-color: var(--acc-line); background: var(--ok-soft); }
.badge.warn { color: var(--warn); border-color: #5A4416; background: var(--warn-soft); }
.badge.bad { color: var(--bad); border-color: #5A2B28; background: var(--bad-soft); }
.badge.acc { color: var(--acc); border-color: var(--acc-line); background: var(--acc-soft); }
.state { display: inline-flex; align-items: center; gap: 6px; font-size: 11.5px; }
.state::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.state.live { color: var(--ok); } .state.off { color: var(--dim-2); } .state.warn { color: var(--warn); } .state.bad { color: var(--bad); }
.state.idle::before { background: transparent; box-shadow: inset 0 0 0 1.5px currentColor; }

/* ══ 进度 / 迷你图 ═════════════════════════════════════════════ */
.meter { height: 5px; border-radius: 3px; background: var(--panel-3); overflow: hidden; min-width: 60px; }
.meter > i { display: block; height: 100%; border-radius: 3px; background: var(--acc); }
.bars { display: flex; flex-direction: column; gap: 7px; }
.bar-row { display: grid; grid-template-columns: minmax(72px, 132px) 1fr auto; align-items: center; gap: 10px; font-size: 12px; }
.bar-l { color: var(--dim); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bar-t { height: 6px; background: var(--panel-3); border-radius: 3px; overflow: hidden; }
.bar-t > i { display: block; height: 100%; background: var(--acc); border-radius: 3px; }
.bar-v { color: var(--ink-2); font-size: 11.5px; }
.bars.compact .bar-row { grid-template-columns: minmax(56px, 96px) 1fr auto; gap: 8px; font-size: 11.5px; }
/* 逐小时分布 */
.spark { display: flex; align-items: flex-end; gap: 2px; height: 46px; }
.spark > i { flex: 1; background: var(--panel-3); border-radius: 2px 2px 0 0; min-height: 2px; }
.spark > i.hot { background: var(--acc); }

/* ══ 空态 / 加载 ═══════════════════════════════════════════════ */
.empty { display: flex; flex-direction: column; align-items: center; gap: 7px; padding: 40px 20px; text-align: center; }
.empty-ic { width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center; background: var(--panel-2); color: var(--dim-2); }
.empty-t { margin: 0; font-size: 13px; color: var(--ink-2); }
.empty-h { margin: 0; font-size: 12px; color: var(--dim); max-width: 380px; }
.spinner-wrap { display: flex; align-items: center; justify-content: center; gap: 9px; padding: 34px; color: var(--dim); font-size: 12.5px; }
.spinner {
  width: 15px; height: 15px; border-radius: 50%; border: 2px solid var(--panel-3);
  border-top-color: var(--acc); animation: spin .8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
.skel { padding: 12px; }
.skel-row { height: 32px; border-radius: var(--r); margin-bottom: 8px; background: linear-gradient(90deg, var(--panel-2), var(--panel-3), var(--panel-2)); background-size: 200% 100%; animation: sk 1.3s ease infinite; }
@keyframes sk { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

/* ══ 弹层：遮罩 / 对话框 / 抽屉 / toast / 命令面板 ═══════════════ */
.ovl { position: fixed; inset: 0; background: rgba(4, 9, 13, .58); display: grid; place-items: center; z-index: 200; padding: 20px; }
.ovl.right { justify-items: end; padding: 0; }
.dlg {
  background: var(--panel); border: 1px solid var(--line); border-radius: var(--r-lg);
  width: min(520px, 100%); max-height: 88vh; display: flex; flex-direction: column; box-shadow: 0 30px 70px -30px #000;
}
.dlg.wide { width: min(860px, 100%); }
.dlg > header { display: flex; align-items: center; gap: 10px; padding: 13px 15px; border-bottom: 1px solid var(--line); }
.dlg > header h3 { margin: 0; font-size: 13.5px; font-weight: 600; }
.dlg > header .icon-btn { margin-left: auto; }
.dlgbody { padding: 15px; overflow-y: auto; }
.dlgtext p { margin: 0 0 6px; font-size: 13px; }
.dlgtext .hint { color: var(--dim-2); font-size: 11.5px; }
.dlgfoot { display: flex; justify-content: flex-end; gap: 8px; padding: 12px 15px; border-top: 1px solid var(--line); }

.drw {
  width: min(620px, 100%); height: 100%; background: var(--panel); border-left: 1px solid var(--line);
  display: flex; flex-direction: column; box-shadow: -20px 0 60px -30px #000; animation: slidein .16s ease-out;
}
@keyframes slidein { from { transform: translateX(18px); opacity: .6; } to { transform: none; opacity: 1; } }
.drw > header { display: flex; align-items: center; gap: 10px; padding: 13px 16px; border-bottom: 1px solid var(--line); }
.drw > header h3 { margin: 0; font-size: 13.5px; font-weight: 600; }
.drw > header .sub { margin: 3px 0 0; font-size: 11.5px; color: var(--dim-2); font-family: var(--mono); }
.drw > header .icon-btn { margin-left: auto; }
.drwbody { flex: 1; overflow-y: auto; padding: 16px; }
.drwfoot { display: flex; justify-content: flex-end; gap: 8px; padding: 12px 16px; border-top: 1px solid var(--line); background: var(--bg-2); }

.toasts { position: fixed; right: 18px; bottom: 18px; display: flex; flex-direction: column; gap: 8px; z-index: 400; }
.toast {
  display: flex; align-items: center; gap: 9px; background: var(--panel); border: 1px solid var(--line);
  border-left: 3px solid var(--ok); border-radius: var(--r); padding: 10px 13px; font-size: 12.5px;
  box-shadow: 0 18px 40px -20px #000; animation: toastin .18s ease-out; max-width: 380px;
}
.toast.warn { border-left-color: var(--warn); }
.toast.err { border-left-color: var(--bad); }
.toast.ok svg { color: var(--ok); } .toast.warn svg { color: var(--warn); } .toast.err svg { color: var(--bad); }
.toast.out { opacity: 0; transform: translateY(6px); transition: opacity .24s, transform .24s; }
@keyframes toastin { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

.cmdk-ovl { position: fixed; inset: 0; background: rgba(4, 9, 13, .55); z-index: 300; display: flex; justify-content: center; padding-top: 12vh; }
.cmdk-panel {
  width: min(620px, 92vw); height: fit-content; max-height: 68vh; background: var(--panel);
  border: 1px solid var(--line); border-radius: var(--r-lg); box-shadow: 0 30px 70px -30px #000;
  display: flex; flex-direction: column; overflow: hidden;
}
.cmdk-panel input { border: 0; background: transparent; padding: 14px 16px; font-size: 14px; outline: none; border-bottom: 1px solid var(--line); }
.cmdk-list { overflow-y: auto; padding: 6px; }
.cmdk-item { display: flex; align-items: center; gap: 10px; padding: 9px 11px; border-radius: var(--r); cursor: pointer; font-size: 12.5px; }
.cmdk-item .meta { margin-left: auto; font-size: 11px; color: var(--dim-2); }
.cmdk-item.sel, .cmdk-item:hover { background: var(--acc-soft); }
.cmdk-item.on .dotmark { color: var(--acc); }
.cmdk-empty { padding: 26px; text-align: center; color: var(--dim-2); font-size: 12.5px; }

/* ══ 共享组件：列表编辑器（替代旧版 9 个同构弹窗）═══════════════ */
.le-wrap { display: flex; flex-direction: column; gap: 12px; }
.le-list { display: flex; flex-direction: column; gap: 10px; max-height: 52vh; overflow-y: auto; padding-right: 2px; }
.le-empty { margin: 0; padding: 18px; text-align: center; color: var(--dim-2); font-size: 12.5px; border: 1px dashed var(--line); border-radius: var(--r); }
.le-item { border: 1px solid var(--line); border-radius: var(--r); background: var(--bg-2); }
.le-item > header { display: flex; align-items: center; gap: 8px; padding: 8px 10px 8px 12px; border-bottom: 1px solid var(--line-soft); }
.le-item > header b { font-size: 12px; color: var(--dim); font-weight: 600; }
.le-item > header .icon-btn { margin-left: auto; }
.le-item > header .icon-btn:hover { color: var(--bad); border-color: #4A2724; background: var(--bad-soft); }
.le-fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; padding: 11px 12px 13px; }
.le-field { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.le-field.full { grid-column: 1 / -1; }
.le-label { font-size: 11px; color: var(--dim-2); }
.le-range { display: flex; align-items: center; gap: 6px; }
.le-range .inp { width: 62px; text-align: center; }
.le-range-l { font-size: 11px; color: var(--dim-2); }
.le-range-sep { color: var(--dim-2); }
.le-range-suf { font-size: 11px; color: var(--dim-2); }
@media (max-width: 620px) { .le-fields { grid-template-columns: minmax(0, 1fr); } }

/* ══ 共享组件：日期多选日历（替代旧版 2 份复制品）═══════════════ */
.cal { width: 268px; background: var(--panel); border: 1px solid var(--line); border-radius: var(--r); padding: 10px; }
.cal-head { display: flex; align-items: center; gap: 6px; margin-bottom: 8px; }
.cal-title { flex: 1; text-align: center; font-size: 12.5px; }
.cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px; }
.cal-w { text-align: center; font-size: 10.5px; color: var(--dim-2); padding-bottom: 3px; }
.cal-pad { height: 28px; }
.cal-d {
  height: 28px; border: 0; background: transparent; color: var(--dim); border-radius: 6px;
  font-size: 11.5px; cursor: pointer; font-family: var(--mono); position: relative;
}
.cal-d:hover { background: var(--panel-2); color: var(--ink); }
.cal-d.has::after { content: ""; position: absolute; left: 50%; bottom: 3px; width: 3px; height: 3px; margin-left: -1.5px; border-radius: 50%; background: var(--blue); }
.cal-d.on { background: var(--acc); color: var(--acc-ink); font-weight: 600; }
.cal-d.on.has::after { background: var(--acc-ink); }
.cal-foot { display: flex; align-items: center; gap: 6px; margin-top: 9px; padding-top: 9px; border-top: 1px solid var(--line-soft); }
.cal-foot .btn:last-child { margin-left: auto; }

/* ══ 迷你柱状图 / 逐小时分布（room 与 danmaku 共用）═════════════ */
.spark { display: flex; align-items: flex-end; gap: 2px; height: 46px; }
.spark > i { flex: 1; background: var(--panel-3); border-radius: 2px 2px 0 0; min-height: 2px; }
.spark > i.hot { background: var(--acc); }

/* ══ 统一工具栏（各行内刷新收敛到一处）═════════════════════════ */
.toolbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.toolbar .sp { margin-left: auto; }
.toolbar .stamp { font-size: 11px; color: var(--dim); }

/* ══ 代码 / 日志 ═══════════════════════════════════════════════ */
pre.code, .logview {
  margin: 0; background: #080D11; border: 1px solid var(--line); border-radius: var(--r);
  padding: 12px 14px; font: 400 12px/1.65 var(--mono); color: #C7D3DD;
  overflow: auto; max-height: 460px; white-space: pre-wrap; word-break: break-all;
}
[data-theme="light"] pre.code, [data-theme="light"] .logview { background: #0F151A; color: #D3DEE8; }
.logview .l-err { color: #FF8B84; } .logview .l-warn { color: #F5C761; } .logview .l-dim { color: #7C8C99; }

/* ══ 登录页 ════════════════════════════════════════════════════ */
.login-wrap { min-height: 100vh; display: grid; place-items: center; padding: 24px;
  background: var(--bg); }
.login-card { width: min(392px, 100%); background: var(--panel); border: 1px solid var(--line);
  border-radius: 16px; padding: 26px 24px; box-shadow: var(--shadow); }
.login-card .mark { width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center;
  background: var(--acc); color: var(--acc-ink); font-weight: 800; font-size: 17px; }
.login-card h1 { font-size: 18px; margin: 14px 0 4px; }
.login-card p.sub { margin: 0 0 18px; font-size: 12.5px; color: var(--dim); }
.login-note { margin-top: 14px; padding-top: 13px; border-top: 1px solid var(--line); font-size: 11.5px; color: var(--dim-2); line-height: 1.7; }
.login-err { background: var(--bad-soft); border: 1px solid #5A2B28; color: var(--bad); border-radius: var(--r);
  padding: 9px 11px; font-size: 12px; margin-bottom: 12px; }

/* ══ styles/resources.css ══ */
/* Ayabot WebUI v2 · B站账号 / 系统用户 / 系统与更新 三页样式
 * 归属：res-dev。只服务 pages/accounts.js、pages/users.js、pages/system.js。
 * 颜色全部走 styles.css 的 CSS 变量，明暗两套主题自动跟随；不写死 #fff / #000。
 * 命名前缀：res- 页面骨架 / acct- 账号单元 / qr- 扫码 / sys- 系统 / ret- 保留策略 / pick- 多选 / md- 日志。
 */

/* ══ 页面骨架 ══════════════════════════════════════════════════ */
.res-page { display: flex; flex-direction: column; gap: 14px; }
.res-head { display: flex; align-items: flex-start; gap: 14px; flex-wrap: wrap; }
.res-head > div:first-child { flex: 1; min-width: 260px; }
.res-head h2 { margin: 0 0 4px; font-size: 16px; letter-spacing: .01em; }
.res-sub { margin: 0; font-size: 12px; color: var(--dim); max-width: 720px; line-height: 1.65; }
.res-k { font-size: 11px; color: var(--dim-2); letter-spacing: .05em; }

.res-stats { margin-top: 2px; }
.sys-main { align-items: start; }

.res-callout {
  display: flex; align-items: center; gap: 8px; padding: 9px 11px; margin-bottom: 12px;
  background: var(--acc-soft); border: 1px solid var(--acc-line); border-radius: var(--r);
  font-size: 12px; color: var(--ink-2);
}
.res-callout svg { flex: none; color: var(--acc); }

.sys-line { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; margin: 9px 0; }
.sys-note {
  display: flex; align-items: center; gap: 8px; margin-top: 12px; padding-top: 11px;
  border-top: 1px solid var(--line-soft); font-size: 11.5px; color: var(--dim);
}
.sys-note svg { flex: none; color: var(--dim-2); }

.ministat { display: flex; flex-direction: column; gap: 3px; }
.ministat b { font-size: 19px; font-weight: 600; }
.ministat i { font-style: normal; font-size: 11px; color: var(--dim); }
.ministat i.down { color: var(--warn); }

.kv-row {
  display: flex; align-items: baseline; gap: 12px; padding: 7px 0;
  border-bottom: 1px solid var(--line-soft);
}
.kv-row:last-of-type { border-bottom: 0; }
.kv-row .res-k { flex: none; min-width: 110px; }
.kv-v { font-size: 12.5px; font-weight: 500; color: var(--ink-2); word-break: break-word; }
/* 右栏窄（312px）：链接优先在分隔符处换行，不从单词中间硬断 */
.kv-row .kv-v { min-width: 0; overflow-wrap: anywhere; word-break: normal; }
.kv-a { text-decoration: none; border-bottom: 1px dashed var(--acc-line); padding-bottom: 1px; }
.kv-a:hover { color: var(--acc); border-bottom-color: var(--acc); }

/* 「本版本」来源行：恒指向 Ayabot-Enhanced 改版仓库 */
.repo-line {
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  margin-top: 13px; padding-top: 11px; border-top: 1px solid var(--line-soft);
  font-size: 11.5px;
}
.repo-line svg { flex: none; color: var(--dim-2); }
.repo-k { color: var(--dim-2); letter-spacing: .05em; flex: none; }
.repo-a {
  font-family: var(--mono); font-size: 11.5px; color: var(--acc); text-decoration: none;
  border-bottom: 1px dashed var(--acc-line); padding-bottom: 1px; word-break: break-all;
}
.repo-a:hover { color: var(--ink); border-bottom-color: var(--acc); }
.repo-note { color: var(--dim-2); font-size: 11px; }

/* ══ 账号 / 用户单元 ══════════════════════════════════════════ */
.acct { display: flex; align-items: center; gap: 10px; min-width: 0; }
.acct-av {
  width: 30px; height: 30px; flex: none; border-radius: 9px; display: grid; place-items: center;
  background: var(--panel-3); color: var(--ink-2); font-size: 11.5px; font-weight: 600; letter-spacing: .02em;
}
.acct-txt { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
.acct-txt b { font-size: 12.5px; font-weight: 600; color: var(--ink); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.acct-txt > span { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.acct-id { font-size: 11px; color: var(--dim-2); }

.cred-cell { display: flex; flex-direction: column; gap: 4px; align-items: flex-start; }
.cred-note { font-size: 11px; color: var(--dim); line-height: 1.5; word-break: break-word; max-width: 240px; }
/* 窄屏折叠用：宽屏隐藏（信息已在「凭证 / 已关联房间」两列里），窄屏折进账号单元格。
   选择器要压过上面的 .acct-txt > span，否则 display 会被那条规则顶掉。 */
.acct-txt > span.acct-meta { display: none; }
.acct-meta { gap: 6px; align-items: center; flex-wrap: wrap; }
.acct-meta .badge { flex: none; }
.acct-meta-rooms { font-size: 11px; color: var(--dim); }
.badge { white-space: nowrap; }

.chips { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.chipmini {
  display: inline-flex; align-items: center; gap: 5px; max-width: 190px;
  border: 1px solid var(--line); background: var(--panel-2); border-radius: 20px;
  padding: 2px 9px; font-size: 11px; color: var(--ink-2);
}
.chipmini svg { flex: none; color: var(--dim-2); }
.chipmini span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.ops-right { justify-content: flex-end; }
.btnrow.ops-right { flex-wrap: nowrap; }

.inp-sm { width: auto; min-width: 132px; padding: 5px 9px; font-size: 12px; }
.card-body-slot { min-width: 0; }

/* 一键检测进度条 */
.batch-strip {
  display: flex; align-items: center; gap: 12px; padding: 9px 14px;
  border-bottom: 1px solid var(--line-soft); background: var(--panel-2);
}
.batch-strip.on .batch-k { color: var(--acc); }
.batch-k { font-size: 12px; color: var(--dim); white-space: nowrap; letter-spacing: .01em; }
.batch-meter { flex: 1; min-width: 80px; }
.batch-v { display: flex; align-items: center; gap: 6px; }

/* ══ 多选白名单 ══════════════════════════════════════════════ */
.picklist {
  max-height: 208px; overflow-y: auto; border: 1px solid var(--line);
  border-radius: var(--r); background: var(--bg-2); padding: 4px 10px; margin-top: 7px;
}
.pick-actions { margin-top: 4px; }
.checkline.pick { padding: 7px 0; align-items: center; }
.checkline.pick > span { display: flex; flex-direction: column; gap: 2px; }
.checkline.pick b { font-size: 12.5px; font-weight: 500; color: var(--ink-2); }
.field.off { opacity: .42; pointer-events: none; }

/* ══ 扫码流程 ════════════════════════════════════════════════ */
.qr-wrap { display: flex; gap: 18px; flex-wrap: wrap; align-items: flex-start; }
.qr-frame {
  position: relative; width: 208px; height: 208px; flex: none; border-radius: var(--r-lg);
  background: var(--bg-2); border: 1px solid var(--line); display: grid; place-items: center; overflow: hidden;
}
.qr-frame.ok { border-color: var(--acc); box-shadow: 0 0 0 3px var(--acc-soft); }
.qr-img { display: block; width: 186px; height: 186px; image-rendering: pixelated; background: transparent; }
.qr-ph { display: grid; place-items: center; color: var(--dim-2); grid-auto-flow: row; }
.qr-done {
  position: absolute; inset: 0; display: grid; place-items: center;
  background: var(--acc-soft); color: var(--acc);
}
.qr-side { flex: 1; min-width: 232px; display: flex; flex-direction: column; gap: 12px; }
.qr-state { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
.qr-msg { font-size: 12.5px; color: var(--ink-2); }
.qr-count { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
.qr-count b { font-size: 15px; font-weight: 600; min-width: 46px; }
.qr-count .meter { flex: 1; min-width: 90px; }
.qr-steps { margin: 0; padding-left: 18px; font-size: 12px; color: var(--dim); line-height: 1.85; }
.qr-link { display: flex; flex-direction: column; gap: 4px; }
.qr-link-k { font-size: 11px; color: var(--dim-2); }
.qr-link-v {
  font-family: var(--mono); font-size: 11px; color: var(--dim); background: var(--bg-2);
  border: 1px solid var(--line); border-radius: var(--r-sm); padding: 6px 8px;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 100%;
}

/* ══ 危险操作 ════════════════════════════════════════════════ */
.danger-card > header h3 { color: var(--bad); }
.danger-block { display: flex; flex-direction: column; gap: 5px; padding: 11px 0; }
.danger-block:first-child { padding-top: 0; }
.danger-block .res-k { color: var(--ink-2); font-size: 12.5px; }
.danger-card .divider { margin: 3px 0; }
.danger-note { color: var(--bad) !important; font-size: 12px; line-height: 1.6; }
.danger-list { margin: 4px 0 8px; padding-left: 18px; font-size: 12px; color: var(--ink-2); line-height: 1.75; }

/* ══ 版本 ════════════════════════════════════════════════════ */
.ver-row {
  display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 12px;
  padding: 12px 14px; background: var(--bg-2); border: 1px solid var(--line); border-radius: var(--r);
}
.ver-cur, .ver-new { display: flex; flex-direction: column; gap: 5px; }
.ver-new { text-align: right; }
.ver-num { font-size: 21px; font-weight: 600; letter-spacing: -.01em; }
.ver-new .ver-num { color: var(--acc); }
.ver-arrow { color: var(--dim-2); display: grid; place-items: center; }

/* ══ 保留策略 ════════════════════════════════════════════════ */
.ret-row {
  display: flex; align-items: center; justify-content: space-between; gap: 14px;
  padding: 10px 0; border-bottom: 1px solid var(--line-soft);
}
.ret-row:last-of-type { border-bottom: 0; }
.ret-txt { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
.ret-txt .fhint { margin: 0; }
.ret-val { font-size: 12.5px; font-weight: 600; color: var(--ink-2); white-space: nowrap; }
.ret-val.warn { color: var(--warn); }

/* ══ 更新日志（自写精简 markdown） ═══════════════════════════ */
.md-body > *:first-child { margin-top: 0; }
.md-h1 { margin: 0 0 4px; font-size: 14px; font-weight: 600; }
.md-h {
  margin: 16px 0 7px; font-size: 12.5px; font-weight: 600; color: var(--acc);
  letter-spacing: .02em; padding-bottom: 5px; border-bottom: 1px solid var(--line-soft);
}
.md-list { margin: 6px 0 10px; padding-left: 20px; font-size: 12.5px; line-height: 1.8; color: var(--ink-2); }
.md-list li { margin-bottom: 3px; word-break: break-word; }
.md-p { margin: 0 0 9px; font-size: 12.5px; line-height: 1.75; color: var(--ink-2); word-break: break-word; }
.md-quote {
  margin: 8px 0; padding: 7px 11px; border-left: 2px solid var(--acc-line);
  background: var(--panel-2); color: var(--dim); font-size: 12px; border-radius: 0 var(--r-sm) var(--r-sm) 0;
}
pre.code.md-code { margin: 8px 0 12px; max-height: 260px; font-size: 11.5px; }

/* ══ 窄屏 ═══════════════════════════════════════════════════ */
@media (max-width: 900px) {
  .qr-wrap { flex-direction: column; align-items: stretch; }
  .qr-frame { width: 100%; max-width: 268px; height: auto; aspect-ratio: 1 / 1; margin: 0; }
  .qr-img { width: 82%; height: 82%; }
  .ver-row { grid-template-columns: 1fr; }
  .ver-new { text-align: left; }
  .ver-arrow { display: none; }
  .ret-row { flex-direction: column; align-items: flex-start; gap: 5px; }
  /* 账号表收窄：第 2（凭证）/ 第 3（已关联房间）列折进账号单元格，避免徽标竖排 + 操作被挤出去 */
  .acct-tbl th:nth-child(2), .acct-tbl td:nth-child(2),
  .acct-tbl th:nth-child(3), .acct-tbl td:nth-child(3) { display: none; }
  .acct-meta { display: flex; flex-direction: column; align-items: flex-start; }
  .acct-txt > span.acct-meta { display: flex; }
}
@media (max-width: 640px) {
  .ops-right { flex-wrap: wrap; justify-content: flex-start; }
  .btnrow.ops-right { flex-wrap: wrap; }
  .res-head > div:first-child { min-width: 0; }
  .res-head h2 { font-size: 15px; }
  .res-head .btnrow { width: 100%; }
  .res-head .btnrow .btn { flex: 1; justify-content: center; }
  .res-sub { font-size: 11.5px; }
  .chips { flex-wrap: wrap; }
  .chipmini { max-width: 100%; }
  .batch-strip { flex-wrap: wrap; gap: 8px; }
  .batch-meter { order: 3; width: 100%; flex: none; }
  .ver-num { font-size: 18px; }
}

@media (max-width: 560px) {
  .acct-av { width: 26px; height: 26px; font-size: 10.5px; }
  .stat > b { font-size: 19px; }
  .ret-val { white-space: normal; }
}

/* ══ styles/rooms.css ══ */
/* Ayabot WebUI v2 · 房间机架 / 房间控制台 / 实时弹幕（归属：rooms-dev）
 * 只放这三个页面的专属样式；通用组件（.card / .btn / .tbl / .badge / .state / .bars …）在 styles.css。
 * 颜色一律走 CSS 变量，明暗双主题自动跟随。
 */

/* ══ 页头 ══════════════════════════════════════════════════════ */
.rm-head { display: flex; align-items: flex-start; gap: 14px; margin-bottom: 14px; }
.rm-head h2 { margin: 0; font-size: 16px; font-weight: 600; letter-spacing: .01em; }
.rm-head .rm-sub { margin: 5px 0 0; font-size: 12px; color: var(--dim); max-width: 82ch; }
.rm-head .btnrow { margin-left: auto; flex: none; }
.rm-stats { margin-bottom: 14px; }

/* ══ 工具栏 ════════════════════════════════════════════════════ */
.rm-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.rm-bar .grow { flex: 1; min-width: 8px; }
.rm-bar .lbl { font-size: 11.5px; color: var(--dim-2); }
.rm-bar .inp { width: auto; min-width: 116px; }
.rm-bar .inp.date { min-width: 142px; }
.rm-bar .inp.kw { min-width: 208px; }
.rm-cardhead { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; padding: 11px 14px; border-bottom: 1px solid var(--line); }
.rm-cardhead h3 { margin: 0; font-size: 12.5px; font-weight: 600; }
.rm-cardhead .sp { margin-left: auto; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
/* 主操作优先可见：窄容器下工具栏换行，别把「导出 PNG 图」挤出视口 */
.rm-cardhead .btnrow { flex: 0 1 auto; flex-wrap: wrap; }
.rm-note { margin: 0; padding: 10px 14px; font-size: 11.5px; color: var(--dim-2); border-top: 1px solid var(--line-soft); }
.rm-pad { padding: 14px; }

/* ══ 房间机架 ══════════════════════════════════════════════════ */
.rm-room { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
.rm-room b { font-size: 13px; font-weight: 600; }
.rm-room span { font-size: 11px; color: var(--dim-2); font-family: var(--mono); }
.rm-acct { display: flex; flex-direction: column; gap: 3px; font-size: 12.5px; }
.rm-acct span { font-size: 11px; color: var(--dim-2); font-family: var(--mono); }
.rm-hb { display: flex; flex-direction: column; gap: 3px; font-size: 12px; color: var(--ink-2); align-items: flex-start; }
.rm-hb span { font-size: 11px; color: var(--dim-2); }
.rm-hb .badge { align-self: flex-start; width: fit-content; max-width: 100%; }
.rm-queue { display: flex; align-items: center; gap: 8px; }
.rm-queue .meter { flex: 1; min-width: 52px; }
.rm-acts { display: flex; align-items: center; gap: 6px; justify-content: flex-end; }
.rm-more { width: 26px; height: 26px; margin-left: 2px; }
.rm-menu { display: flex; flex-direction: column; gap: 8px; }
.rm-menu .btn { justify-content: flex-start; }

/* ══ 房间控制台 ════════════════════════════════════════════════ */
.rm-detail { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.rm-detail h2 { margin: 0; font-size: 16px; font-weight: 600; }
.rm-detail .rm-meta { font-size: 11.5px; color: var(--dim-2); font-family: var(--mono); }
.rm-detail .btnrow { margin-left: auto; }
.rm-insp .hd { padding: 13px 14px; background: linear-gradient(180deg, var(--panel-2), var(--panel)); border-bottom: 1px solid var(--line); }
.rm-insp .hd b { font-size: 13.5px; }
.rm-insp .kv { padding: 4px 14px 10px; }
.rm-insp .kv div { display: flex; align-items: center; gap: 10px; padding: 7px 0; border-bottom: 1px dashed var(--line-soft); font-size: 12px; }
.rm-insp .kv div:last-child { border-bottom: 0; }
.rm-insp .kv dt { color: var(--dim-2); flex: none; min-width: 68px; }
.rm-insp .kv dd { margin: 0 0 0 auto; text-align: right; color: var(--ink-2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rm-insp .kv dd.mono { font-family: var(--mono); }
.rm-insp .acts { display: flex; gap: 8px; padding: 0 14px 14px; }
.rm-insp .acts .btn { flex: 1; }

.rm-user { display: flex; align-items: center; gap: 9px; min-width: 0; }
.rm-ava { width: 26px; height: 26px; border-radius: 8px; flex: none; display: grid; place-items: center; overflow: hidden;
  background: var(--panel-3); color: var(--dim); font-size: 11px; }
.rm-ava img { width: 100%; height: 100%; object-fit: cover; }
.rm-user .who { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.rm-user .who b { font-size: 12.5px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rm-user .who span { font-size: 10.5px; color: var(--dim-2); font-family: var(--mono); }
.rm-rank { display: inline-grid; place-items: center; width: 20px; height: 20px; border-radius: 6px;
  background: var(--panel-3); color: var(--dim-2); font-size: 11px; font-family: var(--mono); }
.rm-rank.top { background: var(--acc-soft); color: var(--acc); font-weight: 600; }

.rm-key { display: flex; align-items: center; gap: 8px; padding: 9px 11px; border: 1px solid var(--line);
  border-radius: var(--r); background: var(--bg-2); font-family: var(--mono); font-size: 12px; }
.rm-key code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--ink-2); }
.rm-key .icon-btn { flex: none; }
.rm-grid2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; align-items: start; }
@media (max-width: 980px) { .rm-grid2 { grid-template-columns: minmax(0, 1fr); } }
.rm-warn { display: flex; gap: 8px; align-items: flex-start; padding: 10px 12px; border-radius: var(--r);
  background: var(--warn-soft); border: 1px solid #5A4416; color: var(--warn); font-size: 12px; line-height: 1.6; }
.rm-warn svg { flex: none; margin-top: 1px; }
.rm-hint { margin: 0; font-size: 11.5px; color: var(--dim-2); line-height: 1.6; }

/* ══ 弹幕页：逐小时分布 / 弹幕流 ══════════════════════════════ */
.rm-hours { display: flex; align-items: flex-end; gap: 3px; height: 136px; padding: 14px 14px 10px; }
.rm-hour { flex: 1; height: 100%; min-width: 0; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 6px; }
.rm-hour em { font-style: normal; font-size: 10px; color: var(--dim-2); font-family: var(--mono); }
.rm-hour i { display: block; width: 100%; min-height: 2px; border-radius: 3px 3px 0 0; background: var(--panel-3); }
.rm-hour.on i { background: var(--acc); }
.rm-hour.peak i { box-shadow: 0 0 0 1px var(--acc-line); }
.rm-hour span { font-size: 9.5px; color: var(--dim-2); font-family: var(--mono); }

.rm-stream { max-height: 540px; overflow-y: auto; }
.rm-dm { display: grid; grid-template-columns: 62px 150px minmax(0, 1fr); gap: 10px; align-items: baseline;
  padding: 6px 14px; border-bottom: 1px solid var(--line-soft); font-size: 12.5px; }
.rm-dm:hover { background: var(--panel-2); }
.rm-dm .t { font-family: var(--mono); font-size: 11px; color: var(--dim-2); }
.rm-dm .u { color: var(--acc); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rm-dm .c { color: var(--ink-2); word-break: break-word; }
.rm-dm mark { background: var(--acc-soft); color: var(--acc); border-radius: 3px; padding: 0 2px; }
@media (max-width: 640px) {
  .rm-dm { grid-template-columns: 56px minmax(0, 1fr); row-gap: 2px; }
  .rm-dm .c { grid-column: 1 / -1; }
}

.rm-pager { display: flex; align-items: center; gap: 8px; padding: 10px 14px; border-top: 1px solid var(--line); font-size: 12px; }
.rm-pager .grow { flex: 1; }

/* ══ 抽屉表单 ══════════════════════════════════════════════════ */.rm-form { display: flex; flex-direction: column; }
.rm-found { display: flex; align-items: center; gap: 7px; margin: -6px 0 12px; font-size: 11.5px; color: var(--dim-2); }
.rm-found.ok { color: var(--ok); }
.rm-found.bad { color: var(--bad); }
.rm-found svg { flex: none; }

/* ══ 运行日志（.logview 基础样式在 styles.css） ═══════════════ */
.rm-log { max-height: 540px; }
.rm-log .l-dim { color: var(--dim-2); }

/* ══ 导出筛选：内联日历（.cal 在 styles.css，这里只做面板布局） ══ */
.rm-calpanel { padding-top: 12px; }
.rm-calpanel .cal { width: auto; max-width: 100%; }
.rm-calpanel .cal-grid { grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 3px; }
.rm-calpanel .cal-d { height: 32px; }

/* ══ 导出 PNG 成品图的预览 ════════════════════════════════════ */
.rm-pngbox { display: flex; flex-direction: column; gap: 14px; }
.rm-pngfig { margin: 0; display: flex; flex-direction: column; gap: 6px; }
.rm-pngfig img { width: 100%; height: auto; border: 1px solid var(--line); border-radius: var(--r); background: var(--bg); }
.rm-pngfig figcaption { font-size: 11px; color: var(--dim-2); font-family: var(--mono); }

@media (max-width: 640px) {
  .rm-cardhead .inp.date { min-width: 100%; }
  .rm-head { flex-direction: column; }
  .rm-head .btnrow { margin-left: 0; }
}


/* ══ styles/settings.css ══ */
/* Ayabot WebUI v2 · 机器人配置 / AI 回复 / 回复模板（归属：config-dev）
 *
 * 只服务 pages/settings.js 与 pages/templates.js；颜色一律走 styles.css 的变量，
 * 明暗两套自动跟随，不写死颜色。
 *
 * 布局要点：顶部一条粘性工具条（房间 + 搜索），左侧分组锚点列，右侧字段区，
 * 底部一条粘性保存栏。三块各自 sticky，滚动时始终知道「我在哪 / 改没改 / 存哪」。
 */

/* ══ 顶部工具条 ══════════════════════════════════════════════════ */
.cfg-head {
  position: sticky; top: 44px; z-index: 16;
  display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
  padding: 10px 0 11px; background: var(--bg); border-bottom: 1px solid var(--line-soft);
}
.cfg-head .grow { flex: 1; min-width: 0; }
.cfg-tabs { display: inline-flex; gap: 2px; background: var(--panel-2); border: 1px solid var(--line); border-radius: var(--r); padding: 3px; }
.cfg-tabs button {
  border: 0; background: transparent; color: var(--dim); cursor: pointer;
  padding: 6px 14px; border-radius: var(--r-sm); font-size: 13px; white-space: nowrap;
}
.cfg-tabs button:hover { color: var(--ink-2); }
.cfg-tabs button.on { background: var(--acc); color: var(--acc-ink); font-weight: 600; }
.cfg-tabs button b { font-weight: 600; font-size: 11px; opacity: .75; margin-left: 5px; }

.cfg-pick { display: inline-flex; align-items: center; gap: 7px; font-size: 12px; color: var(--dim); white-space: nowrap; }
.cfg-pick > span { flex: none; }
.cfg-pick select { min-width: 190px; }

.cfg-search {
  display: flex; align-items: center; gap: 8px; min-width: 260px; flex: 1; max-width: 430px;
  background: var(--panel); border: 1px solid var(--line); border-radius: var(--r); padding: 0 10px;
}
.cfg-search:focus-within { border-color: var(--acc); box-shadow: 0 0 0 3px var(--acc-soft); }
.cfg-search > svg { flex: none; color: var(--dim-2); }
.cfg-search input { flex: 1; min-width: 0; border: 0; background: transparent; outline: none; padding: 8px 0; font-size: 13px; }
.cfg-search .clear { border: 0; background: transparent; color: var(--dim-2); cursor: pointer; padding: 2px; display: grid; place-items: center; }
.cfg-search .clear:hover { color: var(--ink-2); }
.cfg-hitn { font-size: 11px; color: var(--dim-2); white-space: nowrap; }
.cfg-hitn b { color: var(--acc); font-family: var(--mono); }

/* ══ 主体：锚点列 + 字段区 ═══════════════════════════════════════ */
.cfg-layout { display: grid; grid-template-columns: 194px minmax(0, 1fr); gap: 16px; align-items: start; margin-top: 14px; }
.cfg-side { position: sticky; top: 108px; }
.cfg-sidetitle { margin: 0 0 7px; padding: 0 8px; font-size: 11px; color: var(--dim-2); }

/* 域切换：迎宾 / 互动 / 数据 / 系统 */
.cfg-domains { display: grid; grid-template-columns: 1fr 1fr; gap: 2px; padding: 2px; margin-bottom: 12px;
  background: var(--panel-2); border: 1px solid var(--line); border-radius: var(--r); }
.cfg-domain {
  display: flex; align-items: center; justify-content: center; gap: 5px;
  border: 0; background: transparent; color: var(--dim); cursor: pointer;
  padding: 6px 4px; border-radius: var(--r-sm); font-size: 12px; line-height: 1.3;
}
.cfg-domain:hover { color: var(--ink-2); background: var(--panel); }
.cfg-domain.on { background: var(--acc); color: var(--acc-ink); font-weight: 600; }
.cfg-domain svg { flex: none; opacity: .9; }

.cfg-anchor {
  display: flex; align-items: center; gap: 8px; width: 100%; text-align: left;
  border: 0; background: transparent; color: var(--dim); cursor: pointer;
  padding: 6px 9px; border-radius: var(--r-sm); font-size: 12px; line-height: 1.35;
}
.cfg-anchor:hover { background: var(--panel); color: var(--ink-2); }
.cfg-anchor.on { background: var(--acc-soft); color: var(--ink); font-weight: 600; box-shadow: inset 2px 0 0 var(--acc); }
.cfg-anchor svg { flex: none; opacity: .85; }
.cfg-anchor em { margin-left: auto; font-style: normal; font-size: 11px; color: var(--dim-2); font-family: var(--mono); }
.cfg-anchor.on em { color: var(--acc); }
.cfg-sidefoot { margin-top: 10px; padding: 9px 10px; border-top: 1px solid var(--line); font-size: 11px; color: var(--dim-2); line-height: 1.65; }
.cfg-sidefoot b { color: var(--dim); font-weight: 500; }

/* ══ 分组卡片 ════════════════════════════════════════════════════ */
.cfg-group { background: var(--panel); border: 1px solid var(--line); border-radius: var(--r-lg); margin-bottom: 12px; overflow: hidden; }
.cfg-group > header { display: flex; align-items: center; gap: 8px; padding: 12px; background: var(--panel-2); border-bottom: 1px solid var(--line); }
.cfg-group > header h3 { margin: 0; font-size: 13px; font-weight: 600; }
.cfg-group > header .gtag { margin-left: auto; font-size: 11px; color: var(--dim-2); font-family: var(--mono); }
.cfg-group > header svg { color: var(--acc); flex: none; }
.cfg-group .gdesc { margin: 0; padding: 8px 12px 0; font-size: 12px; color: var(--dim-2); line-height: 1.6; }
.cfg-body { padding: 4px 12px 12px; }

/* ══ 组内小节（折叠）：进房/送礼/互动各一节，一次只看一节 ═════════ */
.cfg-sec { border-top: 1px solid var(--line-soft); }
.cfg-sec:first-child { border-top: 0; }
.cfg-sec-hd {
  display: flex; align-items: center; gap: 8px; width: 100%; text-align: left;
  border: 0; background: transparent; color: var(--ink-2); cursor: pointer;
  padding: 11px 0; font-size: 12px; font-weight: 600;
}
.cfg-sec-hd:hover { color: var(--ink); }
.cfg-sec-hd .caret { display: inline-grid; place-items: center; color: var(--dim-2); transition: transform .14s ease; }
.cfg-sec:not(.shut) > .cfg-sec-hd .caret { transform: rotate(90deg); }
.cfg-sec-hd .cnt { margin-left: auto; font-style: normal; font-size: 11px; font-weight: 400; color: var(--dim-2); font-family: var(--mono); }
.cfg-sec.shut > .cfg-cols { display: none; }
.cfg-sec > .cfg-cols { padding-bottom: 4px; }

/* ══ 字段行 ══════════════════════════════════════════════════════ */
.cfg-cols { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0; }

/* 两栏段 = 两条独立 flex 列并排：每条自己往下堆，互不牵动高度。
   整行卡片（.cfg-group-full）不属于任何一段，直接接在段与段之间。
   不用单层 grid：行高由同行最高者决定，混排时中间会空出大片空白。 */
.cfg-flow { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px; align-items: start; margin-bottom: 14px; }
.cfg-col { display: flex; flex-direction: column; min-width: 0; }
.cfg-group-full { margin-bottom: 14px; }
@media (max-width: 1180px) { .cfg-flow { grid-template-columns: minmax(0, 1fr); } }
.cfg-row { padding: 9px 0 10px; border-bottom: 1px solid var(--line-soft); min-width: 0; }
.cfg-row:last-child { border-bottom: 0; }
.cfg-row.span2 { grid-column: 1 / -1; }
.cfg-row-hd { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 7px; }
.cfg-label { font-size: 13px; color: var(--ink-2); }

/* hint 收进标签旁的 ? —— 悬停或聚焦才展开。直接铺在控件下方时，
   每条要多吃约 20px，24 条一组就是这么被撑长的。 */
.cfg-q { position: relative; display: inline-grid; place-items: center; flex: none; cursor: help; outline: none; }
.cfg-q .mark {
  width: 14px; height: 14px; border-radius: 50%; display: grid; place-items: center;
  font-size: 10px; line-height: 1; color: var(--dim-2);
  border: 1px solid var(--line); background: var(--panel-2);
  transition: color .12s, border-color .12s;
}
.cfg-q:hover .mark, .cfg-q:focus-visible .mark { color: var(--acc); border-color: var(--acc-line); }
.cfg-q .tip {
  position: absolute; left: 50%; top: calc(100% + 7px); transform: translateX(-50%) translateY(-2px);
  z-index: 40; width: max-content; max-width: 300px;
  padding: 7px 10px; border-radius: var(--r-sm);
  background: var(--panel-3); border: 1px solid var(--line);
  color: var(--ink-2); font-size: 11.5px; line-height: 1.55; font-weight: 400;
  text-align: left; white-space: normal;
  opacity: 0; pointer-events: none;
  transition: opacity .12s ease, transform .12s ease;
  box-shadow: 0 10px 24px -14px rgba(0, 0, 0, .9);
}
.cfg-q:hover .tip, .cfg-q:focus-visible .tip { opacity: 1; transform: translateX(-50%) translateY(0); }
.cfg-q mark { background: var(--acc); color: var(--acc-ink); border-radius: 3px; padding: 0 2px; }

/* 签名细节：开关左侧一枚状态灯 —— 开=实心青，关=空心描边。全站只有这一种状态语言。 */
.cfg-lamp { flex: none; width: 7px; height: 7px; border-radius: 50%; margin-top: 2px;
  box-shadow: inset 0 0 0 1.5px var(--dim-2); background: transparent; transition: background .12s, box-shadow .12s; }
.cfg-lamp.on { background: var(--acc); box-shadow: 0 0 0 3px var(--acc-soft); }

/* 键名：默认不显示（开发者视图才挂出来），悬停该行时也给看 */
.cfg-path {
  font-family: var(--mono); font-size: 11px; color: var(--dim-2);
  background: var(--panel-2); border: 1px solid var(--line-soft); border-radius: 4px; padding: 0 5px;
  display: none;
}
body.cfg-dev .cfg-path, .cfg-row:hover .cfg-path { display: inline; }
.cfg-hint { margin: 6px 0 0; font-size: 12px; color: var(--dim-2); line-height: 1.6; }
.cfg-hint code, .gdesc code { font-family: var(--mono); font-size: 11px; color: var(--dim); background: var(--panel-2); border-radius: 3px; padding: 0 3px; }
.cfg-sw { display: flex; align-items: flex-start; gap: 8px; }
.cfg-sw .cfg-swl { flex: 1; min-width: 0; }
.cfg-sw .switch { flex: none; margin-top: 1px; }
.cfg-inline { display: flex; align-items: center; gap: 8px; }
.cfg-inline .btn { flex: none; }
.cfg-inline .inp { flex: 1; min-width: 0; }
.cfg-row mark, .cfg-anchor mark, .cfg-sec-hd mark { background: var(--acc); color: var(--acc-ink); border-radius: 3px; padding: 0 2px; }
.cfg-row.flash { animation: cfgFlash 1.15s ease-out; }
@keyframes cfgFlash { 0% { background: var(--acc-soft); } 100% { background: transparent; } }
.cfg-group.flash > header { animation: cfgFlash 1.15s ease-out; }

/* ══ 内联列表编辑器（替代旧版 9 个同构弹窗）═════════════════════ */
.lst { display: flex; flex-direction: column; gap: 8px; margin-top: 2px; }
.lst-item { border: 1px solid var(--line); border-radius: var(--r); background: var(--bg-2); padding: 9px 10px 10px; }
.lst-item > header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.lst-item > header b { font-size: 12px; color: var(--dim); font-weight: 600; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lst-item > header .sp { flex: 1; }
.lst-item > header .icon-btn { flex: none; }
.lst-f { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px 12px; }
.lst-f > .full { grid-column: 1 / -1; }
.lst-lab { display: block; font-size: 11px; color: var(--dim); margin-bottom: 4px; }
.lst-empty { margin: 2px 0 0; font-size: 12px; color: var(--dim-2); }
.lst-actions { display: flex; align-items: center; gap: 8px; margin-top: 9px; flex-wrap: wrap; }
.lst-actions .cnt { margin-left: auto; font-size: 11px; color: var(--dim-2); font-family: var(--mono); }
.lst-sub { border-top: 1px solid var(--line-soft); padding-top: 10px; margin-top: 10px; }
.lst-sub > h4 { margin: 0 0 7px; font-size: 12px; font-weight: 600; color: var(--ink-2); display: flex; align-items: center; gap: 7px; }
.lst-sub > h4 em { font-style: normal; font-size: 11px; color: var(--dim-2); font-family: var(--mono); }

/* ══ 列表字段：表格行（替代堆叠卡片）══════════════════════════════
 * 一行一条，左原文右「实际会发出去的样子」，点行尾才编辑。
 * 14 条一屏看完，而不是翻 14 个展开的输入框。 */
.trow-tbl { border: 1px solid var(--line); border-radius: var(--r); overflow: hidden; background: var(--bg-2); }
.trow-hd, .trow {
  display: grid; grid-template-columns: var(--tcols); gap: 12px;
  align-items: center; padding: 0 12px;
}
.trow-hd {
  height: 30px; background: var(--panel-2); border-bottom: 1px solid var(--line);
  font-size: 11px; color: var(--dim-2);
}
.trow { min-height: 40px; border-bottom: 1px solid var(--line-soft); }
.trow:last-child { border-bottom: 0; }
.trow:hover { background: var(--panel); }
.trow .idx { font-family: var(--mono); font-size: 11px; color: var(--dim-2); }
.trow .main { min-width: 0; padding: 8px 0; }
.trow .main .txt {
  display: block; font-size: 12.5px; color: var(--ink); line-height: 1.5;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.trow .main .extra { display: block; font-style: normal; font-size: 11px; color: var(--dim-2); margin-top: 2px; }
.trow .say {
  min-width: 0; font-size: 12px; color: var(--acc); line-height: 1.5;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.trow .tm { font-family: var(--mono); font-size: 11px; color: var(--dim); white-space: nowrap; }
.trow .acts { display: flex; align-items: center; gap: 2px; justify-content: flex-end; opacity: .35; transition: opacity .12s; }
.trow:hover .acts { opacity: 1; }
.trow .acts .icon-btn { width: 24px; height: 24px; }
.trow .acts .icon-btn.del:hover { color: var(--bad); background: var(--bad-soft); border-color: #4A2724; }

/* 单条编辑弹窗内的字段排布 */
.trow-edit { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px 14px; }
.trow-edit-f { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
.trow-edit-f.full { grid-column: 1 / -1; }
@media (max-width: 620px) { .trow-edit { grid-template-columns: minmax(0, 1fr); } }
.rng { display: inline-flex; align-items: center; gap: 6px; }
.rng input { width: 58px; text-align: center; }
.rng .rng-l, .rng .rng-suf { font-size: 11px; color: var(--dim-2); }
.rng .rng-sep { color: var(--dim-2); }
.cfg-note {
  margin: 6px 0 0; padding: 7px 9px; border-radius: var(--r-sm); font-size: 12px; line-height: 1.65;
  background: var(--warn-soft); border: 1px solid #5A4416; color: var(--warn);
}
.cfg-note.acc { background: var(--acc-soft); border-color: var(--acc-line); color: var(--ink-2); }

/* ══ 底部粘性保存栏 ══════════════════════════════════════════════ */
.cfg-bar {
  position: sticky; bottom: 0; z-index: 18;
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  margin-top: 14px; padding: 11px 14px;
  background: var(--panel); border: 1px solid var(--line); border-radius: var(--r-lg);
  box-shadow: 0 -10px 26px -18px rgba(0, 0, 0, .85);
}
.cfg-bar .sp { flex: 1; min-width: 8px; }
.cfg-bar .state { font-size: 12px; color: var(--dim-2); }
.cfg-bar .state.dirty { color: var(--warn); }
.cfg-bar .state.ok { color: var(--ok); }

/* ══ AI 回复页：左字段 / 右「试一句」════════════════════════════ */
.ai-grid { display: grid; grid-template-columns: minmax(0, 1fr) 336px; gap: 14px; align-items: start; }
.ai-side { position: sticky; top: 108px; display: flex; flex-direction: column; gap: 13px; }
.try-out {
  margin-top: 9px; padding: 10px 11px; min-height: 66px;
  background: var(--bg-2); border: 1px solid var(--line); border-radius: var(--r);
  font-size: 13px; line-height: 1.7; white-space: pre-wrap; word-break: break-word; color: var(--ink-2);
}
.try-out.err { color: var(--bad); border-color: #5A2B28; background: var(--bad-soft); }
.try-out .ask { color: var(--dim-2); }
.cfg-kv { display: grid; grid-template-columns: auto 1fr; gap: 5px 10px; font-size: 12px; }
.cfg-kv dt { color: var(--dim-2); }
.cfg-kv dd { margin: 0; color: var(--ink-2); font-family: var(--mono); word-break: break-all; }
.cfg-trigger { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 12px; color: var(--dim); }
.cfg-trigger code { font-family: var(--mono); background: var(--panel-2); border: 1px solid var(--line-soft); border-radius: 4px; padding: 1px 5px; }

/* ══ 模板库 ══════════════════════════════════════════════════════ */
.tpl-page { display: flex; flex-direction: column; gap: 14px; }
.tpl-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; align-items: start; }
.tpl-item { display: flex; align-items: center; gap: 11px; padding: 11px 12px; border: 1px solid var(--line); border-radius: var(--r); background: var(--bg-2); }
.tpl-item + .tpl-item { margin-top: 8px; }
.tpl-item .mark { width: 30px; height: 30px; flex: none; border-radius: 9px; display: grid; place-items: center; background: var(--panel-2); color: var(--acc); }
.tpl-item .meta { min-width: 0; flex: 1; }
.tpl-item .meta b { display: block; font-size: 13px; }
.tpl-item .meta span { display: block; font-size: 11px; color: var(--dim-2); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tpl-item .acts { display: flex; align-items: center; gap: 6px; flex: none; }
.tpl-head { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border-bottom: 1px solid var(--line); }
.tpl-head h2 { margin: 0; font-size: 13px; font-weight: 600; }
.tpl-body { padding: 12px 14px 14px; }
.tpl-preview { margin: 0; padding: 10px 11px; background: var(--bg-2); border: 1px solid var(--line); border-radius: var(--r); font-size: 12px; line-height: 1.75; max-height: 340px; overflow: auto; font-family: var(--mono); color: var(--ink-2); }

/* ══ 自适应 ═════════════════════════════════════════════════════ */
@media (max-width: 1180px) {
  .ai-grid { grid-template-columns: minmax(0, 1fr); }
  .ai-side { position: static; }
}
@media (max-width: 1040px) {
  .cfg-layout { grid-template-columns: minmax(0, 1fr); }
  .cfg-side { position: static; display: flex; gap: 6px; overflow-x: auto; padding-bottom: 4px; }
  .cfg-sidetitle, .cfg-sidefoot { display: none; }
  .cfg-anchor { width: auto; white-space: nowrap; border: 1px solid var(--line); background: var(--panel); }
  .tpl-grid { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 720px) {
  .cfg-cols, .lst-f { grid-template-columns: minmax(0, 1fr); }
  .cfg-head { gap: 8px; }
  .cfg-search { max-width: none; }
  .cfg-search, .cfg-pick select { min-width: 0; width: 100%; }
  .cfg-pick { width: 100%; }
}

/* 开发者视图开关：键名默认藏起来，需要核对时才挂出来 */
.cfg-dev {
  border: 1px solid var(--line); background: var(--panel); color: var(--dim);
  border-radius: var(--r); padding: 6px 10px; font-size: 12px; cursor: pointer; white-space: nowrap;
}
.cfg-dev:hover { color: var(--ink-2); border-color: var(--acc-line); }
.cfg-dev.on { background: var(--acc-soft); color: var(--ink); border-color: var(--acc-line); font-weight: 600; }

/* 一格 = 一个配置项。统一走单列：双列看着更密，但左右两格内容高度不同，
   横线和控件就参差不齐 —— 系统设置界面按单列排，天然对齐。 */
.cfg-cell { min-width: 0; padding: 10px 0; border-bottom: 1px solid var(--line-soft); }
.cfg-cell:last-child { border-bottom: 0; }
.cfg-cell .cfg-row { border-bottom: 0; padding: 0; }

/* 开关行：状态灯 + 标签在左，开关推到最右，三者同一基线 */
.cfg-row.is-sw .cfg-sw { align-items: center; gap: 10px; }
.cfg-row.is-sw .cfg-row-hd { margin-bottom: 0; flex: 1; min-width: 0; }
.cfg-row.is-sw .cfg-label { font-size: 13px; color: var(--ink); }
.cfg-row.is-sw .cfg-hint { margin-top: 4px; }

/* 单列时控件不再需要「半宽」限制，但整行输入框在宽屏上会长得离谱，
   给一个上限，右侧留白反而让标签与值对得上 */
.cfg-cell > .cfg-row > .inp,
.cfg-cell > .cfg-row > textarea.inp,
.cfg-cell > .cfg-row > .cfg-inline { max-width: 720px; }
.cfg-cell textarea.inp { min-height: 56px; }

/* 00 默认行：内置兜底文案，只读、常驻在表格最上面。
   编号从 00 起，用户条目从 01 起，一眼分得清哪条是自己配的。 */
.trow-default { background: var(--panel-2); }
.trow-default .idx { color: var(--dim-2); }
.trow-default .main .txt { color: var(--dim); }
.trow-default .say { color: var(--dim); }
.trow-default .extra { color: var(--dim-2); }
.trow-default:hover { background: var(--panel-2); }

/* ══ styles/shell.css ══ */
/* Ayabot-Enhanced WebUI v2 · 外壳与运行总览样式
 * 归属：shell-dev。只补 styles.css（lead 独占）没有的部分：
 * 顶栏标题/面包屑、用户菜单、移动端侧栏、总览页专属块。
 * 颜色一律走 CSS 变量，明暗主题自动跟随。
 */

/* ── 品牌：mark 从单字母 A 换成 AE，两字母要收字距/降字号才不撑 ── */
.brand .mark { font-size: 12px; letter-spacing: -.05em; }
.login-card .mark { font-size: 15px; letter-spacing: -.05em; }
.railfoot .rf-brand { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.railfoot .rf-brand b { color: var(--ink-2); font-weight: 600; }
.railfoot .rf-brand span { color: var(--dim-2); }

/* ── 顶栏 ─────────────────────────────────────────────────────── */
.titles { min-width: 0; }
.top h1 { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.crumbs { display: flex; align-items: center; gap: 5px; color: var(--dim-2); font-size: 11.5px; margin-top: 2px; }
.crumbs svg { opacity: .6; flex: none; }
.crumbs .cb-strong { color: var(--dim); }
.top .chip { white-space: nowrap; font-variant-numeric: tabular-nums; }
.top .chip .dotmark { font-size: 9px; color: var(--dim-2); line-height: 1; }
.top .chip.live .dotmark { color: var(--ok); }
.top .chip.warn .dotmark { color: var(--warn); }
.top .chip.bad .dotmark { color: var(--bad); }

.rail-toggle { display: none; }
.rail-scrim { display: none; }
.nav-empty { margin: 0; padding: 8px 9px; font-size: 11.5px; color: var(--dim-2); }

/* ── 用户菜单 ─────────────────────────────────────────────────── */
.um { position: relative; }
.um-btn {
  display: flex; align-items: center; gap: 8px; padding: 4px 9px 4px 4px; cursor: pointer;
  background: var(--panel); border: 1px solid var(--line); border-radius: 999px; color: var(--ink-2);
}
.um-btn:hover { border-color: var(--acc-line); }
.um-av {
  width: 22px; height: 22px; border-radius: 50%; flex: none; display: grid; place-items: center;
  background: var(--acc); color: var(--acc-ink);
  font-size: 10px; font-weight: 700; letter-spacing: -.02em;
}
.um-name { font-size: 12px; max-width: 96px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.um-pop {
  position: absolute; right: 0; top: calc(100% + 7px); z-index: 60; min-width: 208px;
  background: var(--panel); border: 1px solid var(--line); border-radius: var(--r-lg);
  box-shadow: 0 20px 44px -22px #000; padding: 6px;
}
.um-head { padding: 8px 10px 9px; display: flex; align-items: center; gap: 8px; border-bottom: 1px solid var(--line-soft); }
.um-head b { font-size: 12.5px; }
.um-item {
  display: flex; align-items: center; gap: 9px; width: 100%; text-align: left; cursor: pointer;
  background: transparent; border: 0; border-radius: var(--r); padding: 8px 10px; font-size: 12.5px; color: var(--ink-2);
}
.um-item:hover { background: var(--panel-2); color: var(--ink); }
.um-item.danger { color: var(--bad); }
.um-item.danger:hover { background: var(--bad-soft); }
.um-sep { height: 1px; background: var(--line-soft); margin: 5px 0; }

/* ── 登录卡片 ─────────────────────────────────────────────────── */
.login-form { margin: 0; }
.login-form .field:last-of-type { margin-bottom: 14px; }
.login-remember { margin: 2px 0 14px; }
.login-card .mark { font-size: 17px; }
.dlgtext-lead { margin: 0 0 12px; font-size: 12.5px; color: var(--warn); }

/* ── 运行总览 ─────────────────────────────────────────────────── */
.ov { min-width: 0; }
.ov-kpi { margin-bottom: 14px; }
.ov-col, .ov-side { min-width: 0; }
.ov-rack-body { min-width: 0; }
.ov-stamp { font-size: 11px; color: var(--dim-2); white-space: nowrap; }
.ov-legend { margin: 0; padding: 0 2px; font-size: 11px; line-height: 1.7; color: var(--dim-2); }

.rname b { font-weight: 600; }
.rname small { display: block; color: var(--dim-2); font-size: 11px; margin-top: 1px; }
.ov-cell-stack { display: flex; flex-direction: column; gap: 3px; }
.ov-cell-stack small { color: var(--dim-2); font-size: 11px; }
.ov-queue { display: flex; align-items: center; gap: 8px; }
.ov-queue .meter { width: 76px; flex: none; }
.ov-queue b { font-size: 11.5px; color: var(--ink-2); }
.tbl.clickable tbody tr { cursor: pointer; }
.tbl td .badge { white-space: nowrap; }

/* 需要处理 */
.attn-list { display: flex; flex-direction: column; }
.attn-row {
  display: flex; align-items: center; gap: 11px; padding: 11px 14px;
  border-bottom: 1px solid var(--line-soft); border-left: 2px solid transparent;
}
.attn-row:last-child { border-bottom: 0; }
.attn-row.warn { border-left-color: var(--warn); }
.attn-row.bad { border-left-color: var(--bad); }
.attn-ic { color: var(--dim); flex: none; display: grid; place-items: center; }
.attn-row.warn .attn-ic { color: var(--warn); }
.attn-row.bad .attn-ic { color: var(--bad); }
.attn-txt { min-width: 0; flex: 1; }
.attn-txt b { font-size: 12.5px; font-weight: 600; display: block; }
.attn-txt small { color: var(--dim-2); font-size: 11.5px; }

/* 常用开关（只读摘要） */
.feat-list { padding: 4px 14px 10px; }
.feat-row { display: flex; align-items: center; gap: 9px; padding: 8px 0; border-bottom: 1px solid var(--line-soft); }
.feat-row:last-child { border-bottom: 0; }
.feat-lb { font-size: 12.5px; color: var(--ink-2); }
.feat-ex { margin-left: auto; font-size: 11px; color: var(--dim-2); max-width: 42%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
/* 常用开关（可点）：真开关用 ui.switch 的 .switch/.sw（见 styles.css），这里只加行状态 */
.feat-row .switch { margin-left: auto; }
.feat-row .feat-ex { margin-left: 0; }
.feat-row.pending { opacity: .62; }
.switch.busy { position: relative; }
.switch.busy::after {
  content: ""; position: absolute; right: -16px; top: 50%; margin-top: -6px;
  width: 10px; height: 10px; border-radius: 50%; border: 2px solid var(--panel-3);
  border-top-color: var(--acc); animation: spin .8s linear infinite;
}
.feat-row.ro .feat-ro { font-size: 10.5px; color: var(--dim-2); }
.ov-swfoot {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  padding: 10px 14px; border-top: 1px solid var(--line-soft);
}
.ov-swfoot .ov-note { margin: 0; flex: 1; min-width: 140px; }
.ov-switches header { flex-wrap: wrap; row-gap: 8px; }
.ov-switches header h2 { flex: none; white-space: nowrap; }
.ov-switches header .ov-stamp { order: 3; width: 100%; }
.ov-switches header .sp { margin-left: auto; }
.ov-switches header .sp select.inp { width: auto; min-width: 116px; max-width: 180px; }

/* 弹幕分布 */
.spark-axis { display: flex; justify-content: space-between; margin-top: 6px; font-size: 10.5px; color: var(--dim-2); font-family: var(--mono); }
.ov-note { margin: 8px 0 0; font-size: 11.5px; color: var(--dim-2); }

/* ── 对比度校正（styles.css 里 --dim-2 贴在 --panel/--bg-2 上只有 2.7~3.0:1，低于可读线）
   只覆盖外壳与总览用到的微标签；选择器特异性不低于 styles.css 的同名规则，且本文件在后加载。
   不动 styles.css 的调色板本身（那是 lead 的所有权）。 */
.top .crumbs,
.top .crumbs .cb-strong,
.navgroup > p,
.brand span,
.railfoot,
.login-note,
.empty-h,
.tbl th,
.cmdk,
.cmdk kbd,
.cmdk-item .meta,
.stat > span,
.card > header .sp,
.um-head .badge,
.ov-stamp,
.spark-axis,
.ov-legend,
.ov-note,
.rname small,
.ov-cell-stack small,
.attn-txt small,
.feat-ex { color: var(--dim); }
.top .crumb-sep { color: var(--dim-2); }
/* 「已停止」这类灰状态点也要看得清（styles.css 里用的是 --dim-2） */
.state.off { color: var(--dim); }

/* ── 响应式：1280 / 1024 / 860 / 390 ─────────────────────────── */
@media (max-width: 1180px) {
  .ov-queue .meter { width: 60px; }
}
@media (max-width: 1024px) {
  .cmdk { min-width: 0; }
  .cmdk > span { max-width: 132px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
}
@media (max-width: 860px) {
  :root { --rail-w: 244px; }
  .app { grid-template-columns: minmax(0, 1fr); }
  .rail {
    position: fixed; top: 0; left: 0; bottom: 0; width: var(--rail-w); z-index: 120;
    transform: translateX(-100%); transition: transform .18s ease-out; box-shadow: 0 0 60px -10px #000;
  }
  .app.rail-open .rail { transform: none; }
  .app.rail-open .rail-scrim { display: block; position: fixed; inset: 0; z-index: 110; background: rgba(4, 9, 13, .5); }
  .rail-toggle { display: inline-grid; }
  .view { padding: 14px 14px 40px; }
  .top { padding: 10px 14px; gap: 9px; }
  .crumbs { display: none; }
  .cmdk > span, .cmdk kbd { display: none; }
  .cmdk { padding: 6px 8px; }
}
@media (max-width: 620px) {
  /* 窄屏不挤表格：给足宽度让它在自己的滚动容器里横向滚，
     并锁住「状态 / 账号 / 队列 / 心跳」这几列不换行，
     否则中文会被拆成一字一行（390 宽实测过）。 */
  .ov-rack .tbl { min-width: 660px; }
  .ov-rack .tbl th, .ov-rack .tbl td { white-space: nowrap; }
  .ov-rack .tbl th:first-child, .ov-rack .tbl td:first-child { white-space: normal; }
  .ov-rack .tblwrap { -webkit-overflow-scrolling: touch; }
  .um-name { display: none; }
  .um-btn { padding: 4px; }
  .top .chip { font-size: 11px; padding: 5px 8px; }
  .card > header { flex-wrap: wrap; row-gap: 8px; }
  .card > header .sp { margin-left: 0; width: 100%; justify-content: space-between; }
  .ov-queue .meter { width: 48px; }
  .attn-row { align-items: flex-start; }
  .ov-note, .ov-legend { font-size: 11px; }
}
@media (max-width: 420px) {
  :root { --rail-w: 232px; }
  .view { padding: 12px 10px 36px; }
  .top { padding: 9px 10px; }
  .top .chip { max-width: 108px; overflow: hidden; text-overflow: ellipsis; }
  .feat-ex { display: none; }
  .login-card { padding: 20px 16px; }
}

</style>

</head>
<body>
<div id="app"><div class="spinner-wrap"><span class="spinner"></span><span>正在载入控制台…</span></div></div>
<div id="aya-toasts" class="toasts"></div>
<script>
/* ══ api.js ══ */
/* Ayabot WebUI v2 · API 封装
 * 归属：lead。其他人不要改这个文件；需要新接口请发消息。
 * 约定：全部请求带 credentials:'include'（走现有 cookie 会话）；
 *       401 抛 {code:401}，由 shell 切到登录态；其它错误抛 Error(message)。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  function qs(o) {
    var p = [];
    for (var k in o) {
      if (!o.hasOwnProperty(k)) continue;
      var v = o[k];
      if (v === undefined || v === null || v === '') continue;
      p.push(encodeURIComponent(k) + '=' + encodeURIComponent(v));
    }
    return p.length ? '?' + p.join('&') : '';
  }

  function err(message, code) {
    var e = new Error(message || '请求失败');
    if (code) e.code = code;
    return e;
  }

  function request(method, url, body) {
    var init = { method: method, credentials: 'include', headers: {} };
    if (body instanceof FormData) {
      init.body = body;
    } else if (body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }
    return fetch(url, init).then(function (res) {
      if (res.status === 401) throw err('登录已过期，请重新登录', 401);
      var ct = res.headers.get('content-type') || '';
      var parse = ct.indexOf('application/json') >= 0 ? res.json() : res.text();
      return parse.then(function (data) {
        if (!res.ok) {
          var msg = data && data.error ? data.error : 'HTTP ' + res.status;
          throw err(msg, res.status);
        }
        return data;
      }, function () {
        throw err('响应解析失败（HTTP ' + res.status + '）', res.status);
      });
    }, function () {
      throw err('网络不可达，请确认 WebUI 服务还在运行');
    });
  }

  AYA.api = {
    qs: qs,
    get: function (url, params) { return request('GET', url + qs(params || {})); },
    post: function (url, body) { return request('POST', url, body === undefined ? {} : body); },
    put: function (url, body) { return request('PUT', url, body === undefined ? {} : body); },
    del: function (url, body) { return request('DELETE', url, body); },
    upload: function (url, formData) { return request('POST', url, formData); },
    /** 下载类接口（导出、备份）：直接触发浏览器保存 */
    download: function (url, filename) {
      return fetch(url, { credentials: 'include' }).then(function (r) {
        if (!r.ok) throw err('导出失败 HTTP ' + r.status, r.status);
        return r.blob();
      }).then(function (blob) {
        var a = document.createElement('a');
        var obj = URL.createObjectURL(blob);
        a.href = obj;
        a.download = filename || 'download';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(obj); }, 4000);
      });
    }
  };
})();

/* ══ ui.js ══ */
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

/* ══ shell.js ══ */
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

/* ══ pages/accounts.js ══ */
/* Ayabot-Enhanced WebUI v2 · B站账号页（归属：res-dev）
 *
 * 接口：
 *   列表      GET    /api/bili_accounts                 → {accounts:[{uid,nickname,has_credential,linked_rooms:[{room_id,bot_name|room_name}]}]}
 *   扫码新增  POST   /api/bili_login/start              → {ok,session_id,qr_image,qr_url}
 *             GET    /api/bili_login/status?session_id= → {state:waiting|scanned|done|timeout|expired|error}
 *             POST   /api/bili_login/save               {session_id} → {ok,message|error}
 *   改昵称    POST   /api/bili_accounts/{uid}/nickname  {nickname} → {ok,nickname}
 *   凭证校验  POST   /api/bili_accounts/{uid}/verify    → {valid,error?}
 *   删除      DELETE /api/bili_accounts/{uid}           → {ok}（后端会解除所有房间关联）
 *
 * 破坏性操作只有「删除账号」，一律走二次确认，并写清会解除哪些房间的关联。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var POLL_MS = 2000; // 状态轮询间隔
  /* 扫码流程有两套接口，都能扫码，但落盘位置不同：
   *   account（主用）: POST /api/bili_accounts → GET /api/bili_accounts/status → POST /api/bili_accounts/save
   *                    凭据写进 accounts/<uid>/credential.json，登录后账号会出现在本页列表里。
   *   login（兜底）  : POST /api/bili_login/start → GET /api/bili_login/status → POST /api/bili_login/save
   *                    凭据写进 data/credential.json，是历史接口，仅在主接口不可用时兜一下。
   * 二维码硬超时：account 60 秒、login 沿用 B站 的 180 秒，倒计时按实际那套走。 */
  var FLOWS = {
    account: { start: '/api/bili_accounts', status: '/api/bili_accounts/status', save: '/api/bili_accounts/save', ttl: 60 },
    login: { start: '/api/bili_login/start', status: '/api/bili_login/status', save: '/api/bili_login/save', ttl: 180 }
  };

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;
    var drawer = null;

    var root = null;
    var accounts = [];
    var phase = 'loading';   // loading | ready | error
    var listErr = '';
    var verifyMap = {};      // uid → {state:'ok'|'bad'|'busy', text}
    var batch = null;        // 一键检测进度 {done, total}
    var poll = { on: false, session: '', left: 0, state: '', timer: 0 };

    /** 头像文字：中文取前 2 字（「夜航的备用号」→ 夜航），英文/数字取前 2 位 */
    function av(name) {
      var s = String(name || '').trim().replace(/^UID[:：]/i, '');
      if (!s) return '?';
      if (/^\d+$/.test(s)) return s.slice(-2);
      return /[\u4e00-\u9fa5]/.test(s) ? s.slice(0, 2) : s.slice(0, 2).toUpperCase();
    }

    /* ── 数据 ─────────────────────────────────────────────────── */
    function load() {
      phase = 'loading';
      listErr = '';
      render();
      return api.get('/api/bili_accounts').then(function (res) {
        accounts = (res && res.accounts) || [];
        phase = 'ready';
        render();
      }, function (e) {
        phase = 'error';
        listErr = errText(e);
        render();
      });
    }

    function errText(e) {
      if (!e) return '未知错误';
      return e.message || String(e);
    }

    /** ui.confirm 的 body 只吃字符串，这里要放 DOM（房间清单），所以用 dialog 自己拼危险确认 */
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
          h('h2', { text: 'B站账号' }),
          h('p', { class: 'res-sub', text: '机器人登录 B 站所用的凭据。一个账号可以同时被多个房间使用，删除前请确认没有房间还在用它。' })
        ]),
        h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', onclick: function () { load(); ui.toast('已刷新账号列表'); } }, [ui.svg('refresh', 15), '刷新']),
          h('button', {
            class: 'btn',
            disabled: !!(batch && batch.running) || phase !== 'ready' || !accounts.length,
            onclick: verifyAll
          }, [ui.svg('shield', 15), batch && batch.running ? ('验证中 ' + batch.done + '/' + batch.total) : '一键检测所有账号']),
          h('button', { class: 'btn primary', onclick: scanFlow }, [ui.svg('plus', 15), '扫码添加账号'])
        ])
      ]);
    }

    function stats() {
      var withCred = accounts.filter(function (a) { return a.has_credential; }).length;
      var rooms = {};
      accounts.forEach(function (a) {
        (a.linked_rooms || []).forEach(function (r) { rooms[String(r.room_id)] = 1; });
      });
      var used = Object.keys(rooms).length;
      var idle = accounts.filter(function (a) { return !(a.linked_rooms || []).length; }).length;
      return h('div', { class: 'grid g-4 res-stats' }, [
        stat('账号总数', ui.fmt.num(accounts.length), accounts.length ? '已保存在本机' : '还没有账号'),
        stat('凭证可用', ui.fmt.num(withCred), withCred === accounts.length ? '全部可用' : (accounts.length - withCred) + ' 个缺少凭证文件', withCred === accounts.length ? '' : 'warn'),
        stat('已关联房间', ui.fmt.num(used), used ? '被这些房间使用中' : '暂无房间使用'),
        stat('空闲账号', ui.fmt.num(idle), idle ? '未关联任何房间' : '没有空闲账号')
      ]);
    }

    function stat(label, value, note, kind) {
      return h('div', { class: 'stat' }, [
        h('span', { text: label }),
        h('b', { class: 'num', text: value }),
        h('i', { class: kind === 'warn' ? 'down' : '', text: note || '' })
      ]);
    }

    function listCard() {
      var card = h('div', { class: 'card' });
      card.appendChild(h('header', {}, [
        h('h3', { text: '账号列表' }),
        h('div', { class: 'sp' }, h('span', { class: 'muted', text: phase === 'ready' ? accounts.length + ' 个账号' : '' }))
      ]));
      if (batch && (batch.running || batch.total)) card.appendChild(batchStrip());
      var body;
      if (phase === 'loading') body = ui.skeleton(4);
      else if (phase === 'error') body = errState();
      else if (!accounts.length) body = emptyState();
      else body = h('div', { class: 'tblwrap acct-tbl' }, table());
      card.appendChild(body);
      return card;
    }

    /** 一键检测进度条：验证中 n/N + 有效/失效计数 */
    function batchStrip() {
      var b = batch;
      var pct = b.total ? Math.round((b.done / b.total) * 100) : 0;
      return h('div', { class: 'batch-strip' + (b.running ? ' on' : '') }, [
        h('span', { class: 'batch-k', text: b.running ? '验证中 ' + b.done + '/' + b.total : '检测完成 ' + b.total + ' 个' }),
        h('span', { class: 'meter batch-meter' }, h('i', { style: { width: pct + '%' } })),
        h('span', { class: 'batch-v' }, [
          h('span', { class: 'badge ok', text: '有效 ' + b.ok }),
          h('span', { class: 'badge bad', text: '失效 ' + b.bad })
        ])
      ]);
    }

    function errState() {
      return h('div', { class: 'empty' }, [
        h('div', { class: 'empty-ic' }, ui.svg('alert', 22)),
        h('p', { class: 'empty-t', text: '账号列表加载失败' }),
        h('p', { class: 'empty-h', text: listErr }),
        h('div', { class: 'btnrow' }, h('button', { class: 'btn primary', onclick: load }, [ui.svg('refresh', 15), '重试']))
      ]);
    }

    function emptyState() {
      return h('div', { class: 'empty' }, [
        h('div', { class: 'empty-ic' }, ui.svg('user', 22)),
        h('p', { class: 'empty-t', text: '还没有登录过 B站 账号' }),
        h('p', { class: 'empty-h', text: '扫码登录后，机器人才能发言、收发弹幕。登录凭据只保存在本机。' }),
        h('div', { class: 'btnrow' }, h('button', { class: 'btn primary', onclick: scanFlow }, [ui.svg('plus', 15), '扫码添加账号']))
      ]);
    }

    function table() {
      return ui.table([
        { label: '账号', render: nickCell },
        { label: '凭证', render: credCell },
        { label: '已关联房间', render: roomsCell },
        { label: '操作', align: 'right', render: opsCell }
      ], accounts);
    }

    function nickCell(a) {
      return h('div', { class: 'acct' }, [
        h('span', { class: 'acct-av', text: av(a.nickname || a.uid) }),
        h('div', { class: 'acct-txt' }, [
          h('b', { text: a.nickname || '未命名账号' }),
          h('span', { class: 'acct-id num', text: 'UID ' + a.uid }),
          // 窄屏会隐藏「凭证 / 已关联房间」两列，这里把同样的信息折叠进账号单元格
          h('span', { class: 'acct-meta' }, [
            credCell(a),
            h('span', { class: 'acct-meta-rooms', text: roomNames(a) || '未关联房间' })
          ])
        ])
      ]);
    }

    /** 关联房间名，逗号连成一行（窄屏折叠展示用） */
    function roomNames(a) {
      return (a.linked_rooms || []).map(function (r) {
        return String(r.room_name || r.bot_name || r.room_id);
      }).join('、');
    }

    function credCell(a) {
      var v = verifyMap[a.uid];
      var row = h('div', { class: 'cred-cell' });
      if (!a.has_credential) row.appendChild(ui.badge('缺少凭证', 'warn'));
      else if (v && v.state === 'ok') row.appendChild(ui.badge('有效', 'ok'));
      else if (v && v.state === 'bad') row.appendChild(ui.badge('失效', 'bad'));
      else if (v && v.state === 'busy') row.appendChild(ui.badge('检测中…', 'acc'));
      else row.appendChild(ui.badge('未验证', ''));   // 三态：有效 / 失效 / 未验证
      if (v && v.text) row.appendChild(h('span', { class: 'cred-note', text: v.text }));
      return row;
    }

    function roomsCell(a) {
      var rooms = a.linked_rooms || [];
      if (!rooms.length) return h('span', { class: 'dim2', text: '未关联' });
      return h('div', { class: 'chips' }, rooms.map(function (r) {
        var name = r.room_name || r.bot_name || r.room_id;
        return h('span', { class: 'chipmini', title: '房间 ' + r.room_id }, [
          ui.svg('rooms', 12),
          h('span', { text: String(name) })
        ]);
      }));
    }

    function opsCell(a) {
      return h('div', { class: 'btnrow ops-right' }, [
        h('button', { class: 'btn sm', onclick: function () { verify(a); } }, '校验'),
        h('button', { class: 'btn sm', onclick: function () { rename(a); } }, '改昵称'),
        h('button', { class: 'btn sm danger', onclick: function () { remove(a); } }, '删除')
      ]);
    }

    /* ── 单个账号操作 ─────────────────────────────────────────── */
    /** 单账号校验；返回 Promise<bool>（批量检测复用它） */
    function checkOne(a) {
      verifyMap[a.uid] = { state: 'busy', text: '' };
      render();
      return api.post('/api/bili_accounts/' + encodeURIComponent(a.uid) + '/verify').then(function (res) {
        var ok = !!(res && res.valid);
        verifyMap[a.uid] = { state: ok ? 'ok' : 'bad', text: ok ? 'B站 返回有效' : (res && res.error) || '凭证已失效，请重新扫码' };
        render();
        return ok;
      }, function (e) {
        verifyMap[a.uid] = { state: 'bad', text: errText(e) };
        render();
        return false;
      });
    }

    function verify(a) {
      checkOne(a).then(function (ok) {
        ui.toast(ok ? '凭证有效' : '凭证无效：' + (verifyMap[a.uid].text || ''), ok ? 'ok' : 'err');
      });
    }

    /** 一键检测：串行跑完所有账号，按钮上带 n/N 进度（逐个发请求，避免把 B站 接口打风控） */
    function verifyAll() {
      if (batch && batch.running) return;
      var list = accounts.slice();
      batch = { running: true, done: 0, total: list.length, ok: 0, bad: 0 };
      render();
      var i = 0;
      function step() {
        if (i >= list.length) {
          batch.running = false;
          var res = batch;
          render();
          ui.toast('检测完成：' + res.ok + ' 个有效 / ' + res.bad + ' 个失效', res.bad ? 'warn' : 'ok');
          return;
        }
        var a = list[i++];
        batch.done = i - 1;
        render();
        checkOne(a).then(function (ok) {
          if (ok) batch.ok++; else batch.bad++;
          batch.done = i;
          render();
          step();
        });
      }
      step();
    }

    function rename(a) {
      var inp = ui.input({ value: a.nickname || '', maxlength: 40, placeholder: '例如：路牌' });
      ui.dialog({
        title: '修改账号昵称',
        body: h('div', {}, [
          h('div', { class: 'dlgtext' }, h('p', { text: '昵称只用于后台显示，不影响 B站 账号本身。UID ' + a.uid + ' 不变。' })),
          ui.field('显示昵称', inp, '留空无法保存，最长 40 字')
        ]),
        okText: '保存',
        onOpen: function (dlg) { setTimeout(function () { inp.focus(); inp.select(); }, 40); }
      }).then(function (ok) {
        if (!ok) return;
        var name = String(inp.value || '').trim();
        if (!name) { ui.toast('昵称不能为空', 'warn'); return; }
        api.post('/api/bili_accounts/' + encodeURIComponent(a.uid) + '/nickname', { nickname: name }).then(function () {
          ui.toast('昵称已更新为「' + name + '」');
          load();
        }, function (e) { ui.toast('保存失败：' + errText(e), 'err'); });
      });
    }

    function remove(a) {
      var rooms = a.linked_rooms || [];
      var names = rooms.map(function (r) { return (r.room_name || r.bot_name || r.room_id) + '（' + r.room_id + '）'; });
      var body = h('div', { class: 'dlgtext' }, [
        h('p', {}, ['将删除账号 ', h('b', { text: a.nickname || a.uid }), ' （UID ' + a.uid + '）。']),
        rooms.length
          ? h('p', { class: 'danger-note', text: '影响：会解除下列 ' + rooms.length + ' 个房间与该账号的关联，这些房间将因缺少账号而无法正常启动：' })
          : h('p', { class: 'danger-note', text: '影响：该账号当前没有被任何房间关联，删除后仅移除本地凭据文件。' }),
        rooms.length ? h('ul', { class: 'danger-list' }, names.map(function (n) { return h('li', { text: n }); })) : null,
        h('p', { class: 'hint', text: '本地凭据文件会被一并删除，此操作不可撤销。需要恢复时只能重新扫码登录。' })
      ]);
      dangerConfirm('删除 B站 账号（不可撤销）', body, '确认删除').then(function (ok) {
        if (!ok) return;
        api.del('/api/bili_accounts/' + encodeURIComponent(a.uid)).then(function () {
          ui.toast('已删除账号 ' + (a.nickname || a.uid));
          load();
        }, function (e) { ui.toast('删除失败：' + errText(e), 'err'); });
      });
    }

    /* ── 扫码新增（抽屉 + 轮询 + 倒计时） ─────────────────────── */
    function scanFlow() {
      if (drawer) return;
      var state = { session: '', qrImg: '', qrUrl: '', left: FLOWS.login.ttl, ttl: FLOWS.login.ttl, phase: 'starting', msg: '正在向 B站 申请二维码…' };
      var bodyNode = h('div', { class: 'qr-wrap' });
      var timer = 0;

      stopPoll();
      function paint() { ui.clear(bodyNode); paintQr(bodyNode, state); }

      drawer = ui.drawer({
        title: '扫码添加 B站 账号',
        sub: '用手机 B站 App 扫码 → 在手机上确认登录',
        body: bodyNode,
        actions: [{ text: '关闭', onClick: function (close) { close(); } }],
        onClose: function () { cleanup(); }
      });
      paint();

      function cleanup() {
        stopPoll();
        if (timer) { clearInterval(timer); timer = 0; }
        drawer = null;
      }

      function stopPoll() {
        poll.on = false;
        if (poll.timer) { clearTimeout(poll.timer); poll.timer = 0; }
      }

      function countdown() {
        if (timer) clearInterval(timer);
        timer = setInterval(function () {
          if (state.phase === 'done' || state.phase === 'timeout' || state.phase === 'error') return;
          state.left = Math.max(0, state.left - 1);
          if (state.left === 0) { state.phase = 'timeout'; state.msg = '二维码已过期，请重新生成'; stopPoll(); }
          paint();
        }, 1000);
      }

      function start() {
        state.phase = 'starting';
        state.msg = '正在向 B站 申请二维码…';
        paint();
        api.post(FLOWS.account.start, {}).then(function (res) {
          if (!res || !res.session_id) throw new Error((res && res.error) || '未拿到会话');
          return { res: res, flow: FLOWS.account };
        }).catch(function (e) {
          // 主接口不可用时退回 /api/bili_login/*（同一套扫码，凭据落到 data/）。
          // 兜底也失败时，报「主接口的原始原因」——那才是真正该修的地方，
          // 不要用兜底接口的错误把主因盖掉。
          return api.post(FLOWS.login.start).then(function (res) {
            if (!res || !res.session_id) throw new Error((res && res.error) || '未拿到会话');
            return { res: res, flow: FLOWS.login };
          }).catch(function () {
            throw (e instanceof Error ? e : new Error(errText(e)));
          });
        }).then(function (r) {
          state.session = r.res.session_id;
          state.qrImg = r.res.qr_image || '';
          state.qrUrl = r.res.qr_url || '';
          state.ttl = r.flow.ttl;
          state.left = r.flow.ttl;
          state.flow = r.flow;
          state.phase = 'waiting';
          state.msg = '等待手机扫码';
          paint();
          countdown();
          nextPoll(400);
        }).catch(function (e) {
          state.phase = 'error';
          state.msg = '申请二维码失败：' + errText(e);
          paint();
        });
      }

      function nextPoll(delay) {
        if (state.phase === 'done' || state.phase === 'timeout' || state.phase === 'error' || !state.session) return;
        poll.on = true;
        poll.timer = setTimeout(pollOnce, delay === undefined ? POLL_MS : delay);
      }

      function pollOnce() {
        if (!poll.on || !state.session) return;
        var flow = state.flow || FLOWS.login;
        api.get(flow.status, { session_id: state.session }).then(function (res) {
          var st = (res && res.state) || 'waiting';
          if (st === 'waiting') { state.phase = 'waiting'; state.msg = '等待手机扫码'; }
          else if (st === 'scanned') { state.phase = 'scanned'; state.msg = '已扫码，请在手机上确认登录'; }
          else if (st === 'done') { state.phase = 'done'; state.msg = '扫码成功，可以保存凭据了'; }
          else if (st === 'timeout' || st === 'expired') { state.phase = 'timeout'; state.msg = '二维码已过期，请重新生成'; }
          else if (st === 'error') { state.phase = 'error'; state.msg = '查询状态出错：' + ((res && res.message) || '未知错误'); }
          paint();
          if (state.phase === 'waiting' || state.phase === 'scanned') nextPoll();
        }, function (e) {
          state.msg = '状态查询失败，正在重试（' + errText(e) + '）';
          paint();
          nextPoll(3000);
        });
      }

      function save() {
        if (state.phase !== 'done' || !state.session) return;
        state.msg = '正在保存凭据…';
        state.phase = 'saving';
        paint();
        var flow = state.flow || FLOWS.login;
        api.post(flow.save, { session_id: state.session }).then(function (res) {
          if (res && res.ok === false) { throw new Error((res && res.error) || '保存失败'); }
          ui.toast('凭据已保存' + (res && res.nickname ? '：' + res.nickname : ''));
          if (drawer) drawer.close();
          load();
        }, function (e) {
          state.phase = 'error';
          state.msg = '保存失败：' + errText(e);
          paint();
        });
      }

      function paintQr(box, s) {
        box.appendChild(h('div', { class: 'qr-frame' + (s.phase === 'done' ? ' ok' : '') }, [
          s.qrImg
            ? h('img', { class: 'qr-img', src: s.qrImg, alt: 'B站 登录二维码', width: 208, height: 208 })
            : h('div', { class: 'qr-ph' }, s.phase === 'starting' ? ui.spinner('申请中…') : ui.svg('alert', 26)),
          s.phase === 'done' ? h('div', { class: 'qr-done' }, ui.svg('check', 30)) : null
        ]));

        var side = h('div', { class: 'qr-side' });
        side.appendChild(h('div', { class: 'qr-state' }, [
          ui.badge(stateText(s.phase), stateKind(s.phase)),
          h('span', { class: 'qr-msg', text: s.msg })
        ]));
        side.appendChild(h('div', { class: 'qr-count' }, [
          h('span', { class: 'muted', text: '剩余有效时间' }),
          h('b', { class: 'num', text: mmss(s.left) }),
          h('span', { class: 'meter' }, h('i', { style: { width: Math.round((s.left / (s.ttl || 180)) * 100) + '%' } }))
        ]));
        side.appendChild(h('ol', { class: 'qr-steps' }, [
          h('li', { text: '打开手机 B站 App，进入「我的 → 扫一扫」' }),
          h('li', { text: '扫描左侧二维码，在手机上点击确认登录' }),
          h('li', { text: '状态变成「扫码成功」后，点下面的保存凭据' })
        ]));
        if (s.qrUrl) {
          side.appendChild(h('div', { class: 'qr-link' }, [
            h('span', { class: 'qr-link-k', text: '登录链接' }),
            h('code', { class: 'qr-link-v', text: s.qrUrl, title: s.qrUrl })
          ]));
        }
        side.appendChild(h('div', { class: 'btnrow' }, [
          h('button', {
            class: 'btn primary',
            disabled: s.phase !== 'done',
            onclick: save
          }, [ui.svg('check', 15), '保存凭据']),
          h('button', {
            class: 'btn',
            disabled: s.phase === 'starting' || s.phase === 'saving',
            onclick: start
          }, [ui.svg('refresh', 15), s.phase === 'timeout' || s.phase === 'error' ? '重新生成二维码' : '换一张二维码'])
        ]));
        if (s.phase === 'done') {
          side.appendChild(h('p', { class: 'fhint', text: '扫码结果保存在本机，不会上传到任何第三方服务。' }));
        }
        box.appendChild(side);
      }

      function stateText(p) {
        if (p === 'starting') return '申请中';
        if (p === 'waiting') return '等待扫码';
        if (p === 'scanned') return '已扫码待确认';
        if (p === 'done') return '扫码成功';
        if (p === 'saving') return '保存中';
        if (p === 'timeout') return '已过期';
        return '出错';
      }

      function stateKind(p) {
        if (p === 'done') return 'ok';
        if (p === 'scanned' || p === 'saving') return 'acc';
        if (p === 'timeout' || p === 'error') return 'bad';
        return '';
      }

      function mmss(sec) {
        var s = Math.max(0, Math.round(sec));
        var m = Math.floor(s / 60);
        return (m < 10 ? '0' + m : m) + ':' + (s % 60 < 10 ? '0' + (s % 60) : s % 60);
      }

      start();
    }

    return {
      html: '<div class="res-page"></div>',
      mount: function (node) {
        root = node;
        render();
        load();
      },
      unmount: function () { if (drawer) drawer.close(); }
    };
  }

  AYA.registerPage({
    key: 'accounts',
    label: 'B站账号',
    group: '资源',
    icon: 'user',
    order: 61,
    view: view
  });
})();

/* ══ pages/danmaku.js ══ */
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

/* ══ pages/overview.js ══ */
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

/* ══ pages/room-detail.js ══ */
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

/* ══ pages/rooms.js ══ */
/* Ayabot WebUI v2 · 房间机架（归属：rooms-dev）
 *
 * 接口（与 SPEC.md §3 一致）：
 *   列表    GET    /api/rooms
 *   新建    POST   /api/rooms   {anchor_uid,room_display_id,room_name,account_uid,llm_template,bot_template}
 *   启停    POST   /api/rooms/{id}/start · /stop · /restart
 *   删除    DELETE /api/rooms/{id}
 *   改名    POST   /api/rooms/{id}/config   {room_name}
 *   昵称    GET    /api/bilibili/user_info?mid=
 *   账号    GET    /api/bili_accounts
 *   模板    GET    /api/templates
 *
 * 注意：后端 POST /api/rooms 只认 anchor_uid / room_display_id / room_name / port，
 * 因此抽屉里选的账号与模板会在创建成功后补一次 POST /api/rooms/{id}/config 写入，
 * 失败只提示、不回滚房间。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  var FILTERS = [
    { key: 'all', label: '全部' },
    { key: 'running', label: '运行中' },
    { key: 'stopped', label: '已停止' },
    { key: 'attention', label: '需处理' }
  ];

  /* 机器人模板里允许回写的顶层键（后端 update_config_from_dict 认识的） */
  var CFG_KEYS = ['cooldown', 'rate_limit', 'features', 'keyword_reply', 'custom_fortunes', 'runtime', 'llm', 'web_ui'];

  function view(ctx) {
    var ui = (ctx && ctx.ui) || AYA.ui;
    var api = (ctx && ctx.api) || AYA.api;
    var h = ui.h;

    var root = null;
    var drawer = null;
    var tiles = [];      // 行内操作的按钮引用（用于禁用）
    var busy = {};       // room_id → 正在执行的操作
    var rooms = [];
    var phase = 'loading';   // loading | ready | error
    var listErr = '';
    var filter = 'all';

    /* ── 小工具 ───────────────────────────────────────────────── */
    function errText(e) { return (e && (e.message || String(e))) || '未知错误'; }

    function goRoom(id) {
      if (ctx && typeof ctx.go === 'function') { ctx.go('room', { id: String(id) }); return; }
      location.hash = '#room/' + encodeURIComponent(String(id));
    }

    function nameOf(r) { return r.room_name || r.bot_name || ('房间 ' + r.room_id); }

    /** 状态徽标的文案与色调（运行中 / 已停止 / 运行中·待登录 / 最近崩溃） */
    function status(r) {
      var running = r.status === 'running';
      if (running && r.auth_status === 'needs_login') {
        return { text: '运行中 · 待登录', cls: 'warn', note: r.auth_reason || 'B站凭证需要重新扫码' };
      }
      if (r.recent_crash) {
        var c = r.crash_info || {};
        return { text: '最近崩溃', cls: 'bad', note: (c.reason || '运行中异常退出') + (c.exit_code !== undefined ? '（退出码 ' + c.exit_code + '）' : '') };
      }
      if (running) return { text: '运行中', cls: 'live', note: r.status_note || '' };
      return { text: '已停止', cls: 'off idle', note: '' };
    }

    function match(r) {
      if (filter === 'running') return r.status === 'running';
      if (filter === 'stopped') return r.status !== 'running';
      if (filter === 'attention') return r.status === 'running' && r.auth_status === 'needs_login' || !!r.recent_crash;
      return true;
    }

    function visible() { return rooms.filter(match); }

    function count(key) {
      var old = filter; filter = key;
      var n = visible().length; filter = old;
      return n;
    }

    /* ── 数据 ─────────────────────────────────────────────────── */
    function load(silent) {
      if (!silent && !rooms.length) { phase = 'loading'; render(); }
      return api.get('/api/rooms').then(function (res) {
        rooms = (res && res.rooms) || [];
        phase = 'ready'; listErr = '';
        render();
      }, function (e) {
        if (!rooms.length) phase = 'error';
        listErr = errText(e);
        render();
      });
    }

    /** 启停重启：restart 会返回 {ok:false} 表示失败 */
    function doAction(r, kind) {
      var label = kind === 'restart' ? '重启' : kind === 'stop' ? '停止' : '启动';
      busy[r.room_id] = label;
      render();
      api.post('/api/rooms/' + encodeURIComponent(r.room_id) + '/' + kind, {}).then(function (res) {
        delete busy[r.room_id];
        if (res && res.ok === false) throw new Error('后端返回失败');
        ui.toast('已' + label + '：' + nameOf(r));
        load(true);
      }, function (e) {
        delete busy[r.room_id];
        render();
        ui.toast(label + '失败：' + errText(e), 'err');
      });
    }

    function doDelete(r) {
      ui.confirm({
        title: '删除房间 · ' + nameOf(r),
        body: '会先停掉机器人，然后连房间目录一起清掉：config.yaml、bot.log、送礼与弹幕统计数据都不再保留。',
        hint: '这一步不可撤销。只想暂停的话请用「停止」。',
        okText: '确认删除',
        danger: true
      }).then(function (ok) {
        if (!ok) return;
        busy[r.room_id] = '删除';
        render();
        api.del('/api/rooms/' + encodeURIComponent(r.room_id)).then(function () {
          delete busy[r.room_id];
          ui.toast('已删除房间：' + nameOf(r));
          load(true);
        }, function (e) {
          delete busy[r.room_id];
          render();
          ui.toast('删除失败：' + errText(e), 'err');
        });
      });
    }

    function doRename(r) {
      var inp = ui.input({ value: r.room_name || '', maxlength: 40, placeholder: '房间显示名' });
      ui.dialog({
        title: '改房间名',
        body: h('div', {}, [
          ui.field('房间名', inp, '只改后台里显示的名字，不影响直播间号与机器人配置。'),
          h('p', { class: 'rm-hint', text: '当前：' + nameOf(r) })
        ]),
        okText: '保存'
      }).then(function (v) {
        if (v !== true) return;
        var nm = String(inp.value || '').trim();
        if (!nm) { ui.toast('房间名不能为空', 'warn'); return; }
        if (nm === (r.room_name || '')) { ui.toast('房间名没有变化'); return; }
        api.post('/api/rooms/' + encodeURIComponent(r.room_id) + '/config', { room_name: nm }).then(function () {
          r.room_name = nm;
          ui.toast('已改名：' + nm);
          load(true);
        }, function (e) { ui.toast('改名失败：' + errText(e), 'err'); });
      });
    }

    function moreMenu(r) {
      var close = null;
      ui.dialog({
        title: '更多操作 · ' + nameOf(r),
        body: h('div', { class: 'rm-menu' }, [
          h('button', { class: 'btn wide', onclick: function () { close(false); goRoom(r.room_id); } }, [ui.svg('gauge', 15), '打开房间控制台']),
          h('button', { class: 'btn wide', onclick: function () { close(false); doRename(r); } }, [ui.svg('sliders', 15), '改房间名']),
          h('button', { class: 'btn wide danger', onclick: function () { close(false); doDelete(r); } }, [ui.svg('x', 15), '删除房间（清掉房间数据）'])
        ]),
        actions: false,
        onOpen: function (dlg, done) { close = done; }
      });
    }

    /* ── 新建房间抽屉 ─────────────────────────────────────────── */
    function openCreate() {
      var uidInp = ui.input({ type: 'number', min: '1', placeholder: '例如 13951554' });
      var nick = h('span', { text: '填好 UID 后离开输入框会自动查昵称' });
      var found = h('div', { class: 'rm-found' }, [ui.svg('user', 14), nick]);
      var ridInp = ui.input({ type: 'number', min: '1', placeholder: '例如 22758799' });
      var nameInp = ui.input({ maxlength: 40, placeholder: '留空则用主播昵称' });
      var acctSel = ui.select([{ value: '', label: '暂不绑定（稍后可在配置里选）' }], '');
      var llmSel = ui.select([{ value: '', label: '不使用模板' }], '');
      var botSel = ui.select([{ value: '', label: '不使用模板' }], '');
      var msg = h('p', { class: 'rm-hint', text: '' });
      var anchorName = '';
      var llmMap = {}, botMap = {};

      var body = h('div', { class: 'rm-form' }, [
        ui.field('主播 UID', uidInp, 'B站用户 UID，创建后不可改'),
        found,
        ui.field('直播间号', ridInp, '房间目录与端口都按它生成，创建后不可改'),
        ui.field('房间名', nameInp, '留空则自动取主播昵称'),
        ui.field('机器人账号', acctSel, '来自「B站账号」页，可以留空'),
        ui.field('AI 模板', llmSel, '决定人设与模型参数，来自「回复模板」页'),
        ui.field('机器人模板', botSel, '决定开关与限流等预设'),
        msg
      ]);

      drawer = ui.drawer({
        title: '新建房间',
        sub: '创建后可以在「房间控制台」继续细调',
        body: body,
        actions: [
          { text: '取消', onClick: function (c) { c(); } },
          { text: '创建房间', primary: true, onClick: function (c) { submit(c); } }
        ]
      });

      function fill(sel, opts) {
        ui.clear(sel);
        opts.forEach(function (o) { sel.appendChild(h('option', { value: o.value, text: o.label })); });
      }

      uidInp.addEventListener('blur', function () {
        var mid = String(uidInp.value || '').trim();
        if (!mid) { found.className = 'rm-found'; nick.textContent = '填好 UID 后离开输入框会自动查昵称'; return; }
        found.className = 'rm-found';
        nick.textContent = '正在查询昵称…';
        api.get('/api/bilibili/user_info', { mid: mid }).then(function (res) {
          if (res && res.code !== undefined && res.code !== 0) throw new Error(res.message || 'B站没有返回这个人');
          var nm = (res && (res.name || res.nickname)) ||
            (res && res.data && res.data.card && res.data.card.name) || '';
          if (!nm) throw new Error('没有取到昵称');
          anchorName = nm;
          found.className = 'rm-found ok';
          nick.textContent = '主播昵称：' + nm;
          if (!nameInp.value) nameInp.placeholder = nm;
        }, function (e) {
          found.className = 'rm-found bad';
          nick.textContent = '查询失败：' + errText(e) + '（不填房间名也行，后端创建时会再试一次）';
        });
      });

      api.get('/api/bili_accounts').then(function (res) {
        var list = (res && res.accounts) || [];
        if (!list.length) return;
        fill(acctSel, [{ value: '', label: '暂不绑定（稍后可在配置里选）' }].concat(list.map(function (a) {
          return { value: String(a.uid), label: (a.nickname || a.uid) + (a.has_credential ? '' : '（缺凭证）') };
        })));
      }, function () { /* 账号列表拿不到就不阻塞建房 */ });

      api.get('/api/templates').then(function (res) {
        var llm = (res && (res.llm_templates || res.llm)) || [];
        var bot = (res && (res.bot_templates || res.bot)) || [];
        if (llm.length) {
          fill(llmSel, [{ value: '', label: '不使用模板' }].concat(llm.map(function (t, i) {
            var v = 'llm-' + i;
            llmMap[v] = t.config || t.data || t;
            return { value: v, label: t.name || ('模板 ' + (i + 1)) };
          })));
        }
        if (bot.length) {
          fill(botSel, [{ value: '', label: '不使用模板' }].concat(bot.map(function (t, i) {
            var v = 'bot-' + i;
            botMap[v] = t.config || t.data || t;
            return { value: v, label: t.name || ('模板 ' + (i + 1)) };
          })));
        }
      }, function () { /* 模板库拿不到也不阻塞 */ });

      /** 账号 / 模板回写：后端建房接口不认这些字段，所以补一次 config */
      function applyExtras(id, payload) {
        var patch = {};
        if (payload.account_uid) patch.account_uid = payload.account_uid;
        if (payload.llm_template && llmMap[payload.llm_template]) patch.llm = llmMap[payload.llm_template];
        var bot = payload.bot_template && botMap[payload.bot_template];
        if (bot) CFG_KEYS.forEach(function (k) { if (bot[k] !== undefined && bot[k] !== null) patch[k] = bot[k]; });
        if (!Object.keys(patch).length) return Promise.resolve('');
        return api.post('/api/rooms/' + encodeURIComponent(id) + '/config', patch).then(function () {
          return '';
        }, function (e) {
          return '账号 / 模板没写进去（' + errText(e) + '），可以到房间控制台再设';
        });
      }

      function submit(close) {
        var anchor = String(uidInp.value || '').trim();
        var rid = String(ridInp.value || '').trim();
        if (!anchor) { msg.textContent = '请填写主播 UID'; uidInp.focus(); return; }
        if (!rid) { msg.textContent = '请填写直播间号'; ridInp.focus(); return; }
        var payload = {
          anchor_uid: Number(anchor) || anchor,
          room_display_id: Number(rid) || rid,
          room_name: String(nameInp.value || '').trim() || anchorName || '',
          account_uid: acctSel.value || '',
          llm_template: llmSel.value || '',
          bot_template: botSel.value || ''
        };
        msg.textContent = '正在创建…';
        api.post('/api/rooms', payload).then(function (res) {
          var newId = String((res && (res.room_id || res.room_display_id)) || rid);
          return applyExtras(newId, payload).then(function (warn) {
            close();
            ui.toast('房间已创建：' + (payload.room_name || newId) + (warn ? '（' + warn + '）' : ''), warn ? 'warn' : 'ok');
            load(true);
          });
        }, function (e) { msg.textContent = '创建失败：' + errText(e); });
      }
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
      return h('div', { class: 'rm-head' }, [
        h('div', {}, [
          h('h2', { text: '房间机架' }),
          h('p', { class: 'rm-sub', text: '所有房间的启停与健康状态。点一行进房间控制台；删除会连同房间的配置与统计数据一起清掉。' })
        ]),
        h('div', { class: 'btnrow' }, [
          h('button', { class: 'btn', onclick: function () { load(); } }, [ui.svg('refresh', 15), '刷新']),
          h('button', { class: 'btn primary', onclick: openCreate }, [ui.svg('plus', 15), '新建房间'])
        ])
      ]);
    }

    function stat(label, value, note, bad) {
      return h('div', { class: 'stat' }, [
        h('span', { text: label }),
        h('b', { class: 'num', text: value }),
        h('i', { class: bad ? 'down' : '', text: note || '' })
      ]);
    }

    function stats() {
      var running = 0, login = 0, crash = 0, live = 0;
      rooms.forEach(function (r) {
        var hb = r.heartbeat || {};
        if (r.status === 'running') {
          running++;
          if (hb.live_status === 1) live++;
          if (r.auth_status === 'needs_login') login++;
        }
        if (r.recent_crash) crash++;
      });
      return h('div', { class: 'grid g-4 rm-stats' }, [
        stat('房间总数', ui.fmt.num(rooms.length), rooms.length ? '磁盘上已配置' : '还没有房间'),
        stat('运行中', ui.fmt.num(running), running ? (live + ' 个正在直播') : (rooms.length ? '全部已停止' : '—')),
        stat('待登录', ui.fmt.num(login), login ? '需要重新扫码登录' : '凭证状态正常', login > 0),
        stat('最近崩溃', ui.fmt.num(crash), crash ? '15 分钟内有崩溃记录' : '15 分钟内无异常', crash > 0)
      ]);
    }

    function listCard() {
      var card = h('div', { class: 'card' });
      var seg = h('div', { class: 'seg' });
      FILTERS.forEach(function (f) {
        seg.appendChild(h('button', {
          class: filter === f.key ? 'on' : '',
          text: f.label + ' ' + count(f.key),
          onclick: function () { filter = f.key; render(); }
        }));
      });
      card.appendChild(h('header', {}, [
        h('h3', { text: '房间列表' }),
        h('div', { class: 'sp' }, seg)
      ]));

      if (phase === 'loading' && !rooms.length) card.appendChild(ui.skeleton(5));
      else if (phase === 'error' && !rooms.length) card.appendChild(errState());
      else if (!rooms.length) card.appendChild(emptyState());
      else if (!visible().length) card.appendChild(ui.empty('这个筛选下没有房间', '当前筛选：' + filterLabel(), h('button', {
        class: 'btn sm', text: '看全部', onclick: function () { filter = 'all'; render(); }
      })));
      else card.appendChild(h('div', { class: 'tblwrap' }, tbl()));
      return card;
    }

    function filterLabel() {
      for (var i = 0; i < FILTERS.length; i++) if (FILTERS[i].key === filter) return FILTERS[i].label;
      return filter;
    }

    function errState() {
      return h('div', { class: 'empty' }, [
        h('div', { class: 'empty-ic' }, ui.svg('alert', 22)),
        h('p', { class: 'empty-t', text: '房间列表加载失败' }),
        h('p', { class: 'empty-h', text: listErr }),
        h('button', { class: 'btn sm', onclick: function () { load(); } }, [ui.svg('refresh', 14), '重试'])
      ]);
    }

    function emptyState() {
      return ui.empty('还没有房间', '把第一个机器人接进来：填 B站主播 UID 和直播间号就行。',
        h('button', { class: 'btn primary', onclick: openCreate }, [ui.svg('plus', 15), '＋ 新建房间']));
    }

    function tbl() {
      var t = h('table', { class: 'tbl clickable' });
      var tr = h('tr');
      [
        { label: '房间', w: '25%' },
        { label: '状态', w: '16%' },
        { label: '机器人账号', w: '16%' },
        { label: '心跳', w: '12%' },
        { label: '队列', w: '13%' },
        { label: '操作', w: '18%', right: true }
      ].forEach(function (c) {
        tr.appendChild(h('th', { style: c.w ? { width: c.w } : null, class: c.right ? 'ta-r' : '', text: c.label }));
      });
      t.appendChild(h('thead', {}, tr));
      var tb = h('tbody');
      visible().forEach(function (r) { tb.appendChild(row(r)); });
      t.appendChild(tb);
      return t;
    }

    function row(r) {
      var s = status(r);
      var hb = r.heartbeat || {};
      var tr = h('tr', { onclick: function () { goRoom(r.room_id); } });

      tr.appendChild(h('td', {}, h('div', { class: 'rm-room' }, [
        h('b', { text: nameOf(r) }),
        h('span', { text: 'UID ' + (r.anchor_uid || '—') + ' · 端口 ' + (r.port || '—') + ' · ID ' + r.room_id })
      ])));

      var stCell = h('td', {}, h('span', { class: 'state ' + s.cls, text: s.text }));
      if (s.note) stCell.appendChild(h('div', { class: 'rm-hb' }, h('span', { text: s.note })));
      tr.appendChild(stCell);

      tr.appendChild(h('td', {}, h('div', { class: 'rm-acct' }, [
        h('span', { style: { fontFamily: 'var(--sans)', color: 'var(--ink-2)', fontSize: '12.5px' }, text: r.account_nick || (r.account_uid ? '未命名账号' : '未绑定') }),
        r.account_uid ? h('span', { text: String(r.account_uid).slice(0, 6) + '…' + String(r.account_uid).slice(-4) }) : null
      ])));

      var hbCell = h('td', {}, h('div', { class: 'rm-hb' }, [
        h('span', { style: { fontFamily: 'var(--sans)', color: 'var(--ink-2)', fontSize: '12px' }, text: r.status === 'running' && hb.ts ? ui.fmt.ago(r.heartbeat_age) : '—' }),
        hb.live_status === 1 ? ui.badge('直播中', 'ok') : (hb.live_status === 0 ? h('span', { text: '未开播' }) : null)
      ]));
      tr.appendChild(hbCell);

      var queued = Number(hb.queued || 0);
      var maxQ = Number((r.rate_limit && r.rate_limit.max_queue_size) || 50) || 50;
      tr.appendChild(h('td', {}, h('div', { class: 'rm-queue' }, [
        h('span', { class: 'meter' }, h('i', { style: { width: Math.min(100, Math.round(queued / maxQ * 100)) + '%' } })),
        h('b', { class: 'num', style: { fontSize: '11.5px', color: 'var(--ink-2)' }, text: queued + '/' + maxQ })
      ])));

      var acts = h('div', { class: 'rm-acts' });
      if (busy[r.room_id]) {
        acts.appendChild(h('span', { class: 'muted', text: busy[r.room_id] + '中…' }));
      } else {
        function b(label, cls, fn) {
          return h('button', {
            class: 'btn sm ' + (cls || ''), text: label,
            onclick: function (e) { e.stopPropagation(); fn(); }
          });
        }
        if (r.status === 'running') {
          acts.appendChild(b('重启', 'ghost', function () { doAction(r, 'restart'); }));
          acts.appendChild(b('停止', 'ghost', function () { doAction(r, 'stop'); }));
        } else {
          acts.appendChild(b('启动', 'primary', function () { doAction(r, 'start'); }));
        }
        acts.appendChild(b('控制台', '', function () { goRoom(r.room_id); }));
        acts.appendChild(h('button', {
          class: 'icon-btn rm-more', 'aria-label': '更多操作', title: '更多操作',
          onclick: function (e) { e.stopPropagation(); moreMenu(r); }
        }, ui.svg('more', 16)));
      }
      tr.appendChild(h('td', {}, acts));
      return tr;
    }

    return {
      html: '<div class="rm-page"></div>',
      mount: function (node) {
        root = node;
        render();
        load();
      },
      unmount: function () { if (drawer) { drawer.close(); drawer = null; } }
    };
  }

  AYA.registerPage({
    key: 'rooms',
    label: '房间机架',
    group: '监控',
    icon: 'rooms',
    order: 20,
    view: view
  });
})();

/* ══ pages/settings.js ══ */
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

/* ══ pages/system.js ══ */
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
          ? '不限制（默认）'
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
          maxMissing ? '接口没返回该字段；程序默认不限制条数'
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

/* ══ pages/templates.js ══ */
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

/* ══ pages/users.js ══ */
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

</script>
</body>
</html>
"""
