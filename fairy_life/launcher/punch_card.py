"""
Matrix Timestamp Punch Card
QPU状態 + タイムスタンプ + MENTEスコアから
テキスト形式のパンチカードを生成する認証トークン。

用途: 記憶消去時の本人確認 / 新規ビルドのキャッシュシード
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass
from pathlib import Path

PHI   = 1.6180339887
SQRT2 = math.sqrt(2)

# Matrix symbols for punch holes (UTF-8)
_HOLE  = "●"   # punched
_BLANK = "·"   # intact
_SEP   = "│"

# Wider symbol set for the decorative banner row
_MATRIX_SYMBOLS = "░▒▓█▄▀■□▪▫◆◇○●◉◎★☆✦✧⟐⬡⬢⬣"


@dataclass
class PunchCard:
    card_id:      str    # sha256[:12] of card payload
    issued_at:    int    # unix ms
    backend:      str    # e.g. "ibm_marrakesh"
    bitstring:    str    # 13-bit QPU bitstring
    mente_value:  float
    mente_tier:   str
    mente_sig:    str    # "GAMMA-φ.618-ε.005"
    teleport_a:   float | None = None   # スハル angle
    teleport_b:   float | None = None   # リナリス angle
    passes:       int   = 0
    total_turns:  int   = 200
    entanglement: bool  = False
    superposition:bool  = False
    luna_event:   bool  = False


def _bits_to_holes(bits: str, width: int = 13) -> str:
    """Convert bitstring to visual punch pattern."""
    bits = bits.zfill(width)[:width]
    return "".join(_HOLE if b == "1" else _BLANK for b in bits)


def _angle_symbol(deg: float) -> str:
    """Map degree to compass symbol."""
    sectors = ["↑N","↗","→E","↘","↓S","↙","←W","↖"]
    return sectors[int((deg % 360) / 45) % 8]


def _banner_row(seed: str, width: int = 41) -> str:
    """Deterministic decorative row from seed hash."""
    h = hashlib.sha256(seed.encode()).digest()
    syms = _MATRIX_SYMBOLS
    return "".join(syms[b % len(syms)] for b in h[:width])


def generate(
    backend:      str,
    bitstring:    str,
    mente_value:  float,
    mente_tier:   str,
    mente_sig:    str    = "ALPHA-π.785-ε.010",
    teleport_a:   float | None = None,
    teleport_b:   float | None = None,
    passes:       int   = 0,
    total_turns:  int   = 200,
    entanglement: bool  = False,
    superposition:bool  = False,
    luna_event:   bool  = False,
) -> PunchCard:
    ts = int(time.time() * 1000)
    payload = json.dumps({
        "ts": ts, "backend": backend, "bits": bitstring,
        "mente": round(mente_value, 6), "tier": mente_tier,
    }, sort_keys=True)
    card_id = hashlib.sha256(payload.encode()).hexdigest()[:12]
    return PunchCard(
        card_id=card_id, issued_at=ts, backend=backend,
        bitstring=bitstring, mente_value=mente_value,
        mente_tier=mente_tier, mente_sig=mente_sig,
        teleport_a=teleport_a, teleport_b=teleport_b,
        passes=passes, total_turns=total_turns,
        entanglement=entanglement, superposition=superposition,
        luna_event=luna_event,
    )


def render_text(card: PunchCard) -> str:
    """Render punch card as ASCII/Unicode art."""
    W = 43  # inner width
    border = "─" * W

    ts_human = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(card.issued_at / 1000))
    banner   = _banner_row(card.card_id)

    # QPU hole rows — split 13 bits into two rows: q0-q6 / q7-q12
    bits = card.bitstring.zfill(13)
    row1 = _bits_to_holes(bits[0:7], 7)   # q0-q6
    row2 = _bits_to_holes(bits[7:13], 6)  # q7-q12

    # Events
    evt_flags = " ".join([
        f"[ENT:{_HOLE if card.entanglement else _BLANK}]",
        f"[SUP:{_HOLE if card.superposition else _BLANK}]",
        f"[LUN:{_HOLE if card.luna_event else _BLANK}]",
    ])

    # Teleport line
    tpa = f"{card.teleport_a:.1f}°{_angle_symbol(card.teleport_a)}" if card.teleport_a is not None else "—"
    tpb = f"{card.teleport_b:.1f}°{_angle_symbol(card.teleport_b)}" if card.teleport_b is not None else "—"
    tp_line = f"TP-A:{tpa}  TP-B:{tpb}"

    # Progress bar
    pct = card.passes / card.total_turns if card.total_turns else 0
    bar_w = 20
    filled = int(pct * bar_w)
    prog = "▓" * filled + "░" * (bar_w - filled)
    prog_line = f"[{prog}] {card.passes}/{card.total_turns}T"

    # MENTE display
    mente_line = f"MENTE:{card.mente_value:.4f}  {card.mente_tier.upper()}  {card.mente_sig}"

    # SHA256 fingerprint (first 32 chars)
    full_hash = hashlib.sha256(card.card_id.encode()).hexdigest()

    lines = [
        f"┌{border}┐",
        f"│ {'MENTE PUNCH CARD  v0.1':^{W-2}} │",
        f"│ {banner[:W-2]:^{W-2}} │",
        f"├{border}┤",
        f"│ ID: {card.card_id:<{W-6}} │",
        f"│ {ts_human:<{W-2}} │",
        f"│ BACKEND: {card.backend:<{W-10}} │",
        f"├{border}┤",
        f"│ BITSTRING: {card.bitstring:<{W-13}} │",
        f"│ q0-q6 : {row1}  q7-q12: {row2}  │",
        f"│ {evt_flags:<{W-2}} │",
        f"├{border}┤",
        f"│ {tp_line:<{W-2}} │",
        f"│ {prog_line:<{W-2}} │",
        f"├{border}┤",
        f"│ {mente_line:<{W-2}} │",
        f"│ SHA:{full_hash[:W-6]:<{W-6}} │",
        f"└{border}┘",
    ]
    return "\n".join(lines)


def render_json(card: PunchCard) -> dict:
    return {
        "card_id":      card.card_id,
        "issued_at":    card.issued_at,
        "backend":      card.backend,
        "bitstring":    card.bitstring,
        "holes_q0q6":   _bits_to_holes(card.bitstring.zfill(13)[0:7], 7),
        "holes_q7q12":  _bits_to_holes(card.bitstring.zfill(13)[7:13], 6),
        "events": {
            "entanglement": card.entanglement,
            "superposition": card.superposition,
            "luna_event":   card.luna_event,
        },
        "teleport": {
            "a_deg": card.teleport_a,
            "b_deg": card.teleport_b,
            "a_sym": _angle_symbol(card.teleport_a) if card.teleport_a else None,
            "b_sym": _angle_symbol(card.teleport_b) if card.teleport_b else None,
        },
        "progress": {"passes": card.passes, "total": card.total_turns},
        "mente": {
            "value": card.mente_value,
            "tier":  card.mente_tier,
            "sig":   card.mente_sig,
        },
        "fingerprint": hashlib.sha256(card.card_id.encode()).hexdigest(),
    }


if __name__ == "__main__":
    # Reproduce the screenshot's QPU state
    card = generate(
        backend      = "ibm_marrakesh",
        bitstring    = "0100110011111",
        mente_value  = 2.4960,
        mente_tier   = "blossom",
        mente_sig    = "ALPHA-π.785-ε.010",
        teleport_a   = 180.0,
        teleport_b   = 324.0,
        passes       = 195,
        total_turns  = 200,
        entanglement = True,
        superposition= True,
        luna_event   = True,
    )
    print(render_text(card))
    print()
    print(f"JSON: {json.dumps(render_json(card), ensure_ascii=False, indent=2)}")
