"""HTTP API for Pop Pass login and σ2 key registration (/api/v1/pass/*)."""

import json
from pathlib import Path

import pytest

pytest.importorskip("cryptography")
from fastapi.testclient import TestClient

from pinkpop import pass_api as A
from pinkpop.service import create_app
from ppc_sdk import keyreg as R
from ppc_sdk import passlogin as P
from ppc_sdk import sigma2 as G
from ppc_sdk.inputs import load
from ppc_sdk.ocarina import phrase

REPO = Path(__file__).resolve().parents[2]
SECRET = b"p" * 32
ADMIN = "a" * 40
VIEWER = "v" * 40


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", json.dumps({ADMIN: "qpu_admin", VIEWER: "viewer"}))
    monkeypatch.delenv(P.SECRET_ENV, raising=False)
    monkeypatch.delenv(P.HOSTS_ENV, raising=False)
    monkeypatch.setattr(A, "_state", None)


class Clock:
    def __init__(self, t=1_800_000_000):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def env(tmp_path):
    clock = Clock()
    state = A.PassState(tmp_path, SECRET, clock=clock, rate_limit=1000)
    app = create_app()
    app.dependency_overrides[A.get_state] = lambda: state
    return TestClient(app), state, clock, tmp_path


def _tickets(now, doc=None):
    doc = doc or load(str(REPO / "ppc_sdk" / "data" / "inputs" / "sample_input.json"))
    return [P.entry_url(t["ticket"], "poppass") for t in P.issue(doc, "poppass", SECRET, now)]


def _login(c, url):
    r = c.post("/api/v1/pass/login", json={"url": url})
    assert r.status_code == 200, r.text
    return r.json()


def test_login_register_lookup_verify(env):
    c, state, clock, _ = env
    url = _tickets(clock.t)[0]
    s = _login(c, url)
    assert s["mode"] == "play" and s["challenge"] and s["challenge_ttl"] == R.TTL
    assert c.post("/api/v1/pass/login", json={"url": url}).json()["detail"] == "already used"
    k = G.generate()
    r = c.post("/api/v1/pass/keys", json=R.request(s["challenge"], k))
    assert r.status_code == 201 and r.json()["key_id"] == k.id
    got = c.get(f"/api/v1/pass/keys/{s['round']}/{s['seat']}").json()
    assert got["key_id"] == k.id and got["pub"] == G._b64(k.public)
    score = G.sign_score(phrase(40, 3.0), k)
    v = c.post("/api/v1/pass/verify", json={"round": s["round"], "seat": s["seat"], "score": score}).json()
    assert v == {"ok": True, "key_id": k.id, "round": s["round"], "seat": s["seat"]}
    bad = c.post("/api/v1/pass/verify", json={"round": s["round"], "seat": s["seat"],
                                              "score": G.sign_score(phrase(40, 3.0), G.generate())}).json()
    assert bad["ok"] is False and "not registered" in bad["reason"]


def test_spent_tickets_survive_restart(env):
    c, state, clock, root = env
    url = _tickets(clock.t)[0]
    _login(c, url)
    again = A.PassState(root, SECRET, clock=clock)
    app = create_app()
    app.dependency_overrides[A.get_state] = lambda: again
    assert TestClient(app).post("/api/v1/pass/login", json={"url": url}).status_code == 403


def test_status_codes(env):
    c, state, clock, _ = env
    urls = _tickets(clock.t)
    s = _login(c, urls[0])
    k, other = G.generate(), G.generate()
    req = R.request(s["challenge"], k)
    assert c.post("/api/v1/pass/keys", json=req).status_code == 201
    assert c.post("/api/v1/pass/keys", json=req).status_code == 409                  # challenge reused
    s2 = _login(c, urls[1])
    s1b = R.challenge(P.Admission(True, "", seat=s["seat"], backend=s["backend"], mode="play", round=s["round"]),
                      SECRET, clock.t)
    assert c.post("/api/v1/pass/keys", json=R.request(s1b, other)).status_code == 409  # seat has a key
    clock.t += R.TTL
    assert c.post("/api/v1/pass/keys", json=R.request(s2["challenge"], other)).status_code == 410
    assert c.post("/api/v1/pass/keys", json=dict(req, sig="A" * 86)).status_code in (400, 409, 410)
    assert c.post("/api/v1/pass/keys", json=dict(req, pub="not base64!")).status_code == 422
    assert c.post("/api/v1/pass/keys", json={"challenge": "x" * 5000, "pub": req["pub"], "sig": req["sig"]}).status_code == 422
    assert c.get("/api/v1/pass/keys/1/Z").status_code == 404
    assert c.get("/api/v1/pass/keys/abc/A").status_code == 400
    assert c.post("/api/v1/pass/login", json={"url": "javascript:alert(1)"}).status_code == 403


def test_memorial_gets_no_challenge(env):
    c, _, clock, _ = env
    doc = {"qpu_pass": {"round": 1, "seats": [{"seat": "D", "backend": "ibm_old", "status": "retired"}]}}
    s = _login(c, _tickets(clock.t, doc)[0])
    assert s["mode"] == "view" and s["challenge"] is None


def test_rotation_over_http(env):
    c, state, clock, _ = env
    urls = _tickets(clock.t)
    old, new = G.generate(), G.generate()
    s = _login(c, urls[0])
    c.post("/api/v1/pass/keys", json=R.request(s["challenge"], old))
    a = P.Admission(True, "", seat=s["seat"], backend=s["backend"], mode="play", round=s["round"])
    r = c.post("/api/v1/pass/keys", json=R.request(R.challenge(a, SECRET, clock.t), new, old=old))
    assert r.status_code == 201 and r.json()["action"] == "rotated"
    same = c.post("/api/v1/pass/keys", json=R.request(R.challenge(a, SECRET, clock.t), new))
    assert same.status_code == 200 and same.json()["action"] == "unchanged"


def test_revoke_needs_admin(env):
    c, state, clock, _ = env
    s = _login(c, _tickets(clock.t)[0])
    c.post("/api/v1/pass/keys", json=R.request(s["challenge"], G.generate()))
    path = f"/api/v1/pass/keys/{s['round']}/{s['seat']}?reason=lost"
    assert c.delete(path).status_code == 403
    assert c.delete(path, headers={"Authorization": f"Bearer {VIEWER}"}).status_code == 403
    assert c.delete(path, headers={"Authorization": f"Bearer {ADMIN}"}).json()["action"] == "revoked"
    assert c.delete(path, headers={"Authorization": f"Bearer {ADMIN}"}).status_code == 404


def test_rate_limit(env):
    c, state, clock, _ = env
    state.limiter = A.RateLimiter(3, clock=lambda: 0.0)
    codes = [c.post("/api/v1/pass/login", json={"url": "https://x/play"}).status_code for _ in range(5)]
    assert codes == [403, 403, 403, 429, 429]
    t = [0.0]
    lim = A.RateLimiter(2, window=60, clock=lambda: t[0])
    assert lim.allow("a") and lim.allow("a") and not lim.allow("a") and lim.allow("b")
    t[0] = 61
    assert lim.allow("a")


def test_unconfigured_service_answers_503():
    c = TestClient(create_app())
    assert c.post("/api/v1/pass/login", json={"url": "https://x/play"}).status_code == 503
    assert c.get("/api/v1/pass/keys/1/A").status_code == 503


def test_secrets_not_echoed(env):
    c, _, clock, _ = env
    s = _login(c, _tickets(clock.t)[0])
    req = R.request(s["challenge"], G.generate())
    r = c.post("/api/v1/pass/keys", json=dict(req, sig="B" * 86))
    assert s["challenge"] not in r.text and req["pub"] not in r.text


def test_every_keys_answer_names_its_picture(env):
    c, state, clock, _ = env
    s = _login(c, _tickets(clock.t)[0])
    k = G.generate()
    req = R.request(s["challenge"], k)
    seen = {}
    r = c.post("/api/v1/pass/keys", json=req); seen[r.status_code] = r.headers.get("x-pass-art")
    r = c.post("/api/v1/pass/keys", json=req); seen[r.status_code] = r.headers.get("x-pass-art")
    a = P.Admission(True, "", seat=s["seat"], backend=s["backend"], mode="play", round=s["round"])
    r = c.post("/api/v1/pass/keys", json=R.request(R.challenge(a, SECRET, clock.t), k)); seen[r.status_code] = r.headers.get("x-pass-art")
    r = c.post("/api/v1/pass/keys", json=dict(R.request(R.challenge(a, SECRET, clock.t), k), sig="A" * 86)); seen[r.status_code] = r.headers.get("x-pass-art")
    r = c.post("/api/v1/pass/keys", json={"challenge": "x"}); seen[r.status_code] = r.headers.get("x-pass-art")
    old = R.challenge(a, SECRET, clock.t); clock.t += R.TTL
    r = c.post("/api/v1/pass/keys", json=R.request(old, k)); seen[r.status_code] = r.headers.get("x-pass-art")
    assert set(seen) == {201, 409, 200, 400, 422, 410}
    for code, path in seen.items():
        assert path == f"/api/v1/pass/art/{code}.svg"
        img = c.get(path)
        assert img.status_code == 200 and img.headers["content-type"].startswith("image/svg+xml")
        assert f'aria-label="{code} ' in img.text
    assert c.get("/api/v1/pass/art/500.svg").status_code == 404
    assert c.post("/api/v1/pass/login", json={}).headers.get("x-pass-art") is None   # only /keys
