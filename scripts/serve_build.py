"""构建产物预览服务：直接 serve app/web/ui_v2.html（构建后刷新即见，不用重启后端）。

和 ui_dev_server.py 的分工：
- ui_dev_server.py  serve 源码目录 app/web/ui_v2_src/  → 改源码立刻看（多文件，需浏览器逐个拉 JS/CSS）
- serve_build.py    serve 构建产物 app/web/ui_v2.html → 看「真实上线形态」（单文件，等于 /v2 返回的东西）

两者都把 /api/* 反代到真后端，cookie 会话同源可用。

用法:
    python scripts/serve_build.py 8900 19896
    打开 http://127.0.0.1:8900/
"""
from __future__ import annotations

import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "app" / "web" / "ui_v2.html"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8900
BACKEND = "http://127.0.0.1:" + (sys.argv[2] if len(sys.argv) > 2 else "19896")

HOP_BY_HOP = {"connection", "keep-alive", "transfer-encoding", "upgrade", "content-encoding", "content-length"}


class Handler(BaseHTTPRequestHandler):
    server_version = "ayabot-build-preview/1.0"

    def log_message(self, fmt, *args):
        pass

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
                payload, status, headers = resp.read(), resp.status, dict(resp.headers)
        except urllib.error.HTTPError as e:
            payload, status, headers = e.read(), e.code, dict(e.headers)
        except Exception as exc:  # noqa: BLE001
            payload = ('{"error":"proxy failed: %s"}' % exc).encode("utf-8")
            status, headers = 502, {"Content-Type": "application/json"}
        self.send_response(status)
        for k, v in headers.items():
            if k.lower() in HOP_BY_HOP:
                continue
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _serve_build(self) -> None:
        if not BUILD.exists():
            self.send_error(404, "ui_v2.html 还没构建：python scripts/build_ui_v2.py")
            return
        data = BUILD.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _serve_icon(self) -> None:
        """favicon：本地预览时从项目 figs/ 取，取不到就回 204，别在控制台刷 404。"""
        icon = ROOT / "figs" / "icon-192.png"
        if not icon.exists():
            icon = ROOT / "figs" / "icon-web.png"
        if icon.exists():
            data = icon.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(204)
            self.end_headers()

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._proxy("GET")
        if self.path in ("/icon-192.png", "/favicon.ico"):
            return self._serve_icon()
        if self.path in ("/", "/index.html", "/v2"):
            return self._serve_build()
        self.send_error(404)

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


def main() -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("[build-preview] http://127.0.0.1:%d/  (serve %s)" % (PORT, BUILD), flush=True)
    print("[build-preview] /api/* -> %s" % BACKEND, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
