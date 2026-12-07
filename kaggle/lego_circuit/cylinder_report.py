"""Spin the cylinder: compare rack set-ups on the toy prices.

    python kaggle/lego_circuit/cylinder_report.py --loaded 3 --seeds 1-8 --set rsi_period=9 --set bb_dev=2.5

Prints one Markdown row per cylinder position: which chambers are loaded, how often the rack was in its high-probability
state (mean over the seeds), and the handle mass and density. Synthetic prices only: a way to see how parameters change the
toy rack's behaviour, not a backtest and not advice.
"""
from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("neo", Path(__file__).with_name("neo.py"))
N = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(N)


def parse_seeds(text: str) -> list[int]:
    if "-" in text:
        a, b = text.split("-", 1)
        lo, hi = int(a), int(b)
        if not 0 <= hi - lo < 200:
            raise ValueError("seed range must be 1..200 seeds")
        return list(range(lo, hi + 1))
    return [int(v) for v in text.split(",")]


def parse_sets(items: list[str]) -> dict:
    out = {}
    for it in items:
        name, _, value = it.partition("=")
        if name not in N.DEFAULTS or not value:
            raise KeyError(f"unknown parameter or empty value: {it!r}; known: {sorted(N.DEFAULTS)}")
        out[name] = type(N.DEFAULTS[name])(value)
    return out


def report(loaded: int, seeds: list[int], overrides: dict, bars: int = 120) -> list[dict]:
    rows = []
    with N.with_params(**overrides):
        for k in range(len(N.CHAMBERS)):
            att = N.rotate(k, loaded)
            runs = [N.run(sd, bars, att) for sd in seeds]
            h = runs[0]["handles"]
            rows.append({"position": k, "loaded": att,
                         "state_share": round(sum(r["kakuhen_share"] for r in runs) / len(runs), 4),
                         "mass": h["total_mass"], "density": h["density"]})
    return rows


def markdown(rows: list[dict]) -> str:
    head = "| pos | loaded chambers | time in state | mass | density |\n|---|---|---|---|---|\n"
    return head + "\n".join(f"| {r['position']} | {' + '.join(r['loaded'])} | {r['state_share']:.0%} | {r['mass']} | {r['density']:.3f} |" for r in rows)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--loaded", type=int, default=3)
    ap.add_argument("--seeds", default="1-8")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    ap.add_argument("--bars", type=int, default=120)
    a = ap.parse_args(argv)
    print(markdown(report(a.loaded, parse_seeds(a.seeds), parse_sets(a.set), a.bars)))


if __name__ == "__main__":
    main()
