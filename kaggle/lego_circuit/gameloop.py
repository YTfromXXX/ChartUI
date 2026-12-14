"""Game-loop security manager for the Sonnet-Score-API side.

Rules (from the operator's policy): in "maintenance" nobody logs in and the claims keep the placeholder; entering "open"/"live" from maintenance
distributes a fresh phrase to every enrolled handle (old phrases stop working); going back to maintenance revokes. Every login attempt carries a
rolling code that is bound to the first-signature time, the key handle and the player's MENTE (one coefficient, or the fingerprint of one coefficient per cell); each code is single-use per tick;
repeated failures lock the handle out for a while. What a session may use is read from the claims (slot counts), never from the client.
The operator keeps each issued phrase as a shared secret in memory here; real deployments need proper secret storage. Nothing here touches the network.
"""
import hmac
import importlib.util
from pathlib import Path

_here = Path(__file__).parent


def _load(name):
    s = importlib.util.spec_from_file_location(name, _here / f"{name}.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


SL = _load("slots")
MAX_FAILS, LOCK_S = 5, 300


class LoopError(ValueError):
    pass


class Operator:
    def __init__(self, state: str = "maintenance"):
        if state not in SL.STATES:
            raise LoopError("unknown state")
        self.state, self._claims, self._phrase, self._fails, self._locked, self._used = state, {}, {}, {}, {}, set()

    def enroll(self, claims: dict) -> None:
        c = SL.validate_claims(claims)
        self._claims[c["handle"]] = dict(c, state=self.state)

    def set_state(self, new: str) -> dict[str, str]:
        """Returns {handle: new phrase} to hand to each player once. Empty when nothing is distributed."""
        if new not in SL.STATES:
            raise LoopError("unknown state")
        old, self.state, fresh = self.state, new, {}
        for h, c in self._claims.items():
            if new == "maintenance":
                self._claims[h], self._phrase[h] = dict(c, state=new, value="placeholder"), None
            elif old == "maintenance":
                self._claims[h], fresh[h] = SL.distribute(dict(c, state=new), new)
                fresh[h] = fresh[h] or ""
                self._phrase[h] = fresh[h]
            else:
                self._claims[h] = dict(c, state=new)
        return {h: p for h, p in fresh.items() if p}

    def claims(self, handle: str) -> dict:
        return dict(self._claims[handle])

    def login(self, handle: str, code: str, mente: "float | str", now: float) -> dict:
        if self.state == "maintenance":
            raise LoopError("maintenance")
        if handle not in self._claims or not self._phrase.get(handle):
            raise LoopError("unknown handle")
        if now < self._locked.get(handle, 0):
            raise LoopError("locked, try later")
        c = self._claims[handle]
        if now > c["exp"]:
            raise LoopError("record expired")
        secret = SL.login_secret(self._phrase[handle], c)
        ok = self._same_mente(mente, c["mente"]) and SL.check_code(secret, code, now, used=self._used, mente=c["mente"])
        if not ok:
            n = self._fails[handle] = self._fails.get(handle, 0) + 1
            if n >= MAX_FAILS:
                self._locked[handle], self._fails[handle] = now + LOCK_S, 0
            raise LoopError("login refused")
        self._fails[handle] = 0
        return {"handle": handle, "state": self.state, "indicator_slots": c["indicator_slots"],
                "benchmark_slots": c["benchmark_slots"], "mente": c["mente"], "cpup": list(c["cpup"])}

    @staticmethod
    def _same_mente(given, recorded) -> bool:
        """A fingerprint claim must be matched by the same fingerprint (exact); a single coefficient by the same number (3 decimals)."""
        if SL.is_fingerprint(recorded):
            return SL.is_fingerprint(given) and hmac.compare_digest(given, recorded)
        return isinstance(given, (int, float)) and not isinstance(given, bool) and abs(float(given) - recorded) < 0.0005

    def player_code(self, handle: str, now: float) -> str:
        """Test/demo helper: what the player's client would compute from the phrase it was given."""
        c = self._claims[handle]
        return SL.rolling_code(SL.login_secret(self._phrase[handle], c), int(now) // SL.TICK, c["mente"])
