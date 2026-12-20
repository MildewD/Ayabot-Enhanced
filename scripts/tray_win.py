"""
Ayabot Windows Tray App
──────────────────────
Entry point for PyInstaller-packaged .exe.
- Runs WebUI (uvicorn) in background via subprocess
- System tray icon with right-click menu:
  - 打开管理后台 (Open WebUI)
  - 设置端口 (Set Port)
  - 重置管理员密码 (Reset Admin Password)
  - 退出 (Exit)

Dependencies: pystray, Pillow
  pip install pystray pillow

PyInstaller:
  python scripts/build_exe.py
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import re
import shutil
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

# ── 解析参数 ──
parser = argparse.ArgumentParser(description="Ayabot Windows Tray App")
parser.add_argument("--port", type=int, default=None, help="WebUI port")
parser.add_argument("--room", type=str, default=None, help="Room ID")
args, _ = parser.parse_known_args()

# ── 路径 ──
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent


def _platform_data_root() -> Path:
    """各平台约定的 EXE 数据根（%LOCALAPPDATA%\\Ayabot 等）。"""
    if sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
    return root / "Ayabot"


def _resolve_data_dir() -> Path:
    """选择数据根目录：优先已有的真实数据，而不是新建空目录把旧数据晾在一边。

    1. 显式指定 AYABOT_DATA_DIR → 用它；
    2. 平台数据根（%LOCALAPPDATA%\\Ayabot）里已有 config.yaml 或 rooms/ → 用它
       （这就是正在运行的 EXE 一直在用的那份真实数据）；
    3. 源码模式：工程根目录就是旧版源码布局（config.yaml / rooms / data / accounts）→ 用它；
    4. 都没有 → 平台数据根（首次安装，会在那里初始化）。
    """
    env_dir = os.environ.get("AYABOT_DATA_DIR")
    if env_dir:
        return Path(env_dir).expanduser()

    platform_dir = _platform_data_root()
    if (platform_dir / "config.yaml").exists() or (platform_dir / "rooms").is_dir():
        return platform_dir

    if not getattr(sys, "frozen", False):
        if (BASE_DIR / "config.yaml").exists() or (BASE_DIR / "rooms").is_dir():
            return BASE_DIR

    return platform_dir


DATA_DIR = _resolve_data_dir()

DATA_DIR.mkdir(parents=True, exist_ok=True)

# ── 端口 ──
_PORT_FILE = DATA_DIR / "port.txt"
_DEFAULT_PORT = 19811  # 默认端口（用户要求：启动后自动打开 http://localhost:19811/）


def _read_port() -> int:
    if _PORT_FILE.exists():
        try:
            return int(_PORT_FILE.read_text(encoding="utf-8").strip())
        except (ValueError, OSError):
            pass
    return _DEFAULT_PORT


def _save_port(port: int) -> None:
    _PORT_FILE.write_text(str(port), encoding="utf-8")


# ── 日志（自动轮转，最多保留 5000 行） ──
log_path = DATA_DIR / "ayabot.log"
_MAX_LOG_LINES = 5000


class _RotatingFileHandler(logging.Handler):
    """限制日志文件行数，超出时截断末尾。"""
    def __init__(self, path: Path, max_lines: int = _MAX_LOG_LINES) -> None:
        super().__init__()
        self._path = path
        self._max_lines = max_lines

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as f:
                f.write(self.format(record) + "\n")
            # 超出限制时截断（惰性，避免每次写入都检查）
            if self._path.stat().st_size > 512 * 1024:  # 约 5000 行
                self._truncate()
        except Exception:
            self.handleError(record)

    def _truncate(self) -> None:
        try:
            lines = self._path.read_text(encoding="utf-8").splitlines()
            if len(lines) > self._max_lines:
                tail = lines[-self._max_lines:]
                self._path.write_text("\n".join(tail) + "\n", encoding="utf-8")
        except Exception:
            pass


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        _RotatingFileHandler(log_path),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("tray")

# ── 单实例锁（防止双击导致无限进程）─
_LOCK_FILE = DATA_DIR / "tray.lock"
_MUTEX_NAME = "AyabotTrayApp"


def _acquire_lock() -> bool:
    """尝试获取互斥锁。返回 True 表示本实例是第一个。"""
    # Windows: 使用内核命名互斥体（最可靠）
    if sys.platform == "win32":
        try:
            import ctypes
            handle = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
            if ctypes.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
                ctypes.windll.kernel32.CloseHandle(handle)
                logger.warning("another instance already running (mutex)")
                return False
            _acquire_lock._mutex_handle = handle
            return True
        except Exception as exc:
            logger.warning("mutex failed, fallback to file lock: %s", exc)

    # Linux / macOS / fallback: 文件锁
    try:
        _LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(_LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_RDWR)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except FileExistsError:
        try:
            old_pid = int(_LOCK_FILE.read_text(encoding="utf-8").strip())
            try:
                os.kill(old_pid, 0)
                logger.warning("another instance already running (PID=%d)", old_pid)
                return False
            except (ProcessLookupError, OSError):
                pass
        except (ValueError, OSError):
            pass
        _LOCK_FILE.unlink(missing_ok=True)
        return _acquire_lock()
    except OSError as exc:
        logger.warning("lock acquire failed: %s", exc)
        return True  # 非致命


def _release_lock() -> None:
    _LOCK_FILE.unlink(missing_ok=True)
    if sys.platform == "win32":
        try:
            handle = getattr(_acquire_lock, "_mutex_handle", None)
            if handle:
                import ctypes
                ctypes.windll.kernel32.ReleaseMutex(handle)
                ctypes.windll.kernel32.CloseHandle(handle)
        except Exception:
            pass


# ── 全局状态 ──
_port = _read_port()
_stop_event = threading.Event()

# ── In-process uvicorn ──


def _start_webui(config_path: str | None = None) -> None:
    """在后台线程启动 WebUI（in-process，兼容 PyInstaller）。
    必须先调用 init_app 初始化配置，再启动 uvicorn。
    """
    import queue as _queue
    import uvicorn
    from app.web.server import app, init_app

    # PyInstaller windowed 模式下 sys.stderr/stdout 为 None，uvicorn logging 会崩溃
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")

    # 关键: 初始化配置 (DB路径、认证信息、LLM配置等)
    try:
        from app.config import load_config
        cfg = load_config(config_path or "config.yaml")
        init_app(config=cfg, config_path=config_path or "config.yaml")
        logger.info("init_app done, config_path=%s", config_path)
    except Exception as exc:
        logger.error("init_app failed: %s", exc, exc_info=True)
        return

    logger.info("starting WebUI in-process: port=%s", _port)
    q: _queue.Queue = _queue.Queue()

    def _run() -> None:
        try:
            config = uvicorn.Config(
                app,
                host="0.0.0.0",
                port=_port,
                log_level="info",
                log_config=None,  # 避免 PyInstaller windowed 模式下 sys.stderr=None 导致崩溃
            )
            server = uvicorn.Server(config)
            _start_webui._server = server
            q.put("ready")
            server.run()
        except Exception as exc:
            logger.error("uvicorn thread crashed", exc_info=True)
            q.put(exc)

    t = threading.Thread(target=_run, daemon=True, name="uvicorn")
    t.start()

    try:
        status = q.get(timeout=15)
        if isinstance(status, Exception):
            logger.error("WebUI failed to start: %s", status)
            return
        logger.info("WebUI started (in-process)")
    except _queue.Empty:
        logger.error("WebUI start timed out after 15s — check log for details")
        return


def _stop_webui() -> None:
    server = getattr(_start_webui, "_server", None)
    if server:
        logger.info("stopping WebUI...")
        server.should_exit = True
        logger.info("WebUI stop signaled")


def _restart_webui() -> None:
    _stop_webui()
    time.sleep(1)
    _start_webui()


def _open_webui() -> None:
    webbrowser.open(f"http://127.0.0.1:{_port}")


# ── 原生窗口（pywebview + WebView2）──────────────────────────────
# 目的：摆脱系统浏览器。管理后台在独立的桌面窗口里打开（WebView2 内核，
# 和 Edge 同引擎），没有地址栏/标签页；关窗口 = 收进托盘，不是退出程序。
# pywebview 不可用时自动回退到 webbrowser.open（老行为）。
_WEBVIEW_WIN = None          # webview.Window | None
_WEBVIEW_OK = False          # 是否成功进入原生窗口模式
_WEBVIEW_EXITING = False     # True = 放行关闭（托盘退出时用）；False = 关窗只收进托盘


def _webview_available() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import webview  # noqa: F401
        return True
    except Exception as exc:  # noqa: BLE001
        logger.info("pywebview 不可用，回退系统浏览器: %s", exc)
        return False


def _window_icon_path() -> str | None:
    """WebView2 窗口图标：优先用现成 .ico，没有就从 figs/icon.png 转一份缓存。"""
    cands = []
    if getattr(sys, "_MEIPASS", None):
        cands.append(Path(sys._MEIPASS) / "figs" / "icon.ico")
    cands.append(BASE_DIR / "figs" / "icon.ico")
    for c in cands:
        if c.exists():
            return str(c)
    png = None
    for p in (
        (Path(sys._MEIPASS) / "figs" / "icon.png") if getattr(sys, "_MEIPASS", None) else None,
        BASE_DIR / "figs" / "icon.png",
    ):
        if p is not None and p.exists():
            png = p
            break
    if png is None:
        return None
    try:
        from PIL import Image
        ico = DATA_DIR / "app.ico"
        Image.open(png).resize((256, 256), Image.LANCZOS).save(
            ico, format="ICO", sizes=[(256, 256), (48, 48), (32, 32), (16, 16)]
        )
        return str(ico)
    except Exception as exc:  # noqa: BLE001
        logger.debug("make ico failed: %s", exc)
        return None


def _create_main_window() -> bool:
    """在主线程创建管理后台窗口（先隐藏，等端口就绪后再显示）。"""
    global _WEBVIEW_WIN, _WEBVIEW_OK
    try:
        import webview
        # 导出/备份走 blob 下载，需要 WebView2 弹保存对话框（默认关闭）
        webview.settings["ALLOW_DOWNLOADS"] = True
        win = webview.create_window(
            "Ayabot-Enhanced 控制台",
            url=f"http://127.0.0.1:{_port}",
            width=1360, height=860, min_size=(960, 600),
            hidden=True,
            text_select=True,
            background_color="#0B1116",
        )

        def _on_closing():
            # 关窗口 = 收进托盘（返回 False 取消关闭）；退出走托盘菜单。
            # 注意：window.destroy() 内部也是 Form.Close()，同样触发本事件 ——
            # 所以真正要退出时必须先把 _WEBVIEW_EXITING 置 True，否则关不掉。
            if _WEBVIEW_EXITING:
                return True
            try:
                win.hide()
            except Exception:
                pass
            return False

        win.events.closing += _on_closing
        _WEBVIEW_WIN = win
        _WEBVIEW_OK = True
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("create native window failed: %s", exc)
        return False


def _run_webview_loop() -> None:
    """主线程进入 WebView2 消息循环（阻塞直到进程退出）。"""
    import webview
    storage = DATA_DIR / "webview"
    try:
        storage.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    webview.start(
        private_mode=False,          # 保留 localStorage（主题偏好等）
        storage_path=str(storage),
        icon=_window_icon_path(),
    )


def _show_main_window() -> None:
    """显示管理后台窗口（已隐藏则重新显示）；原生窗口不可用时回退系统浏览器。"""
    win = _WEBVIEW_WIN
    if _WEBVIEW_OK and win is not None:
        try:
            win.show()
            return
        except Exception as exc:  # noqa: BLE001
            logger.warning("show native window failed: %s", exc)
    webbrowser.open(f"http://127.0.0.1:{_port}")


def _delayed_show_window() -> None:
    """等端口就绪后显示管理后台窗口（最多等 30 秒）。"""
    time.sleep(1.5)
    for _ in range(30):
        try:
            with socket.create_connection(("127.0.0.1", _port), timeout=2):
                _show_main_window()
                logger.info("admin window shown")
                return
        except (ConnectionRefusedError, OSError):
            time.sleep(1)


def _reset_admin_password() -> None:
    """重置 ayabot 密码为 123456。"""
    try:
        import io
        from contextlib import redirect_stdout

        from app.reset_admin import reset_admin as do_reset

        stdout_buf = io.StringIO()
        with redirect_stdout(stdout_buf):
            do_reset(username="ayabot", password="123456", must_reset=False)
        msg = stdout_buf.getvalue().strip() or "密码已重置为 123456"
    except Exception as exc:
        msg = f"重置失败: {exc}"

    logger.info("reset admin password: %s", msg)
    _show_message("密码重置", msg)


def _show_message(title: str, message: str) -> None:
    """用 PowerShell 原生消息框（完全独立进程，避免 PyInstaller --windowed 下的焦点问题）。"""
    import subprocess
    try:
        # 用双引号包裹，内部双引号转义
        safe_msg = message.replace('"', '""')
        safe_title = title.replace('"', '""')
        ps = f'Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show("{safe_msg}", "{safe_title}")'
        subprocess.run(
            ['powershell', '-NoProfile', '-WindowStyle', 'Normal', '-Command', ps],
            capture_output=True, timeout=60
        )
    except Exception as exc:
        logger.info("%s: %s (PowerShell failed: %s)", title, message, exc)


def _prompt_port() -> None:
    """弹窗让用户输入端口号（PowerShell InputBox，完全独立于 tkinter）。"""
    global _port
    import subprocess
    import re
    try:
        ps = f'''
Add-Type -AssemblyName Microsoft.VisualBasic
$port = [Microsoft.VisualBasic.Interaction]::InputBox("当前端口: {_port}`n输入新的 WebUI 端口号:", "设置端口", "{_port}")
if ($port) {{ Write-Host $port }}
'''
        result = subprocess.run(
            ['powershell', '-NoProfile', '-WindowStyle', 'Normal', '-Command', ps],
            capture_output=True, text=True, timeout=60
        )
        output = result.stdout.strip()
        if not output:
            logger.info("port prompt cancelled")
            return
        # 提取第一个数字
        match = re.search(r'\d+', output)
        if not match:
            return
        new_port = int(match.group())
        if new_port < 1024 or new_port > 65535:
            _show_message("无效端口", "端口必须在 1024-65535 之间")
            return
        if new_port == _port:
            return
        _port = new_port
        _save_port(_port)
        _restart_webui()
        # 原生窗口还指着旧端口 → 重新加载新地址（没有原生窗口时这步是空操作）
        if _WEBVIEW_OK and _WEBVIEW_WIN is not None:
            try:
                _WEBVIEW_WIN.load_url(f"http://127.0.0.1:{_port}")
            except Exception as exc:  # noqa: BLE001
                logger.warning("reload webview after port change failed: %s", exc)
        _show_message("端口已更改", f"WebUI 已切换到端口 {_port}")
    except Exception as exc:
        logger.error("port prompt failed: %s", exc)
        _show_message("错误", f"端口设置失败: {exc}")


def _view_logs() -> None:
    """打开日志查看窗口（级别筛选 + 滚动显示）。"""
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        _show_message("错误", "Tkinter 不可用，无法打开日志窗口")
        return

    LOG_LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR"]

    win = tk.Tk()
    win.title("Ayabot 日志查看")
    win.geometry("800x500")
    win.minsize(400, 250)

    # 尝试设置图标
    try:
        ico = Path(sys._MEIPASS) / "figs" / "icon.png" if getattr(sys, "_MEIPASS", None) else BASE_DIR / "figs" / "icon.png"
        if ico.exists():
            from PIL import Image, ImageTk
            img = ImageTk.PhotoImage(Image.open(ico).resize((32, 32)))
            win.iconphoto(True, img)
    except Exception:
        pass

    # ── 顶部：级别选择 + 刷新按钮 ──
    top = tk.Frame(win)
    top.pack(fill=tk.X, padx=10, pady=(10, 5))

    tk.Label(top, text="日志级别:").pack(side=tk.LEFT, padx=(0, 5))

    level_var = tk.StringVar(value="INFO")
    level_combo = ttk.Combobox(top, textvariable=level_var, values=LOG_LEVELS, state="readonly", width=12)
    level_combo.pack(side=tk.LEFT, padx=(0, 10))

    level_order = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3}

    # ── 状态栏 ──
    status_var = tk.StringVar(value="")
    status_bar = tk.Label(win, textvariable=status_var, anchor=tk.W, fg="gray", font=("", 9))
    status_bar.pack(fill=tk.X, padx=10, pady=(0, 5))

    # ── 日志内容显示 ──
    text_frame = tk.Frame(win)
    text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

    text_widget = tk.Text(text_frame, wrap=tk.NONE, font=("Consolas", 10), bg="#1e1e1e", fg="#d4d4d4", insertbackground="white")
    scroll_y = tk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
    scroll_x = tk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=text_widget.xview)
    text_widget.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

    scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
    scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
    text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # 用 tag 给不同级别上色
    text_widget.tag_configure("DEBUG", foreground="#569cd6")
    text_widget.tag_configure("INFO", foreground="#d4d4d4")
    text_widget.tag_configure("WARNING", foreground="#dcdcaa")
    text_widget.tag_configure("ERROR", foreground="#f44747")

    def _load_logs() -> None:
        """读取日志文件并按级别筛选显示。"""
        text_widget.delete("1.0", tk.END)
        selected = level_var.get()
        min_order = level_order.get(selected, 1)

        log_file = log_path
        if not log_file.exists():
            text_widget.insert(tk.END, f"日志文件不存在: {log_file}\n", "ERROR")
            status_var.set("日志文件不存在")
            return

        try:
            content = log_file.read_text(encoding="utf-8")
        except Exception as exc:
            text_widget.insert(tk.END, f"读取日志失败: {exc}\n", "ERROR")
            status_var.set("读取失败")
            return

        lines = content.splitlines()
        shown = 0
        for line in lines:
            # 解析行首的日志级别: "2026-06-15 14:54:59,578 [LEVEL]"
            level_tag = None
            for lvl in LOG_LEVELS:
                if f"[{lvl}]" in line:
                    level_tag = lvl
                    break
            if level_tag is None:
                # 没有级别的行（如 traceback），如果上一行级别够就显示
                if shown > 0:
                    text_widget.insert(tk.END, line + "\n", selected if selected in LOG_LEVELS else "INFO")
                continue

            tag = level_tag
            if level_order.get(level_tag, 1) >= min_order:
                text_widget.insert(tk.END, line + "\n", tag)
                shown += 1

        if shown == 0:
            text_widget.insert(tk.END, f"没有 {selected} 及以上级别的日志。\n", "DEBUG")
        status_var.set(f"共 {len(lines)} 行，显示 {shown} 行 [{selected}+]")
        # 自动滚动到底部
        text_widget.see(tk.END)

    # ── 刷新按钮 ──
    def _on_refresh() -> None:
        _load_logs()

    refresh_btn = tk.Button(top, text="🔄 刷新", command=_on_refresh)
    refresh_btn.pack(side=tk.LEFT, padx=(0, 10))

    # ── 自动刷新开关 ──
    auto_var = tk.BooleanVar(value=True)
    auto_cb = tk.Checkbutton(top, text="自动刷新", variable=auto_var)
    auto_cb.pack(side=tk.LEFT, padx=(0, 10))

    # ── 清空按钮 ──
    def _on_clear_log() -> None:
        from tkinter import messagebox
        if messagebox.askyesno("清空日志", "确定清空所有日志吗？\n（文件将被清空，不可恢复）"):
            try:
                log_file = log_path
                log_file.write_text("", encoding="utf-8")
                _load_logs()
            except Exception as exc:
                status_var.set(f"清空失败: {exc}")

    clear_btn = tk.Button(top, text="🗑️ 清空", command=_on_clear_log, fg="red")
    clear_btn.pack(side=tk.LEFT)

    # ── 自动轮询刷新 ──
    _last_mtime = 0

    def _poll_log() -> None:
        nonlocal _last_mtime
        if auto_var.get():
            try:
                mtime = log_path.stat().st_mtime
                if mtime > _last_mtime:
                    _last_mtime = mtime
                    _load_logs()
            except OSError:
                pass
        win.after(3000, _poll_log)

    # 初始化加载
    try:
        _last_mtime = log_path.stat().st_mtime
    except OSError:
        pass
    _load_logs()

    # 绑定级别切换自动刷新
    level_combo.bind("<<ComboboxSelected>>", lambda e: _load_logs())

    win.after(3000, _poll_log)
    win.mainloop()


def _setup_room() -> str | None:
    """初始化房间: 复制 config.yaml + 迁移旧数据，返回 config_path."""
    if args.room:
        from app.config import ensure_room_dirs, migrate_legacy_data

        room_dir = ensure_room_dirs(
            args.room,
            base_dir=BASE_DIR if getattr(sys, "frozen", False) else ".",
        )
        target_cfg = room_dir / "config.yaml"

        if not target_cfg.exists():
            _copy_embedded_config(target_cfg)

        migrate_legacy_data(
            args.room,
            base_dir=BASE_DIR if getattr(sys, "frozen", False) else ".",
        )
        os.chdir(room_dir)
        return str(target_cfg)
    else:
        cfg_path = DATA_DIR / "config.yaml"
        if not cfg_path.exists():
            _copy_embedded_config(cfg_path)

        os.chdir(DATA_DIR)
        return str(cfg_path)


def _copy_embedded_config(dst: Path) -> None:
    """从嵌入式或同级目录复制默认配置到目标路径。"""
    candidates = []
    if getattr(sys, "_MEIPASS", None):
        meipass = Path(sys._MEIPASS)
        candidates.extend([meipass / "config.yaml", meipass / "config.example.yaml"])
    candidates.extend([BASE_DIR / "config.yaml", BASE_DIR / "config.example.yaml"])
    for src in candidates:
        if src.exists():
            import shutil
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(src), str(dst))
            logger.info("copied config from %s -> %s", src, dst)
            return
    logger.warning("no config.yaml found (embedded or at %s), WebUI may not work", BASE_DIR)


# ── 房间状态持久化（重启后自动恢复运行中的房间） ──


_RUNNING_ROOMS_FILE = DATA_DIR / "running_rooms.json"


def _save_running_rooms() -> None:
    """把当前正在运行的房间 ID 记到 running_rooms.json（仅作历史备份/迁移线索）。

    注意：**启动时不再由托盘自己恢复房间**。恢复统一交给 WebUI 进程里的
    desired_states.json + supervisor（见 app/web/server.py 的 _auto_start_rooms），
    因为 Bot 的 asyncio Task 必须建在 uvicorn 的事件循环上。旧实现在托盘线程里
    新建事件循环再 close()，会留下「Task 已死但状态是 running」的僵尸，导致
    打开软件后房间根本不启动。
    """
    try:
        from app.process_manager import _inproc_bots, _procs
        # 冻结模式用 _inproc_bots，否则用 _procs
        running = _inproc_bots if getattr(sys, "frozen", False) else _procs
        room_ids = sorted(running.keys())
        _RUNNING_ROOMS_FILE.write_text(json.dumps(room_ids, ensure_ascii=False), encoding="utf-8")
        logger.info("saved %d running rooms: %s", len(room_ids), room_ids)
    except Exception as exc:
        logger.warning("save running rooms failed: %s", exc)


def _load_running_rooms() -> list[str]:
    """读取上次退出时运行中的房间 ID 列表。"""
    try:
        if not _RUNNING_ROOMS_FILE.exists():
            return []
        data = json.loads(_RUNNING_ROOMS_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [str(r) for r in data]
    except Exception as exc:
        logger.warning("load running rooms failed: %s", exc)
    return []


def _restore_running_rooms() -> None:
    """已废弃：不再由托盘自己启动房间。

    恢复统一交给 WebUI 侧的 `_auto_start_rooms()`（读 data/desired_states.json，
    在 uvicorn 的事件循环里启动）。这里保留空实现，避免旧调用点报错。
    """
    room_ids = _load_running_rooms()
    if room_ids:
        logger.info(
            "running_rooms.json 里有 %d 个房间，交由 WebUI 侧的期望状态自动启动: %s",
            len(room_ids), room_ids,
        )


def _create_tray_icon() -> None:
    """创建系统托盘图标."""
    try:
        import pystray
        from PIL import Image, ImageDraw
    except ImportError:
        logger.error("pystray or Pillow not installed. Run: pip install pystray pillow")
        return

    # 生成图标 — 按优先级搜索多个位置和文件名
    icon_size = 64
    icon_img = Image.new("RGBA", (icon_size, icon_size), (0, 0, 0, 0))

    icon_candidates = []
    # 1) PyInstaller 打包目录 (_MEIPASS)
    if getattr(sys, "_MEIPASS", None):
        meipass = Path(sys._MEIPASS)
        icon_candidates.extend([
            meipass / "figs" / "icon.png",
            meipass / "figs" / "logo.png",
        ])
    # 2) .exe 同级目录
    icon_candidates += [
        BASE_DIR / "figs" / "icon.png",
        BASE_DIR / "figs" / "logo.png",
        BASE_DIR / "assets" / "figs" / "icon.png",
        BASE_DIR / "assets" / "figs" / "logo.png",
    ]
    loaded = False
    for lp in icon_candidates:
        if lp.exists():
            try:
                icon_img = Image.open(lp).resize((icon_size, icon_size))
                logger.info("loaded icon from %s", lp)
                loaded = True
                break
            except Exception as exc:
                logger.debug("failed to load %s: %s", lp, exc)
                continue
    if not loaded:
        draw = ImageDraw.Draw(icon_img)
        draw.ellipse([0, 0, icon_size - 1, icon_size - 1], fill="#00A1D6")
        draw.text((16, 12), "A", fill="white")

    def on_open(icon: pystray.Icon, item: pystray.MenuItem) -> None:
        _show_main_window()

    def on_set_port(icon: pystray.Icon, item: pystray.MenuItem) -> None:
        _prompt_port()

    def on_reset_pwd(icon: pystray.Icon, item: pystray.MenuItem) -> None:
        _reset_admin_password()

    def on_view_logs(icon: pystray.Icon, item: pystray.MenuItem) -> None:
        threading.Thread(target=_view_logs, daemon=True).start()

    def on_exit(icon: pystray.Icon, item: pystray.MenuItem) -> None:
        global _WEBVIEW_EXITING
        _save_running_rooms()
        # 先关原生窗口（不然 WebView2 的循环还挂着）。必须先放行 closing 拦截，
        # 否则 destroy() 会被 _on_closing 当成「用户点 X」收进托盘、退不出去。
        _WEBVIEW_EXITING = True
        try:
            if _WEBVIEW_WIN is not None:
                _WEBVIEW_WIN.destroy()
        except Exception:  # noqa: BLE001
            pass
        icon.stop()
        _stop_webui()
        _release_lock()
        _stop_event.set()
        os._exit(0)

    label = f"Ayabot 直播间机器人 (端口 {_port})"
    menu = pystray.Menu(
        pystray.MenuItem("🌐 打开管理后台", on_open, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("🔌 设置端口", on_set_port),
        pystray.MenuItem("🔑 重置管理员密码", on_reset_pwd),
        pystray.MenuItem("📋 查看日志", on_view_logs),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("❌ 退出", on_exit),
    )

    icon = pystray.Icon("ayabot", icon_img, label, menu)
    if _WEBVIEW_OK:
        # 主线程要留给 WebView2 的消息循环 → 托盘循环放到后台线程
        icon.run_detached()
    else:
        icon.run()


def _unblock_self() -> None:
    """去掉 exe 上的 Zone.Identifier（「下载自 Internet」标记）。

    从浏览器下载的 exe 会被打上这个备用数据流，于是每次双击都弹
    「无法验证发布者。你确定要运行此软件吗？」。用户点过第一次「运行」之后
    我们主动清掉标记，后续启动就不再弹（和手工「右键→属性→解除锁定」等价）。
    这只是绕开提示，不等于代码签名 —— 要彻底消除需要 Authenticode 证书。
    """
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return
    try:
        import ctypes

        exe = str(Path(sys.executable))
        stream = exe + ":Zone.Identifier"
        if not os.path.exists(stream):
            return
        ok = ctypes.windll.kernel32.DeleteFileW(ctypes.c_wchar_p(stream))
        if ok:
            logger.info("已解除 exe 的下载标记（下次启动不再弹发布者警告）")
        else:
            logger.info("解除下载标记失败（err=%s），下次启动仍会提示", ctypes.get_last_error())
    except Exception as exc:  # noqa: BLE001
        logger.debug("unblock self failed: %s", exc)


def _first_run_password_file() -> Path | None:
    """找出「需要展示给用户的初始密码文件」。

    只在**本次启动刚刚生成**随机密码时才弹（判据：文件 mtime 在最近 2 分钟内）。
    这是 B 方案（2026-11-22 用户选定）的配套：
      - 老用户升级 → 密码不变 → 不生成新提示文件 → 不打扰；
      - 全新安装 → 生成随机密码 + 该文件 → 弹出来让用户看到。
    早期实现还附加了「users.json 里有账号用 123456 也弹」的条件，那是 v2 逻辑
    （把老密码自动换随机密码）遗留的；B 方案下老用户密码不动，弹了反而误导。
    """
    p = DATA_DIR / "data" / "初始密码.txt"
    if not p.exists():
        return None
    try:
        if time.time() - p.stat().st_mtime < 120:
            return p
    except OSError:
        pass
    return None


def _show_password_file(path: Path) -> None:
    """用系统默认程序（记事本）打开初始密码文件，让用户能立刻看到账号密码。"""
    try:
        if sys.platform == "win32":
            os.startfile(str(path))  # type: ignore[attr-defined]
        else:
            import subprocess

            opener = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen([opener, str(path)])
        logger.info("initial password file opened: %s", path)
    except Exception as exc:  # noqa: BLE001
        logger.warning("could not open password file: %s", exc)


def _should_skip_existing(dst: Path, src: Path) -> bool:
    """目标已存在同名文件时，判断该不该跳过（保留目标）。

    为什么不能一律"目标优先"（踩过的坑，2026-11-22）：
      用户从源码版切到 EXE 版时，EXE 目录里往往已经有一个**早期测试留下的**
      `bot.db`（几百 KB、几十条记录），而源码版里是**几个月的真实数据**（MB 级、
      上万条）。若一律"不覆盖"，真实数据就会被永远封在旧目录里，用户看到的
      是"迁移了但没有房间数据"——比覆盖还糟。

    ⚠️ **另一个更严重的坑（同一天踩的）**：SQLite 的 `bot.db` / `bot.db-wal` /
    `bot.db-shm` 是**一组**，必须同进同出。早期实现只对 `*.db` 做了大小比较，
    `*.db-wal` 却按"目标已存在就跳过"处理 → 主库换成了新的、WAL 留着旧的，
    SQLite 打开直接 `database disk image is malformed`，用户以为"数据全没了"。
    （实际主库是好的，只是配错 WAL；换回正确的 4.1MB WAL 后 14042 条全部恢复。）

    ⚠️ **第三个坑（同日）**：`config.yaml` 是**全局/房间配置文件**，早期一律
    "目标已存在就跳过"，导致用户从源码版切到 EXE 版后**机器人的 API Key、
    模型、关键词回复、定时消息全都还是出厂默认值**（用户报"我的机器人配置
    好像没迁移过来"）。所以配置类文件必须**按内容新旧判断**，不能一律跳过。

    规则（只针对已知数据文件，宁保守不激进）：
      - **SQLite 数据库**（*.db）：源明显更大（≥1.5 倍且至少大 64KB）→ 用源替换；
        否则跳过（避免用空库冲掉现有数据）。
      - **WAL/SHM（*.db-wal / *.db-shm）**：**永远跟随主库**。
        调用方保证：主库决定用源时，配套的 wal/shm 一起用源（本函数返回 False）；
        主库决定保留目标时，配套的 wal/shm 也保留（返回 True）。
        这样绝不会出现"新主库 + 旧 WAL"的错配。
      - **配置文件 config.yaml**：源文件**更新（mtime 更晚）且不是出厂模板**时采用源。
        判据：
          ① 源 mtime 比目标晚（用户确实改过）
          ② 且源里有实质配置（`llm.api_key` 非空 / `llm.enabled=true` / 或文件明显更大）
        这样源码版里精心调过的 API Key、模型、关键词、定时消息能带过来，
        而不会被 EXE 侧那份出厂默认配置挡住。
      - **users.json 等状态类 JSON**：一律跳过（新程序可能已写入随机密码，覆盖会丢密码）。
        `templates.json` 例外：模板库是用户资产，源更新则采用源。
      - 其它文件：沿用"目标优先"（跳过）。
    """
    name_lower = dst.name.lower()
    try:
        dst_size = dst.stat().st_size
        src_size = src.stat().st_size
        dst_mtime = dst.stat().st_mtime
        src_mtime = src.stat().st_mtime
    except OSError:
        return True  # 拿不到大小就保守跳过

    if name_lower.endswith((".db", ".sqlite", ".sqlite3")):
        # 源库显著更大 → 认为它才是真数据，替换
        if src_size >= 64 * 1024 and src_size >= dst_size * 1.5:
            return False
        return True

    # 配置文件：源更新且有实质内容 → 采用源（否则用户调的 API Key 全丢）
    if name_lower in ("config.yaml", "config.yml"):
        if src_mtime <= dst_mtime:
            return True  # 源不比目标新，保留目标
        try:
            src_text = src.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return True
        # 可靠判据（不看文件大小 —— 出厂模板加上注释反而可能更大，那个启发式会误判）：
        #   ① api_key 有实际值（`api_key: sk-xxx`，而不是 `api_key: ''` / `api_key:`）
        #   ② 或存在 `enabled: true`
        #   ③ 或含用户自定义痕迹（关键词规则 / 定时消息文案 / 自定义签文）
        has_api_key = bool(
            re.search(r"^\s*api_key:\s*[\"']?[A-Za-z0-9_\-]{8,}", src_text, re.M)
        )
        has_enabled = bool(re.search(r"^\s*enabled:\s*true\s*$", src_text, re.M | re.I))
        has_custom = bool(
            re.search(r"^\s*(keyword_reply|periodic_messages_list|custom_fortunes):", src_text, re.M)
        )
        has_real_cfg = has_api_key or has_enabled or has_custom
        return not has_real_cfg

    # 模板库是用户资产：源更新则采用源
    if name_lower == "templates.json":
        return src_mtime <= dst_mtime

    if name_lower.endswith(".json"):
        return True

    return True


def _db_family_base(name: str) -> str | None:
    """若这是 SQLite 的配套文件（-wal / -shm），返回主库文件名；否则 None。

    用于保证「主库决定用源 → wal/shm 也用源」的成对移动。
    """
    low = name.lower()
    for suffix in ("-wal", "-shm"):
        if low.endswith(suffix):
            return name[: -len(suffix)]
    return None



def _legacy_data_candidates() -> list[Path]:
    """列出可能藏着「旧版数据」的目录（按优先级）。

    用户的诉求（2026-11-22）：
      「EXE 运行的时候会创建数据文件夹，然后检测旧版的存储的路径，
        如果有文件就移动到新的数据文件夹里合并。」

    哪些算「旧版」：
      1. 环境变量 AYABOT_LEGACY_DATA 显式指定（用户手工兜底）；
      2. **exe 所在目录及其父目录**——最典型的便携用法：把 data/rooms 放 exe 旁边；
      3. **源码运行目录**（开发者从 Ayabot-main 跑过源码版，数据就在那儿）。
         冻结模式下 __file__ 指向临时解包目录（_MEIxxxx），**不能**用它推源码目录，
         所以源码候选只在非冻结时加入。

    只返回「看起来像数据根」的目录，避免把空目录当旧版。
    """
    cands: list[Path] = []
    env = os.environ.get("AYABOT_LEGACY_DATA")
    if env:
        cands.append(Path(env))

    frozen = getattr(sys, "frozen", False)
    if frozen:
        try:
            exe_dir = Path(sys.executable).parent
            cands.append(exe_dir)
            cands.append(exe_dir.parent)
        except Exception:  # noqa: BLE001
            pass
    else:
        # 源码模式：从本文件往上找带 app/ 的项目根
        try:
            here = Path(__file__).resolve().parent
            for up in (here, here.parent, here.parent.parent):
                if (up / "app").is_dir():
                    cands.append(up)
                    break
        except Exception:  # noqa: BLE001
            pass

    return cands


def _migrate_legacy_data() -> None:
    """把旧版数据**移动**到当前 DATA_DIR 并合并（不覆盖已有文件）。

    合并规则（重要，宁少勿错）：
      - 目标已存在的文件多数**跳过**（保留目标，避免把新密码/新状态冲掉）；
      - **例外：SQLite 数据库**若源明显更大（≥1.5 倍且至少 64KB）→ 认为源才是真数据，
        用源替换，替换前把目标备份成 `<名字>.premigrate_<时间戳>` 以便回退。
        （踩过的坑：EXE 目录里常有早期测试留下的几百 KB 小库，而源码版是几个月的
        上万条真实记录；一律跳过会导致用户"迁移了但看不到数据"。）
      - `users.json` 等 JSON 一律跳过（新程序可能已写入随机密码，覆盖会丢密码）；
      - 目录递归创建，逐文件搬运；
      - 搬完的旧文件删除（用户明确要求"**移动**"），顺手删掉空目录；
      - 整段用 try 包住，任何失败只记日志不阻断启动（数据迁移失败不至于让程序起不来）。
    """
    moved = skipped = 0
    sources: list[str] = []
    try:
        target = DATA_DIR.resolve()
        for root in _legacy_data_candidates():
            try:
                src = root.resolve()
            except OSError:
                continue
            if src == target or not src.is_dir():
                continue
            # 候选目录里必须是"像一个 Ayabot 数据根"：有 data/ 或 rooms/ 或 config.yaml
            looks_like_data = any(
                (src / name).exists() for name in ("data", "rooms", "config.yaml", "accounts")
            )
            if not looks_like_data:
                continue
            # 若候选其实就是当前 DATA_DIR 的父级（例如 exe 放在 Ayabot\ 里），跳过自身
            if target.parent == src or str(target).startswith(str(src) + os.sep):
                continue

            logger.info("legacy data found: %s", src)
            migrated_here = 0
            for item in src.iterdir():
                # 只搬数据类条目，不搬 exe/源码/日志等杂物
                if item.name not in {"data", "rooms", "accounts", "config.yaml"}:
                    continue
                try:
                    if item.is_dir():
                        # 先决定每个主库「用源还是用目标」，让配套的 -wal/-shm 跟随它。
                        # 否则会出现「新主库 + 旧 WAL」→ SQLite 报 database disk image is malformed。
                        db_family_decision: dict[str, bool] = {}
                        for f in item.rglob("*"):
                            if not f.is_file():
                                continue
                            if _db_family_base(f.name) is None and f.name.lower().endswith(
                                (".db", ".sqlite", ".sqlite3")
                            ):
                                dst_probe = target / f.relative_to(src)
                                if dst_probe.exists():
                                    db_family_decision[f.name] = _should_skip_existing(dst_probe, f)

                        for f in item.rglob("*"):
                            if not f.is_file():
                                continue
                            rel = f.relative_to(src)
                            dst = target / rel
                            if dst.exists():
                                base = _db_family_base(f.name)
                                if base is not None:
                                    # 配套文件：严格跟随主库的决定（主库用源 → 我也用源）
                                    skip = db_family_decision.get(base, True)
                                else:
                                    skip = _should_skip_existing(dst, f)
                                if skip:
                                    skipped += 1
                                    continue
                                # 替换前把目标备份到 .premigrate_<时间戳>，可回退
                                try:
                                    stamp = time.strftime("%Y%m%d_%H%M%S")
                                    backup = dst.with_name(dst.name + f".premigrate_{stamp}")
                                    shutil.copy2(str(dst), str(backup))
                                    logger.info("replacing %s (target %d B < source %d B), backup=%s",
                                                dst.name, dst.stat().st_size, f.stat().st_size, backup.name)
                                except Exception as exc:  # noqa: BLE001
                                    logger.warning("backup before replace failed: %s", exc)
                                dst.unlink(missing_ok=True)
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.move(str(f), str(dst))
                            moved += 1
                            migrated_here += 1
                    else:
                        dst = target / item.name
                        if dst.exists() and _should_skip_existing(dst, item):
                            skipped += 1
                            continue
                        if dst.exists():
                            try:
                                stamp = time.strftime("%Y%m%d_%H%M%S")
                                shutil.copy2(str(dst), str(dst.with_name(dst.name + f".premigrate_{stamp}")))
                            except Exception:  # noqa: BLE001
                                pass
                            dst.unlink(missing_ok=True)
                        target.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(item), str(dst))
                        moved += 1
                        migrated_here += 1
                except Exception as exc:  # noqa: BLE001
                    logger.warning("migrate %s failed: %s", item, exc)

            # 清掉搬空的旧目录（只删空目录，删不掉说明还有东西，安全）
            try:
                for sub in sorted(src.rglob("*"), key=lambda p: len(p.parts), reverse=True):
                    if sub.is_dir() and not any(sub.iterdir()):
                        sub.rmdir()
            except Exception:  # noqa: BLE001
                pass

            if migrated_here:
                sources.append(f"{src} ({migrated_here})")

        if moved or skipped:
            logger.info(
                "legacy data migration: moved=%d skipped(exists)=%d from=%s",
                moved, skipped, "; ".join(sources) or "-",
            )
    except Exception as exc:  # noqa: BLE001
        logger.warning("legacy data migration aborted: %s", exc)


def main() -> None:
    # 单实例检查
    if not _acquire_lock():
        logger.warning("another instance already running, exiting")
        return

    _unblock_self()

    logger.info("Ayabot starting… data dir: %s", DATA_DIR)

    # 迁移旧版数据：EXE 首次运行时把「exe 同级 / 源码目录」里的 data、rooms、
    # accounts、config.yaml 移动到自己的数据目录，让用户从源码版切到 EXE 版时数据不丢。
    # 必须在 _copy_embedded_config 之前跑 —— 否则会先释放一份空模板配置，
    # 让"目标已存在则不覆盖"的规则把旧配置挡在门外。
    _migrate_legacy_data()

    # 确保 config.yaml 存在（优先嵌入式，降级到 exe 同级）
    cfg_dst = DATA_DIR / "config.yaml"
    if not cfg_dst.exists():
        _copy_embedded_config(cfg_dst)

    # 启动 WebUI — 传入配置路径确保 init_app 能正确解析
    cfg_path = str(DATA_DIR / "config.yaml")
    _start_webui(config_path=cfg_path)

    # 自动恢复之前运行的房间
    _restore_running_rooms()

    # 首次启动（或从老版本升级上来）时，把自动生成的随机密码摊给用户看 ——
    # 否则他会不知道密码是什么，只能去翻 data 目录。
    pw_file = _first_run_password_file()
    if pw_file is not None:
        threading.Thread(target=_show_password_file, args=(pw_file,), daemon=True).start()

    # 管理后台窗口：优先原生 WebView2 窗口（不走系统浏览器）；不可用则回退浏览器。
    use_webview = _webview_available() and _create_main_window()

    # 延迟到端口就绪后显示窗口
    threading.Thread(target=_delayed_show_window, daemon=True).start()

    if use_webview:
        # 主线程必须留给 WebView2 消息循环；托盘在后台线程（run_detached）
        logger.info("tray icon starting (detached) + webview main loop…")
        threading.Thread(target=_create_tray_icon, daemon=True).start()
        _run_webview_loop()
    else:
        logger.info("tray icon starting…")
        _create_tray_icon()


if __name__ == "__main__":
    main()
