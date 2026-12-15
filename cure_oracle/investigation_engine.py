"""cure_oracle/investigation_engine.py — Investigation Progress Engine.

cure-{era}-r28 — B地点第三十一画面 (Phase AJ)

捜査進捗システム + 天城フィールド効果:
  天城フィールド効果  : investigation_progress += 0.820 per tick (高地ボーナス)
  ハニーバニー       : タスクをこなして捜査進捗を進め証拠を集める基本役職
  キラール天裁       : FIKU MOUNTAIN陣形 → 全列射程 (S4 q≥0.75 ゾーン)
  Amagi Principle   : 「日常とは異なる視点から物事を見る」→ ZKP ロール隠蔽の哲学的背景
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 28
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

AMAGI_FIELD_BONUS: float    = 0.820   # 高地ボーナス: 標高820m 天城フィールド
HONEY_BUNNY_TASK_GAIN: float = 0.10   # ハニーバニー タスク1件あたりの捜査進捗増加
EVIDENCE_WEIGHT_MAX: float  = 1.0     # 証拠スコア最大値
GUILTY_EVIDENCE_THRESHOLD: float = 1.0  # 有罪判定に必要な証拠スコア合計
INVESTIGATION_MAX: float    = 5.0     # 捜査進捗上限
MOUNTAIN_CENTER_Q_MIN: float = 0.75   # FIKU MOUNTAIN: S4 四天王ゾーン (q ≥ 0.75)


# ── enums ─────────────────────────────────────────────────────────────────────

class EvidenceType(str, Enum):
    PHYSICAL   = "PHYSICAL"    # 物理的証拠
    TESTIMONY  = "TESTIMONY"   # 証言
    DIGITAL    = "DIGITAL"     # デジタル証拠
    WITNESS    = "WITNESS"     # 目撃証言


class TaskType(str, Enum):
    SURVEILLANCE = "SURVEILLANCE"  # 監視
    INTERCEPT    = "INTERCEPT"     # 傍受
    ANALYSIS     = "ANALYSIS"      # 分析
    FIELD_WORK   = "FIELD_WORK"    # フィールドワーク


class JudgmentRange(str, Enum):
    SINGLE_COLUMN = "SINGLE_COLUMN"  # 通常射程: 1列
    ALL_COLUMNS   = "ALL_COLUMNS"    # MOUNTAIN 形成時: 全列射程


class FieldEffect(str, Enum):
    STANDARD        = "STANDARD"         # 通常フィールド
    AMAGI_HIGH_GROUND = "AMAGI_HIGH_GROUND"  # 天城高地: 捜査進捗ボーナス


class MenteZone(str, Enum):
    S1 = "S1"   # 多聞天 0.50 ≤ q < 0.75
    S2 = "S2"   # 増長天 q < 0.25
    S3 = "S3"   # 持国天 0.25 ≤ q < 0.50
    S4 = "S4"   # 広目天 q ≥ 0.75 (MOUNTAIN center zone)


# ── EvidenceRecord ────────────────────────────────────────────────────────────

@dataclass
class EvidenceRecord:
    evidence_id:   str
    evidence_type: EvidenceType
    collector_id:  str    # usually ハニーバニー
    collector_role: str
    weight:        float  # 0.0 – 1.0
    target_id:     str    # suspect
    tick:          int
    notes:         str = ""

    def to_dict(self) -> dict:
        return {
            "evidence_id":    self.evidence_id,
            "evidence_type":  self.evidence_type.value,
            "collector_id":   self.collector_id,
            "collector_role": self.collector_role,
            "weight":         self.weight,
            "target_id":      self.target_id,
            "tick":           self.tick,
            "notes":          self.notes,
        }


# ── TaskRecord ────────────────────────────────────────────────────────────────

@dataclass
class TaskRecord:
    task_id:       str
    player_id:     str
    player_role:   str
    task_type:     TaskType
    completed:     bool
    progress_gain: float    # added to investigation_progress
    tick:          int
    notes:         str = ""

    def to_dict(self) -> dict:
        return {
            "task_id":       self.task_id,
            "player_id":     self.player_id,
            "player_role":   self.player_role,
            "task_type":     self.task_type.value,
            "completed":     self.completed,
            "progress_gain": self.progress_gain,
            "tick":          self.tick,
            "notes":         self.notes,
        }


# ── InvestigationTick ─────────────────────────────────────────────────────────

@dataclass
class InvestigationTick:
    tick_id:          str
    tick:             int
    field_effect:     FieldEffect
    progress_before:  float
    bonus_applied:    float
    task_gain:        float
    progress_after:   float
    amagi_principle:  str = ""

    def to_dict(self) -> dict:
        return {
            "tick_id":         self.tick_id,
            "tick":            self.tick,
            "field_effect":    self.field_effect.value,
            "progress_before": self.progress_before,
            "bonus_applied":   self.bonus_applied,
            "task_gain":       self.task_gain,
            "progress_after":  self.progress_after,
            "amagi_principle": self.amagi_principle,
        }


# ── HeavenJudgment (キラール「天裁」コマンド) ─────────────────────────────────

@dataclass
class HeavenJudgment:
    judgment_id:    str
    kiral_id:       str
    formation:      str    # "MOUNTAIN"
    center_q:       float  # q value of center piece (must be ≥ MOUNTAIN_CENTER_Q_MIN)
    mente_zone:     MenteZone
    judgment_range: JudgmentRange
    target_ids:     list[str]
    tick:           int
    notes:          str = ""

    def is_full_range(self) -> bool:
        return self.judgment_range == JudgmentRange.ALL_COLUMNS

    def to_dict(self) -> dict:
        return {
            "judgment_id":    self.judgment_id,
            "kiral_id":       self.kiral_id,
            "formation":      self.formation,
            "center_q":       self.center_q,
            "mente_zone":     self.mente_zone.value,
            "judgment_range": self.judgment_range.value,
            "target_ids":     self.target_ids,
            "is_full_range":  self.is_full_range(),
            "tick":           self.tick,
            "notes":          self.notes,
        }


# ── InvestigationSession ──────────────────────────────────────────────────────

@dataclass
class InvestigationSession:
    session_id:          str
    investigation_progress: float            = 0.0
    evidence_records:    list[EvidenceRecord]  = field(default_factory=list)
    task_records:        list[TaskRecord]      = field(default_factory=list)
    tick_records:        list[InvestigationTick] = field(default_factory=list)
    heaven_judgments:    list[HeavenJudgment]  = field(default_factory=list)
    tick:                int                  = 0
    session_log:         list[str]            = field(default_factory=list)

    def _make_id(self, prefix: str, *parts: str) -> str:
        return hashlib.sha256(
            f"{self.session_id}:{prefix}:{':'.join(parts)}:{self.tick}".encode()
        ).hexdigest()[:8]

    def add_task(
        self,
        player_id: str,
        player_role: str,
        task_type: TaskType,
        completed: bool = True,
    ) -> TaskRecord:
        gain = HONEY_BUNNY_TASK_GAIN if completed else 0.0
        rec = TaskRecord(
            task_id=self._make_id("task", player_id, task_type.value),
            player_id=player_id,
            player_role=player_role,
            task_type=task_type,
            completed=completed,
            progress_gain=gain,
            tick=self.tick,
            notes=f"ハニーバニータスク +{gain:.2f}" if player_role == "HONEY_BUNNY" else "",
        )
        self.task_records.append(rec)
        self.investigation_progress = min(
            INVESTIGATION_MAX,
            self.investigation_progress + gain,
        )
        self.session_log.append(
            f"[task] {player_id}/{player_role} {task_type.value} "
            f"completed={completed} gain={gain:.2f} progress={self.investigation_progress:.3f}"
        )
        return rec

    def collect_evidence(
        self,
        collector_id: str,
        collector_role: str,
        evidence_type: EvidenceType,
        target_id: str,
        weight: float,
    ) -> EvidenceRecord:
        weight = max(0.0, min(EVIDENCE_WEIGHT_MAX, weight))
        rec = EvidenceRecord(
            evidence_id=self._make_id("ev", collector_id, evidence_type.value),
            evidence_type=evidence_type,
            collector_id=collector_id,
            collector_role=collector_role,
            weight=weight,
            target_id=target_id,
            tick=self.tick,
            notes=f"証拠収集 weight={weight:.2f}",
        )
        self.evidence_records.append(rec)
        self.session_log.append(
            f"[evidence] {collector_id}/{collector_role} → {target_id} "
            f"{evidence_type.value} weight={weight:.2f}"
        )
        return rec

    def advance_tick(self, field_effect: FieldEffect = FieldEffect.AMAGI_HIGH_GROUND) -> InvestigationTick:
        """Advance one game tick, applying the Amagi field bonus."""
        progress_before = self.investigation_progress
        bonus = AMAGI_FIELD_BONUS if field_effect == FieldEffect.AMAGI_HIGH_GROUND else 0.0
        task_gain_this_tick = sum(
            r.progress_gain for r in self.task_records if r.tick == self.tick
        )
        self.investigation_progress = min(
            INVESTIGATION_MAX,
            progress_before + bonus,
        )
        principle = (
            "「斬新な発想は自然豊かな環境から」Amagi Principle: 高地ボーナス適用"
            if field_effect == FieldEffect.AMAGI_HIGH_GROUND else ""
        )
        rec = InvestigationTick(
            tick_id=self._make_id("tick", str(self.tick)),
            tick=self.tick,
            field_effect=field_effect,
            progress_before=progress_before,
            bonus_applied=bonus,
            task_gain=task_gain_this_tick,
            progress_after=self.investigation_progress,
            amagi_principle=principle,
        )
        self.tick_records.append(rec)
        self.session_log.append(
            f"[tick] t={self.tick} effect={field_effect.value} "
            f"before={progress_before:.3f} bonus={bonus:.3f} "
            f"after={self.investigation_progress:.3f}"
        )
        self.tick += 1
        return rec

    def heaven_judgment(
        self,
        kiral_id: str,
        center_q: float,
        target_ids: list[str],
    ) -> HeavenJudgment:
        """キラール「天裁」コマンド — MOUNTAIN陣形時に全列射程へ拡張する."""
        formation = "MOUNTAIN"
        # S4 zone if center_q ≥ 0.75 (MOUNTAIN center → 全列射程)
        if center_q >= MOUNTAIN_CENTER_Q_MIN:
            mente_zone = MenteZone.S4
            judgment_range = JudgmentRange.ALL_COLUMNS
        elif center_q >= 0.50:
            mente_zone = MenteZone.S1
            judgment_range = JudgmentRange.SINGLE_COLUMN
        elif center_q >= 0.25:
            mente_zone = MenteZone.S3
            judgment_range = JudgmentRange.SINGLE_COLUMN
        else:
            mente_zone = MenteZone.S2
            judgment_range = JudgmentRange.SINGLE_COLUMN

        rec = HeavenJudgment(
            judgment_id=self._make_id("hj", kiral_id, f"{center_q:.3f}"),
            kiral_id=kiral_id,
            formation=formation,
            center_q=center_q,
            mente_zone=mente_zone,
            judgment_range=judgment_range,
            target_ids=list(target_ids),
            tick=self.tick,
            notes=(
                "FIKU MOUNTAIN: 富士山型陣形 → 全列射程 (Amagi Principle)"
                if judgment_range == JudgmentRange.ALL_COLUMNS
                else "MOUNTAIN: S4未達 → 単列射程"
            ),
        )
        self.heaven_judgments.append(rec)
        self.session_log.append(
            f"[heaven] {kiral_id} MOUNTAIN q={center_q:.3f} "
            f"zone={mente_zone.value} range={judgment_range.value} "
            f"targets={len(target_ids)}"
        )
        return rec

    def total_evidence_weight(self, target_id: str) -> float:
        return sum(e.weight for e in self.evidence_records if e.target_id == target_id)

    def is_guilty(self, target_id: str) -> bool:
        return self.total_evidence_weight(target_id) >= GUILTY_EVIDENCE_THRESHOLD

    def get_session_summary(self) -> dict:
        return {
            "investigation_progress":  round(self.investigation_progress, 4),
            "investigation_max":       INVESTIGATION_MAX,
            "amagi_field_bonus":       AMAGI_FIELD_BONUS,
            "total_tasks":             len(self.task_records),
            "completed_tasks":         sum(1 for t in self.task_records if t.completed),
            "total_evidence":          len(self.evidence_records),
            "total_ticks":             len(self.tick_records),
            "heaven_judgments":        len(self.heaven_judgments),
            "full_range_judgments":    sum(
                1 for j in self.heaven_judgments if j.is_full_range()
            ),
            "mountain_q_min":          MOUNTAIN_CENTER_Q_MIN,
            "amagi_principle":         "「斬新な発想は自然豊かな環境から」(Amagi Homestead)",
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":              SPEC_REV,
            "rev":                   CURRENT_REV,
            "session_id":            self.session_id,
            "tick":                  self.tick,
            "session_summary":       self.get_session_summary(),
            "evidence_records":      [e.to_dict() for e in self.evidence_records],
            "task_records":          [t.to_dict() for t in self.task_records],
            "tick_records":          [t.to_dict() for t in self.tick_records],
            "heaven_judgments":      [j.to_dict() for j in self.heaven_judgments],
            "session_log":           self.session_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_investigation_session(
    session_id: str = "investigation-default",
) -> InvestigationSession:
    s = InvestigationSession(session_id=session_id)

    # ── ハニーバニー タスク3件 ─────────────────────────────────────────────────
    s.tick = 0
    s.add_task("Player_HoneyBunny", "HONEY_BUNNY", TaskType.FIELD_WORK,  completed=True)
    s.add_task("Player_HoneyBunny", "HONEY_BUNNY", TaskType.SURVEILLANCE, completed=True)
    s.add_task("Player_HoneyBunny", "HONEY_BUNNY", TaskType.ANALYSIS,    completed=True)

    # ── ハニーバニー 証拠収集 ─────────────────────────────────────────────────
    s.collect_evidence(
        "Player_HoneyBunny", "HONEY_BUNNY",
        EvidenceType.PHYSICAL, "Player_Kiral", weight=0.6,
    )
    s.collect_evidence(
        "Player_N", "N",
        EvidenceType.TESTIMONY, "Player_Kiral", weight=0.5,
    )

    # ── 天城フィールド効果: 3 ticks — investigation_progress += 0.820 each ─────
    s.advance_tick(FieldEffect.AMAGI_HIGH_GROUND)   # tick 0 → 1
    s.advance_tick(FieldEffect.AMAGI_HIGH_GROUND)   # tick 1 → 2
    s.advance_tick(FieldEffect.AMAGI_HIGH_GROUND)   # tick 2 → 3

    # ── キラール「天裁」— MOUNTAIN陣形 center_q=0.82 (S4 ゾーン → 全列射程) ───
    s.heaven_judgment(
        kiral_id="Player_Kiral",
        center_q=0.82,
        target_ids=[
            "Player_CameramanJr",
            "Player_N",
            "Player_Activist",
            "Player_HoneyBunny",
        ],
    )

    s.session_log.append(
        f"[init] investigation session ready — "
        f"progress={s.investigation_progress:.3f} "
        f"tasks={len(s.task_records)} evidence={len(s.evidence_records)} "
        f"ticks={len(s.tick_records)} judgments={len(s.heaven_judgments)}"
    )
    return s
