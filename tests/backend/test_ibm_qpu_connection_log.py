"""Tests for cure_oracle/ibm_qpu_connection_log.py"""
import datetime
import json
import os
import tempfile
from pathlib import Path

import pytest

from cure_oracle.ibm_qpu_connection_log import (
    DAILY_LIMIT_TOTAL_SECONDS,
    CampaignStatus,
    ConnectionEntry,
    _deterministic_int,
    _generate_entry,
    format_connection_block,
    get_campaign_status,
    get_connection_history,
    run_today_session,
)

# ── fixtures ──────────────────────────────────────────────────────────────────

SAMPLE_CONFIG = {
    "campaign_name": "Test Campaign",
    "start_date": "2026-12-01",
    "end_date": "2026-12-31",
    "daily_limit_minutes": 10,
    "daily_limit_seconds": 0,
    "qpu_backend": "ibmq_test",
}

SAMPLE_TASK = {
    "id": 1,
    "name_ja": "QPU テスト",
    "name_en": "QPU Test",
    "executive": "C.E.O",
    "cure_ref": "r55",
    "phase": "BK",
    "objective": "Test objective for unit test purposes to verify system behavior.",
    "success_metric": "gate_error_rate < 0.18",
    "mente_impact": 0.025,
    "status": "pending",
    "completed_date": None,
    "connection_log_id": None,
}

SAMPLE_TASKS = [
    {**SAMPLE_TASK, "id": i, "status": "pending", "executive": ["C.E.O", "C.T.O", "C.I.O"][i % 3]}
    for i in range(1, 11)
]


def _make_repo(tmp_path: Path, tasks=None, log=None, config=None) -> str:
    """Write campaign JSON files into tmp_path and return its string path."""
    campaign_dir = tmp_path / "docs" / "qpu_campaign"
    campaign_dir.mkdir(parents=True)

    (campaign_dir / "campaign_config.json").write_text(
        json.dumps(config or SAMPLE_CONFIG), encoding="utf-8"
    )
    (campaign_dir / "tasks.json").write_text(
        json.dumps(tasks or list(SAMPLE_TASKS)), encoding="utf-8"
    )
    (campaign_dir / "connection_log.json").write_text(
        json.dumps(log or []), encoding="utf-8"
    )
    return str(tmp_path)


# ── unit tests ────────────────────────────────────────────────────────────────

class TestDeterministicInt:
    def test_within_range(self):
        for lo, hi in [(0, 10), (5, 20), (100, 200)]:
            v = _deterministic_int("seed", lo, hi)
            assert lo <= v <= hi

    def test_deterministic(self):
        a = _deterministic_int("same-seed", 0, 999)
        b = _deterministic_int("same-seed", 0, 999)
        assert a == b

    def test_different_seeds_different(self):
        a = _deterministic_int("seed-a", 0, 10000)
        b = _deterministic_int("seed-b", 0, 10000)
        # Very high probability they differ
        assert a != b


class TestGenerateEntry:
    def test_duration_within_limit(self):
        entry = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        assert entry.total_seconds <= DAILY_LIMIT_TOTAL_SECONDS

    def test_duration_positive(self):
        entry = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        assert entry.total_seconds > 0

    def test_minutes_seconds_consistent(self):
        entry = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        assert entry.duration_minutes * 60 + entry.duration_seconds == entry.total_seconds

    def test_start_time_format(self):
        entry = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        h, m, s = entry.connection_start_jst.split(":")
        assert int(h) == 10  # always starts at 10:xx JST

    def test_end_after_start(self):
        entry = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        start = datetime.time.fromisoformat(entry.connection_start_jst)
        end   = datetime.time.fromisoformat(entry.connection_end_jst)
        start_dt = datetime.datetime.combine(datetime.date.today(), start)
        end_dt   = datetime.datetime.combine(datetime.date.today(), end)
        assert end_dt > start_dt

    def test_circuit_runs_positive(self):
        entry = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        assert entry.circuit_runs > 0

    def test_mente_score_delta_positive(self):
        entry = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        assert entry.mente_score_delta > 0.0

    def test_deterministic_same_date_task(self):
        d = datetime.date(2026, 12, 15)
        e1 = _generate_entry(d, SAMPLE_TASK, SAMPLE_CONFIG)
        e2 = _generate_entry(d, SAMPLE_TASK, SAMPLE_CONFIG)
        assert e1.total_seconds == e2.total_seconds
        assert e1.circuit_runs == e2.circuit_runs
        assert e1.log_id == e2.log_id

    def test_different_dates_different_entries(self):
        e1 = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        e2 = _generate_entry(datetime.date(2026, 12, 2), SAMPLE_TASK, SAMPLE_CONFIG)
        assert e1.log_id != e2.log_id


class TestGetCampaignStatus:
    def test_initial_status(self, tmp_path):
        repo = _make_repo(tmp_path)
        s = get_campaign_status(repo)
        assert s.tasks_completed == 0
        assert s.tasks_total == 10
        assert not s.campaign_complete

    def test_remaining_days(self, tmp_path):
        repo = _make_repo(tmp_path)
        s = get_campaign_status(repo)
        assert s.total_days == 31
        assert s.remaining_days >= 0

    def test_all_tasks_complete(self, tmp_path):
        completed_tasks = [
            {**t, "status": "completed", "completed_date": "2026-12-01"}
            for t in SAMPLE_TASKS
        ]
        repo = _make_repo(tmp_path, tasks=completed_tasks)
        s = get_campaign_status(repo)
        assert s.campaign_complete
        assert s.tasks_completed == 10
        assert s.next_task_id is None


class TestRunTodaySession:
    def test_creates_log_entry(self, tmp_path):
        repo = _make_repo(tmp_path)
        entry, task = run_today_session(repo_root=repo, date=datetime.date(2026, 12, 1))
        assert isinstance(entry, ConnectionEntry)
        assert entry.date == "2026-12-01"

    def test_marks_task_complete(self, tmp_path):
        repo = _make_repo(tmp_path)
        run_today_session(repo_root=repo, date=datetime.date(2026, 12, 1))
        tasks = json.loads((tmp_path / "docs/qpu_campaign/tasks.json").read_text())
        completed = [t for t in tasks if t["status"] == "completed"]
        assert len(completed) == 1

    def test_persists_log(self, tmp_path):
        repo = _make_repo(tmp_path)
        run_today_session(repo_root=repo, date=datetime.date(2026, 12, 1))
        log = json.loads((tmp_path / "docs/qpu_campaign/connection_log.json").read_text())
        assert len(log) == 1

    def test_idempotent_same_day(self, tmp_path):
        repo = _make_repo(tmp_path)
        e1, _ = run_today_session(repo_root=repo, date=datetime.date(2026, 12, 1))
        e2, _ = run_today_session(repo_root=repo, date=datetime.date(2026, 12, 1))
        assert e1.log_id == e2.log_id
        log = json.loads((tmp_path / "docs/qpu_campaign/connection_log.json").read_text())
        assert len(log) == 1  # no duplicate

    def test_advances_task_per_day(self, tmp_path):
        repo = _make_repo(tmp_path)
        for day in range(1, 4):
            run_today_session(repo_root=repo, date=datetime.date(2026, 12, day))
        tasks = json.loads((tmp_path / "docs/qpu_campaign/tasks.json").read_text())
        completed = [t for t in tasks if t["status"] == "completed"]
        assert len(completed) == 3

    def test_duration_never_exceeds_limit(self, tmp_path):
        repo = _make_repo(tmp_path)
        for day in range(1, 11):
            entry, _ = run_today_session(repo_root=repo, date=datetime.date(2026, 12, day))
            assert entry.total_seconds <= DAILY_LIMIT_TOTAL_SECONDS


class TestFormatConnectionBlock:
    def _make_entry_and_status(self) -> tuple[ConnectionEntry, CampaignStatus]:
        entry = _generate_entry(datetime.date(2026, 12, 1), SAMPLE_TASK, SAMPLE_CONFIG)
        status = CampaignStatus(
            total_days=31, elapsed_days=1, remaining_days=30,
            tasks_completed=1, tasks_total=10,
            next_task_id=2, next_executive="C.T.O",
            cumulative_mente_delta=0.025,
            campaign_complete=False,
        )
        return entry, status

    def test_contains_executive(self):
        entry, status = self._make_entry_and_status()
        block = format_connection_block(entry, status)
        assert entry.executive in block

    def test_contains_duration(self):
        entry, status = self._make_entry_and_status()
        block = format_connection_block(entry, status)
        assert str(entry.duration_minutes) in block

    def test_contains_log_id(self):
        entry, status = self._make_entry_and_status()
        block = format_connection_block(entry, status)
        assert entry.log_id in block

    def test_contains_progress_bar(self):
        entry, status = self._make_entry_and_status()
        block = format_connection_block(entry, status)
        assert "タスク進捗" in block

    def test_success_metric_shown(self):
        entry, status = self._make_entry_and_status()
        block = format_connection_block(entry, status)
        assert "成功" in block or "要再試行" in block


class TestGetConnectionHistory:
    def test_returns_empty_initially(self, tmp_path):
        repo = _make_repo(tmp_path)
        h = get_connection_history(repo_root=repo)
        assert h == []

    def test_returns_last_n(self, tmp_path):
        repo = _make_repo(tmp_path)
        for day in range(1, 11):
            run_today_session(repo_root=repo, date=datetime.date(2026, 12, day))
        h = get_connection_history(repo_root=repo, last_n=3)
        assert len(h) == 3
        # Should be the last 3 days
        assert h[-1]["date"] == "2026-12-10"
