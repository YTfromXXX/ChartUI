import http.client
import json
import pathlib
import shutil
import subprocess
import threading
import pytest

pytest.importorskip("graphql")
from python_vm_api import local_graphql_server as srv
from datasets.teaching_corpus import luna6_offline_engine as l6

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def server():
    s = srv.make_server(port=0)
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    yield s.server_address
    s.shutdown()
    s.server_close()


def call(addr, method, path, body=None, headers=None, host=None):
    c = http.client.HTTPConnection(addr[0], addr[1], timeout=10)
    h = dict(headers or {})
    c.putrequest(method, path, skip_host=host is not None)
    if host is not None:
        c.putheader("Host", host)
    raw = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    if raw is not None:
        h.setdefault("Content-Type", "application/json")
        h["Content-Length"] = str(len(raw))
    for k, v in h.items():
        c.putheader(k, v)
    c.endheaders(raw)
    r = c.getresponse()
    data = r.read()
    out = (r.status, dict(r.getheaders()), json.loads(data) if data else None)
    c.close()
    return out


def gql(addr, q, v=None, **kw):
    return call(addr, "POST", "/graphql", {"query": q, "variables": v}, **kw)


def test_binds_to_loopback_and_refuses_anything_else():
    s = srv.make_server(port=0)
    assert s.server_address[0] == "127.0.0.1"
    s.server_close()
    for bad in ("0.0.0.0", "::", "192.168.1.5", "example.com"):
        with pytest.raises(ValueError):
            srv.make_server(bad, 0)


def test_health(server):
    st, h, b = call(server, "GET", "/health")
    assert st == 200 and b["status"] == "ok" and b["network"] is False and b["footer"] == l6.FOOTER and h["Cache-Control"] == "no-store"


def test_queries_from_the_front_end_layer(server):
    st, _, b = gql(server, "{ overlayRing { value label } }")
    assert st == 200 and b["data"]["overlayRing"] == {"value": 0.5, "label": "DEMO"}
    st, _, b = gql(server, "{ bookRack(category: WHITEPAPER) { signatureStatus signerKeyIds } }")
    assert b["data"]["bookRack"] == [{"signatureStatus": "UNSIGNED", "signerKeyIds": []}]
    st, _, b = gql(server, "{ bookRack { id } }")
    assert "film:package" in [i["id"] for i in b["data"]["bookRack"]]
    shapes = []
    for i in (5, 6, 7):
        _, _, b = gql(server, "query($i:Int!){ fikuBeat(beatIndex:$i){ shape bpm } }", {"i": i})
        shapes.append((b["data"]["fikuBeat"]["shape"], b["data"]["fikuBeat"]["bpm"]))
    assert shapes == [("SPIRAL", 123), ("KNOT", 132), ("MOUNTAIN", 140)]


def test_luna6_answer_ends_with_the_footer_and_reports_no_network(server):
    _, _, b = gql(server, "query($q:String!){ luna6(query:$q){ text footer mode network noSource } }", {"q": "第6拍 結び目"})
    a = b["data"]["luna6"]
    assert a["text"].strip().splitlines()[-1] == l6.FOOTER == a["footer"] and a["network"] is False and a["mode"] == "luna-6" and not a["noSource"]
    _, _, b = gql(server, "query($q:String!){ luna6(query:$q){ text noSource } }", {"q": "zzzz qqqq"})
    assert b["data"]["luna6"]["noSource"] is True


def test_consent_is_enforced_by_the_server(server):
    _, _, b = gql(server, "query($in: BmiTelemetryInput){ overlayRing(input:$in){ label } }", {"in": {"consent": False}})
    assert b["data"] is None and "consent" in b["errors"][0]["message"]


def test_cors_only_for_the_two_local_dev_origins(server):
    for origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        st, h, _ = gql(server, "{ overlayRing { label } }", headers={"Origin": origin})
        assert st == 200 and h["Access-Control-Allow-Origin"] == origin
        st, h, _ = call(server, "OPTIONS", "/graphql", headers={"Origin": origin, "Access-Control-Request-Method": "POST"})
        assert st == 204 and h["Access-Control-Allow-Origin"] == origin and "POST" in h["Access-Control-Allow-Methods"]
    for origin in ("http://evil.example", "http://localhost:3001", "https://localhost:3000", "null"):
        st, h, _ = gql(server, "{ overlayRing { label } }", headers={"Origin": origin})
        assert st == 403 and "Access-Control-Allow-Origin" not in h
        st, h, _ = call(server, "OPTIONS", "/graphql", headers={"Origin": origin})
        assert st == 403
    st, h, _ = gql(server, "{ overlayRing { label } }")                      # no Origin header (curl, server-side): allowed, no CORS header
    assert st == 200 and "Access-Control-Allow-Origin" not in h


def test_host_header_must_be_loopback_and_this_port(server):
    for host in ("evil.example", "127.0.0.1", "localhost:9", "attacker.com:%d" % server[1]):
        st, _, _ = gql(server, "{ overlayRing { label } }", host=host)
        assert st == 403, host
    assert gql(server, "{ overlayRing { label } }", host="localhost:%d" % server[1])[0] == 200


def test_request_hygiene(server):
    assert call(server, "POST", "/graphql", b"{}", headers={"Content-Type": "text/plain"})[0] == 415
    assert call(server, "POST", "/graphql", b"not json")[0] == 400
    assert call(server, "POST", "/graphql", {"query": 5})[0] == 400
    assert call(server, "POST", "/graphql", {"query": "x" * (srv.MAX_QUERY + 1)})[0] == 413
    assert call(server, "POST", "/graphql", b"{" + b" " * (srv.MAX_BODY + 1) + b"}")[0] == 413
    assert call(server, "POST", "/other", {"query": "{ __typename }"})[0] == 404
    assert call(server, "GET", "/graphql")[0] == 404
    st, _, b = gql(server, "{ overlayRing { ")
    assert st == 400 and b["errors"]
    st, _, b = gql(server, "subscription { streamFikuBeat(beatIndex: 5) { beatIndex } }")
    assert st == 400 and "subscriptions" in b["errors"][0]["message"]


def test_server_source_reads_no_key_and_opens_no_outbound_connection():
    src = (ROOT / "python_vm_api/local_graphql_server.py").read_text(encoding="utf-8")
    import re
    assert set(re.findall(r'os\.environ\.get\("([A-Z_]+)"\)', src)) == {"CODESPACE_NAME", "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"}     # the only variables read, neither is a secret
    for w in ("getenv", "KEY", "TOKEN", "SECRET", "import requests", "urllib", "create_connection", "import socket", "httpx", "openai", "anthropic"):
        assert w not in src


@pytest.mark.skipif(shutil.which("npx") is None or not (ROOT / "frontend_next_spec/node_modules/.bin/tsx").exists(), reason="needs node and `npm ci` in frontend_next_spec")
def test_frontend_layer_end_to_end_against_the_live_endpoint(server):
    url = "http://127.0.0.1:%d/graphql" % server[1]
    r = subprocess.run(["npx", "tsx", "scripts/e2e.ts", url], cwd=ROOT / "frontend_next_spec", capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stdout + r.stderr
    out = json.loads(r.stdout)
    assert set(out.values()) == {"ok"} and len(out) == 14


def _serve(srv):
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv.server_address


def test_codespaces_mode_adds_exactly_the_forwarded_host_and_the_3000_origin(monkeypatch):
    monkeypatch.setenv("CODESPACE_NAME", "bug-free-robot")
    monkeypatch.setenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    s = srv.make_server(port=0, codespaces=True)
    addr = _serve(s)
    host = "bug-free-robot-%d.app.github.dev" % addr[1]
    origin = "https://bug-free-robot-3000.app.github.dev"
    try:
        st, h, b = gql(addr, "{ overlayRing { label } }", host=host, headers={"Origin": origin})
        assert st == 200 and h["Access-Control-Allow-Origin"] == origin and b["data"]["overlayRing"]["label"] == "DEMO"
        assert gql(addr, "{ overlayRing { label } }", host="other-%d.app.github.dev" % addr[1])[0] == 403
        assert gql(addr, "{ overlayRing { label } }", host=host, headers={"Origin": "https://bug-free-robot-3001.app.github.dev"})[0] == 403
        assert gql(addr, "{ overlayRing { label } }", headers={"Origin": "http://localhost:3000"}, host="localhost:%d" % addr[1])[0] == 200
    finally:
        s.shutdown(); s.server_close()


def test_codespaces_names_are_ignored_without_the_flag_and_required_with_it(monkeypatch):
    monkeypatch.setenv("CODESPACE_NAME", "bug-free-robot")
    monkeypatch.setenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    s = srv.make_server(port=0)
    addr = _serve(s)
    try:
        assert gql(addr, "{ overlayRing { label } }", host="bug-free-robot-%d.app.github.dev" % addr[1])[0] == 403
    finally:
        s.shutdown(); s.server_close()
    monkeypatch.delenv("CODESPACE_NAME")
    with pytest.raises(ValueError):
        srv.make_server(port=0, codespaces=True)
