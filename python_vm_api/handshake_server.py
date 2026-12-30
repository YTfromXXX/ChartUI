#!/usr/bin/env python3
"""POST /handshake: the receiving end of the mail Worker (standard library only).

  HANDSHAKE_HMAC_KEY=...  HANDSHAKE_DEPT_TAGS=chartui_local/nurse/dept_tags.json  python python_vm_api/handshake_server.py [--host 127.0.0.1] [--port 8100]

Order of checks (cheapest and least trusting first): method and path -> content type and declared size (before reading the body) -> per-client and global rate limit ->
body read with a hard cap -> HMAC signature (before parsing and before the nonce store is touched) -> JSON contract, department tag and time window -> nonce consumed last.
Replies are fixed JSON built from fixed reason codes; the request body, the key and any address never appear in a reply or a log line (one status word per request).
It binds to loopback by default: put a TLS reverse proxy in front for the public host (see nurse_station/departments/vultr.md). Result is `isProvisional` always; accepted
means "may continue", never "signed" and never "execute".
"""
import argparse
import http.server
import json
import os
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from python_vm_api import cure_bridge as cb  # noqa: E402
from python_vm_api.nonce_store import SqliteNonceStore, DEFAULT_PATH  # noqa: E402

PATH = "/handshake"
MAX_BODY = cb.MAX_REQUEST_BYTES
IO_TIMEOUT_S = 10
NONCE_TTL_S = 400
# HTTP status for the first reason code of a refusal
STATUS = {"bad_signature": 401, "request_too_large": 413, "not_json": 400, "nonce_replay": 409, "unknown_dept_tag": 422, "timestamp_outside_window": 422}


class RateLimiter:
    """Token buckets: one per client key and one global. `allow` is thread-safe and never grows without bound (idle clients are dropped)."""

    def __init__(self, per_client=(10, 1.0), global_=(60, 5.0), max_clients=2048, clock=time.monotonic):
        self.pc, self.gl, self.max, self.clock = per_client, global_, max_clients, clock
        self.buckets, self.g, self.lock = {}, [global_[0], clock()], threading.Lock()

    def _take(self, b, cap, rate, now):
        b[0] = min(cap, b[0] + (now - b[1]) * rate)
        b[1] = now
        if b[0] >= 1:
            b[0] -= 1
            return True
        return False

    def allow(self, client):
        with self.lock:
            now = self.clock()
            if len(self.buckets) > self.max:
                self.buckets = {k: v for k, v in self.buckets.items() if v[0] < self.pc[0]}
                if len(self.buckets) > self.max:
                    self.buckets.clear()
            b = self.buckets.setdefault(client, [self.pc[0], now])
            ok_client = self._take(b, self.pc[0], self.pc[1], now)
            ok_global = self._take(self.g, self.gl[0], self.gl[1], now) if ok_client else False
            return ok_client and ok_global


def load_departments(path):
    """tag -> department label, from nurse_station/persona_mail.py's dept_tags.json (private: it names departments)."""
    if not path:
        return None
    d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    return {t: v["department"] for t, v in d["tags"].items()}


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "handshake"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):                # no access log: it could carry client addresses
        pass

    def _reply(self, code, obj):
        body = json.dumps(obj, separators=(",", ":")).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if code == 405:
            self.send_header("Allow", "POST")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.server.status(code)

    def _fail(self, code, reason):
        self._reply(code, {"accepted": False, "decision": "REJECT", "route": "none", "reasons": [reason], "isProvisional": True, "department": None})

    def do_GET(self):
        self._fail(405, "method_not_allowed")

    do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = do_GET

    def do_POST(self):
        self.connection.settimeout(IO_TIMEOUT_S)
        if self.path != PATH:
            return self._fail(404, "not_found")
        if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            return self._fail(415, "content_type_must_be_json")
        cl = self.headers.get("Content-Length")
        if cl is None or not cl.isdigit():
            return self._fail(411, "length_required")
        if int(cl) > MAX_BODY:
            return self._fail(413, "request_too_large")
        if not self.server.limiter.allow(self.client_address[0]):
            return self._fail(429, "rate_limited")
        try:
            body = self.rfile.read(int(cl))
        except OSError:
            return self._fail(408, "read_timeout")
        if len(body) != int(cl):
            return self._fail(400, "short_body")
        res = cb.handle_worker_request(body, self.headers.get(cb.SIGNATURE_HEADER, ""), self.server.key, self.server.store, departments=self.server.departments)
        if res["accepted"]:
            return self._reply(200, res)
        return self._reply(STATUS.get(res["reasons"][0], 400), res)


class HandshakeServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, addr, key, store, departments=None, limiter=None, on_status=None):
        if not isinstance(key, (bytes, bytearray)) or len(key) < 32:
            raise ValueError("the signing key must be at least 32 bytes")
        if getattr(store, "ttl", NONCE_TTL_S) < cb.MIN_NONCE_TTL_S:
            raise ValueError("the nonce store's TTL must be at least %d s" % cb.MIN_NONCE_TTL_S)
        super().__init__(addr, Handler)
        self.key, self.store, self.departments = bytes(key), store, departments
        self.limiter = limiter or RateLimiter()
        self._on_status = on_status

    def status(self, code):
        if self._on_status:
            self._on_status(code)
        else:
            print("handshake: %d" % code, flush=True)              # a status number only


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8100)
    a = ap.parse_args(argv)
    key = os.environ.get("HANDSHAKE_HMAC_KEY", "").encode()
    if len(key) < 32:
        print("handshake_server: HANDSHAKE_HMAC_KEY must be set (>= 32 characters)", file=sys.stderr)
        return 2
    try:
        deps = load_departments(os.environ.get("HANDSHAKE_DEPT_TAGS"))
    except (OSError, ValueError, KeyError):
        print("handshake_server: HANDSHAKE_DEPT_TAGS could not be read", file=sys.stderr)
        return 2
    store = SqliteNonceStore(os.environ.get("HANDSHAKE_NONCE_DB", str(DEFAULT_PATH)), NONCE_TTL_S)
    srv = HandshakeServer((a.host, a.port), key, store, deps)
    print("handshake_server: listening on %s:%d (departments: %s)" % (a.host, srv.server_address[1], "none" if deps is None else len(deps)), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
