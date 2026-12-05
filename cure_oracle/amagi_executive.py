"""cure_oracle/amagi_executive.py — Amagi Executive Mode + FIKU MOUNTAIN.

CURRENT_REV = 17 — B地点第二十画面 (Phase Y)

Builds on Phase X (amagi_field.py) by implementing the remaining Phase X
テーマ候補 from CLAUDE.md:

  1. FIKU MOUNTAIN shape (Phase X 実装予定 → Phase Y 実装)
     富士山型陣形: 頂点1駒 (q ≥ 0.75, S4) + 裾野4駒 (q = 0.25–0.50, S3)
     盤面効果: キラール「天裁」コマンドの射程が全列に拡張 (TENCHI_RANGE.FULL_ROW)

  2. 天城エグゼクティブ・モード
     カメラマンJr.→CEO / N→CTO / キラール→CMO / Xキラ→CISO / メロ→CFO etc.
     10プレイヤー + 6スペクテーター (本家ネットワーク仕様)

  3. IBM Quantum Network 地理的対応
     Amagi Homestead ← → IBM Quantum Node "AMA-820"
     量子ノード登録: 標高820m → q = 0.820 → S4座標

  4. BPM 820 (.hdna 天城専用カード)
     HDNA_AMAGI_BPM = 820 / フィールド効果: investigation += 0.820/tick

Field constants (from Phase X memory + IBM brochure)
----------------------------------------------------
  CURRENT_REV       = 17
  AMAGI_QUANTUM_NODE = "AMA-820"     (IBM Quantum Network node id)
  MOUNTAIN_PEAK      = 1              (頂点駒: S4 zone, q ≥ 0.75)
  MOUNTAIN_BASE      = 4              (裾野駒: S3 zone, q = 0.25–0.50)
  HDNA_AMAGI_BPM    = 820             (天城専用 .hdna BPMパラメータ)
  EXECUTIVE_PLAYERS  = 10             (本家ネットワーク仕様プレイヤー数)
  EXECUTIVE_SPECTATORS = 6            (観戦枠)
  TENCHI_TICKS      = 10              (天裁コマンド有効期間 (ticks))
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV:          int   = 17
SPEC_REV:             str   = "1.0"
AMAGI_QUANTUM_NODE:   str   = "AMA-820"
MOUNTAIN_PEAK:        int   = 1       # 頂点駒数
MOUNTAIN_BASE:        int   = 4       # 裾野駒数
MOUNTAIN_TOTAL:       int   = MOUNTAIN_PEAK + MOUNTAIN_BASE   # = 5
HDNA_AMAGI_BPM:       int   = 820     # 天城フィールド専用 .hdna BPM
EXECUTIVE_PLAYERS:    int   = 10      # 本家ネットワーク仕様
EXECUTIVE_SPECTATORS: int   = 6       # 観戦枠
TENCHI_TICKS:         int   = 10      # 天裁コマンド有効期間

# 標高820m → MENTE q = 0.820 → 四天王座標系 S4
AMAGI_Q = 0.820


# ── FIKU shape enum (extended with MOUNTAIN) ─────────────────────────────────

class FikuShape(str, Enum):
    """PPC board formation shapes.

    LINE/CIRCLE/CROSS/TRIANGLE/SPIRAL/KNOT were defined in Phase V.
    MOUNTAIN is the Phase Y addition (Phase X 実装予定 from CLAUDE.md).
    """
    LINE     = "LINE"      # 一列縦隊
    CIRCLE   = "CIRCLE"    # 包囲陣形
    CROSS    = "CROSS"     # 十字封鎖
    TRIANGLE = "TRIANGLE"  # 三角連携
    SPIRAL   = "SPIRAL"    # 追跡螺旋
    KNOT     = "KNOT"      # 陣営交差点
    MOUNTAIN = "MOUNTAIN"  # 富士山型陣形 ← Phase Y 新追加


# ── TENCHI range (天裁コマンド射程) ───────────────────────────────────────────

class TenchiRange(str, Enum):
    SINGLE_ROW  = "SINGLE_ROW"   # 通常: キラールのいる列のみ
    FULL_ROW    = "FULL_ROW"     # MOUNTAIN陣形時: 全列に拡張（天裁全域）
    DISABLED    = "DISABLED"     # キラール不在


# ── Executive role mapping ────────────────────────────────────────────────────

class ExecRole(str, Enum):
    """PPC roles mapped to business executive titles (天城エグゼクティブ・モード).

    Mapping:
      カメラマンJr. → CEO    (捜査指揮 → Chief Executive Officer)
      N（ニア）     → CTO    (証拠分析 → Chief Technology Officer)
      Xキラ（魅上） → CISO   (権限昇格 → Chief Information Security Officer)
      キラール      → CMO    (ノート宣告 → Chief Marketing / Manifesto Officer)
      メロ          → CFO    (銃撃・奇策 → Chief Financial (Firearm) Officer)
      捜査員        → COO    (タスク遂行 → Chief Operating Officer)
      activist      → PM     (工作員 → Project Manager)
      ハニーバニー  → ENGINEER (証拠収集 → Engineer / IC)
      スーパーメタル→ ADVISOR (顧問 → Special Advisor)
      信者（複製）  → ASSOCIATE (寝返り → Associate)
      スペクテーター→ OBSERVER  (観戦枠 → Observer / Board Member)
      UNKNOWN       → UNKNOWN
    """
    CEO       = "CEO"
    CTO       = "CTO"
    CMO       = "CMO"      # キラール: 宣告長 → Chief Manifesto Officer
    CISO      = "CISO"     # Xキラ: 権限昇格担当
    CFO       = "CFO"      # メロ: 財務(Firearm)
    COO       = "COO"
    PM        = "PM"
    ENGINEER  = "ENGINEER"
    ADVISOR   = "ADVISOR"
    ASSOCIATE = "ASSOCIATE"
    OBSERVER  = "OBSERVER"
    UNKNOWN   = "UNKNOWN"


# PPC role → ExecRole mapping
_PPC_TO_EXEC: dict[str, ExecRole] = {
    "L":            ExecRole.CEO,
    "N":            ExecRole.CTO,
    "KIRAL":        ExecRole.CMO,
    "X_KIRA":       ExecRole.CISO,
    "MELLO":        ExecRole.CFO,
    "INVESTIGATOR": ExecRole.COO,
    "ACTIVIST":     ExecRole.PM,
    "HONEY_BUNNY":  ExecRole.ENGINEER,
    "SUPER_METAL":  ExecRole.ADVISOR,
    "FOLLOWER":     ExecRole.ASSOCIATE,
}


def ppc_to_exec(ppc_role: str) -> ExecRole:
    """Map a PPC role string to its executive equivalent."""
    return _PPC_TO_EXEC.get(ppc_role.upper(), ExecRole.UNKNOWN)


# ── FIKU MOUNTAIN board piece ─────────────────────────────────────────────────

@dataclass
class MountainPiece:
    """One piece on a FIKU MOUNTAIN formation.

    Formation layout (GRID_SIDE=21 盤面, center col=10):
      Peak  (1): col=10, row=0  — q=0.820, S4 (広目天 zone)
      Base  (4): col=8,9,11,12, row=2 — q=0.350, S3 (持国天 zone)
    """
    piece_id:  str
    ppc_role:  str
    exec_role: ExecRole
    is_peak:   bool      # True = 頂点駒 (唯一)
    grid_col:  int       # 0-indexed column in 21×21 board
    grid_row:  int       # 0=summit, 2=foothills
    altitude_q: float    # MENTE q-value (0.820 for peak, 0.350 for base)
    mente_slot: str      # "S4" for peak, "S3" for base

    @property
    def coordinate_label(self) -> str:
        return f"({self.grid_col},{self.grid_row})[{self.mente_slot} q={self.altitude_q}]"

    def to_dict(self) -> dict:
        return {
            "piece_id":        self.piece_id,
            "ppc_role":        self.ppc_role,
            "exec_role":       self.exec_role.value,
            "is_peak":         self.is_peak,
            "grid_col":        self.grid_col,
            "grid_row":        self.grid_row,
            "altitude_q":      self.altitude_q,
            "mente_slot":      self.mente_slot,
            "coordinate_label":self.coordinate_label,
        }


# ── FIKU MOUNTAIN formation ───────────────────────────────────────────────────

@dataclass
class FikuMountainBoard:
    """FIKU MOUNTAIN formation board (富士山型陣形).

    Formation:
         [peak]          row 0  — 頂点: S4 広目天 (q=0.820)
      [b0][b1][b2][b3]   row 2  — 裾野: S3 持国天 (q=0.350)

    Tenchi effect: when a KIRAL/X_KIRA piece is at peak,
    天裁コマンド射程が全列に拡張 (FULL_ROW).
    """
    formation_id: str
    shape:        FikuShape
    pieces:       list[MountainPiece]
    tenchi_range: TenchiRange
    altitude_bonus: float    # 0.820
    bpm:          int        # 820 (Amagi .hdna BPM)
    tick:         int        # board tick

    @property
    def peak_piece(self) -> Optional[MountainPiece]:
        return next((p for p in self.pieces if p.is_peak), None)

    @property
    def base_pieces(self) -> list[MountainPiece]:
        return [p for p in self.pieces if not p.is_peak]

    def activate_tenchi(self, kira_ppc_role: str) -> TenchiRange:
        """Activate 天裁 command.

        When called with a KIRAL or X_KIRA role that is at peak:
        → TenchiRange.FULL_ROW (全列射程拡張)
        Otherwise:
        → TenchiRange.SINGLE_ROW
        """
        kira_roles = {"KIRAL", "X_KIRA"}
        if kira_ppc_role.upper() not in kira_roles:
            self.tenchi_range = TenchiRange.DISABLED
        elif self.peak_piece and self.peak_piece.ppc_role.upper() in kira_roles:
            self.tenchi_range = TenchiRange.FULL_ROW
        else:
            self.tenchi_range = TenchiRange.SINGLE_ROW
        return self.tenchi_range

    def to_dict(self) -> dict:
        return {
            "formation_id":  self.formation_id,
            "shape":         self.shape.value,
            "tenchi_range":  self.tenchi_range.value,
            "altitude_bonus":self.altitude_bonus,
            "bpm":           self.bpm,
            "tick":          self.tick,
            "peak_count":    MOUNTAIN_PEAK,
            "base_count":    MOUNTAIN_BASE,
            "total_pieces":  MOUNTAIN_TOTAL,
            "pieces":        [p.to_dict() for p in self.pieces],
            "peak_piece":    self.peak_piece.to_dict() if self.peak_piece else None,
        }


def build_mountain_formation(
    formation_id: str = "amagi-mtn-00",
    peak_role:    str = "KIRAL",
    base_roles:   Optional[list[str]] = None,
) -> FikuMountainBoard:
    """Build a FIKU MOUNTAIN formation.

    Default layout on 21×21 grid (center col=10):
      Peak  col=10, row=0 — KIRAL (by default)
      Base  col=8,9,11,12 row=2 — INVESTIGATOR × 4 (by default)
    """
    if base_roles is None:
        base_roles = ["INVESTIGATOR"] * MOUNTAIN_BASE

    if len(base_roles) != MOUNTAIN_BASE:
        raise ValueError(f"base_roles must have exactly {MOUNTAIN_BASE} entries")

    CENTER = 10   # center column of 21×21 grid
    pieces: list[MountainPiece] = []

    # Peak piece
    pieces.append(MountainPiece(
        piece_id    = f"{formation_id}-peak",
        ppc_role    = peak_role,
        exec_role   = ppc_to_exec(peak_role),
        is_peak     = True,
        grid_col    = CENTER,
        grid_row    = 0,
        altitude_q  = AMAGI_Q,     # 0.820 — S4 広目天
        mente_slot  = "S4",
    ))

    # Base pieces (4 pieces at cols 8,9,11,12 row 2)
    base_cols = [CENTER - 2, CENTER - 1, CENTER + 1, CENTER + 2]
    for i, (col, role) in enumerate(zip(base_cols, base_roles)):
        pieces.append(MountainPiece(
            piece_id    = f"{formation_id}-base-{i}",
            ppc_role    = role,
            exec_role   = ppc_to_exec(role),
            is_peak     = False,
            grid_col    = col,
            grid_row    = 2,
            altitude_q  = 0.350,   # S3 持国天
            mente_slot  = "S3",
        ))

    # Determine initial tenchi range
    kira_roles = {"KIRAL", "X_KIRA"}
    if peak_role.upper() in kira_roles:
        tenchi = TenchiRange.FULL_ROW
    else:
        tenchi = TenchiRange.SINGLE_ROW

    return FikuMountainBoard(
        formation_id  = formation_id,
        shape         = FikuShape.MOUNTAIN,
        pieces        = pieces,
        tenchi_range  = tenchi,
        altitude_bonus= 0.820,
        bpm           = HDNA_AMAGI_BPM,
        tick          = 0,
    )


# ── Executive Pod ─────────────────────────────────────────────────────────────

@dataclass
class AmagiExecutivePod:
    """One player/spectator seat at the Amagi Executive session.

    Maps PPC role → ExecRole + IBM Quantum Node address.
    """
    pod_id:        int
    player_id:     str
    ppc_role:      str
    exec_role:     ExecRole
    quantum_node:  str           # "AMA-820"
    is_spectator:  bool  = False
    is_active:     bool  = True
    q_value:       float = 0.0   # MENTE q for this role

    @property
    def executive_title(self) -> str:
        return f"{self.exec_role.value}@{self.quantum_node}"

    def to_dict(self) -> dict:
        return {
            "pod_id":          self.pod_id,
            "player_id":       self.player_id,
            "ppc_role":        self.ppc_role,
            "exec_role":       self.exec_role.value,
            "quantum_node":    self.quantum_node,
            "executive_title": self.executive_title,
            "is_spectator":    self.is_spectator,
            "is_active":       self.is_active,
            "q_value":         self.q_value,
        }


# ── HDNA Amagi card params ────────────────────────────────────────────────────

@dataclass(frozen=True)
class HdnaAmagiCard:
    """BPM 820 .hdna card for Amagi Homestead field (天城専用カードパラメータ).

    Altitude 820m → BPM 820 → .hdna card for the entire executive session.
    Phase progression:
      開幕 (OPENING)  → BPM  90  (通常フィールド開始値)
      中盤 (MID)      → BPM 140  (緊張感上昇)
      天城越え (AMAGI)→ BPM 820  (標高直結BPM — Amagi固有)
    """
    card_id:         str
    quantum_node:    str     # "AMA-820"
    bpm:             int     # 820
    phase_name:      str     # "AMAGI_HOMESTEAD"
    altitude_m:      int     # 820
    investigation_bonus: float  # 0.820 per tick
    hdna_format:     str     # "hdna/1.0"
    description:     str

    def to_dict(self) -> dict:
        return {
            "card_id":              self.card_id,
            "quantum_node":         self.quantum_node,
            "bpm":                  self.bpm,
            "phase_name":           self.phase_name,
            "altitude_m":           self.altitude_m,
            "investigation_bonus":  self.investigation_bonus,
            "hdna_format":          self.hdna_format,
            "description":          self.description,
        }


def build_hdna_amagi_card(session_id: str = "amagi-exec-00") -> HdnaAmagiCard:
    """Build the BPM-820 .hdna card for the Amagi Executive session."""
    card_id = hashlib.sha256(f"hdna:amagi:{session_id}".encode()).hexdigest()[:12]
    return HdnaAmagiCard(
        card_id             = card_id,
        quantum_node        = AMAGI_QUANTUM_NODE,
        bpm                 = HDNA_AMAGI_BPM,
        phase_name          = "AMAGI_HOMESTEAD",
        altitude_m          = 820,
        investigation_bonus = 0.820,
        hdna_format         = "hdna/1.0",
        description         = (
            "天城ホームステッド専用 .hdna カード。"
            "標高820mから導出したBPM820は通常フィールドの終盤BPM(140)を大幅に超え、"
            "富士山眺望ロビーでの視野拡張効果を音楽的に表現する。"
            "investigation_progress += 0.820/tick（高地ボーナス）が付与される。"
        ),
    )


# ── Executive session ─────────────────────────────────────────────────────────

@dataclass
class AmagiExecutiveSession:
    """Full Amagi Executive Mode session.

    Integrates:
      FIKU MOUNTAIN formation + 天裁コマンド
      天城エグゼクティブ・モード (10+6 players/spectators)
      IBM Quantum Node AMA-820
      BPM 820 .hdna Amagi card
    """
    session_id:    str
    pods:          dict[int, AmagiExecutivePod]   # pod_id → pod
    formation:     FikuMountainBoard
    hdna_card:     HdnaAmagiCard
    quantum_node:  str    # "AMA-820"
    tick:          int
    executive_log: list[str]
    _next_pod_id:  int = 1

    # ── roster management ─────────────────────────────────────────────────────

    def add_executive(
        self,
        player_id:   str,
        ppc_role:    str,
        q_value:     float = 0.0,
        is_spectator:bool  = False,
    ) -> AmagiExecutivePod:
        """Register a player or spectator to the executive session."""
        limit = EXECUTIVE_SPECTATORS if is_spectator else EXECUTIVE_PLAYERS
        current = sum(1 for p in self.pods.values()
                      if p.is_spectator == is_spectator)
        if current >= limit:
            role_kind = "spectator" if is_spectator else "player"
            raise ValueError(f"Executive {role_kind} capacity reached ({limit})")

        pod = AmagiExecutivePod(
            pod_id       = self._next_pod_id,
            player_id    = player_id,
            ppc_role     = ppc_role,
            exec_role    = ppc_to_exec(ppc_role),
            quantum_node = self.quantum_node,
            is_spectator = is_spectator,
            is_active    = True,
            q_value      = q_value,
        )
        self.pods[self._next_pod_id] = pod
        self._next_pod_id += 1
        self._log(
            f"[入室] {player_id} → {pod.executive_title} "
            f"({'スペクテーター' if is_spectator else 'プレイヤー'})"
        )
        return pod

    def get_executive_roster(self) -> dict:
        """Return full executive roster (players + spectators)."""
        players    = [p for p in self.pods.values() if not p.is_spectator]
        spectators = [p for p in self.pods.values() if p.is_spectator]
        return {
            "quantum_node":       self.quantum_node,
            "player_count":       len(players),
            "spectator_count":    len(spectators),
            "max_players":        EXECUTIVE_PLAYERS,
            "max_spectators":     EXECUTIVE_SPECTATORS,
            "players":            [p.to_dict() for p in players],
            "spectators":         [p.to_dict() for p in spectators],
            "exec_roles_active":  sorted({p.exec_role.value for p in players}),
        }

    # ── FIKU MOUNTAIN / 天裁 ──────────────────────────────────────────────────

    def activate_tenchi(self, kira_ppc_role: str = "KIRAL") -> dict:
        """Activate 天裁コマンド on the MOUNTAIN formation.

        Returns the tenchi result with range, effect description, and formation state.
        """
        rng = self.formation.activate_tenchi(kira_ppc_role)
        effect = {
            TenchiRange.FULL_ROW: (
                "天裁 — FULL_ROW: MOUNTAIN陣形発動。"
                f"キラール（{kira_ppc_role}）が峰に位置し全列射程に拡張。"
                "全プレイヤーが天裁対象となる（盤面内に障害物なし）。"
            ),
            TenchiRange.SINGLE_ROW: (
                "天裁 — SINGLE_ROW: 通常射程。"
                "キラールが峰に位置していないため射程は単一列に限定。"
            ),
            TenchiRange.DISABLED: (
                "天裁 — DISABLED: キラール不在のためコマンド無効。"
            ),
        }[rng]
        self._log(f"[天裁] {effect}")
        return {
            "tenchi_range":     rng.value,
            "kira_role":        kira_ppc_role,
            "effect":           effect,
            "formation_shape":  self.formation.shape.value,
            "peak_col":         self.formation.peak_piece.grid_col if self.formation.peak_piece else None,
        }

    # ── HDNA card ─────────────────────────────────────────────────────────────

    def get_hdna_params(self) -> dict:
        """Return BPM 820 .hdna card params for the Amagi field."""
        return self.hdna_card.to_dict()

    # ── quantum node info ─────────────────────────────────────────────────────

    def get_quantum_node_info(self) -> dict:
        """IBM Quantum Network geographic correspondence."""
        return {
            "node_id":       self.quantum_node,
            "location":      "IBM 天城ホームステッド, 静岡県伊豆市",
            "altitude_m":    820,
            "q_value":       AMAGI_Q,
            "mente_slot":    "S4",
            "founded_year":  1968,
            "grid_coords":   f"21×21 (center col=10, peak row=0)",
            "description":   (
                "IBM 天城ホームステッド ← → IBM Quantum Network の地理的対応。"
                "標高820m: q=0.820 → 四天王座標系S4（広目天ゾーン、最高コヒーレンス）。"
                "天城フィールドはネットワーク内で最も高地にある量子ノードとして機能する。"
            ),
        }

    # ── misc ──────────────────────────────────────────────────────────────────

    def _log(self, entry: str) -> None:
        self.executive_log.append(entry)

    def to_dict(self) -> dict:
        return {
            "spec_rev":      SPEC_REV,
            "rev":           CURRENT_REV,
            "session_id":    self.session_id,
            "quantum_node":  self.quantum_node,
            "tick":          self.tick,
            "formation":     self.formation.to_dict(),
            "hdna_params":   self.get_hdna_params(),
            "quantum_node_info": self.get_quantum_node_info(),
            "roster":        self.get_executive_roster(),
            "executive_log": self.executive_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_executive_session(
    session_id: str = "amagi-exec-00",
) -> AmagiExecutiveSession:
    """Create a default Amagi Executive session (10 players, 6 spectators seed).

    Pre-seeds 4 players for demo:
      CEO (カメラマンJr.) / CTO (N) / CMO (キラール) / CISO (Xキラ)
    Mountain formation: キラール at peak → TENCHI_RANGE.FULL_ROW
    """
    formation = build_mountain_formation(
        formation_id = f"{session_id}-mtn",
        peak_role    = "KIRAL",
        base_roles   = ["INVESTIGATOR", "N", "INVESTIGATOR", "FOLLOWER"],
    )
    hdna_card = build_hdna_amagi_card(session_id)

    s = AmagiExecutiveSession(
        session_id    = session_id,
        pods          = {},
        formation     = formation,
        hdna_card     = hdna_card,
        quantum_node  = AMAGI_QUANTUM_NODE,
        tick          = 0,
        executive_log = [],
    )

    # Seed default players
    _seed = [
        ("ExecPlayer_01", "L",      0.820),   # CEO
        ("ExecPlayer_02", "N",      0.750),   # CTO
        ("ExecPlayer_03", "KIRAL",  0.820),   # CMO (at mountain peak)
        ("ExecPlayer_04", "X_KIRA", 0.350),   # CISO
    ]
    for pid, role, q in _seed:
        s.add_executive(pid, role, q_value=q)

    # Seed default spectators
    for i in range(2):
        s.add_executive(f"Observer_{i+1}", "INVESTIGATOR",
                        q_value=0.0, is_spectator=True)

    s._log(
        "[AMAGI EXECUTIVE MODE] 天城ホームステッド量子ノード AMA-820 起動。\n"
        f"FIKU MOUNTAIN 陣形確立 — 頂点駒: {formation.peak_piece.ppc_role} "
        f"(q={formation.peak_piece.altitude_q}) / "
        f"天裁射程: {formation.tenchi_range.value}\n"
        f"BPM {HDNA_AMAGI_BPM} .hdna カード発行完了。"
    )
    return s
