"""Draws the silhouette simulation as one SVG (offline, toy segmenter): penguin tracks with 19+3 points, the ocarina stand-in, and the 7 co-signature effect levels.
Usage: python3 make_silhouette_sim.py out.svg"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cure_oracle.qpu_lego import silhouette as S

BG, INK, TRACK = "#162226", "#E6F4F1", ["#EF476F", "#00BBF9", "#FFD166"]
CELL = 8


def mask_svg(m, color, ox, oy):
    return "".join(f'<rect x="{ox + x * CELL // 2}" y="{oy + y * CELL // 2}" width="{CELL // 2}" height="{CELL // 2}" fill="{color}" fill-opacity=".55"/>' for x, y in sorted(m))


def pts_svg(m, ox, oy):
    p = S.points(m)
    xs, ys = [x for x, _ in m], [y for _, y in m]
    x0, y0, span = min(xs), min(ys), max(max(xs) - min(xs), max(ys) - min(ys), 1)
    def at(q):
        return ox + (x0 + q[0] * span / 255) * CELL / 2 + 2, oy + (y0 + q[1] * span / 255) * CELL / 2 + 2
    out = "".join(f'<circle cx="{at(q)[0]:.1f}" cy="{at(q)[1]:.1f}" r="2.2" fill="{INK}"/>' for q in p["skeleton"])
    return out + "".join(f'<circle cx="{at(q)[0]:.1f}" cy="{at(q)[1]:.1f}" r="4" fill="none" stroke="#FFD166" stroke-width="1.6"/>' for q in p["epidermis"])


def shuriken(cx, cy, level, r=34):
    n = 3 + level
    col = S.PALETTE[level - 1]
    pts = []
    for i in range(2 * n):
        a = math.pi * i / n - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.38
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return (f'<polygon points="{" ".join(pts)}" fill="{col}" fill-opacity=".9" stroke="{INK}" stroke-width="1"/>'
            f'<circle cx="{cx}" cy="{cy}" r="6" fill="{BG}"/><text x="{cx}" y="{cy + r + 18}" fill="{INK}" font-size="12" text-anchor="middle">level {level} · {6 * level} rpm</text>')


def main(out):
    parts, tr, frames = [], S.Tracker(), {}
    for t in range(7):
        frames[t] = tr.step(S.scene(t), "penguin")
    for k, t in enumerate((0, 3, 4, 6)):
        ox, oy = 20 + k * 270, 60
        parts.append(f'<rect x="{ox}" y="{oy}" width="256" height="160" fill="#0F1A1D" stroke="#26A69A"/>')
        for tid, m in frames[t].items():
            parts.append(mask_svg(m, TRACK[tid % 3], ox, oy) + pts_svg(m, ox, oy))
        hints = "/".join(S.fiku_hint(S.points(m)) for m in frames[t].values())
        parts.append(f'<text x="{ox}" y="{oy - 10}" fill="{INK}" font-size="12">t={t} · tracks {",".join(map(str, sorted(frames[t])))} · hint {hints}</text>')
    oc = S.Mask(S.ocarina(24, 20))
    parts.append('<rect x="20" y="270" width="256" height="160" fill="#0F1A1D" stroke="#26A69A"/>' + mask_svg(oc, "#E6F4F1", 20, 270).replace('.55', '.35') + pts_svg(oc, 20, 270))
    parts.append(f'<text x="20" y="260" fill="{INK}" font-size="12">ocarina stand-in · 19+3 points · hint {S.fiku_hint(S.points(oc))}</text>')
    parts.append(f'<text x="300" y="260" fill="{INK}" font-size="12">colour effect level = 1 + valid registered co-signers (max 7), set by the verifier</text>')
    for i in range(7):
        parts.append(shuriken(330 + i * 110, 345, i + 1))
    parts.append(f'<text x="20" y="30" fill="{INK}" font-size="16" font-weight="600">Silhouette simulation (toy segmenter, no vision model, no key, no network)</text>')
    parts.append(f'<text x="20" y="470" fill="#80CBC4" font-size="12">detector → tracker + memory bank (3) → 22 points → silhouette/1 claim, signed by the player\'s own key. Dots = skeleton (19), rings = epidermis (3).</text>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="490" font-family="Inter, sans-serif"><rect width="100%" height="100%" fill="{BG}"/>{"".join(parts)}</svg>'
    Path(out).write_text(svg)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "silhouette_sim.svg")
