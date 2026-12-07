"""Build mesh.html: Bollinger jagged cloud, barbed wire, lightning and MT5-style RSI on the lattice mesh."""
import importlib.util, json
from pathlib import Path

here = Path(__file__).parent
spec = importlib.util.spec_from_file_location("shapes", here / "shapes.py")
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)


def data(seed: int = 5, n: int = 90) -> dict:
    xs = S.N.synth_prices(seed, n)
    return dict(S.build(xs), seed=seed, prices=xs)


def build() -> str:
    return (here / "mesh.template.html").read_text().replace("__DATA__", json.dumps(data()))


if __name__ == "__main__":
    (here / "mesh.html").write_text(build())
