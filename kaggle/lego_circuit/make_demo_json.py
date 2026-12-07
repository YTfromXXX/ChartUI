"""Write lib/animalDemoRack.json: the carpet run (curves, spring, engine) for the Animal chart's demo mode."""
import importlib.util, json
from pathlib import Path

here = Path(__file__).parent
spec = importlib.util.spec_from_file_location("make_carpet", here / "make_carpet.py")
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
OUT = here.parents[1] / "lib" / "animalDemoRack.json"


def payload() -> dict:
    d = M.data()
    return {"note": "synthetic toy data, not market data", "seed": d["seed"], "yAxis": d["y_axis"],
            "attached": d["attached"], "curves": d["curves"],
            "handles": {"count": len(d["handles"]["handles"]), "mass": d["handles"]["total_mass"],
                        "density": d["handles"]["density"]},
            "bars": [{"signals": b["signals"], "kakuhen": b["kakuhen"]} for b in d["bars"]],
            "engine": d["engine"]}


if __name__ == "__main__":
    OUT.write_text(json.dumps(payload(), separators=(",", ":")) + "\n")
