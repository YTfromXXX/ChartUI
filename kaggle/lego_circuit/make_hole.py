"""Build frame_hole.html: the frames drawn in it are made by parts.frame_pack (so they verify)."""
import importlib.util, json, random
from pathlib import Path

here = Path(__file__).parent
spec = importlib.util.spec_from_file_location("parts", here / "parts.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)


def frames(seed: int = 7, n: int = 24) -> list[dict]:
    rnd = random.Random(seed)
    order = ["PEG_IN", "CUT_THROUGH", "VERIFY_OK", "PEG_OUT"]
    out = []
    for i in range(n):
        phase = order[i % 4] if rnd.random() > 0.1 else "VERIFY_WARN"
        lane = rnd.choice(["METAL", "ANIMAL", "CRYPTO", "META"])
        f = P.frame_pack(lane, phase, rnd.randrange(65536), coord=i % 256)
        out.append({"hex": f.hex(), "lane": lane, "phase": phase})
    return out


def build() -> str:
    tpl = (here / "frame_hole.template.html").read_text()
    return tpl.replace("__FRAMES__", json.dumps(frames()))


if __name__ == "__main__":
    (here / "frame_hole.html").write_text(build())
