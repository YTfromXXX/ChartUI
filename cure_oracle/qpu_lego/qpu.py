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

import math

import numpy as np

from .layout import *  # noqa: F401,F403  (layouts, notation, ledger, job packing: the numpy-free half)
from .layout import BRICKS, GOLDEN_ANGLE, MAX_FULL_SIM, QpuSpec, V1, V2, layout_id, uniform, validate_mente  # noqa: F401
from .sim import MAX_CELL, State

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
