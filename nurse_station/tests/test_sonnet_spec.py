import importlib.util
import json
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


os_, ud, ss, sb = _load("deck/oneshot_budget.py"), _load("deck/updoll_credits.py"), _load("deck/sonnet_spec.py"), _load("deck/sigma_botanical.py")
DOC = (NS / "docs/sonnet_browser_spec.md").read_text(encoding="utf-8")
SPEC = json.loads((NS / "play/sonnet_browser_spec.json").read_text(encoding="utf-8"))
OB = json.loads((NS / "play/oneshot_budget.json").read_text(encoding="utf-8"))
UJ = json.loads((NS / "play/updoll_credits.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_committed_records_are_what_the_builders_produce():
    assert SPEC == ss.build() and OB == os_.build() and UJ == ud.build()


def test_one_shot_arithmetic_band_checks_and_it_is_not_a_price():
    r = {x["device"]: x for x in os_.one_shot(100, 500)}
    g = r["IQM Garnet (20 qubits)"]
    assert g["usd_per_task"] == 0.30145 and g["yen_per_task"] == 47.99 and (g["tasks_in_lo"], g["tasks_in_hi"]) == (2, 10) and g["one_shot_fits_in_lo"]
    assert r["IonQ Forte"]["yen_per_task"] == 60.5 and r["IonQ Forte"]["tasks_in_hi"] == 8
    assert os_.one_shot(10, 20)[0]["tasks_in_lo"] == 0 and not os_.one_shot(10, 20)[0]["one_shot_fits_in_lo"]        # a band too small says so
    assert os_.one_shot(100, 500, shots=100)[2]["usd_per_task"] == 8.3
    for bad in ((0, 5), (-1, 5), (500, 100), (True, 5), ("x", 5)):
        with pytest.raises(ValueError):
            os_.one_shot(*bad)
    with pytest.raises(ValueError):
        os_.one_shot(1, 2, shots=0)
    assert "NOT a price of BCRN_File or the app" in OB["note"] and SPEC["one_shot"]["is_a_price"] is False and OB["per_layer_round"]["tasks"] == 5


def test_updoll_rules_cap_no_purchase_and_no_way_out_of_the_game():
    p = ud.Purse()
    assert [p.earn("finish_a_day") for _ in range(4)] == [3, 3, 3, 1] and p.balance == 10 and p.earn("write_a_play_line") == 0           # the daily cap holds
    assert p.spend("wig_exchange") == 5
    p.new_day()
    assert p.earn("help_another_fairy") == 2 and p.balance == 7
    for bad in ud.NEVER:
        with pytest.raises(ValueError):
            p.earn(bad)
        with pytest.raises(ValueError):
            p.spend(bad)
    with pytest.raises(ValueError):
        ud.Purse().spend("wig_exchange")                                                                                                   # not enough
    with pytest.raises(ValueError):
        p.earn("unknown")
    assert {"buy_with_money", "sell", "withdraw", "convert_to_token", "convert_to_money"} <= set(ud.NEVER) and "not sold, not bought" in UJ["note"] and "No pressure" in UJ["note"]
    assert not [n for n in dir(ud.Purse) if not n.startswith("_") and n not in ("earn", "spend", "new_day")]


def test_the_document_numbers_agree_with_the_records():
    c = SPEC["cost_model"]
    assert "1,500 円" in DOC and "240,000 円" in DOC and "%d 本" % c["breakeven_units_standard_fee"] in DOC and "%d 本" % c["breakeven_units_reported_low_fee"] in DOC and (c["total_cost_yen"], c["dev_hours"], c["dev_hourly_yen"]) == (240000, 80, 3000)
    g = SPEC["google_cloud_trial"]
    assert "47,762 円" in DOC and g["expires"] in DOC and "159.2" in DOC and g["credit_yen"] == 47762
    per = OB["per_layer_round"]["yen_by_device"]
    assert "約 240 円" in DOC and round(per["IQM Garnet (20 qubits)"]) == 240 and "約 302.5 円" in DOC and per["IonQ Forte"] == 302.5 and "約 48 円" in DOC and "約 60.5 円" in DOC
    u = UJ
    assert "+3" in DOC and "+2" in DOC and "+1" in DOC and "上限 10" in DOC and "ウィッグ交換(5)" in DOC and (u["earn"]["finish_a_day"], u["earn"]["help_another_fairy"], u["earn"]["write_a_play_line"], u["daily_cap"], u["spend"]["wig_exchange"]) == (3, 2, 1, 10, 5)
    assert "250 通り" in DOC and SPEC["council"]["denied_combinations"] == 250 and "1,785 点" in DOC and "22 タイル" in DOC and "62" in DOC and "63" in DOC and "35" in DOC


def test_bcrn_is_not_priced_in_yen_and_the_declined_items_are_listed():
    b = SPEC["bcrn_file"]
    assert b["yen_price"] is None and b["in_game_start_points"] == 1400 and b["decided"].startswith("2027-01-02") and b["unit"] == "game points, not yen" and b["sale_listing_or_price_maintenance"] == "not done" and b["cryptocurrency_update"] == "not done"
    assert "円の価格は付けない" in DOC and "1,400「ポイント」に決めた" in DOC and "円ではない、お金ではない" in DOC
    sec15 = DOC.split("## 15.")[1]
    for need in ("円の価格・販売・市場への掲載・価格の維持・暗号通貨の更新", "署名権限を隠すこと", "Google Play・Google 検索のページの収集", "APK", "実在の人物の話者化", "第三者の商標の表示"):
        assert need in sec15


def test_holder_only_table_covers_every_forbidden_action_that_has_a_procedure():
    rows = {r["procedure"]: r for r in SPEC["holder_only_procedures"]}
    assert set(rows) == {"sign", "deploy", "spend_money", "hold_secret", "create_account", "change_real_permissions", "hide_signing_authority", "update_cryptocurrency"} and set(rows) <= set(SPEC["council"]["forbidden_actions"])
    assert rows["hide_signing_authority"]["who"] == "not done" and rows["update_cryptocurrency"]["who"] == "not done" and all(rows[k]["who"] in ("holder", "owner", "human holder") for k in ("sign", "deploy", "spend_money", "hold_secret", "create_account", "change_real_permissions"))
    for needle in ("署名権限を隠すこと", "暗号通貨の更新", "Claude は支払いを受け付けず、督促もしない", "リポジトリ、アプリ、チャットには入れない"):
        assert needle in DOC.split("## 8.")[1].split("## 9.")[0]


def test_the_image_is_handled_in_words_and_its_estate_caption_is_not_reused():
    im = SPEC["image_handling"]
    assert im == {"stored": False, "third_party_photo": True, "caption_with_an_estate_trademark_and_permission_statement_reused": False, "real_person_as_speaker": False}
    s10 = DOC.split("## 10.")[1].split("## 11.")[0]
    for need in ("第三者の広告写真", "保存も、アプリへの使用もしない", "使わない", "実在の人物を、話者や登場人物にもしない", "提携の主張も入れない", "グレージュ", "レコード盤", "GENESIS MESH"):
        assert need in s10
    assert not list((NS / "play").glob("*115*")) and not list((NS / "play").glob("*monroe*")) and not list((NS / "play").glob("*scarf*"))
    assert "Marilyn" not in json.dumps(SPEC) and "Marilyn" not in DOC.replace("マリリン・モンローの商標", "")


def test_era_is_adopted_as_it_is():
    assert "ERA は、そのまま採用" in DOC and SPEC["era"].startswith("adopted as it is") and sb.build()["statuses"]["era_code"] == "adopted as ERA, no extra number code"


def test_document_has_the_sections_and_the_honest_statuses():
    heads = re.findall(r"^## (\d+)\.", DOC, re.M)
    assert heads == [str(i) for i in range(16)]
    assert "暫定" in DOC and "助言ではない" in DOC and "署名、配備、支払い、アカウントの作成は、この文書からも、Claude からも行われない" in DOC
    assert SPEC["statuses"]["backend_exposed"].startswith("no") and SPEC["statuses"]["signing"] == "holder only" and SPEC["statuses"]["deploy"] == "owner only" and SPEC["statuses"]["payment"] == "owner only"
    txt = DOC + json.dumps(SPEC)
    for pat in ("AKIA", "@gmail", "@icloud", "BEGIN ", "sk-", "AIza", "516816"):
        assert pat not in txt


def test_paper_records_the_spec_the_credits_and_the_caption_caution():
    for need in ("sonnet_browser_spec.md", "oneshot_budget.py", "updoll_credits.py", "UpDoll", "1,400「ポイント」", "マリリン・モンロー"):
        assert need in PAPER
