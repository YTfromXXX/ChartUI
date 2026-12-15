"""cure_oracle/identity_card_engine.py — Identity Card Engine.

cure-{era}-r27 — B地点第三十画面 (Phase AI)

PPC 身分証システム + 特殊能力エンジン:
  キラール  : 奪った身分証でプレイヤーを裁き、信者へノートを譲渡
  複製キラール: 会議中に捜査員/局長をキラ信者へ強制寝返り
  スーパーニンジャ: 接近して身分証を盗む
  N（ニア）: 「SPKの尾行」「ドル札かく乱」の2特殊能力
  スーパーメタル: 1試合1回だけ行動フェイズを強制終了し緊急会議を招集
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 27
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

NOTE_MAX_TRANSFERS: int   = 1    # ノートは1試合1回しか譲渡できない
SPK_SURVEILLANCE_RANGE: int = 3  # SPKの尾行: 半径3セル
DOLLAR_DISRUPTION_AMOUNT: int = 100  # ドル札かく乱: 基準100ドル単位
SUPER_METAL_USES: int     = 1    # スーパーメタル 緊急会議は1試合1回
TRIAL_VERDICT_THRESHOLD: float = 1.0  # キラール裁き: 有罪判定に必要な身分証スコア


# ── enums ─────────────────────────────────────────────────────────────────────

class CardType(str, Enum):
    IDENTITY    = "IDENTITY"    # 身分証
    NOTE        = "NOTE"        # キラールのノート
    TRANSCEIVER = "TRANSCEIVER" # トランシーバー
    COMMAND     = "COMMAND"     # コマンドカード


class SpecialAbility(str, Enum):
    SPK_SURVEILLANCE  = "SPK_SURVEILLANCE"   # N: SPKの尾行
    DOLLAR_DISRUPTION = "DOLLAR_DISRUPTION"  # N: ドル札かく乱
    EMERGENCY_MEETING = "EMERGENCY_MEETING"  # スーパーメタル: 緊急会議
    STEAL_IDENTITY    = "STEAL_IDENTITY"     # スーパーニンジャ: 身分証窃取
    TRIAL             = "TRIAL"              # キラール: 裁き
    CONVERT           = "CONVERT"            # 複製キラール: 寝返り


class ActionResult(str, Enum):
    SUCCESS     = "SUCCESS"
    FAILED      = "FAILED"
    BLOCKED     = "BLOCKED"
    INTERCEPTED = "INTERCEPTED"   # 身分証による防御 (r24連携)


class TrialVerdict(str, Enum):
    GUILTY     = "GUILTY"
    NOT_GUILTY = "NOT_GUILTY"
    DEFERRED   = "DEFERRED"


# ── IdentityCard ──────────────────────────────────────────────────────────────

@dataclass
class IdentityCard:
    card_id:     str
    holder_id:   str
    holder_role: str
    team:        str
    is_stolen:   bool = False
    stolen_by:   Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "card_id":     self.card_id,
            "holder_id":   self.holder_id,
            "holder_role": self.holder_role,
            "team":        self.team,
            "is_stolen":   self.is_stolen,
            "stolen_by":   self.stolen_by,
        }


# ── NoteTransfer ──────────────────────────────────────────────────────────────

@dataclass
class NoteTransfer:
    note_id:          str
    from_player:      str
    from_role:        str
    to_player:        str
    to_role:          str
    tick:             int
    is_kira_contract: bool = True   # 信者化を伴う譲渡

    def to_dict(self) -> dict:
        return {
            "note_id":          self.note_id,
            "from_player":      self.from_player,
            "from_role":        self.from_role,
            "to_player":        self.to_player,
            "to_role":          self.to_role,
            "tick":             self.tick,
            "is_kira_contract": self.is_kira_contract,
        }


# ── SurveillanceRecord (N: SPKの尾行) ────────────────────────────────────────

@dataclass
class SurveillanceRecord:
    tail_id:        str
    tracer_id:      str    # N（ニア）
    target_id:      str
    target_role:    str
    range_used:     int
    found_identity: bool   # 身分証の存在を確認
    result:         ActionResult
    tick:           int
    notes:          str = ""

    def to_dict(self) -> dict:
        return {
            "tail_id":        self.tail_id,
            "tracer_id":      self.tracer_id,
            "target_id":      self.target_id,
            "target_role":    self.target_role,
            "range_used":     self.range_used,
            "found_identity": self.found_identity,
            "result":         self.result.value,
            "tick":           self.tick,
            "notes":          self.notes,
        }


# ── DollarDisruption (N: ドル札かく乱) ───────────────────────────────────────

@dataclass
class DollarDisruption:
    disruption_id: str
    disruptor_id:  str    # N（ニア）
    target_id:     str
    target_role:   str
    amount:        int    # ドル額
    result:        ActionResult
    tick:          int
    notes:         str = ""

    def to_dict(self) -> dict:
        return {
            "disruption_id": self.disruption_id,
            "disruptor_id":  self.disruptor_id,
            "target_id":     self.target_id,
            "target_role":   self.target_role,
            "amount":        self.amount,
            "result":        self.result.value,
            "tick":          self.tick,
            "notes":         self.notes,
        }


# ── EmergencyMeeting (スーパーメタル) ─────────────────────────────────────────

@dataclass
class EmergencyMeeting:
    meeting_id:          str
    caller_id:           str    # スーパーメタル
    tick:                int
    action_phase_stopped: bool = True

    def to_dict(self) -> dict:
        return {
            "meeting_id":           self.meeting_id,
            "caller_id":            self.caller_id,
            "tick":                 self.tick,
            "action_phase_stopped": self.action_phase_stopped,
        }


# ── TrialRecord (キラール 裁き) ───────────────────────────────────────────────

@dataclass
class TrialRecord:
    trial_id:          str
    kiral_id:          str
    defendant_id:      str
    defendant_role:    str
    identity_card_used: bool
    verdict:           TrialVerdict
    tick:              int
    notes:             str = ""

    def to_dict(self) -> dict:
        return {
            "trial_id":           self.trial_id,
            "kiral_id":           self.kiral_id,
            "defendant_id":       self.defendant_id,
            "defendant_role":     self.defendant_role,
            "identity_card_used": self.identity_card_used,
            "verdict":            self.verdict.value,
            "tick":               self.tick,
            "notes":              self.notes,
        }


# ── ConvertRecord (複製キラール 寝返り) ───────────────────────────────────────

@dataclass
class ConvertRecord:
    convert_id:    str
    kiral_clone_id: str
    target_id:     str
    old_role:      str
    new_allegiance: str   # "KIRA_BELIEVER"
    tick:          int
    result:        ActionResult

    def to_dict(self) -> dict:
        return {
            "convert_id":      self.convert_id,
            "kiral_clone_id":  self.kiral_clone_id,
            "target_id":       self.target_id,
            "old_role":        self.old_role,
            "new_allegiance":  self.new_allegiance,
            "tick":            self.tick,
            "result":          self.result.value,
        }


# ── IdentityCardSession ───────────────────────────────────────────────────────

@dataclass
class IdentityCardSession:
    session_id:          str
    cards:               list[IdentityCard]      = field(default_factory=list)
    note_transfers:      list[NoteTransfer]      = field(default_factory=list)
    surveillance_records: list[SurveillanceRecord] = field(default_factory=list)
    disruptions:         list[DollarDisruption]  = field(default_factory=list)
    emergency_meetings:  list[EmergencyMeeting]  = field(default_factory=list)
    trial_records:       list[TrialRecord]       = field(default_factory=list)
    convert_records:     list[ConvertRecord]     = field(default_factory=list)
    super_metal_used:    bool                    = False
    note_transfer_count: int                     = 0
    tick:                int                     = 0
    session_log:         list[str]               = field(default_factory=list)

    def _make_id(self, prefix: str, *parts: str) -> str:
        return hashlib.sha256(
            f"{self.session_id}:{prefix}:{':'.join(parts)}:{self.tick}".encode()
        ).hexdigest()[:8]

    def issue_card(self, player_id: str, role: str, team: str) -> IdentityCard:
        card = IdentityCard(
            card_id=self._make_id("card", player_id),
            holder_id=player_id,
            holder_role=role,
            team=team,
        )
        self.cards.append(card)
        self.session_log.append(f"[card] issued to {player_id}/{role}")
        return card

    def has_identity_card(self, player_id: str) -> bool:
        return any(
            c.holder_id == player_id and not c.is_stolen for c in self.cards
        )

    def steal_card(self, thief_id: str, thief_role: str, target_id: str) -> ActionResult:
        card = next(
            (c for c in self.cards if c.holder_id == target_id and not c.is_stolen), None
        )
        if card is None:
            self.session_log.append(
                f"[steal] {thief_id} → {target_id}: no card to steal (FAILED)"
            )
            return ActionResult.FAILED
        card.is_stolen = True
        card.stolen_by = thief_id
        self.session_log.append(
            f"[steal] {thief_id}/{thief_role} stole card from {target_id}"
        )
        return ActionResult.SUCCESS

    def trial_by_kiral(
        self,
        kiral_id: str,
        defendant_id: str,
        defendant_role: str,
        verdict: TrialVerdict,
    ) -> TrialRecord:
        identity_card_used = any(
            c.is_stolen and c.holder_id == defendant_id and c.stolen_by == kiral_id
            for c in self.cards
        )
        rec = TrialRecord(
            trial_id=self._make_id("trial", kiral_id, defendant_id),
            kiral_id=kiral_id,
            defendant_id=defendant_id,
            defendant_role=defendant_role,
            identity_card_used=identity_card_used,
            verdict=verdict,
            tick=self.tick,
        )
        self.trial_records.append(rec)
        self.session_log.append(
            f"[trial] {kiral_id} → {defendant_id}/{defendant_role} "
            f"verdict={verdict.value} card_used={identity_card_used}"
        )
        return rec

    def transfer_note(
        self,
        from_player: str,
        from_role: str,
        to_player: str,
        to_role: str,
    ) -> NoteTransfer:
        if self.note_transfer_count >= NOTE_MAX_TRANSFERS:
            raise ValueError(
                f"NOTE_MAX_TRANSFERS ({NOTE_MAX_TRANSFERS}) already reached — "
                "ノートは1試合1回しか譲渡できない"
            )
        rec = NoteTransfer(
            note_id=self._make_id("note", from_player, to_player),
            from_player=from_player,
            from_role=from_role,
            to_player=to_player,
            to_role=to_role,
            tick=self.tick,
            is_kira_contract=True,
        )
        self.note_transfers.append(rec)
        self.note_transfer_count += 1
        self.session_log.append(
            f"[note] {from_player}/{from_role} → {to_player}/{to_role} "
            f"(kira_contract=True)"
        )
        return rec

    def spk_surveillance(
        self,
        tracer_id: str,
        target_id: str,
        target_role: str,
        range_used: int,
        found_identity: bool,
    ) -> SurveillanceRecord:
        result = (
            ActionResult.SUCCESS if range_used <= SPK_SURVEILLANCE_RANGE
            else ActionResult.FAILED
        )
        rec = SurveillanceRecord(
            tail_id=self._make_id("spk", tracer_id, target_id),
            tracer_id=tracer_id,
            target_id=target_id,
            target_role=target_role,
            range_used=range_used,
            found_identity=found_identity,
            result=result,
            tick=self.tick,
            notes="SPKの尾行" if result == ActionResult.SUCCESS else "射程外",
        )
        self.surveillance_records.append(rec)
        self.session_log.append(
            f"[spk] {tracer_id} → {target_id}/{target_role} "
            f"range={range_used} found={found_identity} result={result.value}"
        )
        return rec

    def dollar_disruption(
        self,
        disruptor_id: str,
        target_id: str,
        target_role: str,
        amount: int,
        result: ActionResult,
    ) -> DollarDisruption:
        rec = DollarDisruption(
            disruption_id=self._make_id("dollar", disruptor_id, target_id),
            disruptor_id=disruptor_id,
            target_id=target_id,
            target_role=target_role,
            amount=amount,
            result=result,
            tick=self.tick,
            notes="ドル札かく乱",
        )
        self.disruptions.append(rec)
        self.session_log.append(
            f"[dollar] {disruptor_id} → {target_id}/{target_role} "
            f"amount={amount} result={result.value}"
        )
        return rec

    def emergency_meeting(self, caller_id: str) -> EmergencyMeeting:
        if self.super_metal_used:
            raise ValueError(
                "スーパーメタル 緊急会議は1試合1回 — SUPER_METAL_USES already spent"
            )
        self.super_metal_used = True
        rec = EmergencyMeeting(
            meeting_id=self._make_id("emg", caller_id),
            caller_id=caller_id,
            tick=self.tick,
            action_phase_stopped=True,
        )
        self.emergency_meetings.append(rec)
        self.session_log.append(
            f"[emergency] {caller_id}: 緊急会議招集 — 行動フェイズ強制終了"
        )
        return rec

    def convert_player(
        self,
        kiral_clone_id: str,
        target_id: str,
        old_role: str,
        result: ActionResult,
    ) -> ConvertRecord:
        rec = ConvertRecord(
            convert_id=self._make_id("conv", kiral_clone_id, target_id),
            kiral_clone_id=kiral_clone_id,
            target_id=target_id,
            old_role=old_role,
            new_allegiance="KIRA_BELIEVER",
            tick=self.tick,
            result=result,
        )
        self.convert_records.append(rec)
        self.session_log.append(
            f"[convert] {kiral_clone_id} → {target_id}/{old_role} "
            f"→ KIRA_BELIEVER result={result.value}"
        )
        return rec

    def get_session_summary(self) -> dict:
        stolen = sum(1 for c in self.cards if c.is_stolen)
        guilty = sum(1 for t in self.trial_records if t.verdict == TrialVerdict.GUILTY)
        converts_ok = sum(
            1 for c in self.convert_records if c.result == ActionResult.SUCCESS
        )
        return {
            "total_cards":          len(self.cards),
            "stolen_cards":         stolen,
            "note_transfers":       self.note_transfer_count,
            "note_max_transfers":   NOTE_MAX_TRANSFERS,
            "trials":               len(self.trial_records),
            "guilty_verdicts":      guilty,
            "conversions":          len(self.convert_records),
            "successful_converts":  converts_ok,
            "surveillance_records": len(self.surveillance_records),
            "dollar_disruptions":   len(self.disruptions),
            "emergency_meetings":   len(self.emergency_meetings),
            "super_metal_used":     self.super_metal_used,
            "spk_range":            SPK_SURVEILLANCE_RANGE,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":           SPEC_REV,
            "rev":                CURRENT_REV,
            "session_id":         self.session_id,
            "tick":               self.tick,
            "session_summary":    self.get_session_summary(),
            "cards":              [c.to_dict() for c in self.cards],
            "note_transfers":     [n.to_dict() for n in self.note_transfers],
            "surveillance_records": [s.to_dict() for s in self.surveillance_records],
            "disruptions":        [d.to_dict() for d in self.disruptions],
            "emergency_meetings": [e.to_dict() for e in self.emergency_meetings],
            "trial_records":      [t.to_dict() for t in self.trial_records],
            "convert_records":    [c.to_dict() for c in self.convert_records],
            "session_log":        self.session_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_identity_card_session(
    session_id: str = "id-card-default",
) -> IdentityCardSession:
    s = IdentityCardSession(session_id=session_id)

    # ── 身分証を全プレイヤーに発行 ────────────────────────────────────────────
    s.tick = 0
    s.issue_card("Player_CameramanJr", "CAMERAMAN_JR", "BABYFACE")
    s.issue_card("Player_N",           "N",            "BABYFACE")
    s.issue_card("Player_Activist",    "ACTIVIST",     "BABYFACE")
    s.issue_card("Player_HoneyBunny",  "HONEY_BUNNY",  "BABYFACE")
    s.issue_card("Player_Kiral",       "KIRAL",        "NIGHT_SAFARI")
    s.issue_card("Player_KiralClone",  "KIRAL_CLONE",  "NIGHT_SAFARI")
    s.issue_card("Player_SuperNinja",  "SUPER_NINJA",  "NIGHT_SAFARI")

    # ── スーパーニンジャ: 身分証窃取 ─────────────────────────────────────────
    s.tick = 1
    s.steal_card("Player_SuperNinja", "SUPER_NINJA", "Player_CameramanJr")

    # ── キラール: 奪った身分証でカメラマンJr.を裁く ──────────────────────────
    s.tick = 2
    # キラールが身分証を使って裁き (NOTE: stolen by SuperNinja, Kiral gets info via transceiver)
    s.trial_by_kiral(
        kiral_id="Player_Kiral",
        defendant_id="Player_CameramanJr",
        defendant_role="CAMERAMAN_JR",
        verdict=TrialVerdict.GUILTY,
    )

    # ── キラール → 複製キラール: ノート譲渡（信者化） ────────────────────────
    s.tick = 3
    s.transfer_note(
        from_player="Player_Kiral",
        from_role="KIRAL",
        to_player="Player_KiralClone",
        to_role="KIRAL_CLONE",
    )

    # ── 複製キラール: 会議中に捜査員を寝返り ─────────────────────────────────
    s.tick = 4
    s.convert_player(
        kiral_clone_id="Player_KiralClone",
        target_id="Player_Activist",
        old_role="ACTIVIST",
        result=ActionResult.SUCCESS,
    )

    # ── N（ニア）: SPKの尾行 ──────────────────────────────────────────────────
    s.tick = 5
    s.spk_surveillance(
        tracer_id="Player_N",
        target_id="Player_Kiral",
        target_role="KIRAL",
        range_used=2,
        found_identity=True,
    )

    # ── N（ニア）: ドル札かく乱 ───────────────────────────────────────────────
    s.tick = 6
    s.dollar_disruption(
        disruptor_id="Player_N",
        target_id="Player_KiralClone",
        target_role="KIRAL_CLONE",
        amount=DOLLAR_DISRUPTION_AMOUNT,
        result=ActionResult.SUCCESS,
    )

    # ── スーパーメタル: 緊急会議（1試合1回）─────────────────────────────────
    s.tick = 7
    # スーパーメタルの身分証を発行してから招集
    s.issue_card("Player_SuperMetal", "SUPER_METAL", "BABYFACE")
    s.emergency_meeting(caller_id="Player_SuperMetal")

    s.session_log.append(
        f"[init] identity card session ready — "
        f"cards={len(s.cards)} stolen={sum(1 for c in s.cards if c.is_stolen)} "
        f"trials={len(s.trial_records)} converts={len(s.convert_records)} "
        f"surveillance={len(s.surveillance_records)} "
        f"disruptions={len(s.disruptions)} "
        f"emergency_meetings={len(s.emergency_meetings)}"
    )
    return s
