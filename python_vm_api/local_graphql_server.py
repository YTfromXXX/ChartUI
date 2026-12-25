"""Local GraphQL endpoint for luna-6 (standard library only).

  python python_vm_api/local_graphql_server.py [--port 8000]

POST /graphql   {"query": "...", "variables": {...}, "operationName": "..."}  -> {"data": ..., "errors": [...]}
GET  /health    -> {"status": "ok", "mode": "luna-6", ...}
  python python_vm_api/local_graphql_server.py --codespaces   # inside a GitHub Codespace, for a UI opened in the browser

Rules: binds to the loopback only (a non-loopback host is refused); the Host header must be the loopback name and this port (blocks DNS
rebinding); CORS allows only http://localhost:3000 and http://127.0.0.1:3000 (any other Origin gets 403). With --codespaces, and only then,
the two forwarded addresses of this Codespace are added (Host <name>-<port>.<domain>, Origin https://<name>-3000.<domain>), built from the
non-secret variables CODESPACE_NAME and GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN; keep the forwarded port Private; JSON bodies only, at most
64 KB; queries at most 8 KB; subscriptions are not served (HTTP only). It reads no key and makes no outbound connection: it wraps
graphql_runtime (in-process) and the offline luna-6 engine.
"""
import argparse
import json
import os
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from graphql import GraphQLError, graphql_sync, parse  # noqa: E402
from graphql.error import GraphQLSyntaxError  # noqa: E402
from graphql.language import OperationType  # noqa: E402

from python_vm_api import graphql_runtime as rt  # noqa: E402

LOOPBACK = ("127.0.0.1", "localhost")
ALLOWED_ORIGINS = {"http://localhost:3000", "http://127.0.0.1:3000"}
MAX_BODY, MAX_QUERY = 64 * 1024, 8 * 1024
SCHEMA = None


def schema():
    global SCHEMA
    if SCHEMA is None:
        SCHEMA = rt.make_schema()
    return SCHEMA


class Handler(BaseHTTPRequestHandler):
    server_version = "luna6-local"
    sys_version = ""

    def log_message(self, *a):                      # no request logging (bodies may hold the viewer's words)
        pass

    # -- helpers -------------------------------------------------------------------------------------------
    def _host_ok(self):
        port = self.server.server_address[1]
        return self.headers.get("Host", "") in ({"%s:%d" % (h, port) for h in LOOPBACK} | self.server.extra_hosts)

    def _send(self, code, obj, origin=None):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if origin in self.server.allowed_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.end_headers()
        self.wfile.write(body)

    def _guard(self):
        """Returns the allowed Origin (or None when there is none); sends the refusal and returns False when the request is not allowed."""
        origin = self.headers.get("Origin")
        if not self._host_ok():
            self._send(403, {"errors": [{"message": "host not allowed"}]})
            return False
        if origin is not None and origin not in self.server.allowed_origins:
            self._send(403, {"errors": [{"message": "origin not allowed"}]})
            return False
        return True

    # -- verbs ---------------------------------------------------------------------------------------------
    def do_OPTIONS(self):
        if not self._guard():
            return
        origin = self.headers.get("Origin")
        self.send_response(204)
        if origin in self.server.allowed_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "content-type")
            self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if not self._guard():
            return
        if self.path == "/health":
            self._send(200, {"status": "ok", "mode": "luna-6", "network": False, "footer": rt_footer()}, self.headers.get("Origin"))
        else:
            self._send(404, {"errors": [{"message": "not found"}]})

    def do_POST(self):
        if not self._guard():
            return
        origin = self.headers.get("Origin")
        if self.path != "/graphql":
            return self._send(404, {"errors": [{"message": "not found"}]}, origin)
        if not (self.headers.get("Content-Type", "").split(";")[0].strip().lower() == "application/json"):
            return self._send(415, {"errors": [{"message": "content-type must be application/json"}]}, origin)
        try:
            n = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self._send(411, {"errors": [{"message": "content-length required"}]}, origin)
        if n < 0 or n > MAX_BODY:
            return self._send(413, {"errors": [{"message": "body too large"}]}, origin)
        try:
            req = json.loads(self.rfile.read(n).decode("utf-8"))
            query, variables, op = req["query"], req.get("variables"), req.get("operationName")
            assert isinstance(query, str) and (variables is None or isinstance(variables, dict)) and (op is None or isinstance(op, str))
        except Exception:
            return self._send(400, {"errors": [{"message": "body must be JSON with a string 'query'"}]}, origin)
        if len(query) > MAX_QUERY:
            return self._send(413, {"errors": [{"message": "query too large"}]}, origin)
        try:
            doc = parse(query)
        except GraphQLSyntaxError as e:
            return self._send(400, {"errors": [e.formatted]}, origin)
        ops = [d for d in doc.definitions if getattr(d, "operation", None) is not None and (op is None or d.name and d.name.value == op)]
        if any(d.operation == OperationType.SUBSCRIPTION for d in ops):
            return self._send(400, {"errors": [{"message": "subscriptions are not available on the local HTTP endpoint"}]}, origin)
        result = graphql_sync(schema(), query, variable_values=variables, operation_name=op)
        out = {"data": result.data}
        if result.errors:
            out["errors"] = [e.formatted for e in result.errors]
        self._send(200, out, origin)


def rt_footer():
    from datasets.teaching_corpus.luna6_offline_engine import FOOTER
    return FOOTER


def make_server(host="127.0.0.1", port=8000, codespaces=False):
    if host not in LOOPBACK:
        raise ValueError("the luna-6 endpoint binds to the loopback only (127.0.0.1 or localhost)")
    schema()
    srv = ThreadingHTTPServer((host, port), Handler)
    srv.allowed_origins, srv.extra_hosts = set(ALLOWED_ORIGINS), set()
    if codespaces:
        name = os.environ.get("CODESPACE_NAME")
        domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN")
        if not name or not domain:
            srv.server_close()
            raise ValueError("--codespaces needs CODESPACE_NAME and GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN (set inside a Codespace)")
        srv.allowed_origins.add("https://%s-3000.%s" % (name, domain))
        srv.extra_hosts.add("%s-%d.%s" % (name, srv.server_address[1], domain))
    return srv


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--codespaces", action="store_true", help="also allow this Codespace's forwarded host and port-3000 origin")
    a = ap.parse_args(argv)
    srv = make_server(a.host, a.port, a.codespaces)
    print("luna-6 local GraphQL on http://%s:%d/graphql (loopback only, no key, no network)" % srv.server_address, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
