import importlib.util
import math
import pathlib
import xml.etree.ElementTree as ET
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pf", NS / "purr_fairy.py")
pf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pf)
RATE = 2000


def tone(freqs, amps, seconds=1.0):
    n = int(RATE * seconds)
    return [sum(a * math.sin(2 * math.pi * f * i / RATE) for f, a in zip(freqs, amps)) for i in range(n)]


def test_the_screen_fits_a_portrait_phone_with_safe_margins():
    assert (pf.W, pf.H) == (390, 844) and pf.fits()
    for name, (x, y, w, h) in pf.layout().items():
        assert x >= 16 and y >= 47 and x + w <= 390 - 16 and y + h <= 844 - 34, name


@pytest.mark.parametrize("state", list(pf.STATES))
def test_every_state_renders_inside_its_boxes(state):
    svg = pf.render_svg(state)
    root = ET.fromstring(svg.encode())
    ns = {"s": "http://www.w3.org/2000/svg"}
    assert root.get("viewBox") == "0 0 390 844" and root.get("data-state") == state
    r = pf.layout()
    st = pf.STATES[state]
    rows = pf.lines_of(st["line"])
    assert 1 <= len(rows) <= 2 and all(len(x) <= pf.LINE_MAX_CHARS for x in rows)
    bw = r["bubble"][2] - 36
    assert all(pf.text_width(x, 20) <= bw for x in rows)                                                        # the line fits its bubble
    assert pf.text_width("Purr fairy · DEMO", 18) <= r["title"][2]
    assert pf.text_width(st["label"], 17) <= r["state"][2] - 28 and pf.text_width(st["expression"], 12) <= r["state"][2] - 28 and pf.text_width(st["gesture"], 12) <= r["state"][2] - 28
    assert pf.text_width("DEMO · not a diagnosis · see a vet if unsure", 11) <= r["note"][2]
    for t in root.findall(".//s:text", ns):
        x, y = float(t.get("x")), float(t.get("y"))
        assert 16 <= x < 374 and 47 <= y <= 844 - 34
    for c in root.findall(".//s:circle", ns) + root.findall(".//s:ellipse", ns):
        cx = float(c.get("cx"))
        assert 0 < cx < 390


def test_character_lines_are_short_and_say_nothing_about_diagnosis_or_anything_sexual():
    for st in pf.STATES.values():
        assert len(st["line"]) <= 2 * pf.LINE_MAX_CHARS
    assert "獣医" in pf.STATES["unwell_watch"]["line"]
    text = " ".join(" ".join(v.values()) for v in pf.STATES.values())
    for bad in ("発情", "性", "セクシ", "sexy", "lust", "mating"):
        assert bad not in text
    assert "NOT as anything sexual" in " ".join(pf.__doc__.split()) or "NOT as anything sexual" in pf.__doc__


def test_svg_is_plain_vector_without_script_or_external_references():
    for st in pf.STATES:
        svg = pf.render_svg(st)
        for bad in ("<script", "href=", "<image", "<foreignObject", "url(", "javascript:", " on"):
            if bad == " on":
                import re
                assert not re.search(r"\son[a-z]+=", svg)
            else:
                assert bad not in svg, bad
        assert "DEMO" in svg and "#2E6BE6" in svg                          # gemBlue is the fairy colour


def test_the_committed_examples_are_current():
    for st in pf.STATES:
        assert (NS / "purr_fairy_examples" / ("purr_fairy_%s.svg" % st)).read_text(encoding="utf-8") == pf.render_svg(st)


def test_demo_audio_rules():
    assert pf.classify(tone([30, 40], [1.0, 0.6]), RATE) == "calm"
    assert pf.classify(tone([30, 400], [1.0, 0.8]), RATE) == "asking"
    assert pf.classify(tone([30, 300], [1.0, 0.3]), RATE) == "unclear"
    assert pf.classify([0.0] * RATE, RATE) == "unclear"                          # silence
    assert pf.classify(tone([400], [1.0]), RATE) == "unclear"                    # no low purr at all: not a purr
    with pytest.raises(ValueError):
        pf.classify([0.1] * 100, RATE)
    with pytest.raises(ValueError):
        pf.classify([0.1] * 4000, 1000)


def test_suggestion_table_is_complete_and_unwell_needs_the_persons_tap():
    for a in ("calm", "asking", "unclear"):
        for c in pf.CONTEXTS:
            assert pf.suggest(a, c) in pf.STATES
    assert {pf.suggest(a, c) for a in ("calm", "asking", "unclear") for c in ("none", "before_meal", "after_play")} - {"unwell_watch"} == {"content", "solicit_food", "attention", "play"}
    assert all(pf.suggest(a, "seems_off") == "unwell_watch" for a in ("calm", "asking", "unclear"))
    assert all(pf.suggest(a, c) != "unwell_watch" for a in ("calm", "asking", "unclear") for c in ("none", "before_meal", "after_play"))      # the app never raises that by itself
    with pytest.raises(ValueError):
        pf.suggest("loud", "none")


def test_module_states_its_limits_and_is_offline():
    doc = " ".join(pf.__doc__.split())
    for needed in ("cannot reveal a cat's feelings with certainty", "PROVISIONAL", "never diagnose", "nothing is uploaded"):
        assert needed in doc
    src = (NS / "purr_fairy.py").read_text()
    for bad in ("import socket", "import urllib", "import requests", "subprocess", "environ"):
        assert bad not in src
