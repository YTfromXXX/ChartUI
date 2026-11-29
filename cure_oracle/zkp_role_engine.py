"""cure_oracle/zkp_role_engine.py — ZKP Role Concealment Engine.

cure-{era}-r31 — B地点第三十四画面 (Phase AM)
Amagi Principle: ZKPロール隠蔽の哲学的背景.
「日常とは異なる視点から物事を見る」→ Zero-Knowledge Proof によるロール秘匿証明.
AMAGI_ZKP_SEED=1968 (天城設立年) をエントロピー源として使用.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 31
SPEC_REV: str = "cure-{era}-r31"

ZKP_COMMITMENT_BITS: int = 256
AMAGI_ZKP_SEED: int = 1968          # 天城ホームステッド設立年 — エントロピー源
MAX_PROOF_ROUNDS: int = 3
REVEAL_THRESHOLD: float = 0.9       # confidence ≥ 0.9 → VALID
INCONCLUSIVE_THRESHOLD: float = 0.5 # confidence < 0.5 → INVALID


# ── enums ─────────────────────────────────────────────────────────────────────

class ProofType(str, Enum):
    IDENTITY_PROOF = "IDENTITY_PROOF"   # 自分の役職を証明（非キラール）
    ROLE_DENIAL = "ROLE_DENIAL"         # 特定役職でないことを否認
    ALLIANCE_PROOF = "ALLIANCE_PROOF"   # 陣営帰属を証明


class VerificationResult(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    INCONCLUSIVE = "INCONCLUSIVE"


class ZKPState(str, Enum):
    COMMITTED = "COMMITTED"
    CHALLENGED = "CHALLENGED"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class ZKPCommitment:
    commit_id: str
    player_id: str
    player_role: str
    proof_type: ProofType
    role_hash: str          # sha256(player_role + nonce) — ロール値は秘匿
    nonce: str              # AMAGI_ZKP_SEED由来のエントロピー
    tick: int
    state: ZKPState

    def to_dict(self) -> dict:
        return {
            "commit_id": self.commit_id,
            "player_id": self.player_id,
            "proof_type": self.proof_type.value,
            "role_hash": self.role_hash,
            "tick": self.tick,
            "state": self.state.value,
            # player_role and nonce intentionally omitted — ZKP秘匿
        }


@dataclass
class ZKPChallenge:
    challenge_id: str
    commit_id: str
    challenger_id: str
    challenger_role: str
    challenge_round: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "challenge_id": self.challenge_id,
            "commit_id": self.commit_id,
            "challenger_id": self.challenger_id,
            "challenger_role": self.challenger_role,
            "challenge_round": self.challenge_round,
            "tick": self.tick,
        }


@dataclass
class ZKPVerification:
    verify_id: str
    commit_id: str
    result: VerificationResult
    confidence: float
    rounds_used: int
    amagi_seed_used: bool
    tick: int

    def is_proven(self) -> bool:
        return self.result == VerificationResult.VALID

    def to_dict(self) -> dict:
        return {
            "verify_id": self.verify_id,
            "commit_id": self.commit_id,
            "result": self.result.value,
            "confidence": round(self.confidence, 6),
            "rounds_used": self.rounds_used,
            "amagi_seed_used": self.amagi_seed_used,
            "is_proven": self.is_proven(),
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

def _amagi_nonce(player_id: str, tick: int) -> str:
    """AMAGI_ZKP_SEED=1968 を使ったノンス生成."""
    raw = f"{AMAGI_ZKP_SEED}:{player_id}:{tick}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _role_hash(player_role: str, nonce: str) -> str:
    """sha256(player_role + nonce) — ロール値を秘匿したコミットメント."""
    raw = f"{player_role}:{nonce}"
    return hashlib.sha256(raw.encode()).hexdigest()


class ZKPSession:
    """ZKP ロール隠蔽セッション — Amagi Principle."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.commitments: list[ZKPCommitment] = []
        self.challenges: list[ZKPChallenge] = []
        self.verifications: list[ZKPVerification] = []
        self._log: list[str] = []
        self._commit_map: dict[str, ZKPCommitment] = {}

    def commit_role(
        self,
        player_id: str,
        player_role: str,
        proof_type: ProofType,
        nonce: Optional[str] = None,
    ) -> ZKPCommitment:
        """ロールコミットメントを発行. ロール値はハッシュで秘匿."""
        if nonce is None:
            nonce = _amagi_nonce(player_id, self.tick)
        rh = _role_hash(player_role, nonce)
        c = ZKPCommitment(
            commit_id=str(uuid.uuid4()),
            player_id=player_id,
            player_role=player_role,
            proof_type=proof_type,
            role_hash=rh,
            nonce=nonce,
            tick=self.tick,
            state=ZKPState.COMMITTED,
        )
        self.commitments.append(c)
        self._commit_map[c.commit_id] = c
        self._log.append(
            f"[tick={self.tick}] COMMIT {player_id} {proof_type.value} hash={rh[:8]}…"
        )
        self.tick += 1
        return c

    def issue_challenge(
        self,
        challenger_id: str,
        challenger_role: str,
        commit_id: str,
        challenge_round: int = 1,
    ) -> ZKPChallenge:
        """チャレンジ発行. コミットメント状態を CHALLENGED に更新."""
        ch = ZKPChallenge(
            challenge_id=str(uuid.uuid4()),
            commit_id=commit_id,
            challenger_id=challenger_id,
            challenger_role=challenger_role,
            challenge_round=challenge_round,
            tick=self.tick,
        )
        self.challenges.append(ch)
        if commit_id in self._commit_map:
            self._commit_map[commit_id].state = ZKPState.CHALLENGED
        self._log.append(
            f"[tick={self.tick}] CHALLENGE {challenger_id}→{commit_id[:8]}… round={challenge_round}"
        )
        self.tick += 1
        return ch

    def verify_proof(
        self,
        commit_id: str,
        confidence: float,
        rounds_used: int = MAX_PROOF_ROUNDS,
        amagi_seed_used: bool = True,
    ) -> ZKPVerification:
        """ZKP証明検証. confidence で VALID/INCONCLUSIVE/INVALID を決定."""
        if confidence >= REVEAL_THRESHOLD:
            result = VerificationResult.VALID
        elif confidence < INCONCLUSIVE_THRESHOLD:
            result = VerificationResult.INVALID
        else:
            result = VerificationResult.INCONCLUSIVE

        v = ZKPVerification(
            verify_id=str(uuid.uuid4()),
            commit_id=commit_id,
            result=result,
            confidence=confidence,
            rounds_used=rounds_used,
            amagi_seed_used=amagi_seed_used,
            tick=self.tick,
        )
        self.verifications.append(v)

        if commit_id in self._commit_map:
            if result == VerificationResult.VALID:
                self._commit_map[commit_id].state = ZKPState.VERIFIED
            elif result == VerificationResult.INVALID:
                self._commit_map[commit_id].state = ZKPState.REJECTED

        self._log.append(
            f"[tick={self.tick}] VERIFY {commit_id[:8]}… result={result.value} conf={confidence:.3f}"
        )
        self.tick += 1
        return v

    def get_session_summary(self) -> dict:
        valid = [v for v in self.verifications if v.result == VerificationResult.VALID]
        invalid = [v for v in self.verifications if v.result == VerificationResult.INVALID]
        inconclusive = [v for v in self.verifications if v.result == VerificationResult.INCONCLUSIVE]
        amagi_proofs = [v for v in self.verifications if v.amagi_seed_used]
        return {
            "total_commitments": len(self.commitments),
            "total_challenges": len(self.challenges),
            "total_verifications": len(self.verifications),
            "verified_valid": len(valid),
            "verified_invalid": len(invalid),
            "inconclusive": len(inconclusive),
            "amagi_seed_proofs": len(amagi_proofs),
            "amagi_zkp_seed": AMAGI_ZKP_SEED,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "commitments": [c.to_dict() for c in self.commitments],
            "challenges": [ch.to_dict() for ch in self.challenges],
            "verifications": [v.to_dict() for v in self.verifications],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_zkp_session(session_id: str = "zkp-default") -> ZKPSession:
    """
    Default ZKP ロール隠蔽セッション (Amagi Principle).

    tick=0: CameramanJr IDENTITY_PROOF commit (非キラール証明)
    tick=1: Kiral       ROLE_DENIAL    commit (キラールでないと偽装)
    tick=2: N が Kiral のコミットにチャレンジ (round=1)
    tick=3: verify CameramanJr → confidence=0.95 → VALID   (3 rounds, amagi_seed=True)
    tick=4: verify Kiral       → confidence=0.60 → INCONCLUSIVE (3 rounds, amagi_seed=True)
    Summary: commitments=2, challenges=1, valid=1, inconclusive=1
    """
    s = ZKPSession(session_id=session_id)

    # tick=0: CameramanJr が自分の役職証明をコミット（AMAGI_ZKP_SEED由来ノンス）
    c1 = s.commit_role("Player_CameramanJr", "CAMERAMAN_JR", ProofType.IDENTITY_PROOF)
    # tick=1: Kiral が ROLE_DENIAL をコミット（偽装）
    c2 = s.commit_role("Player_Kiral", "KIRAL", ProofType.ROLE_DENIAL)
    # tick=2: N が Kiral のコミットにチャレンジ
    s.issue_challenge("Player_N", "N", c2.commit_id, challenge_round=1)
    # tick=3: CameramanJr の証明を検証 → VALID
    s.verify_proof(c1.commit_id, confidence=0.95, rounds_used=3, amagi_seed_used=True)
    # tick=4: Kiral の証明を検証 → INCONCLUSIVE (証拠不十分)
    s.verify_proof(c2.commit_id, confidence=0.60, rounds_used=3, amagi_seed_used=True)

    return s
