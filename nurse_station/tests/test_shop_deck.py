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


def test_nine_slides_each_with_notes_and_nothing_empty():
    s = slides()
    assert len(s) == 9 and all(t.strip() for t, _ in s) and all(n.strip() for _, n in s)
    assert "補遺A" in s[0][0] and "店内" in s[1][0] and "0" in s[3][0] and "窓の外の丘" in s[4][0] and "ダークマター" in s[5][0] and "店内の一場面(1)" in s[6][0] and "店内の一場面(2)" in s[7][0] and "休んでもかまいません" in s[8][0]


def test_the_scene_carries_the_owners_wording_verbatim():
    s = slides()
    a, b = s[6][0], s[7][0]
    for need in ("今日の鏡は、少し曇っていますね。{お買い物の予定でも済ましてしまおうかしら。}", "{一緒にお買い物を仕入れる作業を手伝いましょうか?}。", "望遠鏡の人は、背中を向いて何か作業をしているようです。{私達も早く用事を済まして出かける準備を整えましょう。}"):
        assert need in a
    for need in ("作業をみる背中は私の顔も、向こうの顔もまるで関係なし、ここからは遠くて見えないけれど望遠鏡で何やら探している様子。", "{一緒にお買い物についていきましょうか?}{それとも、ここでお店の会計に関する準備を進めておきましょうか?}", "{望遠鏡の方々}は見たいものと。お買い物を用意する為のお店を用意いたしましょう。そうすれば私達の姿が、しっかりと遠くからでも確認することができるでしょう"):
        assert need in b


def test_exactly_one_picture_an_original_drawn_in_code_and_no_external_link():
    with zipfile.ZipFile(PPTX) as z:
        names = z.namelist()
        media = [n for n in names if n.startswith("ppt/media/")]
        xml = "".join(z.read(n).decode("utf-8", "ignore") for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
        png = z.read(media[0])
    assert len(media) == 1 and media[0].endswith(".png") and xml.count("<p:pic>") == 1 and "r:link" not in xml
    assert png == (NS / "play/shop_window_art.png").read_bytes() and "http://" not in re.sub(r"http://schemas\.[^\"]+|http://www\.w3\.org[^\"]*", "", xml)
    svg = (NS / "play/shop_window_art.svg").read_text(encoding="utf-8")
    assert "<image" not in svg and "href" not in svg and "<text" not in svg                                            # drawn from shapes only: no embedded picture, no words
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(png[16:20], "big") == 1400 and int.from_bytes(png[20:24], "big") == 900


def test_the_cast_is_fictional_name_cards_are_empty_labels_and_no_real_group_or_pressure_word():
    allt = " ".join(t + " " + n for t, n in slides())
    assert "呼び名の札" in allt and "見た目・台詞・能力" in allt and "すべて創作" in allt and "SUPERGENESIS-xlv" in allt and "トム＝サイエンス教授の友人たち" in allt and "紅" in allt
    for bad in ("サイエントロジー", "ジョジョの奇妙な冒険", "空条", "IBM", "@", "今すぐ購入", "期間限定", "お急ぎください", "治る", "診断"):
        assert bad not in allt
    assert "漫画作品" in allt and "実在の団体" in allt


def test_the_paper_has_the_appendix_and_names_the_deck():
    assert "## 補遺A  望遠鏡の背中(§6 の詩的な設問)" in PAPER and "`play/shop_interior_deck.pptx`" in PAPER and "`play/shop_window_art.png`" in PAPER and "**0**" in PAPER and "呼び名の札" in PAPER and "実在の団体を指す語は、外した" in PAPER


def test_the_deck_and_the_picture_are_in_the_manifest_and_their_hashes_match():
    import hashlib
    import json
    m = json.loads((NS / "play/sonnet_browser_manifest.json").read_text(encoding="utf-8"))
    for path in ("play/shop_interior_deck.pptx", "play/shop_window_art.png", "play/shop_window_art.svg"):
        a = [x for x in m["artifacts"] if x["path"] == path]
        assert len(a) == 1 and a[0]["sha256"] == hashlib.sha256((NS / path).read_bytes()).hexdigest()


def test_the_svg_is_deterministic():
    import importlib.util
    sp = importlib.util.spec_from_file_location("shop_window_art", NS / "deck/shop_window_art.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    assert m.svg() == (NS / "play/shop_window_art.svg").read_text(encoding="utf-8") == m.svg()
