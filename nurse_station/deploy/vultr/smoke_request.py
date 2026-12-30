#!/usr/bin/env python3
"""First-run check of a deployed /handshake: sends ONE signed, valid-shaped test request and prints the HTTP status and the reply's reason codes.

  HANDSHAKE_HMAC_KEY=... python nurse_station/deploy/vultr/smoke_request.py --url https://cure-api.com/handshake
  HANDSHAKE_HMAC_KEY=... python nurse_station/deploy/vultr/smoke_request.py --url http://127.0.0.1:8100/handshake      (loopback only may use plain http)

Run it on YOUR machine or on the server; the key comes from the environment and is never printed. It needs ChartUI's python_vm_api on the path (run it from a ChartUI checkout).
Expected: 200 and accepted:true the first time. Sending the same payload again is not possible: every run makes a fresh nonce (this tool never replays).
"""
import argparse
import hashlib
import hmac
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = __import__("pathlib").Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

ALLOWED_HOSTS = ("cure-api.com",)


def check_url(url):
    u = urllib.parse.urlparse(url)
    if u.username or u.password or u.query or u.fragment or u.path != "/handshake":
        raise ValueError("url must be a plain https://host/handshake")
    if u.scheme == "https" and u.hostname in ALLOWED_HOSTS and not u.port:
        return url
    if u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost"):
        return url
    raise ValueError("https on cure-api.com, or http on loopback, only")


def build(now=None):
    from python_vm_api import cure_bridge as cb
    t = time.time() if now is None else now
    p = cb.build_handshake(b"smoke test " + secrets.token_bytes(8), "cert_%s_%03d" % (time.strftime("%Y%m%d", time.gmtime(t)), secrets.randbelow(1000)), secrets.token_urlsafe(24), now=t)
    return json.dumps(p, separators=(",", ":")).encode()


def main(argv=None, opener=urllib.request.urlopen):
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    a = ap.parse_args(argv)
    key = os.environ.get("HANDSHAKE_HMAC_KEY", "").encode()
    try:
        url = check_url(a.url)
    except ValueError as e:
        print("smoke_request: %s" % e, file=sys.stderr)
        return 2
    if len(key) < 32:
        print("smoke_request: HANDSHAKE_HMAC_KEY must be set (>= 32 characters)", file=sys.stderr)
        return 2
    body = build()
    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json", "X-Handshake-Signature": hmac.new(key, body, hashlib.sha256).hexdigest()})
    try:
        with opener(req, timeout=15) as r:
            code, data = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, data = e.code, e.read()
    except Exception as e:                                         # the exception text could echo request details: name the class only
        print("smoke_request: request failed (%s)" % type(e).__name__, file=sys.stderr)
        return 3
    try:
        j = json.loads(data.decode("utf-8"))
        print("[smoke] status=%d accepted=%s reasons=%s" % (code, j.get("accepted"), ",".join(j.get("reasons", [])) or "-"))
    except ValueError:
        print("[smoke] status=%d (reply was not the receiver's JSON: is the proxy pointing at it?)" % code)
        return 4
    return 0 if code == 200 else 1


if __name__ == "__main__":
    sys.exit(main())
