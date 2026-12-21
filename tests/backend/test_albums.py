"""Remix albums by genre, the thumbnail that the player supplies, and the lettering hotspot that opens a search (only when parked)."""

import json
import shutil
import struct
import subprocess
import zlib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
D = REPO / "desktop" / "sonnet"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="node not installed")

UNIT = r"""
const A = require(process.argv[2]), R = require(process.argv[3]); const o = {}; const t = (f) => { try { f(); return null; } catch (e) { return e.message; } };
o.n = A.GENRES.length; o.ids = new Set(A.GENRES.map(g => g.id)).size; o.albums = new Set(A.GENRES.map(g => g.album)).size;
o.names = ["idm", "edm", "post-classical", "minimal-techno", "psytrance", "ballet", "rnb"].map(i => A.BY_ID[i].album);
o.ranges = A.GENRES.every(g => g.preset.length === 8 && g.preset.every(v => Number.isInteger(v) && v >= 0 && v <= 1000));
o.bpm = A.GENRES.every(g => g.bpm >= 70 && g.bpm <= 150 && R.bpmOf(g.preset) === g.bpm);
o.coeff = [A.tempoCoeff(70), A.tempoCoeff(150), A.tempoCoeff(128), t(() => A.tempoCoeff(69)), t(() => A.tempoCoeff(151)), t(() => A.tempoCoeff(100.5))];
o.sound = A.GENRES.every(g => R.compose(1, 0, g.preset).length > 0);                          // every preset makes a valid bar
o.s1 = A.search("edm").albums.map(g => g.id); o.s2 = A.search("ミニマル").albums.map(g => g.id); o.s3 = A.search("夜会巻き"); o.s4 = A.search("french twist").hair.map(h => h.id);
o.s5 = A.search("EDM remix").albums.length; o.s6 = A.search("zzz"); o.s7 = A.search("ボブ").wig !== null; o.s8 = A.search("ballet").hair.length;
o.bad = [t(() => A.search("")), t(() => A.search("x".repeat(81))), t(() => A.search("a\nb")), t(() => A.search(5))];
o.next = [A.next("edm").id, A.next(A.GENRES[A.GENRES.length - 1].id).id, t(() => A.next("nope"))];
console.log(JSON.stringify(o));
"""


def _node(tmp_path, js, *args):
    f = tmp_path / "t.js"
    f.write_text(js, encoding="utf-8")
    return subprocess.run([NODE, str(f), *args], capture_output=True, text=True, timeout=120)


def test_genres_presets_and_offline_search(tmp_path):
    r = _node(tmp_path, UNIT, str(D / "albums.js"), str(D / "remixaudio.js"))
    assert r.returncode == 0, r.stderr[-700:]
    o = json.loads(r.stdout)
    assert o["n"] >= 24 and o["ids"] == o["albums"] == o["n"]
    assert o["names"] == ["Sonnet-browser_IDM_remix", "Sonnet-browser_EDM_remix", "Sonnet-browser_Post-Classical_remix", "Sonnet-browser_Minimal-Techno_remix",
                          "Sonnet-browser_Psychedelic-Trance_remix", "Sonnet-browser_Ballet-Music_remix", "Sonnet-browser_RnB_remix"]
    assert o["ranges"] and o["bpm"] and o["sound"] and o["coeff"][:3] == [0, 1000, 725] and all(o["coeff"][3:])
    assert o["s1"] == ["edm"] and o["s2"] == ["minimal-techno", "minimalism"] and o["s3"]["albums"] == [] and [h["id"] for h in o["s3"]["hair"]] == ["yokai-maki"]
    assert o["s3"]["wig"]["connected"] is False and "未接続" in o["s3"]["wig"]["note"] and o["s4"] == ["yokai-maki"] and o["s5"] == 1 and o["s6"] == {"albums": [], "hair": [], "wig": None}
    assert o["s7"] is True and o["s8"] == 0 and all(o["bad"])
    assert o["next"][0] == "post-classical" and o["next"][1] == "idm" and o["next"][2]            # in list order, wrapping at the end


def _png(path, w=8, h=8):
    raw = b"".join(b"\x00" + bytes([200, 30, 30]) * w for _ in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


PAGE_JS = r"""
const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const errs = [], outside = [];
  const p = await b.newPage({viewport: {width: 1280, height: 1100}}); p.on('pageerror', e => errs.push(e.message));
  await p.route(/^https?:\/\//, r => { const u = r.request().url(); if (!/fonts\.(googleapis|gstatic)\.com/.test(u)) outside.push(u); r.abort(); });
  await p.goto('file://' + process.argv[2], {waitUntil: 'domcontentloaded'});
  const r = {}; const val = () => p.$$eval('#rxPad [data-cell]', c => c.map(x => Number(x.value)));
  await p.click('#pageList [data-go="sonnet://remix/"]'); await p.waitForSelector('#rxHot');
  r.genreButtons = await p.$$eval('#rxAlbums [data-genre]', b => b.length); r.disabled0 = await p.$$eval('#rxAlbums [data-genre]', b => b.every(x => x.disabled));
  await p.setInputFiles('#rxThumbFile', process.argv[3]); await p.waitForTimeout(300);
  r.thumb = await p.$eval('#rxThumb', x => ({ shown: !x.hidden, w: x.naturalWidth, blob: x.src.startsWith('blob:') })); r.noneHidden = await p.$eval('#rxThumbNone', x => x.hidden);
  await p.setInputFiles('#rxThumbFile', { name: 'x.txt', mimeType: 'text/plain', buffer: Buffer.from('hello') }); r.notImage = await p.textContent('#rxState'); r.thumbKept = await p.$eval('#rxThumb', x => x.src.startsWith('blob:'));
  r.hot = await p.$eval('#rxHot', x => ({ label: x.getAttribute('aria-label'), pos: [x.style.left, x.style.top, x.style.width, x.style.height] }));
  await p.click('#rxHot'); r.lockedMsg = await p.textContent('#rxState'); r.hidden0 = await p.$eval('#rxSearch', x => x.hidden);
  await p.fill('#rxSpeed', '0'); await p.selectOption('#rxGear', 'P');
  await p.waitForFunction(() => !document.getElementById('rxConfirm').disabled, null, {timeout: 9000}); await p.click('#rxConfirm'); await p.waitForTimeout(700);
  r.enabled = await p.$$eval('#rxAlbums [data-genre]', b => b.every(x => !x.disabled));
  await p.click('#rxHot'); r.hidden1 = await p.$eval('#rxSearch', x => x.hidden); r.focus = await p.evaluate(() => document.activeElement.id);
  await p.fill('#rxSq', 'edm'); await p.press('#rxSq', 'Enter'); r.edm = await p.textContent('#rxSOut');
  await p.click('#rxSOut [data-pick="edm"]'); r.now = await p.textContent('#rxNow'); r.padEdm = await val(); r.fpEdm = await p.textContent('#rxFp');
  await p.click('#rxNext'); r.next = await p.textContent('#rxNow');
  await p.fill('#rxSq', '夜会巻き'); await p.press('#rxSq', 'Enter'); r.hair = await p.textContent('#rxSOut');
  await p.fill('#rxSq', '<img src=x onerror=alert(1)>'); await p.press('#rxSq', 'Enter'); r.xss = await p.$$eval('#rxSOut img', x => x.length); r.none = await p.textContent('#rxSOut');
  await p.click('#rxAlbums [data-genre="ballet"]'); r.ballet = await val(); r.nowBallet = await p.textContent('#rxNow');
  await p.fill('#rxSpeed', '8'); await p.dispatchEvent('#rxSpeed', 'change'); await p.waitForTimeout(900);
  r.movingForm = await p.$eval('#rxSearch', x => x.hidden); r.movingDisabled = await p.$$eval('#rxAlbums [data-genre]', b => b.every(x => x.disabled)); r.keepsPreset = await val();
  await p.click('#rxHot'); r.lockedAgain = await p.textContent('#rxState'); r.formStillHidden = await p.$eval('#rxSearch', x => x.hidden);
  r.outside = outside; r.errs = errs; console.log(JSON.stringify(r)); await b.close();
})().catch(e => { console.error(e.message); process.exit(3); });
"""


def test_album_page_thumbnail_hotspot_and_genre_presets(tmp_path):
    png = tmp_path / "thumb.png"
    _png(png)
    r = _node(tmp_path, PAGE_JS, str(D / "index.html"), str(png))
    if "Cannot find module" in r.stderr:
        pytest.skip("playwright not available")
    assert r.returncode == 0, r.stderr[-800:]
    o = json.loads(r.stdout)
    assert o["errs"] == [] and o["outside"] == []
    assert o["genreButtons"] >= 24 and o["disabled0"] is True
    assert o["thumb"] == {"shown": True, "w": 8, "blob": True} and o["noneHidden"] is True and o["thumbKept"] is True and "NG" in o["notImage"]       # a picture the player picks stays in memory; a text file is refused
    assert o["hot"]["label"] == "サムネイルの文字：検索を開く" and o["hot"]["pos"] == ["56.5%", "63.7%", "37%", "15.1%"]
    assert "ロック中" in o["lockedMsg"] and o["hidden0"] is True                                                                                 # not parked: the search stays shut
    assert o["enabled"] is True and o["hidden1"] is False and o["focus"] == "rxSq"
    import sys
    sys.path.insert(0, str(REPO))
    from cure_oracle.qpu_lego import layout as L
    spec = L.uniform("remix-pad", 1, 64, 8)
    assert "Sonnet-browser_EDM_remix" in o["edm"] and "Sonnet-browser_EDM_remix" in o["now"] and "128 BPM" in o["now"]
    assert o["padEdm"] == [800, 650, 725, 0, 100, 850, 200, 800] and o["fpEdm"] == L.mente_commit(spec, [v / 1000 for v in o["padEdm"]])          # 128 BPM is cell value 725 on the tempo scale
    assert "Sonnet-browser_" in o["next"] and "EDM" not in o["next"]
    assert "夜会巻き" in o["hair"] and "未接続" in o["hair"] and o["xss"] == 0 and "見つかりません" in o["none"]
    assert o["ballet"] == [500, 550, 325, 0, 600, 500, 400, 250] and "Ballet-Music" in o["nowBallet"]
    assert o["movingForm"] is True and o["movingDisabled"] is True and o["keepsPreset"] == o["ballet"] and "ロック中" in o["lockedAgain"] and o["formStillHidden"] is True


def test_no_third_party_brand_name_in_public_files():
    brand = ["vi" + "dal", "sas" + "soon"]
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=REPO, capture_output=True, text=True).stdout.split()
    hits = []
    for f in files:
        if f.endswith((".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2", ".pdf")):
            continue
        try:
            t = (REPO / f).read_text(encoding="utf-8").lower()
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        if any(b in t for b in brand):
            hits.append(f)
    assert hits == []
    assert subprocess.run(["git", "check-ignore", "-q", "desktop/sonnet/local/album_thumb.jpg"], cwd=REPO).returncode == 0       # a picture placed there is never committed
