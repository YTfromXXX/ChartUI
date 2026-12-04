"""W2: IQ Par onboarding, the notebook item and the .sntab format (Python + browser mirror)."""

import copy
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from ppc_sdk import cli
from ppc_sdk import notebook_item as N
from ppc_sdk import onboarding as O
from ppc_sdk import sonnetscore as S
from ppc_sdk import sonnettab as T
from ppc_sdk.inputs import to_raw, validate

REPO = Path(__file__).resolve().parents[2]
PAGE = REPO / "desktop" / "sonnet" / "index.html"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("CURE_API_TOKENS", raising=False)
    monkeypatch.delenv(S.SIGMA_ENV, raising=False)


def rand_log(rng):
    pool = [{"action": "nav", "url": "sonnet://iqpar/scorecard"}, {"action": "nav", "url": "sonnet://league/"},
            {"action": "nav", "url": "sonnet://iqpar/scorecard?x=1"}, {"action": "bookmark"}, {"action": "home"},
            {"action": "login", "ok": True}, {"action": "login", "ok": False}, {"action": "comment", "chars": 0},
            {"action": "comment", "chars": 12}, {"action": "export"}]
    return [dict(rng.choice(pool)) for _ in range(rng.randint(0, 40))]


def rand_score(rng):
    notes = []
    for _ in range(rng.randint(0, 30)):
        n = {"marks": rng.sample(list(S.MARKS), rng.randint(0, 2)), "value": rng.choice(list(S.BEATS)),
             "ties": rng.choice([0, 0, 0, 1, 7, 12])}
        if rng.random() < 0.8:
            n["url"] = rng.choice(["sonnet://home/", "sonnet://iqpar/scorecard", "https://www.kaggle.com/code/chartui/x"])
        if rng.random() < 0.3:
            n["tab"] = [rng.randint(1, 6), rng.randint(0, 24)]
        if rng.random() < 0.3:
            n["leg"] = rng.choice(["L1", "L2", "leg_9", "A-3"])
        notes.append(n)
    return {"format": S.FORMAT, "bpm": rng.randint(40, 240), "time": "4/4", "notes": notes,
            "sigma": rng.choice([None, "ab" * 32])}


class TestOnboarding:
    def test_full_round(self):
        log = [{"action": "nav", "url": "sonnet://home/"}, {"action": "nav", "url": "sonnet://iqpar/scorecard"},
               {"action": "bookmark"},
               {"action": "login", "ok": False}, {"action": "nav", "url": "sonnet://league/"}, {"action": "login", "ok": True},
               {"action": "export"}, {"action": "comment", "chars": 8}, {"action": "export"}]
        assert O.play(log) == {"strokes": [2, 1, 3, 3], "current": None, "pending": 0}
        card = O.scorecard(log)
        assert card["iqpar"]["total"] == {"par": 15, "strokes": 9, "diff": -6}
        assert [r["label"] for r in card["iqpar"]["scorecard"]][:2] == ["Birdie", "Eagle"]
        assert validate(to_raw(card)) == card  # an ordinary ppcinput/1 round trip

    def test_partial_and_empty(self):
        assert O.scorecard([{"action": "home"}]) is None
        assert O.play([{"action": "home"}] * 30)["pending"] == 30
        card = O.scorecard([{"action": "home"}] * 30 + [{"action": "nav", "url": "sonnet://iqpar/scorecard"}])
        assert card["iqpar"]["scorecard"][0]["strokes"] == 20  # clipped to the schema's range
        with pytest.raises(ValueError):
            O.play([{"action": "teleport"}])

    def test_cli(self, tmp_path, capsys):
        f = tmp_path / "log.json"
        f.write_text(json.dumps([{"action": "nav", "url": "sonnet://iqpar/scorecard"}]), encoding="utf-8")
        assert cli.main(["onboarding", str(f), "--out", str(tmp_path / "card.json")]) == 0
        assert cli.main(["input", str(tmp_path / "card.json")]) == 0


class TestNotebook:
    def test_sample_replay(self):
        doc = N.sample().to_doc()
        assert N.verify(doc) == 6
        last = list(N.replay(doc))[-1]
        assert last["cash"] == {"driver": -360 - 500 - 300 + 250 - 2400}
        assert last["stock"] == {"driver": {"coffee": 1}} and last["where"] == {"driver": "北"}
        assert sum(last["spend_by_district"].values()) == 360 + 500 + 300 + 2400

    @pytest.mark.parametrize("attack", ["edit", "drop", "swap", "head"])
    def test_chain_detects(self, attack):
        doc = N.sample().to_doc()
        bad = copy.deepcopy(doc)
        if attack == "edit":
            bad["entries"][2]["event"]["district"] = "西"
        elif attack == "drop":
            del bad["entries"][3]
            for i, e in enumerate(bad["entries"]):
                e["seq"] = i
        elif attack == "swap":
            bad["entries"][1], bad["entries"][2] = bad["entries"][2], bad["entries"][1]
            bad["entries"][1]["seq"], bad["entries"][2]["seq"] = 1, 2
        else:
            bad["head"] = "f" * 64
        with pytest.raises(N.NotebookError):
            N.verify(bad)

    def test_record_rules(self):
        nb = N.Notebook()
        for bad in ({"t": 0, "kind": "steal", "actor": "a", "district": "東"},
                    {"t": 0, "kind": "buy", "actor": "a", "district": "東"},
                    {"t": 0, "kind": "move", "actor": "a", "district": "東", "price_jpy": 5},
                    {"t": 0, "kind": "fare", "actor": "a", "district": "中"},
                    {"t": 0, "kind": "fare", "actor": "a", "district": "東", "email": "x"}):
            with pytest.raises(N.NotebookError):
                nb.record(**bad)
        nb.record(t=5, kind="fare", actor="a", district="東", price_jpy=100)
        with pytest.raises(N.NotebookError, match="time order"):
            nb.record(t=4, kind="fare", actor="a", district="東", price_jpy=100)

    def test_csv_and_cli(self, tmp_path, capsys):
        csv_text = N.sample().to_csv()
        assert csv_text.startswith("﻿seq,t,kind") and csv_text.count("\n") == 7
        f = tmp_path / "nb.json"
        assert cli.main(["notebook", "sample", "--out", str(f)]) == 0
        assert cli.main(["notebook", "verify", str(f)]) == 0
        assert cli.main(["notebook", "replay", str(f)]) == 0
        assert len(capsys.readouterr().out.strip().splitlines()) == 8  # 2 'wrote/ok' lines + 6 states


class TestSntab:
    def test_round_trip_random(self):
        for seed in range(200):
            sc = rand_score(random.Random(seed))
            assert T.loads(T.dumps(sc)) == sc

    def test_real_session_is_small(self):
        rng = random.Random(7)
        ev, t = [], 0.0
        for _ in range(60):
            t += rng.choice([0.3, 0.8, 2, 5])
            ev.append({"at": t, "url": rng.choice(["sonnet://home/", "sonnet://iqpar/scorecard",
                                                    "sonnet://poppass/board", "sonnet://league/"])})
        sc = S.build(ev, 90, t + 1)
        assert len(T.dumps(sc)) < 0.35 * len(json.dumps(sc))

    def test_sigma_survives(self, monkeypatch):
        monkeypatch.setenv(S.SIGMA_ENV, "k" * 32)
        sc = S.sign(S.build([{"at": 0, "url": "sonnet://home/"}, {"at": 1, "url": "sonnet://a/"}]))
        back = T.loads(T.dumps(sc))
        assert S.verify(back, b"k" * 32)

    @pytest.mark.parametrize("text", ["", "SNTAB/2 q=90 4/4\n| q |", "SNTAB/1 q=90 3/4\n| q |",
                                      "SNTAB/1 q=90 4/4\n| x |", "SNTAB/1 q=90 4/4\n| q@0 |",
                                      "SNTAB/1 q=90 4/4\n@1 sonnet://a/\n| q@0 |", "SNTAB/1 q=90 4/4\n| q/7.1 |",
                                      "SNTAB/1 q=90 4/4\n| q/1.30 |", "SNTAB/1 q=90 4/4\nhello"])
    def test_rejects(self, text):
        with pytest.raises(S.ScoreError):
            T.loads(text)

    def test_cli(self, tmp_path):
        sc = S.build([{"at": 0, "url": "sonnet://home/"}, {"at": 3, "url": "sonnet://iqpar/scorecard"}], 90, 5)
        j = tmp_path / "s.json"
        j.write_text(json.dumps(sc), encoding="utf-8")
        assert cli.main(["sntab", str(j), "--out", str(tmp_path / "s.sntab")]) == 0
        assert cli.main(["sntab", str(tmp_path / "s.sntab"), "--out", str(tmp_path / "back.json")]) == 0
        assert json.loads((tmp_path / "back.json").read_text(encoding="utf-8")) == sc


BROWSER_JS = r"""
const {chromium} = require('playwright');
(async () => {
  const [page, data] = [process.argv[2], JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'))];
  const b = await chromium.launch(); const errs = [];
  const p = await b.newPage(); p.on('pageerror', e => errs.push(e.message));
  await p.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
  await p.goto('file://' + page, {waitUntil: 'domcontentloaded'});
  const plays = await p.evaluate(logs => logs.map(l => Onboarding.play(l)), data.logs);
  const tabs = await p.evaluate(scores => scores.map(s => SonnetTab.dumps(s)), data.scores);
  // play the onboarding through the UI
  await p.click('[data-go="sonnet://iqpar/scorecard"]');
  await p.click('#bm');
  await p.fill('#addr', data.ticket_url); await p.press('#addr', 'Enter');
  await p.fill('#cmt', 'first note');  // the export click blurs the box → one 'change'
  const dl = p.waitForEvent('download'); await p.click('#exportTab'); const d = await dl;
  const tabFile = require('fs').readFileSync(await d.path(), 'utf8');
  const card = await p.evaluate(() => window.__onboarding);
  const onbText = await p.textContent('#onb');
  await p.click('#home'); await p.click('[data-go="sonnet://kaggle/notebook"]');
  const nbText = await p.textContent('#page');
  console.log(JSON.stringify({errs, plays, tabs, card, onbText, nbText, tabFile})); await b.close();
})().catch(e => { console.error(e.message); process.exit(3); });
"""


def test_browser_mirrors_python(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    import time
    from ppc_sdk import inputs, passlogin
    doc = inputs.load(REPO / "ppc_sdk/data/inputs/sample_input.json")
    ticket = passlogin.issue(doc, "iqpar", b"z" * 32, int(time.time()))[0]["ticket"]
    data = {"logs": [rand_log(random.Random(900 + i)) for i in range(60)],
            "scores": [rand_score(random.Random(300 + i)) for i in range(60)],
            "ticket_url": passlogin.entry_url(ticket, "iqpar")}
    (tmp_path / "d.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "b.js").write_text(BROWSER_JS, encoding="utf-8")
    run = subprocess.run([node, str(tmp_path / "b.js"), str(PAGE), str(tmp_path / "d.json")],
                         capture_output=True, text=True, timeout=120)
    if run.returncode == 3 or "Cannot find module" in run.stderr:
        pytest.skip(f"playwright not available: {run.stderr.strip()[:120]}")
    res = json.loads(run.stdout)
    assert res["errs"] == []
    for log, js in zip(data["logs"], res["plays"]):
        assert js == O.play(log)
    for sc, js in zip(data["scores"], res["tabs"]):
        assert js == T.dumps(sc)
    # UI round: home (nav) → card = 2, bookmark = 1, login = 1, comment + export = 2
    assert [r["strokes"] for r in res["card"]["iqpar"]["scorecard"]] == [2, 1, 1, 2]
    assert validate(res["card"])["iqpar"]["total"]["strokes"] == 6
    assert "完走" in res["onbText"]
    assert "チェーン検証済み" in res["nbText"] and "架空" in res["nbText"]
    back = T.loads(res["tabFile"])  # the downloaded .sntab is valid and holds no ticket
    assert ticket.split(".")[0] not in res["tabFile"]
    assert any(n["marks"] == ["coda"] for n in back["notes"])
