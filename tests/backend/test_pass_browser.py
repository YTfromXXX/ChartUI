"""The Sonnet browser talks to the real pass API: CORS allowlist and an end-to-end
POST /login → POST /keys from a page on another origin."""

import json
import shutil
import socket
import subprocess
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

pytest.importorskip("cryptography")
from fastapi.testclient import TestClient

from pinkpop import pass_api as A
from pinkpop.service import create_app
from ppc_sdk import passlogin as P
from ppc_sdk import sigma2 as G
from ppc_sdk.inputs import load

REPO = Path(__file__).resolve().parents[2]
SECRET = "c" * 40
LEGAL = "legal winner thank year wave sausage worth useful legal winner thank yellow"


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path):
    monkeypatch.setenv("CURE_API_TOKENS", json.dumps({"a" * 40: "qpu_admin"}))
    monkeypatch.setenv(P.SECRET_ENV, SECRET)
    monkeypatch.setenv("PINKPOP_DATA_ROOT", str(tmp_path))
    monkeypatch.delenv(P.HOSTS_ENV, raising=False)
    monkeypatch.setattr(A, "_state", None)


def test_cors_origins_parsing():
    assert A.cors_origins({"PASS_CORS_ORIGINS": " https://a.test/, http://127.0.0.1:8000 "}) == {"https://a.test", "http://127.0.0.1:8000"}
    for bad in ("*", "http://evil.test", "a.test"):
        with pytest.raises(ValueError):
            A.cors_origins({"PASS_CORS_ORIGINS": bad})


def test_cors_only_for_allowed_origins(monkeypatch):
    monkeypatch.setenv("PASS_CORS_ORIGINS", "https://sonnet.example.test")
    c = TestClient(create_app())
    pre = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    ok = c.options("/api/v1/pass/keys", headers={"Origin": "https://sonnet.example.test", **pre})
    assert ok.status_code == 204 and ok.headers["access-control-allow-origin"] == "https://sonnet.example.test"
    assert "X-Pass-Art" in ok.headers["access-control-expose-headers"] and "DELETE" not in ok.headers["access-control-allow-methods"]
    assert c.options("/api/v1/pass/keys", headers={"Origin": "https://evil.test", **pre}).status_code == 403
    r = c.post("/api/v1/pass/keys", json={}, headers={"Origin": "https://evil.test"})
    assert "access-control-allow-origin" not in r.headers
    r = c.post("/api/v1/pass/keys", json={}, headers={"Origin": "https://sonnet.example.test"})
    assert r.status_code == 422 and r.headers["access-control-allow-origin"] == "https://sonnet.example.test"
    assert "access-control-allow-origin" not in c.get("/api/v1/ppc/items", headers={"Origin": "https://sonnet.example.test"}).headers


def _port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


JS = r"""
const {chromium} = require('playwright');
(async () => {
  const [pageUrl, d] = [process.argv[2], JSON.parse(process.argv[3])];
  const b = await chromium.launch(); const errs = [];
  const p = await b.newPage(); p.on('pageerror', e => errs.push(e.message));
  await p.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
  await p.goto(pageUrl, {waitUntil: 'domcontentloaded'});
  await p.fill('#addr', 'sonnet://keys/'); await p.press('#addr', 'Enter');
  await p.fill('#kMn', d.legal); await p.click('#kRestore');
  await p.waitForFunction(() => document.getElementById('kId').textContent !== 'なし');
  const out = {};
  for (const [name, url] of [['first', d.t1], ['again', d.t2], ['spent', d.t1]]) {
    await p.fill('#addr', url); await p.press('#addr', 'Enter');
    await p.click('#rSend');
    await p.waitForFunction(() => /→|NG/.test((document.querySelector('#rResult .verdict') || {}).textContent || ''));
    out[name] = { verdict: await p.textContent('#rResult .verdict'),
                  art: await p.$eval('#rResult', e => (e.querySelector('svg') || {getAttribute: () => null}).getAttribute('aria-label')) };
  }
  await p.fill('#addr', d.t3); await p.press('#addr', 'Enter');
  await p.fill('#rBase', 'https://evil.test'); await p.click('#rSend');
  await p.waitForFunction(() => /NG/.test((document.querySelector('#rResult .verdict') || {}).textContent || ''));
  out.foreign = await p.textContent('#rResult');
  out.errs = errs;
  console.log(JSON.stringify(out)); await b.close();
})().catch(e => { console.error(e.message); process.exit(3); });
"""


def test_browser_registers_over_http(monkeypatch, tmp_path):
    node = shutil.which("node")
    uvicorn = pytest.importorskip("uvicorn")
    if not node:
        pytest.skip("node not installed")
    web, api = _port(), _port()
    monkeypatch.setenv("PASS_CORS_ORIGINS", f"http://127.0.0.1:{web}")
    server = uvicorn.Server(uvicorn.Config(create_app(), host="127.0.0.1", port=api, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    static = ThreadingHTTPServer(("127.0.0.1", web), partial(SimpleHTTPRequestHandler, directory=str(REPO / "desktop" / "sonnet")))
    static.RequestHandlerClass.log_message = lambda *a: None
    threading.Thread(target=static.serve_forever, daemon=True).start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        doc = load(str(REPO / "ppc_sdk" / "data" / "inputs" / "sample_input.json"))
        now = int(time.time())
        mk = lambda: P.entry_url(P.issue(doc, "poppass", SECRET.encode(), now)[0]["ticket"], "poppass").replace(
            "https://play.example.test", f"http://127.0.0.1:{api}")
        d = {"legal": LEGAL, "t1": mk(), "t2": mk(), "t3": mk()}
        (tmp_path / "t.js").write_text(JS, encoding="utf-8")
        run = subprocess.run([node, str(tmp_path / "t.js"), f"http://127.0.0.1:{web}/index.html", json.dumps(d)],
                             capture_output=True, text=True, timeout=120)
        if "Cannot find module" in run.stderr:
            pytest.skip("playwright not available")
        assert run.returncode == 0, run.stderr[-800:]
        r = json.loads(run.stdout)
    finally:
        server.should_exit = True
        static.shutdown()
    assert r["errs"] == []
    assert "POST /keys → 201" in r["first"]["verdict"] and r["first"]["art"].startswith("201 ")
    assert "POST /keys → 200" in r["again"]["verdict"] and r["again"]["art"].startswith("200 ")
    assert "入場 → 403" in r["spent"]["verdict"] and r["spent"]["art"] is None
    assert "ゲームのホストではありません" in r["foreign"]
    kid = G.key_from_mnemonic(LEGAL).id
    reg = json.loads((tmp_path / "pass" / "keys.json").read_text())
    assert [e["key_id"] for e in reg["seats"].values()] == [kid]
