"""验证凭证两份落点同步：读取取最新、保存两份都写。

用法：python scripts/check_credential_sync.py
"""
import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.auth import AuthManager  # noqa: E402

PASS = 0
FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name}")


def make_env():
    tmp = Path(tempfile.mkdtemp(prefix="ayabot_cred_"))
    room_data = tmp / "rooms" / "22758799" / "data"
    room_data.mkdir(parents=True)
    acc_dir = tmp / "accounts" / "3546940769831254"
    acc_dir.mkdir(parents=True)
    cfg = SimpleNamespace(
        account_uid="3546940769831254",
        storage=SimpleNamespace(sqlite_path=str(room_data / "bot.db")),
        auth=SimpleNamespace(credential_store_path=str(room_data / "credential.json")),
        credential=SimpleNamespace(sessdata="", bili_jct="", buvid3="", dedeuserid=""),
        room_display_id="22758799",
    )
    return tmp, room_data / "credential.json", acc_dir / "credential.json", cfg


def write_cred(path: Path, sess: str, jct: str):
    path.write_text(
        json.dumps(
            {
                "SESSDATA": sess,
                "bili_jct": jct,
                "buvid3": "buvid3-xyz",
                "DedeUserID": "3546940769831254",
                "ac_time_value": "ac-new",
            }
        ),
        encoding="utf-8",
    )


class FakeCred:
    def get_cookies(self):
        return {
            "SESSDATA": "SESS-NEW",
            "bili_jct": "JCT-NEW",
            "buvid3": "buvid3-xyz",
            "DedeUserID": "3546940769831254",
            "ac_time_value": "ac-new",
        }


def main():
    tmp, room_cred, acc_cred, cfg = make_env()
    auth = AuthManager(cfg)

    print("[1] 两份都存在时取 mtime 最新的那份")
    write_cred(room_cred, "SESS-OLD", "JCT-OLD")
    write_cred(acc_cred, "SESS-NEW", "JCT-NEW")
    now = time.time()
    os.utime(room_cred, (now - 3600, now - 3600))
    os.utime(acc_cred, (now, now))
    c = auth.load_credential_sync()
    check("accounts 更新 → 用 accounts 的", c.sessdata == "SESS-NEW")

    print("[2] 房间文件更新时用房间的（原来固定优先 accounts，会把刷新结果顶掉）")
    write_cred(room_cred, "SESS-FRESH", "JCT-FRESH")
    os.utime(room_cred, (now + 60, now + 60))
    c = auth.load_credential_sync()
    check("房间更新 → 用房间的", c.sessdata == "SESS-FRESH")

    print("[3] _save_credential 同时写两份")
    auth._save_credential(FakeCred())
    r = json.loads(room_cred.read_text(encoding="utf-8"))
    a = json.loads(acc_cred.read_text(encoding="utf-8"))
    check("房间落点已更新", r["SESSDATA"] == "SESS-NEW" and r["bili_jct"] == "JCT-NEW")
    check("accounts 落点已更新", a["SESSDATA"] == "SESS-NEW" and a["bili_jct"] == "JCT-NEW")
    check("两份内容一致", r == a)

    print("[4] 无 account_uid 时只写房间落点")
    tmp2, room2, _, cfg2 = make_env()
    cfg2.account_uid = ""
    auth2 = AuthManager(cfg2)
    auth2._save_credential(FakeCred())
    check("房间落点写入", json.loads(room2.read_text(encoding="utf-8"))["SESSDATA"] == "SESS-NEW")
    check("无 uid 不报错", True)

    print("[5] 候选路径：accounts + 房间")
    auth3 = AuthManager(cfg)
    paths = auth3._credential_candidate_paths()
    check("包含 accounts 路径", acc_cred in paths)
    check("包含房间路径", room_cred in paths)

    print("[6] 内容没变时不重复热换（原来每 120s 换一次，把刷新后的凭证顶回旧的）")
    auth4 = AuthManager(cfg)
    auth4._is_valid = lambda c: _async_true()

    async def _run():
        write_cred(room_cred, "SESS-A", "JCT-A")
        write_cred(acc_cred, "SESS-A", "JCT-A")
        first = await auth4.try_pick_up_new_credential()
        second = await auth4.try_pick_up_new_credential()
        # 内容变了 → 应该返回（真实刷新间隔数小时，mtime 会不同；测试里手动错开秒数）
        write_cred(room_cred, "SESS-B", "JCT-B")
        write_cred(acc_cred, "SESS-B", "JCT-B")
        t = time.time() + 120
        os.utime(room_cred, (t, t))
        os.utime(acc_cred, (t, t))
        third = await auth4.try_pick_up_new_credential()
        return first, second, third

    first, second, third = asyncio.run(_run())
    check("首次返回凭证", first is not None)
    check("内容没变 → 不返回", second is None)
    check("内容变了 → 返回新凭证", third is not None and third.sessdata == "SESS-B")

    print(f"\n结果: {PASS} 通过 / {FAIL} 失败")
    return 0 if FAIL == 0 else 1


async def _async_true():
    return True


if __name__ == "__main__":
    sys.exit(main())
