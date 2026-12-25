import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import pytest

from python_vm_api import db_analytics as dba

ROOT = pathlib.Path(__file__).resolve().parents[2]
OK_LINE = "[auto_play] mode=luna-6_offline api_spend=0 status=SIMULATED_OK"


def run_loop(out, env=None):
    e = {k: v for k, v in os.environ.items() if k not in ("GEMINI_FLASH_API_KEY", "CANDY_MODE")}
    e.update(env or {})
    return subprocess.run([sys.executable, str(ROOT / "tools/auto_play_loop.py"), "--out", str(out)], capture_output=True, text=True, env=e, cwd=ROOT, timeout=120)


def test_cycle_is_ok_deterministic_and_last_line_is_the_summary(tmp_path):
    a, b = run_loop(tmp_path / "a"), run_loop(tmp_path / "b")
    assert a.returncode == 0 and a.stdout.strip().splitlines()[-1] == OK_LINE
    sha = lambda r: re.search(r"sha256=([0-9a-f]{64})", r.stdout).group(1)
    assert sha(a) == sha(b) == hashlib.sha256((tmp_path / "a/auto_play.receipt").read_bytes()).hexdigest()
    assert re.search(r"memory head seq=0 hash=[0-9a-f]{64}", a.stdout) and "doors (offline view)" in a.stdout
    assert (tmp_path / "a/auto_play_history.jsonl").read_text() == (tmp_path / "b/auto_play_history.jsonl").read_text()
    assert "DUAL_SIGNED" not in a.stdout + (tmp_path / "a/auto_play.receipt").read_text()


def test_a_provider_key_in_the_environment_is_never_used_or_echoed(tmp_path):
    r = run_loop(tmp_path / "k", {"GEMINI_FLASH_API_KEY": "SECRETVALUE-xyz-987654321"})
    assert r.returncode == 0 and r.stdout.strip().splitlines()[-1] == OK_LINE and "SECRETVALUE" not in r.stdout + r.stderr
    assert "SECRETVALUE" not in "".join(p.read_text() for p in (tmp_path / "k").iterdir())


@pytest.mark.parametrize("mode", ["AUTO", "PROVIDER", "online"])
def test_any_mode_but_offline_is_refused(tmp_path, mode):
    r = run_loop(tmp_path / "m", {"CANDY_MODE": mode})
    assert r.returncode == 2 and "status=SIMULATED_OK" not in r.stdout and r.stdout.strip().endswith("status=FAILED")


def test_script_is_offline_by_construction():
    src = (ROOT / "tools/auto_play_loop.py").read_text()
    for bad in ("urllib", "requests", "http.client", "subprocess", "set_transport("):
        assert bad not in src.replace("candy.set_transport(None)", ""), bad
    assert "_block_network()" in src and "OFFLINE" in src


# ---- analytics ---------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def played(tmp_path_factory):
    out = tmp_path_factory.mktemp("play")
    assert run_loop(out).returncode == 0
    return out


def test_report_sections_and_numbers(played):
    r = dba.report("sqlite", played, played / "auto_play_history.jsonl")
    assert r["backend"] == "sqlite" and r["format"] == "db-analytics/1"
    assert r["speaker_mass"][0]["speaker"] == "ルナ" and sum(x["lines"] for x in r["speaker_mass"]) == 15
    masses = [c["total_mass"] for c in r["channel_mass"]]
    assert len(masses) == 19 and masses == sorted(masses, reverse=True) and masses[0] > 0 and masses[-1] == 0
    assert all(c["channels_sharing_category"] >= 1 for c in r["channel_mass"])
    assert {d["door_state"]: d["channels"] for d in r["door_counts_online"]} == {"AVAILABLE": 15, "NO_ENTRY": 1, "ZZZ": 3}
    assert sum(d["channels"] for d in r["door_counts_offline"]) == 19
    ri = r["receipt_integrity"]
    assert len(ri) == 1 and ri[0]["frames"] == ri[0]["frames_in_table"] == 300 and ri[0]["verified"] == 1 and ri[0]["unlocked_while_driving"] == 0 and ri[0]["locked_frames"] > 0
    assert r["history_chain"]["ok"] and r["history_chain"]["count"] == 1 and r["history_modes"] == [{"mode": "luna-6", "entries": 1}]
    assert "仮" in r["provisional"] and "not split" in r["provisional"]


def test_empty_inputs_give_empty_sections(tmp_path):
    r = dba.report("sqlite", tmp_path / "nothing", tmp_path / "none.jsonl")
    assert r["receipt_integrity"] == [] and r["history_modes"] == [] and r["history_chain"]["count"] == 0 and len(r["channel_mass"]) == 19


def test_tampered_receipt_shows_up_as_unverified(played, tmp_path):
    p = json.loads((played / "auto_play.receipt").read_text())
    p["entries"][100]["x_mm"] += 1
    (tmp_path / "bad.receipt").write_text(json.dumps(p))
    (tmp_path / "junk.receipt").write_text("not json")
    r = dba.report("sqlite", tmp_path, tmp_path / "none.jsonl")
    assert {x["receipt_id"]: x["verified"] for x in r["receipt_integrity"]} == {"bad.receipt": 0, "junk.receipt": 0}


def test_duckdb_and_sqlite_agree_when_duckdb_is_installed(played):
    pytest.importorskip("duckdb")
    a = dba.report("sqlite", played, played / "auto_play_history.jsonl")
    b = dba.report("duckdb", played, played / "auto_play_history.jsonl")
    assert b["backend"] == "duckdb"
    for k in dba.QUERIES:
        assert a[k] == b[k], k


def test_auto_backend_falls_back_to_sqlite_without_duckdb(monkeypatch):
    monkeypatch.setitem(sys.modules, "duckdb", None)                          # makes `import duckdb` raise ImportError
    assert dba.connect("auto")[0] == "sqlite"
    with pytest.raises(ImportError):
        dba.connect("duckdb")


def test_queries_are_portable_and_bigquery_text_is_prefixed():
    for name, q in dba.QUERIES.items():
        assert q.startswith("SELECT") and "PRAGMA" not in q and "::" not in q and "QUALIFY" not in q, name
    q = dba.bigquery(dba.QUERIES["channel_mass"], "chartui")
    assert "FROM `chartui.channels` c" in q and "LEFT JOIN `chartui.items` i" in q and "FROM `chartui.channels` c2" in q
    assert "FROM channels" not in q and "JOIN items" not in q


def test_cli_writes_the_report(played, tmp_path):
    out = tmp_path / "r.json"
    r = subprocess.run([sys.executable, str(ROOT / "python_vm_api/db_analytics.py"), "--out", str(out), "--receipts", str(played), "--history", str(played / "auto_play_history.jsonl")],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0 and r.stdout.startswith("[db_analytics] backend=") and json.loads(out.read_text())["format"] == "db-analytics/1"


# ---- workflow ----------------------------------------------------------------------------------------------------------
def test_workflow_is_offline_secret_free_and_keeps_artifacts():
    yaml = pytest.importorskip("yaml")
    text = (ROOT / ".github/workflows/auto_play_loop.yml").read_text()
    wf = yaml.safe_load(text)
    on = wf.get("on", wf.get(True))
    assert "schedule" in on and "workflow_dispatch" in on and on["schedule"][0]["cron"]
    assert wf["permissions"] == {"contents": "read"}
    assert "secrets." not in text and "pull_request_target" not in text and "GEMINI" not in text
    job = wf["jobs"]["auto-play"]
    assert job["env"] == {"CANDY_MODE": "OFFLINE"} and job["timeout-minutes"] <= 30
    runs = "\n".join(s.get("run", "") for s in job["steps"])
    assert "python tools/auto_play_loop.py" in runs and "python python_vm_api/db_analytics.py" in runs and "requirements-ci.txt" in runs
    up = next(s for s in job["steps"] if s.get("uses", "").startswith("actions/upload-artifact@v"))
    assert "auto_play.receipt" in up["with"]["path"] and "db_report.json" in up["with"]["path"] and up["with"]["if-no-files-found"] == "error"
    assert all(re.match(r"^actions/[a-z-]+@v\d+$", s["uses"]) for s in job["steps"] if "uses" in s)
