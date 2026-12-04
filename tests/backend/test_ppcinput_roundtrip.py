"""Round trips for ppcinput/1: input -> devices -> outputs -> input.

Seeded random documents (no extra dependency) go through every path and must
come back the same:

    validate . to_raw . validate            == validate
    Roulette (discards in any order)        == validate          (device aside)
    CLI: input --json / iqpar --card / qpu-pass --seat
    outputs: internal QPU JSON -> input keeps game values;
             public QPU CSV  -> input == ad_view (game values gone)
    live check with every seat operational  only flips status to active
    ticket form (headless browser, when node + playwright exist)

and a sentinel game value never appears in any public output.
"""

from __future__ import annotations

import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from ppc_sdk import inputs, outputs
from ppc_sdk.cli import main as cli_main
from ppc_sdk.inputdevice import Discard, Roulette
from ppc_sdk.livecheck import reconcile

REPO = Path(__file__).resolve().parents[2]
PUBLISHED = inputs.published_backends()
BACKENDS = sorted(PUBLISHED)
TASKS = ["屋根デッキの断面選定", "湿地バッファ", "幹線の電圧降下", "冷却塔LCC", "梁貫通 <b>&\"'", "基礎　杭"]
SEEDS = range(40)
SENTINEL = 4242  # a game qubit count no backend publishes


@pytest.fixture(autouse=True)
def _tokens(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", "test-token")


def rand_doc(rng: random.Random, full: bool = False, status: str | None = None) -> dict:
    """A valid raw document. ``full``: the four-table shape the roulette, the
    CLI prompts and the ticket form produce (holes 1-4 in field order, seats A-D)."""
    doc: dict = {"schema": "ppcinput/1", "source": {"device": rng.choice(inputs.DEVICES)}}
    if full or rng.random() < 0.8:
        if full:
            holes = [(i + 1, f) for i, f in enumerate(inputs.FIELDS)]
        else:
            nums = rng.sample(range(1, 19), rng.randint(1, 6))
            holes = [(n, rng.choice(inputs.FIELDS)) for n in nums]
        doc["iqpar"] = {"scorecard": [{"hole": n, "field": f, "task_ja": rng.choice(TASKS),
                                       "par": rng.randint(3, 6), "strokes": rng.randint(1, 12)}
                                      for n, f in holes]}
        if rng.random() < 0.5:
            doc["iqpar"]["pattern"] = rng.choice(inputs.pattern_ids())
    if full or "iqpar" not in doc or rng.random() < 0.8:
        n = 4 if full else rng.randint(1, len(BACKENDS))
        letters = list("ABCD") if full else sorted(rng.sample(inputs.SEAT_IDS, n))
        seats = []
        for seat, backend in zip(letters, rng.sample(BACKENDS, n)):
            s = {"seat": seat, "backend": backend, "status": status or rng.choice(inputs.STATUSES)}
            roll = rng.random()
            if roll < 0.3:
                s["game_qubits"] = rng.choice([156, 27, 433, PUBLISHED[backend]["qubits"]])
            if not full and rng.random() < 0.3:
                s["price_jpy"] = rng.choice([0, 800, 1000])
            seats.append(s)
        doc["qpu_pass"] = {"round": rng.randint(1, 3) if not full else 1, "seats": seats}
    return doc


def _same_but_device(a: dict, b: dict) -> bool:
    return {k: v for k, v in a.items() if k != "source"} == {k: v for k, v in b.items() if k != "source"}


@pytest.mark.parametrize("seed", SEEDS)
def test_validate_to_raw_is_identity(seed):
    d = inputs.validate(rand_doc(random.Random(seed)))
    assert inputs.validate(inputs.to_raw(d)) == d


@pytest.mark.parametrize("seed", SEEDS)
def test_roulette_any_order_deals_the_same_document(seed):
    rng = random.Random(seed)
    raw = rand_doc(rng, full=True)
    want = inputs.validate(raw)
    for game, key in (("iqpar", "field"), ("qpu_pass", "seat")):
        r = Roulette.for_game(game)
        rows = raw[game]["scorecard"] if game == "iqpar" else raw[game]["seats"]
        tiles = [(row[key], {k: v for k, v in row.items() if k not in ("hole", "field", "seat")}) for row in rows]
        rng.shuffle(tiles)
        for table, tile in tiles:
            assert r.discard(Discard(table, tile)) == []
        extra = {"pattern": raw[game]["pattern"]} if game == "iqpar" and "pattern" in raw[game] else None
        assert r.deal("form", extra)[game] == want[game]


@pytest.mark.parametrize("seed", range(10))
def test_cli_devices_round_trip(seed, tmp_path, monkeypatch, capsys):
    rng = random.Random(seed)
    status = rng.choice(inputs.STATUSES)
    raw = rand_doc(rng, full=True, status=status)
    want = inputs.validate(raw)
    src = tmp_path / "in.json"
    src.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    assert cli_main(["input", str(src), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == want

    answers = iter(str(v) for h in raw["iqpar"]["scorecard"] for v in (h["task_ja"], h["par"], h["strokes"]))
    monkeypatch.setattr("builtins.input", lambda _p="": next(answers))
    card = tmp_path / "card.json"
    argv = ["iqpar", "--card", "--out", str(card)]
    if "pattern" in raw["iqpar"]:
        argv += ["--pattern", raw["iqpar"]["pattern"]]
    assert cli_main(argv) == 0
    assert inputs.load(card)["iqpar"] == want["iqpar"]

    seats = tmp_path / "seats.json"
    argv = ["qpu-pass", "--status", status, "--out", str(seats)]
    for s in raw["qpu_pass"]["seats"]:
        argv += ["--seat", f"{s['seat']}={s['backend']}" + (f":{s['game_qubits']}" if "game_qubits" in s else "")]
    assert cli_main(argv) == 0
    assert inputs.load(seats)["qpu_pass"] == want["qpu_pass"]
    capsys.readouterr()


@pytest.mark.parametrize("seed", SEEDS)
def test_outputs_back_to_input(seed):
    d = inputs.validate(rand_doc(random.Random(seed)))
    if "qpu_pass" not in d:
        pytest.skip("no seats in this draw")
    internal = inputs.validate(outputs.qpu_rows_to_input(outputs.qpu_rows(d, public=False)))
    assert internal["qpu_pass"]["seats"] == d["qpu_pass"]["seats"]
    public = inputs.validate(outputs.qpu_rows_to_input(outputs.read_csv(outputs.to_csv(outputs.qpu_rows(d)))))
    assert inputs.ad_view(public)["qpu_pass"]["seats"] == inputs.ad_view(d)["qpu_pass"]["seats"]
    assert all(s["game_qubits"] is None for s in public["qpu_pass"]["seats"])


@pytest.mark.parametrize("seed", SEEDS)
def test_scorecard_csv_back_to_rows(seed):
    d = inputs.validate(rand_doc(random.Random(seed)))
    if "iqpar" not in d:
        pytest.skip("no scorecard in this draw")
    rows = outputs.read_csv(outputs.to_csv(outputs.scorecard_rows(d)))
    back = [{**r, **{k: int(r[k]) for k in ("hole", "par", "strokes", "diff")}} for r in rows]
    assert back == outputs.scorecard_rows(d)


@pytest.mark.parametrize("seed", SEEDS)
def test_live_check_all_operational_only_activates(seed):
    raw = rand_doc(random.Random(seed))
    if "qpu_pass" not in raw:
        pytest.skip("no seats in this draw")
    snap = {"format": "qpusnapshot/1", "taken_at": "t", "qpu_backends": [
        {"name": b, "qubits": PUBLISHED[b]["qubits"], "operational": True, "queue": 0} for b in BACKENDS]}
    r = reconcile(raw, snap)
    before, after = inputs.validate(raw), inputs.validate(r["updated"])
    assert all(s["status"] == "active" for s in after["qpu_pass"]["seats"])
    strip = lambda d: [{k: v for k, v in s.items() if k not in ("status", "pass_kind")} for s in d["qpu_pass"]["seats"]]
    assert strip(after) == strip(before) and after.get("iqpar") == before.get("iqpar")
    assert not any(x.get("registry_mismatch") for x in r["seats"])


def test_sentinel_game_value_never_reaches_a_public_output(tmp_path, capsys):
    raw = rand_doc(random.Random(7), full=True)
    for s in raw["qpu_pass"]["seats"]:
        s["game_qubits"] = SENTINEL
    d = inputs.validate(raw)
    public = {
        "ad_view": json.dumps(inputs.ad_view(d)),
        "qpu-json": json.dumps(outputs.qpu_rows(d)),
        "qpu-csv": outputs.to_csv(outputs.qpu_rows(d)),
        "board": outputs.pass_board(d),
        "scorecard-csv": outputs.to_csv(outputs.scorecard_rows(d)),
        "fields-js": outputs.fields_data_js(d),
    }
    for name, text in public.items():
        assert str(SENTINEL) not in text, name
    src = tmp_path / "in.json"
    src.write_text(json.dumps(raw), encoding="utf-8")
    for argv in (["input", str(src), "--ad"], ["output", str(src), "--format", "qpu-csv"],
                 ["output", str(src), "--format", "board"]):
        assert cli_main(argv) == 0
        assert str(SENTINEL) not in capsys.readouterr().out, argv
    assert str(SENTINEL) in json.dumps(outputs.qpu_rows(d, public=False))


FORM_JS = r"""
const {chromium} = require('playwright');
(async () => {
  const [page, docs] = [process.argv[2], JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'))];
  const b = await chromium.launch(); const p = await b.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + page); await p.waitForTimeout(300);
  const outs = [];
  for (const d of docs) {
    await p.click('#clear');
    for (const [i, h] of d.iqpar.scorecard.entries()) {
      await p.fill('#task' + i, h.task_ja); await p.fill('#par' + i, String(h.par)); await p.fill('#st' + i, String(h.strokes));
    }
    for (const [i, s] of d.qpu_pass.seats.entries()) {
      await p.selectOption('#be' + i, s.backend); await p.selectOption('#ss' + i, s.status);
      await p.fill('#gq' + i, s.game_qubits == null ? '' : String(s.game_qubits));
    }
    outs.push(JSON.parse(await p.textContent('#out')));
  }
  console.log(JSON.stringify({errs, outs})); await b.close();
})().catch(e => { console.error(e.message); process.exit(3); });
"""


def test_ticket_form_matches_python(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    docs = []
    for seed in range(6):
        raw = rand_doc(random.Random(100 + seed), full=True)
        raw["iqpar"]["pattern"] = "team4_2h"  # the form's fixed crew pattern
        docs.append(raw)
    (tmp_path / "docs.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "form.js").write_text(FORM_JS, encoding="utf-8")
    run = subprocess.run([node, str(tmp_path / "form.js"), str(REPO / "desktop/ppc/ticket_form.html"),
                          str(tmp_path / "docs.json")], capture_output=True, text=True, timeout=120)
    if run.returncode == 3 or "Cannot find module" in run.stderr:
        pytest.skip(f"playwright not available: {run.stderr.strip()[:120]}")
    res = json.loads(run.stdout)
    assert res["errs"] == []
    for raw, out in zip(docs, res["outs"]):
        assert out["source"] == {"device": "form"}
        assert _same_but_device(inputs.validate(out), inputs.validate(raw))
