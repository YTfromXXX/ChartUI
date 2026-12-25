#!/usr/bin/env python3
"""Render the 19-channel door dock (plus luna-6's slot 20) as ONE self-contained animated SVG: a "moving picture" of the door states.

  python tools/render_dock_svg.py [--out docs/mobile/dock_demo.svg] [--offline]

Why an image: it needs no CSS framework, no script and no network, so it cannot clash with Tailwind or Bootstrap, and it works inside an <img> tag, a
WebView, a car head unit or an Unity UI texture. Animation is SMIL inside the file; users who ask their system for reduced motion see the still picture.
The picture is DEMO / PROVISIONAL: door states come from the local rules and say nothing about signatures beyond what the rules already show.
"""
import argparse
import pathlib
import sys
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from python_vm_api import vm_bridge as vb  # noqa: E402

W, H, COLS, CW, CH, GAP, TOP = 920, 560, 5, 164, 104, 14, 92
STYLE = {"AVAILABLE": ("#12a594", "#0b3b38", "available"), "DO_NOT_DISTURB": ("#f5a524", "#47310a", "do not disturb"),
         "NO_ENTRY": ("#e5484d", "#4a1517", "no entry"), "ZZZ": ("#6e8bd6", "#1a2447", "zzz")}


def fit(text, units=24):
    """Shorten to a width budget where East Asian wide characters count double, so labels stay inside the card."""
    import unicodedata
    out, used = "", 0
    for ch in text:
        w = 2 if unicodedata.east_asian_width(ch) in "WF" else 1
        if used + w > units:
            return out.rstrip() + "…"
        out, used = out + ch, used + w
    return out


def slot_xy(i):
    r, c = divmod(i, COLS)
    return 24 + c * (CW + GAP), TOP + r * (CH + GAP)


def door(i, label, state, name):
    x, y = slot_xy(i)
    edge, fill, word = STYLE[state]
    g = ['<g id="slot%d" data-state="%s">' % (i + 1, state),
         '<rect x="%d" y="%d" width="%d" height="%d" rx="14" fill="%s" stroke="%s" stroke-width="3"/>' % (x, y, CW, CH, fill, edge),
         '<text x="%d" y="%d" fill="#e8eef5" font-size="13" font-family="sans-serif">%s</text>' % (x + 12, y + 24, escape(name)),
         '<text x="%d" y="%d" fill="#9fb0c3" font-size="11" font-family="sans-serif">%s</text>' % (x + 12, y + 42, escape(fit(label))),
         '<text x="%d" y="%d" fill="%s" font-size="15" font-weight="bold" font-family="sans-serif">%s</text>' % (x + 12, y + CH - 14, edge, word.upper())]
    m = ['<g class="motion">']
    if state == "AVAILABLE":
        m.append('<rect x="%d" y="%d" width="%d" height="%d" rx="14" fill="none" stroke="%s" stroke-width="3"><animate attributeName="stroke-opacity" values="0.25;1;0.25" dur="3.2s" repeatCount="indefinite"/></rect>' % (x, y, CW, CH, edge))
    elif state == "DO_NOT_DISTURB":
        m.append('<rect x="%d" y="%d" width="%d" height="%d" rx="14" fill="%s"><animate attributeName="fill-opacity" values="0;0.28;0" dur="1.6s" repeatCount="indefinite"/></rect>' % (x, y, CW, CH, edge))
    elif state == "ZZZ":
        for k, (dx, size) in enumerate(((112, 14), (126, 18), (142, 22))):
            m.append('<text x="%d" y="%d" fill="%s" font-size="%d" font-family="sans-serif" opacity="0">z<animate attributeName="opacity" values="0;1;0" dur="3s" begin="%.1fs" repeatCount="indefinite"/>'
                     '<animate attributeName="y" values="%d;%d" dur="3s" begin="%.1fs" repeatCount="indefinite"/></text>' % (x + CW - 46 + k * 12, y + 44, edge, size, k * 0.8, y + 44, y + 14, k * 0.8))
    else:
        m.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="4" stroke-opacity="0.8"/>' % (x + CW - 52, y + 18, x + CW - 14, y + 56, edge))
    m.append("</g>")
    return "\n".join(g + m + ["</g>"])


def render(offline=False):
    dock = vb.channel_dock(offline)
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-labelledby="t d">' % (W, H, W, H),
             "<title id=\"t\">Channel door dock (DEMO / PROVISIONAL)</title>",
             "<desc id=\"d\">Nineteen channels and the luna-6 slot with their door states: available, do not disturb, no entry or zzz. Simulated; not a signature status.</desc>",
             "<style>@media (prefers-reduced-motion: reduce){.motion{display:none}}</style>",
             '<rect width="%d" height="%d" fill="#0d1117"/>' % (W, H),
             '<text x="24" y="40" fill="#e8eef5" font-size="22" font-weight="bold" font-family="sans-serif">Channel dock</text>',
             '<text x="24" y="66" fill="#f5a524" font-size="13" font-family="sans-serif">DEMO / PROVISIONAL: simulated door states (%s view); not a signature or receipt status</text>' % ("luna-6 offline" if offline else "local rules")]
    for i, c in enumerate(dock):
        parts.append(door(i, c["label"], c["doorState"], "Ch.%d" % c["channelId"]))
    parts.append(door(19, "offline engine, no API", "AVAILABLE", "Slot 20 luna-6"))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs/mobile/dock_demo.svg"))
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    svg = render(a.offline)
    pathlib.Path(a.out).write_text(svg, encoding="utf-8")
    print("[dock_svg] wrote %s (%d bytes)" % (a.out, len(svg.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
