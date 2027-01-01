import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("purple_profile", NS / "deck/purple_profile.py")
pp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pp)
P = pp.load()
L = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
B = json.loads((NS / "play/gem_branches.json").read_text(encoding="utf-8"))


def test_profile_is_valid_fictional_and_consistent_with_her_branch():
    assert pp.check(P, L) is True
    assert P["id"] == "gemPurple" and P["fictional"] and P["adult"] and not P["canExecute"]
    assert P["knowledge_branch"]["claims"] == B["branches"]["gemPurple"]["claims"] and P["lens"] == B["branches"]["gemPurple"]["lens"]
    assert {c["status"] for c in L["claims"] if c["id"] in P["knowledge_branch"]["claims"]} <= {"reported", "search-gap"}


def test_favourites_are_titles_only_from_memory_with_one_invented_work_and_no_scenes():
    f = P["favorites"]
    assert [w["title"] for w in f["films"]] == ["ベルリン・天使の詩", "ロスト・イン・トランスレーション", "千と千尋の神隠し"]
    assert [w["title"] for w in f["manga"]][:2] == ["蟲師", "ヨコハマ買い出し紀行"] and f["manga"][2]["creator"] == "(架空)" and f["manga"][2]["year"] is None
    assert "確かめていない" in f["caveat"] and "NOT checked by any search" in P["note"]
    assert all(len(w["why"]) <= 60 and "場面" not in w["why"] for w in f["films"] + f["manga"])


def test_she_never_follows_anyone_gives_no_advice_and_is_not_pressuring():
    assert "never follows or watches any real person" in P["note"] and "she never follows or watches any real person" in P["limits"]
    blob = json.dumps({k: v for k, v in P.items() if k not in ("note", "limits")}, ensure_ascii=False)
    for w in pp.BANNED:
        assert w not in blob, w
    assert "@" not in blob and "急かさない" in " ".join(P["personality"])


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p.update(fictional=False), "fictional adult"), (lambda p: p.update(canExecute=True), "fictional adult"), (lambda p: p["look"].update(note="顔を描く"), "fictional adult"),
    (lambda p: p["favorites"]["films"].pop(), "three films"), (lambda p: p["favorites"].update(caveat="確認済み"), "three films"), (lambda p: p["favorites"]["films"][0].update(why="あ" * 61), "short reason"),
    (lambda p: p["favorites"]["films"][0].update(year=1500), "plausible"), (lambda p: p["favorites"]["manga"][2].update(creator="誰か"), "invented"),
    (lambda p: p["personality"].append("今すぐ動く"), "banned"), (lambda p: p["interests"].append("a" + chr(64) + "b.example"), "address"),
    (lambda p: p["limits"].pop(), "limits"), (lambda p: p["relations"].pop("gemRed"), "limits"), (lambda p: p["knowledge_branch"]["claims"].append("C999"), "branch claims"), (lambda p: p.update(note="profile"), "must state"),
])
def test_checker_rejects_unsafe_variants(edit, needle):
    p = copy.deepcopy(P)
    edit(p)
    with pytest.raises(pp.ProfileError, match=needle):
        pp.check(p, L)


_b = importlib.util.spec_from_file_location("purple_back", NS / "deck/purple_back.py")
pb = importlib.util.module_from_spec(_b)
_b.loader.exec_module(pb)


def test_tattoo_is_a_centipede_like_dragon_along_the_spine_shown_only_from_behind_and_represents_no_real_group():
    t = P["look"]["tattoo"]
    assert "百足龍" in t["motif"] and "背骨に沿う" in t["placement"] and t["segments"] == pb.SEGMENTS == 15 and t["svg"] == "play/gem_purple_back.svg"
    assert "後ろ姿の下絵" in t["visible_when"] and "表さない" in t["meaning_note"] and "顔は描かない" in P["look"]["note"]
    assert "no nudity: the drawing is a design sheet on a plain silhouette" in t["guards"]
    assert any("節" in s for s in P["strengths"]) and len(P["strengths"]) == 4 and any("足さない" in s for s in P["strengths"])


def test_svg_is_current_deterministic_self_contained_and_has_fifteen_segments_plus_a_head():
    svg = (NS / "play/gem_purple_back.svg").read_text(encoding="utf-8")
    assert svg == pb.build() == pb.build()
    import xml.etree.ElementTree as ET
    root = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"
    assert len(root.findall(ns + "ellipse")) == 16 and root.find(ns + "title") is not None and not root.findall(ns + "text")
    for bad in ("<script", "href", "http://www.w3.org/1999/xlink", "url(", "@import", "onload", "<image", "<foreignObject"):
        assert bad not in svg, bad
    assert len(svg) < 12000


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["look"]["tattoo"].update(segments=12), "15 segments"), (lambda p: p["look"]["tattoo"].update(visible_when="いつも見える"), "15 segments"), (lambda p: p["look"]["tattoo"].update(meaning_note="ある団体の印"), "15 segments"),
    (lambda p: p["look"]["tattoo"]["guards"].pop(), "15 segments"), (lambda p: p["look"]["tattoo"].update(motif="蛇"), "centipede-like dragon"), (lambda p: p["look"]["tattoo"].update(placement="腕"), "centipede-like dragon"),
    (lambda p: p["strengths"].pop(), "segment-by-segment"), (lambda p: p["look"].pop("tattoo"), "tattoo"),
])
def test_tattoo_checker_rejects_variants(edit, needle):
    p = copy.deepcopy(P)
    edit(p)
    with pytest.raises((pp.ProfileError, KeyError), match=needle):
        pp.check(p, L)
