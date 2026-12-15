"""cure_oracle/amagi_qpu_node_engine.py — Amagi QPU Node Engine.

cure-{era}-r37 — B地点第四十画面 (Phase AS)
IBM量子ネットワーク↔天城ホームステッド地理的対応.

QPU Node AMA-820 (AMAgi+標高820m) ← → IBM Quantum Network ハンドシェイク →
天城エグゼクティブ・モード 10+6 プレイヤー → 量子回路実行.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 37
SPEC_REV: str = "cure-{era}-r37"

AMAGI_QPU_NODE: str = "AMA-820"         # QPUノードID: AMAgi + 820m
AMAGI_ALTITUDE: int = 820               # 標高820m
AMAGI_LATITUDE: float = 34.9139        # 伊豆天城山 緯度
AMAGI_LONGITUDE: float = 139.0133      # 伊豆天城山 経度
IBM_QUANTUM_HUB: str = "ibm-q-amagi"  # IBM Quantum Networkハブ名
MAX_SHOTS_AMAGI: int = 820             # 標高→最大ショット数
EXECUTIVE_REGULAR_COUNT: int = 10     # 天城エグゼクティブ・モード 通常プレイヤー数
EXECUTIVE_EXEC_COUNT: int = 6         # 天城エグゼクティブ・モード エグゼクティブ数
EXECUTIVE_TOTAL: int = EXECUTIVE_REGULAR_COUNT + EXECUTIVE_EXEC_COUNT  # 16
ENTANGLEMENT_DEPTH_S4: int = 4        # S4四天王ゾーン量子エンタングルメント深度
S4_Q_MIN: float = 0.75               # 四天王ゾーン下限


# ── enums ─────────────────────────────────────────────────────────────────────

class QpuNodeType(str, Enum):
    AMA_820 = "AMA_820"       # 天城専用ノード（標高820m）
    STANDARD = "STANDARD"     # 標準IBMノード
    BACKUP = "BACKUP"         # バックアップノード


class CircuitPhase(str, Enum):
    INITIALIZATION = "INITIALIZATION"   # 初期化フェイズ
    ENTANGLEMENT = "ENTANGLEMENT"       # エンタングルメント（四天王連携）
    MEASUREMENT = "MEASUREMENT"         # 測定フェイズ
    COLLAPSE = "COLLAPSE"              # 波形収束（判定確定）


class NetworkStatus(str, Enum):
    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"
    HANDSHAKING = "HANDSHAKING"
    ERROR = "ERROR"


class AmagiQpuMode(str, Enum):
    EXECUTIVE_10_6 = "EXECUTIVE_10_6"   # 天城エグゼクティブ・モード（10+6）
    STANDARD_5_5 = "STANDARD_5_5"       # 標準5v5モード
    RESEARCH = "RESEARCH"               # 研究モード


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class QpuNodeRecord:
    node_id: str
    node_type: QpuNodeType
    altitude: int
    latitude: float
    longitude: float
    status: NetworkStatus
    tick: int

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "node_type": self.node_type.value,
            "altitude": self.altitude,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "status": self.status.value,
            "tick": self.tick,
        }


@dataclass
class NetworkHandshake:
    handshake_id: str
    hub_name: str
    node_id: str
    status: NetworkStatus
    tick: int

    def to_dict(self) -> dict:
        return {
            "handshake_id": self.handshake_id,
            "hub_name": self.hub_name,
            "node_id": self.node_id,
            "status": self.status.value,
            "tick": self.tick,
        }


@dataclass
class AmagiCircuitRun:
    run_id: str
    node_id: str
    phase: CircuitPhase
    shots: int
    q_value: float
    amagi_bonus: float    # 高地ボーナス適用後
    tick: int

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "node_id": self.node_id,
            "phase": self.phase.value,
            "shots": self.shots,
            "q_value": self.q_value,
            "amagi_bonus": self.amagi_bonus,
            "tick": self.tick,
        }


@dataclass
class ExecutivePlayerRecord:
    player_id: str
    ppc_role: str
    executive_role: str
    slot: int              # 1-16 (1-10: 通常, 11-16: エグゼクティブ)
    q_value: float
    is_executive: bool     # slot > EXECUTIVE_REGULAR_COUNT
    tick: int

    @property
    def is_s4(self) -> bool:
        return self.q_value >= S4_Q_MIN

    def to_dict(self) -> dict:
        return {
            "player_id": self.player_id,
            "ppc_role": self.ppc_role,
            "executive_role": self.executive_role,
            "slot": self.slot,
            "q_value": self.q_value,
            "is_executive": self.is_executive,
            "is_s4": self.is_s4,
            "tick": self.tick,
        }


@dataclass
class AmagiQpuResult:
    result_id: str
    run_id: str
    outcome_q: float       # 測定後 q 値
    mente_contribution: float   # MENTE スコアへの貢献
    is_decisive: bool      # outcome_q >= S4_Q_MIN
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "run_id": self.run_id,
            "outcome_q": self.outcome_q,
            "mente_contribution": self.mente_contribution,
            "is_decisive": self.is_decisive,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class AmagiQpuNodeSession:
    """IBM量子ネットワーク↔天城QPUノードセッション."""

    def __init__(self, session_id: str, mode: AmagiQpuMode = AmagiQpuMode.EXECUTIVE_10_6) -> None:
        self.session_id = session_id
        self.mode = mode
        self.tick: int = 0
        self.nodes: list[QpuNodeRecord] = []
        self.handshakes: list[NetworkHandshake] = []
        self.circuit_runs: list[AmagiCircuitRun] = []
        self.executive_players: list[ExecutivePlayerRecord] = []
        self.results: list[AmagiQpuResult] = []
        self._log: list[str] = []
        self._run_map: dict[str, AmagiCircuitRun] = {}

    def register_node(
        self,
        node_type: QpuNodeType,
        altitude: int,
        latitude: float,
        longitude: float,
    ) -> QpuNodeRecord:
        """QPUノードを登録する."""
        node_id = f"{AMAGI_QPU_NODE}-{len(self.nodes):02d}"
        rec = QpuNodeRecord(
            node_id=node_id,
            node_type=node_type,
            altitude=altitude,
            latitude=latitude,
            longitude=longitude,
            status=NetworkStatus.DISCONNECTED,
            tick=self.tick,
        )
        self.nodes.append(rec)
        self._log.append(
            f"[tick={self.tick}] NODE {node_id} type={node_type.value} "
            f"alt={altitude}m ({latitude:.4f},{longitude:.4f})"
        )
        self.tick += 1
        return rec

    def handshake(self, hub_name: str, node_id: str) -> NetworkHandshake:
        """IBM Quantum Networkとハンドシェイクを行う."""
        hs = NetworkHandshake(
            handshake_id=str(uuid.uuid4()),
            hub_name=hub_name,
            node_id=node_id,
            status=NetworkStatus.CONNECTED,
            tick=self.tick,
        )
        self.handshakes.append(hs)
        # ノードのステータスを CONNECTED に更新
        for n in self.nodes:
            if n.node_id == node_id:
                n.status = NetworkStatus.CONNECTED
        self._log.append(
            f"[tick={self.tick}] HANDSHAKE hub={hub_name} node={node_id} "
            f"status={NetworkStatus.CONNECTED.value}"
        )
        self.tick += 1
        return hs

    def run_circuit(
        self,
        node_id: str,
        phase: CircuitPhase,
        shots: int,
        q_value: float,
    ) -> AmagiCircuitRun:
        """量子回路を実行する（高地ボーナス適用）."""
        shots = min(shots, MAX_SHOTS_AMAGI)
        amagi_bonus = round(q_value * (AMAGI_ALTITUDE / 1000), 6)  # q × 0.820
        run = AmagiCircuitRun(
            run_id=str(uuid.uuid4()),
            node_id=node_id,
            phase=phase,
            shots=shots,
            q_value=q_value,
            amagi_bonus=amagi_bonus,
            tick=self.tick,
        )
        self.circuit_runs.append(run)
        self._run_map[run.run_id] = run
        self._log.append(
            f"[tick={self.tick}] CIRCUIT {phase.value} shots={shots} "
            f"q={q_value:.3f} bonus={amagi_bonus:.6f}"
        )
        self.tick += 1
        return run

    def add_executive_player(
        self,
        player_id: str,
        ppc_role: str,
        executive_role: str,
        slot: int,
        q_value: float,
    ) -> ExecutivePlayerRecord:
        """天城エグゼクティブ・モード プレイヤーを追加する."""
        is_executive = slot > EXECUTIVE_REGULAR_COUNT
        rec = ExecutivePlayerRecord(
            player_id=player_id,
            ppc_role=ppc_role,
            executive_role=executive_role,
            slot=slot,
            q_value=q_value,
            is_executive=is_executive,
            tick=self.tick,
        )
        self.executive_players.append(rec)
        self._log.append(
            f"[tick={self.tick}] PLAYER slot={slot} {ppc_role}({executive_role}) "
            f"exec={is_executive} q={q_value:.2f}"
        )
        self.tick += 1
        return rec

    def compute_result(self, run_id: str) -> AmagiQpuResult:
        """回路実行結果を計算する."""
        run = self._run_map[run_id]
        # outcome_q: amagi_bonus を加算してクランプ
        outcome_q = min(1.0, run.q_value + run.amagi_bonus)
        mente_contribution = round(outcome_q * (AMAGI_ALTITUDE / 1000), 6)
        is_decisive = outcome_q >= S4_Q_MIN

        res = AmagiQpuResult(
            result_id=str(uuid.uuid4()),
            run_id=run_id,
            outcome_q=round(outcome_q, 6),
            mente_contribution=mente_contribution,
            is_decisive=is_decisive,
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT outcome_q={outcome_q:.6f} "
            f"mente={mente_contribution:.6f} decisive={is_decisive}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        connected = [n for n in self.nodes if n.status == NetworkStatus.CONNECTED]
        decisive = [r for r in self.results if r.is_decisive]
        exec_players = [p for p in self.executive_players if p.is_executive]
        s4_players = [p for p in self.executive_players if p.is_s4]
        return {
            "total_nodes": len(self.nodes),
            "connected_nodes": len(connected),
            "handshakes": len(self.handshakes),
            "circuit_runs": len(self.circuit_runs),
            "total_players": len(self.executive_players),
            "executive_players": len(exec_players),
            "s4_zone_players": len(s4_players),
            "results_computed": len(self.results),
            "decisive_results": len(decisive),
            "mode": self.mode.value,
            "amagi_qpu_node": AMAGI_QPU_NODE,
            "amagi_altitude": AMAGI_ALTITUDE,
            "max_shots": MAX_SHOTS_AMAGI,
            "executive_total": EXECUTIVE_TOTAL,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "mode": self.mode.value,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "nodes": [n.to_dict() for n in self.nodes],
            "handshakes": [h.to_dict() for h in self.handshakes],
            "circuit_runs": [r.to_dict() for r in self.circuit_runs],
            "executive_players": [p.to_dict() for p in self.executive_players],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_amagi_qpu_node_session(
    session_id: str = "amagi-qpu-default",
) -> AmagiQpuNodeSession:
    """
    Default 天城QPUノード/エグゼクティブ・モードセッション.

    tick=0: AMA-820ノード登録 (alt=820m, lat=34.9139, lon=139.0133)
    tick=1: ibm-q-amagiハブとハンドシェイク → CONNECTED
    tick=2〜4: 量子回路実行×3
      INITIALIZATION(shots=100,q=0.50)
      ENTANGLEMENT(shots=820,q=0.70)
      MEASUREMENT(shots=820,q=0.82)
    tick=5〜20: 天城エグゼクティブ・モード 10+6 プレイヤー追加
      slot1-10: 通常プレイヤー (is_executive=False)
      slot11-16: エグゼクティブ (is_executive=True)
    tick=21〜22: 結果計算×2 (ENTANGLEMENT/MEASUREMENT)
    Summary: nodes=1, connected=1, circuit_runs=3, players=16(10+6),
             s4_zone_players=2(q≥0.75), decisive_results=1
    """
    s = AmagiQpuNodeSession(session_id=session_id, mode=AmagiQpuMode.EXECUTIVE_10_6)

    # tick=0: ノード登録
    node = s.register_node(
        QpuNodeType.AMA_820, AMAGI_ALTITUDE, AMAGI_LATITUDE, AMAGI_LONGITUDE,
    )

    # tick=1: IBM Quantum Networkハンドシェイク
    s.handshake(IBM_QUANTUM_HUB, node.node_id)

    # tick=2〜4: 量子回路実行
    r_init = s.run_circuit(node.node_id, CircuitPhase.INITIALIZATION, 100, 0.50)
    r_entangle = s.run_circuit(node.node_id, CircuitPhase.ENTANGLEMENT, 820, 0.70)
    r_measure = s.run_circuit(node.node_id, CircuitPhase.MEASUREMENT, 820, 0.82)

    # tick=5〜14: 通常プレイヤー slot1〜10
    regular_players = [
        ("Player_CameramanJr", "CAMERAMAN_JR", "CEO",    1, 0.55),
        ("Player_N",           "N",            "CTO",    2, 0.60),
        ("Player_Activist",    "ACTIVIST",     "VP",     3, 0.45),
        ("Player_SuperMetal",  "SUPER_METAL",  "CFO",    4, 0.50),
        ("Player_HoneyBunny",  "HONEY_BUNNY",  "COO",    5, 0.48),
        ("Player_Kiral",       "KIRAL",        "CMO",    6, 0.82),
        ("Player_KiralClone",  "KIRAL_CLONE",  "SHADOW", 7, 0.65),
        ("Player_SuperNinja",  "SUPER_NINJA",  "OPS",    8, 0.52),
        ("Player_PhantomSpy",  "PHANTOM_SPY",  "INT",    9, 0.47),
        ("Player_Mello",       "MELLO",        "THIRD", 10, 0.40),
    ]
    for pid, ppc, exec_role, slot, q in regular_players:
        s.add_executive_player(pid, ppc, exec_role, slot, q)

    # tick=15〜20: エグゼクティブ slot11〜16（本家ネットワーク仕様）
    executive_players = [
        ("Exec_Alpha",   "CAMERAMAN_JR", "CHAIRMAN",  11, 0.78),
        ("Exec_Beta",    "N",            "BOARD_CEO", 12, 0.76),
        ("Exec_Gamma",   "KIRAL",        "BOARD_CMO", 13, 0.80),
        ("Exec_Delta",   "SUPER_METAL",  "ADVISOR_A", 14, 0.68),
        ("Exec_Epsilon", "HONEY_BUNNY",  "ADVISOR_B", 15, 0.62),
        ("Exec_Zeta",    "ACTIVIST",     "ADVISOR_C", 16, 0.58),
    ]
    for pid, ppc, exec_role, slot, q in executive_players:
        s.add_executive_player(pid, ppc, exec_role, slot, q)

    # tick=21〜22: 結果計算 (ENTANGLEMENTとMEASUREMENTのみ)
    s.compute_result(r_entangle.run_id)
    s.compute_result(r_measure.run_id)

    return s
