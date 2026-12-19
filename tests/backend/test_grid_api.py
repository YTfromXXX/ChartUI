"""HTTP API for signed grid-node updates (/api/v1/grid/*) and the persistent nonce ledger."""

import json
from pathlib import Path

import pytest

pytest.importorskip("cryptography")
from fastapi.testclient import TestClient

from cure_oracle.qpu_lego import grid_claim as GC
from pinkpop import grid_api as GA
from pinkpop import pass_api as A
from pinkpop.service import create_app
from ppc_sdk import keyreg as R
from ppc_sdk import passlogin as P
from ppc_sdk import sigma2 as G
from ppc_sdk.inputs import load

REPO = Path(__file__).resolve().parents[2]
SECRET = b"p" * 32
ADMIN, VIEWER = "a" * 40, "v" * 40
NOW = 1_800_000_000


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", json.dumps({ADMIN: "qpu_admin", VIEWER: "viewer"}))
    monkeypatch.delenv(P.SECRET_ENV, raising=False)
    monkeypatch.delenv(P.HOSTS_ENV, raising=False)
    monkeypatch.setattr(A, "_state", None)
    monkeypatch.setattr(GA, "_state", None)


def _client(tmp_path, rate=1000):
    pstate = A.PassState(tmp_path, SECRET, clock=lambda: NOW, rate_limit=1000)
    gstate = GA.GridState(tmp_path, rate_limit=rate, clock=lambda: NOW)
    app = create_app()
    app.dependency_overrides[A.get_state] = lambda: pstate
    app.dependency_overrides[GA.get_grid_state] = lambda: gstate
    return TestClient(app), gstate


def _seat(c):
    doc = load(str(REPO / "ppc_sdk" / "data" / "inputs" / "sample_input.json"))
    url = P.entry_url(P.issue(doc, "poppass", SECRET, NOW)[0]["ticket"], "poppass")
    s = c.post("/api/v1/pass/login", json={"url": url}).json()
    k = G.generate()
    assert c.post("/api/v1/pass/keys", json=R.request(s["challenge"], k)).status_code == 201
    return s, k


def _claim(k, label="FRUITY", cell="G_0_4", nonce=None):
    cm, r = GC.commit(label)
    return GC.sign(GC.make("SPIRAL_FAIRY", cell, "S", cm, "ab" * 32, NOW, nonce), k), r


def test_sync_node_and_replay(tmp_path):
    c, _ = _client(tmp_path)
    s, k = _seat(c)
    claim, r = _claim(k)
    body = {"round": s["round"], "seat": s["seat"], "claim": claim}
    j = c.post("/api/v1/grid/sync", json=body).json()
    assert j["ok"] and j["key_id"] == k.id and j["commit"] == claim["commit"]
    assert c.post("/api/v1/grid/sync", json=body).json() == {"ok": False, "reason": "nonce already used"}
    n = c.get("/api/v1/grid/node/SPIRAL_FAIRY/G_0_4").json()
    assert n["commit"] == claim["commit"] and "FRUITY" not in json.dumps(n) and "sigma" not in n
    assert c.get("/api/v1/grid/node/SPIRAL_FAIRY/G_7_4").status_code == 404
    assert c.get("/api/v1/grid/nodes").status_code in (401, 403)
    assert c.get("/api/v1/grid/nodes", headers={"Authorization": f"Bearer {VIEWER}"}).status_code == 403
    assert c.get("/api/v1/grid/nodes", headers={"Authorization": f"Bearer {ADMIN}"}).json()["count"] == 1
    text = (tmp_path / "grid" / "nonces.jsonl").read_text()
    assert "FRUITY" not in text and "sigma" not in text and r.hex() not in text


def test_refusals(tmp_path):
    c, st = _client(tmp_path)
    s, k = _seat(c)
    ok = {"round": s["round"], "seat": s["seat"]}
    claim, _ = _claim(k)
    foreign, _ = _claim(G.generate(), nonce="1" * 16)
    assert c.post("/api/v1/grid/sync", json={**ok, "claim": foreign}).json()["ok"] is False
    assert c.post("/api/v1/grid/sync", json={**ok, "claim": dict(claim, cell="G_1_1")}).json()["ok"] is False
    assert c.post("/api/v1/grid/sync", json={**ok, "claim": dict(claim, commit="sha256:" + "0" * 64)}).json()["ok"] is False
    assert c.post("/api/v1/grid/sync", json={"round": 1, "seat": "ZZ", "claim": claim}).status_code == 404
    assert c.post("/api/v1/grid/sync", json={**ok, "seat": "../x", "claim": claim}).status_code == 422
    assert st.ledger.seen == set() and not (tmp_path / "grid" / "nonces.jsonl").exists()


def test_nonces_survive_restart_and_damage_is_refused(tmp_path):
    c, _ = _client(tmp_path)
    s, k = _seat(c)
    claim, _ = _claim(k)
    body = {"round": s["round"], "seat": s["seat"], "claim": claim}
    assert c.post("/api/v1/grid/sync", json=body).json()["ok"]
    c2, st2 = _client(tmp_path)                                  # a new process reading the same data root
    assert (k.id, claim["nonce"]) in st2.ledger.seen
    assert c2.post("/api/v1/grid/sync", json=body).json()["reason"] == "nonce already used"
    assert c2.get("/api/v1/grid/node/SPIRAL_FAIRY/G_0_4").json()["commit"] == claim["commit"]
    with (tmp_path / "grid" / "nonces.jsonl").open("a") as f:
        f.write("{not json\n")
    with pytest.raises(GC.ClaimError, match="damaged"):
        GA.GridState(tmp_path)


def test_failed_write_does_not_consume_the_nonce(tmp_path, monkeypatch):
    c, st = _client(tmp_path)
    s, k = _seat(c)
    claim, _ = _claim(k)
    body = {"round": s["round"], "seat": s["seat"], "claim": claim}
    monkeypatch.setattr(GC.os, "fsync", lambda fd: (_ for _ in ()).throw(OSError("disk full")))
    assert c.post("/api/v1/grid/sync", json=body).status_code == 503
    assert (k.id, claim["nonce"]) not in st.ledger.seen


def test_rate_limit(tmp_path):
    c, _ = _client(tmp_path, rate=2)
    assert [c.get("/api/v1/grid/node/SPIRAL_FAIRY/G_0_0").status_code for _ in range(3)] == [404, 404, 429]
