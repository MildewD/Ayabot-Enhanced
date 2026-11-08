"""把 app/web/ui_v2_src/ 下的多文件源码拼成一个自包含 HTML，并生成 app/web/ui_v2.py。

用法（项目根目录）：
    python scripts/build_ui_v2.py            # 构建
    python scripts/build_ui_v2.py --check    # 只校验，不写盘（CI/验收用）

产物：
    app/web/ui_v2.html   自包含页面（可直接浏览器打开预览）
    app/web/ui_v2.py     含 UI_V2_HTML 常量，供 FastAPI 的 /v2 路由返回

注意：源码里不要出现 `<!--CSS-->` / `<!--JS-->` 这两个占位符以外的同名文本；
JS 里也不要写 `</script>`（会提前结束脚本标签）。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "app" / "web" / "ui_v2_src"
OUT_HTML = ROOT / "app" / "web" / "ui_v2.html"
OUT_PY = ROOT / "app" / "web" / "ui_v2.py"

# 加载顺序很重要：api/ui 是地基，shell 定义页面注册表与路由，页面模块必须在其后。
CSS_FILES = ["styles.css"] + sorted(
    str(p.relative_to(SRC)).replace("\\", "/") for p in (SRC / "styles").glob("*.css")
) if (SRC / "styles").exists() else ["styles.css"]

JS_FILES = ["api.js", "ui.js", "shell.js"] + [
    "pages/" + p.name for p in sorted((SRC / "pages").glob("*.js"))
]


def _read(path: Path) -> str:
    if not path.exists():
        raise SystemExit(f"缺少源码文件: {path}")
    return path.read_text(encoding="utf-8")


def _try_read(path: Path) -> str | None:
    """模块还没写出来时跳过，让并行开发期间也能构建预览。"""
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def build() -> tuple[str, str]:
    """返回 (生产 HTML, 开发 HTML)。

    生产 HTML 会删掉 <!--MOCK-ONLY--> … <!--/MOCK-ONLY--> 之间的预览桩：
    假数据源绝不允许进生产（踩过 —— /v2 打开显示的是 4 个虚构房间）。
    开发 HTML（含桩）给 scripts/ui_dev_server.py 用，方便没后端时看画面。
    """
    html = _read(SRC / "index.html")

    dev_html = html  # 保留 mock，供源码实时预览

    # 剥掉预览桩
    start = html.find("<!--MOCK-ONLY-->")
    end = html.find("<!--/MOCK-ONLY-->")
    if start < 0 or end < 0:
        raise SystemExit("index.html 缺少 <!--MOCK-ONLY--> / <!--/MOCK-ONLY--> 界标；"
                         "没有界标就无法保证生产页面不含假数据")
    prod_html = html[:start] + html[end + len("<!--/MOCK-ONLY-->"):]

    def inline(base: str) -> str:
        css_parts = []
        for name in CSS_FILES:
            body = _try_read(SRC / name)
            if body is None:
                continue
            css_parts.append(f"/* ══ {name} ══ */\n" + body)
        css = "<style>\n" + "\n".join(css_parts) + "\n</style>"

        js_parts = []
        for name in JS_FILES:
            body = _try_read(SRC / name)
            if body is None:
                continue
            js_parts.append(f"/* ══ {name} ══ */\n" + body)
        js = "<script>\n" + "\n".join(js_parts) + "\n</script>"

        if "<!--CSS-->" not in base or "<!--JS-->" not in base:
            raise SystemExit("index.html 缺少 <!--CSS--> 或 <!--JS--> 占位符")
        out = base.replace("<!--CSS-->", css, 1).replace("<!--JS-->", js, 1)
        out = out.replace("/__ICON__", "/icon-192.png")
        return out

    prod = inline(prod_html)
    dev = inline(dev_html)

    # 安全校验：不得有外链脚本/样式（离线可用是硬要求）
    bad = re.findall(r"<(?:script|link)[^>]+(?:src|href)=[\"']https?://[^\"']+", prod)
    if bad:
        raise SystemExit("检测到外链资源，违反离线约束:\n  " + "\n  ".join(bad))

    # 安全校验：生产产物不得残留预览桩
    for marker in ("AYA_MOCK", "示例主播", "深夜电台"):
        if marker in prod:
            raise SystemExit(f"生产产物里残留了预览桩标记「{marker}」—— 假数据不许上线")

    return prod, dev


def write_py(html: str) -> None:
    if '"""' in html:
        raise SystemExit("HTML 中含三引号，无法安全嵌入 Python 字符串")
    content = (
        '"""Ayabot WebUI v2 页面（构建产物，请勿手改）。\n\n'
        "由 scripts/build_ui_v2.py 从 app/web/ui_v2_src/ 生成。\n"
        "改页面请改源码目录，然后重新运行构建脚本。\n\n"
        "为什么单独一个模块：server.py 已经一万多行，新版页面独立成文件，\n"
        "旧版 / 路由的那份内嵌 HTML 保持原样不动。\n"
        '"""\n\n'
        "from __future__ import annotations\n\n"
        'UI_V2_HTML: str = r"""' + html + '"""\n'
    )
    OUT_PY.write_text(content, encoding="utf-8")


def write_dev(dev_html: str) -> None:
    """把「含预览桩」的开发版写到源码目录旁边，供 ui_dev_server.py 直出。"""
    (SRC / "index.dev.html").write_text(dev_html, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验源码齐全与约束，不写盘")
    args = ap.parse_args()

    prod, dev = build()
    size_kb = len(prod.encode("utf-8")) / 1024
    missing = [n for n in JS_FILES if not (SRC / n).exists()]
    if missing:
        print("[WARN] 以下 JS 模块尚不存在，已跳过：", ", ".join(missing))
    if args.check:
        print(f"[OK] 校验通过：生产 {len(prod)} 字符 / {size_kb:.1f} KB（已剥离预览桩）")
        return

    OUT_HTML.write_text(prod, encoding="utf-8")
    write_py(prod)
    write_dev(dev)
    print(f"[OK] 写出 {OUT_HTML.relative_to(ROOT)}（{size_kb:.1f} KB，无预览桩）")
    print(f"[OK] 写出 {OUT_PY.relative_to(ROOT)}")
    print(f"[OK] 写出 {(SRC / 'index.dev.html').relative_to(ROOT)}（含预览桩，仅本机预览用）")
    print(f"     模块：CSS {len(CSS_FILES)} 个 / JS {len(JS_FILES)} 个")


if __name__ == "__main__":
    main()
