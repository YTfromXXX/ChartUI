#!/usr/bin/env python3
"""Tally and request-handling core for the music-genre ballot (docs/voting_design.md). Standard library only; no network, no files (except export_results), no logging of who called.
Hosting-independent: VoteService.handle() takes (method, path, body bytes, headers, caller key, time) and returns (status, JSON-able dict). A real host (Cloudflare Worker, Cloud Run, Lambda) would wrap it, or port it; none is chosen or deployed.
NOT implemented here, on purpose: the production check that a request comes from a genuine app instance (Apple's App Attest details are unverified and the host is undecided). The default verifier REFUSES everything; DevVerifier accepts 'dev:<id>' and is for local tests only.
State is in memory only. Nothing personal is kept: no IP, no device id; the de-duplication token is a one-way value that changes every week and is purged 7 days after the week ends.
Defaults follow the design (20 voters minimum, weekly, Borda 3-2-1); they are parameters until the owner decides.
"""
import datetime
import hashlib
import hmac
import importlib.util
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent


def _ep():
    sp = importlib.util.spec_from_file_location("era_play", HERE / "era_play.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


_e = _ep()
GENRES, DECADES = list(_e.GENRES), list(_e.DECADES)
BALLOT_ID = "music_top3"
WEIGHTS = (3, 2, 1)
K_MIN = 20
MAX_BODY = 1024
PURGE_DAYS_AFTER_PERIOD = 7
RATE_LIMIT, RATE_WINDOW_S = 10, 60
WORDING = "このアプリの投票者の結果です。世の中全体の人気ではありません。"
PERIOD_RE = re.compile(r"(\d{4})-W(\d{2})")
DEV_KEY = re.compile(r"dev:([A-Za-z0-9_-]{1,64})")


def period_of(d):
    y, w, _ = d.isocalendar()
    return "%04d-W%02d" % (y, w)


def period_end(period):
    """The Sunday that ends the ISO week, or ValueError for an impossible period (such as week 53 of a year that has 52)."""
    m = PERIOD_RE.fullmatch(period)
    if not m:
        raise ValueError("bad period")
    return datetime.date.fromisocalendar(int(m.group(1)), int(m.group(2)), 7)


def validate_ballot(raw):
    """(ok, code, ballot). Codes: too_large, bad_json, bad_shape, bad_ballot, bad_period, bad_decade, bad_genres."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > MAX_BODY:
        return False, "too_large", None
    try:
        b = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False, "bad_json", None
    if not isinstance(b, dict) or set(b) != {"ballot", "period", "decade", "genres"}:
        return False, "bad_shape", None                                           # no extra field can smuggle an identifier in
    if b["ballot"] != BALLOT_ID:
        return False, "bad_ballot", None
    if not isinstance(b["period"], str):
        return False, "bad_period", None
    try:
        period_end(b["period"])
    except ValueError:
        return False, "bad_period", None
    if b["decade"] not in DECADES:
        return False, "bad_decade", None
    g = b["genres"]
    if not isinstance(g, list) or not 1 <= len(g) <= 3 or any(not isinstance(x, str) or x not in GENRES for x in g) or len(set(g)) != len(g):
        return False, "bad_genres", None
    return True, "ok", {"ballot": b["ballot"], "period": b["period"], "decade": b["decade"], "genres": list(g)}


class Tally:
    """Counts only: per (period, decade) the number of voters and, per genre, the Borda score and the number of first places. Individual ballots are not kept."""

    def __init__(self, k_min=K_MIN):
        self.k_min = k_min
        self.cells = {}

    def add(self, ballot):
        c = self.cells.setdefault((ballot["period"], ballot["decade"]), {"voters": 0, "scores": {}, "firsts": {}})
        c["voters"] += 1
        for w, g in zip(WEIGHTS, ballot["genres"]):
            c["scores"][g] = c["scores"].get(g, 0) + w
        c["firsts"][ballot["genres"][0]] = c["firsts"].get(ballot["genres"][0], 0) + 1

    def ranking(self, period, decade):
        c = self.cells.get((period, decade))
        if not c:
            return []
        order = sorted(c["scores"], key=lambda g: (-c["scores"][g], -c["firsts"].get(g, 0), GENRES.index(g)))
        return order[:3]

    def publish(self, period):
        """The public document: rank order of the top 3 per decade, only where there are at least k_min voters. No scores, no counts."""
        rows = []
        for d in DECADES:
            c = self.cells.get((period, d))
            if c and c["voters"] >= self.k_min:
                rows.append({"decade": d, "published": True, "top3": self.ranking(period, d), "voters": "%d以上" % self.k_min})
            else:
                rows.append({"decade": d, "published": False})
        return {"format": "vote-results/1", "isProvisional": True, "ballot": BALLOT_ID, "period": period, "minimum_voters": self.k_min, "wording": WORDING, "decades": rows}

    def drop_before(self, periods_to_keep):
        self.cells = {k: v for k, v in self.cells.items() if k[0] in periods_to_keep}


class Dedupe:
    """One vote per app instance per period without remembering who: a one-way value from a master secret, the period and the instance key. Purged 7 days after the period ends."""

    def __init__(self, master):
        if not isinstance(master, (bytes, bytearray)) or len(master) < 16:
            raise ValueError("the master secret must be at least 16 bytes")
        self._master = bytes(master)
        self.seen = {}

    def token(self, key_id, period):
        per_period = hmac.new(self._master, b"period:" + period.encode(), hashlib.sha256).digest()
        return hmac.new(per_period, key_id.encode(), hashlib.sha256).hexdigest()

    def first_time(self, key_id, period):
        t = self.token(key_id, period)
        s = self.seen.setdefault(period, set())
        if t in s:
            return False
        s.add(t)
        return True

    def purge(self, today):
        gone = [p for p in self.seen if period_end(p) + datetime.timedelta(days=PURGE_DAYS_AFTER_PERIOD) < today]
        for p in gone:
            del self.seen[p]
        return gone


class RateLimiter:
    """In memory only. Callers are held as a hash, for one window."""

    def __init__(self, limit=RATE_LIMIT, window_s=RATE_WINDOW_S):
        self.limit, self.window, self.buckets = limit, window_s, {}

    def allow(self, caller, now_s):
        k = hashlib.sha256(caller.encode()).hexdigest()[:16]
        start, n = self.buckets.get(k, (now_s, 0))
        if now_s - start >= self.window:
            start, n = now_s, 0
        if n >= self.limit:
            self.buckets[k] = (start, n)
            return False
        self.buckets[k] = (start, n + 1)
        for kk in [kk for kk, (s, _) in self.buckets.items() if now_s - s >= self.window]:
            del self.buckets[kk]
        return True


class RefusingVerifier:
    """The default: no request passes. A production verifier (a real app-instance check) is NOT implemented here."""

    def verify(self, header_value):
        return None


class DevVerifier:
    """For local tests only: accepts 'dev:<id>' and returns the id."""

    def verify(self, header_value):
        m = DEV_KEY.fullmatch(header_value or "")
        return m.group(1) if m else None


class VoteService:
    def __init__(self, tally, dedupe, verifier, limiter):
        self.tally, self.dedupe, self.verifier, self.limiter = tally, dedupe, verifier, limiter

    def handle(self, method, path, body, headers, caller, now):
        """(status, dict). `now` is a datetime; `caller` is used only for the short in-memory rate limit and is never stored in the clear."""
        if not self.limiter.allow(caller, now.timestamp()):
            return 429, {"error": "rate_limited"}
        if path == "/v1/ballots":
            if method != "POST":
                return 405, {"error": "method_not_allowed"}
            ok, code, ballot = validate_ballot(body)
            if not ok:
                return 400, {"error": code}
            key = self.verifier.verify((headers or {}).get("x-attestation"))
            if key is None:
                return 403, {"error": "attestation_failed"}
            if ballot["period"] != period_of(now.date()):
                return 400, {"error": "bad_period"}                                # only the current week
            if not self.dedupe.first_time(key, ballot["period"]):
                return 409, {"error": "already_voted"}
            self.tally.add(ballot)
            return 202, {"accepted": True, "period": ballot["period"]}
        m = re.fullmatch(r"/v1/results/(\d{4}-W\d{2})\.json", path)
        if m:
            if method != "GET":
                return 405, {"error": "method_not_allowed"}
            try:
                period_end(m.group(1))
            except ValueError:
                return 404, {"error": "not_found"}
            return 200, self.tally.publish(m.group(1))
        return 404, {"error": "not_found"}

    def housekeeping(self, today):
        """Purge old de-duplication values and the counts of periods that are no longer needed (keep this and the previous period)."""
        gone = self.dedupe.purge(today)
        keep = {period_of(today), period_of(today - datetime.timedelta(days=7))}
        self.tally.drop_before(keep)
        return gone


def export_results(tally, period, path):
    """Write the public document for a period so that the holder can sign it (deck/sign_measured_file.py). Claude never signs."""
    pathlib.Path(path).write_text(json.dumps(tally.publish(period), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
