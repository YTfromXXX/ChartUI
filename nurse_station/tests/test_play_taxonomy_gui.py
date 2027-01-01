import copy
import functools
import http.server
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import threading
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
GUI = NS / "gui"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


tx = load(NS / "llm_taxonomy.py", "llm_taxonomy")
bd = load(GUI / "build_demo.py", "build_demo")
PLAY = json.loads((NS / "play/fairy_play.json").read_text(encoding="utf-8"))
TAX = tx.load()
REAL = ["vesalius", "ヴェサリウス", "calcar", "カルカール", "hunter", "ハンター", "titian", "tiziano", "ティツィアーノ", "テツィアーノ", "byrne", "burke", "ヘア", "バーク", "brodie", "knox", "stevenson"]


# ---- the play --------------------------------------------------------------------------------------------------------------------
def test_play_is_fiction_with_invented_plant_named_fairies_and_no_real_person():
    assert PLAY["isProvisional"] is True and "FICTIONAL" in PLAY["note"] and "not the historical people" in PLAY["note"] and "nothing in the play is a historical record" in PLAY["note"]
    assert all(c["fictional"] is True for c in PLAY["characters"].values())
    blob = json.dumps(PLAY, ensure_ascii=False).lower()
    assert not [n for n in REAL if n.lower() in blob]


def test_gems_and_the_side_menu_follow_the_request():
    ch = PLAY["characters"]
    assert ch["sorrel"]["gem"] == "gemRed" and ch["calla"]["gem"] == "gemBlue" and ch["yarrow"]["gem"] == "gemGreen" and ch["moll"]["gem"] is None
    assert [k for k, c in ch.items() if c["sideMenu"]] == ["sorrel"] and PLAY["setting"]["sideMenuGem"] == "gemRed" and PLAY["setting"]["palette"] == "aqua"
    assert PLAY["title"]["template"].count("{~}") == 1 and PLAY["title"]["default"] == "医者と批評家"


def test_scenes_tell_the_story_and_hand_over_to_the_next_channel():
    ids = [s["id"] for s in PLAY["scenes"]]
    assert ids == ["s1", "s2", "s3", "s4", "s5", "s6"] and PLAY["channel"] == 14 and PLAY["scenes"][-1]["next"]["channel"] == 15 and all("next" not in s for s in PLAY["scenes"][:-1])
    for s in PLAY["scenes"]:
        for l in s["lines"]:
            assert l["who"] in PLAY["characters"] and 1 <= len(l["text"]) <= 60 and not re.search(r"[<>]", l["text"])
    story = " ".join(l["text"] for s in PLAY["scenes"] for l in s["lines"])
    assert "出どころ" in story and "同意" in story and "工房" in story and "傘" in " ".join(s["setting"] for s in PLAY["scenes"]) and "デモ" in story


def test_the_play_gives_no_how_to_and_stays_off_graphic_detail():
    story = json.dumps(PLAY["scenes"], ensure_ascii=False)               # the scenes themselves (the note may say what the play is not)
    for bad in ("遺体", "死体", "墓を", "掘り出", "盗", "手口", "方法は", "how to", "shovel", "スコップ"):
        assert bad not in story, bad
    assert [l for s in PLAY["scenes"] for l in s["lines"] if l["who"] == "sorrel" and "使えない" in l["text"]]            # the surgeon refuses material of unknown origin


def test_the_channel_proposal_is_marked_as_a_placeholder():
    assert "placeholder" in PLAY["scenes"][-1]["next"]["note"] and "proposal" in PLAY["note"]


# ---- the taxonomy ----------------------------------------------------------------------------------------------------------------
KEYS = ("access", "modality", "determinism", "memory", "keyPolicy", "dataLeaves")


def test_shipped_taxonomy_is_consistent_and_every_class_classifies_to_itself():
    assert tx.check(TAX) is True and len(TAX["classes"]) == 8
    for cid, c in TAX["classes"].items():
        assert tx.classify(TAX, {k: c[k] for k in KEYS}) == cid
    assert tx.classify(TAX, {**{k: TAX["classes"]["E1"][k] for k in KEYS}, "memory": "none", "modality": "speech"}) is None


def test_luna_sees_only_id_label_and_rules():
    v = tx.luna_view(TAX, "E3")
    assert set(v) == {"classId", "label", "rules"} and v["classId"] == "E3" and v["rules"] and "example" not in json.dumps(v) and "nano" not in json.dumps(v)
    assert set(TAX["lunaSees"]) == {"classId", "label", "rules"}


def test_user_named_models_sit_in_classes_but_stay_unverified():
    names = {u["name"]: u for u in TAX["userNamed"]}
    assert names["nano-b3"]["class"] == "E3" and names["sam3.1"]["class"] == "E4"
    assert names["ChatGPT key (entry deck A)"]["class"] == names["Gemini free-user key (entry deck B)"]["class"] == "E2"
    assert all(u["verified"] is False and "not checked" in u["note"] for u in TAX["userNamed"])


def test_the_rules_of_the_classes_follow_from_what_leaves_the_machine():
    C = TAX["classes"]
    assert C["E1"]["tier"] == "T0" and C["E1"]["keyPolicy"] == "no-key" and C["E1"]["departments"] == ["*"]
    assert C["E3"]["consentRequired"] and C["E3"]["keyPolicy"] == "server-secret" and C["E7"]["consentRequired"]
    assert C["E8"]["planOnly"] and C["E8"]["tier"] == "T3" and C["E2"]["keyPolicy"] == "byo-key-memory-only"
    assert tx.allowed_in(TAX, "E1", "care-derma-guide") and not tx.allowed_in(TAX, "E3", "care-derma-guide") and not tx.allowed_in(TAX, "E8", "care-psych-guide")
    for dep in ("care-derma-guide", "care-psych-guide"):
        assert [c for c in C if tx.allowed_in(TAX, c, dep) and C[c]["dataLeaves"] != "none"] == []                   # health departments never get an external model


@pytest.mark.parametrize("edit,needle", [
    (lambda t: t["classes"]["E1"].update(dataLeaves="query-text"), "T0"),
    (lambda t: t["classes"]["E2"].update(keyPolicy="no-key"), "key policy"),
    (lambda t: t["classes"]["E3"].update(consentRequired=False), "consent"),
    (lambda t: t["classes"]["E3"].update(keyPolicy="byo-key-memory-only"), "consent"),
    (lambda t: t["classes"]["E8"].update(planOnly=False), "plan-only"),
    (lambda t: t["classes"]["E2"].update(planOnly=True), "planOnly"),
    (lambda t: t["classes"]["E2"].update(rules=["answers carry a label"]), "never in storage"),
    (lambda t: t["classes"]["E5"].update(access="telepathy"), "not in the dimension"),
    (lambda t: t["classes"]["E5"].update(rules=[]), "needs rules"),
    (lambda t: t["userNamed"][2].update(verified=True), "unverified"),
    (lambda t: t["userNamed"][2].update(note="works great"), "unverified"),
    (lambda t: t["userNamed"][2].update(**{"class": "E99"}), "unverified"),
    (lambda t: t.update(lunaSees=["classId", "label", "rules", "example"]), "luna-6"),
])
def test_the_validator_catches_unsafe_taxonomies(edit, needle):
    t = copy.deepcopy(TAX)
    edit(t)
    with pytest.raises(tx.TaxonomyError, match=needle):
        tx.check(t)


def test_classify_needs_a_full_profile():
    for bad in ({}, {"access": "offline-engine"}, None, 5):
        with pytest.raises(tx.TaxonomyError):
            tx.classify(TAX, bad)


# ---- the console -----------------------------------------------------------------------------------------------------------------
def test_demo_data_is_current_and_holds_no_addresses():
    assert (GUI / "demo_data.js").read_text(encoding="utf-8") == bd.build()
    assert "@" not in (GUI / "demo_data.js").read_text(encoding="utf-8").split("export const PLAY")[0] + "".join((GUI / "demo_data.js").read_text(encoding="utf-8").split("export const DIRECTORY")[1:])


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_model_node_tests():
    r = subprocess.run(["node", "--test", "test/model.test.js"], cwd=GUI, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr


def _global_playwright():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_global_playwright() is None, reason="Playwright is not installed globally")
def test_console_in_a_real_browser():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(GUI)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r = subprocess.run(["node", "test/smoke.mjs", "http://127.0.0.1:%d/" % srv.server_address[1]], cwd=GUI, capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_global_playwright()))
    finally:
        srv.shutdown()
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["errors"] == [] and o["foreign"] == [] and o["injected"] == 0
    assert (o["sideStart"], o["sideBlue"], o["sideRed"]) == ("#D7263D", "#2E6BE6", "#D7263D") and o["bg"] == o["bgAfter"] == "#E6FAFF"
    assert o["sideTitle"] == o["header"] == "知識旅行 — 医者と批評家" and o["sideTitle2"] == o["header2"] == "知識旅行 — 星の旅" and o["header2"] == "知識旅行 — 星の旅" and o["header3"] == o["header2"] and "使えません" in o["err"]
    assert (o["channel0"], o["channelEnd"]) == ("14", "15") and "15" in o["handover"] and o["depts"] == 7 and o["taxRows"] == 8 and o["svgs"] == 4


# ---- the gemRed kit --------------------------------------------------------------------------------------------------------------
def test_gem_red_kit_belongs_to_the_side_menu_fairy_and_integrates_nothing():
    kit = json.loads((NS / "play/gem_red_kit.json").read_text(encoding="utf-8"))
    assert kit["gem"] == "gemRed" and kit["owner"] == "sorrel" and PLAY["characters"][kit["owner"]]["gem"] == "gemRed" and PLAY["characters"][kit["owner"]]["sideMenu"]
    assert kit["source"]["status"] == "not_integrated" and "no integration" in kit["source"]["named"][0] and "never stored" in kit["source"]["rule"]
    assert [b["kind"] for b in kit["belongings"]] == ["gospel", "revelation", "paper", "play"] and all(b["verified"] is False for b in kit["belongings"])
    assert kit["belongings"][3]["template"].count("{~}") == 1
    assert "no passage is reproduced" in kit["note"]


def test_gem_red_kit_quotes_no_scripture_and_keeps_the_gospel_table_short_and_unverified():
    kit = json.loads((NS / "play/gem_red_kit.json").read_text(encoding="utf-8"))
    rows = kit["gospelsReference"]["rows"]
    assert kit["gospelsReference"]["verified"] is False and [r["book"] for r in rows] == ["マタイによる福音書", "マルコによる福音書", "ルカによる福音書", "ヨハネによる福音書"]
    assert all(len(x) <= 20 for r in rows for x in r["people"] + r["places"])
    for b in kit["belongings"]:
        assert len(b["note"]) <= 400 and "http" not in b["note"] and "@" not in b["note"]
    assert "The revelation from Jesus Christ" not in json.dumps(kit)                # no English passage is copied from a translation


# ---- the lounge story and the music/travel design slots --------------------------------------------------------------------------
LOUNGE = json.loads((NS / "play/lounge_trip.json").read_text(encoding="utf-8"))


def test_lounge_story_is_fiction_names_no_real_venue_and_connects_nothing():
    blob = json.dumps(LOUNGE, ensure_ascii=False).lower()
    for bad in ("lounge neo", "zuenos", "mild seven", "nutaku", "http://", "https://"):
        assert bad not in blob, bad
    assert "FICTIONAL" in LOUNGE["note"] and "DESIGN ONLY" in LOUNGE["note"] and LOUNGE["narrator"]["spin"] == "aqua" and LOUNGE["narrator"]["gem"] == "gemBlue"
    assert LOUNGE["heroine"]["fictional"] and LOUNGE["heroine"]["adult"]
    for k in ("musicApi", "travel", "affiliate"):
        assert LOUNGE[k]["status"] == "not_integrated"
    assert LOUNGE["travel"]["links"] == [] and LOUNGE["travel"]["named"][0]["integration"] == "none" and LOUNGE["travel"]["named"][0]["verified"] is False


def test_music_api_design_follows_the_e2_rules():
    m = LOUNGE["musicApi"]
    assert m["providerClass"] == "E2" and TAX["classes"]["E2"]["keyPolicy"] == "byo-key-memory-only" and m["named"] == []
    assert m["metadataFields"] == ["title", "artist", "bpm", "mood"]
    text = " ".join(m["rules"])
    assert "never stored" in text and "no audio is fetched, stored or re-hosted" in text and "provider terms" in text and "not verified" in text


def test_lounge_wellbeing_rules_forbid_hooks_and_keep_a_stop():
    story = json.dumps([LOUNGE["scenes"], LOUNGE["tasks"], LOUNGE["lounges"]], ensure_ascii=False)
    for bad in ("連続", "ストリーク", "残りわずか", "今すぐ", "見逃", "streak", "limited time"):
        assert bad not in story, bad
    assert LOUNGE["wellbeing"]["stopLabel"] == "休む" and any("no streaks" in r for r in LOUNGE["wellbeing"]["rules"]) and any("no push" in r for r in LOUNGE["wellbeing"]["rules"])
    assert LOUNGE["scenes"][-1]["lounge"] == "*" and all(t["local_only"] for t in LOUNGE["tasks"].values())
    assert LOUNGE["affiliate"]["label"] == "PR" and any("PR" in r for r in LOUNGE["travel"]["rules"]) and any("no tracking before" in r for r in LOUNGE["travel"]["rules"])


# ---- the paper stage -------------------------------------------------------------------------------------------------------------
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))


def test_paper_stage_uses_no_film_material_and_real_artists_never_speak():
    blob = json.dumps(STAGE, ensure_ascii=False).lower()
    for bad in ("ポケモン", "サトシ", "ピカチュウ", "ラティ", "pokemon", "pikachu", "satoshi", "latias", "latios"):
        assert bad not in blob, bad
    assert "no film still" in STAGE["note"] and "never speak" in STAGE["note"] and "FICTION" in STAGE["note"]
    spoken = " ".join(c["name"] + c["role"] for c in STAGE["characters"].values()) + " ".join(l["text"] for a in STAGE["acts"] for l in a["lines"])
    assert not [n for n in ("ティツィアーノ", "ティツィアーノ", "クリムト", "ウォーホル", "Titian", "Klimt", "Warhol") if n in spoken]


def test_paper_stage_follows_ki_sho_ten_ketsu_with_the_requested_cast_and_gems():
    assert [a["id"] for a in STAGE["acts"]] == ["ki", "sho", "ten", "ketsu"]
    ch = STAGE["characters"]
    assert ch["luna6"]["gem"] == "gemBlue" and ch["luna6"]["spin"] == "aqua" and ch["red"]["gem"] == "gemRed" and ch["blue"]["gem"] == "gemBlue" and ch["guest"]["gem"] is None
    assert all(c["fictional"] for c in ch.values()) and STAGE["voice"]["stop"] == "休む" and STAGE["acts"][-1]["lines"][-1]["who"] == "luna6"
    assert all(len(l["text"]) <= 60 for a in STAGE["acts"] for l in a["lines"])


def test_paper_stage_claims_are_unchecked_and_never_present_interpretation_as_fact():
    assert all(c["status"] == "unchecked" and c["need"] for c in STAGE["claims"].values())
    assert {c for a in STAGE["acts"] for c in a["claims"]} <= set(STAGE["claims"])
    assert "interpretation" in STAGE["claims"]["c_klimt_symbolism"]["text"] and "interpretation" in STAGE["claims"]["c_warhol_serial"]["text"]
    assert "literary device" in STAGE["claims"]["c_solitaire_history"]["text"] and "never as medical advice" in STAGE["claims"]["c_eastern_views"]["text"]
    assert not [k for k, v in STAGE["claims"].items() if "verified" in v["status"] and v["status"] != "unchecked"]


def test_paper_stage_music_candidates_are_named_not_integrated():
    m = STAGE["music"]
    assert m["status"] == "not_integrated" and [c["name"] for c in m["candidates"]] == ["YouTube", "Spotify", "Apple Music"] and all(c["verified"] is False for c in m["candidates"])
    assert any("terms" in r for r in m["rules"]) and any("never stored" in r for r in m["rules"])
    assert STAGE["transition"]["reducedMotion"] == "cut" and STAGE["transition"]["durationMs"] <= 800


def test_paper_stage_has_no_operational_detail_of_any_illicit_act():
    story = json.dumps([STAGE["acts"], STAGE["characters"]], ensure_ascii=False)
    for bad in ("掘り方", "手順は", "道具", "夜中に掘", "how to", "shovel"):
        assert bad not in story, bad


# ---- ledger link, backstory, choice scene ----------------------------------------------------------------------------------------
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
BIO = json.loads((NS / "play/gem_backstory.json").read_text(encoding="utf-8"))


def test_every_stage_claim_has_a_ledger_entry_and_nothing_is_verified_without_an_opened_source():
    by_stage = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    assert set(by_stage) == set(STAGE["claims"])
    assert not [c for c in LEDGER["claims"] if c["status"] == "verified"] and not [s for s in LEDGER["sources"] if s["opened"]]
    assert by_stage["c_venice_solitaire_link"]["status"] == "search-gap" and by_stage["c_klimt_symbolism"]["status"] == "unverified" and by_stage["c_titian_critique_gap"]["status"] == "search-gap"
    assert all(c["status"] == "unchecked" for c in STAGE["claims"].values()) and STAGE["ledger"]["file"] == "docs/research/venetian_solitaire_ledger.json"
    assert "NOTHING here is verified" in LEDGER["rule"]


def test_backstory_is_fiction_and_borrows_no_game_words():
    assert "FICTIONAL" in BIO["note"] and all(s["adult"] for s in BIO["sheets"].values()) and BIO["sheets"]["red"]["gem"] == "gemRed" and BIO["sheets"]["blue"]["gem"] == "gemBlue"
    v = BIO["voiceSlots"]
    assert v["status"] == "awaiting_owner_phrases" and v["verified"] is False and all(s["phrase"] is None for s in v["slots"]) and "No words were borrowed" in v["rule"]
    story = json.dumps([{k: v for k, v in x.items() if k != "limits"} for x in BIO["sheets"].values()], ensure_ascii=False)   # the limits list names what is refused
    assert all("復讐を語らない" in x["limits"] for x in [BIO["sheets"]["red"]])
    for bad in ("ウォーホル", "クリムト", "ティツィアーノ", "掘り方", "手順", "道具", "復讐"):
        assert bad not in story, bad
    assert all(len(t["text"]) <= 60 for s in BIO["sheets"].values() for t in s["timeline"])


def test_choice_scene_has_no_pressure_and_the_comment_rules_keep_things_local():
    c = STAGE["choice"]
    assert c["preselected"] is None and c["urgency"] is False and c["stored"] is False and c["equalWeight"] is True and [o["id"] for o in c["options"]] == ["love", "mystery", "rest"]
    text = c["prompt"] + " ".join(o["label"] + o["effect"] for o in c["options"])
    for bad in ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "他の人", "残り", "見逃", "急い"):
        assert bad not in text, bad
    assert STAGE["comments"]["mode"] == "local_memory_only" and STAGE["comments"]["maxLength"] == 200 and any("vanish on reload" in r for r in STAGE["comments"]["rules"])
