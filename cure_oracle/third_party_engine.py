"""cure_oracle/third_party_engine.py — Third Party Intrusion Engine (メロ & ラブ).

cure-{era}-r24 — B地点第二十七画面 (Phase AF)

第三陣営：第四陣営 — メロ ＆ ラブ
  初回コマンドにて MELLO または LOVE を契約
  両陣営どちらにも属さず、銃による襲撃や会議の誘導で独自の勝利を狙う
  Famidanceスタイル: breakdance（奇策・乱入）
  FIKU KNOT → 陣営交差点（第三陣営侵入路）
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 24
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

GUN_RANGE_MAX: int = 5          # 銃の最大射程 (cells on 21×21 grid)
THIRD_PARTY_SIZE: int = 2       # メロ & ラブ
KNOT_INTRUSION_TICKS: int = 3   # KNOT形成に必要なtick数
DISRUPTION_COST: int = 1        # 会議誘導に必要なコスト

# ── enums ─────────────────────────────────────────────────────────────────────

class MelloLoveContract(str, Enum):
    MELLO = "MELLO"   # 銃撃特化 — gun assault specialist
    LOVE  = "LOVE"    # 会議誘導特化 — meeting disruption specialist


class AssaultResult(str, Enum):
    HIT          = "HIT"
    MISS         = "MISS"
    INTERCEPTED  = "INTERCEPTED"   # 身分証を持つプレイヤーが防御


class MeetingRedirectOutcome(str, Enum):
    REDIRECTED    = "REDIRECTED"    # 会議の議題を第三陣営有利に誘導
    DISMISSED     = "DISMISSED"     # 会議を強制終了
    NO_EFFECT     = "NO_EFFECT"     # 誘導失敗


class ThirdPartyPhase(str, Enum):
    DORMANT    = "DORMANT"      # 未契約 / 待機
    STALKING   = "STALKING"     # 追跡フェイズ
    INTRUSION  = "INTRUSION"    # 乱入フェイズ (KNOT確立後)
    VICTORY    = "VICTORY"      # 独自勝利達成
    ELIMINATED = "ELIMINATED"   # 敗北


class VictoryCondition(str, Enum):
    NONE                    = "NONE"
    BOTH_FACTIONS_WEAKENED  = "BOTH_FACTIONS_WEAKENED"   # 両陣営を弱体化
    MEETING_CHAOS           = "MEETING_CHAOS"             # 会議を3回以上誘導
    INDEPENDENT_WIN         = "INDEPENDENT_WIN"           # 独自勝利条件達成


# ── GunAssaultRecord ──────────────────────────────────────────────────────────

@dataclass
class GunAssaultRecord:
    assault_id:  str
    attacker_id: str
    attacker_role: str             # "MELLO" or "LOVE"
    target_id:   str
    target_role: str
    target_team: str               # BABYFACE / NIGHT_SAFARI / THIRD_PARTY
    range_used:  int               # grid distance
    result:      AssaultResult
    tick:        int
    notes:       str = ""

    def is_effective(self) -> bool:
        return self.result == AssaultResult.HIT

    def to_dict(self) -> dict:
        return {
            "assault_id":    self.assault_id,
            "attacker_id":   self.attacker_id,
            "attacker_role": self.attacker_role,
            "target_id":     self.target_id,
            "target_role":   self.target_role,
            "target_team":   self.target_team,
            "range_used":    self.range_used,
            "result":        self.result.value,
            "is_effective":  self.is_effective(),
            "tick":          self.tick,
            "notes":         self.notes,
        }


# ── MeetingRedirectRecord ─────────────────────────────────────────────────────

@dataclass
class MeetingRedirectRecord:
    redirect_id:        str
    disruptor_id:       str
    disruptor_role:     str    # "MELLO" or "LOVE"
    original_meeting_id: str
    outcome:            MeetingRedirectOutcome
    tick:               int
    notes:              str = ""

    def to_dict(self) -> dict:
        return {
            "redirect_id":        self.redirect_id,
            "disruptor_id":       self.disruptor_id,
            "disruptor_role":     self.disruptor_role,
            "original_meeting_id": self.original_meeting_id,
            "outcome":            self.outcome.value,
            "tick":               self.tick,
            "notes":              self.notes,
        }


# ── KnotRecord ────────────────────────────────────────────────────────────────

@dataclass
class KnotRecord:
    knot_id:     str
    tick_start:  int
    tick_end:    int            # tick_start + KNOT_INTRUSION_TICKS
    col:         int            # 陣営交差点座標 (21×21 grid)
    row:         int
    is_active:   bool = False   # True once tick_end reached

    def to_dict(self) -> dict:
        return {
            "knot_id":    self.knot_id,
            "tick_start": self.tick_start,
            "tick_end":   self.tick_end,
            "col":        self.col,
            "row":        self.row,
            "is_active":  self.is_active,
        }


# ── ThirdPartyMember ──────────────────────────────────────────────────────────

@dataclass
class ThirdPartyMember:
    member_id: str
    role:      str    # "MELLO" or "LOVE"
    col:       int = 10
    row:       int = 10
    active:    bool = False

    def to_dict(self) -> dict:
        return {
            "member_id": self.member_id,
            "role":      self.role,
            "col":       self.col,
            "row":       self.row,
            "active":    self.active,
        }


# ── ThirdPartySession ─────────────────────────────────────────────────────────

@dataclass
class ThirdPartySession:
    session_id:        str
    contract:          Optional[MelloLoveContract]  = None
    members:           list[ThirdPartyMember]       = field(default_factory=list)
    phase:             ThirdPartyPhase              = ThirdPartyPhase.DORMANT
    assaults:          list[GunAssaultRecord]       = field(default_factory=list)
    redirects:         list[MeetingRedirectRecord]  = field(default_factory=list)
    knots:             list[KnotRecord]              = field(default_factory=list)
    victory_condition: VictoryCondition             = VictoryCondition.NONE
    tick:              int                          = 0
    session_log:       list[str]                    = field(default_factory=list)

    def initialize_contract(self, contract: MelloLoveContract) -> None:
        self.contract = contract
        mello = ThirdPartyMember(member_id="Player_Mello", role="MELLO", col=10, row=10)
        love  = ThirdPartyMember(member_id="Player_Love",  role="LOVE",  col=11, row=10)
        self.members = [mello, love]
        self.session_log.append(
            f"[contract] {contract.value} contracted @tick{self.tick}"
        )

    def activate(self) -> None:
        if self.contract is None:
            raise ValueError("Contract not initialized — call initialize_contract() first")
        for m in self.members:
            m.active = True
        self.phase = ThirdPartyPhase.STALKING
        self.session_log.append(f"[activate] STALKING phase @tick{self.tick}")

    def fire_assault(
        self,
        attacker_id: str,
        target_id: str,
        target_role: str,
        target_team: str,
        range_used: int,
        result: AssaultResult,
        notes: str = "",
    ) -> GunAssaultRecord:
        if range_used > GUN_RANGE_MAX:
            raise ValueError(f"range_used {range_used} exceeds GUN_RANGE_MAX {GUN_RANGE_MAX}")
        attacker = next((m for m in self.members if m.member_id == attacker_id), None)
        attacker_role = attacker.role if attacker else "UNKNOWN"
        aid = hashlib.sha256(
            f"{self.session_id}:{attacker_id}:{target_id}:{self.tick}".encode()
        ).hexdigest()[:8]
        rec = GunAssaultRecord(
            assault_id=aid,
            attacker_id=attacker_id,
            attacker_role=attacker_role,
            target_id=target_id,
            target_role=target_role,
            target_team=target_team,
            range_used=range_used,
            result=result,
            tick=self.tick,
            notes=notes,
        )
        self.assaults.append(rec)
        self.session_log.append(
            f"[assault] {attacker_id} → {target_id}/{target_team} "
            f"range={range_used} result={result.value}"
        )
        return rec

    def redirect_meeting(
        self,
        disruptor_id: str,
        meeting_id: str,
        outcome: MeetingRedirectOutcome,
        notes: str = "",
    ) -> MeetingRedirectRecord:
        disruptor = next((m for m in self.members if m.member_id == disruptor_id), None)
        disruptor_role = disruptor.role if disruptor else "UNKNOWN"
        rid = hashlib.sha256(
            f"{self.session_id}:{disruptor_id}:{meeting_id}:{self.tick}".encode()
        ).hexdigest()[:8]
        rec = MeetingRedirectRecord(
            redirect_id=rid,
            disruptor_id=disruptor_id,
            disruptor_role=disruptor_role,
            original_meeting_id=meeting_id,
            outcome=outcome,
            tick=self.tick,
            notes=notes,
        )
        self.redirects.append(rec)
        self.session_log.append(
            f"[redirect] {disruptor_id} → meeting {meeting_id} outcome={outcome.value}"
        )
        return rec

    def establish_knot(self, col: int = 10, row: int = 10) -> KnotRecord:
        kid = hashlib.sha256(
            f"{self.session_id}:knot:{self.tick}".encode()
        ).hexdigest()[:8]
        knot = KnotRecord(
            knot_id=kid,
            tick_start=self.tick,
            tick_end=self.tick + KNOT_INTRUSION_TICKS,
            col=col,
            row=row,
            is_active=False,
        )
        self.knots.append(knot)
        self.session_log.append(
            f"[knot] 陣営交差点 established ({col},{row}) "
            f"active_at_tick={knot.tick_end}"
        )
        return knot

    def advance_ticks(self, ticks: int = 1) -> None:
        self.tick += ticks
        # activate pending knots
        for knot in self.knots:
            if not knot.is_active and self.tick >= knot.tick_end:
                knot.is_active = True
                self.phase = ThirdPartyPhase.INTRUSION
                self.session_log.append(
                    f"[knot] ACTIVE @tick{self.tick} — INTRUSION phase"
                )

    def check_victory(self) -> VictoryCondition:
        # MEETING_CHAOS: 3+ successful redirects
        successful_redirects = sum(
            1 for r in self.redirects
            if r.outcome in (MeetingRedirectOutcome.REDIRECTED, MeetingRedirectOutcome.DISMISSED)
        )
        if successful_redirects >= 3:
            self.victory_condition = VictoryCondition.MEETING_CHAOS
            self.phase = ThirdPartyPhase.VICTORY
            self.session_log.append(
                f"[victory] MEETING_CHAOS ({successful_redirects} redirects)"
            )
            return self.victory_condition

        # BOTH_FACTIONS_WEAKENED: hits on both BABYFACE and NIGHT_SAFARI
        hit_teams = {
            r.target_team for r in self.assaults if r.result == AssaultResult.HIT
        }
        if "BABYFACE" in hit_teams and "NIGHT_SAFARI" in hit_teams:
            self.victory_condition = VictoryCondition.BOTH_FACTIONS_WEAKENED
            self.phase = ThirdPartyPhase.VICTORY
            self.session_log.append("[victory] BOTH_FACTIONS_WEAKENED")
            return self.victory_condition

        return VictoryCondition.NONE

    def get_session_summary(self) -> dict:
        hits = sum(1 for a in self.assaults if a.result == AssaultResult.HIT)
        successful_redirects = sum(
            1 for r in self.redirects
            if r.outcome in (MeetingRedirectOutcome.REDIRECTED, MeetingRedirectOutcome.DISMISSED)
        )
        active_knots = sum(1 for k in self.knots if k.is_active)
        return {
            "contract":            self.contract.value if self.contract else None,
            "phase":               self.phase.value,
            "member_count":        len(self.members),
            "assault_count":       len(self.assaults),
            "assault_hits":        hits,
            "redirect_count":      len(self.redirects),
            "successful_redirects": successful_redirects,
            "active_knots":        active_knots,
            "total_knots":         len(self.knots),
            "victory_condition":   self.victory_condition.value,
            "gun_range_max":       GUN_RANGE_MAX,
            "knot_intrusion_ticks": KNOT_INTRUSION_TICKS,
            "famidance_style":     "breakdance",
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":       SPEC_REV,
            "rev":            CURRENT_REV,
            "session_id":     self.session_id,
            "tick":           self.tick,
            "session_summary": self.get_session_summary(),
            "members":        [m.to_dict() for m in self.members],
            "assaults":       [a.to_dict() for a in self.assaults],
            "redirects":      [r.to_dict() for r in self.redirects],
            "knots":          [k.to_dict() for k in self.knots],
            "session_log":    self.session_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_third_party_session(
    session_id: str = "third-party-default",
) -> ThirdPartySession:
    s = ThirdPartySession(session_id=session_id)

    # ── 初回コマンド: MELLO 契約 ───────────────────────────────────────────
    s.tick = 0
    s.initialize_contract(MelloLoveContract.MELLO)
    s.tick = 1
    s.activate()

    # ── STALKING phase: 銃による襲撃 ──────────────────────────────────────
    s.tick = 2
    # Assault 1: Mello hits Night Safari target (range 3)
    s.fire_assault(
        attacker_id="Player_Mello",
        target_id="Player_Kiral",
        target_role="KIRAL",
        target_team="NIGHT_SAFARI",
        range_used=3,
        result=AssaultResult.HIT,
        notes="キラール 銃撃命中",
    )

    s.tick = 3
    # Assault 2: Love targets Babyface but intercepted (target has identity card)
    s.fire_assault(
        attacker_id="Player_Love",
        target_id="Player_CameramanJr",
        target_role="L",
        target_team="BABYFACE",
        range_used=2,
        result=AssaultResult.INTERCEPTED,
        notes="身分証により阻止",
    )

    s.tick = 4
    # Assault 3: Mello hits Babyface target → both factions now weakened
    s.fire_assault(
        attacker_id="Player_Mello",
        target_id="Player_HoneyBunny",
        target_role="HONEY_BUNNY",
        target_team="BABYFACE",
        range_used=4,
        result=AssaultResult.HIT,
        notes="ハニーバニー 銃撃命中",
    )

    # ── 会議の誘導 ──────────────────────────────────────────────────────────
    s.tick = 5
    s.redirect_meeting(
        disruptor_id="Player_Love",
        meeting_id="meeting-001",
        outcome=MeetingRedirectOutcome.REDIRECTED,
        notes="Love: 会議の議題を第三陣営有利に誘導",
    )

    # ── KNOT形成: 陣営交差点 ──────────────────────────────────────────────
    # center of 21×21 grid: (10, 10)
    s.tick = 5
    s.establish_knot(col=10, row=10)

    # advance ticks to activate KNOT (KNOT_INTRUSION_TICKS = 3)
    s.advance_ticks(ticks=KNOT_INTRUSION_TICKS)   # tick → 8

    # ── 勝利条件チェック ───────────────────────────────────────────────────
    s.check_victory()

    s.session_log.append(
        f"[init] third party session ready — "
        f"phase={s.phase.value} victory={s.victory_condition.value} "
        f"assaults={len(s.assaults)} redirects={len(s.redirects)} "
        f"knots_active={sum(1 for k in s.knots if k.is_active)}"
    )
    return s
