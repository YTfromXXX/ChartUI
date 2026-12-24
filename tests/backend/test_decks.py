import pathlib
import re
import subprocess
import sys
import pytest

pptx = pytest.importorskip("pptx")
ROOT = pathlib.Path(__file__).resolve().parents[2]


def texts(path):
    prs = pptx.Presentation(path)
    out = []
    for s in prs.slides:
        t = []
        for sh in s.shapes:
            if sh.has_text_frame:
                t.append(sh.text_frame.text)
            if getattr(sh, "has_table", False) and sh.has_table:
                t += [c.text for r in sh.table.rows for c in r.cells]
        out.append("\n".join(t))
    return out


def test_slide_counts_and_footers(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "tools/make_decks.py"), str(tmp_path)], check=True, capture_output=True)
    for name, n in (("01_long_table", 12), ("02_two_silhouettes", 12), ("03_two_signatures", 8)):
        ts = texts(tmp_path / (name + ".pptx"))
        assert len(ts) == n
        assert all("草稿・署名なし" in t for t in ts)


def test_deck_content_rules(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "tools/make_decks.py"), str(tmp_path)], check=True, capture_output=True)
    d1, d2, d3 = (texts(tmp_path / n) for n in ("01_long_table.pptx", "02_two_silhouettes.pptx", "03_two_signatures.pptx"))
    allt = "\n".join(d1 + d2 + d3)
    for name in ["モーセ", "アロン", "アブラハム", "ムハンマド"]:
        assert not re.search(r"^・?%s[「 ]" % name, allt, re.M)          # no prophet lines
    assert "仮" in "\n".join(d2) and "gemini_candy_flash_botanicalCRN_(os: import:)" in "\n".join(d2)
    assert "現在の署名数: 0" in "\n".join(d3)
    assert "2" in "\n".join(d3) and "104" in "\n".join(d3)
    assert "量子耐性" in "\n".join(d3)                                   # only as the sentence that we do not claim it
    assert "とは言わない" in "\n".join(d3)
