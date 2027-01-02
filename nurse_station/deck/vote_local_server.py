#!/usr/bin/env python3
"""A LOOPBACK-ONLY development server around deck/vote_tally.py (standard library only). In-memory, no persistence, no logging of callers, dev verifier only. NOT for the internet and not deployed.
  python deck/vote_local_server.py [--port 8787]
POST /v1/ballots (header x-attestation: dev:<anything>) and GET /v1/results/<period>.json. The master secret for de-duplication is random at start (or VOTE_MASTER_SECRET_HEX if the owner sets it; never put it in a file of the repository)."""
import argparse
import datetime
import importlib.util
import json
import os
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("vote_tally", HERE / "vote_tally.py")
vt = importlib.util.module_from_spec(sp)
sp.loader.exec_module(vt)
LOOPBACK = ("127.0.0.1", "localhost")


def make_service():
    hexsecret = os.environ.get("VOTE_MASTER_SECRET_HEX")
    master = bytes.fromhex(hexsecret) if hexsecret else os.urandom(32)
    return vt.VoteService(vt.Tally(), vt.Dedupe(master), vt.DevVerifier(), vt.RateLimiter())


def make_handler(service):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):                                   # nothing is logged: no caller, no path
            pass

        def _send(self, status, obj):
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _go(self, method):
            host = (self.headers.get("Host") or "").split(":")[0]
            if host not in LOOPBACK:
                return self._send(403, {"error": "loopback_only"})
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(n, vt.MAX_BODY + 1)) if n else b""
            status, obj = service.handle(method, self.path, body, {"x-attestation": self.headers.get("x-attestation")}, "local", datetime.datetime.now())
            self._send(status, obj)

        def do_GET(self):
            self._go("GET")

        def do_POST(self):
            self._go("POST")
    return H


def serve(port=0, service=None):
    svc = service or make_service()
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(svc))       # the address is fixed: loopback only
    return srv, svc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=8787)
    a = ap.parse_args(argv)
    srv, _ = serve(a.port)
    print("listening on http://127.0.0.1:%d (loopback only, in memory, dev verifier)" % srv.server_address[1])
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
