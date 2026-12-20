"""Map search, spin orbit and net search layers of the Sonnet browser (all local, no network)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
D = REPO / "desktop" / "sonnet"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="node not installed")

UNIT = r"""
const M = require(process.argv[2]), N = require(process.argv[3]); const o = {}; const t = (f) => { try { f(); return null; } catch (e) { return e.message; } };
const T = M.find("東京駅")[0], A = M.find("名古屋駅")[0];
o.d = M.dist(T, A); o.dSym = M.dist(A, T) - o.d; o.dZero = M.dist(T, T); o.brg = M.bearing(T, A);
o.ends = [M.greatCircle(T, A, 8)[0], M.greatCircle(T, A, 8)[8]];
o.equator = M.dist({ lat: 0, lng: 0 }, { lat: 0, lng: 90 }); o.pole = M.dist({ lat: 90, lng: 0 }, { lat: -90, lng: 0 });
const gc = M.greatCircle(T, A, 64); o.gcEven = gc.map((p, i) => i ? M.dist(gc[i - 1], p) : 0).slice(1); o.mercRound = M.unmerc(M.merc(T));
o.parse = ["東京駅から愛知県上空の様な検索", "tokyo to nagoya", "名古屋", "大阪駅→京都駅"].map(q => M.parse(q));
o.parseBad = ["", "a\nb", "x".repeat(201), 5].map(q => t(() => M.parse(q)));
o.find = [M.find("愛知")[0].id, M.find("ＮＡＧＯＹＡ")[0].id, M.find("zzz").length, M.find("").length, M.find("名古")[0].id];
const s = M.search("東京駅から愛知県上空"); o.kind = s.kind; const r = s.route;
o.km = r.km; o.gap = r.gapKm; o.over = r.overhead; o.alt = [r.alt[0], r.alt[32], r.alt[64], r.maxAltM]; o.n = r.gc.length;
o.concRange = [r.concMin, r.concMax]; o.mass = r.massKg; o.massCheck = M.massKg(r.conc.map(() => 10), 100);
o.same = M.search("東京駅から東京駅").kind; o.missing = M.search("東京駅からどこか").missing; o.flat = M.search("tokyo to nagoya").route.maxAltM;
o.repeat = JSON.stringify(M.search("東京駅から愛知県上空").route.conc) === JSON.stringify(r.conc); o.other = JSON.stringify(M.search("東京駅から愛知県").route.conc) === JSON.stringify(r.conc);
o.badRoute = [t(() => M.route({ lat: 100, lng: 0 }, T)), t(() => M.route(T, A, { n: 4 })), t(() => M.route(T, A, { altM: 30000 }))];
o.svg = [M.planSvg(r).includes("polyline"), M.spinSvg(r).includes("spinDots"), M.orbitPoints(r, 0).length === 65];
o.pts0 = M.orbitPoints(r, 0)[1].y; o.pts1 = M.orbitPoints(r, 1.0)[1].y;
const pages = [["sonnet://carnav/map", "カーナビ地図", "carnav-map"], ["sonnet://keys/", "署名の鍵", "sigma2-keys"]];
o.rt = [N.route("東京駅から愛知県上空", pages).layer, N.route("地図", pages).layer, N.route("鍵", pages).result.map(h => h.id), N.route("zzzz", pages).layer, N.route("", pages).error, N.route("x".repeat(300), pages).error];
o.ls = ["https://example.com", "example.com/a", "sonnet://home/", "東京駅から愛知県", "two words", "localhost", "", "mailto:a@b.c"].map(x => N.looksLikeSearch(x));
o.layers = N.layerStatus().map(l => l.id + ":" + l.status);
console.log(JSON.stringify(o));
"""


def _node(tmp_path, js, *args):
    f = tmp_path / "t.js"
    f.write_text(js, encoding="utf-8")
    return subprocess.run([NODE, str(f), *args], capture_output=True, text=True, timeout=120)


def test_geometry_search_orbit_and_layers(tmp_path):
    r = _node(tmp_path, UNIT, str(D / "mapsearch.js"), str(D / "netsearch.js"))
    assert r.returncode == 0, r.stderr[-600:]
    o = json.loads(r.stdout)
    assert 260 < o["d"] < 275 and abs(o["dSym"]) < 1e-9 and o["dZero"] == 0 and 255 < o["brg"] < 262           # Tokyo Station to Nagoya Station, about 267 km, heading west-south-west
    assert o["ends"][0]["lat"] == pytest.approx(35.6812, abs=1e-6) and o["ends"][1]["lng"] == pytest.approx(136.8815, abs=1e-6)
    assert o["equator"] == pytest.approx(10007.54, abs=0.5) and o["pole"] == pytest.approx(20015.09, abs=1)         # a quarter and a half of the meridian
    assert max(o["gcEven"]) - min(o["gcEven"]) < 1e-6 and o["mercRound"]["lat"] == pytest.approx(35.6812, abs=1e-9)   # great-circle points are evenly spaced
    assert o["parse"][0] == {"from": "東京駅", "to": "愛知県", "overhead": True} and o["parse"][1] == {"from": "tokyo", "to": "nagoya", "overhead": False}
    assert o["parse"][2] == {"place": "名古屋", "overhead": False} and o["parse"][3]["from"] == "大阪駅" and all(o["parseBad"])
    assert o["find"] == ["aichi", "nagoya", 0, 0, "nagoya"]
    assert o["kind"] == "route" and 255 < o["km"] < 275 and 0.2 < o["gap"] < 3 and o["over"] is True and o["n"] == 65       # a flat straight line and the sphere differ by about a kilometre
    assert o["alt"] == [0, 10000, pytest.approx(0, abs=1e-6), 10000] and o["flat"] == 0
    assert 3 <= o["concRange"][0] < o["concRange"][1] <= 45 and o["massCheck"] == pytest.approx(1000) and 1000 < o["mass"] < 12000      # 10 ug/m3 over 100 km of a 1 km2 tube = 1000 kg
    assert o["same"] == "unresolved" and o["missing"] == ["どこか"] and o["repeat"] is True and o["other"] is False       # same query, same synthetic curve
    assert all(o["badRoute"]) and all(o["svg"]) and o["pts0"] != o["pts1"]
    assert o["rt"] == ["map", "pages", ["sigma2-keys"], None, "query must be 1..200 characters", "query must be 1..200 characters"]
    assert o["ls"] == [False, False, False, True, True, True, False, False]
    assert o["layers"] == ["map:on", "pages:on", "shopping:reserved", "sports_travel:reserved", "mente:off", "chartui:off"]


PAGE_JS = r"""
const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const errs = [], outside = [];
  const p = await b.newPage({viewport: {width: 1280, height: 900}}); p.on('pageerror', e => errs.push(e.message));
  await p.route(/^https?:\/\//, r => { const u = r.request().url(); if (!/fonts\.(googleapis|gstatic)\.com/.test(u)) outside.push(u); r.abort(); });
  await p.goto('file://' + process.argv[2], {waitUntil: 'domcontentloaded'});
  const r = {};
  await p.click('#pageList [data-go="sonnet://carnav/map"]');
  await p.fill('#msQ', '東京駅から愛知県上空'); await p.click('#msForm button');
  r.summary = await p.textContent('#msOut'); r.plan = await p.$$eval('#planSvg polyline', x => x.length); r.spin = await p.$$eval('#spinSvg circle', x => x.length);
  const a = await p.getAttribute('#spinLine', 'points'); await p.waitForTimeout(400); r.spinMoves = a !== await p.getAttribute('#spinLine', 'points');
  await p.fill('#msQ', 'ありえない場所から愛知県'); await p.click('#msForm button'); r.unresolved = await p.textContent('#msOut');
  await p.fill('#addr', '東京駅から愛知県上空'); await p.press('#addr', 'Enter');
  r.crumb = await p.textContent('#crumb'); r.nsOut = await p.textContent('#nsOut'); r.layers = await p.textContent('#nsLayers');
  await p.click('#nsOpenMap'); await p.waitForTimeout(100); r.crumb2 = await p.textContent('#crumb'); r.mapAuto = (await p.textContent('#msOut')).includes('大圏距離');
  await p.click('#pageList [data-go="sonnet://search/"]'); await p.fill('#nsQ', '鍵'); await p.click('#nsForm button'); r.pages = await p.textContent('#nsOut');
  await p.fill('#nsQ', 'zzzz'); await p.click('#nsForm button'); r.none = await p.textContent('#nsOut');
  await p.fill('#addr', 'sonnet://home/'); await p.press('#addr', 'Enter'); r.crumbHome = await p.textContent('#crumb');
  r.outside = outside; r.errs = errs; console.log(JSON.stringify(r)); await b.close();
})().catch(e => { console.error(e.message); process.exit(3); });
"""


def test_browser_pages_route_and_draw_without_outside_requests(tmp_path):
    r = _node(tmp_path, PAGE_JS, str(D / "index.html"))
    if "Cannot find module" in r.stderr:
        pytest.skip("playwright not available")
    assert r.returncode == 0, r.stderr[-600:]
    o = json.loads(r.stdout)
    assert o["errs"] == [] and o["outside"] == []
    assert "東京駅" in o["summary"] and "愛知県" in o["summary"] and "大圏距離" in o["summary"] and "合成" in o["summary"] and o["plan"] == 4 and o["spin"] == 65 and o["spinMoves"] is True
    assert "見つかりません" in o["unresolved"]
    assert o["crumb"] == "検索" and "地図の検索装置" in o["nsOut"] and "ChartUI 検索装置" in o["layers"] and "停止" in o["layers"] and "予約済み" in o["layers"]
    assert o["crumb2"] == "カーナビ地図" and o["mapAuto"] is True
    assert "署名の鍵" in o["pages"] and "見つかりません" in o["none"] and o["crumbHome"] == "ホーム"
