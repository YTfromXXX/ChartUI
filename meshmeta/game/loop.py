"""Round state machine: OPEN -> HOLD -> (CASHOUT | BURST) -> SETTLE -> FLIP. Stdlib only.

The server owns time: callers pass `now` (server clock); the client clock is never read.
Burst point is drawn from `rng` (default CSPRNG; a QPU-backed rng can be injected, log its job id).
"""
from __future__ import annotations
import random
from dataclasses import dataclass, field
import sim, ledger
from bankroll import clock_kelly, max_stake, daily_topup
from territory import Territory, Cell

DEFAULT_RATE = 0.06

@dataclass
class Round:
    player: str
    cell: Cell
    stake: float
    window: float
    rate: float
    opened_at: float
    burst_at: float
    nonce: str
    commitment: str
    state: str = "HOLD"
    t_stop: float | None = None
    payout: float = 0.0
    qpu_job_id: str | None = None

class Game:
    def __init__(self, key: bytes, rng: random.Random | None = None) -> None:
        self.rng = rng or random.SystemRandom()      # CSPRNG default
        self.terr, self.ledger = Territory(), ledger.Ledger(key)
        self.bank: dict[str, float] = {}
        self.last_login_day: dict[str, int] = {}

    def login(self, player: str, day: int) -> float:
        """Daily top-up to the minimum bankroll (once per day)."""
        b = self.bank.get(player, 1000.0)
        if self.last_login_day.get(player) != day:
            b = daily_topup(b)
            self.last_login_day[player] = day
        self.bank[player] = b
        return b

    def suggested_cap(self, player: str, t: float, W: float, rate: float = DEFAULT_RATE) -> float:
        return max_stake(self.bank[player], clock_kelly(t, W, rate, sim.BUFFER_S))

    def open(self, player: str, cell: Cell, stake: float, now: float, day: float,
             rate: float = DEFAULT_RATE, cap_frac: float = 0.25) -> Round:
        if stake <= 0 or stake > self.bank[player]:
            raise ValueError("stake must be within the bankroll")
        if stake > max_stake(self.bank[player], cap_frac):
            raise ValueError("stake exceeds the per-round cap")
        W = self.terr.window(cell, day)
        burst_at = W + self.rng.random() * sim.BUFFER_S
        nonce = ledger.new_nonce()
        self.bank[player] -= stake
        return Round(player, cell, stake, W, rate, now, burst_at, nonce, ledger.commit(burst_at, nonce))

    def cashout(self, rd: Round, now: float) -> Round:
        if rd.state != "HOLD":
            raise ValueError("round is not in HOLD")
        t = now - rd.opened_at
        rd.t_stop = t
        if t > rd.burst_at:
            rd.state, rd.payout = "BURST", 0.0
        else:
            rd.state, rd.payout = "CASHOUT", rd.stake * sim.mult(t, rd.rate)
        self.bank[rd.player] += rd.payout
        return rd

    def settle(self, rd: Round) -> dict:
        """Reveal the burst point (verifiable against the commitment) and log the round."""
        assert rd.state in ("CASHOUT", "BURST")
        rd.state = "SETTLE"
        reveal = {"burst_at": rd.burst_at, "nonce": rd.nonce}
        self.ledger.append({"player": rd.player, "cell": list(rd.cell), "stake": rd.stake,
                            "t_stop": rd.t_stop, "payout": rd.payout, "commitment": rd.commitment,
                            "reveal": reveal, "qpu_job_id": rd.qpu_job_id})
        return reveal

    def flip(self, player: str, choice: str, cell: Cell, day: float, rolled: float | None = None) -> bool:
        """'+ABCD' reinforces an owned cell (p=0.90). '-ABCD' tries to capture an adjacent enemy cell (p=0.12).
        One flip per round; `rolled` is injectable for tests."""
        x = self.rng.random() if rolled is None else rolled
        if choice == "+ABCD":
            return x < sim.SAFE["p"] and self.terr.reinforce(player, cell, day)
        if choice == "-ABCD":
            return x < sim.REVERSE["p"] and self.terr.capture(player, cell, day)
        raise ValueError(choice)
