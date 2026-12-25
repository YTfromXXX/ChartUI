"""NonceStore: refuse a request or receipt that has been seen before (replay protection).

`NonceStoreProtocol` is the one-method interface. Backends:
- SqliteNonceStore (standard, standard library only): one local file, atomic across threads and processes (a UNIQUE key plus BEGIN IMMEDIATE).
- InMemoryNonceStore: tests and single-process demos.
- RedisNonceStore: the swap-in slot. It takes any client with redis-py's `set(name, value, nx=True, ex=ttl)`; no Redis package is imported here.
A nonce is accepted once; it stays refused until its TTL has passed (after which it is forgotten, so TTL must exceed the largest clock skew you accept).
Nothing here touches the network.
"""
import hashlib
import pathlib
import re
import sqlite3
import threading
import time
from typing import Optional, Protocol

NONCE = re.compile(r"^[A-Za-z0-9_.:-]{8,128}$")
DEFAULT_PATH = pathlib.Path(__file__).resolve().parents[1] / "chartui_local" / "nonce_store.sqlite3"      # git-ignored


class NonceStoreProtocol(Protocol):
    def check_and_record(self, nonce: str, now: Optional[float] = None) -> bool:
        """True exactly once per live nonce (and records it); False for a reused, malformed or empty nonce."""


def _key(nonce):
    return hashlib.sha256(nonce.encode("utf-8")).hexdigest()           # the raw nonce is not stored


class SqliteNonceStore:
    def __init__(self, path=DEFAULT_PATH, ttl_seconds=300):
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self.path, self.ttl = pathlib.Path(path), ttl_seconds
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS nonces (k TEXT PRIMARY KEY, expires REAL NOT NULL)")
            c.execute("CREATE INDEX IF NOT EXISTS nonces_expires ON nonces (expires)")
        try:
            self.path.chmod(0o600)
        except OSError:
            pass

    def _conn(self):
        c = sqlite3.connect(str(self.path), timeout=30, isolation_level=None)       # autocommit; we open transactions explicitly
        c.execute("PRAGMA journal_mode=WAL")
        return _Closing(c)

    def check_and_record(self, nonce, now=None):
        if not isinstance(nonce, str) or not NONCE.match(nonce):
            return False
        ts = time.time() if now is None else float(now)
        with self._lock, self._conn() as c:
            c.execute("BEGIN IMMEDIATE")                                              # one writer at a time, across processes too
            try:
                c.execute("DELETE FROM nonces WHERE expires <= ?", (ts,))
                c.execute("INSERT INTO nonces (k, expires) VALUES (?, ?)", (_key(nonce), ts + self.ttl))
                c.execute("COMMIT")
                return True
            except sqlite3.IntegrityError:
                c.execute("ROLLBACK")
                return False
            except BaseException:
                c.execute("ROLLBACK")
                raise


class _Closing:
    def __init__(self, c):
        self.c = c

    def __enter__(self):
        return self.c

    def __exit__(self, *a):
        self.c.close()


class InMemoryNonceStore:
    def __init__(self, ttl_seconds=300):
        self.ttl, self._seen, self._lock = ttl_seconds, {}, threading.Lock()

    def check_and_record(self, nonce, now=None):
        if not isinstance(nonce, str) or not NONCE.match(nonce):
            return False
        ts = time.time() if now is None else float(now)
        with self._lock:
            self._seen = {k: e for k, e in self._seen.items() if e > ts}
            k = _key(nonce)
            if k in self._seen:
                return False
            self._seen[k] = ts + self.ttl
            return True


class RedisNonceStore:
    """SET key 1 NX EX ttl is atomic in Redis. `client` is any object with redis-py's set(); the caller builds and owns the connection."""

    def __init__(self, client, ttl_seconds=300, prefix="nonce:"):
        self.client, self.ttl, self.prefix = client, int(ttl_seconds), prefix

    def check_and_record(self, nonce, now=None):
        if not isinstance(nonce, str) or not NONCE.match(nonce):
            return False
        return bool(self.client.set(self.prefix + _key(nonce), "1", nx=True, ex=self.ttl))


def accept_request(store, nonce, issued_at, now=None, max_skew_seconds=60):
    """A request is fresh (issued within the allowed skew) AND its nonce is new. The nonce is only recorded when the time check passes."""
    ts = time.time() if now is None else float(now)
    if not isinstance(issued_at, (int, float)) or abs(ts - issued_at) > max_skew_seconds:
        return False
    return store.check_and_record(nonce, ts)


def accept_receipt(store, receipt, now=None):
    """A .receipt is accepted once: its head hash (which commits to every frame) is the nonce."""
    head = receipt.get("head") if isinstance(receipt, dict) else None
    return isinstance(head, str) and store.check_and_record("receipt:" + head[:64], now)
