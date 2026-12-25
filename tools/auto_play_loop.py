#!/usr/bin/env python3
"""One deterministic, offline self-check cycle of the game loop. No network, no key, no spend: luna-6 only.

  python tools/auto_play_loop.py [--out DIR]          default DIR: chartui_local/auto_play (git-ignored)

Steps: (1) audit the door state of channels 1..19 (offline view) (2) ask luna-6 a fixed query and append it to a hash-chained memory file
(3) run the simulated car-navigation scenario (start, DRIVING lock, stop, wait 1 s, issue and verify a .receipt) (4) print the summary line.
Everything is SIMULATED: no real GPS or CAN data, nothing here is an official or signed result.
"""
import argparse
import hashlib
import json
import os
import pathlib
import socket
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from datasets.teaching_corpus import luna6_memory as lm  # noqa: E402
from datasets.teaching_corpus.luna6_offline_engine import Luna6  # noqa: E402
from mobile.nav_core import nav_core as nc  # noqa: E402
from python_vm_api import candy, vm_bridge as vb  # noqa: E402
from python_vm_api.graphql_runtime import luna6_answer  # noqa: E402

DOORS = {"AVAILABLE", "ZZZ", "DO_NOT_DISTURB", "NO_ENTRY"}
QUERY = "第7拍 山"
SUMMARY_OK = "[auto_play] mode=luna-6_offline api_spend=0 status=SIMULATED_OK"
SUMMARY_FAIL = "[auto_play] mode=luna-6_offline api_spend=0 status=FAILED"


def _block_network():
    def refuse(*a, **k):
        raise RuntimeError("network is disabled in auto_play_loop")
    socket.socket.connect = refuse
    socket.socket.connect_ex = refuse
    socket.create_connection = refuse


def step_doors():
    states = {}
    for ch in range(1, 20):
        z = vb.zap_channel(ch, offline=True)
        assert z["doorState"] in DOORS, z["doorState"]
        states[ch] = z["doorState"]
    counts = {s: sum(1 for v in states.values() if v == s) for s in sorted(DOORS)}
    assert states == {c["channelId"]: c["doorState"] for c in vb.channel_dock(True)}      # zap and dock agree
    return states, counts


def step_memory(out):
    path = out / "auto_play_history.jsonl"
    if path.exists():
        path.unlink()                                  # our own file, rebuilt each run so the cycle is repeatable
    mem = lm.Luna6Memory(path, clock=lambda: "2026-12-25T00:00:00Z")
    a = candy.candy_answer(QUERY, "OFFLINE", luna6_answer)          # the candy route, forced offline: never provider
    assert a["mode"] == "luna-6" and a["network"] is False
    mem.ask(Luna6(), QUERY)
    v = mem.verify()
    assert v["ok"] and v["count"] == 1
    return mem.head_claim(), str(path)


def step_nav(out):
    frames = nc.simulate(15, 12)
    entries = nc.build_entries(frames)
    assert entries[0]["doorState"] == "AVAILABLE"                                                  # parked at start
    driving = [e for e in entries if e["state"] == "DRIVING"]
    assert driving and all(e["doorState"] == "DO_NOT_DISTURB" for e in driving)                    # locked the whole time it drives
    stop = next(i for i, e in enumerate(entries) if i > 40 and e["state"] == "PARKED")
    assert all(e["doorState"] == "DO_NOT_DISTURB" for e in entries[stop:stop + nc.UNLOCK_FRAMES - 1])   # still locked until 1 s has passed
    assert entries[stop + nc.UNLOCK_FRAMES - 1]["doorState"] == "AVAILABLE"
    path = out / "auto_play.receipt"
    nc.write_receipt(frames, path)
    ok, why = nc.verify_receipt(json.loads(path.read_text(encoding="utf-8")))
    assert ok, why
    return hashlib.sha256(path.read_bytes()).hexdigest(), str(path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "chartui_local/auto_play"))
    args = ap.parse_args(argv)
    mode = os.environ.get("CANDY_MODE", "OFFLINE")
    if mode != "OFFLINE":
        print("auto_play_loop only runs with CANDY_MODE=OFFLINE (got %r)" % mode, file=sys.stderr)
        print(SUMMARY_FAIL)
        return 2
    os.environ.pop(candy.KEY_ENV, None)        # this process never sees a provider key
    candy.set_transport(None)
    _block_network()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    try:
        states, counts = step_doors()
        print("[auto_play] doors (offline view) " + " ".join("%s=%d" % kv for kv in counts.items()))
        head, mem_path = step_memory(out)
        print("[auto_play] memory head seq=%d hash=%s" % (head["seq"], head["hash"]))
        digest, rpath = step_nav(out)
        print("[auto_play] nav receipt sha256=%s file=%s" % (digest, rpath))
    except AssertionError as e:
        print("[auto_play] check failed: %s" % (e or "assertion"), file=sys.stderr)
        print(SUMMARY_FAIL)
        return 1
    print(SUMMARY_OK)
    return 0


if __name__ == "__main__":
    sys.exit(main())
