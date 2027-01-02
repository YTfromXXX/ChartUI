import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("jan_plan", NS / "deck/jan_plan.py")
jp = importlib.util.module_from_spec(sp)
sp.loader.exec_module(jp)
D = json.loads((NS / "play/jan_plan.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_the_committed_plan_is_what_the_builder_produces():
    assert D == jp.build()


def test_split_and_usd_arithmetic():
    assert jp.split(100, 22) == [5] * 12 + [4] * 10 and sum(jp.split(100, 22)) == 100 and jp.split(7, 3) == [3, 2, 2]
    assert jp.usd(22, 2200, 0.3, 0.08) == 182.6 and jp.usd(22, 100, 0.3, 0.08) == 14.6 and jp.usd(2, 200, 0.3, 0.0016) == 0.92


def test_the_256_qubit_test_is_22_tiles_and_the_two_readings_of_100_shots_are_both_shown():
    t = D["test_256"]
    assert t["tiles_of_12"] == 22 == -(-256 // 12) and 21 * 12 + 4 == 256 and t["minutes_as_told"] == {"total": 20, "parts": [14, 2, 4]} and 14 + 2 + 4 == 20
    a, b = t["shots_reading"]["A_100_per_task"], t["shots_reading"]["B_100_shots_split_over_the_tiles"]
    assert (a["usd"], a["yen_at_assumed_rate"], a["break_even_yen_per_usd"]) == (182.6, 27390, 164.3) and a["within_30000_yen"] and 182.6 * 164.3 > 29990
    assert (b["usd"], b["yen_at_assumed_rate"], b["shots_total"]) == (14.6, 2190, 100) and sum(b["shots_per_task"]) == 100 and len(b["shots_per_task"]) == 22
    assert t["shots_reading"]["earlier_two_task_figure"]["usd"] == 16.6 and "not for 256 qubits" in t["shots_reading"]["earlier_two_task_figure"]["note"]
    assert "cannot be guaranteed" in t["time_caveat"] and "not verified" in t["time_caveat"] and "independent tasks, not one connected circuit" in t["tile_note"]


def test_lenia_os_by_4_january_two_tasks_on_emerald_with_the_two_search_words():
    l = D["lenia_os_by_4_january"]
    assert (l["tasks"], l["usd"], l["yen_at_assumed_rate"], l["one_task_usd"]) == (2, 0.92, 138, 0.46) and [w["word"] for w in l["search_words"]] == ["花", "蛇"]
    assert "not sent to the quantum device" in l["spin"] and l["statuses"]["aws_run"].startswith("not started") and "needs an AWS account" in l["deadline_risk"]


def test_tleibniz_os_words_the_adult_scope_and_the_open_engine_decision():
    t = D["tleibniz_os"]
    assert [w["word"] for w in t["search_words"]] == ["大人(カードゲーム)", "子供(ボードゲーム)"] and (t["qubits_as_told"], t["tiles_of_12"], t["card"]) == (756, 63, 14)
    assert "no one under 18 is a target audience" in t["age_note"] and "not chosen" in t["search_engine_itself"]


def test_account_and_ios_steps_are_owner_only_and_keep_keys_and_addresses_out():
    a, i = D["aws_account"], D["ios_swift_distribution"]
    txt = " ".join(a["steps"])
    assert "Claude cannot create an account" in a["who"] and "multi-factor" in txt and "no root access keys" in txt and "budget alert" in txt and "spending limit" in txt and "IAM Identity Center" in txt
    assert any("no AWS key inside the iOS app" in x for x in a["not_to_do"]) and "the app never holds an AWS key" in " ".join(i["steps"]) and "age rating 18+" in " ".join(i["steps"]) and "1,500 yen" in " ".join(i["steps"])
    assert "owner only" in i["who"] and i["statuses"]["submission"].endswith("owner only") and i["statuses"]["swift_scaffold"].startswith("not started")
    assert "Claude has no AWS, Apple or Google access" in D["note"]


@pytest.mark.parametrize("pat", ["AKIA", "aws_secret", "@gmail", "@icloud", "BEGIN ", "arn:aws", "sk-"])
def test_no_key_account_or_address(pat):
    assert pat not in json.dumps(D) and pat not in (NS / "deck/jan_plan.py").read_text(encoding="utf-8")


def test_the_roadmap_picture_is_described_in_words_only_and_the_owner_p3_p4_are_applied():
    assert "not stored" in D["roadmap_image_read_in_words"] and "not logical qubits" in D["roadmap_image_read_in_words"]
    g = json.loads((NS / "play/bcrn_game.json").read_text(encoding="utf-8"))
    assert [x["item_ja"] for x in g["plan"] if x["id"] in ("P3", "P4")] == ["gemFairy達に聞く", "SonnetBrowser を iOS 市場で使える Swift 環境を実装すること"]
    assert not list((NS / "play").glob("*roadmap*")) and not list((NS / "play").glob("*113*"))


def test_the_paper_records_the_january_plan():
    for need in ("jan_plan.json", "22 個", "約 182.6 ドル", "約 14.6 ドル", "IQM Emerald", "大人(カードゲーム)", "AWS のアカウント"):
        assert need in PAPER
