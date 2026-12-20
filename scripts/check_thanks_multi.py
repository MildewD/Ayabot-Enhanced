# -*- coding: utf-8 -*-
"""感谢类多模板验证：多模板优先、按时段过滤、随机、单条回归兜底。

覆盖五类：礼物 / 点赞 / 转发 / 关注 / 大航海。
用法:  python scripts/check_thanks_multi.py
"""
from __future__ import annotations

import asyncio
import shutil
import sys
import tempfile
from pathlib import Path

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


def build_robot(workdir: Path, features: dict, *, thanks_cd: int = 0):
    """构造一个不连 B 站的 LiveRobot，只测事件处理逻辑。"""
    import yaml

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
    base["cooldown"] = dict(base.get("cooldown") or {}, thanks_user_seconds=thanks_cd)
    feat = base.setdefault("features", {})
    feat.update(features)
    cfg_path = workdir / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(base, allow_unicode=True, sort_keys=False), encoding="utf-8")

    robot = LiveRobot(config=load_config(str(cfg_path)))
    sent: list[str] = []

    async def collect(*, text: str, reply_uid=None) -> None:  # noqa: ANN001
        sent.append(text)

    robot._enqueue_message = collect  # type: ignore[assignment]
    return robot, sent


GIFT_PAYLOAD = {
    "uid": 123456, "uname": "测试用户", "giftName": "爱心抱枕", "num": 2,
    "price": 1000, "total_coin": 2000, "tid": "tid-x", "rnd": "rnd-x",
    "timestamp": 1792219000, "action": "投喂",
}


async def send_gift(robot, sent, *, uid=123456):
    """走真实礼物处理路径（含去重，所以每次换 rnd）。"""
    import time
    payload = dict(GIFT_PAYLOAD, uid=uid, rnd=f"rnd-{time.time_ns()}")
    await robot._handle_gift_payload(payload, "SEND_GIFT")


async def send_like(robot, sent, *, uid=555, uname="点赞人"):
    await robot._on_like({"data": {"data": {"uid": uid, "uname": uname}}})


async def send_follow(robot, *, msg_type=2, uid=777, uname="关注人"):
    await robot._on_interact_word({
        "data": {"data": {"pb_decoded": {"msg_type": msg_type, "uid": uid, "uname": uname}}}
    })


async def send_guard(robot, *, level=3, uid=888, uname="舰长大人"):
    """level: 3=舰长 2=提督 1=总督"""
    await robot._on_guard_buy({
        "type": "GUARD_BUY",
        "data": {"data": {
            "uid": uid, "username": uname, "guard_level": level,
            "num": 1, "price": 198000, "start_time": 1792219000,
        }},
    })


# ────────────────────────────────────────────────────────────────
async def case_single_template_unchanged(tmp: Path) -> None:
    """1. 只配单条 → 与改动前完全一致（回归保护）。"""
    print("\n[1] 只配单条：回归保护")
    w = tmp / "c1"
    w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True,
        "thanks_template": "感谢 {uname} 的 {gift_name} x{gift_num}",
        "thanks_templates_list": None,
        "blindbox_enabled": False,
    })
    await send_gift(robot, sent)
    check("单条模板照旧生效", sent, ["感谢 测试用户 的 爱心抱枕 x2"])
    robot.store.close()


async def case_multi_random(tmp: Path) -> None:
    """2. 多条全天时段 → 连续触发能取到不止一种（证明真随机）。"""
    print("\n[2] 多条全天时段：真的会随机")
    w = tmp / "c2"
    w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True,
        "thanks_templates_list": [
            {"text": "文案A {uname}", "time_start": 0, "time_end": 23},
            {"text": "文案B {uname}", "time_start": 0, "time_end": 23},
            {"text": "文案C {uname}", "time_start": 0, "time_end": 23},
        ],
        "blindbox_enabled": False,
    })
    for i in range(40):
        await send_gift(robot, sent, uid=1000 + i)
    kinds = {t.split(" ")[0] for t in sent}
    check_true("40 次里出现了多种文案", len(kinds) >= 2, f"只出现 {kinds}")
    check_true("所有文案占位符都替换了", all("{uname}" not in t for t in sent))
    robot.store.close()


async def case_time_slot_filter(tmp: Path) -> None:
    """3. 只有一条落在当前小时 → 永远只取到那条。

    注意：单条 thanks_template 现在会被并入列表（_merge_single_into_list），
    所以这里必须把它也设成同一句，否则它会作为额外一条参与随机。
    """
    print("\n[3] 时段过滤：只在当前时段的模板才被选中")
    from app.bot import _now
    w = tmp / "c3"
    w.mkdir()
    now_h = _now().hour
    far_a, far_b = (now_h + 6) % 24, (now_h + 9) % 24
    robot, sent = build_robot(w, {
        "thanks_enabled": True,
        "thanks_templates_list": [
            {"text": "时段内 {uname}", "time_start": now_h, "time_end": now_h},
            {"text": "时段外 {uname}", "time_start": min(far_a, far_b), "time_end": max(far_a, far_b)},
        ],
        "blindbox_enabled": False,
    })
    for i in range(30):
        await send_gift(robot, sent, uid=2000 + i)
    check_true("没有取到时段外的模板", all("时段外" not in t for t in sent), str(set(sent)))
    check_true("确实取到了时段内那条", bool(sent) and all("时段内" in t for t in sent), str(set(sent)))
    robot.store.close()


async def case_fallback_to_single(tmp: Path) -> None:
    """4. 多模板全不在时段内 + 单条有值 → 退回单条。"""
    print("\n[4] 时段全不命中：退回单条模板")
    from app.bot import _now
    w = tmp / "c4"
    w.mkdir()
    now_h = _now().hour
    far_a, far_b = (now_h + 6) % 24, (now_h + 9) % 24
    robot, sent = build_robot(w, {
        "thanks_enabled": True,
        "thanks_template": "兜底单条 {uname}",
        "thanks_templates_list": [
            {"text": "时段外1 {uname}", "time_start": min(far_a, far_b), "time_end": max(far_a, far_b)},
            {"text": "时段外2 {uname}", "time_start": min(far_a, far_b), "time_end": max(far_a, far_b)},
        ],
        "blindbox_enabled": False,
    })
    await send_gift(robot, sent)
    check("退回单条兜底", sent, ["兜底单条 测试用户"])
    robot.store.close()


async def case_like_share_follow(tmp: Path) -> None:
    """5. 点赞 / 转发 / 关注 三类各验一遍。"""
    print("\n[5] 点赞 / 转发 / 关注")
    w = tmp / "c5"
    w.mkdir()
    robot, sent = build_robot(w, {
        "like_thanks_enabled": True,
        "like_thanks_templates_list": [{"text": "点赞谢 {uname}", "time_start": 0, "time_end": 23}],
        "share_thanks_enabled": True,
        "share_thanks_templates_list": [{"text": "转发谢 {uname}", "time_start": 0, "time_end": 23}],
        "follow_thanks_enabled": True,
        "follow_thanks_templates_list": [{"text": "关注谢 {uname}", "time_start": 0, "time_end": 23}],
        "blindbox_enabled": False,
    })
    await send_like(robot, sent)
    await send_follow(robot, msg_type=2)   # 关注
    await send_follow(robot, msg_type=3)   # 分享
    check("三类的多模板都被用上", sent, ["点赞谢 点赞人", "关注谢 关注人", "转发谢 关注人"])
    robot.store.close()


async def case_guard_by_level(tmp: Path) -> None:
    """6. 大航海三档各取自己的列表，不串档。"""
    print("\n[6] 大航海三档分流")
    w = tmp / "c6"
    w.mkdir()
    robot, sent = build_robot(w, {
        "guard_thanks_enabled": True,
        "guard_thanks_templates_list": {
            "captain": [{"text": "舰长谢 {uname} x{months}", "time_start": 0, "time_end": 23}],
            "commander": [{"text": "提督谢 {uname} x{months}", "time_start": 0, "time_end": 23}],
            "governor": [{"text": "总督谢 {uname} x{months}", "time_start": 0, "time_end": 23}],
        },
        "blindbox_enabled": False,
    })
    await send_guard(robot, level=3, uid=9001, uname="舰长A")
    await send_guard(robot, level=2, uid=9002, uname="提督B")
    await send_guard(robot, level=1, uid=9003, uname="总督C")
    check("三档各取各的模板", sent, ["舰长谢 舰长A x1", "提督谢 提督B x1", "总督谢 总督C x1"])
    robot.store.close()


async def case_guard_fallback(tmp: Path) -> None:
    """7. 大航海该等级没配多模板 → 退回该等级单条。"""
    print("\n[7] 大航海：缺该等级多模板时退回单条")
    w = tmp / "c7"
    w.mkdir()
    robot, sent = build_robot(w, {
        "guard_thanks_enabled": True,
        "guard_thanks_template_captain": "单条舰长 {uname}",
        "guard_thanks_templates_list": {
            "governor": [{"text": "总督多模板 {uname}", "time_start": 0, "time_end": 23}],
        },
        "blindbox_enabled": False,
    })
    await send_guard(robot, level=3, uid=9101, uname="舰长D")
    await send_guard(robot, level=1, uid=9102, uname="总督E")
    check("舰长回退单条、总督用多模板", sent, ["单条舰长 舰长D", "总督多模板 总督E"])
    robot.store.close()


async def case_blindbox_suffix(tmp: Path) -> None:
    """8. 盲盒盈亏后缀——合并关闭时仍走旧的「感谢语 + 电池」路径。

    注意：盲盒默认开启连发合并（blindbox_merge_enabled），会延迟结算成
    「文案 + 总盈亏」。这里显式关掉合并，验证的是**非合并路径**的旧行为。
    """
    print("\n[8] 盲盒盈亏后缀（合并关闭时）")
    w = tmp / "c8"
    w.mkdir()
    robot, sent = build_robot(w, {
        "thanks_enabled": True,
        "thanks_templates_list": [{"text": "盲盒谢 {uname}", "time_start": 0, "time_end": 23}],
        "blindbox_enabled": True,
        "blindbox_glassheart_enabled": False,
        "blindbox_merge_enabled": False,
    })
    payload = dict(
        GIFT_PAYLOAD,
        uid=9500, rnd="rnd-blind",
        blind_gift={"original_gift_name": "心动盲盒", "original_gift_price": 15000, "gift_tip_price": 16000},
        total_coin=15000, price=16000,
    )
    await robot._handle_gift_payload(payload, "SEND_GIFT")
    check_true("多模板文案保留，且拼上了电池盈亏",
               bool(sent) and sent[0].startswith("盲盒谢 测试用户") and "电池" in sent[0],
               str(sent))
    robot.store.close()


async def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="thanks_multi_"))
    try:
        await case_single_template_unchanged(tmp)
        await case_multi_random(tmp)
        await case_time_slot_filter(tmp)
        await case_fallback_to_single(tmp)
        await case_like_share_follow(tmp)
        await case_guard_by_level(tmp)
        await case_guard_fallback(tmp)
        await case_blindbox_suffix(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n" + "=" * 60)
    print(f"通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        print("\n失败项：")
        for f in FAIL:
            print(" -", f)
        return 1
    print("THANKS MULTI-TEMPLATE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
