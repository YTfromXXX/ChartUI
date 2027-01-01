#!/usr/bin/env python3
"""Draws play/gem_purple_back.svg: a design sheet (下絵) of gemPurple's back tattoo, a long segmented dragon like a centipede, on a plain back-view silhouette.
Deterministic, no text, no script, no external reference, no face, no body detail. Offline; standard library only.

  python deck/purple_back.py"""
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
SEGMENTS = 15
W, H = 240, 420


def f(x):
    return ("%.2f" % x).rstrip("0").rstrip(".")


def build():
    cx, top, bottom = 120.0, 92.0, 352.0
    step = (bottom - top) / (SEGMENTS - 1)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img">' % (W, H, W, H),
             "<title>gemPurple back tattoo design sheet: a segmented dragon like a centipede (fiction)</title>",
             '<rect x="0" y="0" width="%d" height="%d" rx="14" fill="#2a2350"/>' % (W, H),
             # plain back-view silhouette: neck, shoulders, a tapering torso; no anatomy detail
             '<path d="M104 40 Q104 64 88 76 Q52 84 40 120 L46 330 Q120 396 194 330 L200 120 Q188 84 152 76 Q136 64 136 40 Z" fill="#e7e0f5" stroke="#b9acdf" stroke-width="2"/>',
             '<line x1="120" y1="80" x2="120" y2="360" stroke="#b9acdf" stroke-width="1" stroke-dasharray="3 5"/>']
    pts = []
    for i in range(SEGMENTS):
        y = top + i * step
        x = cx + 20 * math.sin(i * 0.85)
        pts.append((x, y))
    # legs first (under the body): one pair per segment, short and thin
    for i, (x, y) in enumerate(pts):
        ang = math.cos(i * 0.85) * 0.5
        for s in (-1, 1):
            x2 = x + s * 19
            y2 = y + 7 + s * ang * 4
            parts.append('<path d="M%s %s Q%s %s %s %s" stroke="#5b3fa0" stroke-width="1.6" fill="none" stroke-linecap="round"/>' % (f(x), f(y), f(x + s * 10), f(y + 2), f(x2), f(y2)))
    # body segments, alternating two violets
    for i, (x, y) in enumerate(pts):
        r = 11 - i * 0.35
        parts.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" stroke="#1d1740" stroke-width="1.2"/>' % (f(x), f(y), f(r), f(r * 0.85), "#5b3fa0" if i % 2 == 0 else "#3a2a78"))
        parts.append('<circle cx="%s" cy="%s" r="1.4" fill="#d9b96a"/>' % (f(x), f(y)))            # gold only as small dots
    # tail: a thin tapering line below the last segment
    tx, ty = pts[-1]
    parts.append('<path d="M%s %s Q%s %s %s %s" stroke="#3a2a78" stroke-width="3" fill="none" stroke-linecap="round"/>' % (f(tx), f(ty + 6), f(tx + 8), f(ty + 22), f(tx - 6), f(ty + 34)))
    # head at the top: a rounded head, two horns, two whiskers
    hx, hy = pts[0]
    hy -= 24
    parts.append('<ellipse cx="%s" cy="%s" rx="13" ry="11" fill="#5b3fa0" stroke="#1d1740" stroke-width="1.2"/>' % (f(hx), f(hy)))
    for s in (-1, 1):
        parts.append('<path d="M%s %s Q%s %s %s %s" stroke="#d9b96a" stroke-width="1.8" fill="none" stroke-linecap="round"/>' % (f(hx + s * 6), f(hy - 8), f(hx + s * 10), f(hy - 20), f(hx + s * 16), f(hy - 22)))
        parts.append('<path d="M%s %s Q%s %s %s %s" stroke="#8b78c8" stroke-width="1.4" fill="none" stroke-linecap="round"/>' % (f(hx + s * 11), f(hy + 2), f(hx + s * 26), f(hy + 2), f(hx + s * 30), f(hy + 14)))
        parts.append('<circle cx="%s" cy="%s" r="1.8" fill="#e7e0f5"/>' % (f(hx + s * 5), f(hy - 1)))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    (HERE / "play/gem_purple_back.svg").write_text(build(), encoding="utf-8")
    print("wrote play/gem_purple_back.svg")
