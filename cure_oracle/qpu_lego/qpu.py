"""qpu.py: the register layout (v1 = 136 qubits, v2 = 256), its LEGO-cell notation, hologram coordinates, MENTE slots, resource ledger,
hardware job packing, block-wise sampling and analysis.

Notation (one reading of "GHOST/SHELL // :: TOTAL/CELL ||"; change the definitions, keep the idea):
    GHOST 17 // SHELL 136 :: TOTAL 136 || CELL 8x17
  SHELL = physical qubits, GHOST = logical units (one per cell), `//` = how many shell qubits fold into ghosts (integer division by the cell size),
  TOTAL = all qubits, `||` = the cells run side by side and independent of each other, CELL 8x17 = 17 cells of 8.

Honesty rules: a layout is a plan, not a computer. Each cell (at most 16 qubits) is simulated exactly on its own; cells are independent, so the joint
state is a product state (a plan of independent blocks, with no entanglement between blocks). Nothing here is "quantum-secure", and nothing here reaches IBM or any network.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass

import numpy as np

from .sim import MAX_CELL, State

GOLDEN_ANGLE = math.pi * (3 - math.sqrt(5))
BRICKS = {"free": 1024, "optional": 2024}          # LEGO bricks that stand for one qubit in the picture (free tier / optional tier)
MAX_FULL_SIM = 26                                   # beyond this a whole-register statevector is not practical on one machine


@dataclass(frozen=True)
class QpuSpec:
    name: str
    version: int
    cell_sizes: tuple[int, ...]

    def __post_init__(self):
        if not self.cell_sizes or any(not 1 <= c <= MAX_CELL for c in self.cell_sizes):
            raise ValueError(f"every cell must have 1..{MAX_CELL} qubits")

    @property
    def qubits(self) -> int:
        return sum(self.cell_sizes)

    @property
    def cells(self) -> int:
        return len(self.cell_sizes)


def uniform(name: str, version: int, qubits: int, cell: int) -> QpuSpec:
    if qubits % cell:
        raise ValueError("qubits must be a multiple of the cell size")
    return QpuSpec(name, version, (cell,) * (qubits // cell))


V1 = uniform("qpu-v1", 1, 136, 8)     # 17 cells of 8
V2 = uniform("qpu-v2", 2, 256, 8)     # 32 cells of 8


# ---- notation and identity ---------------------------------------------------------------------------------------
def _runs(sizes) -> str:
    out, i = [], 0
    while i < len(sizes):
        j = i
        while j < len(sizes) and sizes[j] == sizes[i]:
            j += 1
        out.append(f"{sizes[i]}x{j - i}"); i = j
    return ",".join(out)


def notation(spec: QpuSpec) -> str:
    return f"GHOST {spec.cells} // SHELL {spec.qubits} :: TOTAL {spec.qubits} || CELL {_runs(spec.cell_sizes)}"


_NOTE = re.compile(r"^GHOST (\d+) // SHELL (\d+) :: TOTAL (\d+) \|\| CELL ((?:\d+x\d+)(?:,\d+x\d+)*)$")


def parse_notation(s: str) -> tuple[int, ...]:
    """Returns the cell sizes if the line is consistent (ghost = number of cells, shell = total = sum of cells)."""
    m = _NOTE.match(s.strip())
    if not m:
        raise ValueError("not a GHOST // SHELL :: TOTAL || CELL line")
    ghost, shell, total = int(m[1]), int(m[2]), int(m[3])
    sizes = tuple(int(a) for run in m[4].split(",") for a, b in [run.split("x")] for _ in range(int(b)))
    if ghost != len(sizes) or shell != total or total != sum(sizes):
        raise ValueError("GHOST, SHELL, TOTAL and CELL do not agree")
    if any(not 1 <= c <= MAX_CELL for c in sizes):
        raise ValueError(f"cell sizes must be 1..{MAX_CELL}")
    return sizes


def layout_id(spec: QpuSpec) -> str:
    """Short fingerprint of the layout (name, version, cells). It identifies a plan; it proves nothing about quantum hardware."""
    body = json.dumps({"n": spec.name, "v": spec.version, "c": list(spec.cell_sizes)}, sort_keys=True, separators=(",", ":")).encode()
    return f"{spec.name}:{hashlib.sha256(body).hexdigest()[:12]}"


# ---- addresses, hologram coordinates, MENTE slots -----------------------------------------------------------------
def locate(spec: QpuSpec, q: int) -> tuple[int, int]:
    """Qubit number -> (cell, position inside the cell)."""
    if not 0 <= q < spec.qubits:
        raise IndexError("no such qubit")
    for c, size in enumerate(spec.cell_sizes):
        if q < size:
            return c, q
        q -= size
    raise AssertionError


def hologram(spec: QpuSpec, q: int) -> tuple[float, float, float]:
    """Cells sit on a golden-angle spiral; the qubits of a cell sit on a small ring standing on the spiral's radial direction."""
    c, l = locate(spec, q)
    a, R = c * GOLDEN_ANGLE, math.sqrt(c + 0.5)
    r, phi = 0.3, 2 * math.pi * l / spec.cell_sizes[c]
    return (round(R * math.cos(a) + r * math.cos(phi) * math.cos(a), 6),
            round(R * math.sin(a) + r * math.cos(phi) * math.sin(a), 6),
            round(r * math.sin(phi) + 0.05 * c, 6))


def mente_slots(spec: QpuSpec) -> list[str]:
    """One MENTE coefficient (0..1) per cell (decided): v1 has 17, v2 has 32, flowering adds one per petal, the sonnet engine has 28."""
    return [f"m{c:03d}" for c in range(spec.cells)]


def validate_mente(spec: QpuSpec, values) -> list[float]:
    """Exactly one finite number in 0..1 per cell, in cell order."""
    v = list(values)
    if len(v) != spec.cells:
        raise ValueError(f"{spec.name} needs {spec.cells} MENTE coefficients (one per cell), got {len(v)}")
    for c, x in enumerate(v):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1:
            raise ValueError(f"MENTE coefficient of cell {c} must be a number in 0..1")
    return [float(x) for x in v]


def mente_commit(spec: QpuSpec, values) -> str:
    """Fingerprint of the whole per-cell vector ("mv1:" + 16 hex), for binding into a login code or a signed claim. It names the layout, the cell numbers
    and every coefficient rounded to 3 decimals, so changing any one cell, reordering cells or using another layout changes it."""
    v = validate_mente(spec, values)
    body = layout_id(spec) + "|" + ",".join(f"{c:03d}:{x:.3f}" for c, x in enumerate(v))
    return "mv1:" + hashlib.sha256(body.encode()).hexdigest()[:16]


def ledger(spec: QpuSpec, shots_per_cell: int = 4096) -> dict:
    n = spec.qubits
    return {"layout": layout_id(spec), "notation": notation(spec), "qubits": n, "cells": spec.cells, "ghosts": spec.cells,
            "hologram_points": n, "mente_coefficients": spec.cells, "bricks_free": n * BRICKS["free"], "bricks_optional": n * BRICKS["optional"],
            "full_state": f"2^{n} amplitudes (about 10^{n * math.log10(2):.1f})", "can_simulate_whole": n <= MAX_FULL_SIM,
            "largest_cell_state_bytes": 16 * 2 ** max(spec.cell_sizes), "shots_total": spec.cells * shots_per_cell}


def plan_jobs(spec: QpuSpec, device_qubits: int = 156) -> list[dict]:
    """Packs whole cells into jobs of at most `device_qubits` (first-fit, biggest first). Cells are independent, so each job can run on its own.
    Not checked: whether each cell fits a connected patch of a real device's coupling map, queue limits, or noise."""
    if device_qubits < max(spec.cell_sizes):
        raise ValueError("device smaller than the largest cell")
    jobs: list[dict] = []
    for c in sorted(range(spec.cells), key=lambda i: -spec.cell_sizes[i]):
        for j in jobs:
            if j["qubits"] + spec.cell_sizes[c] <= device_qubits:
                j["cells"].append(c); j["qubits"] += spec.cell_sizes[c]; break
        else:
            jobs.append({"cells": [c], "qubits": spec.cell_sizes[c]})
    for j in jobs:
        j["cells"].sort()
    return jobs


# ---- block-wise sampling and analysis ----------------------------------------------------------------------------
FLIP = math.pi / 3        # per-qubit rotation that flips each bit of a multi-qubit cell with probability sin^2(pi/6) = 0.25


def run_cell(size: int, mente: float, shots: int, rng: np.random.Generator) -> np.ndarray:
    """Qubit 0 is prepared so that P(1) = mente, a CNOT chain copies it down the cell (a GHZ-like state), and in cells of two or more qubits every
    qubit is then rotated by FLIP so it disagrees with the source bit with probability 0.25, independently. Result: one-qubit cells are coins with
    P(1) = mente; in a larger cell every bit has P(1) = 0.25 + 0.5 * mente and every pair of bits has correlation 0.25 when mente = 0.5."""
    if not 0 <= mente <= 1:
        raise ValueError("mente must be in 0..1")
    s = State(size)
    s.ry(0, 2 * math.asin(math.sqrt(mente)))
    for q in range(size - 1):
        s.cx(q, q + 1)
    if size > 1:
        for q in range(size):
            s.ry(q, FLIP)
    return s.sample(shots, rng)


def sample(spec: QpuSpec, mente: list[float] | None = None, shots: int = 1024, seed: int = 0) -> np.ndarray:
    """shots x qubits array. Each cell gets its own random stream from `seed`, so cells are independent and the run is repeatable."""
    mente = validate_mente(spec, mente if mente is not None else [0.5] * spec.cells)
    streams = np.random.SeedSequence(seed).spawn(spec.cells)
    return np.concatenate([run_cell(sz, m, shots, np.random.default_rng(ss)) for sz, m, ss in zip(spec.cell_sizes, mente, streams)], axis=1)


def analyze(bits: np.ndarray, spec: QpuSpec) -> dict:
    """Per-qubit bias, the mean absolute correlation between qubits of the same cell, and the largest correlation between qubits of different cells
    (expected to be about 1/sqrt(shots) because cells are independent; a much larger value means the run is not what it claims)."""
    shots = bits.shape[0]
    f = bits.astype(float)
    c = np.nan_to_num(np.corrcoef(f, rowvar=False))
    cell_of = np.repeat(np.arange(spec.cells), spec.cell_sizes)
    cross = cell_of[:, None] != cell_of[None, :]
    inside = (~cross) & ~np.eye(spec.qubits, dtype=bool)
    noise = 1 / math.sqrt(shots)
    return {"shots": shots, "max_bias": float(np.abs(f.mean(axis=0) - f.mean()).max()),
            "mean_abs_corr_inside_cells": float(np.abs(c[inside]).mean()) if inside.any() else 0.0,
            "max_abs_corr_across_cells": float(np.abs(c[cross]).max()) if cross.any() else 0.0,
            "noise_level": noise, "cells_independent": bool(np.abs(c[cross]).max() < 6 * noise) if cross.any() else True}
