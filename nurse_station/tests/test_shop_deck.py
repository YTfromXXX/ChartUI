import pathlib
import re
import zipfile
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
PPTX = NS / "play/shop_interior_deck.pptx"
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
pptx = pytest.importorskip("pptx")


def slides():
    prs = pptx.Presentation(str(PPTX))
    out = []
    for sl in prs.slides:
        text = " ".join(sh.text_frame.text for sh in sl.shapes if sh.has_text_frame)
        notes = sl.notes_slide.notes_text_frame.text if sl.has_notes_slide else ""
        out.append((text, notes))
    return out


def test_seven_slides_each_with_notes_and_nothing_empty():
    s = slides()
    assert len(s) == 7 and all(t.strip() for t, _ in s) and all(n.strip() for _, n in s)
    assert "補遺A" in s[0][0] and "店内" in s[1][0] and "0" in s[3][0] and "ダークマター" in s[4][0] and "休んでもかまいません" in s[6][0]


def test_no_picture_or_external_media_everything_is_native_shapes():
    with zipfile.ZipFile(PPTX) as z:
        names = z.namelist()
        assert not [n for n in names if n.startswith("ppt/media/")]
        xml = "".join(z.read(n).decode("utf-8", "ignore") for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
    assert "<p:pic>" not in xml and "r:embed" not in xml and "r:link" not in xml and "http://" not in re.sub(r"http://schemas\.[^\"]+|http://www\.w3\.org[^\"]*", "", xml)


def test_the_cast_is_fictional_name_cards_are_empty_labels_and_no_real_group_or_pressure_word():
    allt = " ".join(t + " " + n for t, n in slides())
    assert "呼び名の札" in allt and "見た目・台詞・能力" in allt and "すべて創作" in allt and "SUPERGENESIS-xlv" in allt and "トム＝サイエンス教授の友人たち" in allt and "紅" in allt
    for bad in ("サイエントロジー", "ジョジョの奇妙な冒険", "空条", "IBM", "@", "今すぐ購入", "期間限定", "お急ぎください", "治る", "診断"):
        assert bad not in allt
    assert "漫画作品" in allt and "実在の団体" in allt


def test_the_paper_has_the_appendix_and_names_the_deck():
    assert "## 補遺A  望遠鏡の背中(§6 の詩的な設問)" in PAPER and "`play/shop_interior_deck.pptx`" in PAPER and "**0**" in PAPER and "呼び名の札" in PAPER and "実在の団体を指す語は、外した" in PAPER


def test_the_deck_is_in_the_manifest_and_its_hash_matches():
    import hashlib
    import json
    m = json.loads((NS / "play/sonnet_browser_manifest.json").read_text(encoding="utf-8"))
    a = [x for x in m["artifacts"] if x["path"] == "play/shop_interior_deck.pptx"]
    assert len(a) == 1 and a[0]["sha256"] == hashlib.sha256(PPTX.read_bytes()).hexdigest()
