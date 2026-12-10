"""Digest log: an append-only, hash-chained record of what was previewed, sent or refused. It stores digests, sizes and short reasons, NEVER contents.

Each entry holds the hash of the one before it, so editing, deleting or reordering an entry is detected by `verify`. Cutting entries off the end is detected only
if you keep the latest `head()` somewhere else (for example signed and stored apart). Save/load use JSON lines; nothing is written unless you call `save`.
"""
import hashlib, json, time

DECISIONS = ("dry_run", "sent", "refused")
ZERO = "0" * 64


class LogError(ValueError):
    pass


def _canon(o) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()


class DigestLog:
    def __init__(self):
        self.entries: list[dict] = []

    def head(self) -> str:
        return self.entries[-1]["h"] if self.entries else ZERO

    def add(self, now, manifest: dict, decision: str, reason: str = "") -> dict:
        if decision not in DECISIONS:
            raise LogError("unknown decision")
        e = {"i": len(self.entries), "t": int(now or time.time()), "aud": manifest["audience"], "fields": list(manifest["fields"]),
             "bytes": manifest["bytes"], "digest": manifest["digest"], "decision": decision, "reason": str(reason)[:60], "prev": self.head()}
        e["h"] = hashlib.sha256(_canon(e)).hexdigest()
        self.entries.append(e)
        return e

    def save(self, path) -> None:
        with open(path, "w") as f:
            f.writelines(json.dumps(e, sort_keys=True) + "\n" for e in self.entries)

    @classmethod
    def load(cls, path) -> "DigestLog":
        log = cls()
        with open(path) as f:
            log.entries = [json.loads(line) for line in f if line.strip()]
        verify(log.entries)
        return log


def verify(entries: list[dict], expect_head: str | None = None) -> bool:
    prev = ZERO
    for i, e in enumerate(entries):
        body = {k: v for k, v in e.items() if k != "h"}
        if e.get("i") != i or e.get("prev") != prev or hashlib.sha256(_canon(body)).hexdigest() != e.get("h"):
            raise LogError(f"chain broken at entry {i}")
        if set(e) - {"i", "t", "aud", "fields", "bytes", "digest", "decision", "reason", "prev", "h"}:
            raise LogError(f"unexpected key at entry {i}")
        prev = e["h"]
    if expect_head is not None and prev != expect_head:
        raise LogError("head differs: entries were cut off or replaced")
    return True
