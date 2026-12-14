"""HTTP API for the sonnet exercise engine on PinkPop OS (/api/v1/sonnet-exercise/*)."""

import json
from pathlib import Path

import pytest

pytest.importorskip("cryptography")
pytest.importorskip("numpy")
from fastapi.testclient import TestClient

from cure_oracle.qpu_lego import exercise_claim as X
from pinkpop import pass_api as A
from pinkpop import sonnet_exercise_api as E
from pinkpop.service import create_app
from ppc_sdk import keyreg as R
from ppc_sdk import passlogin as P
from ppc_sdk import sigma2 as G
from ppc_sdk.inputs import load

REPO = Path(__file__).resolve().parents[2]
SECRET = b"p" * 32
ADMIN, VIEWER = "a" * 40, "v" * 40


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", json.dumps({ADMIN: "qpu_admin", VIEWER: "viewer"}))
    monkeypatch.delenv(P.SECRET_ENV, raising=False)
    monkeypatch.delenv(P.HOSTS_ENV, raising=False)
    monkeypatch.setattr(A, "_state", None)
    monkeypatch.setattr(E, "_state", None)


@pytest.fixture
def env(tmp_path):
    now = 1_800_000_000
    pstate = A.PassState(tmp_path, SECRET, clock=lambda: now, rate_limit=1000)
    xstate = E.ExerciseState(tmp_path, rate_limit=1000, clock=lambda: now)
    app = create_app()
    app.dependency_overrides[A.get_state] = lambda: pstate
    app.dependency_overrides[E.get_exercise_state] = lambda: xstate
    return TestClient(app), xstate, now


def _seat(c, now):
    doc = load(str(REPO / "ppc_sdk" / "data" / "inputs" / "sample_input.json"))
    url = P.entry_url(P.issue(doc, "poppass", SECRET, now)[0]["ticket"], "poppass")
    s = c.post("/api/v1/pass/login", json={"url": url}).json()
    k = G.generate()
    assert c.post("/api/v1/pass/keys", json=R.request(s["challenge"], k)).status_code == 201
    return s, k


def _signed(c, k, seed=7):
    mente = [0.5] * 28
    mente[3] = 0.9
    claim = c.post("/api/v1/sonnet-exercise/sheet", json={"seed": seed, "mente": mente}).json()["claim"]
    return X.sign(claim, k)


def test_layout_is_public(env):
    c, _, _ = env
    j = c.get("/api/v1/sonnet-exercise/layout").json()
    assert j["qubits"] == 420 and j["cells"] == 28 and len(j["mente_slots"]) == 28 and j["claim_format"] == "sonnetexercise/1"


def test_sheet_is_reproducible_and_validates_input(env):
    c, _, _ = env
    a = c.post("/api/v1/sonnet-exercise/sheet", json={"seed": 5}).json()
    b = c.post("/api/v1/sonnet-exercise/sheet", json={"seed": 5}).json()
    assert a["sheet"] == b["sheet"] and len(a["sheet"]["lines"]) == 14 and "sigma" not in a["claim"]
    for bad in ({"seed": -1}, {"seed": 2**32}, {"seed": 1, "mente": [0.5] * 27}, {"seed": 1, "mente": [1.5] + [0.5] * 27},
                {"seed": 1, "score_digest": "zz"}):
        assert c.post("/api/v1/sonnet-exercise/sheet", json=bad).status_code == 422


def test_sign_verify_store_and_log(env):
    c, xs, now = env
    s, k = _seat(c, now)
    claim = _signed(c, k)
    body = {"round": s["round"], "seat": s["seat"], "claim": claim}
    r = c.post("/api/v1/sonnet-exercise/verify", json=body).json()
    assert r["ok"] and r["key_id"] == k.id and r["regenerated"] is True and "stored" not in r
    r1 = c.post("/api/v1/sonnet-exercise/verify", json={**body, "store": True}).json()
    r2 = c.post("/api/v1/sonnet-exercise/verify", json={**body, "store": True}).json()
    assert r1["stored"] is True and r2["stored"] is False and r1["log_head"] == r2["log_head"]
    assert c.get("/api/v1/sonnet-exercise/log").status_code in (401, 403)
    assert c.get("/api/v1/sonnet-exercise/log", headers={"Authorization": f"Bearer {VIEWER}"}).status_code == 403
    log = c.get("/api/v1/sonnet-exercise/log", headers={"Authorization": f"Bearer {ADMIN}"}).json()
    assert log["count"] == 1 and log["chain_ok"] and log["head"] == r1["log_head"]
    assert "sheet" not in json.dumps(log) and "sigma" not in json.dumps(log)


def test_refusals(env):
    c, xs, now = env
    s, k = _seat(c, now)
    claim = _signed(c, k)
    ok = {"round": s["round"], "seat": s["seat"]}
    other = X.sign({kk: v for kk, v in claim.items() if kk != "sigma"}, G.generate())
    assert c.post("/api/v1/sonnet-exercise/verify", json={**ok, "claim": other}).json()["ok"] is False
    tampered = dict(claim, seed=claim["seed"] + 1)
    assert c.post("/api/v1/sonnet-exercise/verify", json={**ok, "claim": tampered}).json()["ok"] is False
    assert c.post("/api/v1/sonnet-exercise/verify", json={"round": 1, "seat": "ZZ", "claim": claim}).status_code == 404
    assert c.post("/api/v1/sonnet-exercise/verify", json={**ok, "seat": "../x", "claim": claim}).status_code == 422
    assert xs.entries() == []


def test_log_chain_detects_edits(env):
    c, xs, now = env
    for i in range(3):
        xs.append(1, "A", "k", f"{i:064x}")
    es = xs.entries()
    assert xs.check_chain(es)
    es[1]["seat"] = "B"
    assert not xs.check_chain(es)
    assert not xs.check_chain(es[:1] + es[2:])


def test_rate_limit(tmp_path):
    xs = E.ExerciseState(tmp_path, rate_limit=2)
    app = create_app()
    app.dependency_overrides[E.get_exercise_state] = lambda: xs
    c = TestClient(app)
    codes = [c.post("/api/v1/sonnet-exercise/sheet", json={"seed": 1}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
