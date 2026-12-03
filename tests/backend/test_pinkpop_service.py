"""Tests for PinkPop OS: the cure-oracle systemd service layer."""

from __future__ import annotations

import configparser
import datetime
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pinkpop import DEFAULT_HOST, DEFAULT_PORT, VERSION
from pinkpop.service import create_app, main, validate_environment
from pinkpop.status import JST, build_status

REPO = Path(__file__).resolve().parents[2]
UNIT = REPO / "packaging" / "pinkpop" / "systemd" / "cure-oracle.service"
APP_FILES = REPO / "packaging" / "pinkpop" / "app-files.txt"

VIEWER_TOKEN = "v" * 40
OPERATOR_TOKEN = "o" * 40
GOOD_TOKENS = json.dumps({VIEWER_TOKEN: "viewer", OPERATOR_TOKEN: "operator"})


@pytest.fixture(autouse=True)
def _tokens(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", GOOD_TOKENS)


def _write_campaign(root: Path, log: list[dict], tasks: list[dict]) -> None:
    d = root / "docs" / "qpu_campaign"
    d.mkdir(parents=True)
    (d / "connection_log.json").write_text(json.dumps(log), encoding="utf-8")
    (d / "tasks.json").write_text(json.dumps(tasks), encoding="utf-8")
    (d / "campaign_config.json").write_text(
        json.dumps({"start_date": "2026-12-01", "end_date": "2026-12-31"}), encoding="utf-8"
    )


def _entry(date: str, seconds: int, delta: float, backend: str = "sim") -> dict:
    return {
        "date": date,
        "total_seconds": seconds,
        "mente_score_delta": delta,
        "qpu_backend": backend,
        "success_metric_met": True,
    }


# ── configuration checks (fail closed) ────────────────────────────────────────

class TestValidateEnvironment:
    def test_good_config(self):
        assert validate_environment({"CURE_API_TOKENS": GOOD_TOKENS}) == []

    def test_missing_tokens_rejected(self):
        errors = validate_environment({})
        assert any("CURE_API_TOKENS is not set" in e for e in errors)

    def test_missing_tokens_allowed_in_dev_mode(self):
        assert validate_environment({"PINKPOP_ALLOW_DEV_MODE": "1"}) == []

    @pytest.mark.parametrize("raw", ["not json", "{}", "[]", '"x"'])
    def test_malformed_tokens_rejected(self, raw):
        assert validate_environment({"CURE_API_TOKENS": raw})

    def test_short_token_rejected(self):
        errors = validate_environment({"CURE_API_TOKENS": json.dumps({"short": "viewer"})})
        assert any("shorter than" in e for e in errors)

    def test_unknown_role_rejected(self):
        errors = validate_environment({"CURE_API_TOKENS": json.dumps({"x" * 40: "root"})})
        assert any("unknown role" in e for e in errors)

    def test_remote_bind_rejected_by_default(self):
        errors = validate_environment({"CURE_API_TOKENS": GOOD_TOKENS, "PINKPOP_HOST": "0.0.0.0"})
        assert any("not a loopback" in e for e in errors)

    def test_remote_bind_allowed_with_flag(self):
        env = {"CURE_API_TOKENS": GOOD_TOKENS, "PINKPOP_HOST": "0.0.0.0", "PINKPOP_ALLOW_REMOTE": "1"}
        assert validate_environment(env) == []

    @pytest.mark.parametrize("host", ["127.0.0.1", "::1", "localhost"])
    def test_loopback_hosts_ok(self, host):
        assert validate_environment({"CURE_API_TOKENS": GOOD_TOKENS, "PINKPOP_HOST": host}) == []

    @pytest.mark.parametrize("port", ["abc", "0", "70000"])
    def test_bad_port_rejected(self, port):
        assert validate_environment({"CURE_API_TOKENS": GOOD_TOKENS, "PINKPOP_PORT": port})

    def test_defaults(self):
        assert DEFAULT_HOST == "127.0.0.1"
        assert DEFAULT_PORT == 8739


class TestMainCheck:
    def test_check_ok(self, capsys):
        assert main(["--check"]) == 0
        assert "configuration OK" in capsys.readouterr().out

    def test_check_fails_without_tokens(self, monkeypatch, capsys):
        monkeypatch.delenv("CURE_API_TOKENS")
        assert main(["--check"]) == 2
        assert "config error" in capsys.readouterr().err


# ── status payload ────────────────────────────────────────────────────────────

class TestBuildStatus:
    NOW = datetime.datetime(2026, 12, 3, 12, 0, tzinfo=JST)

    def test_empty_data_root(self, tmp_path):
        status = build_status(tmp_path, now=self.NOW)
        assert status.version == VERSION
        assert status.ibm.available is False
        assert status.ibm.today_seconds == 0
        assert status.mente.cumulative == 0.0
        assert status.mente.progress == 0.0

    def test_with_sessions(self, tmp_path):
        _write_campaign(
            tmp_path,
            log=[_entry("2026-12-02", 500, 0.25), _entry("2026-12-03", 457, 0.5, "ibm_test")],
            tasks=[{"id": 1, "status": "completed", "executive": "C.E.O"},
                   {"id": 2, "status": "pending", "executive": "C.T.O"}],
        )
        status = build_status(tmp_path, now=self.NOW)
        assert status.mente.cumulative == 0.75
        assert status.mente.target == 1.5
        assert status.mente.progress == 0.5
        assert status.ibm.available is True
        assert status.ibm.today_seconds == 457
        assert status.ibm.daily_limit_seconds == 600
        assert status.ibm.last_backend == "ibm_test"
        assert status.ibm.sessions_last_7 == 2
        assert status.ibm.simulated is True
        assert status.campaign.tasks_completed == 1
        assert status.campaign.next_executive == "C.T.O"
        assert status.amagi_bonus == pytest.approx(0.820)

    def test_progress_clipped(self, tmp_path):
        _write_campaign(tmp_path, log=[_entry("2026-12-01", 100, 9.0)], tasks=[])
        assert build_status(tmp_path, now=self.NOW).mente.progress == 1.0


# ── HTTP ──────────────────────────────────────────────────────────────────────

class TestApp:
    @pytest.fixture
    def client(self, tmp_path, monkeypatch):
        monkeypatch.setenv("PINKPOP_DATA_ROOT", str(tmp_path))
        monkeypatch.setenv("CURE_AUDIT_DIR", str(tmp_path / "audit"))
        return TestClient(create_app())

    def test_health(self, client):
        r = client.get("/api/v1/pinkpop/health")
        assert r.status_code == 200
        assert r.json() == {"status": "ok", "os_name": "PinkPop OS", "version": VERSION}

    def test_status_without_token(self, client):
        r = client.get("/api/v1/pinkpop/status")
        assert r.status_code == 200
        assert r.json()["mente"]["target"] == 1.5

    def test_status_rejects_unknown_token(self, client):
        r = client.get("/api/v1/pinkpop/status", headers={"Authorization": "Bearer " + "x" * 40})
        assert r.status_code == 401

    def test_qpu_router_mounted(self):
        schema = TestClient(create_app(enable_docs=True)).get("/openapi.json").json()
        assert "/api/v1/qpu/mente/check" in schema["paths"]
        assert "/api/v1/pinkpop/status" in schema["paths"]

    def test_docs_off_by_default(self, client):
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404

    def test_docs_on_when_enabled(self):
        assert TestClient(create_app(enable_docs=True)).get("/openapi.json").status_code == 200


# ── systemd unit ──────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def unit():
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    parser.read(UNIT, encoding="utf-8")
    return parser


class TestSystemdUnit:
    def test_runs_unprivileged(self, unit):
        svc = unit["Service"]
        assert svc["User"] == "cure-oracle"
        assert svc["NoNewPrivileges"] == "yes"
        assert svc["CapabilityBoundingSet"] == ""

    def test_filesystem_locked_down(self, unit):
        svc = unit["Service"]
        assert svc["ProtectSystem"] == "strict"
        assert svc["ProtectHome"] == "yes"
        assert svc["StateDirectory"] == "cure-oracle"

    def test_config_checked_before_start(self, unit):
        svc = unit["Service"]
        assert svc["ExecStartPre"].endswith("-m pinkpop.service --check")
        assert svc["EnvironmentFile"] == "/etc/pinkpop/cure-oracle.env"

    def test_installed_for_boot(self, unit):
        assert unit["Install"]["WantedBy"] == "multi-user.target"


# ── packaged file set ─────────────────────────────────────────────────────────

def test_shipped_files_are_self_contained(tmp_path):
    """The service must start from only the files build_deb.sh ships."""
    app = tmp_path / "app"
    for line in APP_FILES.read_text(encoding="utf-8").splitlines():
        rel = line.strip()
        if not rel or rel.startswith("#"):
            continue
        src, dst = REPO / rel, app / rel
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    code = (
        "import sys; sys.path[:] = [p for p in sys.path if p not in ('', %r)]; "
        "sys.path.insert(0, %r); "
        "from pinkpop.service import create_app; create_app(); "
        "from cure_oracle.mente import check_mente; "
        "check_mente([{'q': 0.9, 'label': 'A'}]); print('ok')"
    ) % (str(REPO), str(app))
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True,
        env={"PATH": "/usr/bin:/bin", "CURE_AUDIT_DIR": str(tmp_path / "audit")},
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().endswith("ok")


def test_top_level_imports_are_shipped():
    """Every repo-root module cure_oracle imports (even lazily) is in app-files.txt."""
    shipped = {
        line.strip() for line in APP_FILES.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }
    pattern = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][\w]*)", re.MULTILINE)
    needed = set()
    for path in (REPO / "cure_oracle").glob("*.py"):
        for name in pattern.findall(path.read_text(encoding="utf-8")):
            if (REPO / f"{name}.py").is_file():
                needed.add(f"{name}.py")
    assert needed <= shipped, f"missing from app-files.txt: {sorted(needed - shipped)}"
