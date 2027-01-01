import base64
import hashlib
import http.client
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import threading
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, NS / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ml, sv, bs = load("make_lite.py", "make_lite"), load("gui/serve.py", "serve"), load("gui/build_single.py", "build_single")


def test_the_lite_bundle_is_small_complete_and_has_no_tests_deploy_templates_or_secrets(tmp_path):
    r = ml.build(str(tmp_path / "lite.tgz"))
    assert r["files"] == 14 and r["bytes"] < ml.MAX_BYTES and r["tgz_bytes"] < 200_000
    with tarfile.open(tmp_path / "lite.tgz") as tf:
        names = tf.getnames()
    assert all(n.startswith("nurse_station_lite/") for n in names) and len(names) == 14
    for must in ("README.md", "prewriting.py", "gui/console_single.html", "gui/serve.py", "gui/index.html", "play/ch7_prewriting.json", "deck/deck_plan.json", "docs/research/venetian_solitaire_ledger.json"):
        assert "nurse_station_lite/" + must in names, must
    for bad in ("tests", "deploy", "worker", "unity", "monitor", ".env", "sigkey", "departments", "personas"):
        assert not [n for n in names if bad in n], bad
    assert json.loads(tarfile.open(tmp_path / "lite.tgz").extractfile("nurse_station_lite/play/ch7_prewriting.json").read())["rounds"] == 4
    assert ml.build(str(tmp_path / "again.tgz"))["sha256"] == r["sha256"]                      # deterministic


def test_the_secret_and_address_scan_refuses_suspicious_text():
    samples = ["name at a" + chr(64) + "example.com", "ghp_" + "a" * 36, "sk-" + "b" * 24, "-" * 5 + "BEGIN PRIVATE KEY" + "-" * 5, "AKIA" + "A" * 16]
    for s in samples:
        assert any(p.search(s) for p in ml.SECRETISH), s
    assert not any(p.search("plain text about a card table") for p in ml.SECRETISH)


def test_the_unpacked_lite_folder_runs_the_interview_and_rebuilds_the_single_file_identically(tmp_path):
    ml.build(str(tmp_path / "lite.tgz"))
    with tarfile.open(tmp_path / "lite.tgz") as tf:
        tf.extractall(tmp_path, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    lite = tmp_path / "nurse_station_lite"
    r = subprocess.run([sys.executable, "-I", "prewriting.py"], cwd=lite, input="2\nq\n", capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "[1 / 4]" in r.stdout and "赤いイスタンブール" in r.stdout and "書き出し済み: ch1、ch2、ch3、ch4、ch5、ch6" in r.stdout
    before = (lite / "gui/console_single.html").read_bytes()
    subprocess.run([sys.executable, "-I", "gui/build_single.py"], cwd=lite, check=True, capture_output=True, timeout=60)
    assert (lite / "gui/console_single.html").read_bytes() == before
    assert sorted(p.name for p in lite.iterdir()) == ["README.md", "deck", "docs", "gui", "play", "prewriting.py"] and not list(tmp_path.glob("memo*"))       # nothing else was written


def test_the_preview_server_is_loopback_only_no_store_and_serves_only_design_files():
    with pytest.raises(ValueError):
        sv.make_server(0, host="0.0.0.0")
    with pytest.raises(ValueError):
        sv.make_server(0, host="192.168.1.5")
    srv = sv.make_server(0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request("GET", "/")
        r = c.getresponse()
        body = r.read()
        assert r.status == 200 and r.getheader("Cache-Control") == "no-store" and r.getheader("X-Content-Type-Options") == "nosniff" and b"<title>Nurse station console" in body
        for path, code in (("/style.css", 200), ("/console.js", 200), ("/demo_data.js", 200), ("/serve.py", 404), ("/build_single.py", 404), ("/../prewriting.py", 404)):
            c.request("GET", path)
            rr = c.getresponse()
            rr.read()
            assert rr.status == code, path
        c.request("POST", "/", body="x")
        rr = c.getresponse()
        rr.read()
        assert rr.status == 405
    finally:
        srv.shutdown()
        srv.server_close()
    assert "loopback only" in sv.__doc__ or "loopback" in sv.__doc__


def test_single_file_console_is_current_self_contained_and_pinned_by_hashes():
    text = (NS / "gui/console_single.html").read_text(encoding="utf-8")
    assert text == bs.build()
    script = re.search(r"<script>(.*?)</script>", text, re.S).group(1)
    style = re.search(r"<style>(.*?)</style>", text, re.S).group(1)
    h = lambda x: "sha256-" + base64.b64encode(hashlib.sha256(x.encode("utf-8")).digest()).decode()
    csp = re.search(r'content="(default-src[^"]*)"', text).group(1)
    assert "script-src '%s'" % h(script) in csp and "style-src '%s'" % h(style) in csp and csp.startswith("default-src 'none'") and "form-action 'none'" in csp
    assert not re.search(r"^\s*(import|export)\s", script, flags=re.M) and 'src="' not in text.replace('src="data:', "") and "href=" not in text
    plain = script.replace("http://www.w3.org/2000/svg", "")                                 # the SVG namespace is a constant, not a request
    for bad in ("fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "innerHTML", "eval(", "new Function", "http://", "https://"):
        assert bad not in plain, bad
    assert "PLAY" in script and "validatePaperStage" in script and "renderStage2" in script


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_single_file_console_works_from_file_url_with_no_requests_and_no_errors(tmp_path):
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1100,height:900}});const e=[],f=[];
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text())});p.on('request',r=>{if(!r.url().startsWith('file://')&&!r.url().startsWith('data:'))f.push(r.url())});
await p.goto('file://%s',{waitUntil:'networkidle'});const h0=await p.innerText('#titleCall');await p.click('#gemBlue');const g=await p.innerText('#sideGem');await p.click('#psNext');const act=await p.innerText('#psAct');
await p.fill('#titleIn','x');const side=await p.innerText('#sideTitle');await p.fill('#cmIn','<img src=x onerror=alert(1)>');await p.click('#cmAdd');const imgs=await p.locator('img').count();
console.log(JSON.stringify({e,f,h0,g,act,side,imgs,rooms:await p.locator('.room').count()}));await b.close();})()""" % str(NS / "gui/console_single.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["e"] == [] and o["f"] == [] and o["imgs"] == 0 and o["g"] == "gemBlue" and o["h0"] == "知識旅行 — 医者と批評家" and "承" in o["act"] and o["side"] == "知識旅行 — x" and o["rooms"] >= 5


def test_the_frontend_only_bundle_has_the_screen_and_no_data_tools(tmp_path):
    r = ml.build(str(tmp_path / "fe.tgz"), frontend=True)
    with tarfile.open(tmp_path / "fe.tgz") as tf:
        names = sorted(n.split("/", 1)[1] for n in tf.getnames())
    assert r["files"] == 8 and names == sorted(["README.md"] + ml.FRONTEND) and r["tgz_bytes"] < 60_000
    assert not [n for n in names if n.startswith(("play/", "deck/", "docs/")) or n == "prewriting.py"]
