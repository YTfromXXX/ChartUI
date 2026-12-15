"""cure_oracle/score_ledger_engine.py — Score Ledger Engine.

cure-S1-r48 — B地点第五十一画面 (Phase BD)
Sonnet-Score-API公開台帳: 全世界スコア台帳×プレイヤー登録×FIKUアフィニティ×
スマートコントラクト検証×MENTEリーダーボード×ワトソンCPU集計
"""

from __future__ import annotations

import datetime
import hashlib
import math
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

PHI: float = (1 + math.sqrt(5)) / 2
MENTE_CONST: float = PHI * math.sqrt(2)          # ≈ 2.2882

CURRENT_REV: int = 48
SPEC_REV: str = "cure-S1-r48"
S1_MILESTONE: str = "S1"

MAX_REGISTERED_PLAYERS: int = 16                  # 天城宿泊室 80 → アクティブ台帳 16
LEDGER_GENESIS_HEIGHT: int = 1968                 # AMAGI_SEED
AMAGI_LEDGER_BONUS: float = 0.820
MIN_VERIFIED_FOR_PUBLISH: int = 1
SCORE_EXT_CLASSICAL: str = ".cure"
SCORE_EXT_IMPROVISED: str = ".imp"
SCORE_EXT_HYBRID: str = ".hyb"


# ── Enums ─────────────────────────────────────────────────────────────────────

class PlayerRole(str, Enum):
    CEO          = "CEO"           # カメラマンJr. → ビジネス役職
    CTO          = "CTO"           # N → CTO
    CMO          = "CMO"           # キラール → CMO
    INVESTIGATOR = "INVESTIGATOR"  # SPK捜査員
    ACTIVIST     = "ACTIVIST"      # activist工作員
    NINJA        = "NINJA"         # スーパーニンジャ
    SPY          = "SPY"           # 怪盗スパイ
    HONEY_BUNNY  = "HONEY_BUNNY"   # ハニーバニー


class FikuAffinity(str, Enum):
    LINE     = "LINE"
    CIRCLE   = "CIRCLE"
    CROSS    = "CROSS"
    TRIANGLE = "TRIANGLE"
    SPIRAL   = "SPIRAL"
    KNOT     = "KNOT"
    MOUNTAIN = "MOUNTAIN"


class LedgerEntryState(str, Enum):
    PENDING   = "PENDING"
    PUBLISHED = "PUBLISHED"
    VERIFIED  = "VERIFIED"
    FLAGGED   = "FLAGGED"


class LeaderboardMetric(str, Enum):
    SCORE_COUNT      = "SCORE_COUNT"
    AVG_MENTE        = "AVG_MENTE"
    VERIFIED_COUNT   = "VERIFIED_COUNT"
    CPU_CONTRIBUTION = "CPU_CONTRIBUTION"


class ScoreFormat(str, Enum):
    CLASSICAL  = "CLASSICAL"
    IMPROVISED = "IMPROVISED"
    HYBRID     = "HYBRID"


# ── Static maps ───────────────────────────────────────────────────────────────

_FIKU_AFFINITY_CPU_WEIGHT: dict[FikuAffinity, float] = {
    FikuAffinity.LINE:     1.0,
    FikuAffinity.CIRCLE:   1.2,
    FikuAffinity.TRIANGLE: 1.3,
    FikuAffinity.SPIRAL:   1.4,
    FikuAffinity.CROSS:    1.5,
    FikuAffinity.KNOT:     1.6,
    FikuAffinity.MOUNTAIN: 2.0,
}

_SCORE_FORMAT_EXT: dict[ScoreFormat, str] = {
    ScoreFormat.CLASSICAL:  SCORE_EXT_CLASSICAL,
    ScoreFormat.IMPROVISED: SCORE_EXT_IMPROVISED,
    ScoreFormat.HYBRID:     SCORE_EXT_HYBRID,
}


# ── Dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class PlayerProfile:
    player_id:       str
    role:            PlayerRole
    fiku_affinity:   FikuAffinity
    cpu_weight:      float
    registered_at:   str
    total_scores:    int = 0
    verified_scores: int = 0


@dataclass
class LedgerEntry:
    entry_id:      str
    player_id:     str
    score_format:  ScoreFormat
    extension:     str
    title:         str
    content_hash:  str
    block_height:  int
    ledger_state:  LedgerEntryState
    mente_score:   float
    created_at:    str


@dataclass
class LeaderboardRow:
    rank:             int
    player_id:        str
    role:             str
    fiku_affinity:    str
    score_count:      int
    avg_mente:        float
    verified_count:   int
    cpu_contribution: float


@dataclass
class ScoreLedgerResult:
    spec_rev:             str
    s1_milestone:         str
    total_players:        int
    total_entries:        int
    verified_entries:     int
    published_entries:    int
    top_fiku_affinity:    str
    top_cpu_contribution: float
    leaderboard:          list[LeaderboardRow]
    amagi_bonus:          float
    genesis_height:       int
    latest_block_height:  int


# ── Session ───────────────────────────────────────────────────────────────────

class ScoreLedgerSession:
    """全世界スコア台帳セッション: プレイヤー登録×台帳エントリ×リーダーボード."""

    def __init__(self, session_id: str) -> None:
        self.session_id    = session_id
        self.tick          = datetime.datetime.utcnow().isoformat() + "Z"
        self._block_height = LEDGER_GENESIS_HEIGHT
        self.players:       dict[str, PlayerProfile] = {}
        self.ledger_entries: list[LedgerEntry]       = []
        self.results:        list[ScoreLedgerResult] = []
        self.session_log:    list[str]               = []

    # ── mutation ──────────────────────────────────────────────────────────────

    def register_player(
        self,
        player_id:    str,
        role:         PlayerRole,
        fiku_affinity: FikuAffinity,
    ) -> PlayerProfile:
        if len(self.players) >= MAX_REGISTERED_PLAYERS:
            raise ValueError(
                f"MAX_REGISTERED_PLAYERS={MAX_REGISTERED_PLAYERS} reached"
            )
        profile = PlayerProfile(
            player_id=player_id,
            role=role,
            fiku_affinity=fiku_affinity,
            cpu_weight=_FIKU_AFFINITY_CPU_WEIGHT[fiku_affinity],
            registered_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.players[player_id] = profile
        self.session_log.append(
            f"register_player: {player_id} role={role.value} fiku={fiku_affinity.value}"
        )
        return profile

    def add_ledger_entry(
        self,
        player_id:    str,
        score_format: ScoreFormat,
        title:        str,
        content:      str,
        mente_score:  float,
        ledger_state: LedgerEntryState = LedgerEntryState.PUBLISHED,
    ) -> LedgerEntry:
        if player_id not in self.players:
            raise ValueError(f"Player '{player_id}' not registered")
        if not (0.0 <= mente_score <= MENTE_CONST):
            raise ValueError(
                f"mente_score must be in [0.0, {MENTE_CONST:.4f}], got {mente_score}"
            )
        self._block_height += 1
        content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        entry = LedgerEntry(
            entry_id=str(uuid.uuid4())[:8],
            player_id=player_id,
            score_format=score_format,
            extension=_SCORE_FORMAT_EXT[score_format],
            title=title,
            content_hash=content_hash,
            block_height=self._block_height,
            ledger_state=ledger_state,
            mente_score=mente_score,
            created_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.ledger_entries.append(entry)
        p = self.players[player_id]
        p.total_scores += 1
        if ledger_state == LedgerEntryState.VERIFIED:
            p.verified_scores += 1
        self.session_log.append(
            f"add_ledger_entry: {player_id} format={score_format.value}"
            f" mente={mente_score:.3f} state={ledger_state.value}"
            f" block={self._block_height}"
        )
        return entry

    # ── computation ──────────────────────────────────────────────────────────

    def compute_leaderboard(
        self,
        metric: LeaderboardMetric = LeaderboardMetric.SCORE_COUNT,
    ) -> list[LeaderboardRow]:
        rows: list[LeaderboardRow] = []
        for pid, profile in self.players.items():
            player_entries = [e for e in self.ledger_entries if e.player_id == pid]
            avg_mente = (
                sum(e.mente_score for e in player_entries) / len(player_entries)
                if player_entries else 0.0
            )
            cpu_contrib = round(
                profile.cpu_weight * profile.total_scores, 3
            )
            rows.append(LeaderboardRow(
                rank=0,
                player_id=pid,
                role=profile.role.value,
                fiku_affinity=profile.fiku_affinity.value,
                score_count=profile.total_scores,
                avg_mente=round(avg_mente, 4),
                verified_count=profile.verified_scores,
                cpu_contribution=cpu_contrib,
            ))

        key_fn = {
            LeaderboardMetric.SCORE_COUNT:      lambda r: r.score_count,
            LeaderboardMetric.AVG_MENTE:        lambda r: r.avg_mente,
            LeaderboardMetric.VERIFIED_COUNT:   lambda r: r.verified_count,
            LeaderboardMetric.CPU_CONTRIBUTION: lambda r: r.cpu_contribution,
        }[metric]
        rows.sort(key=key_fn, reverse=True)
        for i, row in enumerate(rows):
            row.rank = i + 1
        return rows

    def compute_ledger_result(self) -> ScoreLedgerResult:
        verified  = [e for e in self.ledger_entries if e.ledger_state == LedgerEntryState.VERIFIED]
        published = [e for e in self.ledger_entries if e.ledger_state == LedgerEntryState.PUBLISHED]
        lb = self.compute_leaderboard(LeaderboardMetric.CPU_CONTRIBUTION)
        top = lb[0] if lb else None

        result = ScoreLedgerResult(
            spec_rev=SPEC_REV,
            s1_milestone=S1_MILESTONE,
            total_players=len(self.players),
            total_entries=len(self.ledger_entries),
            verified_entries=len(verified),
            published_entries=len(published),
            top_fiku_affinity=top.fiku_affinity if top else "NONE",
            top_cpu_contribution=top.cpu_contribution if top else 0.0,
            leaderboard=lb,
            amagi_bonus=AMAGI_LEDGER_BONUS,
            genesis_height=LEDGER_GENESIS_HEIGHT,
            latest_block_height=self._block_height,
        )
        self.results = [result]
        self.session_log.append(
            f"compute_ledger_result: total_players={result.total_players}"
            f" total_entries={result.total_entries} verified={result.verified_entries}"
            f" latest_block={result.latest_block_height}"
        )
        return result

    def get_session_summary(self) -> dict:
        return {
            "total_players":    len(self.players),
            "total_entries":    len(self.ledger_entries),
            "verified_entries": sum(
                1 for e in self.ledger_entries if e.ledger_state == LedgerEntryState.VERIFIED
            ),
            "genesis_height":   LEDGER_GENESIS_HEIGHT,
            "latest_block":     self._block_height,
            "amagi_ledger_bonus": AMAGI_LEDGER_BONUS,
            "amagi_seed":       LEDGER_GENESIS_HEIGHT,
        }

    def to_dict(self) -> dict:
        result = self.compute_ledger_result()
        return {
            "spec_rev":    SPEC_REV,
            "rev":         CURRENT_REV,
            "s1_milestone": S1_MILESTONE,
            "session_id":  self.session_id,
            "tick":        self.tick,
            "session_summary": self.get_session_summary(),
            "players": [
                {
                    "player_id":      p.player_id,
                    "role":           p.role.value,
                    "fiku_affinity":  p.fiku_affinity.value,
                    "cpu_weight":     p.cpu_weight,
                    "total_scores":   p.total_scores,
                    "verified_scores": p.verified_scores,
                }
                for p in self.players.values()
            ],
            "ledger_entries": [
                {
                    "entry_id":    e.entry_id,
                    "player_id":   e.player_id,
                    "score_format": e.score_format.value,
                    "extension":   e.extension,
                    "title":       e.title,
                    "content_hash": e.content_hash,
                    "block_height": e.block_height,
                    "ledger_state": e.ledger_state.value,
                    "mente_score": e.mente_score,
                }
                for e in self.ledger_entries
            ],
            "leaderboard": [
                {
                    "rank":             row.rank,
                    "player_id":        row.player_id,
                    "role":             row.role,
                    "fiku_affinity":    row.fiku_affinity,
                    "score_count":      row.score_count,
                    "avg_mente":        row.avg_mente,
                    "verified_count":   row.verified_count,
                    "cpu_contribution": row.cpu_contribution,
                }
                for row in result.leaderboard
            ],
            "results": [
                {
                    "spec_rev":             result.spec_rev,
                    "s1_milestone":         result.s1_milestone,
                    "total_players":        result.total_players,
                    "total_entries":        result.total_entries,
                    "verified_entries":     result.verified_entries,
                    "published_entries":    result.published_entries,
                    "top_fiku_affinity":    result.top_fiku_affinity,
                    "top_cpu_contribution": result.top_cpu_contribution,
                    "amagi_bonus":          result.amagi_bonus,
                    "genesis_height":       result.genesis_height,
                    "latest_block_height":  result.latest_block_height,
                }
            ],
            "session_log": self.session_log,
        }


# ── Default session factory ───────────────────────────────────────────────────

def default_score_ledger_session(session_id: str = "score-ledger-default") -> ScoreLedgerSession:
    """天城スコア台帳デフォルトセッション: 5プレイヤー × 8エントリ × MENTEリーダーボード."""
    s = ScoreLedgerSession(session_id)

    # ── 5 players ─────────────────────────────────────────────────────────────
    s.register_player("CEO",        PlayerRole.CEO,          FikuAffinity.MOUNTAIN)   # weight=2.0
    s.register_player("CTO",        PlayerRole.CTO,          FikuAffinity.TRIANGLE)   # weight=1.3
    s.register_player("ACTIVIST",   PlayerRole.ACTIVIST,     FikuAffinity.SPIRAL)     # weight=1.4
    s.register_player("N",          PlayerRole.INVESTIGATOR, FikuAffinity.CROSS)      # weight=1.5
    s.register_player("HONEY_BUNNY",PlayerRole.HONEY_BUNNY,  FikuAffinity.CIRCLE)     # weight=1.2

    # ── 8 ledger entries ──────────────────────────────────────────────────────
    # CEO: 2 entries (VERIFIED + PUBLISHED)
    s.add_ledger_entry("CEO",        ScoreFormat.CLASSICAL,  "Beethoven Symphony Remix",
                       "classical score content alpha", mente_score=2.10,
                       ledger_state=LedgerEntryState.VERIFIED)
    s.add_ledger_entry("CEO",        ScoreFormat.IMPROVISED, "Free Jazz Session Alpha",
                       "improvised session content beta", mente_score=1.80,
                       ledger_state=LedgerEntryState.PUBLISHED)

    # CTO: 1 entry (VERIFIED)
    s.add_ledger_entry("CTO",        ScoreFormat.HYBRID,     "Watson Room Theme",
                       "hybrid theme content gamma", mente_score=1.95,
                       ledger_state=LedgerEntryState.VERIFIED)

    # ACTIVIST: 2 entries (PUBLISHED × 2)
    s.add_ledger_entry("ACTIVIST",   ScoreFormat.CLASSICAL,  "Amagi Homestead Suite",
                       "amagi suite content delta", mente_score=2.00,
                       ledger_state=LedgerEntryState.PUBLISHED)
    s.add_ledger_entry("ACTIVIST",   ScoreFormat.IMPROVISED, "FIKU SPIRAL Jam",
                       "spiral jam content epsilon", mente_score=1.72,
                       ledger_state=LedgerEntryState.PUBLISHED)

    # N: 1 entry (VERIFIED)
    s.add_ledger_entry("N",          ScoreFormat.HYBRID,     "ZKP Concealment Score",
                       "zkp score content zeta", mente_score=2.05,
                       ledger_state=LedgerEntryState.VERIFIED)

    # HONEY_BUNNY: 2 entries (PUBLISHED + FLAGGED)
    s.add_ledger_entry("HONEY_BUNNY",ScoreFormat.CLASSICAL,  "Investigation Progress March",
                       "investigation march content eta", mente_score=1.65,
                       ledger_state=LedgerEntryState.PUBLISHED)
    s.add_ledger_entry("HONEY_BUNNY",ScoreFormat.IMPROVISED, "Honey Flow Improvisation",
                       "honey flow content theta", mente_score=1.55,
                       ledger_state=LedgerEntryState.FLAGGED)

    # trigger initial leaderboard computation
    s.compute_ledger_result()
    return s
