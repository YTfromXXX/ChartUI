import multiprocessing as mp
import os
import pathlib
import stat
import threading

import pytest

from mobile.nav_core import nav_core as nc
from python_vm_api import nonce_store as ns

ROOT = pathlib.Path(__file__).resolve().parents[2]


def stores(tmp_path):
    return [ns.SqliteNonceStore(tmp_path / "n.sqlite3", ttl_seconds=100), ns.InMemoryNonceStore(ttl_seconds=100)]


def test_a_nonce_is_accepted_once_then_refused(tmp_path):
    for s in stores(tmp_path):
        assert s.check_and_record("nonce-0001", now=1000) is True
        assert s.check_and_record("nonce-0001", now=1001) is False
        assert s.check_and_record("nonce-0001", now=1099) is False
        assert s.check_and_record("nonce-0002", now=1001) is True


def test_a_nonce_can_be_reused_only_after_its_ttl(tmp_path):
    for s in stores(tmp_path):
        s.check_and_record("nonce-ttl-1", now=1000)
        assert s.check_and_record("nonce-ttl-1", now=1099.9) is False
        assert s.check_and_record("nonce-ttl-1", now=1100) is True           # expired exactly at ts + ttl
        assert s.check_and_record("nonce-ttl-1", now=1101) is False


@pytest.mark.parametrize("bad", ["", "short", "x" * 129, "has space1", "semi;colon1", None, 12345678, b"bytes-nonce", "nonce\n0001"])
def test_malformed_nonces_are_refused_and_not_recorded(tmp_path, bad):
    for s in stores(tmp_path):
        assert s.check_and_record(bad, now=1) is False


def test_sqlite_store_persists_across_instances_and_hides_the_raw_nonce(tmp_path):
    p = tmp_path / "keep.sqlite3"
    assert ns.SqliteNonceStore(p, 100).check_and_record("persist-me-01", now=1000) is True
    assert ns.SqliteNonceStore(p, 100).check_and_record("persist-me-01", now=1010) is False       # a new process / restart still refuses it
    assert b"persist-me-01" not in b"".join(f.read_bytes() for f in tmp_path.glob("keep.sqlite3*"))
    if os.name == "posix":
        assert stat.S_IMODE(p.stat().st_mode) == 0o600


def test_concurrent_threads_exactly_one_wins(tmp_path):
    s = ns.SqliteNonceStore(tmp_path / "t.sqlite3", 100)
    results, barrier = [], threading.Barrier(16)

    def go():
        barrier.wait()
        results.append(s.check_and_record("race-nonce-01", now=5000))
    ts = [threading.Thread(target=go) for _ in range(16)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert results.count(True) == 1 and results.count(False) == 15


def _proc(path, q):
    q.put(ns.SqliteNonceStore(path, 100).check_and_record("proc-race-0001", now=7000))


def test_concurrent_processes_exactly_one_wins(tmp_path):
    p, q = tmp_path / "p.sqlite3", mp.get_context("spawn").Queue()
    ns.SqliteNonceStore(p, 100)
    ps = [mp.get_context("spawn").Process(target=_proc, args=(p, q)) for _ in range(6)]
    [x.start() for x in ps]
    [x.join(60) for x in ps]
    got = [q.get(timeout=10) for _ in ps]
    assert got.count(True) == 1 and got.count(False) == 5


def test_expired_rows_are_purged(tmp_path):
    p = tmp_path / "gc.sqlite3"
    s = ns.SqliteNonceStore(p, 10)
    for i in range(5):
        s.check_and_record("gc-nonce-%04d" % i, now=100)
    s.check_and_record("gc-nonce-9999", now=500)
    import sqlite3
    assert sqlite3.connect(str(p)).execute("SELECT COUNT(*) FROM nonces").fetchone()[0] == 1


class FakeRedis:
    def __init__(self):
        self.d = {}

    def set(self, name, value, nx=False, ex=None):
        if nx and name in self.d:
            return None
        self.d[name] = (value, ex)
        return True


def test_redis_slot_uses_set_nx_ex_and_never_stores_the_raw_nonce():
    c = FakeRedis()
    s = ns.RedisNonceStore(c, ttl_seconds=60)
    assert s.check_and_record("redis-nonce-01") is True and s.check_and_record("redis-nonce-01") is False
    (name, (val, ex)), = c.d.items()
    assert name.startswith("nonce:") and "redis-nonce-01" not in name and ex == 60
    assert s.check_and_record("bad nonce") is False
    for impl in (ns.SqliteNonceStore, ns.InMemoryNonceStore, ns.RedisNonceStore):
        assert callable(getattr(impl, "check_and_record"))


def test_accept_request_checks_time_before_recording(tmp_path):
    s = ns.InMemoryNonceStore(100)
    assert ns.accept_request(s, "req-nonce-001", issued_at=1000, now=1030) is True
    assert ns.accept_request(s, "req-nonce-001", issued_at=1000, now=1031) is False          # replay
    assert ns.accept_request(s, "req-nonce-002", issued_at=1000, now=1100) is False          # too old
    assert ns.accept_request(s, "req-nonce-002", issued_at=1100, now=1100) is True           # the refused nonce was not burnt
    assert ns.accept_request(s, "req-nonce-003", issued_at="x", now=1100) is False


def test_a_receipt_is_accepted_once(tmp_path):
    s = ns.SqliteNonceStore(tmp_path / "r.sqlite3", 3600)
    r = nc.make_receipt(nc.simulate(15, 12))
    assert ns.accept_receipt(s, r, now=10) is True and ns.accept_receipt(s, r, now=11) is False
    other = nc.make_receipt(nc.simulate(15, 11))
    assert ns.accept_receipt(s, other, now=12) is True
    assert ns.accept_receipt(s, {}, now=1) is False and ns.accept_receipt(s, None, now=1) is False


def test_database_files_are_git_ignored_and_module_is_offline():
    ig = (ROOT / ".gitignore").read_text()
    assert "*.sqlite3" in ig and "chartui_local/" in ig
    assert ns.DEFAULT_PATH.parent.name == "chartui_local"
    src = pathlib.Path(ns.__file__).read_text(encoding="utf-8")
    for bad in ("socket", "urllib", "requests", "import redis", "subprocess"):
        assert bad not in src, bad
