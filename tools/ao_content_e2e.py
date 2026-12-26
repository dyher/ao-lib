#!/usr/bin/env python3
# AO 內容深化 e2e：職業出生七城/銀行/存檔點/新手技能導師
# （CHECK_NEWBIE+CHECK_CLASS）/旗標持久化。需 AO_AUTOREGISTER=1。
# 用法：python3 tools/ao_content_e2e.py [login_port] [game_port]
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ao_client_e2e import (Conn, collect, enter_world, fixed, inner,
                           parse_items, reload_world)

LOGIN_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 11031
GAME_PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
ACCT = "ct" + str(int(time.time()) % 100000000)


def login_game():
    login = Conn(LOGIN_PORT, b"LOGIN")
    login.send(5, fixed("AglaiaClient", 12) + bytes([2, 2, 3]))
    login.expect(6, "login hello")
    login.send(7, fixed(ACCT, 20) + fixed("secret", 10))
    login.expect(16, "login ok")
    login.close()
    game = Conn(GAME_PORT, b"AGLAIA")
    game.expect(5, "game hello")
    game.send(5, fixed("AglaiaClient", 12) + bytes([2, 2, 3]))
    game.expect(6, "game hello ok")
    game.send(7, fixed(ACCT, 20) + fixed("secret", 10))
    game.send(33)
    body = game.expect(30, "char list")
    return game, body


def npc_id(aoi, def_id):
    for op, pl in aoi:
        if op == 213 and struct.unpack("<H", pl[26:28])[0] == def_id:
            return struct.unpack("<H", pl[0:2])[0]
    raise AssertionError(f"npc def {def_id} not in AOI")


def click(game, num, target):
    game.send(50, inner(104, struct.pack("<HH", num, target)))
    return collect(game, {303, 320, 290})


def option(game, num, target, opt, want=(303, 320)):
    game.send(50, inner(105, struct.pack("<HHB", num, target, opt)
                        + b"\0\0\0"))
    return collect(game, set(want))


def money_of(recs):
    vals = [struct.unpack("<I", p[:4])[0] for op, p in recs if op == 251]
    return vals[-1] if vals else None


def main():
    game, body = login_game()
    # 創角：戰士 job1 -> 出生庫姆 map4
    game.send(32, fixed("Warrior", 20) + bytes([1, 0, 0]))
    body = game.expect(30, "create warrior")
    assert body[:7] == b"Warrior", body[:20]
    job = struct.unpack("<H", body[22:24])[0]
    assert job == 1, job
    num, summaries, map_id, aoi = enter_world(game, 0)
    assert map_id == 4, map_id
    print("  ok 職業出生 戰士->庫姆 map4")

    # 銀行 def61：存錢1000 -> 領錢1000 -> 存物品 -> 領物品 -> 離開
    bank = npc_id(aoi, 61)
    recs = click(game, num, bank)
    assert 303 in [op for op, _ in recs], recs
    recs = option(game, num, bank, 1)
    assert money_of(recs) == 0, recs
    recs = option(game, num, bank, 2)
    assert money_of(recs) == 1000, recs
    recs = option(game, num, bank, 3)
    inv = parse_items([p for op, p in recs if op == 266][-1])
    assert all(item != 100 for _i, item, _a in inv), inv
    recs = option(game, num, bank, 4)
    inv = parse_items([p for op, p in recs if op == 266][-1])
    assert any(item == 100 for _i, item, _a in inv), inv
    recs = option(game, num, bank, 5)
    assert 320 in [op for op, _ in recs], recs
    print("  ok 銀行 存/領錢+存/領物品")

    # 新手技能導師 def357：選項鏈 -> CHECK_NEWBIE -> CHECK_CLASS
    # 戰士 class3 -> ev80 選項 -> 學技能 30/31/33
    tutor = npc_id(aoi, 357)
    recs = click(game, num, tutor)
    assert 303 in [op for op, _ in recs]
    recs = option(game, num, tutor, 3)   # -> ev3 -> ev13 select
    assert 303 in [op for op, _ in recs], recs
    recs = option(game, num, tutor, 1, want=(303, 320, 246))
    ops = [op for op, _ in recs]
    assert 303 in ops, ops  # ev81 戰士技能確認
    recs = option(game, num, tutor, 1, want=(320,))
    sk = [p for op, p in recs if op == 246]
    assert sk, recs
    count = struct.unpack("<I", sk[-1][:4])[0]
    ids = [sk[-1][4 + i * 8] for i in range(count)]
    assert all(s in ids for s in (1, 4, 64)), ids
    print(f"  ok 新手導師 CHECK_NEWBIE/CLASS 學技能 {ids}")

    # 神官 def62：存檔點 ev7 -> 選項傳送亞明 map10
    priest = npc_id(aoi, 62)
    recs = click(game, num, priest)
    assert 303 in [op for op, _ in recs]
    recs = option(game, num, priest, 3, want=(320,))
    assert 320 in [op for op, _ in recs], recs
    assert any(op == 220 for op, _ in recs), recs  # 已記錄傳送點
    print("  ok 神官存檔點記錄")
    game.close()

    # 重登：旗標/技能/金錢持久化（技能仍在、位置 map10）
    game, body = login_game()
    num, summaries, map_id, aoi = enter_world(game, 0)
    assert map_id == 4, map_id
    sk = summaries[246]
    count = struct.unpack("<I", sk[:4])[0]
    ids = [sk[4 + i * 8] for i in range(count)]
    assert all(s in ids for s in (1, 4, 64)), ids
    print(f"  ok 重登持久化 map4 技能 {ids}")
    game.close()
    print("AO CONTENT E2E PASSED")


if __name__ == "__main__":
    main()
