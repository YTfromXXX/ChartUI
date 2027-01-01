import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("market_tables", NS / "deck/market_tables.py")
mt = importlib.util.module_from_spec(_s)
_s.loader.exec_module(mt)
T = mt.load("play/market_tables.json")
B = mt.load("play/gem_branches.json")
L = mt.load("docs/research/venetian_solitaire_ledger.json")
STAGE = mt.load("play/paper_stage.json")
CS2 = mt.load("play/cs2_tables.json")
TABLE_KEYS = {"adult_romance_games", "distribution", "dating_apps", "asset_markets", "balance"}
NEW = mt.NEW_CLAIMS


def test_tables_and_branches_are_valid_and_nothing_is_verified():
    assert mt.check_tables(T, L) is True and mt.check_branches(B, L, TABLE_KEYS) is True
    cl = {c["id"]: c for c in L["claims"]}
    assert all(not s["opened"] for s in L["sources"]) and not [c for c in L["claims"] if c["status"] == "verified"]
    assert {cl[i]["status"] for i in NEW} == {"reported", "unverified", "search-gap"}
    assert [i for i in NEW if cl[i]["status"] == "search-gap"] == ["C77", "C80", "C83", "C85", "C87"]
    assert [i for i in NEW if cl[i]["status"] == "unverified"] == ["C75", "C76", "C90"]
    for i in NEW:
        assert cl[i]["stageClaim"] in STAGE["claims"] and STAGE["claims"][cl[i]["stageClaim"]]["status"] == "unchecked"


def test_every_new_claim_is_in_a_table_in_the_trunk_and_in_at_least_one_gem_branch():
    in_tables = {c for sec in mt.SECTIONS for r in T[sec]["rows"] for c in r["claims"]}
    in_branches = {c for br in B["branches"].values() for c in br["claims"]}
    assert set(NEW) <= in_tables and set(NEW) <= set(B["trunk"]["claims"]) and set(NEW) <= in_branches
    assert set(B["trunk"]["claims"]) == {f"C{i}" for i in range(65, 91)} and B["trunk"]["tables"] == ["play/cs2_tables.json", "play/market_tables.json"]
    assert {g["gem"] for g in CS2["gems"]} == set(B["branches"])


def test_the_merge_keeps_conflicts_side_by_side_and_changes_no_status():
    assert B["merge"]["changes_status"] is False and B["merge"]["conflicts_kept"] == ["C75", "C90", "C78"]
    assert "a merge never turns a reported claim into a verified one" in B["note"] and "not a git merge" in B["note"]
    assert B["branches"]["gemGreen"]["note"].startswith("study-labs-forms")
    assert B["branches"]["gemBlue"]["lens"].startswith("市場を見渡す平衡感覚")


def test_gaps_stay_gaps_and_definitions_are_never_mixed():
    for sec in mt.SECTIONS:
        for r in T[sec]["rows"]:
            if r["status"] == "search-gap":
                assert "分からない" in r["value"]
    assert len(T["balance"]["rules"]) == 4 and "足さない、比べない" in T["balance"]["rules"][0]
    by = {r["id"]: r for r in T["dating_apps"]["rows"]}
    assert "支払う率ではない" in by["p_jp"]["value"] and by["p_age"]["status"] == "search-gap" and by["p_jp_age"]["status"] == "search-gap"


def test_adult_market_data_stays_out_of_the_kids_app_and_names_no_content_or_minors_targeting():
    blob = json.dumps(T, ensure_ascii=False) + json.dumps(B, ensure_ascii=False)
    assert T["adult_romance_games"]["age_rating"] == "18+ only" and "never applied to the kids' iOS app" in T["note"] and "never used to target minors" in T["note"]
    for bad in mt.BANNED:
        assert bad not in blob, bad
    assert "@" not in blob
    fab = mt.load("play/fabrica_plan.json")
    assert fab["points"]["withdrawable"] is False and "Updoll" not in blob


@pytest.mark.parametrize("edit,needle", [
    (lambda t: t["dating_apps"]["rows"][0].update(provisional=False), "provisional"), (lambda t: t["dating_apps"]["rows"][2].update(status="reported"), "must match"), (lambda t: t["dating_apps"]["rows"][2].update(value="約40%"), "not known"),
    (lambda t: t["asset_markets"]["rows"][0].update(claims=["C999"]), "exist"), (lambda t: t["asset_markets"]["rows"].pop(), "appears in a table"), (lambda t: t["adult_romance_games"].update(age_rating="all"), "18+"),
    (lambda t: t["balance"]["rules"].pop(), "balance rules"), (lambda t: t["guards"].pop(), "balance rules"), (lambda t: t.update(note="tables"), "must state"),
    (lambda t: t["dating_apps"]["rows"][0].update(value="今すぐ買うべき"), "banned"), (lambda t: t["dating_apps"]["rows"][0].update(value="a" + chr(64) + "b.example"), "address"),
])
def test_table_checker_rejects_unsafe_variants(edit, needle):
    t = copy.deepcopy(T)
    edit(t)
    with pytest.raises(mt.MarketError, match=needle):
        mt.check_tables(t, L)


@pytest.mark.parametrize("edit,needle", [
    (lambda b: b["branches"].pop("gemPurple"), "five branches"), (lambda b: b["trunk"].update(verified=1), "nothing verified"), (lambda b: b["trunk"]["claims"].remove("C90"), "every claim"),
    (lambda b: b["trunk"]["claims"].append("C999"), "real ones"), (lambda b: b["branches"]["gemRed"].update(claims=["C500"]), "missing from the trunk"), (lambda b: b["branches"]["gemRed"].update(learned=["nope"]), "must exist"),
    (lambda b: b["branches"]["gemRed"].update(claims=[]), "each branch"), (lambda b: b["merge"].update(changes_status=True), "changes no status"), (lambda b: b["merge"].update(merged=False), "changes no status"),
    (lambda b: b["branches"]["gemYellow"].update(claims=["C78"]), "unmerged|missing"), (lambda b: b.update(note="branches"), "must state"),
])
def test_branch_checker_rejects_unsafe_variants(edit, needle):
    b = copy.deepcopy(B)
    edit(b)
    with pytest.raises(mt.MarketError, match=needle):
        mt.check_branches(b, L, TABLE_KEYS)


def test_a_verified_claim_forces_a_revisit():
    l2 = copy.deepcopy(L)
    [c for c in l2["claims"] if c["id"] == "C81"][0]["status"] = "verified"
    with pytest.raises(mt.MarketError):
        mt.check_tables(T, l2)
    with pytest.raises(mt.MarketError):
        mt.check_branches(B, l2, TABLE_KEYS)
