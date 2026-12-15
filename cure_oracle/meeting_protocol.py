"""cure_oracle/meeting_protocol.py — 緊急会議 + Death Note Transfer Protocol.

cure-{era}-r20 — B地点第二十三画面 (Phase AB)

PPC meeting mechanics:
  - EmergencyMeeting: スーパーメタル special (1-per-game) DISCUSSION→VOTING→VERDICT
  - DeathNote: キラール notebook — write verdicts, transfer to believers
  - CloneKiralAbility: 複製キラール forced conversion during meetings
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 20
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

NOTE_CAPACITY: int = 10        # max entries per Death Note
SUPER_METAL_USES: int = 1      # one emergency meeting per game
MEETING_DURATION_TICKS: int = 5

PHI: float = (1 + 5 ** 0.5) / 2
MENTE_CONST: float = PHI * (2 ** 0.5)   # ≈ 2.2882

# ── enums ─────────────────────────────────────────────────────────────────────

class MeetingPhase(str, Enum):
    DISCUSSION = "DISCUSSION"
    VOTING     = "VOTING"
    VERDICT    = "VERDICT"


class MeetingResult(str, Enum):
    PENDING   = "PENDING"
    GUILTY    = "GUILTY"
    INNOCENT  = "INNOCENT"
    DISMISSED = "DISMISSED"   # no majority reached


class VoteType(str, Enum):
    GUILTY   = "GUILTY"
    INNOCENT = "INNOCENT"
    ABSTAIN  = "ABSTAIN"


class NoteVerdict(str, Enum):
    GUILTY   = "GUILTY"
    INNOCENT = "INNOCENT"


class ConversionOutcome(str, Enum):
    SUCCESS = "SUCCESS"
    FAILED  = "FAILED"
    BLOCKED = "BLOCKED"   # target is BabyFace leader (L/N) — immune


# ── convertible roles (複製キラール can flip these) ────────────────────────────

_CONVERTIBLE_ROLES: frozenset[str] = frozenset({
    "INVESTIGATOR", "HONEY_BUNNY", "ACTIVIST", "SUPER_METAL",
})
_IMMUNE_ROLES: frozenset[str] = frozenset({"L", "N"})

# ── VoteRecord ────────────────────────────────────────────────────────────────

@dataclass
class VoteRecord:
    voter_id:   str
    vote:       VoteType
    meeting_id: str

    def to_dict(self) -> dict:
        return {
            "voter_id":   self.voter_id,
            "vote":       self.vote.value,
            "meeting_id": self.meeting_id,
        }


# ── EmergencyMeeting ──────────────────────────────────────────────────────────

@dataclass
class EmergencyMeeting:
    meeting_id:    str
    caller_id:     str
    phase:         MeetingPhase = MeetingPhase.DISCUSSION
    votes:         list[VoteRecord] = field(default_factory=list)
    result:        MeetingResult    = MeetingResult.PENDING
    tick_called:   int = 0
    tick_resolved: int = 0

    def advance_phase(self) -> MeetingPhase:
        order = [MeetingPhase.DISCUSSION, MeetingPhase.VOTING, MeetingPhase.VERDICT]
        idx   = order.index(self.phase)
        if idx < len(order) - 1:
            self.phase = order[idx + 1]
        return self.phase

    def cast_vote(self, voter_id: str, vote_type: VoteType) -> VoteRecord:
        if self.phase not in (MeetingPhase.VOTING, MeetingPhase.VERDICT):
            self.advance_phase()   # auto-advance from DISCUSSION
        rec = VoteRecord(voter_id=voter_id, vote=vote_type, meeting_id=self.meeting_id)
        self.votes.append(rec)
        return rec

    def resolve(self, tick: int = 0) -> MeetingResult:
        guilty  = sum(1 for v in self.votes if v.vote == VoteType.GUILTY)
        innocent = sum(1 for v in self.votes if v.vote == VoteType.INNOCENT)
        if guilty > innocent:
            self.result = MeetingResult.GUILTY
        elif innocent > guilty:
            self.result = MeetingResult.INNOCENT
        else:
            self.result = MeetingResult.DISMISSED
        self.phase        = MeetingPhase.VERDICT
        self.tick_resolved = tick
        return self.result

    def to_dict(self) -> dict:
        guilty  = sum(1 for v in self.votes if v.vote == VoteType.GUILTY)
        innocent = sum(1 for v in self.votes if v.vote == VoteType.INNOCENT)
        abstain = sum(1 for v in self.votes if v.vote == VoteType.ABSTAIN)
        return {
            "meeting_id":    self.meeting_id,
            "caller_id":     self.caller_id,
            "phase":         self.phase.value,
            "result":        self.result.value,
            "tick_called":   self.tick_called,
            "tick_resolved": self.tick_resolved,
            "vote_tally":    {"guilty": guilty, "innocent": innocent, "abstain": abstain},
            "votes":         [v.to_dict() for v in self.votes],
        }


# ── DeathNote ─────────────────────────────────────────────────────────────────

@dataclass
class NoteEntry:
    entry_id:    str
    player_id:   str
    verdict:     NoteVerdict
    written_tick: int
    written_by:  str    # player_id of note holder at write time

    def to_dict(self) -> dict:
        return {
            "entry_id":     self.entry_id,
            "player_id":    self.player_id,
            "verdict":      self.verdict.value,
            "written_tick": self.written_tick,
            "written_by":   self.written_by,
        }


@dataclass
class TransferRecord:
    from_holder: str
    to_holder:   str
    tick:        int

    def to_dict(self) -> dict:
        return {"from": self.from_holder, "to": self.to_holder, "tick": self.tick}


@dataclass
class DeathNote:
    note_id:          str
    holder_id:        str
    entries:          list[NoteEntry]     = field(default_factory=list)
    transfer_history: list[TransferRecord] = field(default_factory=list)
    _next_entry:      int                 = field(default=1, repr=False)

    def write_entry(self, player_id: str, verdict: NoteVerdict, tick: int = 0) -> NoteEntry:
        if len(self.entries) >= NOTE_CAPACITY:
            raise ValueError(f"DeathNote {self.note_id} full ({NOTE_CAPACITY} entries)")
        eid   = f"note-{self._next_entry:03d}"
        self._next_entry += 1
        entry = NoteEntry(
            entry_id=eid,
            player_id=player_id,
            verdict=verdict,
            written_tick=tick,
            written_by=self.holder_id,
        )
        self.entries.append(entry)
        return entry

    def transfer(self, new_holder_id: str, tick: int = 0) -> TransferRecord:
        rec = TransferRecord(
            from_holder=self.holder_id,
            to_holder=new_holder_id,
            tick=tick,
        )
        self.transfer_history.append(rec)
        self.holder_id = new_holder_id
        return rec

    def to_dict(self) -> dict:
        return {
            "note_id":          self.note_id,
            "holder_id":        self.holder_id,
            "entry_count":      len(self.entries),
            "capacity":         NOTE_CAPACITY,
            "entries":          [e.to_dict() for e in self.entries],
            "transfer_history": [t.to_dict() for t in self.transfer_history],
        }


# ── CloneKiralAbility ─────────────────────────────────────────────────────────

@dataclass
class ConversionRecord:
    target_player: str
    target_role:   str
    meeting_id:    str
    outcome:       ConversionOutcome
    tick:          int

    def to_dict(self) -> dict:
        return {
            "target_player": self.target_player,
            "target_role":   self.target_role,
            "meeting_id":    self.meeting_id,
            "outcome":       self.outcome.value,
            "tick":          self.tick,
        }


@dataclass
class CloneKiralAbility:
    conversions: list[ConversionRecord] = field(default_factory=list)

    def attempt_convert(
        self,
        target_player: str,
        target_role: str,
        meeting_id: str,
        tick: int = 0,
    ) -> ConversionRecord:
        if target_role.upper() in _IMMUNE_ROLES:
            outcome = ConversionOutcome.BLOCKED
        elif target_role.upper() in _CONVERTIBLE_ROLES:
            outcome = ConversionOutcome.SUCCESS
        else:
            outcome = ConversionOutcome.FAILED
        rec = ConversionRecord(
            target_player=target_player,
            target_role=target_role,
            meeting_id=meeting_id,
            outcome=outcome,
            tick=tick,
        )
        self.conversions.append(rec)
        return rec

    def success_count(self) -> int:
        return sum(1 for c in self.conversions if c.outcome == ConversionOutcome.SUCCESS)

    def to_dict(self) -> dict:
        return {
            "conversion_count": len(self.conversions),
            "success_count":    self.success_count(),
            "conversions":      [c.to_dict() for c in self.conversions],
        }


# ── MeetingSession ────────────────────────────────────────────────────────────

@dataclass
class MeetingSession:
    session_id:               str
    meetings:                 list[EmergencyMeeting] = field(default_factory=list)
    death_note:               Optional[DeathNote]    = None
    clone_kiral:              CloneKiralAbility      = field(default_factory=CloneKiralAbility)
    super_metal_uses_remaining: int                  = SUPER_METAL_USES
    tick:                     int                    = 0
    meeting_log:              list[str]              = field(default_factory=list)
    _next_meeting:            int                    = field(default=1, repr=False)

    def call_emergency_meeting(self, caller_id: str) -> EmergencyMeeting:
        if self.super_metal_uses_remaining <= 0:
            raise ValueError("スーパーメタル special already used this game")
        self.super_metal_uses_remaining -= 1
        mid = hashlib.sha256(f"{caller_id}:{self.tick}".encode()).hexdigest()[:8]
        meeting = EmergencyMeeting(
            meeting_id=mid,
            caller_id=caller_id,
            tick_called=self.tick,
        )
        self.meetings.append(meeting)
        self.meeting_log.append(
            f"[meeting] {caller_id} called emergency meeting id={mid} @tick{self.tick}"
        )
        return meeting

    def cast_vote(self, meeting_id: str, voter_id: str, vote_type: VoteType) -> VoteRecord:
        m = self._get_meeting(meeting_id)
        rec = m.cast_vote(voter_id, vote_type)
        self.meeting_log.append(
            f"[vote] {voter_id}→{vote_type.value} in meeting {meeting_id}"
        )
        return rec

    def resolve_meeting(self, meeting_id: str) -> MeetingResult:
        m      = self._get_meeting(meeting_id)
        result = m.resolve(tick=self.tick)
        self.meeting_log.append(
            f"[verdict] meeting {meeting_id}: {result.value} @tick{self.tick}"
        )
        return result

    def write_death_note(
        self, player_id: str, verdict: NoteVerdict, tick: int = 0
    ) -> NoteEntry:
        if self.death_note is None:
            raise ValueError("No death note in session")
        entry = self.death_note.write_entry(player_id, verdict, tick or self.tick)
        self.meeting_log.append(
            f"[note] {verdict.value}→{player_id} written @tick{self.tick}"
        )
        return entry

    def transfer_death_note(self, new_holder_id: str) -> TransferRecord:
        if self.death_note is None:
            raise ValueError("No death note in session")
        rec = self.death_note.transfer(new_holder_id, tick=self.tick)
        self.meeting_log.append(
            f"[transfer] note → {new_holder_id} @tick{self.tick}"
        )
        return rec

    def clone_kiral_convert(
        self, target_player: str, target_role: str, meeting_id: str
    ) -> ConversionRecord:
        rec = self.clone_kiral.attempt_convert(
            target_player, target_role, meeting_id, tick=self.tick
        )
        self.meeting_log.append(
            f"[convert] {target_player}/{target_role}→{rec.outcome.value} @tick{self.tick}"
        )
        return rec

    def get_meeting_summary(self) -> dict:
        return {
            "total_meetings":             len(self.meetings),
            "super_metal_uses_remaining": self.super_metal_uses_remaining,
            "note_entries":               len(self.death_note.entries) if self.death_note else 0,
            "note_holder":                self.death_note.holder_id if self.death_note else None,
            "conversions_succeeded":      self.clone_kiral.success_count(),
            "pending_meetings":           sum(
                1 for m in self.meetings if m.result == MeetingResult.PENDING
            ),
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":    SPEC_REV,
            "rev":         CURRENT_REV,
            "session_id":  self.session_id,
            "tick":        self.tick,
            "summary":     self.get_meeting_summary(),
            "meetings":    [m.to_dict() for m in self.meetings],
            "death_note":  self.death_note.to_dict() if self.death_note else None,
            "clone_kiral": self.clone_kiral.to_dict(),
            "meeting_log": self.meeting_log,
        }

    def _get_meeting(self, meeting_id: str) -> EmergencyMeeting:
        for m in self.meetings:
            if m.meeting_id == meeting_id:
                return m
        raise KeyError(f"meeting {meeting_id!r} not found")


# ── factory ───────────────────────────────────────────────────────────────────

def default_meeting_session(session_id: str = "meeting-default") -> MeetingSession:
    s = MeetingSession(session_id=session_id)

    # Initialise Death Note — held by Kiral
    s.death_note = DeathNote(note_id="note-kiral", holder_id="Player_Kiral")

    # Kiral writes 3 entries
    s.write_death_note("Player_N",         NoteVerdict.GUILTY,   tick=1)
    s.write_death_note("Player_L",         NoteVerdict.GUILTY,   tick=2)
    s.write_death_note("Player_HoneyBunny", NoteVerdict.INNOCENT, tick=3)

    # Kiral transfers note to follower (Spy)
    s.transfer_death_note("Player_Spy")

    # Super Metal calls emergency meeting (tick=4)
    s.tick = 4
    meeting = s.call_emergency_meeting("Player_SuperMetal")
    mid = meeting.meeting_id

    # Votes: 4 guilty, 3 innocent, 1 abstain
    for voter, vote in [
        ("Player_L",         VoteType.GUILTY),
        ("Player_N",         VoteType.GUILTY),
        ("Player_Activist",  VoteType.GUILTY),
        ("Player_HoneyBunny",VoteType.GUILTY),
        ("Player_Kiral",     VoteType.INNOCENT),
        ("Player_CloneKiral",VoteType.INNOCENT),
        ("Player_SuperNinja", VoteType.INNOCENT),
        ("Player_Mello",     VoteType.ABSTAIN),
    ]:
        s.cast_vote(mid, voter, vote)

    # Resolve meeting
    s.tick = 5
    s.resolve_meeting(mid)

    # Clone Kiral attempts conversions during the meeting
    s.clone_kiral_convert("Player_HoneyBunny", "HONEY_BUNNY",   mid)   # SUCCESS
    s.clone_kiral_convert("Player_Activist",   "ACTIVIST",      mid)   # SUCCESS
    s.clone_kiral_convert("Player_N",          "N",             mid)   # BLOCKED (immune)

    s.meeting_log.append(
        f"[init] meeting protocol ready — {len(s.meetings)} meeting(s), "
        f"{len(s.death_note.entries)} note entries, "
        f"{s.clone_kiral.success_count()} conversion(s)"
    )
    return s
