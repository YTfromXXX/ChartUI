"""Two APIs at once (gemini-flash and sonnet-score-api, or any two distinct catalog audiences), with the security kept per arm.

Rules: (1) every arm is fully checked (ticket + key proof) BEFORE any arm sends, so one bad arm stops both; (2) each arm sends only its own manifest and has
its own challenge, so no proof or payload is shared; (3) arms run in parallel with a timeout and fail independently: an arm that raises gives only the
exception class name (never its message, which could hold a secret) and does not stop the other; (4) each arm may carry a "tattoo" (a keyed mark over audience,
digest and tick; switch it per API with arm["tattoo"], default on) and a tattooed arm's result is accepted only if it comes back with its own mark; (5) every arm's outcome goes to the digest log (digests only).
No network call is made here: senders are passed in.
"""
import concurrent.futures as cf, time

TICK = 30


class PairError(ValueError):
    pass


def release_pair(arms: list[dict], now: float | None = None, timeout: float = 5.0, log=None) -> list[dict]:
    """arms: two dicts {gate, manifest, ticket, ch, proof, sender}. Returns one result per arm, in order."""
    if len(arms) != 2:
        raise PairError("a pair needs exactly two arms")
    auds = [a["manifest"]["audience"] for a in arms]
    if auds[0] == auds[1] or arms[0]["ch"]["nonce"] == arms[1]["ch"]["nonce"] or arms[0]["ticket"].get("tid") == arms[1]["ticket"].get("tid"):
        raise PairError("the two arms must differ in API, challenge and ticket")
    now = now or time.time()
    checked = []
    for a in arms:                                       # preflight: no side effects, nothing sent yet
        try:
            checked.append(a["gate"].check(a["manifest"], a["ticket"], a["ch"], a["proof"], now))
        except ValueError as e:                          # the gate's own error type (a ValueError)
            if log is not None:
                log.add(now, a["manifest"], "refused", str(e)[:60])
            raise PairError(f"{a['manifest']['audience']}: {e}") from None
    for a, t in zip(arms, checked):
        a["gate"].consume(t, a["ch"])
    tick = int(now) // TICK
    marks = [a["gate"].tattoo(a["manifest"], tick) if a.get("tattoo", True) else None for a in arms]

    def run(a, mark):
        if a["sender"] is None:
            raise PairError("no sender")
        return {"tattoo": mark, "value": a["sender"](a["manifest"]["audience"], a["manifest"]["payload"])}

    out = []
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(run, a, m) for a, m in zip(arms, marks)]
        done, _ = cf.wait(futs, timeout=timeout)
        for a, m, f in zip(arms, marks, futs):
            r = {"audience": a["manifest"]["audience"], "ok": False}
            if f not in done:
                r["error"] = "timeout"
            elif f.exception() is not None:
                r["error"] = type(f.exception()).__name__
            elif f.result()["tattoo"] != m:
                r["error"] = "tattoo mismatch"
            else:
                r.update(ok=True, value=f.result()["value"])
                if m is not None:
                    r["tattoo"] = m
            if log is not None:
                log.add(now, a["manifest"], "sent" if r["ok"] else "refused", "" if r["ok"] else r["error"])
            out.append(r)
        for f in futs:
            f.cancel()
    return out
