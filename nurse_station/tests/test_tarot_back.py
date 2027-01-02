import base64
import collections
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


tb = _load("deck/tarot_back.py")
J = json.loads((NS / "play/tarot_back.json").read_text(encoding="utf-8"))
S = json.loads((NS / "deck/tarot_back_silhouette.json").read_text(encoding="utf-8"))
HTML = (NS / "play/tarot_back_gallery.html").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def _tracer():
    """The tracer needs numpy: only its tests are skipped where numpy is missing (the rest of this file needs only the standard library)."""
    np = pytest.importorskip("numpy")
    return np, _load("deck/tarot_back_trace.py")


def _area(loop):
    return 0.5 * sum(loop[i][0] * loop[(i + 1) % len(loop)][1] - loop[(i + 1) % len(loop)][0] * loop[i][1] for i in range(len(loop)))


def test_committed_files_are_what_the_builders_produce():
    assert J == tb.build() and HTML == tb.html()


# ---------- the tracer ----------
def _disc(np, r, n=200, inner=None):
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5)
    g = np.clip(r - d + 0.5, 0, 1)
    if inner:
        g = g * np.clip(d - inner + 0.5, 0, 1)
    return g


def test_the_tracer_measures_areas_within_one_percent_and_nests_holes():
    np, tr = _tracer()
    loops = tr.trace_bitmap(_disc(np, 60), eps=0.3, min_area=3)
    assert len(loops) == 1 and abs(abs(tr.area(loops[0])) - math.pi * 60 ** 2) / (math.pi * 60 ** 2) < 0.01
    ring = tr.trace_bitmap(_disc(np, 60, inner=30), eps=0.3, min_area=3)
    assert len(ring) == 2
    for got, want in zip(sorted(abs(tr.area(x)) for x in ring), (math.pi * 30 ** 2, math.pi * 60 ** 2)):           # the hole and the disc, each within half a percent
        assert abs(got - want) / want < 0.005


def test_the_tracer_handles_edges_saddles_empty_and_full_arrays():
    np, tr = _tracer()
    assert tr.marching_squares(np.zeros((10, 10))) == []
    full = tr.trace_bitmap(np.ones((12, 12)), eps=0.1, min_area=1)                       # touching every edge: the padding closes the loop
    assert len(full) == 1 and abs(abs(tr.area(full[0])) - 144) < 6
    checker = np.array([[1, 0], [0, 1]], dtype=float)                                      # a saddle
    loops = tr.marching_squares(checker)
    assert loops and all(len(l) >= 3 for l in loops)
    two = np.zeros((20, 20)); two[2:6, 2:6] = 1; two[12:18, 12:18] = 1
    sq = tr.trace_bitmap(two, eps=0.05, min_area=1)
    assert len(sq) == 2
    for got, want in zip(sorted(abs(tr.area(l)) for l in sq), (16, 36)):
        assert abs(got - want) / want < 0.05


def test_simplification_keeps_the_shape_and_drops_points():
    np, tr = _tracer()
    loops = tr.marching_squares(_disc(np, 60))
    raw = max(loops, key=lambda l: abs(tr.area(l)))
    simp = tr.simplify(raw, 0.3)
    assert len(simp) < len(raw) / 3 and abs(abs(tr.area(simp)) - abs(tr.area(raw))) / abs(tr.area(raw)) < 0.01
    assert tr.simplify([(0, 0), (1, 0), (1, 1)], 1.0) == [(0, 0), (1, 0), (1, 1)]
    assert tr.path_d([[(0.0, 0.0), (10.0, 0.0), (10.0, 5.0)]]) == "M0.0,0.0 10.0,0.0 10.0,5.0Z"


# ---------- the adopted silhouette and palette ----------
def _loops(d):
    out = []
    for part in d.split("M")[1:]:
        pts = [tuple(float(v) for v in p.split(",")) for p in part.rstrip("Z").split()]
        out.append(pts)
    return out


def test_the_adopted_outline_is_six_loops_with_a_plausible_area_and_stored_without_pictures():
    loops = _loops(S["path"])
    assert len(loops) == S["loops"] == 6 and sum(len(l) for l in loops) == S["points"] == 232 and S["size"] == [243, 320]
    big = max(abs(_area(l)) for l in loops)
    assert 0.25 * 243 * 320 < big < 0.36 * 243 * 320                                       # the cut-out fraction of the tile was 0.319
    assert all(0 <= x <= 243 and 0 <= y <= 320 for l in loops for x, y in l)
    assert all(re.fullmatch(r"[0-9a-f]{64}", h) for h in S["source_sha256"].values()) and "bw_sheet" in S["source_sha256"]
    assert not [p for p in NS.rglob("*") if re.search(r"nefert", p.name, re.I)] and not list((NS / "play").glob("*tile*"))   # none of the owner's tile pictures is in the repository


def test_the_palette_has_36_colours_in_sheet_order():
    pal = S["palette36"]
    assert len(pal) == 36 and all(re.fullmatch(r"#[0-9a-f]{6}", c) for c in pal) and pal == J["palette36"]
    assert pal[:6] == ["#926db5", "#dfb0d7", "#84ffed", "#60da38", "#007dd0", "#de6dca"]   # purple, light pink, aqua, green, blue, pink (the first row of the colour sheet)
    assert len(set(pal)) >= 34 and "row-major" in S["palette_order"]


# ---------- the designs ----------
def test_every_design_is_rotation_symmetric_and_the_check_really_detects_asymmetry():
    ds = tb.designs()
    assert len(ds) == 39 + 3 + 17 == 59 and list(ds)[:3] == ["mono", "pattern-mono", "pattern-pop"] and all(tb.is_rotation_symmetric(v) for v in ds.values())
    assert [k for k in ds if k.startswith("light-") and "pop-" not in k] == ["light-mono", "light-pattern-mono", "light-pattern-pop"] and len([k for k in ds if k.startswith("light-pop-")]) == 17
    assert J["rotation_symmetric"] == {k: True for k in ds} and "a reversed card cannot be recognised" in J["why_symmetric"]
    mono = tb.design_mono()
    bad = [dict(p) for p in mono]
    i = next(i for i, p in enumerate(bad) if p["t"] == "sil")
    bad[i]["cx"] += 5                                                                       # a small shift breaks the symmetry
    assert not tb.is_rotation_symmetric(bad)
    upright_only = [p if p["t"] != "sil" else dict(p, rot=0) for p in mono]                 # two upright copies (no rotated one)
    assert not tb.is_rotation_symmetric(upright_only)
    one = [p for p in mono if p["t"] != "sil"] + [tb.sil(350, 325, 430, 0, tb.PAPER)]        # a single silhouette is not symmetric
    assert not tb.is_rotation_symmetric(one)


def test_turning_twice_is_the_identity_and_everything_lies_inside_the_card():
    for name, prims in tb.designs().items():
        for p in prims:
            assert tb.canon(tb.turned(tb.turned(p))) == tb.canon(p), name
            if p["t"] == "rect":
                assert 0 <= p["x"] and p["x"] + p["w"] <= tb.W and 0 <= p["y"] and p["y"] + p["h"] <= tb.H
            if p["t"] == "sil":
                w = p["h"] * tb.SIL_W / tb.SIL_H
                assert p["cx"] - w / 2 >= 0 and p["cx"] + w / 2 <= tb.W and p["cy"] - p["h"] / 2 >= 0 and p["cy"] + p["h"] / 2 <= tb.H


def _wcag(a, b):
    """WCAG 2.x contrast ratio, written again here (independent of deck/tarot_back.py)."""
    def L(h):
        ch = []
        for i in (1, 3, 5):
            v = int(h[i:i + 2], 16) / 255
            ch.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
    hi, lo = max(L(a), L(b)), min(L(a), L(b))
    return (hi + 0.05) / (lo + 0.05)


def test_the_light_family_offers_only_colours_that_read_on_paper():
    lt = J["light"]
    assert _wcag("#000000", "#ffffff") == pytest.approx(21.0) and _wcag("#ffffff", "#ffffff") == pytest.approx(1.0)                          # the formula itself
    assert lt["background"] == "#f5f1e8" and lt["min_contrast"] == 3.0 and lt["ink_contrast_on_background"] == round(_wcag(lt["ink"], lt["background"]), 1) == 17.5
    ok = [k for k in range(36) if _wcag(S["palette36"][k], lt["background"]) >= 3.0]
    assert ok == lt["pop_allowed"] == tb.LIGHT_POP_OK and len(ok) == 17 and lt["pop_excluded"] == [k for k in range(36) if k not in ok]
    for k in range(36):
        assert lt["pop_contrast"][str(k)] == round(_wcag(S["palette36"][k], lt["background"]), 2)
        assert (k in ok) == (lt["pop_contrast"][str(k)] >= 3.0)
    assert all(("light-pop-%d" % k in tb.designs()) == (k in ok) for k in range(36))                                                         # a pale colour has no light version at all
    assert all(_wcag(S["palette36"][k], lt["tile"]) >= 3.0 for k in lt["pattern_colours"]) and len(set(lt["pattern_colours"])) == 6
    pale = [k for k in range(36) if k not in ok]
    assert {1, 2, 16, 19, 29} <= set(pale) and {0, 4, 6, 7} <= set(ok)                                                                       # the palest are out; purple, blue, pink-magenta, dark teal are in


def test_the_light_designs_use_paper_ink_and_the_same_mirrored_layout():
    lm = tb.design_light_mono()
    assert lm[0]["fill"] == "#f5f1e8" and [p["fill"] for p in lm if p["t"] == "sil"] == ["#0b0b0b", "#0b0b0b"] and [p["rot"] for p in lm if p["t"] == "sil"] == [0, 180]
    dm = tb.design_mono()
    place = lambda prims: [(p["cx"], p["cy"], p["h"], p["rot"]) for p in prims if p["t"] == "sil"]
    assert place(lm) == place(dm)                                                                                                            # the silhouettes sit where they sit on the dark card
    lp = tb.design_light_pattern(True)
    tiles = [p for p in lp if p["t"] == "rect" and p["w"] == 178]
    assert len(tiles) == 12 and all(t["fill"] == "#ffffff" and t["stroke"] == "#0b0b0b" for t in tiles)
    sils = [p for p in lp if p["t"] == "sil"]
    assert [p["rot"] for p in sils] == [0] * 6 + [180] * 6 and all(sils[i]["fill"] == sils[11 - i]["fill"] for i in range(12))                # mirrored pairs share a colour
    assert {p["fill"] for p in sils} == {S["palette36"][k] for k in tb.LIGHT_PATTERN_COLOURS}


def test_the_pattern_pairs_mirror_through_the_centre_and_share_a_colour():
    sils = [p for p in tb.design_pattern(True) if p["t"] == "sil"]
    assert len(sils) == 12 and [p["rot"] for p in sils] == [0] * 6 + [180] * 6
    for i, p in enumerate(sils):
        q = sils[11 - i]
        assert (q["cx"], q["cy"]) == (tb.W - p["cx"], tb.H - p["cy"]) and q["rot"] == (p["rot"] + 180) % 360 and q["fill"] == p["fill"]


def test_svg_is_well_formed_and_uses_the_outline():
    for name in tb.designs():
        root = ET.fromstring(tb.standalone_svg(name))
        uses = [e for e in root.iter() if e.tag.endswith("use")]
        assert len(uses) == (12 if "pattern" in name else 2), name
    assert tb.W / tb.H == pytest.approx(7 / 12)


# ---------- the three-card draw ----------
def test_the_draw_is_a_fair_deterministic_permutation():
    for s in range(1, 300):
        o = tb.shuffle22(s)
        assert sorted(o) == list(range(22)) and len(set(tb.spread(s))) == 3 and tb.spread(s) == o[:3]
    assert tb.spread(1) == tb.spread(1) and tb.spread(1) != tb.spread(2)
    first = collections.Counter(tb.spread(s)[0] for s in range(1, 4401))
    exp = 4400 / 22
    assert len(first) == 22 and sum((c - exp) ** 2 / exp for c in first.values()) < 32.7                   # chi-square, 21 degrees of freedom, 95%
    assert len(set(tuple(tb.spread(s)[:2]) for s in range(1, 4401))) == 22 * 21                              # every ordered pair of first two cards appears
    assert J["draw"]["examples"] == {"1": tb.spread(1), "2": tb.spread(2), "3": tb.spread(3)}
    assert len(tb.ARCANA) == 22 and tb.ARCANA[0] == "愚者" and tb.ARCANA[21] == "世界" and len(set(tb.ARCANA)) == 22


# ---------- the page ----------
def test_page_csp_and_code_hygiene():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    h = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert "default-src 'none'" in csp and "style-src '%s'" % h(css) in csp and "script-src '%s'" % h(js) in csp and "connect-src" not in csp
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "setTimeout", "setInterval", "localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "WebSocket", "navigator.", "location", "Math.random", "Date("):
        assert bad not in js, bad
    assert " style=" not in HTML and "<img" not in HTML and "<link" not in HTML and "https://" not in HTML and "http://" not in HTML.replace("http://www.w3.org/2000/svg", "")
    assert json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', HTML, re.S).group(1)) == J
    assert HTML.count('<symbol id="back-') == 59 and '<symbol id="nef"' in HTML and len(HTML) < 200_000
    assert "医療・法律・お金の助言ではありません" in HTML and "いそがなくて いいよ" in HTML and "みらいを いいあてる ものでは ありません" in HTML


def test_page_in_a_real_browser_and_its_draw_equals_the_python_draw():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_tarot_back.js"), str(NS / "play/tarot_back_gallery.html")], env=env, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["errs"] == [] and o["externalRequests"] == [] and o["styleAttrs"] == 0 and o["symbols"] == 59 and o["hasNef"] is True
    assert o["uses"] == [["#back-mono"] * 3, ["#back-pop-0"] * 3, ["#back-pattern-mono"] * 3, ["#back-pattern-pop"] * 3, ["#back-mono"] * 3] and o["swatches"] == 36 and o["afterSwatch"] == ["#back-pop-5"] * 3
    want = [["%d %s" % (n, tb.ARCANA[n]) for n in tb.spread(s)] for s in (1, 2, 3)]
    assert o["spreads"] == want                                                                           # the page draws exactly what Python draws
    assert o["light"] == [["#back-light-pop-0"] * 3, ["#back-light-pop-4"] * 3, ["#back-light-pattern-mono"] * 3, ["#back-light-pattern-pop"] * 3, ["#back-light-mono"] * 3, ["#back-mono"] * 3] and o["lightSwatches"] == 17   # only the colours that read on paper are offered
    assert o["unflipped"] == "うら(おして ひらく)" and o["afterAgain"] == "うら(おして ひらく)" and "やすんでいるよ" in o["rest"]


def test_provenance_and_rules_are_stated():
    p = J["provenance"]
    assert "the traced outline and the palette only" in p["stored_in_repository"] and "cannot be checked from here" in p["rights"] and "removed on request" in p["rights"] and "adopt the card-back design into the source code" in p["owner_design"]
    assert J["draw"]["names_only"] is True and J["draw"]["no_timer"] is True and any("no predictions, no advice" in r for r in J["rules"]) and "not medical, legal or financial advice" in J["note"]


def test_paper_records_the_card_back_design():
    for need in ("tarot_back", "カード裏面", "型抜き", "180 度", "逆位置", "カイ二乗", "コントラスト比 3 : 1", "17 色", "明るい版"):
        assert need in PAPER


def test_every_silhouette_use_has_its_own_size_so_the_page_draws_it_at_the_right_scale():
    html = (NS / "play/tarot_back_gallery.html").read_text(encoding="utf-8")
    uses = re.findall(r'<use href="#nef"[^>]*>', html)
    assert len(uses) > 100 and all('width="%d" height="%d"' % (tb.SIL_W, tb.SIL_H) in u for u in uses)          # without them a <symbol> is stretched to the whole card (found by looking at the page)
