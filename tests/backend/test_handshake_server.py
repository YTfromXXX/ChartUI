import hashlib
import hmac
import http.client
import json
import os
import pathlib
import subprocess
import sys
import threading
import time
import pytest

from python_vm_api import cure_bridge as cb, handshake_server as hs, nonce_store as ns

ROOT = pathlib.Path(__file__).resolve().parents[2]
KEY = b"server-test-key-0123456789-abcdefghijkl"
TAGKEY = b"tag-test-key-0123456789-abcdefghijklmnop"
ADDR = "cloud-vultr-server-ops@sig2.online"
TAG = cb.dept_tag(TAGKEY, ADDR)


class Running:
    def __init__(self, tmp_path, limiter=None, departments=None, key=KEY):
        self.codes = []
        self.srv = hs.HandshakeServer(("127.0.0.1", 0), key, ns.SqliteNonceStore(tmp_path / "n.sqlite3", 400), departments if departments is not None else {TAG: "cloud-vultr-server-ops"},
                                      limiter or hs.RateLimiter(per_client=(1000, 1000.0), global_=(1000, 1000.0)), on_status=self.codes.append)
        self.port = self.srv.server_address[1]
        self.t = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.t.start()

    def post(self, body, sig=None, ctype="application/json", path="/handshake", key=KEY, headers=None, method="POST"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Content-Type": ctype} if ctype else {}
        if sig is None and isinstance(body, bytes):
            sig = hmac.new(key, body, hashlib.sha256).hexdigest()
        if sig is not None:
            h[cb.SIGNATURE_HEADER] = sig
        h.update(headers or {})
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, json.loads(data), r

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


@pytest.fixture
def run(tmp_path):
    r = Running(tmp_path)
    yield r
    r.close()


def body(nonce="srv-nonce-00000000001", tag=TAG, **kw):
    p = cb.build_handshake(b"mail", "cert_20261226_001", nonce, now=time.time(), dept_tag=tag, **kw)
    return json.dumps(p, separators=(",", ":")).encode()


def test_a_signed_request_is_accepted_and_names_the_department(run):
    code, j, r = run.post(body())
    assert code == 200 and j["accepted"] is True and j["department"] == "cloud-vultr-server-ops" and j["isProvisional"] is True and j["route"] == "provisional"
    assert r.getheader("Cache-Control") == "no-store" and r.getheader("X-Content-Type-Options") == "nosniff" and "Python" not in (r.getheader("Server") or "")


def test_replay_is_409_and_a_bad_signature_is_401_without_burning_the_nonce(run):
    b = body()
    assert run.post(b, sig="0" * 64)[0] == 401
    assert run.post(b, sig="not-hex")[0] == 401
    assert run.post(b, key=b"another-key-another-key-another-key!!")[0] == 401
    assert run.post(b)[0] == 200                                                   # the nonce survived the refusals
    code, j, _ = run.post(b)
    assert code == 409 and j["reasons"] == ["nonce_replay"] and j["accepted"] is False


def test_unknown_tag_is_422_and_no_tag_is_fine(run):
    code, j, _ = run.post(body("tag-nonce-000000000001", tag="fedcba9876543210"))
    assert code == 422 and j["reasons"] == ["unknown_dept_tag"] and j["department"] is None
    code, j, _ = run.post(body("tag-nonce-000000000002", tag=None))
    assert code == 200 and j["department"] is None


def test_old_or_contract_breaking_requests_are_refused(run):
    p = json.loads(body("old-nonce-00000000001"))
    p["timestamp_utc"] = "2026-12-26T05:00:00Z"
    assert run.post(json.dumps(p).encode())[0] == 422
    p = json.loads(body("sec-nonce-00000000001"))
    p["guardrails"]["allow_raw_secrets"] = True
    code, j, _ = run.post(json.dumps(p).encode())
    assert code == 400 and "allow_raw_secrets_must_be_false" in j["reasons"]
    raw = b"not json"
    assert run.post(raw)[0] == 400


def test_method_path_content_type_and_length_rules(run):
    assert run.post(None, method="GET", ctype=None)[0] == 405
    for m in ("PUT", "DELETE", "PATCH"):
        assert run.post(b"{}", method=m)[0] == 405
    c, j, r = run.post(None, method="GET", ctype=None)
    assert r.getheader("Allow") == "POST"
    assert run.post(body(), path="/other")[0] == 404
    assert run.post(body(), ctype="text/plain")[0] == 415
    assert run.post(body(), ctype=None)[0] == 415
    s = __import__("socket").create_connection(("127.0.0.1", run.port), timeout=5)
    s.sendall(b"POST /handshake HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\n\r\n")
    assert b" 411 " in s.recv(200)
    s.close()


def test_oversize_is_refused_by_the_declared_length_before_the_body_is_read(run):
    s = __import__("socket").create_connection(("127.0.0.1", run.port), timeout=5)
    s.sendall(("POST /handshake HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % (hs.MAX_BODY + 1)).encode())
    assert b" 413 " in s.recv(300)                                                 # answered although no body was sent
    s.close()
    big = b"x" * (hs.MAX_BODY + 1)
    assert run.post(big)[0] == 413


def test_rate_limit_per_client_and_global(tmp_path):
    r = Running(tmp_path, limiter=hs.RateLimiter(per_client=(3, 0.001), global_=(100, 100.0)))
    try:
        codes = [r.post(body("rate-nonce-%010d" % i))[0] for i in range(6)]
        assert codes[:3] == [200, 200, 200] and set(codes[3:]) == {429}
    finally:
        r.close()
    r = Running(tmp_path, limiter=hs.RateLimiter(per_client=(100, 100.0), global_=(2, 0.001)))
    try:
        codes = [r.post(body("glob-nonce-%010d" % i))[0] for i in range(4)]
        assert codes[:2] == [200, 200] and set(codes[2:]) == {429}
    finally:
        r.close()


def test_rate_limiter_refills_is_bounded_and_thread_safe():
    t = [0.0]
    rl = hs.RateLimiter(per_client=(2, 1.0), global_=(100, 100.0), max_clients=5, clock=lambda: t[0])
    assert rl.allow("a") and rl.allow("a") and not rl.allow("a")
    t[0] = 1.0
    assert rl.allow("a") and not rl.allow("a")
    for i in range(50):
        rl.allow("c%d" % i)
    assert len(rl.buckets) <= 6
    rl2 = hs.RateLimiter(per_client=(500, 0.0), global_=(500, 0.0))
    ok = []
    ths = [threading.Thread(target=lambda: ok.append(sum(rl2.allow("x") for _ in range(100)))) for _ in range(8)]
    [x.start() for x in ths]
    [x.join() for x in ths]
    assert sum(ok) == 500


def test_replies_and_status_log_never_contain_the_body_key_or_address(run, capsys):
    b = body("leak-nonce-0000000001")
    code, j, _ = run.post(b)
    text = json.dumps(j)
    for leak in (KEY.decode(), "cert_20261226_001", "leak-nonce", "sig2.online", "@", "vultr-server"):
        assert leak not in text.replace("cloud-vultr-server-ops", "")
    out = capsys.readouterr()
    assert KEY.decode() not in out.out + out.err
    for _ in range(200):                                                             # the server logs the status just AFTER it replies: wait (at most 2 s) instead of racing it
        if run.codes:
            break
        time.sleep(0.01)
    assert run.codes == [200]                                                        # one status number per request, nothing else


def test_configuration_errors_are_refused_at_start(tmp_path):
    with pytest.raises(ValueError, match="32 bytes"):
        hs.HandshakeServer(("127.0.0.1", 0), b"short", ns.SqliteNonceStore(tmp_path / "a.sqlite3", 400))
    with pytest.raises(ValueError, match="TTL"):
        hs.HandshakeServer(("127.0.0.1", 0), KEY, ns.SqliteNonceStore(tmp_path / "b.sqlite3", 300))


def test_departments_load_from_the_nurse_tag_file(tmp_path):
    f = tmp_path / "dept_tags.json"
    f.write_text(json.dumps({"format": "nurse-dept-tags/1", "tags": {TAG: {"department": "cloud-vultr-server-ops", "domain": "sig2.online"}}}))
    assert hs.load_departments(str(f)) == {TAG: "cloud-vultr-server-ops"} and hs.load_departments(None) is None
    with pytest.raises(Exception):
        hs.load_departments(str(tmp_path / "missing.json"))


def test_cli_refuses_to_start_without_a_key_and_binds_loopback_by_default(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "python_vm_api/handshake_server.py"), "--port", "0"], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"}, timeout=30)
    assert r.returncode == 2 and "HANDSHAKE_HMAC_KEY" in r.stderr
    src = (ROOT / "python_vm_api/handshake_server.py").read_text()
    assert 'default="127.0.0.1"' in src and "log_message" in src


def test_persistence_survives_a_restart(tmp_path):
    a = Running(tmp_path)
    b = body("persist-nonce-00000001")
    assert a.post(b)[0] == 200
    a.close()
    c = Running(tmp_path)                                                              # a new server on the same SQLite file
    try:
        assert c.post(b)[0] == 409
    finally:
        c.close()


def test_end_to_end_with_the_mail_worker_request_shape(run):
    # the Worker posts JSON.stringify(payload) with the hex HMAC in x-handshake-signature (lower-case header name)
    b = body("worker-nonce-000000001")
    code, j, _ = run.post(b, headers={"x-handshake-signature": hmac.new(KEY, b, hashlib.sha256).hexdigest()})
    assert code == 200 and j["accepted"] is True
