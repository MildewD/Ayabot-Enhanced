#!/usr/bin/env python3
"""
Ayabot — Bilibili Live Robot
─────────────────────────────
Usage:
    python -m app.main                    # 默认加载 config.yaml
    python -m app.main --room 12345       # 加载 rooms/12345/config.yaml
    python -m app.main --room init 12345  # 初始化房间目录（从根 config.yaml 复制）
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import shutil
import sys
import time
from pathlib import Path

from .config import (
    ensure_room_dirs,
    load_config,
    migrate_legacy_data,
)


def _setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def _install_exception_hooks() -> None:
    """把未捕获异常写进日志，避免进程静默退出（Windows 上尤其重要）。"""
    logger = logging.getLogger("bili-live-robot")

    def _excepthook(exc_type, exc, tb):  # noqa: ANN001
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc, tb)
            return
        logger.critical("unhandled exception", exc_info=(exc_type, exc, tb))

    sys.excepthook = _excepthook


async def _run(config_path: str) -> None:
    # 按需导入（避免 init 操作时触发 bilibili_api 等依赖）
    from .auth import AuthManager, CredentialError  # noqa: PLC0415
    from .bot import LiveRobot  # noqa: PLC0415

    config = load_config(config_path)
    _setup_logging(config.runtime.log_level)
    asyncio.get_running_loop().set_exception_handler(
        lambda loop, ctx: logging.getLogger("bili-live-robot").error(
            "asyncio loop error: %s", ctx.get("message"), exc_info=ctx.get("exception")
        )
    )

    from app.web.server import init_app  # noqa: PLC0415
    init_app(config, config_path=config_path)

    auth = AuthManager(config)
    try:
        credential = await auth.prepare_credential()
    except CredentialError as exc:
        # 凭证不可用且未配置等待登录：给出可操作的提示，而不是抛栈
        auth.mark_needs_login(str(exc))
        logging.getLogger("bili-live-robot").error("%s", exc)
        return
    auth.start_refresh_loop(credential)

    robot = LiveRobot(config=config, credential=credential, auth=auth)
    try:
        await robot.run()
    finally:
        await auth.stop()


_BOT_LOCK_NAME = "bot.lock"


def _pid_alive(pid: int) -> bool:
    """跨平台检查 PID 是否存活。

    注意：Windows 上 ``os.kill(pid, 0)`` 对非自身进程会抛 ``SystemError``
    / ``WinError 87``（不是干净的 OSError），存活探测不可靠，所以这里
    Windows 走 ctypes：``OpenProcess`` + ``GetExitCodeProcess``
    （STILL_ACTIVE=259 表示存活），与 os.kill 无关。
    """
    if os.name == "nt":
        try:
            import ctypes  # noqa: PLC0415
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            h = ctypes.windll.kernel32.OpenProcess(
                PROCESS_QUERY_LIMITED_INFORMATION, 0, int(pid)
            )
            if not h:
                return False
            try:
                code = ctypes.c_ulong()
                ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
                if not ok:
                    return False
                return code.value == STILL_ACTIVE
            finally:
                ctypes.windll.kernel32.CloseHandle(h)
        except Exception:  # noqa: BLE001 — 探测失败按存活处理？不，按退出去清理残留
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _acquire_room_lock(room_id: str) -> Path | None:
    """房间级跨进程互斥锁。

    返回加锁成功后的锁文件路径；返回 None 表示同房间已有存活 bot 进程，
    禁止重复启动。锁文件记录 pid + 启动时间戳，崩溃残留的僵尸锁会被
    存活探测自动接管（拿到锁的进程覆盖写入并放行）。
    """
    room_dir = ensure_room_dirs(room_id)
    lock_path = room_dir / "data" / _BOT_LOCK_NAME
    lock_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "pid": os.getpid(),
        "start": time.time(),
        "cmdline": " ".join(sys.argv),
    }

    if lock_path.exists():
        try:
            with lock_path.open("r", encoding="utf-8") as fh:
                old = json.load(fh)
            old_pid = int(old.get("pid", 0))
        except Exception:  # noqa: BLE001 — 损坏锁文件按僵尸处理
            old_pid = 0
        if old_pid and _pid_alive(old_pid):
            print(f"[room-lock] 房间 {room_id} 已有 bot 进程 pid={old_pid} 在运行，"
                  f"拒绝重复启动。")
            return None

    try:
        with lock_path.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
    except OSError as exc:
        print(f"[room-lock] 房间 {room_id} 写锁文件失败: {exc}")
        return None
    return lock_path


def _release_room_lock(lock_path: Path) -> None:
    """释放房间锁（正常/异常退出都调用，避免残留僵尸锁）。"""
    try:
        with lock_path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        if int(data.get("pid", -1)) == os.getpid():
            lock_path.unlink(missing_ok=True)
    except Exception:  # noqa: BLE001 — 释放尽力而为
        pass


def _init_room(room_id: str) -> None:
    """初始化房间目录: 复制 config.yaml + 迁移旧数据"""
    room_dir = ensure_room_dirs(room_id)
    target = room_dir / "config.yaml"
    if target.exists():
        print(f"Room {room_id} already exists: {target}")
        return

    sources = [
        Path("config.yaml"),
        Path("config.example.yaml"),
    ]
    for src in sources:
        if src.exists():
            shutil.copy2(str(src), str(target))
            print(f"Created room {room_id}: copied {src} → {target}")
            print(f"  Edit {target} to set room_display_id, port, etc.")
            # 迁移旧数据
            migrate_legacy_data(room_id)
            return

    print("No config.yaml or config.example.yaml found in project root!")
    sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ayabot Bilibili Live Robot")
    parser.add_argument("--room", type=str, default=None,
                        help="Room ID to run (uses rooms/<room_id>/config.yaml)")
    parser.add_argument("action", nargs="?", default=None,
                        help="Action: 'init' to initialize a room directory")

    args, _ = parser.parse_known_args()

    if args.action == "init":
        if not args.room:
            print("Usage: python -m app.main --room <room_id> init")
            sys.exit(1)
        _init_room(args.room)
        return

    # ── 确定配置文件路径 ──
    room_lock: Path | None = None
    if args.room:
        room_dir = ensure_room_dirs(args.room)
        config_path = str(room_dir / "config.yaml")
        if not Path(config_path).exists():
            print(f"Room config not found: {config_path}")
            print(f"  Run: python -m app.main --room {args.room} init")
            sys.exit(1)
        # 房间级跨进程互斥：同一房间禁止重复启动多个 bot 进程
        room_lock = _acquire_room_lock(str(args.room))
        if room_lock is None:
            sys.exit(1)
    else:
        config_path = "config.yaml"

    try:
        _install_exception_hooks()
        asyncio.run(_run(config_path))
    except KeyboardInterrupt:
        pass
    finally:
        if room_lock is not None:
            _release_room_lock(room_lock)


if __name__ == "__main__":
    main()
