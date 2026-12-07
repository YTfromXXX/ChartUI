"""Build carpet.html: three indicator curves on the LEGO carpet, all on the permanent Y axis."""
import importlib.util, json
from pathlib import Path

here = Path(__file__).parent
spec = importlib.util.spec_from_file_location("neo", here / "neo.py")
N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
E = importlib.util.module_from_spec(importlib.util.spec_from_file_location("engine", here / "engine.py"))
E.__spec__.loader.exec_module(E)
ATTACHED = ("ma_cross", "rsi_side", "roc_side", "mfi_side")


def data(seed: int = 5, n: int = 90) -> dict:
    run = N.run(seed, n, ATTACHED)
    run["engine"] = E.from_run(run)
    return run


def build() -> str:
    return (here / "carpet.template.html").read_text().replace("__DATA__", json.dumps(data()))


if __name__ == "__main__":
    (here / "carpet.html").write_text(build())
