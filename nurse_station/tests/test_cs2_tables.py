import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("cs2_tables", NS / "deck/cs2_tables.py")
ct = importlib.util.module_from_spec(_s)
_s.loader.exec_module(ct)
T = ct.load()
L = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
AIM = json.loads((NS / "play/aim_scene.json").read_text(encoding="utf-8"))


def test_tables_are_valid_and_every_row_rests_on_unopened_ledger_claims():
    assert ct.check(T, L) is True
    cl = {c["id"]: c for c in L["claims"]}
    assert {c["status"] for c in L["claims"] if c["id"] in {f"C{i}" for i in range(65, 75)}} == {"reported", "unverified", "search-gap"}
    assert all(not s["opened"] for s in L["sources"]) and not [c for c in L["claims"] if c["status"] == "verified"]
    assert cl["C66"]["status"] == "unverified" and cl["C72"]["status"] == "unverified" and cl["C73"]["status"] == "search-gap" and cl["C74"]["status"] == "search-gap"
    assert "1,862,531" in cl["C65"]["text"] and "12 April 2025" in cl["C65"]["text"]
    for c in L["claims"][-10:]:
        assert c["stageClaim"] in STAGE["claims"] and STAGE["claims"][c["stageClaim"]]["status"] == "unchecked"


def test_five_gem_styles_cover_the_five_conventional_roles_and_stay_fictional():
    assert [g["gem"] for g in T["gems"]] == ["gemRed", "gemBlue", "gemGreen", "gemYellow", "gemPurple"]
    assert [g["role"].split("(")[0] for g in T["gems"]] == ["エントリー", "指揮", "サポート", "スナイパー", "ラーカー"]
    assert [g.get("proposed_new", False) for g in T["gems"]] == [False, False, False, True, True] and "FICTIONAL teaching personas" in T["note"]
    assert T["gems"][2]["style"].count("LLM 拡張装置") == 1


def test_weapon_and_input_knowledge_is_about_the_game_not_real_equipment_and_gives_no_prices_or_settings_advice():
    blob = json.dumps(T, ensure_ascii=False)
    assert "ゲームの中の道具の分類" in T["weapons"]["caution"] and [c["id"] for c in T["weapons"]["categories"]] == ["pistol", "rifle", "smg", "heavy"]
    assert "ドル" not in json.dumps(T["weapons"], ensure_ascii=False) and "eDPI=DPI×感度" in json.dumps(T["input"], ensure_ascii=False)
    assert "手を休める" in T["input"]["child_note"] and "すすめない" in T["input"]["child_note"]
    for bad in ("s1mple", "NiKo", "ZywOo", "殺", "血", "おすすめの感度"):
        assert bad not in blob, bad
    assert "@" not in blob


def test_the_tables_stay_out_of_the_kids_scene():
    scene = json.dumps({k: v for k, v in AIM.items() if k != "note"}, ensure_ascii=False)        # the note may name the separate research task; the scene itself must not
    assert AIM["targets"]["shape"] == "circle" and "CS2" not in scene
    assert "kids' iOS scene" in T["note"] and "not affiliated" in T["note"]


@pytest.mark.parametrize("edit,needle", [
    (lambda t: t["market"][0].update(provisional=False), "provisional"), (lambda t: t["market"][1].update(status="reported"), "must match"), (lambda t: t["market"][0].update(claims=["C999"]), "exist"),
    (lambda t: t["gems"].pop(), "five gems"), (lambda t: t["gems"][0].update(weapon_kinds=[]), "each gem"), (lambda t: t["gems"][2].update(proposed_new=True), "proposed"),
    (lambda t: t["weapons"]["categories"].pop(), "in-game"), (lambda t: t["weapons"].update(caution="実在の道具の説明"), "in-game"), (lambda t: t["weapons"]["categories"][0].update(use="2700ドル"), "prices"),
    (lambda t: t["input"]["devices"].pop(), "input devices"), (lambda t: t["input"].update(child_note="設定をすすめる"), "child note"),
    (lambda t: t["gems"][0].update(style="敵を倒す"), "banned"), (lambda t: t["gems"][0].update(style="s1mple のように"), "banned"),
    (lambda t: t["gems"][0].update(lesson="a" + chr(64) + "b.example"), "address"), (lambda t: t.update(note="tables"), "must state"), (lambda t: t["expansion"].__delitem__(slice(1, None)), "expansion"),
])
def test_the_tables_checker_rejects_unsafe_variants(edit, needle):
    t = copy.deepcopy(T)
    edit(t)
    with pytest.raises(ct.TablesError, match=needle):
        ct.check(t, L)


def test_a_verified_claim_forces_the_note_and_rows_to_be_revisited():
    l2 = copy.deepcopy(L)
    [c for c in l2["claims"] if c["id"] == "C65"][0]["status"] = "verified"
    with pytest.raises(ct.TablesError, match="nothing is verified|must match"):
        ct.check(T, l2)
