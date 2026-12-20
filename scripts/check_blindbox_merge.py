# -*- coding: utf-8 -*-
"""盲盒连发合并验证：连开 N 个只发一条「文案 + 总盈亏」。

用法:  python scripts/check_blindbox_merge.py
"""
from __future__ import annotations

import asyncio
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PASS: list[str] = []
FAIL: list[str] = []


def check(desc: str, got, want) -> None:
    ok = got == want
    (PASS if ok else FAIL).append(desc)
    print(f"  {'OK  ' if ok else 'FAIL'} {desc}")
    if not ok:
        print(f"         期望: {want!r}")
        print(f"         实际: {got!r}")


def check_true(desc: str, cond: bool, detail: str = "") -> None:
    (PASS if cond else FAIL).append(desc)
    print(f"  {'OK  ' if cond else 'FAIL'} {desc}" + (f"   [{detail}]" if detail and not cond else ""))


def build_robot(workdir: Path, features: dict):
    from app.bot import LiveRobot
    from app.config import load_config

    base = yaml.safe_load((ROOT / "config.example.yaml").read_text(encoding="utf-8"))
    base["storage"] = {"sqlite_path": str(workdir / "bot.db")}
    base["auth"] = {
        "auto_login": False,
        "credential_store_path": str(workdir / "cred.json"),
        "qr_poll_seconds": 1.0,
        "refresh_interval_seconds": 3600,
        "wait_for_login": False,
    }
    base["cooldown"] = dict(base.get("cooldown") or {}, thanks_user_seconds=0)
    feat = base.setdefault("features", {})
    feat.update(features)
    cfg = workdir / "config.yaml"
    cfg.write_text(yaml.safe_dump(base, allow_unicode=True, sort_keys=False), encoding="utf-8")

    robot = LiveRobot(config=load_config(str(cfg)))
    sent: list[str] = []

    async def collect(*, text: str, reply_uid=None) -> None:  # noqa: ANN001
        sent.append(text)

    robot._enqueue_message = collect  # type: ignore[assignment]
    return robot, sent


def blind_payload(*, uid=1001, uname="测试用户", name="心动盲盒", num=1,
                  cost_coin=15000, tip_coin=16000, rnd=None):
    """单个盲盒：花费 cost_coin（分），开出价值 tip_coin（分）。"""
    import time
    return {
        "uid": uid, "uname": uname, "giftName": name, "num": num,
        "price": cost_coin, "total_coin": cost_coin,
        "tid": "", "rnd": rnd or f"r{time.time_ns()}",
        "timestamp": 1792219000, "action": "投喂",
        "blind_gift": {
            "original_gift_name": "心动盲盒",
            "original_gift_price": cost_coin,
            "gift_tip_price": tip_coin,
        },
    }


GIFT_PAYLOAD = {
    "uid": 2002, "uname": "普通用户", "giftName": "辣条", "num": 1,
    "price": 100, "total_coin": 100, "tid": "", "rnd": "rnormal",
    "timestamp": 1792219000, "action": "投喂",
}


async def case_merge_consecutive(tmp: Path) -> None:
    """1. 连开 5 个盲盒 → 只发 1 条，且总盈亏正确。"""
    print("\n[1] 连开 5 个 → 合并成 1 条")
    w = tmp / "c1"; w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True,
        "blindbox_enabled": True,
        "blindbox_merge_enabled": True,
        "blindbox_merge_window_seconds": 1,
        "thanks_template": "感谢 {uname} 的 {gift_name}",
    })
    # 5 个盲盒，每个花 150 电池、开出 160 电池 → 每个 +10，合计 +50
    for _ in range(5):
        await robot._handle_gift_payload(dict(blind_payload()), "SEND_GIFT")
    check("送礼期间一条都没发", sent, [])
    await asyncio.sleep(1.3)   # 等窗口到期
    check_true("窗口到期后只发 1 条", len(sent) == 1, f"实际 {len(sent)} 条: {sent}")
    if sent:
        t = sent[0]
        check_true("含总盈亏 +50", "+50" in t, t)
        check_true("含连开次数 5", "5" in t, t)
        check_true("含用户名", "测试用户" in t, t)
    robot.store.close()


async def case_window_reset(tmp: Path) -> None:
    """2. 送礼间隔小于窗口 → 一直顺延，最后只发 1 条。"""
    print("\n[2] 持续送、间隔小于窗口 → 顺延合并")
    w = tmp / "c2"; w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True, "blindbox_enabled": True,
        "blindbox_merge_enabled": True, "blindbox_merge_window_seconds": 1,
    })
    for _ in range(4):
        await robot._handle_gift_payload(dict(blind_payload()), "SEND_GIFT")
        await asyncio.sleep(0.4)   # 小于 1 秒窗口，应不断重置
    check("持续送礼期间没发", sent, [])
    await asyncio.sleep(1.3)
    check_true("停手后只发 1 条", len(sent) == 1, f"{len(sent)} 条")
    if sent:
        check_true("合并了 4 次（+40）", "+40" in sent[0], sent[0])
    robot.store.close()


async def case_separate_windows(tmp: Path) -> None:
    """3. 两批之间停够窗口 → 分开发两条。"""
    print("\n[3] 两批之间停够窗口 → 分开发")
    w = tmp / "c3"; w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True, "blindbox_enabled": True,
        "blindbox_merge_enabled": True, "blindbox_merge_window_seconds": 1,
    })
    await robot._handle_gift_payload(dict(blind_payload()), "SEND_GIFT")
    await robot._handle_gift_payload(dict(blind_payload()), "SEND_GIFT")
    await asyncio.sleep(1.3)
    check_true("第一批发 1 条", len(sent) == 1, f"{sent}")
    await robot._handle_gift_payload(dict(blind_payload()), "SEND_GIFT")
    await asyncio.sleep(1.3)
    check("两批各发一条", len(sent), 2)
    robot.store.close()


async def case_non_blind_unaffected(tmp: Path) -> None:
    """4. 普通礼物不受影响，立刻发。"""
    print("\n[4] 普通礼物不受合并影响")
    w = tmp / "c4"; w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True, "blindbox_enabled": True,
        "blindbox_merge_enabled": True, "blindbox_merge_window_seconds": 5,
        "thanks_template": "感谢 {uname} 的 {gift_name}",
    })
    await robot._handle_gift_payload(dict(GIFT_PAYLOAD), "SEND_GIFT")
    check_true("普通礼物立刻发", len(sent) == 1, f"{sent}")
    robot.store.close()


async def case_merge_disabled(tmp: Path) -> None:
    """5. групп关掉合并 → 恢复逐个感谢。"""
    print("\n[5] 关掉合并 → 恢复每个都感谢")
    w = tmp / "c5"; w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True, "blindbox_enabled": True,
        "blindbox_merge_enabled": False,
        "thanks_template": "感谢 {uname} 的 {gift_name}",
    })
    for _ in range(3):
        await robot._handle_gift_payload(dict(blind_payload()), "SEND_GIFT")
    check("3 个盲盒发 3 条", len(sent), 3)
    robot.store.close()


async def case_profit_mixed(tmp: Path) -> None:
    """6. 盈亏混合 → 净额正确（赚 100 + 亏 350 = -250）。"""
    print("\n[6] 盈亏混合算净额")
    w = tmp / "c6"; w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True, "blindbox_enabled": True,
        "blindbox_merge_enabled": True, "blindbox_merge_window_seconds": 1,
    })
    # 花 150 开 160 → +10，连开 10 次 = +100
    for _ in range(10):
        await robot._handle_gift_payload(dict(blind_payload()), "SEND_GIFT")
    # 花 500 开 150 → -350
    await robot._handle_gift_payload(
        dict(blind_payload(cost_coin=50000, tip_coin=15000, name="心动盲盒")), "SEND_GIFT")
    await asyncio.sleep(1.3)
    check_true("发了 1 条", len(sent) == 1, f"{len(sent)}")
    if sent:
        check_true("净额 -250", "-250" in sent[0], sent[0])
    robot.store.close()


async def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="blindmerge_"))
    try:
        await case_merge_consecutive(tmp)
        await case_window_reset(tmp)
        await case_separate_windows(tmp)
        await case_non_blind_unaffected(tmp)
        await case_merge_disabled(tmp)
        await case_profit_mixed(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n" + "=" * 60)
    print(f"通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(" -", f)
        return 1
    print("BLINDBOX MERGE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
