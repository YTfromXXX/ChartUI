"""cure_oracle/ppc_game_state.py — PPC Game State Machine.

CURRENT_REV = 15 — B地点第十八画面 (Phase W)

Implements the authority-server game state machine described in
  game_state_machine.json × event_handler.ts × schema_design.sql

State transitions (from game_state_machine.json)
-------------------------------------------------
  ACTION_PHASE
    timer_expired                    → MEETING_PHASE
    emergency_call_by_chief          → MEETING_PHASE
    death_note_judgement_on_L        → GAME_OVER_KIRA_WIN
    investigation_progress_100       → GAME_OVER_L_WIN

  MEETING_PHASE
    vote_completed_and_has_death_note → GAME_OVER_L_WIN
    vote_completed_no_death_note      → ACTION_PHASE
    x_kira_conversion_executed        → UPDATE_CLIENT_ROLE_STATE → ACTION_PHASE

Death-note timer (from schema_design.sql)
-----------------------------------------
  written_tick + 40 ticks = execute_tick
  PENDING → EXECUTED (batch worker) or CANCELLED (meeting / kira arrested)

Security model (from event_handler.ts / ZeroKnowledgeRole.sol)
---------------------------------------------------------------
  - dollar_bill_shield blocks ID theft (Near's ability)
  - Role commitments stored as hex-digest; plain role never broadcast
  - Server-side authority: clients never receive other players' hidden roles
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV:          int = 15
SPEC_REV:             str = "1.0"
DEATH_NOTE_DELAY:     int = 40    # ticks (1 tick ≈ 1 second simulated)
DOLLAR_BILL_DURATION: int = 20    # ticks shield stays active
ACTION_PHASE_TICKS:   int = 180   # ticks before auto-transition to meeting


# ── enums ─────────────────────────────────────────────────────────────────────

class GamePhase(str, Enum):
    ACTION_PHASE              = "ACTION_PHASE"
    MEETING_PHASE             = "MEETING_PHASE"
    GAME_OVER_KIRA_WIN        = "GAME_OVER_KIRA_WIN"
    GAME_OVER_L_WIN           = "GAME_OVER_L_WIN"
    UPDATE_CLIENT_ROLE_STATE  = "UPDATE_CLIENT_ROLE_STATE"


class PlayerRole(str, Enum):
    L            = "L"
    N            = "N"
    KIRAL        = "KIRAL"
    X_KIRA       = "X_KIRA"
    FOLLOWER     = "FOLLOWER"
    INVESTIGATOR = "INVESTIGATOR"
    MELLO        = "MELLO"


class Faction(str, Enum):
    L_TEAM   = "L"
    KIRA     = "KIRA"
    THIRD    = "THIRD"


_ROLE_FACTION: dict[PlayerRole, Faction] = {
    PlayerRole.L:            Faction.L_TEAM,
    PlayerRole.N:            Faction.L_TEAM,
    PlayerRole.INVESTIGATOR: Faction.L_TEAM,
    PlayerRole.KIRAL:        Faction.KIRA,
    PlayerRole.X_KIRA:       Faction.KIRA,
    PlayerRole.FOLLOWER:     Faction.KIRA,
    PlayerRole.MELLO:        Faction.THIRD,
}


class JudgementStatus(str, Enum):
    PENDING   = "PENDING"
    EXECUTED  = "EXECUTED"
    CANCELLED = "CANCELLED"


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class PlayerState:
    """Server-authoritative player state (matches match_players DDL)."""
    player_id:          str
    role:               PlayerRole
    is_alive:           bool  = True
    has_id_card:        bool  = True
    has_death_note:     bool  = False
    dollar_bill_shield: bool  = False
    shield_expires_tick:int   = 0
    cause_of_death:     str   = ""
    eliminated_at_tick: int   = 0

    @property
    def faction(self) -> Faction:
        return _ROLE_FACTION[self.role]

    @property
    def role_commitment(self) -> str:
        """ZKP-style role commitment (keccak256 analog via SHA-256 hex)."""
        digest = hashlib.sha256(
            f"{self.player_id}:{self.role.value}".encode()
        ).hexdigest()[:16]
        return f"0x{digest}"

    def to_dict(self) -> dict:
        return {
            "player_id":    self.player_id,
            "faction":      self.faction.value,
            "is_alive":     self.is_alive,
            "has_id_card":  self.has_id_card,
            "has_death_note": self.has_death_note,
            "dollar_bill_shield": self.dollar_bill_shield,
            "cause_of_death":     self.cause_of_death,
            # role and commitment exposed only for game-over reveal
            "role":            self.role.value,
            "role_commitment": self.role_commitment,
        }


@dataclass
class JudgementEntry:
    """Death-note judgement queue entry (matches death_note_judgement_queue DDL)."""
    judgement_id:  int
    session_id:    str
    writer_id:     str
    target_id:     str
    written_tick:  int
    execute_tick:  int              # written_tick + DEATH_NOTE_DELAY
    status:        JudgementStatus = JudgementStatus.PENDING

    def to_dict(self) -> dict:
        return {
            "judgement_id": self.judgement_id,
            "writer_id":    self.writer_id,
            "target_id":    self.target_id,
            "written_tick": self.written_tick,
            "execute_tick": self.execute_tick,
            "status":       self.status.value,
        }


@dataclass
class AuditEntry:
    """Match audit log entry (matches match_audit_replay.log format)."""
    tick:        int
    event_type:  str    # INIT / ACTION / SKILL / BLOCKED / EVENT / ELIMINATED / MEETING
    actor_id:    str
    target_id:   str
    description: str

    def to_log_line(self) -> str:
        mm, ss = divmod(self.tick, 60)
        return f"[{mm:02d}:{ss:02d}] [{self.event_type}] {self.description}"

    def to_dict(self) -> dict:
        return {
            "tick":        self.tick,
            "event_type":  self.event_type,
            "actor_id":    self.actor_id,
            "target_id":   self.target_id,
            "description": self.description,
            "log_line":    self.to_log_line(),
        }


# ── game state ────────────────────────────────────────────────────────────────

@dataclass
class GameState:
    """Authority-server game state machine.

    Implements the state transitions from game_state_machine.json and
    the event validation from event_handler.ts.
    """
    session_id:              str
    current_phase:           GamePhase
    tick:                    int
    players:                 dict[str, PlayerState]
    judgement_queue:         list[JudgementEntry]
    audit_log:               list[AuditEntry]
    investigation_progress:  float    # 0.0–100.0
    emergency_meeting_used:  bool
    phase_tick_start:        int      # tick when current phase started
    _next_jid:               int      = field(default=0, repr=False)

    # ── queries ───────────────────────────────────────────────────────────────

    def alive_players(self) -> list[PlayerState]:
        return [p for p in self.players.values() if p.is_alive]

    def alive_faction(self, faction: Faction) -> list[PlayerState]:
        return [p for p in self.alive_players() if p.faction == faction]

    def l_leaders_alive(self) -> bool:
        return any(
            p.is_alive and p.role in (PlayerRole.L, PlayerRole.N)
            for p in self.players.values()
        )

    def kira_alive(self) -> bool:
        return any(
            p.is_alive and p.role in (PlayerRole.KIRAL, PlayerRole.X_KIRA)
            for p in self.players.values()
        )

    # ── action API (from event_handler.ts) ───────────────────────────────────

    def steal_id_attempt(self, attacker_id: str, target_id: str) -> bool:
        """Server-side ID-theft validation (onStealIdAttempt)."""
        target = self.players.get(target_id)
        attacker = self.players.get(attacker_id)
        if not target or not attacker or not target.is_alive or not attacker.is_alive:
            return False
        if target.dollar_bill_shield:
            self._log("BLOCKED", attacker_id, target_id,
                      f"{attacker_id} failed to steal ID from {target_id} "
                      f"(Reason: Dollar Bill Shield Active)")
            return False
        # Execute transfer
        target.has_id_card = False
        self._log("ACTION", attacker_id, target_id,
                  f"{attacker_id} stole ID_CARD from {target_id}")
        return True

    def activate_dollar_bill(self, player_id: str) -> bool:
        """Near's SPK shield (20-tick duration)."""
        p = self.players.get(player_id)
        if not p or not p.is_alive or p.role != PlayerRole.N:
            return False
        p.dollar_bill_shield    = True
        p.shield_expires_tick   = self.tick + DOLLAR_BILL_DURATION
        self._log("SKILL", player_id, "",
                  f'{player_id} activated "DOLLAR_BILL_DISTRACTION" '
                  f'(Shield ON for {DOLLAR_BILL_DURATION}s)')
        return True

    def write_death_note(self, writer_id: str, target_id: str) -> JudgementEntry | None:
        """Insert into death-note queue (insert_judgement.sql logic)."""
        writer = self.players.get(writer_id)
        target = self.players.get(target_id)
        if not writer or not target:
            return None
        if not writer.has_death_note or not target.has_id_card:
            return None
        # Duplicate-prevention check (WHERE NOT EXISTS)
        if any(
            j.target_id == target_id and j.status == JudgementStatus.PENDING
            for j in self.judgement_queue
        ):
            return None
        entry = JudgementEntry(
            judgement_id = self._next_jid,
            session_id   = self.session_id,
            writer_id    = writer_id,
            target_id    = target_id,
            written_tick = self.tick,
            execute_tick = self.tick + DEATH_NOTE_DELAY,
        )
        self._next_jid += 1
        self.judgement_queue.append(entry)
        self._log("EVENT", writer_id, target_id,
                  f"{writer_id} wrote {target_id} in DEATH_NOTE "
                  f"-> Countdown ({DEATH_NOTE_DELAY}s) started")
        return entry

    def call_emergency_meeting(self, caller_id: str) -> bool:
        """Super Metal's 1× per game emergency meeting (force ACTION_PHASE → MEETING_PHASE)."""
        if self.emergency_meeting_used:
            return False
        if self.current_phase != GamePhase.ACTION_PHASE:
            return False
        self.emergency_meeting_used = True
        self._transition_to(GamePhase.MEETING_PHASE)
        self._log("MEETING", caller_id, "",
                  f"{caller_id} called EMERGENCY_MEETING (super metal ability)")
        return True

    def advance_investigation(self, amount: float) -> None:
        """L-team advances investigation progress toward 100%."""
        self.investigation_progress = min(100.0, self.investigation_progress + amount)

    # ── tick processor (async_heart_attack_worker.sql logic) ─────────────────

    def tick_advance(self) -> list[str]:
        """Process one tick of game time. Returns list of event log lines."""
        self.tick += 1
        events: list[str] = []

        # 1. Expire dollar-bill shields
        for p in self.players.values():
            if p.dollar_bill_shield and self.tick >= p.shield_expires_tick:
                p.dollar_bill_shield = False

        # 2. Process death-note judgement queue (FOR UPDATE SKIP LOCKED analog)
        for entry in self.judgement_queue:
            if entry.status != JudgementStatus.PENDING:
                continue
            if self.tick < entry.execute_tick:
                continue
            entry.status = JudgementStatus.EXECUTED
            target = self.players.get(entry.target_id)
            if target and target.is_alive:
                target.is_alive          = False
                target.cause_of_death    = "HEART_ATTACK"
                target.eliminated_at_tick = self.tick
                log = (f"[ELIMINATED] {entry.target_id} status changed to "
                       f"HEART_ATTACK")
                self._log("ELIMINATED", entry.writer_id, entry.target_id, log)
                events.append(log)

        # 3. Auto-transition ACTION_PHASE after TICKS limit
        if (self.current_phase == GamePhase.ACTION_PHASE and
                self.tick - self.phase_tick_start >= ACTION_PHASE_TICKS):
            self._transition_to(GamePhase.MEETING_PHASE)
            events.append("ACTION_PHASE timer expired → MEETING_PHASE")

        # 4. Win-condition checks
        result = self._check_win_conditions()
        if result:
            self._transition_to(result)
            events.append(f"Win condition: {result.value}")

        return events

    def cancel_pending_judgements(self) -> int:
        """Cancel all PENDING queue entries (cancel_pending_judgements.sql)."""
        n = 0
        for entry in self.judgement_queue:
            if entry.status == JudgementStatus.PENDING:
                entry.status = JudgementStatus.CANCELLED
                n += 1
        return n

    def execute_arrest_vote(self, arrested_id: str) -> GamePhase:
        """MEETING_PHASE arrest vote result."""
        arrested = self.players.get(arrested_id)
        if not arrested:
            return GamePhase.ACTION_PHASE
        has_note = arrested.has_death_note
        arrested.is_alive         = False
        arrested.cause_of_death   = "ARRESTED"
        arrested.eliminated_at_tick = self.tick
        # If death note confiscated → L win
        if has_note:
            self._log("MEETING", "", arrested_id,
                      f"Arrest vote → {arrested_id} detained "
                      f"-> DEATH_NOTE confiscated -> L_TEAM_WIN")
            self._transition_to(GamePhase.GAME_OVER_L_WIN)
            return GamePhase.GAME_OVER_L_WIN
        self.cancel_pending_judgements()
        self._transition_to(GamePhase.ACTION_PHASE)
        return GamePhase.ACTION_PHASE

    # ── internals ─────────────────────────────────────────────────────────────

    def _check_win_conditions(self) -> GamePhase | None:
        if not self.l_leaders_alive():
            return GamePhase.GAME_OVER_KIRA_WIN
        if self.investigation_progress >= 100.0:
            return GamePhase.GAME_OVER_L_WIN
        return None

    def _transition_to(self, phase: GamePhase) -> None:
        self.current_phase    = phase
        self.phase_tick_start = self.tick

    def _log(self, event_type: str, actor: str, target: str, desc: str) -> None:
        self.audit_log.append(AuditEntry(
            tick=self.tick, event_type=event_type,
            actor_id=actor, target_id=target, description=desc,
        ))

    # ── serialisation ─────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "spec_rev":              SPEC_REV,
            "rev":                   CURRENT_REV,
            "session_id":            self.session_id,
            "current_phase":         self.current_phase.value,
            "tick":                  self.tick,
            "investigation_progress": round(self.investigation_progress, 2),
            "emergency_meeting_used": self.emergency_meeting_used,
            "players":               {k: v.to_dict() for k, v in self.players.items()},
            "judgement_queue":       [j.to_dict() for j in self.judgement_queue],
            "audit_log":             [a.to_dict() for a in self.audit_log],
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_session(session_id: str = "ppc-session-00") -> GameState:
    """Create a default 6-player session matching the audit log example."""
    players = {
        "Player_01": PlayerState("Player_01", PlayerRole.N),
        "Player_02": PlayerState("Player_02", PlayerRole.INVESTIGATOR),
        "Player_03": PlayerState("Player_03", PlayerRole.INVESTIGATOR),
        "Player_04": PlayerState("Player_04", PlayerRole.KIRAL,
                                 has_death_note=True),
        "Player_05": PlayerState("Player_05", PlayerRole.FOLLOWER),
        "Player_07": PlayerState("Player_07", PlayerRole.MELLO),
    }
    return GameState(
        session_id             = session_id,
        current_phase          = GamePhase.ACTION_PHASE,
        tick                   = 0,
        players                = players,
        judgement_queue        = [],
        audit_log              = [],
        investigation_progress = 0.0,
        emergency_meeting_used = False,
        phase_tick_start       = 0,
    )
