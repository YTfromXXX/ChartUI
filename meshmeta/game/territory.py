"""Hex-grid territory for the meshMeta game loop. Stdlib only.

Axial coordinates (q, r). Each cell has an owner, a defense value D and a last-update time.
Safe window W of a clock-over bet grows with D: W = W0 + K*D.
"""
from __future__ import annotations
from dataclasses import dataclass

W0, K = 30.0, 6.0            # safe window (s) = W0 + K*D
DECAY_PER_DAY = 0.5          # defense lost per idle day (neglect makes a cell capturable)
DIRS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))

Cell = tuple[int, int]

def neighbors(c: Cell) -> list[Cell]:
    return [(c[0] + dq, c[1] + dr) for dq, dr in DIRS]

def flower(origin: Cell) -> list[Cell]:
    """The 7-cell 'flower': origin + its 6 neighbours. Expands from any origin."""
    return [origin] + neighbors(origin)

@dataclass
class State:
    owner: str | None = None
    defense: float = 0.0
    updated_day: float = 0.0

class Territory:
    def __init__(self) -> None:
        self.cells: dict[Cell, State] = {}

    def get(self, c: Cell) -> State:
        return self.cells.setdefault(c, State())

    def defense(self, c: Cell, day: float) -> float:
        s = self.get(c)
        return max(0.0, s.defense - DECAY_PER_DAY * max(0.0, day - s.updated_day))

    def window(self, c: Cell, day: float) -> float:
        """Safe window W for a bet on this cell."""
        return W0 + K * self.defense(c, day)

    def claim(self, player: str, c: Cell, day: float) -> bool:
        s = self.get(c)
        if s.owner is not None:
            return False
        s.owner, s.defense, s.updated_day = player, 1.0, day
        return True

    def reinforce(self, player: str, c: Cell, day: float, amount: float = 1.0) -> bool:
        """+ABCD: safely raise defense of an owned cell."""
        s = self.get(c)
        if s.owner != player:
            return False
        s.defense, s.updated_day = self.defense(c, day) + amount, day
        return True

    def can_capture(self, player: str, target: Cell) -> bool:
        s = self.get(target)
        if s.owner in (None, player):
            return False
        return any(self.get(n).owner == player for n in neighbors(target))

    def capture(self, player: str, target: Cell, day: float) -> bool:
        """-ABCD success: flip an adjacent enemy cell. Caller enforces 1 per round."""
        if not self.can_capture(player, target):
            return False
        s = self.get(target)
        s.owner, s.defense, s.updated_day = player, 1.0, day
        return True

    def owned(self, player: str) -> list[Cell]:
        return [c for c, s in self.cells.items() if s.owner == player]

    def flower_progress(self, player: str, origin: Cell) -> int:
        """How many of the 7 flower cells the player holds (0..7)."""
        return sum(1 for c in flower(origin) if self.get(c).owner == player)
