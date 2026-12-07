"""Build carpet.html: three indicator curves on the LEGO carpet, all on the permanent Y axis."""
import importlib.util, json
from pathlib import Path

here = Path(__file__).parent
spec = importlib.util.spec_from_file_location("neo", here / "neo.py")
N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
ATTACHED = ("ma_cross", "rsi_side", "roc_side", "mfi_side")


def data(seed: int = 5, n: int = 90) -> dict:
    return N.run(seed, n, ATTACHED)


def build() -> str:
    return (here / "carpet.template.html").read_text().replace("__DATA__", json.dumps(data()))


if __name__ == "__main__":
    (here / "carpet.html").write_text(build())
