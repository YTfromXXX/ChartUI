"""Geometry of the 'flower' and 'hair' spins: a golden-angle flower (Vogel's model) and a three-strand braid, drawn as plain SVG. Deterministic and offline.

The golden angle is 180 * (3 - sqrt(5)) degrees (about 137.5 degrees). The flower is the paper's image of an ordered spiral with a centre; the braid is an image of strands that cross and have no centre.
Both are pictures for a story, not claims about biology or medicine."""
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
GOLDEN_ANGLE_DEG = 180 * (3 - math.sqrt(5))


def flower_points(n=89, c=9.0, cx=150.0, cy=150.0):
    pts = []
    for k in range(n):
        r = c * math.sqrt(k)
        a = math.radians(k * GOLDEN_ANGLE_DEG)
        pts.append((round(cx + r * math.cos(a), 3), round(cy + r * math.sin(a), 3)))
    return pts


def braid_strands(strands=3, steps=60, width=260.0, amp=16.0, turns=3.0, x0=320.0, y0=150.0):
    paths = []
    for s in range(strands):
        ph = 2 * math.pi * s / strands
        paths.append([(round(x0 + width * i / steps, 3), round(y0 + amp * math.sin(2 * math.pi * turns * i / steps + ph), 3)) for i in range(steps + 1)])
    return paths


def render_svg():
    dots = "".join('<circle cx="%s" cy="%s" r="%s" fill="%s" fill-opacity="0.85"/>' % (x, y, 2 + (k % 3), "#D7263D" if k % 2 == 0 else "#F3B1BA") for k, (x, y) in enumerate(flower_points()))
    cols = ("#2E6BE6", "#8FB4FF", "#173F94")
    hair = "".join('<polyline points="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round"/>' % (" ".join("%s,%s" % p for p in path), cols[i]) for i, path in enumerate(braid_strands()))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 300" role="img" aria-labelledby="t d">'
            '<title id="t">Flower and hair</title><desc id="d">A golden-angle flower of 89 dots on the left and a three-strand braid on the right.</desc>'
            '<rect width="620" height="300" fill="#0B3A47"/>' + dots + hair + "</svg>\n")


if __name__ == "__main__":
    (HERE / "play/spin_flower_hair.svg").write_text(render_svg(), encoding="utf-8")
    print("wrote play/spin_flower_hair.svg")
