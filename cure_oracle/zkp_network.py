"""cure_oracle/zkp_network.py — ZKP Role Concealment + Transceiver Network.

cure-{era}-r19 — B地点第二十二画面 (Phase AA)

Amagi Principle: 「日常とは異なる視点から物事を見る」
  - ZkpRoleCommitment: SHA-256 role-hash, verify without revealing actual role
  - TransceiverChannel: encrypted bidirectional channels (L↔activist, KIRAL↔SUPER_NINJA)
  - IdentityCard: 身分証 — issued, stolen (SUPER_NINJA), revoked
  - NSpecialAbility: SPK尾行 + ドル札かく乱 (N's two special abilities)
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 19
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

ZKP_HASH_ROUNDS: int = 8          # security parameter (SHA-256 iterations)
MAX_CHANNELS: int = 3             # max concurrent transceiver channels
AMAGI_PRINCIPLE: str = (
    "日常とは異なる視点から物事を見る"
)

PHI: float = (1 + 5 ** 0.5) / 2
MENTE_CONST: float = PHI * (2 ** 0.5)   # ≈ 2.2882


# ── enums ─────────────────────────────────────────────────────────────────────

class ZkpStatus(str, Enum):
    HIDDEN      = "HIDDEN"       # commitment known, role unknown to others
    REVEALED    = "REVEALED"     # role publicly verified
    COMPROMISED = "COMPROMISED"  # nonce leaked / identity stolen


class ChannelState(str, Enum):
    OPEN   = "OPEN"
    CLOSED = "CLOSED"
    JAMMED = "JAMMED"            # jamming_source set


class SurveillanceMode(str, Enum):
    NONE                   = "NONE"
    SPK_TAILING            = "SPK_TAILING"          # N special ability 1
    DOLLAR_BILL_DISTRACTION = "DOLLAR_BILL_DISTRACTION"  # N special ability 2


class IdentityCardState(str, Enum):
    HELD    = "HELD"      # with original owner
    STOLEN  = "STOLEN"    # thief holds it
    REVOKED = "REVOKED"   # deactivated


# ── ZKP helpers ───────────────────────────────────────────────────────────────

def _zkp_hash(role: str, nonce: str, rounds: int = ZKP_HASH_ROUNDS) -> str:
    data = f"{role}:{nonce}".encode()
    for _ in range(rounds):
        data = hashlib.sha256(data).digest()
    return hashlib.sha256(data).hexdigest()


def _nonce_hint(nonce: str) -> str:
    """Return first 4 chars of nonce SHA-256 — enough for bookkeeping, not for reversal."""
    return hashlib.sha256(nonce.encode()).hexdigest()[:4]


# ── ZkpRoleCommitment ─────────────────────────────────────────────────────────

@dataclass
class ZkpRoleCommitment:
    player_id:               str
    role_hash:               str         # _zkp_hash(role, nonce)
    nonce_hint:              str         # first 4 chars of nonce hash
    status:                  ZkpStatus = ZkpStatus.HIDDEN
    amagi_principle_applied: bool       = True
    _actual_role:            str        = field(default="", repr=False)

    def verify(self, claimed_role: str, nonce: str) -> bool:
        """Check claimed_role+nonce against commitment without exposing stored role."""
        return _zkp_hash(claimed_role, nonce) == self.role_hash

    def reveal(self, nonce: str) -> Optional[str]:
        """Reveal actual role if nonce matches; marks status REVEALED."""
        if _zkp_hash(self._actual_role, nonce) == self.role_hash:
            self.status = ZkpStatus.REVEALED
            return self._actual_role
        return None

    def compromise(self) -> None:
        self.status = ZkpStatus.COMPROMISED

    def to_dict(self) -> dict:
        return {
            "player_id":               self.player_id,
            "role_hash":               self.role_hash[:16] + "…",  # truncated for safety
            "nonce_hint":              self.nonce_hint,
            "status":                  self.status.value,
            "amagi_principle_applied": self.amagi_principle_applied,
        }


def build_commitment(player_id: str, role: str, nonce: str) -> ZkpRoleCommitment:
    h = _zkp_hash(role, nonce)
    return ZkpRoleCommitment(
        player_id=player_id,
        role_hash=h,
        nonce_hint=_nonce_hint(nonce),
        _actual_role=role,
    )


# ── TransceiverChannel ────────────────────────────────────────────────────────

@dataclass
class TransceiverMessage:
    sender:    str
    msg_hash:  str    # SHA-256 of message content (content stays private)
    tick:      int

    def to_dict(self) -> dict:
        return {
            "sender":   self.sender,
            "msg_hash": self.msg_hash[:12] + "…",
            "tick":     self.tick,
        }


@dataclass
class TransceiverChannel:
    channel_id:     str
    player_a:       str
    player_b:       str
    state:          ChannelState = ChannelState.OPEN
    messages:       list[TransceiverMessage] = field(default_factory=list)
    jamming_source: Optional[str] = None

    def send(self, sender: str, msg_content: str, tick: int = 0) -> TransceiverMessage:
        if self.state != ChannelState.OPEN:
            raise ValueError(f"Channel {self.channel_id} is {self.state.value}")
        if sender not in (self.player_a, self.player_b):
            raise ValueError(f"{sender} not in channel {self.channel_id}")
        msg_hash = hashlib.sha256(msg_content.encode()).hexdigest()
        msg = TransceiverMessage(sender=sender, msg_hash=msg_hash, tick=tick)
        self.messages.append(msg)
        return msg

    def jam(self, source_player: str) -> None:
        self.state          = ChannelState.JAMMED
        self.jamming_source = source_player

    def close(self) -> None:
        self.state = ChannelState.CLOSED

    def to_dict(self) -> dict:
        return {
            "channel_id":     self.channel_id,
            "player_a":       self.player_a,
            "player_b":       self.player_b,
            "state":          self.state.value,
            "message_count":  len(self.messages),
            "jamming_source": self.jamming_source,
            "messages":       [m.to_dict() for m in self.messages],
        }


# ── IdentityCard ──────────────────────────────────────────────────────────────

@dataclass
class IdentityCard:
    card_id:   str
    owner_id:  str
    role:      str
    state:     IdentityCardState = IdentityCardState.HELD
    holder_id: str               = ""   # current holder (may differ from owner after theft)

    def __post_init__(self) -> None:
        if not self.holder_id:
            self.holder_id = self.owner_id

    def steal(self, thief_id: str) -> None:
        if self.state == IdentityCardState.HELD:
            self.state     = IdentityCardState.STOLEN
            self.holder_id = thief_id

    def revoke(self) -> None:
        self.state = IdentityCardState.REVOKED

    def to_dict(self) -> dict:
        return {
            "card_id":  self.card_id,
            "owner_id": self.owner_id,
            "role":     self.role,
            "state":    self.state.value,
            "holder_id": self.holder_id,
        }


# ── NSpecialAbility ───────────────────────────────────────────────────────────

@dataclass
class NSpecialAbility:
    ability_type:  SurveillanceMode
    target_player: str
    activated:     bool = False
    tick:          int  = 0

    def activate(self, tick: int = 0) -> None:
        self.activated = True
        self.tick      = tick

    def to_dict(self) -> dict:
        return {
            "ability_type":  self.ability_type.value,
            "target_player": self.target_player,
            "activated":     self.activated,
            "tick":          self.tick,
        }


# ── ZkpSession ────────────────────────────────────────────────────────────────

@dataclass
class ZkpSession:
    session_id:   str
    commitments:  dict[str, ZkpRoleCommitment] = field(default_factory=dict)
    channels:     dict[str, TransceiverChannel] = field(default_factory=dict)
    identity_cards: dict[str, IdentityCard]    = field(default_factory=dict)
    n_abilities:  list[NSpecialAbility]        = field(default_factory=list)
    zkp_log:      list[str]                    = field(default_factory=list)
    tick:         int                          = 0
    _next_card:   int                          = field(default=1, repr=False)

    # ── commitments ───────────────────────────────────────────────────────────

    def commit_role(self, player_id: str, role: str, nonce: str) -> ZkpRoleCommitment:
        c = build_commitment(player_id, role, nonce)
        self.commitments[player_id] = c
        self.zkp_log.append(f"[commit] {player_id}/{role} → {c.nonce_hint}")
        return c

    def verify_role(self, player_id: str, claimed_role: str, nonce: str) -> bool:
        c = self.commitments.get(player_id)
        if c is None:
            return False
        result = c.verify(claimed_role, nonce)
        self.zkp_log.append(
            f"[verify] {player_id} claims {claimed_role}: {'PASS' if result else 'FAIL'}"
        )
        return result

    def get_zkp_summary(self) -> dict:
        total     = len(self.commitments)
        hidden    = sum(1 for c in self.commitments.values() if c.status == ZkpStatus.HIDDEN)
        revealed  = sum(1 for c in self.commitments.values() if c.status == ZkpStatus.REVEALED)
        compromised = sum(1 for c in self.commitments.values() if c.status == ZkpStatus.COMPROMISED)
        return {
            "total":        total,
            "hidden":       hidden,
            "revealed":     revealed,
            "compromised":  compromised,
            "amagi_principle": AMAGI_PRINCIPLE,
            "hash_rounds":  ZKP_HASH_ROUNDS,
        }

    # ── channels ──────────────────────────────────────────────────────────────

    def open_channel(self, player_a: str, player_b: str) -> TransceiverChannel:
        if len(self.channels) >= MAX_CHANNELS:
            raise ValueError(f"MAX_CHANNELS ({MAX_CHANNELS}) reached")
        cid = hashlib.sha256(f"{player_a}:{player_b}:{self.tick}".encode()).hexdigest()[:8]
        ch  = TransceiverChannel(channel_id=cid, player_a=player_a, player_b=player_b)
        self.channels[cid] = ch
        self.zkp_log.append(f"[channel] open {player_a}↔{player_b} id={cid}")
        return ch

    def jam_channel(self, channel_id: str, jammer: str) -> None:
        ch = self.channels.get(channel_id)
        if ch:
            ch.jam(jammer)
            self.zkp_log.append(f"[jam] channel {channel_id} jammed by {jammer}")

    # ── identity cards ────────────────────────────────────────────────────────

    def issue_identity_card(self, owner_id: str, role: str) -> IdentityCard:
        card_id = f"card-{self._next_card:03d}"
        self._next_card += 1
        card = IdentityCard(card_id=card_id, owner_id=owner_id, role=role)
        self.identity_cards[card_id] = card
        self.zkp_log.append(f"[card] issued {card_id} to {owner_id}/{role}")
        return card

    def steal_card(self, thief_id: str, card_id: str) -> IdentityCard:
        card = self.identity_cards[card_id]
        card.steal(thief_id)
        self.zkp_log.append(
            f"[steal] {thief_id} stole {card_id} from {card.owner_id}"
        )
        # compromise the owner's ZKP commitment
        if card.owner_id in self.commitments:
            self.commitments[card.owner_id].compromise()
        return card

    def get_stolen_cards(self) -> list[dict]:
        return [
            c.to_dict() for c in self.identity_cards.values()
            if c.state == IdentityCardState.STOLEN
        ]

    # ── N special abilities ───────────────────────────────────────────────────

    def activate_n_ability(
        self, ability_type: SurveillanceMode, target_player: str
    ) -> NSpecialAbility:
        ability = NSpecialAbility(
            ability_type=ability_type,
            target_player=target_player,
        )
        ability.activate(tick=self.tick)
        self.n_abilities.append(ability)
        self.zkp_log.append(
            f"[N] {ability_type.value} → {target_player} @tick{self.tick}"
        )
        return ability

    # ── dict ──────────────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "spec_rev":      SPEC_REV,
            "rev":           CURRENT_REV,
            "session_id":    self.session_id,
            "tick":          self.tick,
            "zkp_summary":   self.get_zkp_summary(),
            "commitments":   {pid: c.to_dict() for pid, c in self.commitments.items()},
            "channels":      {cid: ch.to_dict() for cid, ch in self.channels.items()},
            "identity_cards": {cid: c.to_dict() for cid, c in self.identity_cards.items()},
            "n_abilities":   [a.to_dict() for a in self.n_abilities],
            "stolen_cards":  self.get_stolen_cards(),
            "zkp_log":       self.zkp_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_zkp_session(session_id: str = "zkp-default") -> ZkpSession:
    s = ZkpSession(session_id=session_id)

    # Commit roles for all 10 PPC roles (nonce = role[::-1] for determinism in tests)
    for player_id, role in [
        ("Player_L",           "L"),
        ("Player_N",           "N"),
        ("Player_Activist",    "ACTIVIST"),
        ("Player_SuperMetal",  "SUPER_METAL"),
        ("Player_HoneyBunny",  "HONEY_BUNNY"),
        ("Player_Kiral",       "KIRAL"),
        ("Player_CloneKiral",  "CLONE_KIRAL"),
        ("Player_SuperNinja",  "SUPER_NINJA"),
        ("Player_Spy",         "SPY"),
        ("Player_Mello",       "MELLO"),
    ]:
        nonce = role[::-1]   # deterministic nonce for testing
        s.commit_role(player_id, role, nonce)

    # Open 3 transceiver channels
    ch1 = s.open_channel("Player_L",       "Player_Activist")   # BabyFace triangle
    ch2 = s.open_channel("Player_N",       "Player_Activist")   # BabyFace triangle
    ch3 = s.open_channel("Player_Kiral",   "Player_SuperNinja") # NightSafari link
    _ = ch1, ch2, ch3

    # Issue identity cards for key players
    s.issue_identity_card("Player_L",          "L")
    s.issue_identity_card("Player_N",          "N")
    s.issue_identity_card("Player_Kiral",      "KIRAL")
    s.issue_identity_card("Player_Activist",   "ACTIVIST")

    # SuperNinja steals Activist's card (card-004)
    s.steal_card("Player_SuperNinja", "card-004")

    # N activates both special abilities
    s.activate_n_ability(SurveillanceMode.SPK_TAILING,             "Player_Kiral")
    s.activate_n_ability(SurveillanceMode.DOLLAR_BILL_DISTRACTION, "Player_SuperNinja")

    s.zkp_log.append(
        f"[init] zkp network ready — {len(s.commitments)} commitments, "
        f"{len(s.channels)} channels, {len(s.identity_cards)} cards"
    )
    return s
