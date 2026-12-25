"""luna-6 local memory: an append-only JSONL history whose lines are hash-chained.

Each line holds the question, the answer (or only their SHA-256 when store_text=False), a timestamp, the previous line's hash and its own
hash (sha256 of the canonical line without the "hash" field). Editing, deleting, reordering or truncating a line breaks the chain and
`verify()` reports the first bad line. No network, no key. The file lives in `local_memory/` (git-ignored, directory 0700, file 0600).
Limit, stated plainly: a person who can rewrite the whole file can recompute every hash. For stronger evidence, record or sign `head_claim()`
somewhere outside the file (for example a sigma2 signature in a bundle); then any later rewrite no longer matches the recorded head.
"""
import datetime
import hashlib
import json
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "local_memory" / "luna6_history.jsonl"
GENESIS = "0" * 64
KEYS = {"seq", "ts", "mode", "query", "query_sha256", "answer", "answer_sha256", "prev", "hash"}


def _canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def line_hash(entry):
    return _sha(_canon({k: v for k, v in entry.items() if k != "hash"}))


class Luna6Memory:
    def __init__(self, path=DEFAULT_PATH, store_text=True, clock=None):
        self.path = pathlib.Path(path)
        self.store_text = store_text
        self.clock = clock or (lambda: datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))

    # -- reading -------------------------------------------------------------------------------------------
    def _lines(self):
        if not self.path.exists():
            return []
        t = self.path.read_text(encoding="utf-8")
        return t.split("\n")[:-1] if t.endswith("\n") else t.split("\n")

    def entries(self):
        return [json.loads(l) for l in self._lines() if l.strip()]

    def head_claim(self):
        es = self.entries()
        return {"seq": es[-1]["seq"], "hash": es[-1]["hash"]} if es else {"seq": -1, "hash": GENESIS}

    # -- writing -------------------------------------------------------------------------------------------
    def append(self, query, answer, mode="luna-6"):
        v = self.verify()
        if not v["ok"]:
            raise ValueError("history chain is broken at line %s (%s); refusing to append" % (v["bad_index"], v["reason"]))
        head = self.head_claim()
        e = {"seq": head["seq"] + 1, "ts": self.clock(), "mode": mode,
             "query": query if self.store_text else None, "query_sha256": _sha(query),
             "answer": answer if self.store_text else None, "answer_sha256": _sha(answer), "prev": head["hash"]}
        e["hash"] = line_hash(e)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(_canon(e) + "\n")
            f.flush()
            os.fsync(f.fileno())
        return e

    def ask(self, engine, query):
        """Answer with the offline engine and remember the exchange."""
        r = engine.answer(query)
        r["memory"] = self.append(query, r["text"])["hash"]
        return r

    # -- checking ------------------------------------------------------------------------------------------
    def verify(self):
        prev, n = GENESIS, 0
        if not self.path.exists():
            return {"ok": True, "count": 0, "bad_index": None, "reason": None, "head": GENESIS}
        raw = self.path.read_text(encoding="utf-8")
        lines = raw.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        elif lines:
            return {"ok": False, "count": len(lines), "bad_index": len(lines) - 1, "reason": "last line is not terminated (truncated?)", "head": prev}
        for i, l in enumerate(lines):
            try:
                e = json.loads(l)
            except ValueError:
                return {"ok": False, "count": i, "bad_index": i, "reason": "not valid JSON", "head": prev}
            if not isinstance(e, dict) or set(e) != KEYS:
                return {"ok": False, "count": i, "bad_index": i, "reason": "unexpected fields", "head": prev}
            if e["seq"] != i:
                return {"ok": False, "count": i, "bad_index": i, "reason": "sequence number out of order (line removed or reordered)", "head": prev}
            if e["prev"] != prev:
                return {"ok": False, "count": i, "bad_index": i, "reason": "previous hash does not match", "head": prev}
            if e["hash"] != line_hash(e):
                return {"ok": False, "count": i, "bad_index": i, "reason": "line content was changed", "head": prev}
            if e["query"] is not None and _sha(e["query"]) != e["query_sha256"] or e["answer"] is not None and _sha(e["answer"]) != e["answer_sha256"]:
                return {"ok": False, "count": i, "bad_index": i, "reason": "stored text does not match its hash", "head": prev}
            prev, n = e["hash"], n + 1
        return {"ok": True, "count": n, "bad_index": None, "reason": None, "head": prev}
