"""cure_oracle/ppc_benchmark.py — PPC Virtual Benchmark: Gemini-Candy-Flash vs Sonnet-Score-API.

CURRENT_REV = 15 — B地点第十八画面 (Phase W)

Imagines a head-to-head PPC game analysis between two AI strategy profiles:

  Gemini-Candy-Flash  — fast, creative, high-risk. Plays like Mello (Third Faction).
                        Flash-decision imagination, high entropy action sequences,
                        bold disruptions that pay off or backfire spectacularly.

  Sonnet-Score-API    — methodical, accurate, deep. Plays like Near (L-Team).
                        Score-based analysis, evidence accumulation, low variance,
                        reliable but slower to close out.

Benchmark simulates N PPC game rounds on the shared ppc_game_state engine.
Each round uses a seeded RNG so results are deterministic and reproducible.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Optional

from cure_oracle.ppc_game_state import (
    DEATH_NOTE_DELAY,
    GamePhase,
    GameState,
    default_session,
)

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 15
SPEC_REV:    str = "1.0"

MAX_TICKS = 300    # max ticks per round (≈ 5 simulated minutes)
_PHI      = (1 + math.sqrt(5)) / 2   # 1.618…


# ── strategy profiles ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class StrategyProfile:
    """AI strategy profile for PPC game simulation."""
    name:            str
    decision_speed:  float   # 0–1  (probability of acting on any given tick / 10)
    accuracy:        float   # 0–1  (base hit rate for attempted actions)
    creativity:      float   # 0–1  (entropy / variance of action selection)
    strategic_depth: float   # 0–1  (lookahead quality: scales score-per-action)
    risk_tolerance:  float   # 0–1  (willingness to attempt bold, high-variance moves)
    preferred_role:  str     # "MELLO" | "N" | "KIRAL" | …

    def to_dict(self) -> dict:
        return {
            "name":            self.name,
            "decision_speed":  self.decision_speed,
            "accuracy":        self.accuracy,
            "creativity":      self.creativity,
            "strategic_depth": self.strategic_depth,
            "risk_tolerance":  self.risk_tolerance,
            "preferred_role":  self.preferred_role,
        }


# Gemini-Candy-Flash: "flash" imagination, creative multimodal branching
GEMINI_CANDY_FLASH = StrategyProfile(
    name           = "Gemini-Candy-Flash",
    decision_speed = 0.92,   # acts very often — flash-speed decisions
    accuracy       = 0.73,   # medium accuracy — creative noise
    creativity     = 0.90,   # high entropy action sequences
    strategic_depth= 0.68,   # medium lookahead
    risk_tolerance = 0.85,   # bold moves, high variance
    preferred_role = "MELLO",
)

# Sonnet-Score-API: "score" analysis, methodical evidence-based play
SONNET_SCORE_API = StrategyProfile(
    name           = "Sonnet-Score-API",
    decision_speed = 0.63,   # deliberate — fewer but higher-quality actions
    accuracy       = 0.89,   # high accuracy — systematic hit rate
    creativity     = 0.55,   # moderate creativity
    strategic_depth= 0.91,   # deep analysis
    risk_tolerance = 0.44,   # conservative — avoids backfires
    preferred_role = "N",
)


# ── result dataclasses ────────────────────────────────────────────────────────

@dataclass
class RoundResult:
    """Single PPC game round outcome."""
    round_id:       int
    gemini_score:   float
    sonnet_score:   float
    winner:         str      # "gemini" | "sonnet" | "draw"
    game_outcome:   str      # GamePhase.value at round end
    tick_count:     int
    gemini_actions: int
    sonnet_actions: int
    gemini_hits:    int
    sonnet_hits:    int
    key_events:     list[str]

    @property
    def gemini_accuracy(self) -> float:
        return self.gemini_hits / self.gemini_actions if self.gemini_actions else 0.0

    @property
    def sonnet_accuracy(self) -> float:
        return self.sonnet_hits / self.sonnet_actions if self.sonnet_actions else 0.0

    def to_dict(self) -> dict:
        return {
            "round_id":        self.round_id,
            "winner":          self.winner,
            "gemini_score":    round(self.gemini_score, 2),
            "sonnet_score":    round(self.sonnet_score, 2),
            "game_outcome":    self.game_outcome,
            "tick_count":      self.tick_count,
            "gemini_actions":  self.gemini_actions,
            "sonnet_actions":  self.sonnet_actions,
            "gemini_accuracy": round(self.gemini_accuracy, 3),
            "sonnet_accuracy": round(self.sonnet_accuracy, 3),
            "key_events":      self.key_events,
        }


@dataclass
class BenchmarkResult:
    """Aggregated benchmark across N rounds."""
    spec_rev:        str
    rev:             int
    total_rounds:    int
    gemini_wins:     int
    sonnet_wins:     int
    draws:           int
    gemini_avg_score: float
    sonnet_avg_score: float
    gemini_profile:  dict
    sonnet_profile:  dict
    rounds:          list[dict]
    verdict:         str
    compact_hud:     str

    @property
    def gemini_win_rate(self) -> float:
        return self.gemini_wins / self.total_rounds if self.total_rounds else 0.0

    @property
    def sonnet_win_rate(self) -> float:
        return self.sonnet_wins / self.total_rounds if self.total_rounds else 0.0

    def to_dict(self) -> dict:
        return {
            "spec_rev":         self.spec_rev,
            "rev":              self.rev,
            "total_rounds":     self.total_rounds,
            "gemini_wins":      self.gemini_wins,
            "sonnet_wins":      self.sonnet_wins,
            "draws":            self.draws,
            "gemini_win_rate":  round(self.gemini_win_rate, 3),
            "sonnet_win_rate":  round(self.sonnet_win_rate, 3),
            "gemini_avg_score": round(self.gemini_avg_score, 2),
            "sonnet_avg_score": round(self.sonnet_avg_score, 2),
            "gemini_profile":   self.gemini_profile,
            "sonnet_profile":   self.sonnet_profile,
            "rounds":           self.rounds,
            "verdict":          self.verdict,
            "compact_hud":      self.compact_hud,
        }


# ── simulation internals ──────────────────────────────────────────────────────

def _simulate_round(
    round_id: int,
    seed:     int,
    gemini:   StrategyProfile,
    sonnet:   StrategyProfile,
) -> RoundResult:
    """Simulate one PPC game round deterministically."""
    rng = random.Random(seed * 1_000 + round_id)
    state: GameState = default_session(f"bench-{seed}-{round_id}")

    # Per-round goal thresholds (slight variance to avoid always-ties)
    gemini_goal = 180.0 + rng.uniform(-15.0, 25.0)
    sonnet_goal = 160.0 + rng.uniform(-10.0, 20.0)

    g_score = 0.0
    s_score = 0.0
    g_actions = 0
    s_actions = 0
    g_hits = 0
    s_hits = 0
    key_events: list[str] = []
    winner = "draw"
    end_tick = MAX_TICKS

    for tick in range(1, MAX_TICKS + 1):
        # ── Gemini acts (flash-speed, creative) ──────────────────────────────
        if rng.random() < gemini.decision_speed / 10.0:
            g_actions += 1
            # Creativity adds noise ±(creativity × 0.4) to accuracy
            noise = (rng.random() - 0.5) * gemini.creativity * 0.4
            eff_acc = max(0.05, min(0.98, gemini.accuracy + noise))
            if rng.random() < eff_acc:
                g_hits += 1
                pts = 10.0 + rng.random() * 20.0 * gemini.creativity
                g_score += pts
                # Bold move: attempt high-risk action
                if rng.random() < gemini.risk_tolerance * 0.15:
                    key_events.append(
                        f"[tick {tick}] GEMINI bold move +{pts:.1f} (Mello disruption)"
                    )

        # ── Sonnet acts (methodical, deep) ───────────────────────────────────
        if rng.random() < sonnet.decision_speed / 10.0:
            s_actions += 1
            # Very low noise — systematic accuracy
            noise = (rng.random() - 0.5) * 0.08
            eff_acc = max(0.05, min(0.98, sonnet.accuracy + noise))
            if rng.random() < eff_acc:
                s_hits += 1
                pts = 10.0 + rng.random() * 15.0 * sonnet.strategic_depth
                s_score += pts
                # Investigation advance
                state.advance_investigation(0.3 * sonnet.strategic_depth)

        # ── Advance game state ────────────────────────────────────────────────
        events = state.tick_advance()
        for ev in events:
            if ev:
                key_events.append(f"[tick {tick}] {ev}")

        # ── Game-state win condition ──────────────────────────────────────────
        if state.current_phase in (
            GamePhase.GAME_OVER_KIRA_WIN,
            GamePhase.GAME_OVER_L_WIN,
        ):
            end_tick = tick
            if state.current_phase == GamePhase.GAME_OVER_KIRA_WIN:
                winner = "gemini" if g_score > s_score else "draw"
            else:
                winner = "sonnet" if s_score > g_score else "draw"
            break

        # ── Score-based win ───────────────────────────────────────────────────
        g_done = g_score >= gemini_goal
        s_done = s_score >= sonnet_goal
        if g_done or s_done:
            end_tick = tick
            if g_done and not s_done:
                winner = "gemini"
            elif s_done and not g_done:
                winner = "sonnet"
            else:
                # Both hit their goal same tick → narrow margin decides
                winner = "gemini" if g_score - gemini_goal > s_score - sonnet_goal else "sonnet"
            break
    else:
        # Time limit: score gap determines winner
        gap = g_score - s_score
        winner = "gemini" if gap > 10.0 else ("sonnet" if gap < -10.0 else "draw")

    # ── Final score calculation ───────────────────────────────────────────────
    efficiency = 1.0 - end_tick / MAX_TICKS
    g_speed_bonus = efficiency * 30.0 * gemini.decision_speed
    s_speed_bonus = efficiency * 20.0
    win_bonus = 50.0

    final_g = g_score + g_speed_bonus + (win_bonus if winner == "gemini" else 0.0)
    final_s = s_score + s_speed_bonus + (win_bonus if winner == "sonnet" else 0.0)

    return RoundResult(
        round_id       = round_id,
        gemini_score   = round(final_g, 2),
        sonnet_score   = round(final_s, 2),
        winner         = winner,
        game_outcome   = state.current_phase.value,
        tick_count     = end_tick,
        gemini_actions = g_actions,
        sonnet_actions = s_actions,
        gemini_hits    = g_hits,
        sonnet_hits    = s_hits,
        key_events     = key_events[:5],
    )


def _build_hud(result: "BenchmarkResult") -> str:
    """Render a compact HUD table string."""
    total = result.total_rounds
    gw, sw, dr = result.gemini_wins, result.sonnet_wins, result.draws
    ga, sa = result.gemini_avg_score, result.sonnet_avg_score
    # Progress bars (20 chars wide)
    g_bar = round(gw / total * 20) if total else 0
    s_bar = round(sw / total * 20) if total else 0
    g_vis = "█" * g_bar + "░" * (20 - g_bar)
    s_vis = "█" * s_bar + "░" * (20 - s_bar)
    lines = [
        "╔══════════════════════════════════════════╗",
        "║  PPC VIRTUAL BENCHMARK          rev=15   ║",
        "║  Gemini-Candy-Flash vs Sonnet-Score-API  ║",
        "╠══════════════════════════════════════════╣",
        f"║  GEMINI  {g_vis}  W:{gw} D:{dr:<2}  ║",
        f"║  SONNET  {s_vis}  W:{sw} D:{dr:<2}  ║",
        "╠══════════════════════════════════════════╣",
        f"║  avg score: G={ga:.1f}  S={sa:.1f}{'':<13}║",
        f"║  Verdict: {result.verdict[:34]:<34}║",
        "╚══════════════════════════════════════════╝",
    ]
    return "\n".join(lines)


# ── public API ────────────────────────────────────────────────────────────────

def run_benchmark(
    rounds: int = 10,
    seed:   Optional[int] = None,
    gemini: StrategyProfile = GEMINI_CANDY_FLASH,
    sonnet: StrategyProfile = SONNET_SCORE_API,
) -> BenchmarkResult:
    """Run a virtual benchmark of Gemini-Candy-Flash vs Sonnet-Score-API.

    Args:
        rounds: Number of PPC game rounds to simulate (1–50).
        seed:   RNG seed for reproducibility; None = random seed.
        gemini: Gemini strategy profile (default GEMINI_CANDY_FLASH).
        sonnet: Sonnet strategy profile (default SONNET_SCORE_API).

    Returns:
        BenchmarkResult with per-round outcomes, aggregate stats, and HUD.
    """
    if seed is None:
        seed = random.randint(0, 2**31 - 1)

    round_results: list[RoundResult] = []
    for rid in range(rounds):
        r = _simulate_round(rid, seed, gemini, sonnet)
        round_results.append(r)

    g_wins = sum(1 for r in round_results if r.winner == "gemini")
    s_wins = sum(1 for r in round_results if r.winner == "sonnet")
    draws  = sum(1 for r in round_results if r.winner == "draw")

    g_avg = sum(r.gemini_score for r in round_results) / rounds
    s_avg = sum(r.sonnet_score for r in round_results) / rounds

    # Verdict (name the leading AI and explain its edge)
    if g_wins > s_wins:
        lead    = gemini.name
        trailer = sonnet.name
        edge    = "speed+creativity edge"
    elif s_wins > g_wins:
        lead    = sonnet.name
        trailer = gemini.name
        edge    = "accuracy+depth edge"
    else:
        lead  = "DRAW"
        edge  = "matched profiles"
        trailer = ""

    if lead == "DRAW":
        verdict = f"DRAW — {edge}"
    else:
        verdict = f"{lead} leads ({g_wins if lead == gemini.name else s_wins}–{s_wins if lead == gemini.name else g_wins} W)"

    result = BenchmarkResult(
        spec_rev         = SPEC_REV,
        rev              = CURRENT_REV,
        total_rounds     = rounds,
        gemini_wins      = g_wins,
        sonnet_wins      = s_wins,
        draws            = draws,
        gemini_avg_score = round(g_avg, 2),
        sonnet_avg_score = round(s_avg, 2),
        gemini_profile   = gemini.to_dict(),
        sonnet_profile   = sonnet.to_dict(),
        rounds           = [r.to_dict() for r in round_results],
        verdict          = verdict,
        compact_hud      = "",
    )
    result.compact_hud = _build_hud(result)
    return result
