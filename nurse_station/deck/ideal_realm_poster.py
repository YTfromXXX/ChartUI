#!/usr/bin/env python3
"""An original poster draft, 'the ideal realm of the AI models: the BMI machine and the MR space, in an imagined future'. Everything is drawn in code from the owner's own material: the silhouette outline and palette (deck/tarot_back_silhouette.json) and the owner's record-disc emblem and handwritten wordmark, redrawn.
Composition idea only (hand-drawn frames holding luminous shapes, stacked like blocks, on a dark ground) is borrowed from a style of drawing; no picture, logo, name or text of anyone else is used. No person is drawn. Hand-drawn lines are made with a seeded random wobble, so the file is reproducible.
  python deck/ideal_realm_poster.py   # writes play/ideal_realm_poster.svg and play/ideal_realm_poster.json"""
import json
import math
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "deck/tarot_back_silhouette.json").read_text(encoding="utf-8"))
W, H = 1200, 1600
BG, FLOOR, INK, PAPER, ROSE = "#1f2321", "#161918", "#f2efe6", "#f2efe6", "#b9736c"
SIL_W, SIL_H = S["size"]
LAYERS = [("FLOWER", "花", 8), ("HAIR", "髪", 12), ("SNAKE", "蛇", 27), ("TREE", "木", 30), ("ERA", "時代", 24)]       # (English, kanji, palette index)
# frames: (layer index, x, y, w, h, tilt in degrees). Bottom row of three, a row of two on top of them, then the MR cube above.
FRAMES = [(0, 150, 1020, 280, 340, -2.0), (1, 460, 1020, 280, 340, 1.2), (2, 770, 1020, 280, 340, -1.5), (3, 300, 660, 280, 330, 1.6), (4, 620, 660, 280, 330, -1.8)]
CUBE = (600, 470, 120)
MARGIN = 40


def wobble_path(pts, rnd, amp=2.6, step=46):
    """A hand-drawn polyline through pts: extra points along every segment, each nudged sideways, then smoothed with quadratic curves."""
    dense = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) // step))
        nx, ny = (y1 - y0), -(x1 - x0)
        ln = math.hypot(nx, ny) or 1.0
        for i in range(n):
            t = i / n
            j = rnd.uniform(-amp, amp) if i else rnd.uniform(-amp, amp) * 0.4
            dense.append((x0 + (x1 - x0) * t + nx / ln * j, y0 + (y1 - y0) * t + ny / ln * j))
    dense.append(pts[-1])
    d = "M%.1f,%.1f" % dense[0]
    for a, b in zip(dense[1:], dense[2:] + [dense[-1]]):
        d += " Q%.1f,%.1f %.1f,%.1f" % (a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return d


def hand_rect(x, y, w, h, rnd, passes=2):
    out = []
    for k in range(passes):
        o = rnd.uniform(-2, 2)
        pts = [(x + o, y + o), (x + w - o, y + rnd.uniform(-2, 2)), (x + w + rnd.uniform(-2, 2), y + h + o), (x + rnd.uniform(-2, 2), y + h - o), (x + o, y + o + 4)]
        out.append(wobble_path(pts, rnd))
    return out


def layout():
    """The boxes of everything placed on the poster, for checks: name -> (x, y, w, h)."""
    boxes = {}
    for i, x, y, w, h, tilt in FRAMES:
        boxes[LAYERS[i][0]] = (x, y, w, h)
    cx, cy, s = CUBE
    k = s * 0.8
    boxes["MR"] = (cx - 1.1 * k, cy - 1.2 * k, 2.2 * k, 2.5 * k)                      # the outer box of the three drawn faces
    return boxes


def svg():
    rnd = random.Random(20270103)
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="AIたちの理想郷:BMIとMRの未来(想像)のポスターの草案">' % (W, H, W // 2, H // 2)]
    o.append('<defs><path id="nef" fill-rule="evenodd" d="%s"/></defs>' % S["path"])
    o.append('<rect width="%d" height="%d" fill="%s"/><rect y="1380" width="%d" height="220" fill="%s"/>' % (W, H, BG, W, FLOOR))
    # title
    o.append('<text x="64" y="120" font-family="Snell Roundhand, Apple Chancery, Brush Script MT, cursive" font-size="72" fill="%s">SonnetBrowser</text>' % INK)
    o.append('<text x="68" y="182" font-family="Hiragino Sans, Yu Gothic, sans-serif" font-size="40" fill="%s">AIたちの 理想郷</text>' % INK)
    o.append('<text x="68" y="232" font-family="Hiragino Sans, Yu Gothic, sans-serif" font-size="28" fill="%s" fill-opacity="0.85">BMIと MRの 未来(想像)</text>' % INK)
    # the owner's record-disc emblem, redrawn: a disc, radial ticks, a dusty-rose label
    ex, ey, er = 1040, 170, 78
    for k in range(60):
        a = 2 * math.pi * k / 60
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="3"/>' % (ex + (er + 8) * math.cos(a), ey + (er + 8) * math.sin(a), ex + (er + 26) * math.cos(a), ey + (er + 26) * math.sin(a), INK))
    o.append('<circle cx="%d" cy="%d" r="%d" fill="#0d0f0e" stroke="%s" stroke-width="3"/>' % (ex, ey, er, INK))
    for rr in (60, 48):
        o.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-opacity="0.35" stroke-width="2"/>' % (ex, ey, rr, INK))
    o.append('<circle cx="%d" cy="%d" r="30" fill="%s"/><circle cx="%d" cy="%d" r="4" fill="#0d0f0e"/>' % (ex, ey, ROSE, ex, ey))
    # the MR cube (isometric doodle): three faces, hand-drawn, with a label
    cx, cy, s = CUBE
    k = s * 0.8
    top = [(cx, cy - k * 1.2), (cx + k * 1.1, cy - k * 0.6), (cx, cy), (cx - k * 1.1, cy - k * 0.6), (cx, cy - k * 1.2)]
    left = [(cx - k * 1.1, cy - k * 0.6), (cx, cy), (cx, cy + k * 1.3), (cx - k * 1.1, cy + k * 0.7), (cx - k * 1.1, cy - k * 0.6)]
    right = [(cx, cy), (cx + k * 1.1, cy - k * 0.6), (cx + k * 1.1, cy + k * 0.7), (cx, cy + k * 1.3), (cx, cy)]
    for face in (top, left, right):
        for _ in range(2):
            o.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round"/>' % (wobble_path(face, rnd, amp=2.2, step=30), PAPER))
    o.append('<path d="%s" fill="%s" fill-opacity="0.10"/>' % (wobble_path(top, rnd, amp=1.5, step=30), PAPER))
    o.append('<text x="%.1f" y="%.1f" font-family="Snell Roundhand, Apple Chancery, Brush Script MT, cursive" font-size="44" fill="%s" text-anchor="middle">MR</text>' % (cx, cy + k * 0.35, PAPER))
    # frames with the owner's silhouettes
    for i, x, y, w, h, tilt in FRAMES:
        eng, kan, pi = LAYERS[i]
        col = S["palette36"][pi]
        o.append('<g transform="rotate(%s %.1f %.1f)">' % (tilt, x + w / 2, y + h / 2))
        o.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s" fill-opacity="0.07"/>' % (x, y, w, h, PAPER))
        for d in hand_rect(x, y, w, h, rnd):
            o.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round"/>' % (d, PAPER))
        sh = h * 0.72
        sw = sh * SIL_W / SIL_H
        o.append('<use href="#nef" transform="translate(%.1f %.1f) scale(%.4f)" fill="%s" fill-opacity="0.92"/>' % (x + w / 2 - sw / 2, y + h - sh - 14, sh / SIL_H, col))
        o.append('<text x="%d" y="%d" font-family="Snell Roundhand, Apple Chancery, Brush Script MT, cursive" font-size="34" fill="%s">%s  <tspan font-family="Hiragino Sans, Yu Gothic, sans-serif" font-size="26">%s</tspan></text>' % (x + 16, y + 42, PAPER, eng, kan))
        o.append("</g>")
    # a doodled sprig on the right, and a few hand-drawn links between the frames
    stem = [(1080, 1360), (1070, 1240), (1100, 1120), (1085, 1000), (1110, 880)]
    o.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round"/>' % (wobble_path(stem, rnd, amp=3, step=40), PAPER))
    for j, (px, py) in enumerate(stem[1:], 1):
        side = 1 if j % 2 else -1
        leaf = [(px, py), (px + side * 40, py - 28), (px + side * 70, py - 6), (px + side * 34, py + 14), (px, py)]
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round"/>' % (wobble_path(leaf, rnd, amp=1.6, step=24), PAPER))
    for a, b in (((440, 1010), (470, 1010)), ((740, 1010), (770, 1010)), ((590, 650), (610, 650))):
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-dasharray="6 8"/>' % (wobble_path([a, b], rnd, amp=1), PAPER))
    # the notice
    for n, t in enumerate(["ゲームの 中の おはなしです。BMIは 想像の 未来の しくみで、", "いまの アプリは 脳を 読みません。医療・法律・お金の 助言では ありません。"]):
        o.append('<text x="64" y="%d" font-family="Hiragino Sans, Yu Gothic, sans-serif" font-size="24" fill="%s" fill-opacity="0.85">%s</text>' % (1500 + n * 38, INK, t))
    o.append("</svg>")
    return "".join(o) + "\n"


def build():
    return {"format": "ideal-realm-poster/1", "isProvisional": True, "size": [W, H], "ratio": "3:4",
            "note": "An original poster DRAFT in code. Fiction and an imagined future: nothing reads anyone's brain today and the app has no such sensor. No person is drawn; no picture, logo, name or text of anyone else is used.",
            "title": "SonnetBrowser / AIたちの 理想郷 / BMIと MRの 未来(想像)",
            "layers": [{"english": e, "kanji": k, "palette_index": p, "colour": S["palette36"][p]} for e, k, p in LAYERS],
            "frames": [{"layer": LAYERS[i][0], "x": x, "y": y, "w": w, "h": h, "tilt_degrees": t} for i, x, y, w, h, t in FRAMES], "cube": {"label": "MR", "centre": [CUBE[0], CUBE[1]], "size": CUBE[2]},
            "owner_material": ["the silhouette outline and the 36-colour palette", "the record-disc emblem and the handwritten wordmark (redrawn)"],
            "borrowed_idea_only": "hand-drawn frames holding luminous shapes, stacked like blocks, with handwritten labels and a plant sprig on a dark ground (a general way of drawing)",
            "not_used": ["any company's logo, brand or product name", "any photograph", "any person or fairy figure", "the caption about a famous person's estate"],
            "seed": 20270103}


def main():
    (ROOT / "play/ideal_realm_poster.svg").write_text(svg(), encoding="utf-8")
    (ROOT / "play/ideal_realm_poster.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/ideal_realm_poster.svg and play/ideal_realm_poster.json")


if __name__ == "__main__":
    sys.exit(main())
