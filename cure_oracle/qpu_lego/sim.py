"""A small exact statevector simulator for ONE cell (at most 16 qubits). Needs numpy. Qubit 0 is the most significant bit of an outcome index."""
from __future__ import annotations

import numpy as np

from .layout import MAX_CELL


class State:
    def __init__(self, n: int):
        if not 1 <= n <= MAX_CELL:
            raise ValueError(f"a cell has 1..{MAX_CELL} qubits, got {n}")
        self.n = n
        self.v = np.zeros((2,) * n, dtype=complex)
        self.v[(0,) * n] = 1.0

    def _one(self, u, q: int) -> None:
        self.v = np.moveaxis(np.tensordot(u, self.v, axes=([1], [q])), 0, q)

    def h(self, q: int) -> None:
        self._one(np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2), q)

    def x(self, q: int) -> None:
        self._one(np.array([[0, 1], [1, 0]], dtype=complex), q)

    def ry(self, q: int, theta: float) -> None:
        c, s = np.cos(theta / 2), np.sin(theta / 2)
        self._one(np.array([[c, -s], [s, c]], dtype=complex), q)

    def cz(self, a: int, b: int) -> None:
        idx = [slice(None)] * self.n
        idx[a] = 1; idx[b] = 1
        self.v[tuple(idx)] *= -1

    def cx(self, control: int, target: int) -> None:
        idx = [slice(None)] * self.n
        idx[control] = 1
        sub = self.v[tuple(idx)]
        self.v[tuple(idx)] = np.flip(sub, axis=target if target < control else target - 1)

    def probs(self) -> np.ndarray:
        p = np.abs(self.v.reshape(-1)) ** 2
        return p / p.sum()

    def sample(self, shots: int, rng: np.random.Generator) -> np.ndarray:
        """shots x n array of 0/1; column q is qubit q."""
        idx = rng.choice(2 ** self.n, size=shots, p=self.probs())
        return ((idx[:, None] >> np.arange(self.n - 1, -1, -1)) & 1).astype(np.uint8)
