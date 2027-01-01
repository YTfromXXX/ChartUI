import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("istanbul_scenes", NS / "deck/istanbul_scenes.py")
ic = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ic)
V = ic.load()
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def test_scenes_are_valid_fiction_with_invented_speakers_and_a_novel_used_only_as_a_mood():
    assert ic.check(V, STAGE) is True and [s["id"] for s in V["scenes"]] == ["miniature_workshop", "ash_layers"]
    assert set(V["personas"]) == {"naim", "zuhra", "yus", "red", "luna6"} and all(p["fictional"] for p in V["personas"].values())
    assert "no character, plot line or passage from the novel" in V["note"] and "MOOD" in V["note"]
    blob = json.dumps(V["scenes"], ensure_ascii=False)
    for bad in ic.NOVEL_NAMES + ic.REAL + ic.FILM:
        assert bad not in blob.replace("ディオクレティアヌス", "") or bad == "ディオクレティアヌス", bad


def test_every_fact_is_a_reported_caption_and_the_library_claim_is_stated_as_a_gap_and_no_culprit_is_named():
    by = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    for s in V["scenes"]:
        for c in s["claims"]:
            assert c in STAGE["claims"] and c in by and by[c]["status"] in ("reported", "search-gap")
    cap = [l["text"] for s in V["scenes"] for l in s["lines"] if l["who"] == "luna6" and "報告あり・未確認" in l["text"]]
    assert len(cap) == 5 and any("聖書の焼却" in t for t in cap) and any("石棺" in t for t in cap) and any("475年" in t for t in cap) and any("532年" in t for t in cap)
    lib = [l["text"] for l in V["scenes"][1]["lines"] if "見つかっていません" in l["text"]]
    assert lib and "焼いたという資料" in lib[0] and by["c_diocletian_library_gap"]["status"] == "search-gap"
    blob = json.dumps(V["scenes"], ensure_ascii=False)
    for bad in ic.CULPRIT + ic.GRAPHIC:
        assert bad not in blob, bad
    assert "バシリスクス" not in blob and "basiliscus" not in blob.lower()


def test_the_scene_echoes_consent_and_the_ledger_wall_without_giving_an_answer():
    lines = [l["text"] for l in V["scenes"][1]["lines"]]
    assert any("持ち主に聞いてから" in t for t in lines) and any("台帳の壁" in t for t in lines) and "答えは出さず" in lines[-1] and V["insert"]["status"].startswith("proposal")


@pytest.mark.parametrize("edit,needle", [
    (lambda v: v["personas"]["naim"].update(name="オスマン親方"), "invented"), (lambda v: v["personas"]["zuhra"].update(fictional=False), "invented"),
    (lambda v: v["scenes"][0]["lines"][0].update(who="naim"), "narrator"), (lambda v: v["scenes"][1]["lines"][-1].update(who="red"), "narrator"),
    (lambda v: v["scenes"][0]["lines"][1].update(text="パムクは言った"), "real name"), (lambda v: v["scenes"][1]["lines"][0].update(text="ディオクレティアヌスが書を焼いた。"), "real name"),
    (lambda v: v["scenes"][1]["lines"][3].update(text="バシリスクスが火をつけた。"), "real name|banned"), (lambda v: v["scenes"][1]["lines"][3].update(text="誰かが火をつけた。犯人は分かる。"), "banned"),
    (lambda v: v["scenes"][1]["lines"][5].update(text="血が流れた。"), "graphic"), (lambda v: v["scenes"][1]["lines"][1].update(text="この皇帝は図書館を守った。"), "no source shows"),
    (lambda v: v["scenes"][0]["lines"][1].update(text="今すぐ描かないと後悔する"), "banned"), (lambda v: v["scenes"][0].update(claims=["nope"]), "claim"),
    (lambda v: v["insert"].update(status="final"), "proposal"), (lambda v: v.update(note="x"), "must state"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    v = copy.deepcopy(V)
    edit(v)
    with pytest.raises(ic.IstanbulError, match=needle):
        ic.check(v, STAGE)
