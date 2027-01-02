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
        text += " " + " ".join(c.text for sh in sl.shapes if getattr(sh, "has_table", False) and sh.has_table for row in sh.table.rows for c in row.cells)
        notes = sl.notes_slide.notes_text_frame.text if sl.has_notes_slide else ""
        out.append((text, notes))
    return out


def test_thirteen_slides_each_with_notes_and_nothing_empty():
    s = slides()
    assert len(s) == 13 and all(t.strip() for t, _ in s) and all(n.strip() for _, n in s)
    assert "補遺A" in s[0][0] and "店内" in s[1][0] and "紅のプロフィール" in s[2][0] and "紅の物語" in s[3][0] and "0" in s[5][0] and "窓の外の丘" in s[6][0] and "ダークマター" in s[7][0] and "店内の一場面(1)" in s[8][0] and "店内の一場面(2)" in s[9][0] and "MR 空間" in s[10][0] and "記号の手引き" in s[11][0] and "休んでもかまいません" in s[12][0]


def test_the_scene_carries_the_owners_wording_verbatim():
    s = slides()
    a, b = s[8][0], s[9][0]
    for need in ("今日の鏡は、少し曇っていますね。{お買い物の予定でも済ましてしまおうかしら。}", "{一緒にお買い物を仕入れる作業を手伝いましょうか?}。", "望遠鏡の人は、背中を向いて何か作業をしているようです。{私達も早く用事を済まして出かける準備を整えましょう。}"):
        assert need in a
    for need in ("作業をみる背中は私の顔も、向こうの顔もまるで関係なし、ここからは遠くて見えないけれど望遠鏡で何やら探している様子。", "{一緒にお買い物についていきましょうか?}{それとも、ここでお店の会計に関する準備を進めておきましょうか?}", "{望遠鏡の方々}は見たいものと。お買い物を用意する為のお店を用意いたしましょう。そうすれば私達の姿が、しっかりと遠くからでも確認することができるでしょう"):
        assert need in b


def test_exactly_two_pictures_both_originals_drawn_in_code_and_no_external_link():
    with zipfile.ZipFile(PPTX) as z:
        names = z.namelist()
        media = [n for n in names if n.startswith("ppt/media/")]
        xml = "".join(z.read(n).decode("utf-8", "ignore") for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
        blobs = sorted(z.read(n) for n in media)
    assert len(media) == 2 and all(n.endswith(".png") for n in media) and xml.count("<p:pic>") == 2 and "r:link" not in xml
    assert blobs == sorted([(NS / "play/shop_window_art.png").read_bytes(), (NS / "play/gemred_portrait.png").read_bytes()]) and "http://" not in re.sub(r"http://schemas\.[^\"]+|http://www\.w3\.org[^\"]*", "", xml)
    for name, size in (("shop_window_art", (1400, 900)), ("gemred_portrait", (900, 1100))):
        svg = (NS / ("play/%s.svg" % name)).read_text(encoding="utf-8")
        png = (NS / ("play/%s.png" % name)).read_bytes()
        assert "<image" not in svg and "href" not in svg and "<text" not in svg                                        # drawn from shapes only: no embedded picture, no words
        assert png[:8] == b"\x89PNG\r\n\x1a\n" and (int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")) == size
    assert sorted(q.name for q in (NS / "play").glob("*.png")) == ["gemred_portrait.png", "shop_window_art.png"] and not list((NS / "play").glob("*.jpg")) and not list((NS / "play").glob("*.webp"))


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
    for path in ("play/shop_interior_deck.pptx", "play/shop_window_art.png", "play/shop_window_art.svg", "play/gemred_portrait.png", "play/gemred_portrait.svg"):
        a = [x for x in m["artifacts"] if x["path"] == path]
        assert len(a) == 1 and a[0]["sha256"] == hashlib.sha256((NS / path).read_bytes()).hexdigest()


@pytest.mark.parametrize("name", ["shop_window_art", "gemred_portrait"])
def test_the_svg_is_deterministic(name):
    import importlib.util
    sp = importlib.util.spec_from_file_location(name, NS / ("deck/%s.py" % name))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    assert m.svg() == (NS / ("play/%s.svg" % name)).read_text(encoding="utf-8") == m.svg()


def test_gemreds_profile_is_read_in_words_from_non_sexual_features_and_the_portrait_is_covered_bust_only():
    s = slides()
    prof, story = s[2][0], s[3][0]
    for need in ("黒と赤の二色", "後ろに黒いお団子", "左は灰色、右は青", "小さなピンクの蝶結びの印", "紅玉のような赤", "紺に金の唐草", "代替テキスト"):
        assert need in prof
    for need in ("大人の妖精", "形は、ことばで決めるのよ", "嫉妬に名前はつけるが、行動にはしない", "曇った鏡", "見えない誰かの背中"):
        assert need in story
    svg = (NS / "play/gemred_portrait.svg").read_text(encoding="utf-8")
    assert svg.count("<circle") < 40 and 'viewBox="0 0 900 1100"' in svg                                               # a bust: the drawing stops at the covered shoulders
    assert "入れ墨" not in prof + story and "タトゥー" not in prof + story and "性的" not in prof + story
    assert "肩から上" in PAPER and "体や肌の露出はありません" in " ".join(n for _, n in s)


def test_the_equals_slide_and_the_symbol_guide_match_the_release_plan():
    import json
    plan = json.loads((NS / "play/ios_release_plan.json").read_text(encoding="utf-8"))
    s = slides()
    assert "2 列 × 5 体" in s[10][0] and "0.30 m" in s[10][0] and "実機では、試していません" in s[10][0] and plan["mr_equals"]["rows"] == 2 and plan["mr_equals"]["per_row"] == 5
    for g in plan["symbol_glossary"]:
        assert g["plain"].split("。")[0].replace("＝", "=") in s[11][0].replace("＝", "=") or g["symbol"] in s[11][0]
    assert len(plan["symbol_glossary"]) == 10 and "親族や人物の関係を表す記号ではありません" in s[11][1]
