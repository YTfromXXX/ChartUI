import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("insertion_plan", NS / "deck/insertion_plan.py")
ip = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ip)
P = ip.load()
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
DECK = json.loads((NS / "deck/deck_plan.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def test_plan_is_valid_and_places_the_three_proposals_in_real_chapters():
    assert ip.check(P, STAGE, DECK) is True
    assert {i["id"]: i["chapter"] for i in P["items"]} == {"bellini": "ch3", "hanaoka": "ch7", "coin_locker_cinema": "ch5"}
    assert {s["id"] for s in DECK["sections"]} >= {i["chapter"] for i in P["items"]} and P["items"][1]["foreshadow"] == "ch5"
    assert all(i["speaks"] is False for i in P["items"]) and P["layer"]["id"] == "D_consent_and_experiment"


def test_the_family_story_is_labelled_reported_and_dramatized_and_the_scene_asks_about_consent():
    text = " ".join(l["text"] for l in P["scene"]["lines"])
    assert "報告あり・未確認" in text and "小説" in text and "同意" in text and P["scene"]["lines"][-1]["who"] == "luna6"
    by = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    assert by["c_hanaoka_family_story"]["status"] == "reported" and "dramatized" in by["c_hanaoka_family_story"]["caveat"] and "never as established fact" in by["c_hanaoka_family_story"]["caveat"]
    assert not [c for c in LEDGER["claims"] if c["status"] == "verified"]


def test_no_recipe_dose_injury_or_real_name_appears_in_the_scene():
    blob = json.dumps(P["scene"], ensure_ascii=False)
    for bad in ip.DANGEROUS + ip.REAL + ip.PRESSURE:
        assert bad not in blob, bad
    assert any("recipe" in g for g in P["guards"]) and any("injury" in g for g in P["guards"])


def test_owner_s_text_is_corrected_not_copied_and_the_mood_reproduces_nothing():
    f = {c["owner_text"]: c for c in P["corrections"]}
    assert "Aichi" in f["愛知で修行"]["finding"] and "Kii" in f["{~}国の医者の家系"]["finding"] and "novel" in f["母と妻を実験台にした"]["finding"] and "unverified" in f["世界初の全身麻酔による{~}に成功"]["finding"]
    mood = [i for i in P["items"] if i["kind"] == "mood"][0]
    assert mood["claims"] == [] and "nothing of the work is reproduced" in mood["status"] and "was not opened or quoted" in P["note"]


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["items"][0].update(chapter="ch9"), "chapter"), (lambda p: p["items"][0].update(speaks=True), "speaking"), (lambda p: p["items"][2].update(claims=["c_bellini_teacher"]), "mood"),
    (lambda p: p["items"][1].update(claims=["nope"]), "claim"), (lambda p: p["personas"]["isha"].update(name="華岡青洲"), "personas"), (lambda p: p["personas"]["isha"].update(fictional=False), "personas"),
    (lambda p: p["scene"]["lines"][0].update(text="江戸の外科医が麻酔薬を作った。"), "reported"), (lambda p: p["scene"]["lines"][1].update(text="薬は50mgを煎じて飲ませる"), "dangerous"),
    (lambda p: p["scene"]["lines"][2].update(text="華岡青洲先生、誰の体で?"), "real person"), (lambda p: p["scene"]["lines"][3].update(text="今すぐ答えなさい"), "pressure"),
    (lambda p: p["scene"]["lines"][4].update(text="身内が名乗り出たとされます。"), "novel"), (lambda p: p["scene"]["lines"][-1].update(who="isha"), "ends with the narrator"),
    (lambda p: p["guards"].pop(), "guards"), (lambda p: p["corrections"].pop(), "corrections"), (lambda p: p["layer"].update(note="final"), "proposal"), (lambda p: p.update(note="x"), "must state"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    p = copy.deepcopy(P)
    edit(p)
    with pytest.raises(ip.PlanError, match=needle):
        ip.check(p, STAGE, DECK)


def test_the_home_recording_player_is_a_fictional_cyber_stand_in_with_the_same_consent_question():
    assert P["personas"]["takuroku"]["name"] == "宅録選手" and P["personas"]["takuroku"]["fictional"] is True and P["items"][1]["cyber_stand_in"] == "takuroku"
    v = P["cyber_variant_outline"]
    assert v["stand_in"] == "takuroku" and "no harm is shown" in v["rule"] and any("名乗り出" in b for b in v["beats"]) and any("いつでも抜けられる" in b for b in v["beats"])
    assert not any(r in json.dumps(v, ensure_ascii=False) for r in ip.REAL)
    for edit, needle in ((lambda p: p["items"][1].update(cyber_stand_in="nobody"), "cyber stand-in"), (lambda p: p["cyber_variant_outline"].update(rule="fun"), "cyber variant"),
                         (lambda p: p["cyber_variant_outline"].update(beats=["華岡青洲の話"]), "cyber variant")):
        p = copy.deepcopy(P)
        edit(p)
        with pytest.raises(ip.PlanError, match=needle):
            ip.check(p, STAGE, DECK)
