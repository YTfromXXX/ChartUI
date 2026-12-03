"""Tests for the PinkPop MENTE GNOME Shell extension (desktop/gnome-shell)."""

from __future__ import annotations

import json
import re
import shutil
import socket
import subprocess
import threading
import time
import zipfile
from pathlib import Path

import pytest

from pinkpop import DEFAULT_HOST, DEFAULT_PORT

REPO = Path(__file__).resolve().parents[2]
UUID = "pinkpop-mente@pinkpop.os"
EXT = REPO / "desktop" / "gnome-shell" / UUID
GJS_TESTS = REPO / "desktop" / "gnome-shell" / "tests"
JS_FILES = ["extension.js", "http.js", "view.js"]

needs_gjs = pytest.mark.skipif(shutil.which("gjs") is None, reason="gjs not installed")


@pytest.fixture(autouse=True)
def _tokens(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", json.dumps({"t" * 40: "viewer"}))


def _src(name: str) -> str:
    return (EXT / name).read_text(encoding="utf-8")


# ── static checks ─────────────────────────────────────────────────────────────

class TestStatic:
    def test_metadata(self):
        meta = json.loads(_src("metadata.json"))
        assert meta["uuid"] == UUID == EXT.name
        assert "42" in meta["shell-version"]          # Pop!_OS 22.04
        assert all(int(v) < 45 for v in meta["shell-version"])  # legacy imports only

    @pytest.mark.parametrize("name", JS_FILES)
    def test_legacy_module_syntax(self, name):
        """GNOME 42–44 cannot load ES modules."""
        src = _src(name)
        assert not re.search(r"^\s*(import|export)\s", src, re.MULTILINE)

    @pytest.mark.parametrize("name", JS_FILES)
    def test_no_markup(self, name):
        """API text is set as plain text, never parsed as Pango markup."""
        assert "markup" not in _src(name)

    def test_reads_local_status_endpoint_only(self):
        urls = set(re.findall(r"https?://[^'\"\s]+", _src("extension.js")))
        assert urls == {f"http://{DEFAULT_HOST}:{DEFAULT_PORT}/api/v1/pinkpop/status"}
        assert "POST" not in _src("http.js")

    def test_bar_width_matches_stylesheet(self):
        js = int(re.search(r"BAR_WIDTH = (\d+)", _src("extension.js")).group(1))
        css = re.search(r"\.pinkpop-bar-track\s*\{[^}]*width:\s*(\d+)px", _src("stylesheet.css"))
        assert css and int(css.group(1)) == js

    def test_theme_colours(self):
        css = _src("stylesheet.css").lower()
        for colour in ("#ff69b4", "#00c8c0", "#f5c518"):
            assert colour in css

    def test_cleanup_on_destroy(self):
        src = _src("extension.js")
        destroy = src[src.index("destroy() {"):]
        for call in ("GLib.source_remove", "_cancellable.cancel()", "_session.abort()"):
            assert call in destroy

    @pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
    @pytest.mark.parametrize("name", JS_FILES)
    def test_js_syntax(self, name):
        proc = subprocess.run(["node", "--check", str(EXT / name)], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr


# ── gjs: view logic and live HTTP ─────────────────────────────────────────────

def _gjs(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["gjs", *args], capture_output=True, text=True, timeout=30,
        env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
    )


@needs_gjs
def test_view_unit_tests_under_gjs():
    proc = _gjs(str(GJS_TESTS / "view_test.js"), str(EXT))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "all passed" in proc.stdout


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live_service(tmp_path, monkeypatch):
    import uvicorn
    from pinkpop.service import create_app

    monkeypatch.setenv("PINKPOP_DATA_ROOT", str(REPO))
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}/api/v1/pinkpop/status"
    server.should_exit = True
    thread.join(timeout=5)


@needs_gjs
def test_http_fetch_from_live_service(live_service):
    proc = _gjs(str(GJS_TESTS / "http_probe.js"), str(EXT), live_service)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    view = json.loads(proc.stdout)
    assert view["panel"]["text"].startswith("MENTE ")
    assert view["menu"]["header"].startswith("PinkPop OS")
    assert "模擬データ" in view["menu"]["sections"][1]["title"]


@needs_gjs
def test_http_fetch_offline():
    url = f"http://127.0.0.1:{_free_port()}/api/v1/pinkpop/status"
    proc = _gjs(str(GJS_TESTS / "http_probe.js"), str(EXT), url)
    assert proc.returncode == 1
    assert "error" in json.loads(proc.stdout)


# ── packaging ─────────────────────────────────────────────────────────────────

def test_build_zip(tmp_path):
    proc = subprocess.run(
        ["bash", str(REPO / "packaging" / "pinkpop" / "build_gnome_extension.sh")],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    zpath = REPO / "dist" / f"{UUID}.shell-extension.zip"
    with zipfile.ZipFile(zpath) as z:
        assert sorted(z.namelist()) == sorted(
            ["metadata.json", "extension.js", "http.js", "view.js", "stylesheet.css"]
        )
