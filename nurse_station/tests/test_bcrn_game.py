import copy
import importlib.util
import json
import pathlib
import re
import zipfile
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("bcrn_game", NS / "deck/bcrn_game.py")
bg = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bg)
D = json.loads((NS / "play/bcrn_game.json").read_text(encoding="utf-8"))
PPTX = NS / "play/bcrn_deck.pptx"
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_the_spec_is_current_and_every_boundary_says_it_is_only_a_game():
    assert D == bg.build() and bg.check(D) is True
    assert all(v is False for v in D["boundaries"].values()) and len(D["boundaries"]) == 10
    assert D["statuses"] == {"run_on_aws": False, "listed": False, "sold": False, "tested_with_players": False}
    for need in ("FICTIONAL", "in-game card", "points are not money", "not a token or a crypto-asset", "not sold", "not listed on any market or ranking page", "no price is kept up by anyone", "not a price tool", "not a standard and not a security claim"):
        assert need in D["note"]
    assert len(D["declined_as_asked"]) == 5 and "price manipulation" in D["reason_in_short"]


def test_nothing_in_the_spec_asks_for_a_sale_a_listing_a_price_or_a_market_outside_the_declined_list():
    blob = json.dumps({k: v for k, v in D.items() if k not in ("note", "declined_as_asked", "reason_in_short")}, ensure_ascii=False)
    for bad in ("円で売", "1,400円", "コインゲッコー", "CoinGecko", "市場に放出", "今すぐ", "限定", "https://", "@gmail"):
        assert bad not in blob
    assert "price_maintenance" in D["boundaries"] and D["burn"]["operated_by_management_to_hold_a_price"] is False


def test_the_350_bit_fingerprint_is_recomputed_and_is_88_hex_digits_below_2_pow_350():
    f = D["fingerprint"]
    sha = bg.sh.sha_n
    assert f["digest_hex"] == format(sha(b"BCRN_File sample (game only)", 350), "088x") and len(f["digest_hex"]) == 88 == f["hex_digits"] and int(f["digest_hex"], 16) < 2 ** 350
    assert 350 / 4 == 87.5 and f["collision_bits_ideal"] == 175 and f["standard"] is False and f["bits"] == 350 and "SHA-256 or SHA3-256" in f["for_real_security"] and "not settable" in f["aws_0_03_s_shot"]
    assert sha(b"x", 350) != sha(b"x", 351) and 0 <= sha(b"anything", 350) < 2 ** 350


def test_personas_holdings_candy_burn_and_scene_are_as_designed():
    p = D["game"]["personas"]
    assert [x["arcana"] for x in p] == list(range(10)) and p[0]["name"] == "愚者" and p[0]["title"] == "あなた" and [x["name"] for x in p[1:]] == ["魔術師", "女教皇", "女帝", "皇帝", "教皇", "恋人", "戦車", "力", "隠者"]
    assert D["holdings_in_game"] == {"紅": 5, "藍": 7, "灰": 5, "朱": 3} and D["holdings_in_game"]["藍"] - D["holdings_in_game"]["紅"] == 2
    c = D["candy"]
    assert len(c["days"]) == len(c["DAY_CANDY"]) == len(c["SECTION_CANDY"]) == 7 and all(s >= d for d, s in zip(c["DAY_CANDY"], c["SECTION_CANDY"])) and "not prices and not trading signals" in c["definition"]
    assert D["burn"]["burned_points"] == [s // 100 for s in D["burn"]["spent_points"]] == [1, 1, 0, 2, 1, 1, 1] and "public fixed rule" in D["burn"]["rule"]
    sc = D["scene"]
    assert [x["who"] for x in sc] == ["紅", "藍", "紅", "朱"] and "ふたつ多く" in sc[0]["line"] and "現実の市場には、つながらない" in sc[2]["line"] and "ゲームの値" in sc[2]["line"] and "お金にはならない" in sc[3]["line"]
    assert D["game"]["roles"]["takers"] == 2 and "lower its density by 40" in D["game"]["night"] and "density (opacity) of 100" in D["game"]["table"]


@pytest.fixture(scope="module")
def slides():
    pptx = pytest.importorskip("pptx")
    prs = pptx.Presentation(str(PPTX))
    out = []
    for sl in prs.slides:
        t = " ".join(sh.text_frame.text for sh in sl.shapes if sh.has_text_frame)
        t += " " + " ".join(c.text for sh in sl.shapes if getattr(sh, "has_table", False) and sh.has_table for row in sh.table.rows for c in row.cells)
        out.append((t, sl.notes_slide.notes_text_frame.text if sl.has_notes_slide else ""))
    return out


def test_the_deck_has_fifteen_slides_with_notes_one_native_chart_no_picture(slides):
    assert len(slides) == 15 and all(t.strip() and n.strip() for t, n in slides)
    with zipfile.ZipFile(PPTX) as z:
        names = z.namelist()
    assert not [n for n in names if n.startswith("ppt/media/")] and len([n for n in names if re.match(r"ppt/charts/chart\d+\.xml", n)]) == 1
    assert "先に、線を引いておきます" in slides[1][0] and "不透明度の奪い合い" in slides[2][0] and "愚者" in slides[3][0] and "SHA-350" in slides[4][0] and "ゲームの中だけの札" in slides[5][0] and "焼却" in slides[7][0] and "SHA-356" in slides[12][0] and "実装と計画" in slides[13][0] and "次に決めること" in slides[14][0]


def test_the_market_phrases_appear_only_on_the_declined_slide_and_the_scene_builds_one_line_at_a_time(slides):
    for i, (t, n) in enumerate(slides):
        if i != 1:
            for bad in ("1,400 円", "放出", "コインゲッコー", "CoinGecko", "ランキングに載せ"):
                assert bad not in t, (i, bad)
    assert "市場に、1,400 円台から放出すること" in slides[1][0] and "しないこと" in slides[1][0]
    scenes = slides[8:12]
    lines = ("あなたは、BCRN_File", "数は、ね。", "だから、私の量子座標の空間では", "値は、ポイント。")
    assert [sum(1 for x in lines if x in t) for t, _ in scenes] == [1, 2, 3, 4]
    assert "現実の市場には、つながらない" in scenes[3][0] and "PowerPointの動きの機能は、使っていません" in scenes[0][1] and all("休んでもかまいません" in t for t, _ in scenes)
    assert "fingerprint" not in slides[4][0]


def test_the_digest_on_the_slide_is_the_recomputed_one(slides):
    h = D["fingerprint"]["digest_hex"]
    compact = slides[4][0].replace("\n", "").replace("\v", "").replace(" ", "")
    assert h[:44] in compact and h[44:] in compact
    assert "AWS の 0.03 秒のショットは、設定できない" in slides[4][0] and "標準ではない" in slides[4][0]


def test_the_paper_records_what_was_built_and_what_was_declined():
    for need in ("## 13. BCRN_File(ゲームの中だけの札)と、お受けしなかったこと", "価格を操作して保つ", "市場に放出", "`play/bcrn_game.json`", "`play/bcrn_deck.pptx`", "SHA-350", "88 桁", "ポイントは、お金ではなく"):
        assert need in PAPER


@pytest.mark.parametrize("edit,needle", [
    (lambda d: d["boundaries"].update(sold=True), "boundary"), (lambda d: d["boundaries"].update(price_maintenance=True), "boundary"), (lambda d: d["game"]["personas"].pop(), "Fool"),
    (lambda d: d["fingerprint"].update(digest_hex="0" * 88), "recomputed"), (lambda d: d["holdings_in_game"].update(藍=6), "two more"), (lambda d: d["burn"].update(operated_by_management_to_hold_a_price=True), "fixed public rule"),
    (lambda d: d["burn"].update(burned_points=[9] * 7), "fixed public rule"), (lambda d: d["statuses"].update(listed=True), "statuses"), (lambda d: d["scene"][2].update(line="CoinGeckoに連動します"), "banned"),
])
def test_checker_rejects(edit, needle):
    d = copy.deepcopy(D)
    edit(d)
    with pytest.raises(ValueError, match=needle):
        bg.check(d)


def test_the_sha_356_container_holds_the_sha_350_fingerprint_and_the_plan_is_honest(slides):
    c = D["fingerprint"]["container"]
    assert c["bits"] == 356 and c["hex_digits"] == 89 == len(c["container_hex"]) and int(c["container_hex"], 16) >> 6 == int(D["fingerprint"]["digest_hex"], 16) and c["tag_bits"] == 6 and c["is_security_feature"] is False and c["single_bit_flips_caught"] == 351 and c["of"] == 356
    compact = slides[12][0].replace("\n", "").replace("\v", "").replace(" ", "")
    assert c["container_hex"][:45] in compact and c["container_hex"][45:] in compact and "ちょうど 89 桁" in slides[12][0] and "安全のためのものではない" in slides[12][0]
    assert [x["id"] for x in D["plan"]] == ["P%d" % i for i in range(7)] and [x["status_ja"] for x in D["plan"]][:3] == ["済み", "済み(検査つき)", "済み"] and [x["status"].split(":")[0].split(",")[0] for x in D["plan"][3:6]] == ["not started", "in progress", "not started"]
    assert "python_vm_api/bcrn_file.py" in slides[13][0] and "配線だけ" in slides[13][0] and "範囲の外" in slides[13][0] and all(x["item_ja"] in slides[13][0] for x in D["plan"])
    impl = D["implementation"]
    assert impl["existing_files_changed"] == ["python_vm_api/graphql_runtime.py (wiring only, for P3)"] and impl["meters_named"] == {"DAY_CANDY": "day_meter", "Section_Candy": "section_meter", "reason": "candy.py in that folder is CandyMode, a provider route: a different thing"} and "a price, an amount of money or a wallet is refused" in impl["strict_schema"]


def test_the_paper_records_the_container_the_implementation_and_the_folder_naming():
    for need in ("SHA-356", "89 桁", "`python_vm_api/bcrn_file.py`", "配線のため", "day_meter", "section_meter", "candy.py"):
        assert need in PAPER
