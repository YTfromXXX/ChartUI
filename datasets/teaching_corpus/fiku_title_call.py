"""Title-call arrangements: the 18 seats on the 8 x 6 FIKU grid, one arrangement per FIKU shape.

Luna (L_3_2) and Lenia Fairy (G_6_4) are anchors and never move. The 18 seats take the remaining cells; herb seats
(silhouette A side) get an `L_x_y` id, flower seats (B side) a `G_x_y` id, as in gridnode/1 (^[GL]_[0-7]_[0-5]$).
Shapes follow the FIKU notes: LINE, CIRCLE, CROSS, TRIANGLE, SPIRAL, KNOT, MOUNTAIN (apex 1 + wider rows).
Each shape gives ideal real positions; they are snapped to distinct free cells by a deterministic nearest-cell rule.
This is a stage-planning aid. It predicts nothing about a game or a score.
"""
import math
import re

from . import mentesearch_main as msm

W, H = 8, 6
ANCHORS = {"ルナ": (3, 2), "レニア・フェアリー": (6, 4)}
CELL_RE = re.compile(r"^([GL])_([0-7])_([0-5])$")
SHAPES = ["LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"]
CX, CY = 3.5, 2.5


def _along(points, n):
    """n points evenly spaced by arc length along a polyline."""
    segs = [(points[i], points[i + 1]) for i in range(len(points) - 1)]
    lens = [math.dist(a, b) for a, b in segs]
    total = sum(lens)
    out = []
    for k in range(n):
        d = total * k / max(n - 1, 1)
        for (a, b), L in zip(segs, lens):
            if d <= L or (a, b) == segs[-1]:
                t = 0 if L == 0 else min(d / L, 1)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                break
            d -= L
    return out


def ideal(shape, n=18):
    if shape == "LINE":
        return _along([(0, 0), (7, 5)], n)
    if shape == "CIRCLE":
        return [(CX + 3.4 * math.cos(2 * math.pi * k / n), CY + 2.4 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    if shape == "CROSS":
        h = _along([(0, CY), (7, CY)], n // 2)
        v = _along([(CX, 0), (CX, 5)], n - n // 2)
        return [p for pair in zip(h, v) for p in pair] + (h[len(v):] if len(h) > len(v) else v[len(h):])
    if shape == "TRIANGLE":
        return _along([(CX, 0), (7, 5), (0, 5), (CX, 0)], n)
    if shape == "SPIRAL":
        return [(CX + (0.35 + 0.17 * k) * math.cos(0.9 * k), CY + (0.25 + 0.12 * k) * math.sin(0.9 * k)) for k in range(n)]
    if shape == "KNOT":                                              # trefoil
        out = []
        for k in range(n):
            t = 2 * math.pi * k / n
            out.append((CX + 3.4 * (math.sin(t) + 2 * math.sin(2 * t)) / 3, 1.6 + 2.2 * (math.cos(t) - 2 * math.cos(2 * t)) / 3 + 0.6))
        return out
    if shape == "MOUNTAIN":                                          # apex 1, then wider rows: 1+3+4+5+5 = 18
        out = []
        for y, wd in enumerate([1, 3, 4, 5, 5]):
            for i in range(wd):
                out.append((CX + (i - (wd - 1) / 2) * (7 / 5 if wd > 1 else 0), float(y)))
        return out
    raise ValueError(shape)


def arrange(shape, n=18):
    herb, flower = msm.seats()
    seats = [s for s in herb if s != "ルナ"] + [s for s in flower if s != "レニア・フェアリー"]
    taken = set(ANCHORS.values())
    cells = {}
    for seat, (x, y) in zip(seats, ideal(shape, n)):
        best = min(((cx, cy) for cx in range(W) for cy in range(H) if (cx, cy) not in taken),
                   key=lambda c: (math.dist(c, (x, y)), c[1], c[0]))
        taken.add(best)
        cells[seat] = best
    side = {**{s: "L" for s in herb}, **{s: "G" for s in flower}}
    ids = {s: "%s_%d_%d" % (side[s], c[0], c[1]) for s, c in cells.items()}
    ids["ルナ"] = "L_3_2"
    ids["レニア・フェアリー"] = "G_6_4"
    return ids


def ascii_grid(ids):
    grid = [["·"] * W for _ in range(H)]
    for seat, cid in ids.items():
        _, x, y = cid.split("_")
        grid[int(y)][int(x)] = "月" if seat == "ルナ" else "渦" if seat == "レニア・フェアリー" else seat[0]
    return "\n".join(" ".join(r) for r in grid)


def title_call(sequence=SHAPES):
    return [{"beat": i + 1, "shape": s, "cells": arrange(s)} for i, s in enumerate(sequence)]


def transitions(sequence=SHAPES):
    """Per beat: how many seats change cell versus the previous beat, and the longest single move (in cells)."""
    calls = title_call(sequence)
    out, prev = [], None
    for b in calls:
        cur = {s: tuple(int(v) for v in c.split("_")[1:]) for s, c in b["cells"].items()}
        if prev is None:
            out.append({"beat": b["beat"], "shape": b["shape"], "moved": None, "longest": None, "longest_seat": None})
        else:
            d = {s: math.dist(cur[s], prev[s]) for s in cur}
            moved = [s for s, v in d.items() if v > 0]
            far = max(d, key=lambda s: (d[s], s))
            out.append({"beat": b["beat"], "shape": b["shape"], "moved": len(moved), "longest": round(d[far], 2), "longest_seat": far})
        prev = cur
    return out


def bpm_ramp(n=7, start=90, end=140):
    """Proposal from the project notes (opening 90 -> endgame 140): even steps, rounded."""
    return [round(start + (end - start) * i / (n - 1)) for i in range(n)]
