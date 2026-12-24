import pytest
from datasets.teaching_corpus import manga_mass as mm, freedom


def P(i, scene, who, text, a):
    return {"panel_id": i, "scene_title": scene, "speaker": who, "text": text, "bubble_area_ratio": a}


def test_density_is_not_constant_so_text_matters():
    ps = [P("1", "S", "セージ", "傷から学ぶ動物は多い。だが傷は教師として高くつく。", 0.5),
          P("2", "S", "タイム", "沈黙", 0.5)]
    e = mm.MangaMassSearch(ps)
    a, b = e.panels
    assert a["bubble_area_ratio"] == b["bubble_area_ratio"] and a["density"] != b["density"] and a["mass"] != b["mass"]


def test_mass_relative_to_corpus_max_in_unit_interval():
    e = mm.MangaMassSearch(mm.panels_from_play(), area_source="stand-in")
    ms = [p["mass"] for p in e.panels]
    assert max(ms) == 1.0 and min(ms) > 0


def test_persona_count_uses_known_speakers_and_theta():
    ps = [P("1", "S", "セージ", "傷から学ぶ動物は多い。だが傷は教師として高くつく。", 1.0),
          P("2", "S", "タイム", "一日を数えられる動物", 1.0),
          P("3", "S", "ミンテ", "あ", 0.01)]
    s = mm.MangaMassSearch(ps).scenes()[0]
    assert "ミンテ" not in s["active_personas"] and s["persona_count"] == len(s["active_personas"])
    assert s["key"] == "(S) : (%d)" % s["persona_count"]
    s0 = mm.MangaMassSearch(ps, theta=0.0001).scenes()[0]
    assert s0["persona_count"] == 3


def test_results_are_marked_provisional_and_report_area_source():
    for s in mm.MangaMassSearch(mm.panels_from_play(), area_source="stand-in from line length").scenes():
        assert "仮" in s["provisional"] and s["area_source"].startswith("stand-in")


def test_play_has_four_persona_scenes_and_feeds_freedom_persona_count():
    sc = mm.MangaMassSearch(mm.panels_from_play(), area_source="stand-in").scenes()
    assert len(sc) == 4   # scene 5 has only the narrator, no persona line
    names = sorted({n for s in sc for n in s["active_personas"]})
    entries = [{"kind": "exemplar", "text": "x", "speakers": [{"name": n, "role": "fictional_person"}]} for n in names]
    assert freedom.counts(entries, [])["personas"] == len(names)


def test_search_ranks_by_content_not_by_silhouette():
    e = mm.MangaMassSearch(mm.panels_from_play(), area_source="stand-in")
    hits = e.search("基準線")
    assert hits and all(h["query_coverage"] > 0 for h in hits) and "順位" in hits[0]["scene_title"]
    assert e.search("zzzz") == []


def test_bad_area_ratio_rejected():
    with pytest.raises(ValueError):
        mm.MangaMassSearch([P("1", "S", "セージ", "x", 0)])


def test_no_sklearn_dependency():
    import inspect
    assert "sklearn" not in inspect.getsource(mm)


def _engine():
    return mm.MangaMassSearch(mm.panels_from_play(), area_source="stand-in from line length (no panel-layout data)")


def test_term_contributions_add_up_to_the_mass():
    e = _engine()
    for p in e.panels:
        allt = e.top_terms(p, k=10_000)
        assert abs(sum(t["mass_contribution"] for t in allt) - p["mass"]) < 0.003
        top5 = e.top_terms(p, 5)
        assert len(top5) <= 5 and [t["weight"] for t in top5] == sorted((t["weight"] for t in top5), reverse=True)


def test_ledger_rows_carry_evidence_and_notes():
    rows = _engine().ledger_rows()
    assert len(rows) == 15
    r = rows[0]
    assert r["kind"] == "mass_evidence" and r["id"].startswith("mass:") and len(r["text_sha256"]) == 64
    assert "仮" in r["provisional"] and "代用値" in r["provisional"] and r["area_source"].startswith("stand-in")
    assert 0 < r["explained_share"] <= 1


def test_committed_ledger_matches_the_code(tmp_path):
    import json, pathlib
    out = tmp_path / "l.json"
    mm.write_ledger(out)
    committed = pathlib.Path(__file__).resolve().parents[2] / "datasets/teaching_corpus/ledger/mass_evidence.json"
    assert json.load(open(out)) == json.load(open(committed))


def test_dialogue_lines_carry_no_editorial_references():
    import re
    for p in mm.panels_from_play():
        assert "§" not in p["text"] and not re.search(r"[(（][^)）]*[)）]\s*$", p["text"]), p["text"]


def test_second_play_has_no_forbidden_voices_and_loads():
    from datasets.teaching_corpus import validate as v
    R = ["シグマ", "レジャー", "コミット", "マス", "フリーダ", "オブザ"]
    ps = mm.panels_from_play(__import__("pathlib").Path(__file__).resolve().parents[2] / "datasets/teaching_corpus/plays/second_play.md", R)
    assert len(ps) == 17 and {p["scene_title"] for p in ps} == {"第一場 — 一文字の差", "第二場 — 三つの皮膚"}
    assert not any(v._norm(p["speaker"]) in v.FORBIDDEN_VOICES for p in ps)
    sc = mm.MangaMassSearch(ps, area_source="stand-in").scenes()
    assert all("unsided_mass_share" in s for s in sc)
