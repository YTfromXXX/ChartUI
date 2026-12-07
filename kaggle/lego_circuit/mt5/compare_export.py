"""Compare an MT5 export (NeoExport.mq5) with Python.

    python kaggle/lego_circuit/mt5/compare_export.py path/to/neo_export_SYMBOL_PERIOD.csv [--periods ma_fast=5 ...]

Two comparisons per indicator, printed as a Markdown table of maximum absolute differences:
  * "reference": a plain Python implementation of the textbook/MT5 definition (typical price (H+L+C)/3 for MFI, cumulative OBV with
    tick volume, ratio momentum, Wilder RSI, population-deviation Bollinger). A difference here means MT5 does something other than the
    definition we assumed (or the export has a problem) and must be understood.
  * "toy": the toy rack's own function (close as the typical price, window OBV, ...). A difference here is expected where the toy
    simplifies; it measures how far the toy is from MT5.
The first bars of each indicator (its warm-up) are skipped. No real export has been compared yet.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import math
from pathlib import Path

_s = importlib.util.spec_from_file_location("neo", Path(__file__).parents[1] / "neo.py")
N = importlib.util.module_from_spec(_s); _s.loader.exec_module(N)

COLUMNS = ["time", "open", "high", "low", "close", "tick_volume", "ma_fast", "ma_slow", "rsi", "momentum", "mfi",
           "bb_mid", "bb_up", "bb_lo", "obv"]


def read(path) -> dict[str, list[float]]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError("empty export")
    missing = set(COLUMNS) - set(rows[0])
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    return {c: [float(r[c]) for r in rows] for c in COLUMNS}


# --- reference definitions (independent of the toy rack) ---
def ref_sma(x, k):
    return [sum(x[max(0, i - k + 1): i + 1]) / len(x[max(0, i - k + 1): i + 1]) if i >= k - 1 else math.nan for i in range(len(x))]


def ref_rsi(x, k):
    out = [math.nan] * len(x)
    if len(x) <= k:
        return out
    g = [max(x[j] - x[j - 1], 0) for j in range(1, len(x))]
    l = [max(x[j - 1] - x[j], 0) for j in range(1, len(x))]
    ag, al = sum(g[:k]) / k, sum(l[:k]) / k
    for j in range(k, len(x)):
        if j > k:
            ag, al = (ag * (k - 1) + g[j - 1]) / k, (al * (k - 1) + l[j - 1]) / k
        out[j] = 100.0 if al == 0 and ag > 0 else 50.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def ref_momentum(x, k):
    return [x[i] / x[i - k] * 100 if i >= k else math.nan for i in range(len(x))]


def ref_mfi(h, lo, c, v, k):
    tp = [(h[i] + lo[i] + c[i]) / 3 for i in range(len(c))]
    out = [math.nan] * len(c)
    for i in range(k, len(c)):
        pos = sum(tp[j] * v[j] for j in range(i - k + 1, i + 1) if tp[j] > tp[j - 1])
        neg = sum(tp[j] * v[j] for j in range(i - k + 1, i + 1) if tp[j] < tp[j - 1])
        out[i] = 100.0 if neg == 0 and pos > 0 else 50.0 if neg == 0 else 100 - 100 / (1 + pos / neg)
    return out


def ref_bands(x, k, dev):
    mid, up, lo = [], [], []
    for i in range(len(x)):
        if i < k - 1:
            mid.append(math.nan); up.append(math.nan); lo.append(math.nan); continue
        w = x[i - k + 1: i + 1]
        m = sum(w) / k
        sd = math.sqrt(sum((p - m) ** 2 for p in w) / k)
        mid.append(m); up.append(m + dev * sd); lo.append(m - dev * sd)
    return mid, up, lo


def ref_obv(c, v):
    out, acc = [0.0], 0.0
    for i in range(1, len(c)):
        acc += v[i] if c[i] > c[i - 1] else -v[i] if c[i] < c[i - 1] else 0
        out.append(acc)
    return out


def maxdiff(a, b, skip: int) -> float | None:
    d = [abs(x - y) for x, y in list(zip(a, b))[skip:] if not (math.isnan(x) or math.isnan(y))]
    return max(d) if d else None


def compare(data: dict, p: dict) -> list[dict]:
    c, h, lo, v = data["close"], data["high"], data["low"], data["tick_volume"]
    mid, up, low = ref_bands(c, p["bb_period"], p["bb_dev"])
    ref = {"ma_fast": ref_sma(c, p["ma_fast"]), "ma_slow": ref_sma(c, p["ma_slow"]), "rsi": ref_rsi(c, p["rsi_period"]),
           "momentum": ref_momentum(c, p["roc_period"]), "mfi": ref_mfi(h, lo, c, v, p["mfi_period"]),
           "bb_mid": mid, "bb_up": up, "bb_lo": low, "obv": ref_obv(c, v)}
    skip = {"ma_fast": p["ma_fast"], "ma_slow": p["ma_slow"], "rsi": p["rsi_period"] + 5, "momentum": p["roc_period"],
            "mfi": p["mfi_period"] + 1, "bb_mid": p["bb_period"], "bb_up": p["bb_period"], "bb_lo": p["bb_period"], "obv": 1}
    with N.with_params(**{k: p[k] for k in ("rsi_period", "mfi_period", "bb_period", "bb_dev", "roc_period")}):
        toy = {"rsi": N.mt5_rsi_series(c), "mfi": [N.mfi(c, v, p["mfi_period"], i) for i in range(len(c))],
               "bb_up": [N.bollinger(c, i)["upper"] for i in range(len(c))],
               "bb_lo": [N.bollinger(c, i)["lower"] for i in range(len(c))],
               "bb_mid": [N.bollinger(c, i)["mid"] for i in range(len(c))]}
    rows = []
    for col in ref:
        rows.append({"column": col, "vs_reference": maxdiff(data[col], ref[col], skip[col]),
                     "vs_toy": maxdiff(data[col], toy[col], skip[col]) if col in toy else None})
    return rows


def markdown(rows: list[dict], tol: float = 1e-4) -> str:
    def cell(v, flag):
        return "n/a" if v is None else f"{v:.6g}" + (" **<-- check**" if flag and v > tol else "")
    lines = ["| column | max diff vs reference definition | max diff vs toy rack |", "|---|---|---|"]
    lines += [f"| `{r['column']}` | {cell(r['vs_reference'], True)} | {cell(r['vs_toy'], False)} |" for r in rows]
    return "\n".join(lines)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("csv")
    ap.add_argument("--periods", nargs="*", default=[], metavar="NAME=VALUE")
    a = ap.parse_args(argv)
    p = {k: N.DEFAULTS[k] for k in ("ma_fast", "ma_slow", "rsi_period", "roc_period", "mfi_period", "bb_period", "bb_dev")}
    for it in a.periods:
        k, _, v = it.partition("=")
        if k not in p:
            raise KeyError(f"unknown period {k!r}; known: {sorted(p)}")
        p[k] = type(p[k])(v)
    print(markdown(compare(read(a.csv), p)))


if __name__ == "__main__":
    main()
