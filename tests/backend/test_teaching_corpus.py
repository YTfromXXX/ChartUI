import json
import pathlib
import pytest
from datasets.teaching_corpus import validate as v

EX = pathlib.Path(__file__).resolve().parents[2] / "datasets/teaching_corpus/examples/entries.json"


@pytest.fixture
def data():
    d = json.load(open(EX))
    return d["entries"], d["ledger"]


def test_examples_pass(data):
    assert v.validate(*data) == []


def base(**kw):
    e = {"id": "t", "kind": "exemplar", "form": "play", "tradition": "original", "seed_words": ["x"],
         "origin": "original", "speakers": []}
    e.update(kw)
    return e


def test_prophet_cannot_be_a_speaker():
    errs = v.check_entry(base(speakers=[{"name": "Moses", "role": "fictional_person"}]), {})
    assert any("only as a cited quotation" in x for x in errs)
    errs = v.check_entry(base(speakers=[{"name": "Muhammad", "role": "narrator"}]), {})
    assert errs


def test_lens_only_for_own_tradition():
    assert v.check_entry(base(tradition="islamic", lenses=["apostolic_rule"]), {})
    assert not v.check_entry(base(tradition="christian", lenses=["apostolic_rule"]), {})


def test_quote_needs_ledger_row_and_fields():
    assert v.check_entry(base(origin="quoted", quotes=[{"ledger_id": "nope"}]), {})
    assert v.check_ledger({"L": {"work": "w"}})


def test_failure_needs_formula_and_observers_only():
    assert v.check_entry(base(kind="failure", form="formula"), {})
    ok = base(kind="failure", form="formula", formal={"formula": "a->b"},
              speakers=[{"name": "O", "role": "observer"}])
    assert v.check_entry(ok, {}) == []
    bad = dict(ok, speakers=[{"name": "C", "role": "chorus"}])
    assert v.check_entry(bad, {})
    assert v.check_entry(dict(ok, form="play"), {})


def test_no_images():
    assert v.check_entry(base(image="x.png"), {})
