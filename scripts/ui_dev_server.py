"""静态预览服务 + /api 反向代理（仅供开发自测）。

为什么需要它：UI 源码目录 app/web/ui_v2_src/ 里 index.html 带 `<!--CSS-->` / `<!--JS-->`
两个占位符，直接当静态文件 serve 出去**不会**被替换，页面等于白墙（踩过）。
所以这里在每次请求时按与 scripts/build_ui_v2.py 相同的规则即时拼装：
读源码目录里当前的文件，替换占位符再吐给浏览器 —— 于是「改源码 → 刷新即见」，
不需要每次都跑构建，也不需要自建预览壳。

同时把 /api/* 透明转发到真后端，预览页 = 真数据 + 真 cookie 会话。

用法:
    # 先起后端（另一个终端 / 后台作业）
    python scripts/preview_v2.py 19896
    # 再起这个
    python scripts/ui_dev_server.py 8899 19896

打开 http://127.0.0.1:8899/index.html?live=1
（?live=1 = 关掉 index.html 里的内存 mock，走真实接口）

只用标准库，不需要额外依赖。
"""
from __future__ import annotations

import sys
import urllib.error
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVE_DIR = ROOT / "app" / "web" / "ui_v2_src"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8899
BACKEND = "http://127.0.0.1:" + (sys.argv[2] if len(sys.argv) > 2 else "19896")

HOP_BY_HOP = {"connection", "keep-alive", "transfer-encoding", "upgrade", "content-encoding", "content-length"}


def compose_index() -> bytes:
    """按构建脚本同样的顺序内联 CSS/JS，让源码目录可以直接在浏览器里跑。

    ⚠️ **必须读原始模板 `index.html`，不能读 `index.dev.html`**（踩过，静默失效）：
    `index.dev.html` 是 build_ui_v2.py 产出的**已展开快照**（`<!--CSS-->`/`<!--JS-->`
    早已被替换掉），拿它来 `replace()` 是**静默空操作** —— 不报错、返回 200、
    内容却永远停在上次构建那一刻，「改源码刷新即见」直接失效。
    所以这里读带占位符的模板，并把 `<!--MOCK-ONLY-->` 段保留下来（开发要它喂假数据）。
    """
    html = (SERVE_DIR / "index.html").read_text(encoding="utf-8")

    # 守卫：模板必须真的有占位符，否则说明读错了文件（宁可报错也别静默给旧内容）
    missing = [m for m in ("<!--CSS-->", "<!--JS-->") if m not in html]
    if missing:
        raise RuntimeError(
            "index.html 缺少占位符 %s —— 开发预览无法拼装（是不是误读了已展开的 index.dev.html？）"
            % "、".join(missing)
        )

    css_files = ["styles.css"]
    styles_dir = SERVE_DIR / "styles"
    if styles_dir.exists():
        css_files += sorted(p.name for p in styles_dir.glob("*.css"))
    css = ["<style>"]
    for name in css_files:
        p = SERVE_DIR / name if name == "styles.css" else styles_dir / name
        if p.exists():
            css.append("/* == %s == */\n%s" % (name, p.read_text(encoding="utf-8")))
    css.append("</style>")

    js_files = ["api.js", "ui.js", "shell.js"]
    pages_dir = SERVE_DIR / "pages"
    if pages_dir.exists():
        js_files += ["pages/" + p.name for p in sorted(pages_dir.glob("*.js"))]
    js = ["<script>"]
    for name in js_files:
        p = SERVE_DIR / name
        if p.exists():
            js.append("/* == %s == */\n%s" % (name, p.read_text(encoding="utf-8")))
        else:
            print("[ui-dev] 跳过尚未写出的模块: %s" % name, flush=True)
    js.append("</script>")

    html = html.replace("<!--CSS-->", "\n".join(css), 1).replace("<!--JS-->", "\n".join(js), 1)
    # 源码壳里 favicon 写的是占位符 /__ICON__（构建时替换成 /icon-192.png），
    # 预览时直接指到本服务自己的图标路由，避免控制台刷 404。
    html = html.replace("/__ICON__", "/favicon.ico")
    return html.encode("utf-8")


def dev_session_token() -> str:
    """开发便利：如果 .preview/token.txt 里有会话 token，就给浏览器注入同名 cookie。

    为什么需要：浏览器预览时要在真后端登录一次 cookie 才生效；但自动化截图每次都是全新
    profile，登录态不好带过来。这里允许把 token 落到文件里，dev server 直接替浏览器设置
    cookie，省掉每轮手动登录。**只在本机预览脚本里这么做**，生产代码（server.py）不涉及。

    注意：**每次请求都重读**这个文件（不要再改成模块级读一次）——之前就是启动时读一次，
    导致「写了新 token 却不生效、非要重启 dev server」，坑过一次。
    """
    p = ROOT / ".preview" / "token.txt"
    if not p.exists():
        return ""
    try:
        return p.read_text(encoding="utf-8").strip()
    except Exception:  # noqa: BLE001
        return ""


class Handler(SimpleHTTPRequestHandler):
    server_version = "ayabot-dev/1.0"

    def end_headers(self):
        tok = dev_session_token()   # 每请求重读，改了文件立即生效
        if tok and "session=" not in (self.headers.get("Cookie") or ""):
            self.send_header("Set-Cookie", "session=%s; Path=/; SameSite=Lax" % tok)
        super().end_headers()

    def log_message(self, fmt, *args):  # 安静一点
        if "/api/" in (self.path or ""):
            sys.stderr.write("[proxy] %s\n" % (self.path,))

    def _proxy(self, method: str) -> None:
        url = BACKEND + self.path
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None

        req = urllib.request.Request(url, data=body, method=method)
        for k, v in self.headers.items():
            if k.lower() in HOP_BY_HOP or k.lower() == "host":
                continue
            req.add_header(k, v)

        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = resp.read()
                status = resp.status
                headers = dict(resp.headers)
        except urllib.error.HTTPError as e:
            payload = e.read()
            status = e.code
            headers = dict(e.headers)
        except Exception as exc:  # noqa: BLE001
            payload = ('{"error":"proxy failed: %s"}' % exc).encode("utf-8")
            status = 502
            headers = {"Content-Type": "application/json"}

        self.send_response(status)
        for k, v in headers.items():
            if k.lower() in HOP_BY_HOP:
                continue
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _serve_index(self) -> None:
        try:
            data = compose_index()
        except Exception as exc:  # noqa: BLE001
            data = ("<!DOCTYPE html><meta charset='utf-8'><body style='font-family:sans-serif;padding:30px'>"
                    "<h1>拼装 index.html 失败</h1><pre>%s</pre></body>" % exc).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _serve_icon(self) -> None:
        icon = ROOT / "figs" / "icon-192.png"
        if not icon.exists():
            icon = ROOT / "figs" / "icon-web.png"
        if icon.exists():
            data = icon.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(204)
            self.end_headers()

    def do_GET(self):
        path = (self.path or "/").split("?")[0]
        if path.startswith("/api/"):
            return self._proxy("GET")
        if path in ("/", "/index.html", "/v2"):
            return self._serve_index()
        if path == "/__probe":
            data = PROBE_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/__census":
            data = PROBE2_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return
        if path in ("/icon-192.png", "/favicon.ico"):
            return self._serve_icon()
        return super().do_GET()

    def do_POST(self):
        if self.path.startswith("/api/"):
            return self._proxy("POST")
        self.send_error(405)

    def do_PUT(self):
        if self.path.startswith("/api/"):
            return self._proxy("PUT")
        self.send_error(405)

    def do_DELETE(self):
        if self.path.startswith("/api/"):
            return self._proxy("DELETE")
        self.send_error(405)


PROBE_HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>probe</title>
<style>
 body{font:12px/1.5 Consolas,monospace;background:#0B1116;color:#E6EDF3;margin:0;padding:12px}
 iframe{width:1200px;height:520px;border:1px solid #22303C;border-radius:8px;background:#0B1116}
 h3{font-size:12px;color:#5EEAD4;margin:0 0 6px}
 pre{white-space:pre-wrap;background:#131C23;border:1px solid #22303C;border-radius:8px;padding:10px;margin:8px 0 14px}
 .ok{color:#3FD68C}.bad{color:#F2675F}.warn{color:#F5B942}
</style></head><body>
<h3>① 页面内 fetch 调用记录（点按钮后看这里）</h3><pre id="log">waiting…</pre>
<h3>② 探针结果</h3><pre id="out">running…</pre>
<iframe id="f" src="/index.html?live=1#/rooms"></iframe>
<script>
var lines = [], out = document.getElementById('out'), log = document.getElementById('log');
function say(s, cls){ lines.push(s); log.innerHTML = lines.slice(-18).join('\\n'); }
setTimeout(function () {
  var w, d, r = [];
  try { w = document.getElementById('f').contentWindow; d = document.getElementById('f').contentDocument; }
  catch (e) { out.textContent = '无法访问 iframe: ' + e.message; return; }

  // 拦 fetch，记录所有 /api 调用（含方法/URL/状态）
  try {
    var of = w.fetch;
    w.fetch = function (u, init) {
      var m = ((init && init.method) || 'GET').toUpperCase();
      var p = String(u);
      say('→ ' + m + ' ' + p);
      return of.apply(w, arguments).then(function (res) {
        say('← ' + res.status + ' ' + p);
        return res;
      }, function (err) {
        say('✗ ' + p + ' — ' + err.message, 'bad');
        throw err;
      });
    };
  } catch (e) { r.push('无法挂钩 fetch: ' + e.message); }

  // 找到「停止」/「删除」按钮，报告它们的几何与层级
  var btns = [].slice.call(d.querySelectorAll('.rm-acts button'));
  r.push('页面上 .rm-acts 按钮数 = ' + btns.length);
  btns.forEach(function (b, i) {
    var rc = b.getBoundingClientRect();
    var cx = rc.left + rc.width / 2, cy = rc.top + rc.height / 2;
    var hit = d.elementFromPoint(cx, cy);
    r.push('  [' + i + '] "' + (b.textContent || '').trim() + '" rect=' +
      Math.round(rc.left) + ',' + Math.round(rc.top) + ' ' + Math.round(rc.width) + 'x' + Math.round(rc.height) +
      ' | elementFromPoint = ' + (hit ? hit.tagName + '.' + (hit.className || '') : 'null') +
      ' | 命中自身? ' + (hit === b || (hit && b.contains(hit)) ? 'YES' : 'NO'));
  });

  // 直接派发一次真实点击，看有没有 /api 调用
  var stop = btns.filter(function (b) { return /停止/.test(b.textContent); })[0];
  var start = btns.filter(function (b) { return /启动/.test(b.textContent); })[0];
  var target = stop || start;
  if (target) {
    r.push('');
    r.push('>>> 对 "' + (target.textContent || '').trim() + '" 派发 click');
    lines = [];
    try { target.click(); } catch (e) { r.push('click 抛错: ' + e.message); }
  } else {
    r.push('');
    r.push('>>> 没找到 停止/启动 按钮');
  }
  setTimeout(function () {
    r.push('派发后 /api 调用条数 = ' + lines.filter(function (x) { return x.indexOf('→') === 0; }).length);

    // 第二段：验证「⋯」菜单 → 删除房间 这条链路
    r.push('');
    r.push('=== 第二段：⋯ 菜单 → 删除房间 ===');
    var more = d.querySelector('.rm-acts .rm-more');
    if (!more) { r.push('没找到 .rm-more'); out.textContent = r.join('\\n'); return; }
    r.push('找到 .rm-more，派发 click');
    try { more.click(); } catch (e) { r.push('.rm-more click 抛错: ' + e.message); }
    setTimeout(function () {
      var dlg = d.querySelector('.ovl .dlg');
      r.push('弹出层存在? ' + (dlg ? 'YES' : 'NO'));
      if (dlg) {
        var items = [].slice.call(dlg.querySelectorAll('.rm-menu button, .dlgfoot button'));
        r.push('弹层内按钮: ' + items.map(function (b) { return '"' + (b.textContent || '').trim() + '"'; }).join(' / '));
        var del = items.filter(function (b) { return /删除房间/.test(b.textContent); })[0];
        if (del) {
          var rc2 = del.getBoundingClientRect();
          var hit2 = d.elementFromPoint(rc2.left + rc2.width / 2, rc2.top + rc2.height / 2);
          r.push('删除按钮 rect=' + Math.round(rc2.left) + ',' + Math.round(rc2.top) + ' ' +
            Math.round(rc2.width) + 'x' + Math.round(rc2.height) + ' | 命中自身? ' +
            (hit2 === del || (hit2 && del.contains(hit2)) ? 'YES' : 'NO (hit=' + (hit2 ? hit2.tagName + '.' + hit2.className : 'null') + ')'));
          r.push('>>> 对「删除房间」派发 click');
          try { del.click(); } catch (e) { r.push('del.click 抛错: ' + e.message); }
          setTimeout(function () {
            var dlg2 = d.querySelectorAll('.ovl .dlg');
            r.push('点击后弹层数量 = ' + dlg2.length);
            var last = dlg2[dlg2.length - 1];
            if (last) r.push('最上层弹层标题 = "' + (last.querySelector('h3') ? last.querySelector('h3').textContent : '?') + '"');
            r.push('期间 /api 调用: ' + lines.filter(function (x) { return x.indexOf('→') === 0; }).join(' | '));
            out.textContent = r.join('\\n');
          }, 1800);
        } else {
          r.push('弹层里没有「删除房间」按钮');
          out.textContent = r.join('\\n');
        }
      } else {
        r.push('.rm-more 点了没弹层 — 期间 /api 调用: ' + lines.filter(function (x) { return x.indexOf('→') === 0; }).join(' | '));
        out.textContent = r.join('\\n');
      }
    }, 1600);
    // 第三段：用「真实鼠标事件序列」而不是 .click()，复现用户手点
    r.push('');
    r.push('=== 第三段：真实 mousedown/mouseup/click 序列（模拟手点）===');
    var del2 = d.querySelector('.ovl .dlg .rm-menu button.danger') ||
               [].slice.call(d.querySelectorAll('.ovl .dlg button')).filter(function (b) { return /删除房间/.test(b.textContent); })[0];
    if (!del2) { r.push('找不到删除按钮'); out.textContent = r.join('\\n'); return; }
    var rc3 = del2.getBoundingClientRect();
    var px = Math.round(rc3.left + rc3.width / 2), py = Math.round(rc3.top + rc3.height / 2);
    r.push('目标中心 = ' + px + ',' + py);
    // 先关掉上一段留下的框，重新打开菜单
    var x1 = d.querySelector('.ovl .dlg header .icon-btn'); if (x1) x1.click();
    setTimeout(function () {
      var more2 = d.querySelector('.rm-acts .rm-more'); more2.click();
      setTimeout(function () {
        var del3 = [].slice.call(d.querySelectorAll('.ovl .dlg button')).filter(function (b) { return /删除房间/.test(b.textContent); })[0];
        if (!del3) { r.push('重开后找不到删除按钮'); out.textContent = r.join('\\n'); return; }
        var b3 = del3.getBoundingClientRect();
        px = Math.round(b3.left + b3.width / 2); py = Math.round(b3.top + b3.height / 2);
        var hit3 = d.elementFromPoint(px, py);
        r.push('重开后 目标中心=' + px + ',' + py + ' elementFromPoint=' + (hit3 ? hit3.tagName + '.' + hit3.className : 'null') + ' 命中自身? ' + (hit3 === del3 || (hit3 && del3.contains(hit3)) ? 'YES' : 'NO'));
        lines = [];
        var mk = function (type) { return new w.MouseEvent(type, { bubbles: true, cancelable: true, clientX: px, clientY: py, button: 0, view: w }); };
        var seq = [];
        try { del3.dispatchEvent(mk('mousedown')); seq.push('mousedown'); } catch (e) { seq.push('mousedown✗' + e.message); }
        try { del3.dispatchEvent(mk('mouseup')); seq.push('mouseup'); } catch (e) { seq.push('mouseup✗' + e.message); }
        try { del3.dispatchEvent(mk('click')); seq.push('click'); } catch (e) { seq.push('click✗' + e.message); }
        r.push('已派发: ' + seq.join(' → '));
        setTimeout(function () {
          var still = d.querySelectorAll('.ovl').length;
          r.push('序列后 .ovl 数量 = ' + still + '（0 = 弹层被关掉但可能没执行删除）');
          r.push('序列期间 /api 调用: ' + (lines.filter(function (x) { return x.indexOf('→') === 0; }).join(' | ') || '（无）'));
          out.textContent = r.join('\\n');
        }, 1800);
      }, 1000);
    }, 600);
  }, 2600);
}, 4200);
</script></body></html>
"""


PROBE2_HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>input census</title>
<style>
 body{font:12px/1.6 Consolas,monospace;background:#0B1116;color:#E6EDF3;margin:0;padding:12px}
 iframe{width:1200px;height:420px;border:1px solid #22303C;border-radius:8px;background:#0B1116}
 h3{font-size:12px;color:#5EEAD4;margin:0 0 8px}
 pre{white-space:pre-wrap;background:#131C23;border:1px solid #22303C;border-radius:8px;padding:10px;margin:0 0 12px}
 .ok{color:#3FD68C}.bad{color:#F2675F}.warn{color:#F5B942}
</style></head><body>
<h3>① input type 普查（#/settings）</h3><pre id="out">running…</pre>
<h3>② 抽样：数值字段实际拿到的 type / min / max / step</h3><pre id="sample">…</pre>
<iframe id="f" src="/index.html?live=1#/settings"></iframe>
<script>
function esc(s){return String(s).replace(/[&<>]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;'}[c];});}
setTimeout(function(){
  var d=document.getElementById('f').contentDocument;
  var out=document.getElementById('out'), sample=document.getElementById('sample');
  function census(){
    var ins=[].slice.call(d.querySelectorAll('.cfg-pane input, .cfg-body input, main input'));
    if(!ins.length) ins=[].slice.call(d.querySelectorAll('input'));
    var byType={};
    ins.forEach(function(i){ var t=i.getAttribute('type')||'(none)'; byType[t]=(byType[t]||0)+1; });
    return {total:ins.length, byType:byType, ins:ins};
  }
  var c=census();
  var lines=['页面 input 总数: '+c.total];
  Object.keys(c.byType).sort().forEach(function(t){ lines.push('  type='+t+' → '+c.byType[t]+' 个'); });
  out.textContent=lines.join('\\n');

  // 抽样：挑 min 属性存在的（我们只给 number 字段配了 min）与出现 error 的
  var interesting=c.ins.filter(function(i){ return i.getAttribute('min')!==null || i.getAttribute('step')!==null; }).slice(0,10);
  if(!interesting.length){
    sample.innerHTML='<span class="bad">没有任何 input 带 min/step 属性 —— 说明 min/max 根本没生效</span>';
  } else {
    var bad=0;
    sample.innerHTML=interesting.map(function(i){
      var t=i.getAttribute('type')||'(none)';
      if(t!=='number') bad++;
      return '<span class="'+(t==='number'?'ok':'bad')+'">type='+t+'</span>'+
             '  min='+i.getAttribute('min')+' max='+i.getAttribute('max')+' step='+i.getAttribute('step');
    }).join('\\n') + '\\n\\n带 min/step 的样本中，非 number 的有 ' + bad + ' 个';
  }
}, 9000);
</script></body></html>
"""


def main() -> None:
    if not SERVE_DIR.exists():
        sys.exit("找不到 %s" % SERVE_DIR)
    handler = partial(Handler, directory=str(SERVE_DIR))
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    print("[ui-dev] 源码目录 %s" % SERVE_DIR, flush=True)
    print("[ui-dev] 打开 http://127.0.0.1:%d/index.html?live=1" % PORT, flush=True)
    print("[ui-dev] index.html 的 <!--CSS-->/<!--JS--> 每次请求即时拼装（改源码刷新即见）", flush=True)
    print("[ui-dev] 诊断探针 http://127.0.0.1:%d/__probe" % PORT, flush=True)
    print("[ui-dev] /api/* 转发到 %s" % BACKEND, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
