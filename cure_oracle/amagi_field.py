"""cure_oracle/amagi_field.py — Amagi Homestead Field Simulation.

CURRENT_REV = 16 — B地点第十九画面 (Phase X)

Quest execution order: B → A → C

  B. 80室シングルルーム → Kubernetes Pod クラスター設計
     AmagiPod: pod_name / platform / privilege_level / is_compromised
     AmagiSession.get_cluster_status() → Pod群のデプロイ状態マップ
     DeploymentStage: BLUE → GREEN → SWITCHED (Blue-Green デプロイ)

  A. X-Kira（魅上）寝返り能力 × ゼロトラスト防御
     PrivilegeLevel: KIRA_ESCALATED = 99（権限昇格攻撃）
     AmagiSession.verify_role_zero_trust() → 昇格検出・失効処理
     ZeroTrustResult: risk / mitigation / policy_applied

  C. パケット改ざんチーターとの最終決戦
     PacketCaptureEntry: POSITION_INJECTION / REPLAY_ATTACK / TIMING_HACK
     AmagiSession.inject_packet() → ログ記録
     AmagiSession.analyze_packet_log() → 改ざん率・判定

Field constants (from IBM Amagi Homestead brochure)
---------------------------------------------------
  ALTITUDE_M      = 820          (標高820m)
  ALTITUDE_BONUS  = 0.820        (天城フィールド investigation ボーナス係数)
  TOTAL_ROOMS     = 80           (宿泊室数 → Kubernetes Pod 数)
  MAX_PLAYERS     = 10           (本家ネットワーク仕様: 10プレイヤー)
  MAX_SPECTATORS  = 6            (観戦枠: 6)
  GRID_SIDE       = 21           (21,000坪 → 21×21 盤面グリッド)
  SEED_YEAR       = 1968         (設立年 → 乱数シード候補)
  BPM_ALTITUDE    = 820          (天城専用 .hdna BPM)

GLSL shader metadata (amagi_visual_effects.glsl の Python 記述子)
-----------------------------------------------------------------
  VisualEffectMode.DOLLAR_BILL_DISTRACTION  → Near の「ドル札かく乱」
  VisualEffectMode.SURVEILLANCE_CAMERA      → L の「監視カメラ」
"""

from __future__ import annotations

import hashlib
import math
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV:     int   = 16
SPEC_REV:        str   = "1.0"
ALTITUDE_M:      int   = 820
ALTITUDE_BONUS:  float = ALTITUDE_M / 1000.0   # 0.820
TOTAL_ROOMS:     int   = 80
MAX_PLAYERS:     int   = 10
MAX_SPECTATORS:  int   = 6
GRID_SIDE:       int   = 21        # 21,000坪 → 21×21 盤面
SEED_YEAR:       int   = 1968
BPM_ALTITUDE:    int   = 820       # 天城専用 .hdna BPM


# ── enums ─────────────────────────────────────────────────────────────────────

class AmagiArea(str, Enum):
    ENTRANCE            = "ENTRANCE"            # JR伊東→送迎バス（チュートリアル）
    LOBBY_OBSERVATORY   = "LOBBY_OBSERVATORY"   # 富士山ビュー（視覚エフェクト検証）
    SEMINAR_HALL        = "SEMINAR_HALL"        # 大研修室（CI/CD Blueデプロイ）
    INDIVIDUAL_LOUNGE   = "INDIVIDUAL_LOUNGE"   # 個別ラウンジ（クロスプレイ設定）


class Platform(str, Enum):
    PS5     = "PS5"
    PS4     = "PS4"
    STEAM   = "STEAM"
    UNKNOWN = "UNKNOWN"


class VisualEffectMode(int, Enum):
    NONE                     = 0
    DOLLAR_BILL_DISTRACTION  = 1   # Near: 紙幣パーティクルで視界遮蔽
    SURVEILLANCE_CAMERA      = 2   # L: スキャンライン + グリーン色調


class DeploymentStage(str, Enum):
    BLUE     = "BLUE"       # 旧バージョン稼働中
    GREEN    = "GREEN"      # 新役職搭載サーバー起動中（裏側）
    SWITCHED = "SWITCHED"   # トラフィック切替完了（無停止）


# ── Quest A: Zero-Trust privilege levels ──────────────────────────────────────

class PrivilegeLevel(int, Enum):
    GUEST            = 0
    USER             = 1
    OPERATOR         = 2
    ADMIN            = 3
    KIRA_ESCALATED   = 99   # X-Kira 権限昇格攻撃（Zero-Trust で阻止対象）


# ── Quest B: Pod (room) ───────────────────────────────────────────────────────

@dataclass
class AmagiPod:
    """Single room = one Kubernetes Pod (1プレイヤー = 1独立コンテナ).

    80室のシングルルーム（ユニットバス付き）が
    80個の独立 Pod として稼働する天城クラスター構成。
    """
    pod_id:          int
    player_id:       str
    platform:        Platform
    role:            str
    is_ready:        bool  = False
    privilege_level: PrivilegeLevel = PrivilegeLevel.USER
    is_compromised:  bool  = False   # X-Kira 寝返り状態

    @property
    def pod_name(self) -> str:
        return f"dn-kw-pod-{self.pod_id:03d}"

    @property
    def image_tag(self) -> str:
        """Container image tag (sha-first8 of player+role)."""
        h = hashlib.sha256(f"{self.player_id}:{self.role}".encode()).hexdigest()
        return h[:8]

    def to_dict(self) -> dict:
        return {
            "pod_id":          self.pod_id,
            "pod_name":        self.pod_name,
            "image_tag":       self.image_tag,
            "player_id":       self.player_id,
            "platform":        self.platform.value,
            "role":            self.role,
            "is_ready":        self.is_ready,
            "privilege_level": self.privilege_level.name,
            "is_compromised":  self.is_compromised,
        }


# ── Quest A: Zero-Trust result ────────────────────────────────────────────────

@dataclass
class ZeroTrustResult:
    """Result of zero-trust role verification."""
    player_id:      str
    verified:       bool
    privilege_level:str
    risk:           str    # "NONE" | "PRIVILEGE_ESCALATION" | "LATERAL_MOVE"
    mitigation:     str    # "PASS" | "REVOKE_AND_REBOOK" | "ISOLATE_POD"
    policy_applied: str
    reasoning:      str

    def to_dict(self) -> dict:
        return {
            "player_id":       self.player_id,
            "verified":        self.verified,
            "privilege_level": self.privilege_level,
            "risk":            self.risk,
            "mitigation":      self.mitigation,
            "policy_applied":  self.policy_applied,
            "reasoning":       self.reasoning,
        }


# ── Quest C: Packet capture ───────────────────────────────────────────────────

TAMPER_SIGNATURES = {
    "REPLAY_ATTACK":       "古いパケットを再送し不正行動を繰り返す",
    "POSITION_INJECTION":  "座標値を改ざんし瞬間移動・壁抜けを行う",
    "TIMING_HACK":         "タイムスタンプを偽装しロールバックを誘発する",
    "":                    "(正常パケット)",
}


@dataclass
class PacketCaptureEntry:
    """Anti-cheat packet capture log entry (Wireshark 形式アナログ)."""
    timestamp:        float
    src_player:       str
    dst_player:       str
    packet_type:      str    # "POSITION" | "ACTION" | "HEARTBEAT" | "CHAT"
    sequence_num:     int
    payload_hash:     str    # SHA-256 first 16 chars
    is_tampered:      bool
    tamper_signature: str    # キーは TAMPER_SIGNATURES 参照、正常は ""

    def to_log_line(self) -> str:
        status = "[TAMPERED]" if self.is_tampered else "[OK]     "
        sig = f" ← {self.tamper_signature}" if self.tamper_signature else ""
        return (
            f"[{self.timestamp:>10.3f}] {status} "
            f"{self.src_player}→{self.dst_player} "
            f"type={self.packet_type:<12} seq={self.sequence_num:>5} "
            f"hash={self.payload_hash[:8]}…{sig}"
        )

    def to_dict(self) -> dict:
        return {
            "timestamp":        round(self.timestamp, 3),
            "src_player":       self.src_player,
            "dst_player":       self.dst_player,
            "packet_type":      self.packet_type,
            "sequence_num":     self.sequence_num,
            "payload_hash":     self.payload_hash,
            "is_tampered":      self.is_tampered,
            "tamper_signature": self.tamper_signature,
            "log_line":         self.to_log_line(),
        }


# ── GLSL shader descriptor ────────────────────────────────────────────────────

@dataclass(frozen=True)
class GlslEffectParams:
    """GLSL shader metadata for amagi_visual_effects.glsl.

    Python-side descriptor: holds the shader uniform values and
    description so the game client can apply the effect without
    re-compiling shaders at runtime.
    """
    mode:                VisualEffectMode
    effect_name:         str
    u_effect_mode:       int
    noise_tile_scale:    float   # ドル札かく乱: fract tile count
    noise_time_factor:   float   # 時間方向速度
    billboard_threshold: float   # 紙幣マスク閾値 (> → mask)
    billboard_color:     tuple   # (R, G, B) 紙幣色
    billboard_mix:       float   # 基準色との混合比
    scanline_density:    float   # 監視カメラ: 走査線密度 (uv.y × N)
    scanline_speed:      float   # 走査線時間速度
    scanline_intensity:  float   # 走査線振幅
    vignette_outer:      float   # ビネット外縁
    vignette_inner:      float   # ビネット内縁
    description:         str

    def to_dict(self) -> dict:
        return {
            "mode":                self.mode.value,
            "effect_name":         self.effect_name,
            "u_effect_mode":       self.u_effect_mode,
            "noise_tile_scale":    self.noise_tile_scale,
            "noise_time_factor":   self.noise_time_factor,
            "billboard_threshold": self.billboard_threshold,
            "billboard_color":     list(self.billboard_color),
            "billboard_mix":       self.billboard_mix,
            "scanline_density":    self.scanline_density,
            "scanline_speed":      self.scanline_speed,
            "scanline_intensity":  self.scanline_intensity,
            "vignette_outer":      self.vignette_outer,
            "vignette_inner":      self.vignette_inner,
            "description":         self.description,
        }


_GLSL_PARAMS: dict[VisualEffectMode, GlslEffectParams] = {
    VisualEffectMode.NONE: GlslEffectParams(
        mode=VisualEffectMode.NONE,
        effect_name="NONE",
        u_effect_mode=0,
        noise_tile_scale=0.0, noise_time_factor=0.0,
        billboard_threshold=0.0, billboard_color=(0.0, 0.0, 0.0), billboard_mix=0.0,
        scanline_density=0.0, scanline_speed=0.0, scanline_intensity=0.0,
        vignette_outer=0.0, vignette_inner=0.0,
        description="エフェクトなし（基準視界）",
    ),
    VisualEffectMode.DOLLAR_BILL_DISTRACTION: GlslEffectParams(
        mode=VisualEffectMode.DOLLAR_BILL_DISTRACTION,
        effect_name="DOLLAR_BILL_DISTRACTION",
        u_effect_mode=1,
        noise_tile_scale=15.0, noise_time_factor=3.0,
        billboard_threshold=0.35, billboard_color=(0.75, 0.82, 0.72), billboard_mix=0.88,
        scanline_density=0.0, scanline_speed=0.0, scanline_intensity=0.0,
        vignette_outer=0.0, vignette_inner=0.0,
        description="Near の「ドル札かく乱」: 無数の紙幣矩形パーティクルで周囲の人物識別を阻害",
    ),
    VisualEffectMode.SURVEILLANCE_CAMERA: GlslEffectParams(
        mode=VisualEffectMode.SURVEILLANCE_CAMERA,
        effect_name="SURVEILLANCE_CAMERA",
        u_effect_mode=2,
        noise_tile_scale=0.0, noise_time_factor=0.0,
        billboard_threshold=0.0, billboard_color=(0.0, 0.0, 0.0), billboard_mix=0.0,
        scanline_density=800.0, scanline_speed=10.0, scanline_intensity=0.08,
        vignette_outer=0.8, vignette_inner=0.2,
        description="L の「監視カメラ」: スキャンライン + モノクロ緑色調 + 四隅ビネット",
    ),
}


def get_visual_effect_params(mode: VisualEffectMode) -> GlslEffectParams:
    """Return GLSL shader parameters for the given visual effect mode."""
    return _GLSL_PARAMS[mode]


# ── main session ──────────────────────────────────────────────────────────────

@dataclass
class AmagiSession:
    """Full Amagi Homestead field session.

    Integrates the three quest arenas:
      B → 80-Pod クラスター / Blue-Green デプロイ
      A → X-Kira ゼロトラスト検証
      C → パケットキャプチャ解析
    """
    session_id:              str
    current_area:            AmagiArea
    pods:                    dict[int, AmagiPod]    # pod_id → AmagiPod
    l_leader:                str                    # "L" | "N"
    kira_variant:            str                    # "KIRAL" | "X_KIRA"
    deployment_stage:        DeploymentStage
    visual_effect:           VisualEffectMode
    action_phase_duration:   int
    quest_log:               list[str]
    packet_log:              list[PacketCaptureEntry]
    altitude_bonus:          float
    tick:                    int
    _next_pod_id:            int = 1
    _next_seq:               int = 1

    # ── area navigation ───────────────────────────────────────────────────────

    def advance_to_area(self, area: AmagiArea) -> str:
        self.current_area = area
        msg = {
            AmagiArea.ENTRANCE:          "バス移動中: 装備を「カジュアルな服装」へ変更。本番タスクをサスペンド。",
            AmagiArea.LOBBY_OBSERVATORY: "ロビー展望台: 富士山・駿河湾ビューを基準フレームとして視覚エフェクト検証開始。",
            AmagiArea.SEMINAR_HALL:      "大研修室: 80Pod クラスター構成を確認。Blue-Green デプロイ準備完了。",
            AmagiArea.INDIVIDUAL_LOUNGE: "個別ラウンジ: IBM担当営業NPCとクロスプレイ設定を確定。",
        }[area]
        self.add_quest_log(f"[エリア移動] {area.value}: {msg}")
        return msg

    # ── Quest B: cluster management ───────────────────────────────────────────

    def add_pod(
        self,
        player_id: str,
        platform: Platform = Platform.UNKNOWN,
        role: str = "INVESTIGATOR",
    ) -> AmagiPod:
        """Launch a new Pod (enter a room)."""
        if self._next_pod_id > TOTAL_ROOMS:
            raise ValueError(f"Pod capacity exceeded (max {TOTAL_ROOMS})")
        pod = AmagiPod(
            pod_id=self._next_pod_id,
            player_id=player_id,
            platform=platform,
            role=role,
            is_ready=False,
        )
        self.pods[self._next_pod_id] = pod
        self._next_pod_id += 1
        return pod

    def set_pod_ready(self, pod_id: int) -> bool:
        if pod_id not in self.pods:
            return False
        self.pods[pod_id].is_ready = True
        return True

    def trigger_blue_green_switch(self) -> DeploymentStage:
        """Zero-downtime traffic switch (Green cluster has new roles)."""
        if self.deployment_stage == DeploymentStage.BLUE:
            self.deployment_stage = DeploymentStage.GREEN
            self.add_quest_log(
                "[デプロイ] Green クラスター起動: 新役職 N・Xキラ搭載サーバーを裏側で展開"
            )
        elif self.deployment_stage == DeploymentStage.GREEN:
            self.deployment_stage = DeploymentStage.SWITCHED
            self.add_quest_log(
                "[デプロイ] トラフィック切替完了: 旧マッチはドレイン、新規部屋はすべて新バージョンへ"
            )
        return self.deployment_stage

    def get_cluster_status(self) -> dict:
        """Quest B: Kubernetes Pod cluster status (80-room map)."""
        active      = sum(1 for p in self.pods.values() if p.is_ready)
        compromised = sum(1 for p in self.pods.values() if p.is_compromised)
        by_platform: dict[str, int] = {}
        for p in self.pods.values():
            by_platform[p.platform.value] = by_platform.get(p.platform.value, 0) + 1
        return {
            "total_pods":       len(self.pods),
            "active_pods":      active,
            "pending_pods":     len(self.pods) - active,
            "compromised_pods": compromised,
            "deployment_stage": self.deployment_stage.value,
            "by_platform":      by_platform,
            "altitude_bonus":   self.altitude_bonus,
            "grid_side":        GRID_SIDE,
            "max_capacity":     TOTAL_ROOMS,
            "pods":             [p.to_dict() for p in self.pods.values()],
        }

    # ── Quest A: zero-trust role verification ─────────────────────────────────

    def escalate_privilege(self, pod_id: int) -> bool:
        """Simulate X-Kira privilege escalation attack."""
        pod = self.pods.get(pod_id)
        if not pod:
            return False
        pod.privilege_level = PrivilegeLevel.KIRA_ESCALATED
        pod.is_compromised  = True
        self.add_quest_log(
            f"[アラート] {pod.player_id}（{pod.pod_name}）が権限昇格攻撃を実行"
        )
        return True

    def verify_role_zero_trust(self, player_id: str) -> ZeroTrustResult:
        """Quest A: Zero-Trust verification (X-Kira 寝返り検出).

        Policy: すべての役職変更を再検証（Trust Nothing, Verify Everything）
        """
        pod = next((p for p in self.pods.values() if p.player_id == player_id), None)
        if not pod:
            return ZeroTrustResult(
                player_id=player_id, verified=False,
                privilege_level="UNKNOWN", risk="PLAYER_NOT_FOUND",
                mitigation="DENY_ACCESS", policy_applied="ZERO_TRUST_v1",
                reasoning="プレイヤーが Pod に存在しない。入室拒否。",
            )

        is_escalated  = pod.privilege_level == PrivilegeLevel.KIRA_ESCALATED
        is_compromised = pod.is_compromised

        if is_escalated or is_compromised:
            risk       = "PRIVILEGE_ESCALATION" if is_escalated else "LATERAL_MOVE"
            mitigation = "REVOKE_AND_REBOOK"
            reasoning  = (
                f"{player_id} が KIRA_ESCALATED 権限を保持。"
                "X-Kira の寝返り能力（会議中の強制ロール変換）を検出。"
                "該当 Pod を即時分離してロールを失効・再割当て。"
            )
            # Apply mitigation: downgrade privilege
            pod.privilege_level = PrivilegeLevel.USER
            pod.is_compromised  = False
            self.add_quest_log(f"[ゼロトラスト] {player_id}: 昇格権限を失効 → USER に降格・再割当て実施")
        else:
            risk       = "NONE"
            mitigation = "PASS"
            reasoning  = f"{player_id}: 権限は {pod.privilege_level.name}。正常。"

        return ZeroTrustResult(
            player_id=player_id,
            verified=(risk == "NONE"),
            privilege_level=pod.privilege_level.name,
            risk=risk,
            mitigation=mitigation,
            policy_applied="ZERO_TRUST_v1",
            reasoning=reasoning,
        )

    # ── Quest C: packet capture & anti-cheat ──────────────────────────────────

    def inject_packet(
        self,
        src_player:       str,
        dst_player:       str,
        packet_type:      str = "POSITION",
        is_tampered:      bool = False,
        tamper_signature: str = "",
    ) -> PacketCaptureEntry:
        """Log one network packet (normal or tampered by cheater)."""
        payload_data = f"{src_player}:{dst_player}:{packet_type}:{self._next_seq}"
        h = hashlib.sha256(payload_data.encode()).hexdigest()
        entry = PacketCaptureEntry(
            timestamp        = self.tick + self._next_seq * 0.001,
            src_player       = src_player,
            dst_player       = dst_player,
            packet_type      = packet_type,
            sequence_num     = self._next_seq,
            payload_hash     = h,
            is_tampered      = is_tampered,
            tamper_signature = tamper_signature if is_tampered else "",
        )
        self._next_seq += 1
        self.packet_log.append(entry)
        if is_tampered:
            self.add_quest_log(
                f"[パケット検出] {tamper_signature}: {src_player}→{dst_player} "
                f"seq={entry.sequence_num}"
            )
        return entry

    def analyze_packet_log(self) -> dict:
        """Quest C: Anti-cheat packet capture analysis.

        Returns tamper rate, tamper type breakdown, and verdict.
        """
        total    = len(self.packet_log)
        tampered = [p for p in self.packet_log if p.is_tampered]
        tamper_types: dict[str, int] = {}
        for p in tampered:
            tamper_types[p.tamper_signature] = tamper_types.get(p.tamper_signature, 0) + 1

        tamper_rate = len(tampered) / total if total else 0.0
        verdict     = "CHEATER_DETECTED" if tampered else "CLEAN"

        if verdict == "CHEATER_DETECTED":
            self.add_quest_log(
                f"[最終決戦] チーター検出: {len(tampered)}/{total}パケット改ざん "
                f"({tamper_rate:.1%}) — {', '.join(tamper_types.keys())}"
            )

        return {
            "total_packets":  total,
            "tampered_count": len(tampered),
            "tamper_rate":    round(tamper_rate, 4),
            "clean_rate":     round(1.0 - tamper_rate, 4),
            "tamper_types":   tamper_types,
            "log_lines":      [p.to_log_line() for p in self.packet_log[-8:]],
            "verdict":        verdict,
        }

    # ── visual effects ────────────────────────────────────────────────────────

    def activate_visual_effect(self, mode: VisualEffectMode) -> GlslEffectParams:
        """Switch visual effect and return GLSL shader parameters."""
        self.visual_effect = mode
        params = get_visual_effect_params(mode)
        self.add_quest_log(f"[エフェクト] {params.effect_name}: {params.description}")
        return params

    # ── cross-play session config ─────────────────────────────────────────────

    def configure_crossplay_room(
        self,
        l_leader: str    = "N",
        kira_variant: str = "X_KIRA",
        action_phase_duration: int = 300,
    ) -> dict:
        """Individual Lounge: configure custom match room (cross-play)."""
        self.l_leader               = l_leader
        self.kira_variant           = kira_variant
        self.action_phase_duration  = action_phase_duration
        cfg = {
            "l_leader":               l_leader,
            "kira_variant":           kira_variant,
            "action_phase_duration":  action_phase_duration,
            "max_players":            MAX_PLAYERS,
            "max_spectators":         MAX_SPECTATORS,
            "crossplay_enabled":      True,
            "room_policy":            "PRIVATE_INVITE_ONLY",
        }
        self.add_quest_log(
            f"[カスタムマッチ] L陣営リーダー={l_leader} / キラ={kira_variant} "
            f"/ 行動フェイズ={action_phase_duration}s / クロスプレイ=ON"
        )
        return cfg

    # ── misc ──────────────────────────────────────────────────────────────────

    def add_quest_log(self, entry: str) -> None:
        self.quest_log.append(entry)

    def to_dict(self) -> dict:
        return {
            "spec_rev":              SPEC_REV,
            "rev":                   CURRENT_REV,
            "session_id":            self.session_id,
            "current_area":          self.current_area.value,
            "l_leader":              self.l_leader,
            "kira_variant":          self.kira_variant,
            "deployment_stage":      self.deployment_stage.value,
            "visual_effect":         self.visual_effect.value,
            "action_phase_duration": self.action_phase_duration,
            "altitude_bonus":        self.altitude_bonus,
            "bpm_altitude":          BPM_ALTITUDE,
            "tick":                  self.tick,
            "quest_log":             self.quest_log,
            "cluster_status":        self.get_cluster_status(),
            "packet_analysis":       self.analyze_packet_log(),
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_amagi_session(session_id: str = "amagi-00") -> AmagiSession:
    """Create a default Amagi Homestead session (ENTRANCE area, 3 pods)."""
    s = AmagiSession(
        session_id             = session_id,
        current_area           = AmagiArea.ENTRANCE,
        pods                   = {},
        l_leader               = "N",
        kira_variant           = "X_KIRA",
        deployment_stage       = DeploymentStage.BLUE,
        visual_effect          = VisualEffectMode.NONE,
        action_phase_duration  = 180,
        quest_log              = [],
        packet_log             = [],
        altitude_bonus         = ALTITUDE_BONUS,
        tick                   = 0,
    )
    # Seed with 3 default players across platforms
    s.add_pod("PlayerN",     Platform.PS5,   "N")
    s.add_pod("PlayerXKira", Platform.STEAM, "X_KIRA")
    s.add_pod("PlayerMello", Platform.PS4,   "MELLO")

    s.add_quest_log(
        "[QUEST START] 天城越え伝説 — プロジェクト要件定義&セキュリティ検証RPG\n"
        "装備確認: [セキュリティ研究資料] [ゲームエンジン] スロット装着完了\n"
        "目的地: 富士箱根伊豆国立公園内 標高820m「IBM 天城ホームステッド」"
    )
    return s
