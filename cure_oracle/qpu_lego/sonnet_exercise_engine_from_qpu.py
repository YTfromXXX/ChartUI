"""Sonnet exercise engine: 420 qubits = 14 lines x 10 syllables x 3 qubits, in 28 cells of 15 (two cells per line, five syllables per cell).

Each syllable's 3 qubits give: bit 0 = stress (1 strong), bits 1-2 = a pitch step 0..3. One measurement of the whole register is one practice sheet:
14 lines with a stress pattern and a pitch contour, and how far each line is from the iambic ideal (weak-strong x 5). Practice material only.
"""
from __future__ import annotations

import numpy as np

from . import qpu

LINES, SYLLABLES, BITS = 14, 10, 3
SPEC = qpu.uniform("sonnet-exercise", 1, LINES * SYLLABLES * BITS, 15)      # 420 qubits, 28 cells
IAMBIC = [i % 2 for i in range(SYLLABLES)]                                  # weak, strong, weak, strong ...


def sheet(seed: int = 0, mente: list[float] | None = None) -> dict:
    """One measurement shot of the 420-qubit layout, read as a 14-line practice sheet."""
    bits = qpu.sample(SPEC, mente, shots=1, seed=seed)[0].reshape(LINES, SYLLABLES, BITS)
    lines = []
    for row in bits:
        stress = [int(b[0]) for b in row]
        steps = [int(b[1]) * 2 + int(b[2]) for b in row]
        lines.append({"stress": "".join("/" if s else "x" for s in stress), "steps": steps,
                      "iambic_distance": sum(a != b for a, b in zip(stress, IAMBIC))})
    return {"layout": qpu.layout_id(SPEC), "seed": seed, "lines": lines, "mean_iambic_distance": float(np.mean([l["iambic_distance"] for l in lines]))}
