"""fikurack/1: one AI model slot (Lenia Fairy quoAI or Luna sigAI) plus one botanical CRN file and 2 to 8 APIs per container."""

import copy
import json
from pathlib import Path

import pytest

from rack import manifest as M

REPO = Path(__file__).resolve().parents[2]
PACK = REPO / "docs" / "unitpack" / "unitpack-2.json"
LUNA = json.loads((REPO / "rack" / "examples" / "luna.json").read_text(encoding="utf-8"))
LENIA = json.loads((REPO / "rack" / "examples" / "lenia.json").read_text(encoding="utf-8"))


def bad(mut, match=None, crn_file=None, base=LUNA):
    m = copy.deepcopy(base)
    mut(m)
    with pytest.raises(M.RackError, match=match):
        M.validate(m, crn_file)


def test_the_two_examples_pass_and_their_digests_match_the_file():
    for ex in (LUNA, LENIA):
        v = M.validate(ex, PACK)
        assert v["container"] == ex["container"] and v["egress"] and "127.0.0.1" in v["egress"]
    assert (LUNA["persona"]["ai"], LENIA["persona"]["ai"]) == ("sigAI", "quoAI")
    assert M.validate(LUNA)["egress"] == ["127.0.0.1", "api.mapbox.com", "api.purpleair.com", "localhost"]          # the container may reach only its APIs' hosts
    assert M.validate(LENIA)["egress"] == ["127.0.0.1", "huggingface.co", "localhost"]
    pack = json.loads(PACK.read_text(encoding="utf-8"))
    assert LUNA["crn"]["units"] == [f"unit{i:02d}" for i in range(1, 9)] and LENIA["crn"]["units"] == [f"unit{i:02d}" for i in range(9, 19)]
    assert M.crn_digest(pack["entries"], LUNA["crn"]["units"]) == LUNA["crn"]["entries_digest"] != LENIA["crn"]["entries_digest"]
    assert all(e["kind"] == "flower" for e in pack["entries"] if e["unit"] in LUNA["crn"]["units"]) and all(e["kind"] == "herb" for e in pack["entries"] if e["unit"] in LENIA["crn"]["units"])


def test_exactly_one_persona_and_one_model_slot():
    bad(lambda m: m["persona"].update(ai="quoAI"), "persona")                                        # Luna cannot carry the Lenia Fairy slot
    bad(lambda m: m["persona"].update(name="Lenia Fairy"), "persona")
    bad(lambda m: m["persona"].update(fiku="B"), "persona")
    bad(lambda m: m["persona"].update(ai="otherAI"), "persona")
    bad(lambda m: m.update(persona=[m["persona"], m["persona"]]), "persona")                         # two personas in one container
    bad(lambda m: m.update(personas=[m["persona"]]), "exactly")
    bad(lambda m: m["model"].update(slot="quoAI"), "model")
    bad(lambda m: m["model"].update(key_held_by="company"), "model")
    bad(lambda m: m["model"].update(provider="x"), "both null")                                      # a provider without a model id
    bad(lambda m: m["model"].update(provider="p" * 81, model_id="m"), "both null")
    ok = copy.deepcopy(LUNA); ok["model"].update(provider="operator-chosen", model_id="demo-1"); assert M.validate(ok)["model"]["model_id"] == "demo-1"
    bad(lambda m: m["model"].pop("slot"), "model")


def test_crn_file_units_and_digest():
    bad(lambda m: m["crn"].update(file="/etc/passwd"), "crn")
    bad(lambda m: m["crn"].update(file="../x.json"), "crn")
    bad(lambda m: m["crn"].update(file=""), "crn")
    bad(lambda m: m["crn"].update(units=[]), "units")
    bad(lambda m: m["crn"].update(units=["unit01", "unit01"]), "units")
    bad(lambda m: m["crn"].update(units=["unit19"]), "units")
    bad(lambda m: m["crn"].update(units="unit01"), "units")
    bad(lambda m: m["crn"].update(entries_digest="zz"), "64 hex")
    bad(lambda m: m["crn"].update(entries_digest="0" * 64), "does not match", crn_file=PACK)      # a wrong digest is caught when the file is given
    bad(lambda m: m["crn"].update(units=["unit01"]), "does not match", crn_file=PACK)
    bad(lambda m: m["crn"].update(extra=1), "crn")
    bad(lambda m: m.update(crn=[m["crn"], m["crn"]]), "crn")                                         # one CRN file per container


def test_api_selection_and_egress():
    bad(lambda m: m.update(apis=m["apis"][:1]), "2 to 8")
    bad(lambda m: m.update(apis=[{"id": "chartui_backend", "hosts": ["127.0.0.1", "localhost"]}] * 2), "once")
    bad(lambda m: m["apis"].append({"id": "mystery", "hosts": ["x.example.com"]}), "registry")
    bad(lambda m: m["apis"][1].update(hosts=["api.mapbox.com", "evil.example.com"]), "exactly")       # a registry API may not widen its hosts
    bad(lambda m: m["apis"][1].update(hosts=["evil.example.com"]), "exactly")
    bad(lambda m: m.update(apis=[a for a in m["apis"] if a["id"] != "chartui_backend"] + [{"id": "gemini", "hosts": ["generativelanguage.googleapis.com"]}]), "chartui_backend")
    for host in ("*.example.com", "10.0.0.5", "https://feeds.example.com", "feeds.example.com:8080", "feeds", "FEEDS.EXAMPLE.COM/", "a b.example.com", ""):
        bad(lambda m, h=host: m["apis"][2].update(hosts=[h]), "plain domain", base=LENIA)
    ok = copy.deepcopy(LENIA); ok["apis"][2]["hosts"] = ["feeds.example.com", "news.example.org"]
    assert M.validate(ok)["egress"] == ["127.0.0.1", "feeds.example.com", "huggingface.co", "localhost", "news.example.org"]
    bad(lambda m: m["apis"][2].update(hosts=["a.example.com"] * 2), "distinct", base=LENIA)
    bad(lambda m: m["apis"][2].update(hosts=[f"h{i}.example.com" for i in range(13)]), "short list", base=LENIA)
    many = copy.deepcopy(LUNA); many["apis"] += [{"id": i, "hosts": h} for i, h in (("huggingface", ["huggingface.co"]), ("gemini", ["generativelanguage.googleapis.com"]), ("news_feeds", ["feeds.example.com"]))]
    assert len(M.validate(many)["apis"]) == 6


def test_no_secrets_and_the_research_guards():
    for key in ("api_key", "token", "password", "secret", "authorization", "private_key", "credential"):
        for place in ("top", "model", "crn", "persona"):
            m = copy.deepcopy(LUNA)
            (m if place == "top" else m[place])[key] = "x"
            with pytest.raises(M.RackError):
                M.validate(m)
    bad(lambda m: m.update(mode="free_roam"), "computer_use_research")
    bad(lambda m: m.update(human_takeover=False), "human_takeover")
    bad(lambda m: m.update(human_takeover="true"), "human_takeover")
    bad(lambda m: m.update(audit_log="plain"), "hash-chained")
    for k, v in (("cpus", 0.1), ("cpus", 9), ("cpus", True), ("memory_mb", 100), ("memory_mb", 20000), ("max_steps", 0), ("max_steps", 501), ("wall_clock_s", 5), ("wall_clock_s", 7200), ("max_steps", 1.5)):
        bad(lambda m, k=k, v=v: m["limits"].update({k: v}), "limits")
    bad(lambda m: m["limits"].pop("cpus"), "limits")
    bad(lambda m: m.update(container="X"), "container")
    bad(lambda m: m.update(container="has space"), "container")
    bad(lambda m: m.update(format="fikurack/2"), "format")
    for junk in (None, [], "x", 5):
        with pytest.raises(M.RackError):
            M.validate(junk)


def test_a_rack_of_containers_built_side_by_side():
    assert len(M.validate_rack([LUNA, LENIA], PACK)) == 2
    twin = copy.deepcopy(LUNA); twin["container"] = "fiku-luna-02"
    with pytest.raises(M.RackError, match="identical"):                                              # a second Luna with the same CRN and APIs adds nothing
        M.validate_rack([LUNA, twin])
    other = copy.deepcopy(LUNA); other["container"] = "fiku-luna-02"; other["apis"] = other["apis"][:2]
    assert len(M.validate_rack([LUNA, other, LENIA])) == 3                                           # same persona with a different API set may differ in behaviour
    dup = copy.deepcopy(LENIA); dup["container"] = "fiku-luna-01"
    with pytest.raises(M.RackError, match="duplicate id"):
        M.validate_rack([LUNA, dup])
    assert M.validate_rack([]) == []
