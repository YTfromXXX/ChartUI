"""Build tube.html: a glass tube tied in a trefoil knot with six streams of matter (one per chamber of the toy rack).

The streams' lanes drift with each chamber's curve reading on the permanent -1..+1 axis; where two lanes meet inside the tube, a collision flashes.
Data is the seeded toy series (neo.synth_prices), not market data. The page draws with the 2D canvas (no WebGL, no network code); a three.js/R3F version is the later step.
"""
import importlib.util, json
from pathlib import Path

here = Path(__file__).parent


def load(name):
    s = importlib.util.spec_from_file_location(name, here / f"{name}.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


N = load("neo")


def scene(seed: int = 5, n: int = 160) -> dict:
    xs = N.synth_prices(seed, n)
    vs = N.synth_volumes(seed, xs)
    curves = {c: [round(N._clip(N.CURVES[c](xs, i, vs)), 3) for i in range(n)] for c in N.CHAMBERS}
    return {"seed": seed, "chambers": list(N.CHAMBERS), "curves": curves, "n": n}


def build() -> str:
    return (here / "tube.template.html").read_text().replace("__DATA__", json.dumps(scene()))


if __name__ == "__main__":
    (here / "tube.html").write_text(build())


def export_demo(path: Path) -> None:
    """Writes the viewer's input (toy curves + tubespec) as JSON for components/3d/GlassTubeKnot.tsx."""
    mm = load("tubespec")
    d = scene()
    d["tubespec"] = mm.make()
    path.write_text(json.dumps(d, separators=(",", ":")))
