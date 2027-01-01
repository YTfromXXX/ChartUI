import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("travel_log", NS / "deck/travel_log.py")
tl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tl)
T = tl.load()
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
DECK = json.loads((NS / "deck/deck_plan.json").read_text(encoding="utf-8"))
KIT = json.loads((NS / "play/gem_red_kit.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def test_travel_log_is_400_light_years_over_200_clicks_with_computed_demo_weather_lines():
    assert tl.check(T, STAGE) is True and T["scale"] == {"total_ly": 400, "clicks": 200, "ly_per_click": 2}
    assert [l["ly"] for l in T["legs"]] == [[i * 50, i * 50 + 50] for i in range(8)] and T["legs"][-1]["ly"][1] == 400
    assert [l["status"] for l in T["legs"]] == ["written"] * 6 + ["outline"] * 2
    assert all("デモ" in l["weather_line"] and "天気予報ではありません" in l["weather_line"] for l in T["legs"])
    assert [s["id"] for s in DECK["sections"]] == [l["chapter"] for l in T["legs"]]


def test_calendars_used_as_instruments_are_honest_about_what_is_not_implemented():
    assert T["instruments"] == {"gregorian": True, "julian": True, "coptic": True, "islamic_tabular": True, "gregorian+coptic": True, "japanese": False, "hebrew": False}
    by = {l["id"]: l for l in T["legs"]}
    assert by["leg7"]["unimplemented"] == ["和暦"] and by["leg8"]["unimplemented"] == ["ヘブライ暦"] and by["leg6"]["instrument"] == "islamic_tabular" and "表計算" in by["leg6"]["log"][1]
    assert "284年8月29日" in by["leg4"]["log"][1] and "13日おくれ" in by["leg2"]["log"][1]
    assert all("(予定)" in by[k]["port"] for k in ("leg7", "leg8")) and "港の記録は未調査" in by["leg6"]["port"] and "未調査" in by["leg6"]["log"][2]


def test_the_log_is_not_a_navigation_aid_and_carries_the_ledger_status():
    assert "not for use while driving" in T["note"] and T["hud"]["not_for_driving"] is True and set(T["hud"]["states"]) == {"on_course", "resting", "paused"}
    ids = {c["stageClaim"] for c in LEDGER["claims"] if c.get("stageClaim")}
    assert all(c in ids for l in T["legs"] for c in l["claims"]) and not [c for c in LEDGER["claims"] if c["status"] == "verified"]
    blob = json.dumps(T["legs"], ensure_ascii=False)
    for bad in ("最適", "正解", "今すぐ", "限定"):
        assert bad not in blob


def test_gem_red_has_learned_the_diocletian_era_and_the_blue_portrait_is_a_gap_not_a_fact():
    L = KIT["learned"]
    assert "nothing is trained, uploaded or sent to any model" in L["how"] and "not affirmed" in L["rule"]
    by = {i["id"]: i for i in L["items"]}
    assert by["blue_portrait_gap"]["status"] == "search-gap" and by["istanbul"]["status"] == "unverified" and by["diocletian_era"]["status"] == "reported"
    assert all(i["status"] != "verified" for i in L["items"]) and all(c in STAGE["claims"] for i in L["items"] for c in i["claims"])
    claims = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    assert claims["c_blue_portrait_gap"]["status"] == "search-gap" and "unknown" in claims["c_blue_portrait_gap"]["caveat"] and claims["c_diocletian_era"]["status"] == "reported"


def test_chapter_5_punk_urban_legend_staging_is_code_drawn_flash_free_and_labelled_fiction():
    st = DECK["styles"]["punk_rumor"]
    assert any("点滅・ちらつきなし" in r for r in st["rules"]) and any("(創作)" in r for r in st["rules"]) and any("コードで描く" in r for r in st["rules"]) and any("実在の人物・団体・事件" in r for r in st["rules"])
    staged = [i for i in DECK["chapter5"] if i.get("staging")]
    assert [i["n"] for i in staged] == [103, 104, 105] and all(i["staging"]["style"] == "punk_rumor" for i in staged)
    rumour = [i for i in staged if "うわさ" in (i["text"] or "")]
    assert len(rumour) == 1 and "(創作)" in rumour[0]["text"]
    md = (NS / "deck/storyboard.md").read_text(encoding="utf-8")
    assert "演出(punk_rumor)" in md


@pytest.mark.parametrize("edit,needle", [
    (lambda t: t["scale"].update(total_ly=300), "400 light-years"), (lambda t: t["hud"].update(not_for_driving=False), "labelled demo"), (lambda t: t["legs"].pop(), "eight legs"),
    (lambda t: t["legs"][1].update(ly=[0, 50]), "50 ly"), (lambda t: t["legs"][0]["log"].append("x" * 61), "3-5 log lines|at most 60"), (lambda t: t["legs"][0].update(weather_line="晴れです"), "computed"),
    (lambda t: t["legs"][6].update(unimplemented=[]), "flagged"), (lambda t: t["legs"][0].update(instrument="lunar"), "unknown instrument"), (lambda t: t["legs"][6].update(port="江戸・紀伊"), "予定"),
    (lambda t: t["legs"][0]["log"].__setitem__(0, "今すぐ出港しないと後悔します"), "pressure"), (lambda t: t["legs"][2]["log"].__setitem__(0, "ベッリーニが語る"), "real person"),
    (lambda t: t["legs"][0].update(claims=["nope"]), "cites a claim"), (lambda t: t.update(note="log"), "must state"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    t = copy.deepcopy(T)
    edit(t)
    with pytest.raises(tl.LogError, match=needle):
        tl.check(t, STAGE)


def test_the_owner_s_blue_portrait_candidate_is_recorded_as_unverified_and_does_not_close_the_gap():
    by = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    assert by["c_blue_pope_candidate"]["status"] == "unverified" and "not identified" in by["c_blue_pope_candidate"]["text"] and "colour processing" in by["c_blue_pope_candidate"]["caveat"]
    assert "not a portrait of Diocletian" in by["c_blue_pope_candidate"]["caveat"] and by["c_blue_portrait_gap"]["status"] == "search-gap"
    item = {i["id"]: i for i in KIT["learned"]["items"]}["blue_candidate"]
    assert item["status"] == "unverified" and item["claims"] == ["c_blue_pope_candidate"]
    src = {s["id"]: s for s in LEDGER["sources"]}["S53"]
    assert src["opened"] is False and src["url"] is None and "source page unknown" in src["title"]
