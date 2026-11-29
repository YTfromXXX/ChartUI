"""cure_oracle/note_system_engine.py — Note System Engine.

cure-{era}-r35 — B地点第三十八画面 (Phase AQ)
キラールノート/判決システム.

キラール記入 → 信者へのノート譲渡 → Amagi原則封印 →
メロ窃盗試み(FAILED) → 判決執行.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 35
SPEC_REV: str = "cure-{era}-r35"

NOTE_MAX_ENTRIES: int = 16          # ノート最大記入数
NOTE_VERDICT_EXPIRY_TICKS: int = 10  # 判決有効期間（tick数）
NOTE_AMAGI_SEAL_BITS: int = 256     # Amagi封印ビット数
AMAGI_SEAL_SEED: int = 1968         # 天城シード（標高→乱数シード）


# ── enums ─────────────────────────────────────────────────────────────────────

class NoteOwner(str, Enum):
    KIRAL = "KIRAL"
    KIRAL_CLONE = "KIRAL_CLONE"
    BELIEVER = "BELIEVER"
    THIRD_PARTY = "THIRD_PARTY"


class VerdictType(str, Enum):
    EXECUTION = "EXECUTION"     # 処刑
    ACQUITTAL = "ACQUITTAL"     # 無罪放免
    SUSPENDED = "SUSPENDED"     # 執行猶予


class NoteState(str, Enum):
    ACTIVE = "ACTIVE"       # 使用中
    PASSED = "PASSED"       # 譲渡済み
    SEALED = "SEALED"       # Amagi封印済み
    BURNED = "BURNED"       # 焼却済み（証拠隠滅）


class SealMethod(str, Enum):
    AMAGI_PRINCIPLE = "AMAGI_PRINCIPLE"  # Amagi原則ZKP封印
    ZKP_COMMITMENT = "ZKP_COMMITMENT"   # 標準ZKP封印
    PLAIN = "PLAIN"                      # 平文（封印なし）


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class NoteEntry:
    entry_id: str
    notebook_id: str
    writer_id: str
    writer_role: str
    target_id: str
    verdict_type: VerdictType
    verdict_text: str
    is_concealed: bool   # True → Amagi原則で記入者・対象を秘匿
    tick: int

    def to_dict(self) -> dict:
        return {
            "entry_id": self.entry_id,
            "notebook_id": self.notebook_id,
            "writer_id": self.writer_id if not self.is_concealed else "CONCEALED",
            "writer_role": self.writer_role if not self.is_concealed else "CONCEALED",
            "target_id": self.target_id if not self.is_concealed else "CONCEALED",
            "verdict_type": self.verdict_type.value,
            "verdict_text": self.verdict_text if not self.is_concealed else "CONCEALED",
            "is_concealed": self.is_concealed,
            "tick": self.tick,
        }


@dataclass
class NotePassRecord:
    pass_id: str
    notebook_id: str
    from_id: str
    from_role: str
    to_id: str
    to_role: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "pass_id": self.pass_id,
            "notebook_id": self.notebook_id,
            "from_id": self.from_id,
            "from_role": self.from_role,
            "to_id": self.to_id,
            "to_role": self.to_role,
            "tick": self.tick,
        }


@dataclass
class AmagiSeal:
    seal_id: str
    notebook_id: str
    seal_method: SealMethod
    commitment_hash: str   # sha256(f"{AMAGI_SEAL_SEED}:{notebook_id}")[:32]
    tick: int

    def to_dict(self) -> dict:
        return {
            "seal_id": self.seal_id,
            "notebook_id": self.notebook_id,
            "seal_method": self.seal_method.value,
            "commitment_hash": self.commitment_hash,
            "tick": self.tick,
        }


@dataclass
class NoteStealAttempt:
    attempt_id: str
    notebook_id: str
    actor_id: str
    actor_role: str
    succeeded: bool
    tick: int

    def to_dict(self) -> dict:
        return {
            "attempt_id": self.attempt_id,
            "notebook_id": self.notebook_id,
            "actor_id": self.actor_id,
            "actor_role": self.actor_role,
            "succeeded": self.succeeded,
            "tick": self.tick,
        }


@dataclass
class NoteResult:
    result_id: str
    notebook_id: str
    entry_id: str
    target_id: str
    verdict_type: VerdictType
    executed_at_tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "notebook_id": self.notebook_id,
            "entry_id": self.entry_id,
            "target_id": self.target_id,
            "verdict_type": self.verdict_type.value,
            "executed_at_tick": self.executed_at_tick,
        }


# ── helpers ───────────────────────────────────────────────────────────────────

def _amagi_commitment(notebook_id: str) -> str:
    raw = f"{AMAGI_SEAL_SEED}:{notebook_id}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


# ── session ───────────────────────────────────────────────────────────────────

class NoteSession:
    """キラールノート/判決セッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.entries: list[NoteEntry] = []
        self.pass_records: list[NotePassRecord] = []
        self.seals: list[AmagiSeal] = []
        self.steal_attempts: list[NoteStealAttempt] = []
        self.results: list[NoteResult] = []
        self._log: list[str] = []
        self._entry_map: dict[str, NoteEntry] = {}
        self._notebook_states: dict[str, NoteState] = {}

    def _get_state(self, notebook_id: str) -> NoteState:
        return self._notebook_states.get(notebook_id, NoteState.ACTIVE)

    def write_entry(
        self,
        notebook_id: str,
        writer_id: str,
        writer_role: str,
        target_id: str,
        verdict_type: VerdictType,
        verdict_text: str,
        is_concealed: bool = True,
    ) -> NoteEntry:
        """ノートに判決を記入する."""
        if self._get_state(notebook_id) == NoteState.BURNED:
            raise ValueError("notebook has been burned")
        if notebook_id not in self._notebook_states:
            self._notebook_states[notebook_id] = NoteState.ACTIVE

        entry = NoteEntry(
            entry_id=str(uuid.uuid4()),
            notebook_id=notebook_id,
            writer_id=writer_id,
            writer_role=writer_role,
            target_id=target_id,
            verdict_type=verdict_type,
            verdict_text=verdict_text,
            is_concealed=is_concealed,
            tick=self.tick,
        )
        self.entries.append(entry)
        self._entry_map[entry.entry_id] = entry
        self._log.append(
            f"[tick={self.tick}] WRITE {writer_role}→{target_id} "
            f"{verdict_type.value} concealed={is_concealed}"
        )
        self.tick += 1
        return entry

    def pass_note(
        self,
        notebook_id: str,
        from_id: str,
        from_role: str,
        to_id: str,
        to_role: str,
    ) -> NotePassRecord:
        """ノートを信者へ譲渡する."""
        rec = NotePassRecord(
            pass_id=str(uuid.uuid4()),
            notebook_id=notebook_id,
            from_id=from_id,
            from_role=from_role,
            to_id=to_id,
            to_role=to_role,
            tick=self.tick,
        )
        self.pass_records.append(rec)
        self._notebook_states[notebook_id] = NoteState.PASSED
        self._log.append(
            f"[tick={self.tick}] PASS {from_role}→{to_role}"
        )
        self.tick += 1
        return rec

    def seal_note(
        self,
        notebook_id: str,
        method: SealMethod = SealMethod.AMAGI_PRINCIPLE,
    ) -> AmagiSeal:
        """Amagi原則でノートを封印する."""
        seal = AmagiSeal(
            seal_id=str(uuid.uuid4()),
            notebook_id=notebook_id,
            seal_method=method,
            commitment_hash=_amagi_commitment(notebook_id),
            tick=self.tick,
        )
        self.seals.append(seal)
        self._notebook_states[notebook_id] = NoteState.SEALED
        self._log.append(
            f"[tick={self.tick}] SEAL {method.value} hash={seal.commitment_hash[:8]}…"
        )
        self.tick += 1
        return seal

    def steal_attempt(
        self,
        notebook_id: str,
        actor_id: str,
        actor_role: str,
        succeeded: bool,
    ) -> NoteStealAttempt:
        """メロ＆ラブによるノート窃盗試み."""
        attempt = NoteStealAttempt(
            attempt_id=str(uuid.uuid4()),
            notebook_id=notebook_id,
            actor_id=actor_id,
            actor_role=actor_role,
            succeeded=succeeded,
            tick=self.tick,
        )
        self.steal_attempts.append(attempt)
        self._log.append(
            f"[tick={self.tick}] STEAL {actor_role} {'SUCCESS' if succeeded else 'FAILED'}"
        )
        self.tick += 1
        return attempt

    def execute_verdict(self, entry_id: str) -> NoteResult:
        """判決を執行する."""
        entry = self._entry_map[entry_id]
        res = NoteResult(
            result_id=str(uuid.uuid4()),
            notebook_id=entry.notebook_id,
            entry_id=entry_id,
            target_id=entry.target_id,
            verdict_type=entry.verdict_type,
            executed_at_tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] EXECUTE {entry.verdict_type.value} target={entry.target_id}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        executions = [r for r in self.results if r.verdict_type == VerdictType.EXECUTION]
        successful_steals = [a for a in self.steal_attempts if a.succeeded]
        sealed = [nb for nb, st in self._notebook_states.items() if st == NoteState.SEALED]
        return {
            "total_entries": len(self.entries),
            "total_notebooks": len(self._notebook_states),
            "pass_records": len(self.pass_records),
            "sealed_notebooks": len(sealed),
            "steal_attempts": len(self.steal_attempts),
            "successful_steals": len(successful_steals),
            "verdicts_executed": len(self.results),
            "executions": len(executions),
            "amagi_seal_seed": AMAGI_SEAL_SEED,
            "note_max_entries": NOTE_MAX_ENTRIES,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "notebook_states": {nb: st.value for nb, st in self._notebook_states.items()},
            "session_summary": self.get_session_summary(),
            "entries": [e.to_dict() for e in self.entries],
            "pass_records": [p.to_dict() for p in self.pass_records],
            "seals": [s.to_dict() for s in self.seals],
            "steal_attempts": [a.to_dict() for a in self.steal_attempts],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_note_session(
    session_id: str = "note-default",
) -> NoteSession:
    """
    Default キラールノート/判決セッション.

    tick=0: Kiral 記入 CameramanJr → EXECUTION (concealed)
    tick=1: Kiral 記入 N → EXECUTION (concealed)
    tick=2: Kiral 記入 HoneyBunny → SUSPENDED (concealed)
    tick=3: Kiral ノートを KiralClone へ譲渡
    tick=4: KiralClone 記入 SuperMetal → EXECUTION (concealed)
    tick=5: Mello 窃盗試み → FAILED（Amagi封印済み）
    tick=6: Amagi封印 (AMAGI_PRINCIPLE)
    tick=7: CameramanJr 判決執行 (EXECUTION)
    tick=8: N 判決執行 (EXECUTION)
    Summary: entries=4, passed=1, sealed=1, steal_attempts=1,
             successful_steals=0, executions=2
    """
    s = NoteSession(session_id=session_id)
    nb = "KIRAL_NOTE_01"

    # tick=0〜2: Kiral 記入
    e_camera = s.write_entry(
        nb, "Player_Kiral", "KIRAL",
        "Player_CameramanJr", VerdictType.EXECUTION,
        "捜査指揮者を天裁する", is_concealed=True,
    )
    e_n = s.write_entry(
        nb, "Player_Kiral", "KIRAL",
        "Player_N", VerdictType.EXECUTION,
        "SPK尾行者を天裁する", is_concealed=True,
    )
    s.write_entry(
        nb, "Player_Kiral", "KIRAL",
        "Player_HoneyBunny", VerdictType.SUSPENDED,
        "証拠収集者を執行猶予とする", is_concealed=True,
    )

    # tick=3: 譲渡
    s.pass_note(
        nb,
        "Player_Kiral", "KIRAL",
        "Player_KiralClone", "KIRAL_CLONE",
    )

    # tick=4: KiralClone 記入
    s.write_entry(
        nb, "Player_KiralClone", "KIRAL_CLONE",
        "Player_SuperMetal", VerdictType.EXECUTION,
        "緊急会議招集者を天裁する", is_concealed=True,
    )

    # tick=5: Mello 窃盗試み → 失敗
    s.steal_attempt(
        nb, "Player_Mello", "MELLO", succeeded=False,
    )

    # tick=6: Amagi封印
    s.seal_note(nb, SealMethod.AMAGI_PRINCIPLE)

    # tick=7〜8: 判決執行
    s.execute_verdict(e_camera.entry_id)
    s.execute_verdict(e_n.entry_id)

    return s
