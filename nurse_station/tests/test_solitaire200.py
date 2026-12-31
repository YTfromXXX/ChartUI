import copy
import hashlib
import importlib.util
import json
import pathlib
import xml.etree.ElementTree as ET
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
D = NS / "solitaire200"
_spec = importlib.util.spec_from_file_location("solitaire200", D / "solitaire200.py")
s2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s2)
SPEC = s2.load()


def rec(**kw):
    base = {"id": "own-card-001", "kind": "own", "terms": "owner", "reviewer": "reviewer-1", "sha256": hashlib.sha256(b"card").hexdigest()}
    base.update(kw)
    return base


def test_spec_has_200_empty_cards_in_8_canals_and_the_requested_title():
    assert s2.check(SPEC) is True and len(SPEC["slots"]) == 200 and [c["cards"] for c in SPEC["layout"]["canals"]] == [25] * 8
    assert SPEC["title"]["ja"] == "ソリティア・コード 200" and SPEC["title"]["en"] == "SOLITAIRE CODE 200"
    assert s2.progress(SPEC)["laid"] == 0 and all(s["prompt"] is None for s in SPEC["slots"])
    assert "not bundled or reproduced" in SPEC["note"] and "nothing here is a diagnostic" in SPEC["note"]


def test_a_card_is_laid_only_through_a_use_record_and_the_original_is_untouched():
    before = copy.deepcopy(SPEC)
    new = s2.lay(SPEC, "Q001", "今日いちばん気づいたことは何ですか。", rec())
    assert new["slots"][0]["status"] == "laid" and new["slots"][0]["record"] == "own-card-001" and s2.progress(new)["laid"] == 1 and SPEC == before
    for bad, needle in ((dict(rec(), kind="unknown"), "QUARANTINE"), (dict(rec(), kind="nope"), "REFUSE"), (dict(rec(), reviewer=""), "REFUSE"), (dict(rec(), sha256="zz"), "REFUSE"), (dict(rec(), terms="not-owner"), "REFUSE")):
        with pytest.raises(s2.SpecError, match=needle):
            s2.lay(SPEC, "Q002", "ok", bad)
    with pytest.raises(s2.SpecError, match="already laid"):
        s2.lay(new, "Q001", "again", rec())
    with pytest.raises(s2.SpecError, match="unknown slot"):
        s2.lay(SPEC, "Q999", "ok", rec())
    for p in ("", "x" * 121, "<b>x</b>", "a" + chr(64) + "b", "line\nbreak"):
        with pytest.raises(s2.SpecError):
            s2.lay(SPEC, "Q003", p, rec())


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["layout"]["canals"].pop(), "8 canals"), (lambda s: s["slots"].pop(), "Q001..Q200"), (lambda s: s["slots"][5].update(canal="nope"), "bad canal"),
    (lambda s: s["slots"][5].update(row=26), "bad canal or row"), (lambda s: s["slots"][5].update(prompt="x"), "no prompt"), (lambda s: s["slots"][5].update(status="laid", prompt=None), "short plain prompt"),
    (lambda s: s.update(isProvisional=False), "provisional"), (lambda s: s["placement"].update(requires="QUARANTINE"), "USE"), (lambda s: s.update(note="a test"), "must state"),
])
def test_the_checker_catches_broken_specs(edit, needle):
    s = copy.deepcopy(SPEC)
    edit(s)
    with pytest.raises(s2.SpecError, match=needle):
        s2.check(s)


def test_logo_is_plain_valid_svg_with_the_english_title_and_no_outside_references():
    text = (D / "logo.svg").read_text(encoding="utf-8")
    root = ET.fromstring(text)
    assert root.tag.endswith("svg") and "SOLITAIRE" in text and "CODE" in text and "200" in text and "Lay only what you can name." in text
    for bad in ("<script", "href", "http://www.w3.org/1999/xlink", "url(", "<image", "onload", "<foreignObject", "@import"):
        assert bad not in text, bad
    assert SPEC["logo"]["file"] == "logo.svg" and SPEC["logo"]["tagline_en"] == "Lay only what you can name."


def test_trial_plan_is_a_plan_with_no_keys_accounts_or_calls():
    t = json.loads((D / "provider_trial_plan.json").read_text(encoding="utf-8"))
    blob = json.dumps(t, ensure_ascii=False).lower()
    assert "calls no provider, holds no key" in t["note"] and [c["id"] for c in t["cases"]] == ["t1", "t2", "t3", "t4", "t5"] and all(p["verified"] is False for p in t["providers"])
    for bad in ("sk-", "api_key", "apikey", "password", "gmail", "balance:"):
        assert bad not in blob, bad
    assert {"keys", "account names", "addresses", "balances"} <= set(t["record"]["never"]) and "no provider's output changes a signature" in t["decision_rule"]
    assert any("refuses" in " ".join(c["pass"]) for c in t["cases"] if c["id"] in ("t4", "t5"))


def test_handoff_gives_generic_commands_and_no_personal_details():
    h = (D / "HANDOFF.md").read_text(encoding="utf-8")
    assert "git clone --branch claude/nurse-station-departments" in h and "GSNurseStationLibrary" in h and "python3 -m pytest" in h
    for bad in ("/Users/", "dirham", "gmail", "password", "token"):
        assert bad not in h.lower(), bad
