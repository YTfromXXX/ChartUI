"""Build panel4.html: MWEB public-fields view (synthetic) beside the 6-byte proxy, with the NEO rack below."""
import importlib.util, json, random
from pathlib import Path

here = Path(__file__).parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, here / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


P, N = load("parts"), load("neo")


def data(seed: int = 5) -> dict:
    run = N.run(seed, 90)
    rnd = random.Random(seed)
    left, right = [], []
    for b in run["bars"]:
        # left: only public-looking fields, all invented: opaque 33-byte point, kernel count, peg events
        left.append({"commit": rnd.randbytes(33).hex()[:12], "kernels": rnd.randrange(1, 9),
                     "peg": rnd.choice(["", "", "in", "out"])})
        phase = "VERIFY_OK" if b["kakuhen"] else "CUT_THROUGH"
        f = P.frame_pack("CRYPTO", phase, int((b["price"] % 1) * 65535), coord=b["i"] % 256)
        right.append(f.hex())
    return {"run": run, "left": left, "right": right}


def build() -> str:
    return (here / "panel4.template.html").read_text().replace("__DATA__", json.dumps(data()))


if __name__ == "__main__":
    (here / "panel4.html").write_text(build())
