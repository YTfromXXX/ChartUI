"""cure_oracle/honey_bunny_task_engine.py — Honey Bunny Task Engine.

cure-{era}-r40 — B地点第四十三画面 (Phase AV)
ハニーバニー: タスクをこなして捜査進捗を進め証拠を集める基本役職.

タスク遂行→証拠収集→捜査進捗蓄積 × 天城フィールド高地ボーナス(×0.820).
盤面フェイズ(OPENING/MIDGAME/ENDGAME)によりBPM推移: 90→115→140.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 40
SPEC_REV: str = "cure-{era}-r40"

TASK_BASE_PROGRESS: float = 0.15        # タスク1件あたりの捜査進捗
EVIDENCE_WEIGHT: float = 0.25           # 証拠1件あたりの重み
MAX_TASKS_PER_PHASE: int = 5            # フェイズあたり最大タスク数
AMAGI_TASK_BONUS: float = 0.820         # 天城高地ボーナス (標高820m)
TASK_BPM_OPENING: int = 90              # 開幕BPM
TASK_BPM_MIDGAME: int = 115             # 中盤BPM
TASK_BPM_ENDGAME: int = 140             # 終盤BPM
GRID_SIZE: int = 21                     # 21×21グリッド（天城21,000坪）
AMAGI_SEED: int = 1968                  # 乱数シード


# ── enums ─────────────────────────────────────────────────────────────────────

class TaskType(str, Enum):
    SURVEILLANCE = "SURVEILLANCE"               # 監視タスク
    EVIDENCE_COLLECT = "EVIDENCE_COLLECT"       # 証拠収集
    WITNESS_INTERVIEW = "WITNESS_INTERVIEW"     # 証人インタビュー
    CAMERA_DEPLOY = "CAMERA_DEPLOY"             # カメラ配置
    FIELD_RECON = "FIELD_RECON"                 # フィールド偵察


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class EvidenceType(str, Enum):
    DOCUMENT = "DOCUMENT"
    PHOTO = "PHOTO"
    TESTIMONY = "TESTIMONY"
    PHYSICAL = "PHYSICAL"
    DIGITAL = "DIGITAL"


class BoardPhaseTask(str, Enum):
    OPENING = "OPENING"     # 開幕 BPM=90
    MIDGAME = "MIDGAME"     # 中盤 BPM=115
    ENDGAME = "ENDGAME"     # 終盤 BPM=140


# ── helpers ───────────────────────────────────────────────────────────────────

_BPM_MAP: dict[BoardPhaseTask, int] = {
    BoardPhaseTask.OPENING:  TASK_BPM_OPENING,
    BoardPhaseTask.MIDGAME:  TASK_BPM_MIDGAME,
    BoardPhaseTask.ENDGAME:  TASK_BPM_ENDGAME,
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class TaskRecord:
    task_id: str
    actor_id: str
    task_type: TaskType
    status: TaskStatus
    board_phase: BoardPhaseTask
    bpm: int
    progress_gained: float
    evidence_id: Optional[str]
    tick_assigned: int
    tick_resolved: Optional[int]

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "actor_id": self.actor_id,
            "task_type": self.task_type.value,
            "status": self.status.value,
            "board_phase": self.board_phase.value,
            "bpm": self.bpm,
            "progress_gained": self.progress_gained,
            "evidence_id": self.evidence_id,
            "tick_assigned": self.tick_assigned,
            "tick_resolved": self.tick_resolved,
        }


@dataclass
class EvidenceRecord:
    evidence_id: str
    evidence_type: EvidenceType
    description: str
    actor_id: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "evidence_id": self.evidence_id,
            "evidence_type": self.evidence_type.value,
            "description": self.description,
            "actor_id": self.actor_id,
            "tick": self.tick,
        }


@dataclass
class TaskResult:
    result_id: str
    total_progress: float
    evidence_count: int
    completed_tasks: int
    failed_tasks: int
    amagi_bonus_applied: bool
    amagi_bonus_value: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "total_progress": self.total_progress,
            "evidence_count": self.evidence_count,
            "completed_tasks": self.completed_tasks,
            "failed_tasks": self.failed_tasks,
            "amagi_bonus_applied": self.amagi_bonus_applied,
            "amagi_bonus_value": self.amagi_bonus_value,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class HoneyBunnyTaskSession:
    """ハニーバニータスク管理セッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.tasks: list[TaskRecord] = []
        self.evidence: list[EvidenceRecord] = []
        self.results: list[TaskResult] = []
        self._amagi_bonus_applied: bool = False
        self._log: list[str] = []

    def assign_task(
        self,
        actor_id: str,
        task_type: TaskType,
        board_phase: BoardPhaseTask,
    ) -> TaskRecord:
        """タスクをアサインする."""
        task = TaskRecord(
            task_id=f"TASK-{len(self.tasks):03d}",
            actor_id=actor_id,
            task_type=task_type,
            status=TaskStatus.IN_PROGRESS,
            board_phase=board_phase,
            bpm=_BPM_MAP[board_phase],
            progress_gained=0.0,
            evidence_id=None,
            tick_assigned=self.tick,
            tick_resolved=None,
        )
        self.tasks.append(task)
        self._log.append(
            f"[tick={self.tick}] ASSIGN {actor_id} task={task_type.value} "
            f"phase={board_phase.value} bpm={task.bpm}"
        )
        self.tick += 1
        return task

    def complete_task(
        self,
        task_id: str,
        actor_id: str,
        succeeded: bool,
        evidence_id: Optional[str] = None,
    ) -> TaskRecord:
        """タスクを完了/失敗させる."""
        task = next((t for t in self.tasks if t.task_id == task_id), None)
        if task is None:
            raise ValueError(f"task_id {task_id!r} not found")
        task.status = TaskStatus.COMPLETED if succeeded else TaskStatus.FAILED
        task.progress_gained = TASK_BASE_PROGRESS if succeeded else 0.0
        task.evidence_id = evidence_id
        task.tick_resolved = self.tick
        self._log.append(
            f"[tick={self.tick}] COMPLETE {task_id} actor={actor_id} "
            f"succeeded={succeeded} progress={task.progress_gained}"
        )
        self.tick += 1
        return task

    def collect_evidence(
        self,
        actor_id: str,
        evidence_type: EvidenceType,
        description: str,
    ) -> EvidenceRecord:
        """証拠を収集する."""
        ev = EvidenceRecord(
            evidence_id=f"EV-{len(self.evidence):03d}",
            evidence_type=evidence_type,
            description=description,
            actor_id=actor_id,
            tick=self.tick,
        )
        self.evidence.append(ev)
        self._log.append(
            f"[tick={self.tick}] EVIDENCE {actor_id} type={evidence_type.value} "
            f"id={ev.evidence_id}"
        )
        self.tick += 1
        return ev

    def apply_amagi_bonus(self) -> float:
        """天城高地ボーナスを捜査進捗に適用する."""
        self._amagi_bonus_applied = True
        self._log.append(
            f"[tick={self.tick}] AMAGI_BONUS applied={AMAGI_TASK_BONUS}"
        )
        self.tick += 1
        return AMAGI_TASK_BONUS

    def compute_task_result(self) -> TaskResult:
        """捜査進捗・証拠・タスク完了を集計する."""
        completed = [t for t in self.tasks if t.status == TaskStatus.COMPLETED]
        failed = [t for t in self.tasks if t.status == TaskStatus.FAILED]
        base_progress = sum(t.progress_gained for t in completed)
        evidence_progress = len(self.evidence) * EVIDENCE_WEIGHT
        amagi_bonus_value = AMAGI_TASK_BONUS if self._amagi_bonus_applied else 0.0
        total_progress = round(base_progress + evidence_progress + amagi_bonus_value, 4)

        res = TaskResult(
            result_id=str(uuid.uuid4()),
            total_progress=total_progress,
            evidence_count=len(self.evidence),
            completed_tasks=len(completed),
            failed_tasks=len(failed),
            amagi_bonus_applied=self._amagi_bonus_applied,
            amagi_bonus_value=amagi_bonus_value,
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT progress={total_progress} "
            f"evidence={len(self.evidence)} completed={len(completed)}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        completed = [t for t in self.tasks if t.status == TaskStatus.COMPLETED]
        failed = [t for t in self.tasks if t.status == TaskStatus.FAILED]
        return {
            "tasks_assigned": len(self.tasks),
            "completed_tasks": len(completed),
            "failed_tasks": len(failed),
            "evidence_collected": len(self.evidence),
            "amagi_bonus_applied": self._amagi_bonus_applied,
            "amagi_task_bonus": AMAGI_TASK_BONUS,
            "task_base_progress": TASK_BASE_PROGRESS,
            "evidence_weight": EVIDENCE_WEIGHT,
            "results_computed": len(self.results),
            "grid_size": GRID_SIZE,
            "bpm_opening": TASK_BPM_OPENING,
            "bpm_midgame": TASK_BPM_MIDGAME,
            "bpm_endgame": TASK_BPM_ENDGAME,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "tasks": [t.to_dict() for t in self.tasks],
            "evidence": [e.to_dict() for e in self.evidence],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_honey_bunny_task_session(
    session_id: str = "honey-bunny-task-default",
) -> HoneyBunnyTaskSession:
    """
    Default ハニーバニータスクセッション.

    tick=0:  SURVEILLANCE アサイン (OPENING/BPM=90)
    tick=1:  SURVEILLANCE 完了 → progress+0.15
    tick=2:  EVIDENCE_COLLECT アサイン (MIDGAME/BPM=115)
    tick=3:  証拠収集 (PHOTO)
    tick=4:  EVIDENCE_COLLECT 完了 → progress+0.15
    tick=5:  WITNESS_INTERVIEW アサイン (MIDGAME/BPM=115)
    tick=6:  証拠収集 (TESTIMONY)
    tick=7:  WITNESS_INTERVIEW 完了 → progress+0.15
    tick=8:  CAMERA_DEPLOY アサイン (ENDGAME/BPM=140)
    tick=9:  CAMERA_DEPLOY 完了 → progress+0.15
    tick=10: FIELD_RECON アサイン (ENDGAME/BPM=140)
    tick=11: FIELD_RECON 完了 → progress+0.15
    tick=12: 天城高地ボーナス適用 (+0.820)
    tick=13: 結果計算
    total_progress = 5×0.15 + 2×0.25 + 0.820 = 0.75+0.50+0.820 = 2.070
    Summary: tasks=5(completed=5), evidence=2, amagi_bonus=True
    """
    s = HoneyBunnyTaskSession(session_id=session_id)
    hb = "Player_HoneyBunny"

    # tick=0: SURVEILLANCE
    t0 = s.assign_task(hb, TaskType.SURVEILLANCE, BoardPhaseTask.OPENING)
    # tick=1
    s.complete_task(t0.task_id, hb, succeeded=True)

    # tick=2: EVIDENCE_COLLECT
    t1 = s.assign_task(hb, TaskType.EVIDENCE_COLLECT, BoardPhaseTask.MIDGAME)
    # tick=3: 証拠 (PHOTO)
    ev0 = s.collect_evidence(hb, EvidenceType.PHOTO, "監視カメラ映像写真")
    # tick=4
    s.complete_task(t1.task_id, hb, succeeded=True, evidence_id=ev0.evidence_id)

    # tick=5: WITNESS_INTERVIEW
    t2 = s.assign_task(hb, TaskType.WITNESS_INTERVIEW, BoardPhaseTask.MIDGAME)
    # tick=6: 証拠 (TESTIMONY)
    ev1 = s.collect_evidence(hb, EvidenceType.TESTIMONY, "目撃者証言: キラール接近確認")
    # tick=7
    s.complete_task(t2.task_id, hb, succeeded=True, evidence_id=ev1.evidence_id)

    # tick=8: CAMERA_DEPLOY
    t3 = s.assign_task(hb, TaskType.CAMERA_DEPLOY, BoardPhaseTask.ENDGAME)
    # tick=9
    s.complete_task(t3.task_id, hb, succeeded=True)

    # tick=10: FIELD_RECON
    t4 = s.assign_task(hb, TaskType.FIELD_RECON, BoardPhaseTask.ENDGAME)
    # tick=11
    s.complete_task(t4.task_id, hb, succeeded=True)

    # tick=12: 天城高地ボーナス
    s.apply_amagi_bonus()

    # tick=13: 結果計算
    s.compute_task_result()

    return s
