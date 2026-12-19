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


def test_chain_detects_edits_and_truncation(tmp_path):
    c, st = _client(tmp_path)
    s, k = _seat(c)
    for i in range(3):
        claim, _ = _claim(k, cell=f"G_{i}_0")
        assert c.post("/api/v1/grid/sync", json={"round": s["round"], "seat": s["seat"], "claim": claim}).json()["ok"]
    adm = {"Authorization": f"Bearer {ADMIN}"}
    ok = c.get("/api/v1/grid/chain", headers=adm).json()
    assert ok["ok"] and ok["records"] == 3 and ok["head"] == st.ledger.head
    assert c.get("/api/v1/grid/chain", headers={"Authorization": f"Bearer {VIEWER}"}).status_code == 403
    f = tmp_path / "grid" / "nonces.jsonl"
    lines = f.read_text().splitlines()
    f.write_text("\n".join(lines[:2]) + "\n")                       # cut the last record while running: head no longer matches
    assert c.get("/api/v1/grid/chain", headers=adm).json()["ok"] is False
    f.write_text("\n".join([lines[0], lines[1].replace('"G_1_0"', '"G_2_2"'), lines[2]]) + "\n")   # edited record
    r = c.get("/api/v1/grid/chain", headers=adm).json()
    assert r["ok"] is False and "broken" in r["reason"]
    with pytest.raises(GC.ClaimError, match="broken"):
        GA.GridState(tmp_path)
    f.write_text("\n".join([lines[0], lines[2]]) + "\n")            # dropped record
    with pytest.raises(GC.ClaimError, match="broken"):
        GA.GridState(tmp_path)


def test_compaction_archives_old_nonces_and_keeps_nodes(tmp_path):
    t = [NOW]
    pstate = A.PassState(tmp_path, SECRET, clock=lambda: NOW, rate_limit=1000)
    gstate = GA.GridState(tmp_path, rate_limit=1000, clock=lambda: t[0])
    app = create_app()
    app.dependency_overrides[A.get_state] = lambda: pstate
    app.dependency_overrides[GA.get_grid_state] = lambda: gstate
    c = TestClient(app)
    s, k = _seat(c)
    body = lambda cl: {"round": s["round"], "seat": s["seat"], "claim": cl}
    old, _ = _claim(k, cell="G_0_0")
    assert c.post("/api/v1/grid/sync", json=body(old)).json()["ok"]
    t[0] = NOW + 5000                                               # well past 2*window+60
    new = GC.sign(GC.make("SPIRAL_FAIRY", "G_1_1", "S", GC.commit("CITRUS")[0], "cd" * 32, t[0]), k)
    assert c.post("/api/v1/grid/sync", json=body(new)).json()["ok"]
    adm = {"Authorization": f"Bearer {ADMIN}"}
    head_before = gstate.ledger.head
    r = c.post("/api/v1/grid/compact", headers=adm).json()
    assert r["archived"] == 1 and r["previous_head"] == head_before and (tmp_path / "grid" / r["segment"]).exists()
    assert c.post("/api/v1/grid/compact", headers=adm).json() == {"archived": 0}
    assert c.get("/api/v1/grid/chain", headers=adm).json()["ok"]
    # the old claim cannot be replayed (outside the window), and its cell still has its node
    assert c.post("/api/v1/grid/sync", json=body(old)).json()["reason"] == "claim is outside the time window"
    assert c.get("/api/v1/grid/node/SPIRAL_FAIRY/G_0_0").json()["commit"] == old["commit"]
    # a restart reads checkpoint + kept claims; the recent nonce is still blocked, the chain still verifies
    st2 = GA.GridState(tmp_path, clock=lambda: t[0])
    assert (k.id, new["nonce"]) in st2.ledger.seen and (k.id, old["nonce"]) not in st2.ledger.seen
    assert st2.ledger.nodes.keys() == gstate.ledger.nodes.keys() and st2.ledger.head == gstate.ledger.head
    # archive + live form one chain: the archive's last hash is the checkpoint's prev
    seg = [json.loads(l) for l in (tmp_path / "grid" / r["segment"]).read_text().splitlines()]
    live = [json.loads(l) for l in (tmp_path / "grid" / "nonces.jsonl").read_text().splitlines()]
    assert seg[-1]["h"] == live[0]["prev"] and live[0]["kind"] == "checkpoint"


def test_auto_compaction_and_crash_between_renames(tmp_path):
    t = [NOW]
    led = GC.Ledger(lambda: t[0], path=tmp_path / "n.jsonl", max_live=3)
    k = G.generate()
    for i in range(3):
        led.accept(GC.sign(GC.make("SPIRAL_FAIRY", f"G_{i}_0", "S", GC.commit("SWEET")[0], "ab" * 32, t[0]), k))
    t[0] += 5000
    led.accept(GC.sign(GC.make("SPIRAL_FAIRY", "G_5_0", "S", GC.commit("SWEET")[0], "ab" * 32, t[0]), k))
    assert len(list(tmp_path.glob("n.*.archive.jsonl"))) == 1       # the 4th accept reached max_live and compacted by itself
    # simulate a crash after the first rename: the live file is gone, the new one waits as .new
    (tmp_path / "n.jsonl").rename(tmp_path / "n.jsonl.new")
    again = GC.Ledger(lambda: t[0], path=tmp_path / "n.jsonl")
    assert again.head == led.head and set(again.nodes) == set(led.nodes)
