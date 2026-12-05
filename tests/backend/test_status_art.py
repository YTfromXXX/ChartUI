"""Pictures for the POST /keys answers and the weekly maintenance score."""

import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from ppc_sdk import cli
from ppc_sdk import sonnetscore as S
from ppc_sdk import sonnettab as T
from ppc_sdk import status_art as A

REPO = Path(__file__).resolve().parents[2]
PAGE = REPO / "desktop" / "sonnet" / "index.html"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("CURE_API_TOKENS", raising=False)


@pytest.mark.parametrize("code", A.CODES)
def test_svg_is_self_contained_and_monochrome(code):
    text = A.svg(code)
    root = ET.fromstring(text)
    assert root.get("aria-label").startswith(f"{code} ")
    assert "<image" not in text and "http" not in text.replace("http://www.w3.org/2000/svg", "")
    colours = set(re.findall(r'(?:fill|stroke|color)="([^"]+)"', text)) - {"none"}
    assert colours <= {"#111", "#fff"}
    themed = A.svg(code, "currentColor", "var(--paper)")
    assert "#111" not in themed and "#fff" not in themed


def test_maintenance_score_is_a_real_score():
    S.validate(A.MAINTENANCE)
    assert T.loads(T.dumps(A.MAINTENANCE)) == {**A.MAINTENANCE, "sigma": None}
    marks = [m for n in A.MAINTENANCE["notes"] for m in n["marks"]]
    assert marks == ["repeat_start", "segno", "repeat_end", "coda"]
    assert set(A.MAINTENANCE_STEPS) == {n["leg"] for n in A.MAINTENANCE["notes"]}


def test_browser_data_is_generated(tmp_path, capsys):
    text = (REPO / "desktop" / "sonnet" / "status_art.data.js").read_text(encoding="utf-8")
    assert json.loads(text.split("window.SONNET_STATUS_ART = ", 1)[1].rstrip().rstrip(";")) == json.loads(json.dumps(A.data_js()))
    assert cli.main(["status-art", "svg", "--out", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(f"{c}.svg" for c in A.CODES)
    capsys.readouterr()
    assert cli.main(["status-art", "maintenance"]) == 0 and capsys.readouterr().out == T.dumps(A.MAINTENANCE)


JS = r"""
const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const errs = [];
  const p = await b.newPage(); p.on('pageerror', e => errs.push(e.message));
  await p.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
  await p.goto('file://' + process.argv[2], {waitUntil: 'domcontentloaded'});
  await p.fill('#addr', 'sonnet://keys/'); await p.press('#addr', 'Enter');
  const codes = await p.$$eval('.art', f => f.map(x => x.dataset.code + ':' + x.querySelector('svg').getBoundingClientRect().width));
  const pre = await p.textContent('.arts ~ .panel pre');
  console.log(JSON.stringify({errs, codes, pre})); await b.close();
})().catch(e => { console.error(e.message); process.exit(3); });
"""


def test_key_page_shows_gallery(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    (tmp_path / "t.js").write_text(JS, encoding="utf-8")
    run = subprocess.run([node, str(tmp_path / "t.js"), str(PAGE)], capture_output=True, text=True, timeout=120)
    if "Cannot find module" in run.stderr:
        pytest.skip("playwright not available")
    assert run.returncode == 0, run.stderr[-600:]
    r = json.loads(run.stdout)
    assert r["errs"] == []
    assert [c.split(":")[0] for c in r["codes"]] == [str(c) for c in A.CODES]
    assert all(float(c.split(":")[1]) > 200 for c in r["codes"])
    assert r["pre"].strip() == T.dumps(A.MAINTENANCE).strip()
