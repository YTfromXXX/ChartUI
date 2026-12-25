"""letter rack subgraph: run luna-6 (OFFLINE) and the candy route (AUTO) side by side on one query and report what each did.

No quality judgement, no score. Timings are one wall-clock measurement each. Computer-use or game-control suggestions from a provider are
returned only as an unexecuted plan; this module never starts a process, touches the OS or opens a connection (the candy transport, if the owner
installed one, is the only thing that can, and it is the owner's).
"""
import concurrent.futures as cf
import hashlib
import pathlib
import re
import time

from graphql import build_schema

from python_vm_api import candy
from python_vm_api.graphql_runtime import luna6_answer

ROOT = pathlib.Path(__file__).resolve().parents[1]
SDL = (ROOT / "schema/letter_rack.graphql").read_text(encoding="utf-8")
LETTERS = ("S", "R", "B", "P")
PLAN_LINE = re.compile(r"^\s*PLAN:\s*((?:zap|compile|deploy|morph|sync|emerge)(?: [A-Za-z0-9_.-]{1,40}){0,3})\s*$", re.IGNORECASE)
MAX_PLAN = 10
NOTE = ("仮: one wall-clock measurement per route on one machine; no winner is declared and no quality score exists. "
        "A provider answer is not verified. Planned commands are proposals and are never executed by the server.")


def _timed(fn, *a):
    t0 = time.perf_counter()
    r = fn(*a)
    return r, max(0, round((time.perf_counter() - t0) * 1000))


def _route(name, answer, ms):
    backed = (not answer["noSource"]) and answer["mode"] == "luna-6"
    return {"route": name, "mode": answer["mode"], "fallbackReason": answer.get("fallbackReason"), "text": answer["text"], "chars": len(answer["text"]),
            "elapsedMs": ms, "hasSourceHash": backed, "sourceHash": hashlib.sha256(answer["text"].encode("utf-8")).hexdigest() if backed else None}


def valid_command(command):
    """True only for an allow-listed verb followed by up to three plain-word arguments (the same rule as PLAN: lines)."""
    return isinstance(command, str) and PLAN_LINE.match("PLAN: " + command) is not None and "\n" not in command


def plan_from(answer):
    """Only PLAN: lines whose verb is on the short allow-list and whose arguments are plain words become plan entries. Nothing is run."""
    if answer["mode"] != "provider":
        return []
    out = []
    for line in answer["text"].splitlines():
        m = PLAN_LINE.match(line)
        if m and len(out) < MAX_PLAN:
            out.append({"step": len(out) + 1, "command": m.group(1).lower(), "executed": False})
    return out


def letter_benchmark(query, color_letter):
    if color_letter not in LETTERS:
        raise ValueError("colorLetter must be one of S, R, B, P")
    luna6_answer("warm-up")                                   # build the offline engine once, so neither route's timing includes its start-up
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        f_luna = ex.submit(_timed, candy.candy_answer, query, "OFFLINE", luna6_answer)
        f_candy = ex.submit(_timed, candy.candy_answer, query, "AUTO", luna6_answer)
        (a_luna, t_luna), (a_candy, t_candy) = f_luna.result(), f_candy.result()
    return {"query": query, "colorLetter": color_letter, "luna6": _route("LUNA6", a_luna, t_luna), "candy": _route("CANDY", a_candy, t_candy),
            "simulationPlan": plan_from(a_candy), "isProvisional": True, "note": NOTE}


def make_schema():
    s = build_schema(SDL)
    q = s.query_type.fields
    q["letterBenchmark"].resolve = lambda root, info, query, colorLetter: letter_benchmark(query, colorLetter)
    q["letterBenchmarkAll"].resolve = lambda root, info, query: [letter_benchmark(query, l) for l in LETTERS]
    return s
