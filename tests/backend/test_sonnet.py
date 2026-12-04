"""W1: Sonnet-Score (Python) and the Sonnet browser (JS mirror, ticket pre-check)."""

import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from ppc_sdk import inputs
from ppc_sdk import passlogin as P
from ppc_sdk import sonnetscore as S

REPO = Path(__file__).resolve().parents[2]
PAGE = REPO / "desktop" / "sonnet" / "index.html"
URLS = ["sonnet://home/", "sonnet://iqpar/scorecard", "sonnet://poppass/board", "sonnet://league/",
        "https://www.kaggle.com/code/chartui/ple-key-check", "https://example.org/a?q=1#x"]


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("CURE_API_TOKENS", raising=False)
    monkeypatch.delenv(S.SIGMA_ENV, raising=False)


def rand_events(rng):
    ev, t = [], 0.0
    for _ in range(rng.randint(1, 14)):
        t += rng.choice([0.05, 0.2, 0.4, 0.7, 1.3, 2.5, 6, 14, 40])
        k = rng.choices(["visit", "home", "bookmark", "login"], [8, 1, 1, 1])[0]
        if k == "bookmark" and not ev:
            k = "visit"
        e = {"at": round(t, 3), "kind": k}
        if k == "login":
            e["url"] = "https://play.example.test/play?t=SECRET.SIG&src=iqpar"
        elif k == "home":
            e["url"] = "sonnet://home/"
        elif k == "visit":
            e["url"] = rng.choice(URLS)
        ev.append(e)
    return ev, round(t + rng.choice([0.3, 2, 9]), 3)


class TestScore:
    def test_marks_and_values(self):
        ev = [{"at": 0, "url": "sonnet://home/"}, {"at": 0.66, "url": "sonnet://a/"}, {"at": 1, "kind": "bookmark"},
              {"at": 1.33, "url": "sonnet://b/"}, {"at": 1.5, "url": "sonnet://a/"}, {"at": 2, "url": "sonnet://b/"},
              {"at": 4, "url": "sonnet://home/", "kind": "home"}]
        sc = S.build(ev, bpm=90, end_at=20)
        assert [n["value"] for n in sc["notes"]] == ["quarter", "quarter", "sixteenth", "quarter", "whole", "whole"]  # 1 s = 1.5 beats
        assert [n["marks"] for n in sc["notes"]] == [[], ["segno"], ["repeat_start"], ["DS"], ["repeat_end"], ["DC"]]
        assert sc["notes"][-1]["ties"] == 5  # 16 s at 90 bpm = 24 beats = 6 tied wholes
        assert S.render(sc, ascii_only=True) == "q=90 4/4 | q Sq |: s q D.S. o :| | o~~~~~ D.C. ||"

    def test_queries_never_kept(self):
        sc = S.build([{"at": 0, "url": "https://play.example.test/play?t=TICKET.SIG", "kind": "login"}])
        assert "TICKET" not in json.dumps(sc) and sc["notes"][0]["marks"] == ["coda"]

    def test_errors(self):
        with pytest.raises(S.ScoreError):
            S.build([{"at": 0, "kind": "bookmark"}])
        with pytest.raises(S.ScoreError):
            S.build([{"at": 2, "url": "sonnet://a/"}, {"at": 1, "url": "sonnet://b/"}])
        with pytest.raises(S.ScoreError):
            S.build([{"at": 0, "url": "javascript:alert(1)"}])
        with pytest.raises(S.ScoreError):
            S.validate({"format": S.FORMAT, "bpm": 90, "time": "4/4", "notes": [
                {"url": "https://x.test/?a=1", "value": "quarter", "ties": 0, "marks": []}]})

    def test_sigma(self, monkeypatch):
        sc = S.build([{"at": 0, "url": "sonnet://home/"}])
        with pytest.raises(S.ScoreError):
            S.sign(sc)
        monkeypatch.setenv(S.SIGMA_ENV, "k" * 32)
        signed = S.sign(sc)
        assert S.verify(signed, b"k" * 32) and not S.verify(signed, b"j" * 32)
        signed["notes"][0]["value"] = "half"
        assert not S.verify(signed, b"k" * 32)

    def test_random_scores_validate(self):
        for seed in range(50):
            ev, end = rand_events(random.Random(seed))
            S.validate(S.build(ev, 120, end))


BROWSER_JS = r"""
const {chromium} = require('playwright');
(async () => {
  const [page, evs] = [process.argv[2], JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'))];
  const b = await chromium.launch(); const errs = [];
  const p = await b.newPage(); p.on('pageerror', e => errs.push(e.message));
  await p.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
  await p.goto('file://' + page, {waitUntil: 'domcontentloaded'});
  const scores = await p.evaluate(evs => evs.map(([e, end]) => SonnetScore.build(e, 120, end)), evs);
  await p.click('[data-go="sonnet://simulate/"]');
  const agree = await p.textContent('#agree');
  const cases = await p.evaluate(() => SONNET_ENTRY_CASES.map(c => PassCheck.agrees(c, PassCheck.check(c.url, c.at, c.referrer))));
  await p.fill('#addr', 'https://play.example.test/play?t=AAAA.BBBB&src=iqpar'); await p.press('#addr', 'Enter');
  const login = await p.textContent('#page');
  const scoreAfter = await p.evaluate(() => JSON.stringify(window.__lastScore));
  const m = await b.newPage({viewport: {width: 360, height: 740}});
  await m.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
  await m.goto('file://' + page, {waitUntil: 'domcontentloaded'});
  const overflow = await m.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  console.log(JSON.stringify({errs, scores, agree, cases, login, scoreAfter, overflow})); await b.close();
})().catch(e => { console.error(e.message); process.exit(3); });
"""


def test_browser_matches_python(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    data = PAGE.parent / "entry_cases.data.js"
    rows = P.simulate(inputs.load(REPO / "ppc_sdk/data/inputs/sample_input.json"), 1_800_000_000)
    data_before = data.read_text(encoding="utf-8") if data.exists() else None
    evs = [rand_events(random.Random(500 + s)) for s in range(40)]
    (tmp_path / "evs.json").write_text(json.dumps(evs), encoding="utf-8")
    (tmp_path / "b.js").write_text(BROWSER_JS, encoding="utf-8")
    run = subprocess.run([node, str(tmp_path / "b.js"), str(PAGE), str(tmp_path / "evs.json")],
                         capture_output=True, text=True, timeout=120)
    if run.returncode == 3 or "Cannot find module" in run.stderr:
        pytest.skip(f"playwright not available: {run.stderr.strip()[:120]}")
    res = json.loads(run.stdout)
    assert res["errs"] == []
    for (ev, end), js in zip(evs, res["scores"]):
        assert js == S.build(ev, 120, end)
    assert all(res["cases"]) and res["agree"].startswith(f"{len(rows)} / {len(rows)}")
    assert "malformed ticket" in res["login"] or "入場できません" in res["login"]
    assert "AAAA" not in res["scoreAfter"]
    assert res["overflow"] <= 0
    assert data.exists() and data_before is not None
