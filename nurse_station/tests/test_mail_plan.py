import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("mail_plan", NS / "deck/mail_plan.py")
mp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(mp)
M = mp.load("play/mail_exchange.json")
A = mp.load("play/aim_scene.json")


def test_plans_are_valid_and_store_no_address():
    assert mp.check_mail(M) is True and mp.check_aim(A) is True
    blob = json.dumps(M, ensure_ascii=False) + json.dumps(A, ensure_ascii=False)
    assert "@" not in blob and "icloud" not in blob.lower().replace("{owner_icloud}", "") and "cure-api" not in blob.lower().replace("{cure_api", "")
    assert M["cadence"]["automatic_sending"] is False and M["routes"]["gemRed"]["slots"] == ["{OWNER_ICLOUD}"] and len(M["routes"]["gemBlue"]["slots"]) == 2


def test_turns_alternate_and_every_mail_ends_with_its_reminder_count():
    mails = [d for r in M["rounds"] for d in r["mails"]]
    assert [d["from"] for d in mails] == ["gemBlue", "gemRed", "gemBlue", "gemRed", "gemBlue"]
    for d in mails:
        assert d["body"].endswith(mp.footer(d["reminder_n"])) and "停止" in d["body"].splitlines()[-1]
    assert mails[-1]["reminder_n"] == 1 and "催促: 1回" in mails[-1]["body"]


def test_reminder_counter_resets_on_reply_and_stops_at_the_cap():
    assert [mp.next_reminder(n, False) for n in range(4)] == [1, 2, 3, None] and mp.next_reminder(3, True) == 0 and mp.next_reminder(2, True) == 0
    assert "これ以上は送りません" in mp.footer(3) and "0 に戻ります" in mp.footer(2)
    for bad in (-1, 4, "1", None):
        with pytest.raises(mp.MailPlanError):
            mp.footer(bad)
    with pytest.raises(mp.MailPlanError):
        mp.footer(1, cap=4)


def test_weather_mail_invents_no_forecast_and_research_is_not_claimed_done():
    w = [d for r in M["rounds"] for d in r["mails"] if d["topic"] == "weather"][0]
    assert "{WEATHER_SOURCE}" in w["body"] and "{FORECAST_TEXT}" in w["body"] and "予報を作りません" in w["body"]
    assert all(t["status"] == "未実施" for t in M["research_tasks"]) and any("CS2" in t["what"] for t in M["research_tasks"])
    assert "まだ始めていません" in [d for r in M["rounds"] for d in r["mails"] if d["topic"] == "aim"][0]["body"]


def test_aim_scene_is_fifteen_seconds_abstract_and_offers_a_rest():
    assert A["duration_seconds"] == 15 and [x["t"] for x in A["timeline"]] == [0, 5, 10, 15] and "休んでもかまいません" in A["timeline"][-1]["text"]
    assert A["targets"]["shape"] == "circle" and not A["streaks"] and not A["leaderboard"] and not A["collects_personal_data"] and A["rest_button"]
    blob = json.dumps({k: v for k, v in A.items() if k not in ("note", "guards")}, ensure_ascii=False)
    for bad in mp.VIOLENT + mp.HUMANS + mp.PRESSURE:
        assert bad not in blob, bad


@pytest.mark.parametrize("edit,needle", [
    (lambda m: m["routes"]["gemRed"]["slots"].__setitem__(0, "a" + chr(64) + "b.example"), "address"), (lambda m: m["routes"]["gemRed"]["slots"].__setitem__(0, "me"), "empty slots"),
    (lambda m: m["reminders"].update(cap=4), "capped"), (lambda m: m["reminders"].update(reset_on_reply=False), "capped"), (lambda m: m["reminders"].update(blame_words=True), "capped"),
    (lambda m: m["cadence"].update(automatic_sending=True), "by hand"), (lambda m: m["rounds"][0]["mails"][1].update(**{"from": "gemBlue"}), "alternate"),
    (lambda m: m["rounds"][0]["mails"][0].update(body="本文だけ"), "reminder count"), (lambda m: m["rounds"][0]["mails"][0].update(reminder_n=2), "reminder count"),
    (lambda m: m["rounds"][0]["mails"][1].update(body=m["rounds"][0]["mails"][1]["body"].replace("好きですか", "今すぐ答えてください")), "pressure|reminder count"),
    (lambda m: m["research_tasks"][0].update(status="完了"), "not yet done"), (lambda m: m.update(note="x"), "must state"),
])
def test_mail_checker_rejects_unsafe_plans(edit, needle):
    m = copy.deepcopy(M)
    edit(m)
    with pytest.raises(mp.MailPlanError, match=needle):
        mp.check_mail(m)


@pytest.mark.parametrize("edit,needle", [
    (lambda a: a.update(duration_seconds=30), "fifteen"), (lambda a: a.update(rest_button=False), "fifteen"), (lambda a: a.update(streaks=True), "fifteen"), (lambda a: a.update(leaderboard=True), "fifteen"),
    (lambda a: a["targets"].update(shape="human"), "circle"), (lambda a: a["timeline"][1].update(text="敵を倒す"), "banned"), (lambda a: a["timeline"][1].update(text="今すぐ狙う"), "banned"),
    (lambda a: a["timeline"][-1].update(text="おしまい"), "rest"), (lambda a: a["timeline"].pop(), "timeline"), (lambda a: a.update(note="scene"), "must state"),
])
def test_aim_checker_rejects_unsafe_scenes(edit, needle):
    a = copy.deepcopy(A)
    edit(a)
    with pytest.raises(mp.MailPlanError, match=needle):
        mp.check_aim(a)
