"""cure_oracle/amagi_executive_mode.py — Amagi Executive Mode Engine.

cure-{era}-r26 — B地点第二十九画面 (Phase AH)

天城エグゼクティブ・モード: 10+6 プレイヤー（本家ネットワーク仕様準拠）
  - エグゼクティブ役職: カメラマンJr. → CEO、N → CTO、キラール → CMO 等ビジネス役職
  - IBM QPU バックエンド: 天城ホームステッド ← → IBM Quantum Network 地理的対応
  - IBM Quantum Node: AMA-820 (標高820m 天城フィールド)
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 26
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

EXECUTIVE_MAIN_COUNT:    int = 10    # 本家ネットワーク仕様: メイン10名
EXECUTIVE_SUPPORT_COUNT: int = 6     # サポート6名
EXECUTIVE_TOTAL:         int = 16    # 10+6 合計

IBM_NODE_ID: str    = "AMA-820"      # IBM Quantum Node 天城フィールド
IBM_REGION:  str    = "JP-AMA"       # IBM Quantum Network 地域コード
AMAGI_ALTITUDE: int = 820            # 標高820m (BPM_AMAGI参照)

# 天城ホームステッド 地理座標
AMAGI_LATITUDE:  float = 34.9312
AMAGI_LONGITUDE: float = 138.9205


# ── enums ─────────────────────────────────────────────────────────────────────

class ExecutiveRole(str, Enum):
    CEO            = "CEO"             # カメラマンJr. → 最高経営責任者
    CTO            = "CTO"             # N → 最高技術責任者
    CMO            = "CMO"             # キラール → 最高マーケティング責任者
    CFO            = "CFO"             # 怪盗スパイ/将軍 → 最高財務責任者
    COO            = "COO"             # スーパーメタル → 最高執行責任者
    CISO           = "CISO"            # activist → 最高情報セキュリティ責任者
    VP_ENGINEERING = "VP_ENGINEERING"  # スーパーニンジャ → 技術副社長
    VP_PRODUCT     = "VP_PRODUCT"      # ハニーバニー → プロダクト副社長
    VP_SALES       = "VP_SALES"        # 複製キラール → 営業副社長
    VP_OPERATIONS  = "VP_OPERATIONS"   # 第十番目のエグゼクティブ


class SupportRole(str, Enum):
    ADVISOR     = "ADVISOR"      # メロ or ラブ → 外部顧問（第三陣営）
    ANALYST     = "ANALYST"
    COORDINATOR = "COORDINATOR"
    RESEARCHER  = "RESEARCHER"
    SPECIALIST  = "SPECIALIST"
    OBSERVER    = "OBSERVER"     # ZKP 隠蔽オブザーバー


class NetworkTier(str, Enum):
    QPU_NODE      = "QPU_NODE"       # IBM QPU バックエンドノード
    EXECUTIVE_HUB = "EXECUTIVE_HUB"  # 天城ホームステッド ハブ
    FIELD_STATION = "FIELD_STATION"  # フィールドステーション
    OBSERVER_POST = "OBSERVER_POST"  # ZKP オブザーバーポスト


class SeminarType(str, Enum):
    CORPORATE_TRANSFORMATION = "CORPORATE_TRANSFORMATION"  # 企業変革セミナー (1)
    INDUSTRY_SPECIFIC        = "INDUSTRY_SPECIFIC"         # 業種別セミナー (2)
    INDIVIDUAL               = "INDIVIDUAL"                # 個別セミナー (3)


# ── PPC role → Executive role mapping ─────────────────────────────────────────

PPC_TO_EXECUTIVE: dict[str, ExecutiveRole] = {
    "CAMERAMAN_JR":    ExecutiveRole.CEO,
    "N":               ExecutiveRole.CTO,
    "ACTIVIST":        ExecutiveRole.CISO,
    "SUPER_METAL":     ExecutiveRole.COO,
    "HONEY_BUNNY":     ExecutiveRole.VP_PRODUCT,
    "KIRAL":           ExecutiveRole.CMO,
    "KIRAL_CLONE":     ExecutiveRole.VP_SALES,
    "SUPER_NINJA":     ExecutiveRole.VP_ENGINEERING,
    "PHANTOM_SPY":     ExecutiveRole.CFO,
    "VP_OPS_SEAT":     ExecutiveRole.VP_OPERATIONS,
}

PPC_TO_SUPPORT: dict[str, SupportRole] = {
    "MELLO":      SupportRole.ADVISOR,
    "LOVE":       SupportRole.ADVISOR,
    "ANALYST_1":  SupportRole.ANALYST,
    "COORD_1":    SupportRole.COORDINATOR,
    "RESEARCH_1": SupportRole.RESEARCHER,
    "SPEC_1":     SupportRole.SPECIALIST,
    "ZKP_OBS":    SupportRole.OBSERVER,
}

# Seminar type → PPC/MENTE phase mapping
SEMINAR_PHASE_MAP: dict[SeminarType, str] = {
    SeminarType.CORPORATE_TRANSFORMATION: "ACTION_PHASE",
    SeminarType.INDUSTRY_SPECIFIC:        "MEETING_PHASE",
    SeminarType.INDIVIDUAL:               "UPDATE_CLIENT_ROLE_STATE",
}


# ── ExecutiveMember ───────────────────────────────────────────────────────────

@dataclass
class ExecutiveMember:
    member_id:      str
    player_name:    str
    ppc_role:       str
    executive_role: Optional[ExecutiveRole] = None
    support_role:   Optional[SupportRole]   = None
    team:           str = ""
    tier:           NetworkTier = NetworkTier.EXECUTIVE_HUB
    is_support:     bool = False

    def role_label(self) -> str:
        if self.executive_role:
            return self.executive_role.value
        if self.support_role:
            return self.support_role.value
        return "UNASSIGNED"

    def to_dict(self) -> dict:
        return {
            "member_id":      self.member_id,
            "player_name":    self.player_name,
            "ppc_role":       self.ppc_role,
            "executive_role": self.executive_role.value if self.executive_role else None,
            "support_role":   self.support_role.value if self.support_role else None,
            "role_label":     self.role_label(),
            "team":           self.team,
            "tier":           self.tier.value,
            "is_support":     self.is_support,
        }


# ── NetworkNode ───────────────────────────────────────────────────────────────

@dataclass
class NetworkNode:
    node_id:        str
    name:           str
    tier:           NetworkTier
    latitude:       float
    longitude:      float
    altitude_m:     int = 0
    ibm_quantum_id: Optional[str] = None
    region:         str = ""
    description:    str = ""

    def to_dict(self) -> dict:
        return {
            "node_id":        self.node_id,
            "name":           self.name,
            "tier":           self.tier.value,
            "latitude":       self.latitude,
            "longitude":      self.longitude,
            "altitude_m":     self.altitude_m,
            "ibm_quantum_id": self.ibm_quantum_id,
            "region":         self.region,
            "description":    self.description,
        }


# ── SeminarRecord ─────────────────────────────────────────────────────────────

@dataclass
class SeminarRecord:
    seminar_type:    SeminarType
    mente_phase:     str
    participants:    int
    tick:            int
    high_ground_bpm: int = 820    # 天城BPM

    def to_dict(self) -> dict:
        return {
            "seminar_type":    self.seminar_type.value,
            "mente_phase":     self.mente_phase,
            "participants":    self.participants,
            "tick":            self.tick,
            "high_ground_bpm": self.high_ground_bpm,
        }


# ── AmagiExecutiveModeSession ──────────────────────────────────────────────────

@dataclass
class AmagiExecutiveModeSession:
    session_id:      str
    main_members:    list[ExecutiveMember]  = field(default_factory=list)
    support_members: list[ExecutiveMember]  = field(default_factory=list)
    network_nodes:   list[NetworkNode]      = field(default_factory=list)
    seminar_records: list[SeminarRecord]    = field(default_factory=list)
    ibm_node:        Optional[NetworkNode]  = None
    tick:            int                    = 0
    session_log:     list[str]              = field(default_factory=list)

    def _make_id(self, prefix: str, name: str) -> str:
        return hashlib.sha256(
            f"{self.session_id}:{prefix}:{name}:{self.tick}".encode()
        ).hexdigest()[:8]

    def assign_executive(
        self,
        player_name: str,
        ppc_role: str,
        team: str = "",
    ) -> ExecutiveMember:
        exec_role = PPC_TO_EXECUTIVE.get(ppc_role.upper())
        member = ExecutiveMember(
            member_id=self._make_id("exec", player_name),
            player_name=player_name,
            ppc_role=ppc_role,
            executive_role=exec_role,
            team=team,
            tier=NetworkTier.EXECUTIVE_HUB,
            is_support=False,
        )
        self.main_members.append(member)
        self.session_log.append(
            f"[exec] {player_name}/{ppc_role} → {member.role_label()}"
        )
        return member

    def assign_support(
        self,
        player_name: str,
        ppc_role: str,
        team: str = "",
    ) -> ExecutiveMember:
        sup_role = PPC_TO_SUPPORT.get(ppc_role.upper(), SupportRole.ANALYST)
        tier = NetworkTier.OBSERVER_POST if sup_role == SupportRole.OBSERVER else NetworkTier.FIELD_STATION
        member = ExecutiveMember(
            member_id=self._make_id("sup", player_name),
            player_name=player_name,
            ppc_role=ppc_role,
            support_role=sup_role,
            team=team,
            tier=tier,
            is_support=True,
        )
        self.support_members.append(member)
        self.session_log.append(
            f"[support] {player_name}/{ppc_role} → {member.role_label()}"
        )
        return member

    def register_ibm_node(self) -> NetworkNode:
        node = NetworkNode(
            node_id=IBM_NODE_ID,
            name="Amagi Homestead IBM QPU Node",
            tier=NetworkTier.QPU_NODE,
            latitude=AMAGI_LATITUDE,
            longitude=AMAGI_LONGITUDE,
            altitude_m=AMAGI_ALTITUDE,
            ibm_quantum_id=IBM_NODE_ID,
            region=IBM_REGION,
            description=(
                "天城ホームステッド ← → IBM Quantum Network 地理的対応ノード。"
                f"標高{AMAGI_ALTITUDE}m、IBM Quantum Node {IBM_NODE_ID}。"
            ),
        )
        self.ibm_node = node
        self.network_nodes.append(node)
        self.session_log.append(
            f"[ibm_node] {IBM_NODE_ID} registered lat={AMAGI_LATITUDE} lon={AMAGI_LONGITUDE}"
        )
        return node

    def run_seminar(self, seminar_type: SeminarType, participants: int) -> SeminarRecord:
        mente_phase = SEMINAR_PHASE_MAP[seminar_type]
        rec = SeminarRecord(
            seminar_type=seminar_type,
            mente_phase=mente_phase,
            participants=participants,
            tick=self.tick,
            high_ground_bpm=AMAGI_ALTITUDE,
        )
        self.seminar_records.append(rec)
        self.tick += 1
        self.session_log.append(
            f"[seminar] {seminar_type.value} → {mente_phase} participants={participants}"
        )
        return rec

    def get_role_mapping(self) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for m in self.main_members:
            if m.executive_role:
                mapping[m.ppc_role] = m.executive_role.value
        for m in self.support_members:
            if m.support_role:
                mapping[m.ppc_role] = m.support_role.value
        return mapping

    def get_session_summary(self) -> dict:
        total = len(self.main_members) + len(self.support_members)
        return {
            "main_count":          len(self.main_members),
            "support_count":       len(self.support_members),
            "total_members":       total,
            "executive_main":      EXECUTIVE_MAIN_COUNT,
            "executive_support":   EXECUTIVE_SUPPORT_COUNT,
            "executive_total":     EXECUTIVE_TOTAL,
            "ibm_node_id":         self.ibm_node.node_id if self.ibm_node else None,
            "ibm_region":          IBM_REGION,
            "amagi_altitude_m":    AMAGI_ALTITUDE,
            "network_nodes":       len(self.network_nodes),
            "seminars_run":        len(self.seminar_records),
            "role_mapping":        self.get_role_mapping(),
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":       SPEC_REV,
            "rev":            CURRENT_REV,
            "session_id":     self.session_id,
            "tick":           self.tick,
            "session_summary": self.get_session_summary(),
            "main_members":   [m.to_dict() for m in self.main_members],
            "support_members": [m.to_dict() for m in self.support_members],
            "network_nodes":  [n.to_dict() for n in self.network_nodes],
            "seminar_records": [s.to_dict() for s in self.seminar_records],
            "session_log":    self.session_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_executive_mode_session(
    session_id: str = "exec-mode-default",
) -> AmagiExecutiveModeSession:
    s = AmagiExecutiveModeSession(session_id=session_id)

    # ── IBM QPU Node 登録 ─────────────────────────────────────────────────────
    s.register_ibm_node()

    # ── 10 Main Executives (ベビーフェイス + ナイトサファリ) ──────────────────
    s.assign_executive("Player_CameramanJr", "CAMERAMAN_JR", team="BABYFACE")
    s.assign_executive("Player_N",           "N",            team="BABYFACE")
    s.assign_executive("Player_Activist",    "ACTIVIST",     team="BABYFACE")
    s.assign_executive("Player_SuperMetal",  "SUPER_METAL",  team="BABYFACE")
    s.assign_executive("Player_HoneyBunny",  "HONEY_BUNNY",  team="BABYFACE")
    s.assign_executive("Player_Kiral",       "KIRAL",        team="NIGHT_SAFARI")
    s.assign_executive("Player_KiralClone",  "KIRAL_CLONE",  team="NIGHT_SAFARI")
    s.assign_executive("Player_SuperNinja",  "SUPER_NINJA",  team="NIGHT_SAFARI")
    s.assign_executive("Player_PhantomSpy",  "PHANTOM_SPY",  team="NIGHT_SAFARI")
    s.assign_executive("Player_VpOps",       "VP_OPS_SEAT",  team="NEUTRAL")

    # ── 6 Support Members (第三陣営 + ZKP オブザーバー) ──────────────────────
    s.assign_support("Player_Mello",    "MELLO",      team="THIRD_PARTY")
    s.assign_support("Player_Love",     "LOVE",       team="THIRD_PARTY")
    s.assign_support("Player_Analyst",  "ANALYST_1",  team="NEUTRAL")
    s.assign_support("Player_Coord",    "COORD_1",    team="NEUTRAL")
    s.assign_support("Player_Researcher","RESEARCH_1", team="NEUTRAL")
    s.assign_support("Player_ZkpObs",   "ZKP_OBS",    team="NEUTRAL")

    # ── 3 Seminar Types (天城コンセプト → PPC/MENTE マッピング) ──────────────
    s.run_seminar(SeminarType.CORPORATE_TRANSFORMATION, participants=16)  # 企業変革
    s.run_seminar(SeminarType.INDUSTRY_SPECIFIC,        participants=10)  # 業種別
    s.run_seminar(SeminarType.INDIVIDUAL,               participants=4)   # 個別

    s.session_log.append(
        f"[init] executive mode ready — "
        f"main={len(s.main_members)} support={len(s.support_members)} "
        f"total={len(s.main_members)+len(s.support_members)} "
        f"ibm_node={IBM_NODE_ID} seminars={len(s.seminar_records)}"
    )
    return s
