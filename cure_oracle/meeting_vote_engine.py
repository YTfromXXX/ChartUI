"""cure_oracle/meeting_vote_engine.py — Meeting Vote Engine.

cure-{era}-r34 — B地点第三十七画面 (Phase AP)
緊急会議/投票システム.

スーパーメタル 1試合1回 緊急会議招集 → 複製キラール 会議中強制転向 →
メロ＆ラブ KNOT乱入 → 多数決 追放/無罪 判定.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 34
SPEC_REV: str = "cure-{era}-r34"

MEETING_QUORUM: float = 0.5         # 過半数ライン: GUILTY > 50% で追放
MAX_MEETING_ROUNDS: int = 3         # 会議最大ラウンド数
MELLO_GUN_DAMAGE: int = 1           # メロの銃攻撃ダメージ（プレイヤー行動不能ターン数）
LOVE_PERSUASION_RANGE: int = 2      # ラブの誘導射程（隣接2マス）


# ── enums ─────────────────────────────────────────────────────────────────────

class MeetingType(str, Enum):
    EMERGENCY = "EMERGENCY"             # スーパーメタル招集（1試合1回）
    REGULAR = "REGULAR"                 # 通常会議
    FORCED_BY_THIRD_PARTY = "FORCED_BY_THIRD_PARTY"  # メロ＆ラブによる誘導会議


class VoteChoice(str, Enum):
    GUILTY = "GUILTY"
    NOT_GUILTY = "NOT_GUILTY"
    ABSTAIN = "ABSTAIN"


class MeetingOutcome(str, Enum):
    EXPELLED = "EXPELLED"       # 過半数 GUILTY → 追放
    ACQUITTED = "ACQUITTED"     # GUILTY 過半数未満 → 無罪
    DISRUPTED = "DISRUPTED"     # 第三陣営の乱入で会議無効
    DRAW = "DRAW"               # 同数（引き分け）


class ThirdPartyAction(str, Enum):
    GUN_ATTACK = "GUN_ATTACK"           # メロ: 銃による襲撃
    MEETING_GUIDE = "MEETING_GUIDE"     # ラブ: 会議の誘導
    KNOT_INTRUSION = "KNOT_INTRUSION"   # メロ＆ラブ共同: KNOT陣形乱入


class ConvertedRole(str, Enum):
    KIRA_BELIEVER = "KIRA_BELIEVER"
    DOUBLE_AGENT = "DOUBLE_AGENT"


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class MeetingRecord:
    meeting_id: str
    meeting_type: MeetingType
    caller_id: str
    caller_role: str
    agenda: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "meeting_id": self.meeting_id,
            "meeting_type": self.meeting_type.value,
            "caller_id": self.caller_id,
            "caller_role": self.caller_role,
            "agenda": self.agenda,
            "tick": self.tick,
        }


@dataclass
class VoteRecord:
    vote_id: str
    meeting_id: str
    voter_id: str
    voter_role: str
    choice: VoteChoice
    tick: int

    def to_dict(self) -> dict:
        return {
            "vote_id": self.vote_id,
            "meeting_id": self.meeting_id,
            "voter_id": self.voter_id,
            "voter_role": self.voter_role,
            "choice": self.choice.value,
            "tick": self.tick,
        }


@dataclass
class ConversionDuringMeeting:
    conversion_id: str
    meeting_id: str
    actor_id: str
    actor_role: str
    target_id: str
    target_role_before: str
    converted_to: ConvertedRole
    tick: int

    def to_dict(self) -> dict:
        return {
            "conversion_id": self.conversion_id,
            "meeting_id": self.meeting_id,
            "actor_id": self.actor_id,
            "actor_role": self.actor_role,
            "target_id": self.target_id,
            "target_role_before": self.target_role_before,
            "converted_to": self.converted_to.value,
            "tick": self.tick,
        }


@dataclass
class ThirdPartyIntervention:
    intervention_id: str
    meeting_id: str
    actor_id: str
    actor_role: str
    action_type: ThirdPartyAction
    succeeded: bool
    tick: int

    def to_dict(self) -> dict:
        return {
            "intervention_id": self.intervention_id,
            "meeting_id": self.meeting_id,
            "actor_id": self.actor_id,
            "actor_role": self.actor_role,
            "action_type": self.action_type.value,
            "succeeded": self.succeeded,
            "tick": self.tick,
        }


@dataclass
class MeetingResult:
    result_id: str
    meeting_id: str
    outcome: MeetingOutcome
    expelled_player_id: Optional[str]
    guilty_votes: int
    not_guilty_votes: int
    abstain_votes: int
    total_votes: int
    quorum_required: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "meeting_id": self.meeting_id,
            "outcome": self.outcome.value,
            "expelled_player_id": self.expelled_player_id,
            "guilty_votes": self.guilty_votes,
            "not_guilty_votes": self.not_guilty_votes,
            "abstain_votes": self.abstain_votes,
            "total_votes": self.total_votes,
            "quorum_required": self.quorum_required,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class MeetingVoteSession:
    """緊急会議/投票セッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.meetings: list[MeetingRecord] = []
        self.votes: list[VoteRecord] = []
        self.conversions: list[ConversionDuringMeeting] = []
        self.interventions: list[ThirdPartyIntervention] = []
        self.results: list[MeetingResult] = []
        self._log: list[str] = []
        self._meeting_map: dict[str, MeetingRecord] = {}

    def call_meeting(
        self,
        caller_id: str,
        caller_role: str,
        meeting_type: MeetingType,
        agenda: str,
    ) -> MeetingRecord:
        """会議を招集する."""
        m = MeetingRecord(
            meeting_id=str(uuid.uuid4()),
            meeting_type=meeting_type,
            caller_id=caller_id,
            caller_role=caller_role,
            agenda=agenda,
            tick=self.tick,
        )
        self.meetings.append(m)
        self._meeting_map[m.meeting_id] = m
        self._log.append(
            f"[tick={self.tick}] MEETING {meeting_type.value} caller={caller_role} "
            f"agenda={agenda[:30]}…"
        )
        self.tick += 1
        return m

    def cast_vote(
        self,
        meeting_id: str,
        voter_id: str,
        voter_role: str,
        choice: VoteChoice,
    ) -> VoteRecord:
        """投票を行う."""
        v = VoteRecord(
            vote_id=str(uuid.uuid4()),
            meeting_id=meeting_id,
            voter_id=voter_id,
            voter_role=voter_role,
            choice=choice,
            tick=self.tick,
        )
        self.votes.append(v)
        self._log.append(
            f"[tick={self.tick}] VOTE {voter_role} → {choice.value}"
        )
        self.tick += 1
        return v

    def convert_during_meeting(
        self,
        meeting_id: str,
        actor_id: str,
        actor_role: str,
        target_id: str,
        target_role_before: str,
        converted_to: ConvertedRole,
    ) -> ConversionDuringMeeting:
        """複製キラールによる会議中強制転向."""
        c = ConversionDuringMeeting(
            conversion_id=str(uuid.uuid4()),
            meeting_id=meeting_id,
            actor_id=actor_id,
            actor_role=actor_role,
            target_id=target_id,
            target_role_before=target_role_before,
            converted_to=converted_to,
            tick=self.tick,
        )
        self.conversions.append(c)
        self._log.append(
            f"[tick={self.tick}] CONVERT {actor_role}→{target_role_before} "
            f"result={converted_to.value}"
        )
        self.tick += 1
        return c

    def third_party_intervene(
        self,
        meeting_id: str,
        actor_id: str,
        actor_role: str,
        action_type: ThirdPartyAction,
        succeeded: bool,
    ) -> ThirdPartyIntervention:
        """メロ＆ラブによる第三陣営介入."""
        iv = ThirdPartyIntervention(
            intervention_id=str(uuid.uuid4()),
            meeting_id=meeting_id,
            actor_id=actor_id,
            actor_role=actor_role,
            action_type=action_type,
            succeeded=succeeded,
            tick=self.tick,
        )
        self.interventions.append(iv)
        self._log.append(
            f"[tick={self.tick}] THIRD_PARTY {actor_role} {action_type.value} "
            f"{'SUCCESS' if succeeded else 'FAILED'}"
        )
        self.tick += 1
        return iv

    def resolve_meeting(
        self,
        meeting_id: str,
        expelled_player_id: Optional[str] = None,
    ) -> MeetingResult:
        """会議を解決: 投票集計→結果判定."""
        meeting_votes = [v for v in self.votes if v.meeting_id == meeting_id]
        guilty = sum(1 for v in meeting_votes if v.choice == VoteChoice.GUILTY)
        not_guilty = sum(1 for v in meeting_votes if v.choice == VoteChoice.NOT_GUILTY)
        abstain = sum(1 for v in meeting_votes if v.choice == VoteChoice.ABSTAIN)
        total = len(meeting_votes)
        quorum_required = int(total * MEETING_QUORUM) + (0 if total * MEETING_QUORUM == int(total * MEETING_QUORUM) else 0)
        quorum_required = max(1, round(total * MEETING_QUORUM + 0.0001))

        # 第三陣営介入で会議無効化に成功していたら DISRUPTED
        disrupted = any(
            iv.meeting_id == meeting_id and iv.succeeded
            for iv in self.interventions
        )

        if disrupted:
            outcome = MeetingOutcome.DISRUPTED
            expelled_player_id = None
        elif guilty > total * MEETING_QUORUM:
            outcome = MeetingOutcome.EXPELLED
        elif guilty == not_guilty:
            outcome = MeetingOutcome.DRAW
            expelled_player_id = None
        else:
            outcome = MeetingOutcome.ACQUITTED
            expelled_player_id = None

        res = MeetingResult(
            result_id=str(uuid.uuid4()),
            meeting_id=meeting_id,
            outcome=outcome,
            expelled_player_id=expelled_player_id,
            guilty_votes=guilty,
            not_guilty_votes=not_guilty,
            abstain_votes=abstain,
            total_votes=total,
            quorum_required=quorum_required,
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESOLVE {outcome.value} "
            f"G={guilty}/NG={not_guilty}/A={abstain} quorum={quorum_required}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        expulsions = [r for r in self.results if r.outcome == MeetingOutcome.EXPELLED]
        disruptions = [r for r in self.results if r.outcome == MeetingOutcome.DISRUPTED]
        successful_interventions = [iv for iv in self.interventions if iv.succeeded]
        return {
            "total_meetings": len(self.meetings),
            "total_votes": len(self.votes),
            "expulsions": len(expulsions),
            "acquittals": len([r for r in self.results if r.outcome == MeetingOutcome.ACQUITTED]),
            "disruptions": len(disruptions),
            "conversions_during_meeting": len(self.conversions),
            "third_party_interventions": len(self.interventions),
            "successful_interventions": len(successful_interventions),
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "meetings": [m.to_dict() for m in self.meetings],
            "votes": [v.to_dict() for v in self.votes],
            "conversions": [c.to_dict() for c in self.conversions],
            "interventions": [iv.to_dict() for iv in self.interventions],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_meeting_vote_session(
    session_id: str = "meeting-default",
) -> MeetingVoteSession:
    """
    Default 緊急会議/投票セッション.

    tick=0: SuperMetal が EMERGENCY 緊急会議を招集（キラール特定 緊急審議）
    tick=1: KiralClone が Activist を KIRA_BELIEVER に強制転向（会議中）
    tick=2: Vote CameramanJr → GUILTY
    tick=3: Vote N → GUILTY
    tick=4: Vote HoneyBunny → GUILTY
    tick=5: Vote Activist → NOT_GUILTY（転向後）
    tick=6: Vote SuperMetal → GUILTY
    tick=7: Vote SuperNinja → ABSTAIN
    tick=8: Mello KNOT_INTRUSION 乱入試み → FAILED（投票ロック済み）
    tick=9: resolve → EXPELLED (4 GUILTY > 50% of 6 = 3 required)
    Summary: meetings=1, votes=6, expulsions=1, conversions=1, interventions=1
    """
    s = MeetingVoteSession(session_id=session_id)

    # tick=0: 緊急会議招集
    m = s.call_meeting(
        "Player_SuperMetal", "SUPER_METAL",
        MeetingType.EMERGENCY,
        "キラール特定 緊急審議 — 身分証窃取犯を追放せよ",
    )
    mid = m.meeting_id

    # tick=1: 複製キラール が Activist を転向（会議の混乱を狙う）
    s.convert_during_meeting(
        mid,
        "Player_KiralClone", "KIRAL_CLONE",
        "Player_Activist", "ACTIVIST",
        ConvertedRole.KIRA_BELIEVER,
    )

    # tick=2〜7: 投票
    s.cast_vote(mid, "Player_CameramanJr", "CAMERAMAN_JR", VoteChoice.GUILTY)
    s.cast_vote(mid, "Player_N", "N", VoteChoice.GUILTY)
    s.cast_vote(mid, "Player_HoneyBunny", "HONEY_BUNNY", VoteChoice.GUILTY)
    s.cast_vote(mid, "Player_Activist", "ACTIVIST", VoteChoice.NOT_GUILTY)   # 転向後
    s.cast_vote(mid, "Player_SuperMetal", "SUPER_METAL", VoteChoice.GUILTY)
    s.cast_vote(mid, "Player_SuperNinja", "SUPER_NINJA", VoteChoice.ABSTAIN)

    # tick=8: メロ＆ラブ KNOT乱入試み → 失敗（投票ロック済み）
    s.third_party_intervene(
        mid,
        "Player_Mello", "MELLO",
        ThirdPartyAction.KNOT_INTRUSION,
        succeeded=False,
    )

    # tick=9: 解決 → 4 GUILTY > 3 (50% of 6) → EXPELLED
    s.resolve_meeting(mid, expelled_player_id="Player_KiralClone")

    return s
