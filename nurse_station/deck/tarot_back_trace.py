#!/usr/bin/env python3
"""Turns a grey-scale bitmap (a silhouette) into SVG outline loops: marching squares with linear interpolation, loop joining and Douglas-Peucker simplification. Needs numpy (and Pillow to read an image file).
This is the dev tool that was used ONCE to adopt the owner's card-back silhouette into source code (deck/tarot_back_silhouette.json). The owner's pictures are not stored in the repository; only the traced outline and the palette are.
  python deck/tarot_back_trace.py BW_SHEET.webp COLOUR_SHEET.webp   # prints what it found; --write to update deck/tarot_back_silhouette.json"""
import hashlib
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]


def marching_squares(g, level=0.5):
    """Loops (lists of (x, y) points, in pixel-corner coordinates) of the contour g = level, for a 2-D float array in 0..1. Closed loops only (the array is padded with 0 so that nothing runs off the edge)."""
    p = np.pad(g.astype(float), 1, constant_values=0.0)
    h, w = p.shape
    segs = []
    def interp(a, b, va, vb):
        t = 0.5 if vb == va else (level - va) / (vb - va)
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    for y in range(h - 1):
        for x in range(w - 1):
            v = (p[y, x], p[y, x + 1], p[y + 1, x + 1], p[y + 1, x])                    # tl, tr, br, bl
            pts = ((x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1))
            idx = sum((1 << i) for i in range(4) if v[i] >= level)
            if idx in (0, 15):
                continue
            edges = {0: (0, 1), 1: (1, 2), 2: (2, 3), 3: (3, 0)}
            cross = [e for e in range(4) if (v[e] >= level) != (v[(e + 1) % 4] >= level)]
            pt = {e: interp(pts[e], pts[(e + 1) % 4], v[e], v[(e + 1) % 4]) for e in cross}
            if len(cross) == 2:
                segs.append((pt[cross[0]], pt[cross[1]]))
            else:                                                                      # saddle: decide by the centre value
                c = sum(v) / 4.0 >= level
                if (idx == 5) == c:
                    segs.append((pt[0], pt[3])); segs.append((pt[1], pt[2]))
                else:
                    segs.append((pt[0], pt[1])); segs.append((pt[2], pt[3]))
    nxt = {}
    for a, b in segs:
        ka, kb = (round(a[0], 6), round(a[1], 6)), (round(b[0], 6), round(b[1], 6))
        nxt.setdefault(ka, []).append((kb, b))
        nxt.setdefault(kb, []).append((ka, a))
    used, loops = set(), []
    for start in list(nxt):
        for first in nxt[start]:
            e0 = (start, first[0])
            if e0 in used or (first[0], start) in used:
                continue
            loop, cur, prev = [start], first[0], start
            used.add(e0)
            while cur != start:
                loop.append(cur)
                options = [n for n in nxt[cur] if n[0] != prev and (cur, n[0]) not in used and (n[0], cur) not in used] or [n for n in nxt[cur] if (cur, n[0]) not in used and (n[0], cur) not in used]
                if not options:
                    break
                n = options[0]
                used.add((cur, n[0]))
                prev, cur = cur, n[0]
            if cur == start and len(loop) >= 3:
                loops.append([(q[0] - 1, q[1] - 1) for q in loop])                      # undo the padding
    return loops


def area(loop):
    return 0.5 * sum(loop[i][0] * loop[(i + 1) % len(loop)][1] - loop[(i + 1) % len(loop)][0] * loop[i][1] for i in range(len(loop)))


def simplify(loop, eps):
    """Douglas-Peucker on a closed loop: split at the point farthest from the start, simplify both halves (the start is repeated at the end so that the second half closes the loop)."""
    if len(loop) <= 4:
        return loop
    pts = np.array(list(loop) + [loop[0]])
    n = len(pts) - 1
    i1 = int(np.argmax(np.hypot(*(pts[:n] - pts[0]).T)))

    def dp(a, b):
        if b <= a + 1:
            return [a]
        p0, p1 = pts[a], pts[b]
        d = p1 - p0
        norm = np.hypot(*d)
        seg = pts[a + 1:b]
        dist = np.hypot(*(seg - p0).T) if norm == 0 else np.abs(d[0] * (seg[:, 1] - p0[1]) - d[1] * (seg[:, 0] - p0[0])) / norm
        k = int(np.argmax(dist))
        if dist[k] > eps:
            m = a + 1 + k
            return dp(a, m) + dp(m, b)
        return [a]
    keep = dp(0, i1) + dp(i1, n)
    out = [tuple(pts[i]) for i in keep]
    return out if len(out) >= 3 else list(loop)


def path_d(loops, scale=1.0, nd=1):
    """One SVG path (fill-rule evenodd): every loop as a closed polygon."""
    parts = []
    for lp in loops:
        parts.append("M" + " ".join("%s,%s" % (round(x * scale, nd), round(y * scale, nd)) for x, y in lp) + "Z")
    return "".join(parts)


def trace_bitmap(g, eps=0.5, min_area=3.0):
    loops = [simplify(lp, eps) for lp in marching_squares(g)]
    return [lp for lp in loops if abs(area(lp)) >= min_area]


def sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def main(argv):
    from PIL import Image
    rgba = np.asarray(Image.open(argv[0]).convert("RGBA"), dtype=float)
    bw = np.asarray(Image.open(argv[0]).convert("L"), dtype=float) / 255.0                # the colour of the tile (the silhouette is a transparent cut-out, so it reads dark here too)
    alpha = rgba[..., 3] / 255.0                                                            # the SILHOUETTE is where the sheet is transparent
    colour = np.asarray(Image.open(argv[1]).convert("RGB"))
    H, W = bw.shape
    pitch = W / 6.0
    # the black squares: columns and rows of the first tile row/column where most pixels are dark; the first run that is long enough is the first tile
    dark = bw < 0.2
    def first_run(v, th=0.3, min_len=150):
        on, start = v > th, None
        for i, x in enumerate(list(on) + [False]):
            if x and start is None:
                start = i
            if (not x) and start is not None:
                if i - start >= min_len:
                    return start, i - 1
                start = None
        raise SystemExit("no tile found")
    x0, x1 = first_run(dark[: int(pitch), :].mean(axis=0))
    y0, y1 = first_run(dark[:, : int(pitch)].mean(axis=1))
    tile = 1.0 - alpha[y0 + 3:y1 - 2, x0 + 3:x1 - 2]                                        # 1 = cut out (the silhouette), 0 = black square
    print("tile box", (x0, y0, x1, y1), "inner", tile.shape, "cut-out fraction", round(float((tile > 0.5).mean()), 3))
    small = tile                                                                            # full resolution: the finest detail of the head-dress is kept
    loops = trace_bitmap(small, eps=0.6, min_area=2.0)
    sil = list(loops)
    print("loops", len(loops), "points", sum(len(l) for l in loops), "size", small.shape[::-1])
    pal = []
    for r in range(6):
        for c in range(6):
            cx = int(x0 + c * pitch + tile.shape[1] * 0.55)
            cy = int(y0 + r * pitch + tile.shape[0] * 0.40)
            patch = colour[cy - 6:cy + 7, cx - 6:cx + 7].reshape(-1, 3)
            pal.append("#%02x%02x%02x" % tuple(int(v) for v in np.median(patch, axis=0)))
    data = {"format": "tarot-back-silhouette/1", "source_sha256": {"bw_sheet": sha256_file(argv[0]), "colour_sheet": sha256_file(argv[1])}, "size": [small.shape[1], small.shape[0]],
            "path": path_d(sil), "loops": len(sil), "points": sum(len(l) for l in sil), "palette36": pal, "palette_order": "row-major over the 6x6 colour sheet (left to right, top to bottom)"}
    if "--write" in argv:
        (ROOT / "deck/tarot_back_silhouette.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote deck/tarot_back_silhouette.json")
    print(pal[:6], len(data["path"]))
    return data


if __name__ == "__main__":
    main(sys.argv[1:])
