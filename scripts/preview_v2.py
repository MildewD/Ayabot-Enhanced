"""本机预览 WebUI（新旧两版一起看）：用隔离的临时部署目录 + 临时账号起服务。

为什么不用 scripts/preview_ui.py：那个脚本把 SCRATCH 硬编码成了另一台机器的
绝对路径（C:/Users/shinshi/...），本机跑不起来。这里改成项目内临时目录，不再依赖外部路径。

不读写项目真实的 rooms/、data/、accounts/ —— 全部复制到 .preview/ 里跑。

用法:
    python scripts/preview_v2.py                # 默认 19896 端口
    python scripts/preview_v2.py 19900          # 指定端口
    python scripts/preview_v2.py 19900 /v2      # 起完直接打印要打开的地址
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 19896
START_PATH = sys.argv[2] if len(sys.argv) > 2 else "/v2"
USER = "preview"
PASS = "preview123"
SCRATCH = ROOT / ".preview" / "root"


def _pick_source_room() -> tuple[str, Path] | None:
    """优先用项目里已经配置过的房间当样本；没有就用内置最小样本。"""
    rooms_dir = ROOT / "rooms"
    if rooms_dir.exists():
        for d in sorted(rooms_dir.iterdir()):
            cfg = d / "config.yaml"
            if d.is_dir() and cfg.exists():
                return d.name, cfg
    return None


def prepare() -> str:
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    room_id = "10000001"
    room_dir = SCRATCH / "rooms" / room_id
    (room_dir / "data").mkdir(parents=True, exist_ok=True)

    picked = _pick_source_room()
    if picked:
        room_id, src_cfg = picked
        room_dir = SCRATCH / "rooms" / room_id
        (room_dir / "data").mkdir(parents=True, exist_ok=True)
        src = yaml.safe_load(src_cfg.read_text(encoding="utf-8")) or {}
        # 样本房间的库文件也拷一份，能看到真实排行/弹幕（只读副本，不影响原库）
        src_db = src_cfg.parent / "data" / "bot.db"
        if src_db.exists():
            shutil.copy2(src_db, room_dir / "data" / "bot.db")
    else:
        src = {"anchor_uid": 13951554, "room_display_id": 10000001, "room_name": "预览房间",
               "features": {"welcome_enabled": True, "thanks_enabled": True}}

    src["room_name"] = src.get("room_name") or "预览房间"
    src["storage"] = {"sqlite_path": "data/bot.db"}
    src["auth"] = dict(src.get("auth") or {}, credential_store_path="data/credential.json")
    src["web_ui"] = dict(
        src.get("web_ui") or {},
        enabled=True, host="127.0.0.1", port=PORT,
        username=USER, password=PASS, api_token="", api_domain="",
    )
    cfg = room_dir / "config.yaml"
    cfg.write_text(yaml.safe_dump(src, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return str(cfg)


def main() -> None:
    import uvicorn

    from app.config import load_config
    from app.web import server as srv

    cfg_path = prepare()
    srv.init_app(load_config(cfg_path), config_path=cfg_path)
    print(f"[preview] 旧版 http://127.0.0.1:{PORT}/", flush=True)
    print(f"[preview] 新版 http://127.0.0.1:{PORT}/v2", flush=True)
    print(f"[preview] 账号 {USER} / 密码 {PASS}", flush=True)
    print(f"[preview] 数据目录 {SCRATCH}（可随时删掉重来）", flush=True)
    uvicorn.run(srv.app, host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
