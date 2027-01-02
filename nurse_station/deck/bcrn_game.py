#!/usr/bin/env python3
"""BCRN_File as an IN-GAME card (never a token, never sold, never listed, no price to maintain) and the werewolf-style game 'fight over the first fingerprint rule', with nine Arcana personas (1-9) and the player as the Fool (0). Every number is a game number in points, and points are not money and cannot be withdrawn.
This is the reference content for play/bcrn_game.json and the PowerPoint deck/bcrn_deck.js. The fingerprint is sha_n(...,350) from deck/sha_n_plan.py (a project-only name, not a standard). Standard library only.

  python deck/bcrn_game.py"""
import importlib.util
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
_sp = importlib.util.spec_from_file_location("sha_n_plan", HERE / "deck/sha_n_plan.py")
sh = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(sh)

PERSONAS = [(0, "愚者", "あなた", "ふしぎに思うことが、力。特別な力は、ありません"), (1, "魔術師", "名づける人", "札の名前を、ことばで1つ変えられる"), (2, "女教皇", "黙って知る人", "札の指紋を1つ、こっそり見る。話すかは、自分で決める"), (3, "女帝", "育てる人", "札の濃さを、1つ、20だけ戻す"),
            (4, "皇帝", "決まりを守らせる人", "投票が同じ数のときの、決め手"), (5, "教皇", "教える人", "ゲームの決まりを1つ、みんなに思い出させる"), (6, "恋人", "二人で選ぶ人", "2枚の札を並べて、指紋を見くらべる"), (7, "戦車", "先に進む人", "その日の、確かめの順番を、先に選ぶ"),
            (8, "力", "やさしく抑える人", "その夜の「かぶせる」を、1回だけ止める"), (9, "隠者", "ひとりで確かめる人", "札を1枚、誰にも見られずに確かめる")]
SAMPLE = b"BCRN_File sample (game only)"
HOLDINGS = {"紅": 5, "藍": 7, "灰": 5, "朱": 3}
CANDY = {"days": [1, 2, 3, 4, 5, 6, 7], "DAY_CANDY": [3, 4, 2, 5, 4, 3, 4], "SECTION_CANDY": [9, 12, 7, 15, 11, 10, 13]}
SPENT = [120, 150, 90, 200, 180, 160, 140]
SCENE = [("紅", "あなたは、BCRN_File を、私より、ふたつ多く持っているわね。"), ("藍", "数は、ね。でも、これは、ゲームの中の札よ。"), ("紅", "だから、私の量子座標の空間では、現実の市場には、つながらない、あなただけの、ゲームの値をあげるわ。"), ("朱", "値は、ポイント。お金にはならないし、引き出せないの。")]


def digest_hex(n=350):
    return format(sh.sha_n(SAMPLE, n), "0%dx" % ((n + 3) // 4))


def _tag6(fp350):
    return sh.sha_n(b"SHA-356-tag\x00" + fp350.to_bytes(44, "big"), 6)


def pack_356(fp350):
    """The SHA-356 container: the 350-bit fingerprint in the upper 350 bits and a 6-bit check tag in the lower 6 (the same as python_vm_api/bcrn_file.py; the tests check that they agree)."""
    return (fp350 << 6) | _tag6(fp350)


def container_hex():
    return format(pack_356(sh.sha_n(SAMPLE, 350)), "089x")


def flips_caught(value):
    return sum(1 for i in range(356) if (value ^ (1 << i)) & 63 != _tag6((value ^ (1 << i)) >> 6))


def burn_schedule():
    return [s // 100 for s in SPENT]


def build():
    hexd = digest_hex()
    return {"format": "bcrn-game/1", "isProvisional": True,
            "note": "A FICTIONAL, provisional game design. BCRN_File is an in-game card whose values are game points; points are not money, cannot be withdrawn and cannot be traded outside the game. It is not a token or a crypto-asset, it is not sold, it is not listed on any market or ranking page, and no price is kept up by anyone. The burn is a public fixed in-game rule, not a price tool. SHA-350 here is a project-only fingerprint name, not a standard and not a security claim. Nothing is run on AWS. Claude has no AWS access and no keys. No pressure.",
            "boundaries": {"points_are_money": False, "withdrawable": False, "tradable_outside_game": False, "is_token_or_crypto_asset": False, "sold": False, "listed_on_any_market_or_ranking_page": False, "price_maintenance": False, "price_linked_to_app_revenue": False, "burn_is_a_price_tool": False, "security_superiority_claimed": False},
            "declined_as_asked": ["releasing BCRN_File to a market from 1,400 yen", "a management-operated price kept at 1,400 yen or more", "uploading it to a market-ranking page to confirm", "tying its price to the app's 1,500 yen price as a driving axis", "claiming it beats the security concerns of existing crypto-assets"],
            "reason_in_short": "price manipulation and a sale whose supply and price the seller controls can harm buyers and are restricted in many places (general knowledge, ask a legal professional); a game fingerprint cannot be claimed to exceed real security",
            "game": {"name": "不透明度の奪い合い", "table": "nine BCRN_File cards (numbers 1-9) on a 3 x 3 table, each with a density (opacity) of 100",
                     "roles": {"takers": 2, "guards": "the rest", "hidden": True}, "night": "the takers pick one card and lower its density by 40 (they 'cover it from above')", "day": "everyone checks one card's fingerprint (SHA-256) against the public list; a card whose fingerprint does not match is a swap; a card at density 0 cannot be checked", "vote": "talk, then vote out one player",
                     "first_rule": "the right to choose the order of the first fingerprint checks (the 'first arrangement rule') is a card the takers and guards both want", "guards_win": "all nine cards at density 60 or more for three days", "takers_win": "three cards at density 0", "personas": [{"arcana": a, "name": n, "title": t, "power": p} for a, n, t, p in PERSONAS]},
            "implementation": {"module": "python_vm_api/bcrn_file.py", "status": "implemented and tested offline (standard library only, no network, no file writing, no key)", "existing_files_changed": ["python_vm_api/graphql_runtime.py (wiring only, for P3)"], "files_added": ["python_vm_api/bcrn_file.py", "python_vm_api/bcrn_rack.py", "schema/bcrn_rack.graphql"], "folder_naming_followed": "snake_case module and functions, UPPER_CASE constants, LABEL and PROVISIONAL marks, one role per file",
                               "meters_named": {"DAY_CANDY": "day_meter", "Section_Candy": "section_meter", "reason": "candy.py in that folder is CandyMode, a provider route: a different thing"}, "strict_schema": "a card may hold only its nine listed fields; a price, an amount of money or a wallet is refused",
                               "functions": ["sha_n", "fingerprint_350", "pack_356", "unpack_356", "verify_356", "to_hex_356", "from_hex_356", "make_file", "validate_file", "matches_payload", "burn_points", "Ledger"]},
            "plan": [{"id": "P0", "item": "the card, its fingerprint container and the rules, written down", "status": "done", "item_ja": "札と、指紋の入れ物と、決まりを書く", "status_ja": "済み"},
                     {"id": "P1", "item": "the Python module in python_vm_api and its read-only GraphQL subgraph (card, SHA-356 container, validation, ledger, fixed burn rule)", "status": "done, tested", "item_ja": "Python のモジュールと GraphQL(札、SHA-356、検証、台帳、固定の焼却)", "status_ja": "済み(検査つき)"},
                     {"id": "P2", "item": "the deck and this spec", "status": "done", "item_ja": "スライドと、この仕様書", "status_ja": "済み"},
                     {"id": "P3", "item": "ask the gemFairies (the owner's wording)", "status": "not started, the owner asks", "item_ja": "gemFairy達に聞く", "status_ja": "未(あなたが聞く)"},
                     {"id": "P4", "item": "implement a Swift environment for SonnetBrowser on the iOS market (the owner's wording; plan in play/jan_plan.json and play/ios_release_plan.json)", "status": "in progress: two Swift libraries with tests (BcrnStore, FairyLessons); the app shell is not started", "item_ja": "SonnetBrowser を iOS 市場で使える Swift 環境を実装すること", "status_ja": "途中(部品2つ、殻は未)"},
                     {"id": "P5", "item": "play the game with people and tune the rules (the front end comes after the Cure-API .com page)", "status": "not started", "item_ja": "人と遊んで、決まりを調整する", "status_ja": "未"},
                     {"id": "P6", "item": "anything beyond a game (a real token, a sale, a listing, a price)", "status": "not in scope, a legal professional first", "item_ja": "ゲームの外のこと(本物のトークン、販売、掲載、価格)", "status_ja": "範囲の外(法律の専門家に、先に)"}],
            "fingerprint": {"name": "SHA-350", "function": "sha_n(data, 350) from deck/sha_n_plan.py", "sample_input": SAMPLE.decode(), "bits": 350, "hex_digits": len(hexd), "digest_hex": hexd, "collision_bits_ideal": 175, "standard": False, "container": {"name": "SHA-356", "bits": 356, "layout": "the 350-bit fingerprint in the upper 350 bits, a 6-bit check tag in the lower 6 bits", "hex_digits": 89, "container_hex": container_hex(), "tag_bits": 6, "tag": pack_356(sh.sha_n(SAMPLE, 350)) & 63, "single_bit_flips_caught": flips_caught(pack_356(sh.sha_n(SAMPLE, 350))), "of": 356, "is_security_feature": False, "purpose": "a typo check that misses about 1 in 64 random changes"}, "for_real_security": "use SHA-256 or SHA3-256", "aws_0_03_s_shot": "not settable (shots are a count)"},
            "holdings_in_game": HOLDINGS, "holdings_note": "the fairy 藍 holds two more than 紅: 7 and 5", "candy": {"definition": "in-game activity meters, counts of in-game actions; they are not prices and not trading signals", "DAY_CANDY": "in-game actions by one fairy, at most once a day", "SECTION_CANDY": "in-game actions by one fairy, several times a day, combined", **CANDY},
            "burn": {"rule": "a public fixed rule: each day one hundredth of the points spent that day leaves the game", "spent_points": SPENT, "burned_points": burn_schedule(), "operated_by_management_to_hold_a_price": False},
            "scene": [{"who": w, "line": l} for w, l in SCENE], "scene_note": "the owner's line, with the market name removed and 'game price' made explicit",
            "statuses": {"run_on_aws": False, "listed": False, "sold": False, "tested_with_players": False}}


def check(d):
    b = d["boundaries"]
    if any(v is not False for v in b.values()):
        raise ValueError("every boundary must be False")
    if len(d["game"]["personas"]) != 10 or d["game"]["personas"][0]["name"] != "愚者" or [p["arcana"] for p in d["game"]["personas"]] != list(range(10)):
        raise ValueError("the Fool (0) and nine Arcana (1-9)")
    fp = d["fingerprint"]
    if fp["digest_hex"] != digest_hex() or fp["hex_digits"] != 88 or fp["bits"] != 350 or int(fp["digest_hex"], 16) >= 2 ** 350 or fp["standard"] is not False:
        raise ValueError("the 350-bit fingerprint must be recomputed")
    c = fp["container"]
    if c["container_hex"] != container_hex() or c["hex_digits"] != 89 or len(c["container_hex"]) != 89 or int(c["container_hex"], 16) >> 6 != int(fp["digest_hex"], 16) or c["is_security_feature"] is not False or c["single_bit_flips_caught"] != flips_caught(int(c["container_hex"], 16)) or c["tag"] != int(c["container_hex"], 16) & 63:
        raise ValueError("the SHA-356 container must be recomputed and hold the SHA-350 fingerprint")
    if [x["id"] for x in d["plan"]] != ["P%d" % i for i in range(7)] or d["implementation"]["existing_files_changed"] != ["python_vm_api/graphql_runtime.py (wiring only, for P3)"]:
        raise ValueError("the plan and the implementation note")
    if d["holdings_in_game"]["藍"] - d["holdings_in_game"]["紅"] < 2:
        raise ValueError("藍 holds at least two more than 紅")
    if d["burn"]["burned_points"] != burn_schedule() or d["burn"]["operated_by_management_to_hold_a_price"] is not False:
        raise ValueError("the burn is a fixed public rule")
    if d["statuses"] != {"run_on_aws": False, "listed": False, "sold": False, "tested_with_players": False}:
        raise ValueError("statuses")
    blob = json.dumps({k: v for k, v in d.items() if k not in ("note", "declined_as_asked", "reason_in_short")}, ensure_ascii=False)
    for w in ("円で売", "1,400円", "コインゲッコー", "CoinGecko", "市場に放出", "今すぐ", "限定", "@", "https://"):
        if w in blob:
            raise ValueError("banned wording: " + w)
    return True


if __name__ == "__main__":
    d = build()
    check(d)
    (HERE / "play/bcrn_game.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote play/bcrn_game.json")
