import copy
import pytest
from datasets.teaching_corpus import mentesearch_main as m, namespace as ns
from datasets import venetian_solitaire as vs


def test_namespace_is_the_fixed_identifier():
    assert ns.NAMESPACE == "gemini_candy_flash_botanicalCRN_(os: import:)"
    assert ns.gemini_candy_flash_botanicalCRN_os_import is ns.NAMESPACE


def test_silhouette_seats():
    s = m.MenteSearchMain()
    assert len(s.A.persona_names) == 11 and "ルナ" in s.A.persona_names   # 10 herb seats + Luna
    assert len(s.B.persona_names) == 9 and "レニア・フェアリー" in s.B.persona_names   # 8 flower seats + Lenia
    assert not set(s.A.persona_names) & set(s.B.persona_names)


def test_call_form_and_verbatim_sourced_answer():
    s = m.MenteSearchMain()
    r = s.A.persona("セージ")("傷から学ぶ", [])
    assert r["status"] == "ok" and r["generated"] is False and r["format"] == "mentesearch-main/1"
    line = next(l for l in s.A._lines if l["id"] == r["sources"][0])
    assert r["answer"] == line["text"] and line["persona"] == "セージ"


def test_no_source_means_no_answer():
    r = m.MenteSearchMain().A.persona("セージ")("zzzz qqqq")
    assert r["status"] == "no_source" and r["answer"] is None and r["sources"] == []


def test_persona_of_other_silhouette_is_refused():
    with pytest.raises(KeyError):
        m.MenteSearchMain().A.persona("ミモザ")


def test_cross_reference_is_an_error():
    s = m.MenteSearchMain()
    b_id = next(iter(s.B._ids))
    with pytest.raises(m.CrossReference):
        s.A.call("セージ", "傷", [b_id], _foreign_ids=s.B._ids)
    with pytest.raises(m.UnknownRef):
        s.A.call("セージ", "傷", ["nope"])


def test_independence_a_unchanged_when_b_changes_or_runs_first():
    base = m.load_lines()
    s1 = m.MenteSearchMain(copy.deepcopy(base))
    first = s1.A.best("動物 失敗")
    tampered = copy.deepcopy(base)
    for l in tampered:
        if l["persona"] in s1.B.persona_names:
            l["text"] = "動物 失敗 失敗 動物"
    s2 = m.MenteSearchMain(tampered)
    s2.B.best("動物 失敗")                       # B asked first, with different corpus
    assert s2.A.best("動物 失敗") == first
    both = s1.ask_both("動物 失敗")
    assert both["A"] == first and set(both["sources"]) >= set(first["sources"])


def test_mutating_a_result_does_not_touch_other_side():
    s = m.MenteSearchMain()
    r = s.ask_both("触れる 距離")
    r["A"]["answer"] = "changed"
    assert s.ask_both("触れる 距離")["B"]["answer"] != "changed"


def test_solitaire_slot_holds_only_confirmed_rules():
    r = vs.RULES
    assert (r["decks"], r["cards"], r["tableau_columns"], r["foundations"]) == (2, 104, 10, 8)
    assert r["decks"] * 52 == r["cards"] and r["decks"] * 4 == r["foundations"]
    assert r["devils_six"] == {"cards": 6} and r["empty_column"] == "king_only"
    assert r["king_columns_excluded_from_deal"] is True and r["status"] == "basic_rules_only"
    assert set(r) == {"format", "status", "decks", "cards", "tableau_columns", "foundations", "devils_six",
                      "empty_column", "king_columns_excluded_from_deal", "source", "not_specified"}
