#!/usr/bin/env python3
"""Purr fairy: a phone-screen concept for turning a house cat's purr into a gentle, in-character message from a fairy (design + small offline demo).

  python nurse_station/purr_fairy.py --out DIR        writes one portrait SVG per state (390 x 844, the common phone logical size, with safe-area margins)

READ THIS FIRST. "情欲" is read here as 欲求 (what the cat seems to want: calm, food, attention, play), NOT as anything sexual; mating calls are yowls, not purrs, and are out of scope.
A purr cannot reveal a cat's feelings with certainty. The audio rules below are a crude, PROVISIONAL (仮) demonstration of two things the literature is said to report
(a low steady purr, and a purr with a higher-pitched cry-like component when a cat is asking for something); verify them before relying on them. The app must never diagnose:
a cat that purrs oddly, eats or drinks differently, or hides, should be seen by a vet. All processing is on the phone's own microphone; nothing is uploaded.
The fairy is a modest, abstract silhouette in the gemBlue palette (the side-menu fairy colour), drawn with plain vector shapes; no artwork from anywhere is used.
"""
import argparse
import math
import pathlib
import sys
from xml.sax.saxutils import escape

W, H = 390, 844
SAFE = {"top": 47, "bottom": 34, "side": 16}
GEM_BLUE = {"base": "#2E6BE6", "light": "#8FB4FF", "dark": "#173F94"}          # = Gems.gemBlue() in sonnet-browser
LINE_MAX_CHARS = 14                    # per line, full-width characters; the bubble holds two lines
STATES = {
    "content": {"label": "くつろぎ", "pose": "standing, hands folded", "expression": "eyes softly closed, small smile", "gesture": "slow wing flutter",
                "line": "ふわふわ…いい気分みたいね。"},
    "solicit_food": {"label": "ごはんの催促", "pose": "standing, one hand raised", "expression": "eyes wide, eyebrows up", "gesture": "points to an imaginary bowl",
                     "line": "ねえねえ、ごはんの時間かも？"},
    "attention": {"label": "かまって", "pose": "leaning forward, hands behind back", "expression": "eyes bright, head tilted", "gesture": "small wave",
                  "line": "こっち見て、ってさ。なでてみる？"},
    "play": {"label": "遊びたい", "pose": "light stance on tiptoe", "expression": "wide grin", "gesture": "twirls a ribbon",
             "line": "ひらひら、追いかけたい気分！"},
    "unwell_watch": {"label": "いつもと違う？", "pose": "standing close, hands clasped", "expression": "gentle, concerned", "gesture": "none, steady",
                     "line": "続くようなら獣医さんへ。"},
}
CONTEXTS = ("none", "before_meal", "after_play", "seems_off")
# audio class x context -> state. Audio alone gives at most three classes; the other states need the person's tap.
SUGGEST = {("calm", "none"): "content", ("calm", "before_meal"): "solicit_food", ("calm", "after_play"): "content", ("calm", "seems_off"): "unwell_watch",
           ("asking", "none"): "attention", ("asking", "before_meal"): "solicit_food", ("asking", "after_play"): "play", ("asking", "seems_off"): "unwell_watch",
           ("unclear", "none"): "content", ("unclear", "before_meal"): "solicit_food", ("unclear", "after_play"): "play", ("unclear", "seems_off"): "unwell_watch"}
LOW = [25 + 5 * i for i in range(6)]            # 25..50 Hz: the steady purr
HIGH = [220 + 20 * i for i in range(16)]        # 220..520 Hz: a cry-like component (reported in the literature; verify)
MIN_POWER = 1e-6
ASKING_RATIO = 0.25
CALM_RATIO = 0.05


def goertzel_power(samples, rate, freq):
    n = len(samples)
    k = 2 * math.cos(2 * math.pi * freq / rate)
    s1 = s2 = 0.0
    for x in samples:
        s1, s2 = x + k * s1 - s2, s1
    return (s1 * s1 + s2 * s2 - k * s1 * s2) / (n * n)


def classify(samples, rate):
    """'calm' | 'asking' | 'unclear' from band energies of a mono clip (>= 1 s, rate >= 1200 Hz). Provisional rule of thumb, not a measurement of feelings."""
    if rate < 1200 or len(samples) < rate:
        raise ValueError("need at least one second of audio sampled at 1200 Hz or more")
    low = sum(goertzel_power(samples, rate, f) for f in LOW)
    high = sum(goertzel_power(samples, rate, f) for f in HIGH)
    if low + high < MIN_POWER or low < high * 0.1:
        return "unclear"
    ratio = high / (low + high)
    return "asking" if ratio >= ASKING_RATIO else "calm" if ratio <= CALM_RATIO else "unclear"


def suggest(audio_class, context="none"):
    if (audio_class, context) not in SUGGEST:
        raise ValueError("unknown audio class or context")
    return SUGGEST[(audio_class, context)]


def text_width(text, size):
    """Generous width estimate: full-width characters count 1.0 em, others 0.62 em."""
    import unicodedata
    return sum(size * (1.0 if unicodedata.east_asian_width(c) in "WF" else 0.62) for c in text)


def lines_of(text):
    """Split the line into at most two bubble lines of LINE_MAX_CHARS characters."""
    parts = [text[i:i + LINE_MAX_CHARS] for i in range(0, len(text), LINE_MAX_CHARS)]
    if len(parts) > 2:
        raise ValueError("a bubble line is at most two rows of %d characters" % LINE_MAX_CHARS)
    return parts


def layout():
    """Rectangles (x, y, w, h) of the screen's parts. All inside the safe area, none overlapping."""
    x0, x1 = SAFE["side"], W - SAFE["side"]
    top, bottom = SAFE["top"], H - SAFE["bottom"]
    return {"title": (x0, top, x1 - x0, 40), "bubble": (x0 + 12, top + 56, x1 - x0 - 24, 92), "fairy": (x0 + 40, top + 176, x1 - x0 - 80, 410),
            "state": (x0, top + 596, x1 - x0, 64), "context": (x0, top + 668, x1 - x0, 44), "note": (x0, bottom - 36, x1 - x0, 32)}


def fits():
    r = layout()
    inside = all(x >= SAFE["side"] and y >= SAFE["top"] and x + w <= W - SAFE["side"] and y + h <= H - SAFE["bottom"] for x, y, w, h in r.values())
    rects = sorted(r.values(), key=lambda t: t[1])
    clear = all(a[1] + a[3] + 4 <= b[1] for a, b in zip(rects, rects[1:]))
    return inside and clear


def fairy_svg(x, y, w, h, state):
    cx = x + w / 2
    g = GEM_BLUE
    wing = 'fill="%s" fill-opacity="0.45" stroke="%s" stroke-width="2"' % (g["light"], g["base"])
    out = ['<g id="fairy" data-pose="%s">' % escape(STATES[state]["pose"]),
           '<ellipse cx="%.0f" cy="%.0f" rx="62" ry="108" transform="rotate(-24 %.0f %.0f)" %s/>' % (cx - 78, y + 150, cx - 78, y + 150, wing),
           '<ellipse cx="%.0f" cy="%.0f" rx="62" ry="108" transform="rotate(24 %.0f %.0f)" %s/>' % (cx + 78, y + 150, cx + 78, y + 150, wing),
           '<circle cx="%.0f" cy="%.0f" r="46" fill="#F3D9C6"/>' % (cx, y + 70),
           '<path d="M %.0f %.0f q 46 -60 92 0 q -10 -14 -46 -16 q -36 2 -46 16 z" fill="%s"/>' % (cx - 46, y + 62, g["dark"]),
           '<path d="M %.0f %.0f L %.0f %.0f L %.0f %.0f Z" fill="%s" stroke="%s" stroke-width="3"/>' % (cx - 30, y + 116, cx + 30, y + 116, cx, y + 330, g["base"], g["dark"]),
           '<rect x="%.0f" y="%.0f" width="60" height="22" rx="11" fill="%s"/>' % (cx - 30, y + 110, g["light"]),
           '<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#F3D9C6" stroke-width="10" stroke-linecap="round"/>' % (cx - 24, y + 140, cx - 66, y + 200),
           '<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#F3D9C6" stroke-width="10" stroke-linecap="round"/>' % (cx + 24, y + 140, cx + 66, y + 200),
           '<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#F3D9C6" stroke-width="9" stroke-linecap="round"/>' % (cx - 10, y + 330, cx - 12, y + 410),
           '<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="#F3D9C6" stroke-width="9" stroke-linecap="round"/>' % (cx + 10, y + 330, cx + 12, y + 410),
           '<circle cx="%.0f" cy="%.0f" r="5" fill="#2b2b2b"/><circle cx="%.0f" cy="%.0f" r="5" fill="#2b2b2b"/>' % (cx - 16, y + 72, cx + 16, y + 72),
           '<path d="M %.0f %.0f q 12 10 24 0" fill="none" stroke="#2b2b2b" stroke-width="3" stroke-linecap="round"/>' % (cx - 12, y + 92)]
    out.append("</g>")
    return "\n".join(out)


def render_svg(state):
    if state not in STATES:
        raise ValueError("unknown state")
    s, r = STATES[state], layout()
    bx, by, bw, bh = r["bubble"]
    rows = lines_of(s["line"])
    text = "".join('<text x="%d" y="%d" font-size="20" font-family="sans-serif" fill="#10203f">%s</text>' % (bx + 18, by + 38 + 34 * i, escape(row)) for i, row in enumerate(rows))
    fx, fy, fw, fh = r["fairy"]
    sx, sy, sw, sh = r["state"]
    cx_, cy_, cw_, ch_ = r["context"]
    nx, ny, nw, nh = r["note"]
    tx, ty, tw, th = r["title"]
    chips = "".join('<rect x="%d" y="%d" width="%d" height="32" rx="16" fill="#1b2438" stroke="%s"/><text x="%d" y="%d" font-size="13" font-family="sans-serif" fill="#cfe0ff" text-anchor="middle">%s</text>'
                    % (cx_ + i * (cw_ // 3 + 2), cy_ + 6, cw_ // 3 - 6, GEM_BLUE["base"], cx_ + i * (cw_ // 3 + 2) + (cw_ // 3 - 6) // 2, cy_ + 27, escape(t))
                    for i, t in enumerate(("ごはん前", "遊んだ後", "いつもと違う")))
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-labelledby="t d" data-state="%s">' % (W, H, W, H, state),
             '<title id="t">Purr fairy: %s</title>' % escape(s["label"]),
             '<desc id="d">Concept screen, simulated. The fairy answers in character; it is not a diagnosis of the cat.</desc>',
             '<rect width="%d" height="%d" fill="#0d1424"/>' % (W, H),
             '<text x="%d" y="%d" font-size="18" font-weight="bold" font-family="sans-serif" fill="%s">Purr fairy · DEMO</text>' % (tx, ty + 26, GEM_BLUE["light"]),
             '<rect x="%d" y="%d" width="%d" height="%d" rx="18" fill="#e8f0ff"/>' % (bx, by, bw, bh),
             '<path d="M %d %d l 16 22 l 16 -22 z" fill="#e8f0ff"/>' % (bx + bw // 2 - 16, by + bh - 2), text,
             fairy_svg(fx, fy, fw, fh, state),
             '<rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="#16203a" stroke="%s"/>' % (sx, sy, sw, sh, GEM_BLUE["base"]),
             '<text x="%d" y="%d" font-size="17" font-family="sans-serif" fill="#e8f0ff">%s</text>' % (sx + 14, sy + 24, escape(s["label"])),
             '<text x="%d" y="%d" font-size="12" font-family="sans-serif" fill="#9fb4d9">%s</text>' % (sx + 14, sy + 42, escape(s["expression"])),
             '<text x="%d" y="%d" font-size="12" font-family="sans-serif" fill="#9fb4d9">%s</text>' % (sx + 14, sy + 58, escape(s["gesture"])),
             chips,
             '<text x="%d" y="%d" font-size="11" font-family="sans-serif" fill="#f5a524">DEMO · not a diagnosis · see a vet if unsure</text>' % (nx, ny + 20),
             "</svg>"]
    return "\n".join(parts) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for st in STATES:
        (out / ("purr_fairy_%s.svg" % st)).write_text(render_svg(st), encoding="utf-8")
    print("[purr_fairy] wrote %d screens (%dx%d) to %s" % (len(STATES), W, H, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
