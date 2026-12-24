import json, pathlib
from datasets.teaching_corpus import validate as v

B = pathlib.Path(__file__).resolve().parents[2] / "datasets/teaching_corpus/banquet"
ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_personas_match_unitpack_and_rules():
    d = json.load(open(B / "personas.json"))
    units = {p["unit"] for p in d["personas"]}
    pack = json.load(open(ROOT / "docs/unitpack/unitpack-2.json"))
    assert len(d["personas"]) == 18 and len(units) == 18
    assert {p["name"] for p in d["personas"]}.__len__() == 18
    assert d["shadows"] == {"count": 4, "speak": False, "named": False, "depicted_faces": False}
    assert not any(v._norm(p["name"]) in v.FORBIDDEN_VOICES for p in d["personas"])


def test_play_entry_passes_validator():
    e = {"id": "banquet-play-1", "kind": "exemplar", "form": "play", "tradition": "original",
         "seed_words": ["banquet"], "origin": "original",
         "speakers": [{"name": "語り手", "role": "narrator"}, {"name": "ルナ", "role": "fictional_person"}]}
    assert v.check_entry(e, {}) == []


def test_text_has_no_prophet_speaker_lines():
    text = (B / "long_table.md").read_text()
    for name in ["モーセ", "アロン", "アブラハム", "ムハンマド"]:
        assert not any(l.startswith(name + " ") or l.startswith(name + "　") for l in text.splitlines())
