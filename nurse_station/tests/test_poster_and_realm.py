import importlib.util
import json
import math
import pathlib
import re
import xml.etree.ElementTree as ET

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


pi, pp = _load("deck/poster_inspection.py"), _load("deck/ideal_realm_poster.py")
INS = json.loads((NS / "play/poster_inspection.json").read_text(encoding="utf-8"))
INS_MD = (NS / "docs/poster_inspection.md").read_text(encoding="utf-8")
PJ = json.loads((NS / "play/ideal_realm_poster.json").read_text(encoding="utf-8"))
SVG = (NS / "play/ideal_realm_poster.svg").read_text(encoding="utf-8")
NOTES = (NS / "docs/ideal_realm_notes.md").read_text(encoding="utf-8")
S = json.loads((NS / "deck/tarot_back_silhouette.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
BRANDS = ("Mintvell", "SUNCALL", "Monroe", "モンロー", "Florence", "Travelers", "Ask anything", "Medici", "storyteller", "Renewal")


def test_committed_files_are_what_the_builders_produce():
    assert INS == pi.build() and INS_MD == pi.markdown(INS) and PJ == pp.build() and SVG == pp.svg()


# ---------- the inspection ----------
def test_six_images_are_inspected_with_the_decisions_the_rules_require():
    im = {i["no"]: i for i in INS["images"]}
    assert sorted(im) == [1, 2, 3, 4, 5, 6] and INS["summary"]["stored"] == 0
    assert im[1]["decision"] == "use" and im[1]["owner_own_design"] is True and im[1]["third_party"] is False
    for n in (2, 3, 4, 5, 6):
        assert im[n]["decision"].startswith("do not") or im[n]["decision"] == "do not use", n
    assert im[3]["sexualised"].startswith("likely") and im[4]["sexualised"] is True and INS["summary"]["sexualised_not_embedded"] == [3, 4]
    assert im[5]["third_party"] is True and "no affiliation" in " ".join(im[5]["findings"]) and im[6]["third_party"] is True
    assert "inverting its colours does not change that" in " ".join(im[2]["findings"]) and "would read as if the owner had that permission" in " ".join(im[2]["findings"])
    assert INS["summary"]["used"] == [1] and set(INS["summary"]["not_used"]) == {2, 3, 4, 5, 6}
    for n in im:
        assert im[n]["findings"] and im[n]["reuse"] and im[n]["decision_ja"]


def test_the_orange_in_the_first_picture_is_the_inversion_of_a_palette_blue():
    blue = "#007dd0"
    inv = "#%02x%02x%02x" % tuple(255 - int(blue[i:i + 2], 16) for i in (1, 3, 5))
    assert inv == "#ff822f" and blue in S["palette36"] and "#007dd0 becomes #ff822f" in json.dumps(INS)


def test_the_japanese_record_is_complete_and_keeps_the_lines():
    assert INS_MD.count("## ") == 7 and "画像は保存も複製もしていない" in INS_MD
    for need in ("性的に強調した画像は、埋め込みも、再利用もしない", "他の会社のロゴ、ブランド名、商品名、商標の表示は使わない", "他の人の写真は、色を変えても、他の人のもの", "6 枚のどれも、保存しない"):
        assert need in INS_MD
    assert not [p for p in (NS / "play").glob("*") if re.search(r"13[2-7]", p.name)] and not list((NS / "play").glob("*mintvell*")) and not list((NS / "play").glob("*suncall*"))


# ---------- the poster ----------
def test_the_poster_is_well_formed_original_and_reproducible():
    root = ET.fromstring(SVG)
    assert root.attrib["viewBox"] == "0 0 1200 1600" and PJ["ratio"] == "3:4" and 1200 / 1600 == pytest.approx(3 / 4)
    assert len([e for e in root.iter() if e.tag.endswith("image")]) == 0 and "<image" not in SVG and "data:" not in SVG
    assert set(re.findall(r'href="([^"]*)"', SVG)) == {"#nef"} and "http" not in SVG.replace("http://www.w3.org/2000/svg", "")
    assert SVG.count('<use href="#nef"') == 5 and 'fill-rule="evenodd"' in SVG and S["path"] in SVG
    assert pp.svg() == pp.svg()                                                                               # seeded: the same file every time
    for w in BRANDS:
        assert w not in SVG and w not in json.dumps(PJ, ensure_ascii=False)


def test_the_poster_uses_the_owners_palette_and_the_five_layers():
    text = "".join(root_text for root_text in ET.fromstring(SVG).itertext())
    for e, k, pi_ in pp.LAYERS:
        assert e in text and k in text and S["palette36"][pi_] in SVG
    assert [l["english"] for l in PJ["layers"]] == ["FLOWER", "HAIR", "SNAKE", "TREE", "ERA"] and [l["colour"] for l in PJ["layers"]] == [S["palette36"][i] for _, _, i in pp.LAYERS]
    assert len({l["colour"] for l in PJ["layers"]}) == 5
    for need in ("SonnetBrowser", "AIたちの 理想郷", "BMIと MRの 未来(想像)", "MR", "いまの アプリは 脳を 読みません", "医療・法律・お金の 助言では ありません"):
        assert need in text or need in SVG


def test_every_box_is_inside_the_canvas_and_none_overlaps():
    boxes = pp.layout()
    assert set(boxes) == {"FLOWER", "HAIR", "SNAKE", "TREE", "ERA", "MR"}
    for n, (x, y, w, h) in boxes.items():
        assert x >= pp.MARGIN and y >= pp.MARGIN and x + w <= pp.W - pp.MARGIN and y + h <= pp.H - pp.MARGIN, n
    names = list(boxes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ax, ay, aw, ah = boxes[a]
            bx, by, bw, bh = boxes[b]
            gap_x = max(bx - (ax + aw), ax - (bx + bw))
            gap_y = max(by - (ay + ah), ay - (by + bh))
            assert max(gap_x, gap_y) >= 8, (a, b)                                                           # at least 8 px between any two
    assert max(abs(f["tilt_degrees"]) for f in PJ["frames"]) <= 3                                          # hand-stacked, not tumbling
    # even after the small tilt the frames stay inside the margins
    for f in PJ["frames"]:
        cx, cy = f["x"] + f["w"] / 2, f["y"] + f["h"] / 2
        a = math.radians(abs(f["tilt_degrees"]))
        hw, hh = (f["w"] * math.cos(a) + f["h"] * math.sin(a)) / 2, (f["w"] * math.sin(a) + f["h"] * math.cos(a)) / 2
        assert cx - hw >= pp.MARGIN and cx + hw <= pp.W - pp.MARGIN and cy - hh >= pp.MARGIN and cy + hh <= pp.H - pp.MARGIN


def test_text_is_large_enough_and_inside_the_canvas():
    root = ET.fromstring(SVG)
    ns = "{http://www.w3.org/2000/svg}"
    for t in root.iter(ns + "text"):
        assert float(t.attrib["font-size"]) >= 24 or t.attrib.get("text-anchor") == "middle" or "tspan" in "".join(x.tag for x in t), ET.tostring(t)[:80]
        x, y = float(t.attrib["x"]), float(t.attrib["y"])
        assert 0 <= x <= pp.W and 0 < y <= pp.H
    notice = [t for t in root.iter(ns + "text") if "いまの アプリは" in "".join(t.itertext())]
    assert len(notice) == 1 and len("".join(notice[0].itertext())) * 24 <= pp.W - 64 - 40                 # the notice line fits the width at 24 px


def test_the_hand_drawn_wobble_stays_close_to_the_straight_line_and_is_seeded():
    import random
    d = pp.wobble_path([(0, 0), (400, 0)], random.Random(1), amp=2.6, step=46)
    ys = [float(v) for v in re.findall(r",(-?\d+\.\d)", d)]
    assert max(abs(y) for y in ys) <= 2.6 + 1e-6 and len(ys) > 8
    assert d == pp.wobble_path([(0, 0), (400, 0)], random.Random(1), amp=2.6, step=46) and d != pp.wobble_path([(0, 0), (400, 0)], random.Random(2), amp=2.6, step=46)
    assert d.startswith("M") and " Q" in d


def test_poster_record_says_it_is_fiction_and_borrows_only_an_idea():
    assert "imagined future" in PJ["note"] and "nothing reads anyone's brain today" in PJ["note"] and "No person is drawn" in PJ["note"]
    assert "a general way of drawing" in PJ["borrowed_idea_only"] and "any company's logo, brand or product name" in PJ["not_used"] and "any person or fairy figure" in PJ["not_used"] and "the caption about a famous person's estate" in PJ["not_used"]
    assert "the record-disc emblem and the handwritten wordmark (redrawn)" in PJ["owner_material"]


# ---------- the notes of the meeting ----------
def test_the_notes_keep_the_five_rules_and_say_the_app_reads_no_brain():
    assert re.findall(r"^## (\d)\.", NOTES, re.M) == ["1", "2", "3", "4", "5"]
    for need in ("AI は署名しない", "休む自由", "読まれない自由", "想像の未来の装置", "同意", "医療の効果を言わない", "借りるのは、着想だけ", "妖精は、**鍵を持たない**", "性的に強調しない", "部屋の役割は**案**で、あなたが決める"):
        assert need in NOTES
    assert "**いまのアプリは、脳を読みません**" in NOTES
    assert len(re.findall(r"^\| (FLOWER|HAIR|SNAKE|TREE|ERA)", NOTES, re.M)) == 5 and NOTES.count("\n1. ") >= 2
    for w in BRANDS:
        assert w not in NOTES


def test_paper_records_the_inspection_the_poster_and_the_notes():
    for need in ("poster_inspection", "ideal_realm_poster", "ideal_realm_notes", "構図の着想だけ", "理想郷", "反転"):
        assert need in PAPER
