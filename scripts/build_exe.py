"""Ayabot PyInstaller 构建脚本（Windows）."""
import argparse
import re
import subprocess
import sys
from pathlib import Path
import os


def _make_ico(png_path: Path) -> Path | None:
    """用 PIL 将 PNG 转成 ICO（多个标准尺寸，Windows 图标更清晰）。"""
    ico_path = png_path.with_suffix(".ico")
    try:
        from PIL import Image
        img = Image.open(png_path)
        # 保留宽高比缩放到 256x256
        img = img.resize((256, 256), Image.LANCZOS)
        # 保存多个标准尺寸供 Windows 在不同视图下选择
        img.save(ico_path, format="ICO", sizes=[(256, 256), (48, 48), (32, 32), (16, 16)])
        print(f"[OK] Converted {png_path.name} -> {ico_path.name}")
        return ico_path
    except Exception as exc:
        print(f"[WARN] Could not convert to ICO: {exc}")
        return None


def _load_version() -> str:
    """从项目根目录 VERSION 文件读取版本号。

    ⚠️ 必须用 utf-8-sig：VERSION 文件带 UTF-8 BOM（ef bb bf）。用普通 utf-8 读
    会把 BOM 留成字符串开头的 \ufeff，导致：
      ① 版本号变成 "\ufeff1.2.5" → 污染 exe 文件名与文件属性；
      ② 在 GBK 控制台 print 它直接 UnicodeEncodeError: 'gbk' codec can't encode '\ufeff'
         （Windows 中文环境构建时崩在这里）。
    utf-8-sig 会自动吃掉 BOM；若文件没有 BOM 也能正常读。
    """
    base_dir = Path(__file__).resolve().parent.parent
    ver_file = base_dir / "VERSION"
    if ver_file.exists():
        return ver_file.read_text(encoding="utf-8-sig").strip()
    return ""


def _write_version_file(ver: str, out_path: Path) -> Path | None:
    """生成 PyInstaller 的 --version-file，让 exe 带公司/产品/版权信息。

    有了它，文件属性里能看到「Ayabot / 版本 / 版权」而不是一片空白；
    申请代码签名证书时也需要这些字段。
    """
    import re

    nums = [int(x) for x in re.findall(r"\d+", ver)][:3] or [0, 0, 0]
    while len(nums) < 3:
        nums.append(0)
    quad = (nums[0], nums[1], nums[2], 0)
    content = f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={quad!r},
    prodvers={quad!r},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('080404B0', [
        StringStruct('CompanyName', 'Ayabot'),
        StringStruct('FileDescription', 'Ayabot B站直播间机器人'),
        StringStruct('FileVersion', '{ver}'),
        StringStruct('InternalName', 'Ayabot'),
        StringStruct('LegalCopyright', 'GPL-3.0-only'),
        StringStruct('OriginalFilename', 'Ayabot-v{ver}.exe'),
        StringStruct('ProductName', 'Ayabot 直播间机器人'),
        StringStruct('ProductVersion', '{ver}')
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
"""
    try:
        out_path.write_text(content, encoding="utf-8")
        return out_path
    except OSError as exc:
        print(f"[WARN] could not write version file: {exc}")
        return None


def _bump_version(ver: str) -> str:
    """把版本号最后一位 +1，如 1.2.5 → 1.2.6。

    用户约定（2026-11-22）：「以后打包的时候顺便把版本号一起改了吧，往前进一位」。
    所以 build_exe.py 支持 --bump，打包时自动递增并写回 VERSION 文件，
    避免"忘了改版本号导致两个 exe 同名"或"版本号长期不动"。
    """
    parts = [p for p in re.findall(r"\d+", ver)]
    if not parts:
        return "0.0.1"
    nums = [int(p) for p in parts]
    nums[-1] += 1
    return ".".join(str(n) for n in nums)


def _write_version_file_text(ver: str) -> bool:
    """把版本号写回 VERSION 文件（保留 UTF-8 BOM，与仓库现有文件一致）。

    为什么要保留 BOM：仓库里 VERSION 原本带 BOM（ef bb bf）。读取侧
    （app/version.py 与 _load_version）都已用 utf-8-sig 兼容，但保持原样可以
    避免在 git 里出现"仅 BOM 差异"的噪音改动。
    """
    base_dir = Path(__file__).resolve().parent.parent
    ver_file = base_dir / "VERSION"
    try:
        ver_file.write_text(ver, encoding="utf-8-sig")
        return True
    except OSError as exc:
        print(f"[WARN] could not write VERSION: {exc}")
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Ayabot Windows .exe")
    parser.add_argument("--version", default="", help="版本号, e.g. 0.1.2（默认从 VERSION 文件读取）")
    parser.add_argument(
        "--bump",
        action="store_true",
        help="打包前把版本号最后一位 +1 并写回 VERSION（如 1.2.5 → 1.2.6）",
    )
    parser.add_argument(
        "--bump-only",
        action="store_true",
        help="只递增版本号写回 VERSION，不构建（可选 --dry-run 预览）",
    )
    parser.add_argument("--dry-run", action="store_true", help="配合 --bump 只打印将要用的版本号，不写盘不构建")
    args = parser.parse_args()

    # 版本号来源优先级：--version > VERSION 文件；--bump 在其基础上再 +1
    base_ver = args.version or _load_version()
    base_ver = base_ver.lstrip("v").strip()
    if args.bump or args.bump_only:
        ver = _bump_version(base_ver)
        print(f"[VERSION] {base_ver} → {ver}")
        if args.dry_run:
            # dry-run 只预览版本号，既不写盘也不构建
            print("[dry-run] 未写盘、未构建")
            return
        if _write_version_file_text(ver):
            print(f"[OK] VERSION 已更新为 {ver}")
        else:
            sys.exit("ERROR: 无法写回 VERSION 文件")
        if args.bump_only:
            return
    else:
        ver = base_ver

    exe_name = f"Ayabot-v{ver}" if ver else "Ayabot"

    base_dir = Path(__file__).resolve().parent.parent
    entry = base_dir / "scripts" / "tray_win.py"
    icon_png = base_dir / "figs" / "icon.png"
    logo_png = base_dir / "figs" / "logo.png"

    if not entry.exists():
        sys.exit(f"ERROR: entry point not found: {entry}")

    # 用当前解释器的 -m PyInstaller：venv/uv 里的 pyinstaller.exe 有时是不可用的跳板
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", exe_name,
        "-p", str(base_dir),
        "--add-data", f"{base_dir / 'app'}{os.pathsep}app",
        "--hidden-import", "app.main",
        "--hidden-import", "app.bot",
        "--hidden-import", "app.web.server",
        "--hidden-import", "app.config",
        "--hidden-import", "app.storage",
        "--hidden-import", "app.auth",
        "--hidden-import", "app.llm_client",
        "--hidden-import", "app.process_manager",
        "--hidden-import", "app.reset_admin",
        "--hidden-import", "uvicorn",
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols",
        "--hidden-import", "uvicorn.protocols.http.auto",
        "--hidden-import", "uvicorn.protocols.websockets.auto",
        "--hidden-import", "fastapi",
        "--hidden-import", "starlette",
        "--hidden-import", "pydantic",
        "--hidden-import", "yaml",
        "--hidden-import", "aiohttp",
        "--hidden-import", "pystray",
        "--hidden-import", "PIL",
        "--hidden-import", "PIL.ImageDraw",
        "--hidden-import", "sqlite3",
        "--hidden-import", "_sqlite3",
        # 原生窗口：pywebview(WebView2) + pythonnet(clr) + clr_loader。
        # hook-webview / hook-clr（pyinstaller-hooks-contrib 自带）会收 webview/lib 的
        # WebView2 DLL 与 Python.Runtime.dll；这里只需把模块本身声明进来。
        "--hidden-import", "webview",
        "--hidden-import", "webview.platforms.winforms",
        "--hidden-import", "webview.platforms.edgechromium",
        "--hidden-import", "webview.platforms.win32",
        "--hidden-import", "clr",
        "--hidden-import", "clr_loader",
        "--hidden-import", "pythonnet",
        "--collect-all", "bilibili_api",
        "--collect-all", "pystray",
        "--collect-all", "webview",
    ]

    # ── 图标打包 ──
    # 打包成 ICO 给 --icon（Windows 上最可靠），同时把 PNG 放进 bundle 给托盘用
    if icon_png.exists():
        ico = _make_ico(icon_png)
        if ico:
            cmd.extend(["--icon", str(ico)])
        else:
            cmd.extend(["--icon", str(icon_png)])
    elif logo_png.exists():
        ico = _make_ico(logo_png)
        if ico:
            cmd.extend(["--icon", str(ico)])
        else:
            cmd.extend(["--icon", str(logo_png)])

    # 打包 figs/ 目录下的图片（打赏二维码、logo、icon 等）
    for fname in ["alipay.jpg", "wechat.png", "icon.png", "icon.ico", "logo.png"]:
        fp = base_dir / "figs" / fname
        if fp.exists():
            cmd.extend(["--add-data", f"{fp}{os.pathsep}figs"])

    # 打包 VERSION 文件（供 app/version.py 在冻结模式下读取）
    ver_file = base_dir / "VERSION"
    if ver_file.exists():
        cmd.extend(["--add-data", f"{ver_file}{os.pathsep}."])

    # 打包默认配置（嵌入 exe，运行时自动释放到 DATA_DIR）
    example_cfg = base_dir / "config.example.yaml"
    if example_cfg.exists():
        cmd.extend(["--add-data", f"{example_cfg}{os.pathsep}."])

    # exe 版本资源（文件属性里的公司/产品/版权，签名证书也依赖它）
    ver_file_out = _write_version_file(ver, base_dir / "build_version_info.txt")
    if ver_file_out:
        cmd.extend(["--version-file", str(ver_file_out)])

    cmd.append(str(entry))

    print(f"Building {exe_name}.exe...")
    result = subprocess.run(cmd, cwd=base_dir)

    # 构建完成后清理临时 .ico
    for ico in base_dir.glob("*.ico"):
        try:
            ico.unlink()
        except Exception:
            pass

    if result.returncode == 0:
        out_exe = base_dir / "dist" / (exe_name + ".exe")
        print(f"\n[OK] Build successful! Output: {out_exe}")

        # 只保留「当前 + 上一个」两个版本（用户 2026-11-22 要求）。
        # 为什么要留上一个：出问题能立刻回退，又不会让 dist 里堆一堆历史版本。
        _prune_old_exes(out_exe)

        print(f"[TIP] 如果任务栏/资源管理器里的图标显示为空（实际已嵌入），通常是 Windows 图标缓存：")
        print(f"   1. 把 exe 复制到另一个目录看看（换个路径多半就正常了）")
        print(f"   2. 重启 Windows 资源管理器")
        print(f"   3. 命令行执行：ie4uinit.exe -show")
    else:
        print(f"[FAIL] Build failed (exit code {result.returncode})")


def _prune_old_exes(keep: Path, keep_previous: int = 1) -> None:
    """dist/ 里只保留当前构建 + 最近 keep_previous 个历史 exe。

    用户要求：「每次只保留上一个版本」。所以规则是：
      - 本次刚构建的那个（keep）一定留
      - 其余按修改时间倒序，保留最近的 keep_previous 个
      - 更早的全部删除
    只处理 `Ayabot*.exe`，不碰 dist 里其它文件（比如用户自己放的资源）。
    """
    dist = keep.parent
    if not dist.is_dir():
        return
    candidates = [p for p in dist.glob("Ayabot*.exe") if p.is_file() and p.resolve() != keep.resolve()]
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    removed = []
    for old in candidates[keep_previous:]:
        try:
            old.unlink()
            removed.append(old.name)
        except OSError as exc:
            print(f"[WARN] 无法删除旧版本 {old.name}: {exc}")
    kept = [p.name for p in candidates[:keep_previous]]
    if removed:
        print(f"[CLEAN] 已删除旧版本：{', '.join(removed)}")
    if kept:
        print(f"[KEEP] 保留上一个版本：{', '.join(kept)}")
    print(f"[KEEP] 当前版本：{keep.name}")


if __name__ == "__main__":
    main()
