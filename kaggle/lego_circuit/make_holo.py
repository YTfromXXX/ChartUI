"""Build holo.html: the 2D knot card (bagpipe shape, two loops cut at once), two hologram panels (camera side, subject side) and a rhythm strip.

The scene is made from the seeded toy rack at its first Bollinger strike and saved as a .vdna card (vdna.py), whose hex is embedded and decoded in the page.
Nothing here forecasts a market: the "predicted" points are a damped straight-line continuation of the last three bars, shown only to give the rhythm something to follow.
"""
import importlib.util, json
from pathlib import Path

here = Path(__file__).parent


def load(name):
    s = importlib.util.spec_from_file_location(name, here / f"{name}.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


N, S, V, Q = load("neo"), load("shapes"), load("vdna"), load("quipu")
BPM = 90


def scale(v: float) -> int:
    """Permanent-axis reading (-1..1) to an integer 0..100 for a cord."""
    return round((N._clip(v) + 1) * 50)


def scene(seed: int = 5, n: int = 90) -> dict:
    xs = N.synth_prices(seed, n)
    vs = N.synth_volumes(seed, xs)
    bolts = S.bolts(xs)
    if not bolts:
        raise ValueError("no strike in this seed")
    bar = bolts[0]["bar"]
    letters = "ABCDEF"

    def cords(i):
        return {letters[k]: scale(N.CURVES[name](xs, i, vs)) for k, name in enumerate(N.CHAMBERS)}

    before, after = cords(bar - 1), cords(bar)
    z = [N.bollinger_z(xs, i) for i in range(n)]
    past = z[bar - 7: bar + 1]
    slope = (past[-1] - past[-3]) / 2
    future, y = [], past[-1]
    for k in range(8):
        slope *= 0.8
        y = N._clip(y + slope)
        future.append(round(y, 3))
    rhythm = [(i, N._clip(v)) for i, v in enumerate(past + future)]
    card = V.encode(BPM, seed, after, [{"bar": bar, "loops_cut": 2, "retied_mask": 0b111111}], rhythm)
    return {"bpm": BPM, "bar": bar, "kind": bolts[0]["kind"], "before": before, "after": after,
            "past": [round(v, 3) for v in past], "future": future, "vdna_hex": card.hex(), "vdna_bytes": len(card)}


def build() -> str:
    return (here / "holo.template.html").read_text().replace("__DATA__", json.dumps(scene()))


if __name__ == "__main__":
    (here / "holo.html").write_text(build())
