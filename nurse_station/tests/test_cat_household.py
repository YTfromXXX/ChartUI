import json
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
H = json.loads((NS / "play/cat_household.json").read_text(encoding="utf-8"))
DECK = json.loads((NS / "deck/deck_plan.json").read_text(encoding="utf-8"))
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def test_household_is_fiction_with_a_friar_stand_in_and_four_speaking_cats_including_snow():
    assert "FICTIONAL" in H["note"] and "No real person speaks" in H["note"] and "do not speak" in H["note"] and "no real cat is meant" in H["note"]
    assert set(H["cats"]) == {"snow", "leo", "petra", "yona"} and all(c["fictional"] and c["speaks"] for c in H["cats"].values()) and H["cats"]["snow"]["owner_named"] is True
    assert H["humans"]["rucio"]["speaks"] is True and H["humans"]["hosts"]["speaks"] is False and H["humans"]["rucio"]["fictional"] and H["humans"]["hosts"]["fictional"]
    assert len({c["name"] for c in H["cats"].values()}) == 4 and H["cats"]["snow"]["name"] == "スノウ"


def test_the_plan_puts_the_long_conversation_in_the_first_half_and_every_claim_is_in_the_stage_and_ledger():
    assert H["plan"]["chapter"] == "ch4" and "first half" in H["plan"]["position"]
    ch4 = DECK["chapter4"]
    assert ch4[0]["n"] == 76 and ch4[-1]["n"] == 100 and ch4[-1]["n"] <= DECK["deck"]["clicks"] // 2
    ids = {c["stageClaim"] for c in LEDGER["claims"] if c.get("stageClaim")}
    for group in ("seneca", "virgil", "mark", "aaron", "tarot"):
        assert set(H["plan"][group]) <= set(STAGE["claims"]) and set(H["plan"][group]) <= ids
    assert not [c for c in LEDGER["claims"] if c["status"] == "verified"]


def test_tarot_links_are_associations_and_the_ledger_states_the_disputes():
    assert {a["kind"] for a in H["tarot_associations"]} == {"owner_association"} and [a["id"] for a in H["tarot_associations"]] == ["star", "hanged", "wands", "strength"]
    by = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    assert "disputed" in by["c_mark_relics"]["text"] and "pork" in by["c_mark_relics"]["caveat"] and by["c_virgil_astra"]["status"] == "reported-single-source" and "owner's pasted text" in by["c_virgil_astra"]["caveat"]
    assert "178" in by["c_seneca_astra"]["text"] and by["c_mark_features"]["status"] == "unverified" and "fiction" in by["c_pacioli"]["text"]
    assert any("never a prediction" in g or "no prediction" in g for g in H["guards"]) and any("scripture" in g for g in H["guards"]) and any("unverified" in g for g in H["guards"])
