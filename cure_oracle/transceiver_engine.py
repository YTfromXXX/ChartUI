"""cure_oracle/transceiver_engine.py — Transceiver Network Engine.

cure-{era}-r29 — B地点第三十二画面 (Phase AK)

トランシーバー通信システム:
  カメラマンJr. ↔ activist: 最初から互いの正体を把握、密かに連絡を取り合える
  スーパーニンジャ → キラール: トランシーバーでキラと連携
  N（ニア）: SPKの尾行でチャンネル発見・メッセージ傍受
  怪盗スパイ: 情報攪乱 (ノイズ送信)
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 29
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

INTERCEPTION_RISK_BASE: float = 0.15   # 傍受リスク基本値
TRANSCEIVER_RANGE: int        = 5      # トランシーバー有効セル半径
SPK_INTERCEPT_RANGE: int      = 3      # N SPK傍受有効範囲
MAX_CHANNEL_MESSAGES: int     = 10     # チャンネルあたりの最大メッセージ数
NOISE_DISRUPTION_RANGE: int   = 2      # 怪盗スパイ ノイズ攪乱範囲


# ── enums ─────────────────────────────────────────────────────────────────────

class ChannelType(str, Enum):
    SECURE    = "SECURE"     # カメラマンJr. ↔ activist 専用回線
    OPEN      = "OPEN"       # 傍受リスク高
    ENCRYPTED = "ENCRYPTED"  # スーパーニンジャ ↔ キラール 暗号化


class MessageStatus(str, Enum):
    DELIVERED   = "DELIVERED"
    INTERCEPTED = "INTERCEPTED"   # N SPK により傍受
    BLOCKED     = "BLOCKED"       # 怪盗スパイ ノイズで遮断
    PENDING     = "PENDING"


class AlliancePair(str, Enum):
    CAMERAMAN_ACTIVIST  = "CAMERAMAN_ACTIVIST"    # ベビーフェイス内部連絡
    SUPER_NINJA_KIRAL   = "SUPER_NINJA_KIRAL"     # ナイトサファリ工作員連携
    N_ACTIVIST          = "N_ACTIVIST"            # N ↔ activist トランシーバー三角
    PHANTOM_SPY_KIRAL   = "PHANTOM_SPY_KIRAL"     # 怪盗スパイ情報線


class DisruptionType(str, Enum):
    NOISE_INJECT  = "NOISE_INJECT"   # ノイズ注入
    SIGNAL_BLOCK  = "SIGNAL_BLOCK"   # 信号遮断
    DECOY_SIGNAL  = "DECOY_SIGNAL"   # 偽信号送信


# ── TransceiverChannel ────────────────────────────────────────────────────────

@dataclass
class TransceiverChannel:
    channel_id:    str
    pair:          AlliancePair
    sender_id:     str
    receiver_id:   str
    channel_type:  ChannelType
    is_discovered: bool = False
    discovered_by: Optional[str] = None
    tick_opened:   int  = 0
    message_count: int  = 0

    def to_dict(self) -> dict:
        return {
            "channel_id":    self.channel_id,
            "pair":          self.pair.value,
            "sender_id":     self.sender_id,
            "receiver_id":   self.receiver_id,
            "channel_type":  self.channel_type.value,
            "is_discovered": self.is_discovered,
            "discovered_by": self.discovered_by,
            "tick_opened":   self.tick_opened,
            "message_count": self.message_count,
        }


# ── TransceiverMessage ────────────────────────────────────────────────────────

@dataclass
class TransceiverMessage:
    msg_id:       str
    channel_id:   str
    sender_id:    str
    sender_role:  str
    content_hash: str    # SHA-256 of content — never store plaintext
    status:       MessageStatus
    tick:         int
    notes:        str = ""

    def is_safe(self) -> bool:
        return self.status == MessageStatus.DELIVERED

    def to_dict(self) -> dict:
        return {
            "msg_id":       self.msg_id,
            "channel_id":   self.channel_id,
            "sender_id":    self.sender_id,
            "sender_role":  self.sender_role,
            "content_hash": self.content_hash,
            "status":       self.status.value,
            "is_safe":      self.is_safe(),
            "tick":         self.tick,
            "notes":        self.notes,
        }


# ── InterceptionRecord ────────────────────────────────────────────────────────

@dataclass
class InterceptionRecord:
    record_id:      str
    interceptor_id: str    # N（ニア）
    interceptor_role: str
    channel_id:     str
    message_id:     str
    spk_range_used: int
    tick:           int
    notes:          str = ""

    def to_dict(self) -> dict:
        return {
            "record_id":       self.record_id,
            "interceptor_id":  self.interceptor_id,
            "interceptor_role": self.interceptor_role,
            "channel_id":      self.channel_id,
            "message_id":      self.message_id,
            "spk_range_used":  self.spk_range_used,
            "tick":            self.tick,
            "notes":           self.notes,
        }


# ── DisruptionRecord ──────────────────────────────────────────────────────────

@dataclass
class DisruptionRecord:
    disruption_id:   str
    disruptor_id:    str    # 怪盗スパイ
    disruptor_role:  str
    target_channel:  str
    disruption_type: DisruptionType
    messages_blocked: int
    tick:            int
    notes:           str = ""

    def to_dict(self) -> dict:
        return {
            "disruption_id":   self.disruption_id,
            "disruptor_id":    self.disruptor_id,
            "disruptor_role":  self.disruptor_role,
            "target_channel":  self.target_channel,
            "disruption_type": self.disruption_type.value,
            "messages_blocked": self.messages_blocked,
            "tick":            self.tick,
            "notes":           self.notes,
        }


# ── TransceiverSession ────────────────────────────────────────────────────────

@dataclass
class TransceiverSession:
    session_id:        str
    channels:          list[TransceiverChannel]  = field(default_factory=list)
    messages:          list[TransceiverMessage]  = field(default_factory=list)
    interceptions:     list[InterceptionRecord]  = field(default_factory=list)
    disruptions:       list[DisruptionRecord]    = field(default_factory=list)
    tick:              int                       = 0
    session_log:       list[str]                = field(default_factory=list)

    def _make_id(self, prefix: str, *parts: str) -> str:
        return hashlib.sha256(
            f"{self.session_id}:{prefix}:{':'.join(parts)}:{self.tick}".encode()
        ).hexdigest()[:8]

    def _hash_content(self, content: str) -> str:
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def open_channel(
        self,
        pair: AlliancePair,
        sender_id: str,
        sender_role: str,
        receiver_id: str,
        channel_type: ChannelType,
    ) -> TransceiverChannel:
        ch = TransceiverChannel(
            channel_id=self._make_id("ch", sender_id, receiver_id),
            pair=pair,
            sender_id=sender_id,
            receiver_id=receiver_id,
            channel_type=channel_type,
            tick_opened=self.tick,
        )
        self.channels.append(ch)
        self.session_log.append(
            f"[channel] {sender_role}/{sender_id} → {receiver_id} "
            f"pair={pair.value} type={channel_type.value}"
        )
        return ch

    def send_message(
        self,
        channel_id: str,
        sender_id: str,
        sender_role: str,
        content: str,
        status: MessageStatus = MessageStatus.DELIVERED,
    ) -> TransceiverMessage:
        ch = next((c for c in self.channels if c.channel_id == channel_id), None)
        if ch is not None:
            if ch.message_count >= MAX_CHANNEL_MESSAGES:
                status = MessageStatus.BLOCKED
            else:
                ch.message_count += 1
        msg = TransceiverMessage(
            msg_id=self._make_id("msg", channel_id, sender_id),
            channel_id=channel_id,
            sender_id=sender_id,
            sender_role=sender_role,
            content_hash=self._hash_content(content),
            status=status,
            tick=self.tick,
            notes=f"{sender_role}→チャンネル送信",
        )
        self.messages.append(msg)
        self.session_log.append(
            f"[msg] {sender_id}/{sender_role} ch={channel_id[:6]} "
            f"status={status.value}"
        )
        return msg

    def intercept_message(
        self,
        interceptor_id: str,
        interceptor_role: str,
        message_id: str,
        spk_range_used: int,
    ) -> Optional[InterceptionRecord]:
        """N（ニア）SPK傍受 — SPK_INTERCEPT_RANGE内のみ成功."""
        if spk_range_used > SPK_INTERCEPT_RANGE:
            self.session_log.append(
                f"[intercept] {interceptor_id}: range={spk_range_used} > "
                f"SPK_INTERCEPT_RANGE={SPK_INTERCEPT_RANGE} — failed"
            )
            return None
        msg = next((m for m in self.messages if m.msg_id == message_id), None)
        if msg is None:
            return None
        msg.status = MessageStatus.INTERCEPTED
        channel_id = msg.channel_id
        ch = next((c for c in self.channels if c.channel_id == channel_id), None)
        if ch and not ch.is_discovered:
            ch.is_discovered = True
            ch.discovered_by = interceptor_id
        rec = InterceptionRecord(
            record_id=self._make_id("int", interceptor_id, message_id),
            interceptor_id=interceptor_id,
            interceptor_role=interceptor_role,
            channel_id=channel_id,
            message_id=message_id,
            spk_range_used=spk_range_used,
            tick=self.tick,
            notes="SPKの尾行による傍受",
        )
        self.interceptions.append(rec)
        self.session_log.append(
            f"[intercept] {interceptor_id}/{interceptor_role} "
            f"msg={message_id[:6]} range={spk_range_used} — INTERCEPTED"
        )
        return rec

    def disrupt_channel(
        self,
        disruptor_id: str,
        disruptor_role: str,
        channel_id: str,
        disruption_type: DisruptionType,
    ) -> DisruptionRecord:
        """怪盗スパイ: チャンネルへのノイズ注入・信号遮断."""
        # Mark pending messages in this channel as BLOCKED
        blocked = 0
        for msg in self.messages:
            if msg.channel_id == channel_id and msg.status == MessageStatus.PENDING:
                msg.status = MessageStatus.BLOCKED
                blocked += 1
        rec = DisruptionRecord(
            disruption_id=self._make_id("dis", disruptor_id, channel_id),
            disruptor_id=disruptor_id,
            disruptor_role=disruptor_role,
            target_channel=channel_id,
            disruption_type=disruption_type,
            messages_blocked=blocked,
            tick=self.tick,
            notes="怪盗スパイ: 情報攪乱",
        )
        self.disruptions.append(rec)
        self.session_log.append(
            f"[disrupt] {disruptor_id}/{disruptor_role} ch={channel_id[:6]} "
            f"type={disruption_type.value} blocked={blocked}"
        )
        return rec

    def discover_channel(
        self,
        discoverer_id: str,
        channel_id: str,
    ) -> bool:
        ch = next((c for c in self.channels if c.channel_id == channel_id), None)
        if ch is None:
            return False
        ch.is_discovered = True
        ch.discovered_by = discoverer_id
        self.session_log.append(
            f"[discover] {discoverer_id} discovered channel {channel_id[:6]}"
        )
        return True

    def get_session_summary(self) -> dict:
        total_msgs = len(self.messages)
        delivered = sum(1 for m in self.messages if m.status == MessageStatus.DELIVERED)
        intercepted = sum(1 for m in self.messages if m.status == MessageStatus.INTERCEPTED)
        blocked = sum(1 for m in self.messages if m.status == MessageStatus.BLOCKED)
        discovered = sum(1 for c in self.channels if c.is_discovered)
        return {
            "total_channels":       len(self.channels),
            "discovered_channels":  discovered,
            "total_messages":       total_msgs,
            "delivered_messages":   delivered,
            "intercepted_messages": intercepted,
            "blocked_messages":     blocked,
            "total_interceptions":  len(self.interceptions),
            "total_disruptions":    len(self.disruptions),
            "transceiver_range":    TRANSCEIVER_RANGE,
            "spk_intercept_range":  SPK_INTERCEPT_RANGE,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":       SPEC_REV,
            "rev":            CURRENT_REV,
            "session_id":     self.session_id,
            "tick":           self.tick,
            "session_summary": self.get_session_summary(),
            "channels":       [c.to_dict() for c in self.channels],
            "messages":       [m.to_dict() for m in self.messages],
            "interceptions":  [i.to_dict() for i in self.interceptions],
            "disruptions":    [d.to_dict() for d in self.disruptions],
            "session_log":    self.session_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_transceiver_session(
    session_id: str = "transceiver-default",
) -> TransceiverSession:
    s = TransceiverSession(session_id=session_id)

    # ── チャンネル1: カメラマンJr. ↔ activist (SECURE — 最初から正体把握) ─────
    s.tick = 0
    ch1 = s.open_channel(
        pair=AlliancePair.CAMERAMAN_ACTIVIST,
        sender_id="Player_CameramanJr",
        sender_role="CAMERAMAN_JR",
        receiver_id="Player_Activist",
        channel_type=ChannelType.SECURE,
    )

    # ── チャンネル2: スーパーニンジャ ↔ キラール (ENCRYPTED) ─────────────────
    ch2 = s.open_channel(
        pair=AlliancePair.SUPER_NINJA_KIRAL,
        sender_id="Player_SuperNinja",
        sender_role="SUPER_NINJA",
        receiver_id="Player_Kiral",
        channel_type=ChannelType.ENCRYPTED,
    )

    # ── メッセージ送信: カメラマンJr. → activist (SECURE チャンネル) ───────────
    s.tick = 1
    msg1 = s.send_message(ch1.channel_id, "Player_CameramanJr", "CAMERAMAN_JR",
                          "捜査員配置完了、第3グリッドへ移動を指示",
                          MessageStatus.DELIVERED)
    msg2 = s.send_message(ch1.channel_id, "Player_Activist", "ACTIVIST",
                          "了解、監視カメラ起動確認",
                          MessageStatus.DELIVERED)

    # ── メッセージ送信: スーパーニンジャ → キラール (ENCRYPTED) ─────────────
    s.tick = 2
    msg3 = s.send_message(ch2.channel_id, "Player_SuperNinja", "SUPER_NINJA",
                          "身分証奪取完了、座標送信",
                          MessageStatus.DELIVERED)

    # ── N（ニア）: SPK傍受 — スーパーニンジャ → キラール のメッセージを傍受 ───
    s.tick = 3
    s.intercept_message(
        interceptor_id="Player_N",
        interceptor_role="N",
        message_id=msg3.msg_id,
        spk_range_used=2,   # range ≤ SPK_INTERCEPT_RANGE=3 → SUCCESS
    )

    # ── 怪盗スパイ: チャンネル1へノイズ注入 ─────────────────────────────────
    # Send a PENDING message first, then disrupt it
    s.tick = 4
    msg4 = s.send_message(ch1.channel_id, "Player_CameramanJr", "CAMERAMAN_JR",
                          "緊急指示送信",
                          MessageStatus.PENDING)
    s.disrupt_channel(
        disruptor_id="Player_PhantomSpy",
        disruptor_role="PHANTOM_SPY",
        channel_id=ch1.channel_id,
        disruption_type=DisruptionType.NOISE_INJECT,
    )

    s.session_log.append(
        f"[init] transceiver session ready — "
        f"channels={len(s.channels)} messages={len(s.messages)} "
        f"interceptions={len(s.interceptions)} disruptions={len(s.disruptions)}"
    )
    return s
