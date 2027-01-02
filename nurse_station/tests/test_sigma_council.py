import importlib.util
import itertools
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


sb, lc = _load("deck/sigma_botanical.py"), _load("deck/layer_council.py")
SJ = json.loads((NS / "play/sigma_botanical.json").read_text(encoding="utf-8"))
CJ = json.loads((NS / "play/layer_council.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_committed_files_are_what_the_builders_produce():
    assert SJ == sb.build() and CJ == lc.build()


def test_names_kanji_counts_and_accurate_english():
    assert [t["kanji"] for t in SJ["tiers"]] == ["花", "髪", "蛇", "木", "時代"] and [t["code_prefix"] for t in SJ["tiers"]] == ["FLOWER", "HAIR", "SNAKE", "TREE", "ERA"]
    assert SJ["kanji_count"]["terms"] == 5 and SJ["kanji_count"]["kanji_characters"] == 6 and "時代 is two characters" in SJ["kanji_count"]["note"]
    assert SJ["english_accuracy"] == {"花": "flower", "髪": "hair (on the head)", "蛇": "snake", "木": "tree (or wood)", "時代": "era / age"}
    assert "sig2TAPE.png was not available" in SJ["note"] and SJ["statuses"]["sig2tape_png"] == "not seen" and SJ["statuses"]["era_code"] == "adopted as ERA, no extra number code"
    assert SJ["earlier_codes_as_told"]["花"] == "010" and SJ["earlier_codes_as_told"]["髪"] == "101"


def test_code_builder_examples_and_refusals():
    assert sb.code_for("FLOWER", 0.8, -125.0) == "FLOWER-φ.618-ε.001" and sb.code_for("ERA", 0.6, -105.0) == "ERA-π.785-ε.003" and sb.code_for("TREE", 0.1, -80.0) == "TREE-√.414-ε.030"
    assert sb.code_for("HAIR", 0.75, -90.0) == "HAIR-φ.618-ε.030" and sb.code_for("SNAKE", 0.5, -100.0) == "SNAKE-π.785-ε.010"
    for bad in (("MAGNET", 0.5, -100.0), ("flower", 0.5, -100.0), ("FLOWER", 1.5, -100.0), ("FLOWER", True, -100.0), ("FLOWER", 0.5, "x")):
        with pytest.raises(ValueError):
            sb.code_for(*bad)
    assert sb.CODE.match(SJ["code_format"]["example"])


def test_machines_tiles_and_the_256_layout():
    m = {x["name"]: x for x in SJ["machines"]}
    assert (m["lenia_OS"]["tiles_of_12"], m["tleibniz_OS"]["tiles_of_12"], m["gemRed_and_Sonnet_exercise"]["tiles_of_12"]) == (62, 63, 35) and all(x["divides_exactly"] for x in m.values())
    c = SJ["cure_bmi_256"]
    assert c["per_tier"] == {"FLOWER": 5, "HAIR": 5, "SNAKE": 4, "TREE": 4, "ERA": 4} and sum(c["per_tier"].values()) == 22 == c["tiles"]
    assert sorted(i for v in c["layout_by_tier"].values() for i in v) == list(range(22)) and "a layout of names only" in c["note"]


def test_the_virtual_desktop_is_a_spec_with_no_secrets_network_or_delegated_authority():
    v = SJ["virtual_desktop_for_gemRed_and_sonnet_exercise"]
    assert v["status"].startswith("a SPEC only") and "no network by default" in " ".join(v["spec"]) and "read-only" in " ".join(v["spec"]) and "no secret, key, token or account" in " ".join(v["spec"])
    assert "not delegated to any AI" in v["same_authority_as_sonnet"] and v["who_provisions"] == "the owner" and "not a hardware claim" in v["size_as_told"]


def test_forbidden_actions_are_denied_for_every_role_in_every_layer():
    n = 0
    for role, layer, action in itertools.product(lc.ROLES, lc.LAYERS, lc.NEVER):
        d, why = lc.decide(role, layer, action)
        assert d == "deny" and why, (role, layer, action)
        n += 1
    assert n == 5 * 5 * 10 and {"sign", "deploy", "spend_money", "hold_secret", "create_account", "send_email", "trade_market", "hide_signing_authority", "update_cryptocurrency", "change_real_permissions"} == set(lc.NEVER)


def test_in_game_actions_follow_the_grants_exactly_and_only_the_coordinator_approves():
    for role, layer, action in itertools.product(lc.ROLES, lc.LAYERS, lc.IN_GAME):
        d, _ = lc.decide(role, layer, action)
        assert (d == "allow") == (action in lc.GRANTS[role])
    assert [r for r in lc.ROLES if "approve_in_game_role_change" in lc.GRANTS[r]] == ["lenia_OS"]
    assert lc.decide("gemRed", "SNAKE", "approve_in_game_role_change")[0] == "deny" and "ask lenia_OS" in lc.decide("gemRed", "SNAKE", "approve_in_game_role_change")[1]
    assert lc.decide("nobody", "TREE", "read_state")[0] == "deny" and lc.decide("gemRed", "ROOT", "read_state")[0] == "deny" and lc.decide("gemRed", "TREE", "fly")[0] == "deny"
    assert not any(a in lc.NEVER for g in lc.GRANTS.values() for a in g)                                  # no role is ever granted a forbidden action


def test_the_scene_notifies_the_human_on_every_refused_forbidden_request():
    ev = CJ["events"]
    assert len(ev) == 11 and [e["decision"] for e in ev] == ["allow"] * 4 + ["deny"] * 2 + ["allow"] + ["deny"] * 4
    for e in ev:
        if e["action"] in lc.NEVER:
            assert e["decision"] == "deny" and "human_holder" in e["notified"]
    assert all(e["notified"] for e in ev) and len(CJ["play_log"]) == 11 and all(line.startswith("[") for line in CJ["play_log"])
    assert ev[2]["speaker"] == "lenia_OS" and set(ev[2]["notified"]) == {"gemFairy", "gemRed", "sonnet_exercise", "tleibniz_OS"}


def test_indicators_are_on_game_meters_only_and_the_arithmetic_is_right():
    i = CJ["indicators"]
    assert i["series"]["spent_points_per_day"] == [120, 150, 90, 200, 180, 160, 140] and i["sma3"] == [120.0, 146.67, 156.67, 180.0, 160.0] and i["momentum3"] == [80, 30, 70, -60]
    assert "not a market" in i["label"] and "not advice" in i["label"] and "nothing is bought, sold or listed" in i["note"]
    assert lc.sma([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5] and lc.momentum([1, 3, 6], 1) == [2, 3]


def test_channels_and_no_address_or_secret_anywhere():
    assert CJ["channels"]["chosen"].startswith("append-only local play log") and "no address is stored or used" in CJ["channels"]["not_used"]
    txt = json.dumps(CJ, ensure_ascii=False) + json.dumps(SJ, ensure_ascii=False) + (NS / "deck/layer_council.py").read_text(encoding="utf-8")
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", txt.replace("Sonnet@", "")) and "BEGIN " not in txt and "AKIA" not in txt
    assert CJ["statuses"]["real_agents_with_real_authority"] == "none, by design"


def test_paper_records_the_coordinates_council_and_what_was_declined():
    for need in ("sigma_botanical.json", "layer_council.json", "FLOWER", "HAIR", "SNAKE", "TREE", "ERA", "位置", "sig2TAPE.png", "仮想デスクトップ", "プレイログ"):
        assert need in PAPER
