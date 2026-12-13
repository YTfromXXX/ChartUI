"""
MothBlast Auth — Punch card → session token derivation.

Flow:
  1. User completes 13-cell AUTH board game (matches REF_BITS)
  2. mothblast_auth.derive_token() generates a short-lived token
  3. Token binds FIKU identity to MothBlast session
  4. GitHub key / email delegate refs become available in that session scope

Token is derived from: soul_mark + MENTE tier + unix-day
  → valid for one calendar day, deterministic, no network needed
  → sha256-based, NOT a real OAuth token
"""
import hashlib, time, json
from typing import Optional

from punch_card    import generate as punch_generate, render_json
from fiku_identity import get_identity, export_identity_card, soul_mark


MOTHBLAST_SALT = "mothblast::v1::fairy"


def _day_epoch() -> int:
    """Current UTC day as integer (rolls over at midnight UTC)."""
    return int(time.time()) // 86400


def derive_token(
    card_id: str,
    bitstring: str,
    mente_tier: str,
    fiku_id: str = "FIKU-0",
) -> dict:
    """
    Derive a MothBlast session token from punch card identity.
    Token is valid for the current UTC calendar day.
    """
    mark = soul_mark(card_id, bitstring)
    day  = _day_epoch()
    raw  = f"{MOTHBLAST_SALT}:{mark}:{mente_tier}:{day}"
    token = hashlib.sha256(raw.encode()).hexdigest()[:32]

    identity = get_identity(fiku_id)
    delegates = identity["delegates"] if identity else {}

    return {
        "token":       token,
        "fiku_id":     fiku_id,
        "soul_mark":   mark,
        "mente_tier":  mente_tier,
        "valid_until": (day + 1) * 86400,
        "scope":       list(delegates.keys()),
        "card_id":     card_id,
    }


def verify_board_auth(player_bits: list[int], ref_bits: list[int]) -> dict:
    """
    Evaluate the 13-cell AUTH board game result.
    Returns score and whether auth passed (all 13 must match).
    """
    if len(player_bits) != 13 or len(ref_bits) != 13:
        return {"passed": False, "score": 0, "reason": "invalid_length"}

    correct = sum(1 for p, r in zip(player_bits, ref_bits) if p == r)
    passed  = correct == 13

    return {
        "passed":  passed,
        "score":   correct,
        "total":   13,
        "percent": round(correct / 13 * 100, 1),
        "reason":  "perfect_match" if passed else f"{correct}/13 matched",
    }


def mothblast_login(
    card_id: str,
    bitstring: str,
    mente_tier: str,
    player_bits: list[int],
    fiku_id: str = "FIKU-0",
) -> dict:
    """
    Full login flow:
      1. Verify board game (player_bits vs REF_BITS from bitstring)
      2. If passed → derive session token
      3. Return token + identity card + delegate service list
    """
    ref_bits = [int(b) for b in bitstring]  # bitstring IS the reference
    auth = verify_board_auth(player_bits, ref_bits)

    if not auth["passed"]:
        return {
            "status":  "denied",
            "auth":    auth,
            "token":   None,
            "message": f"AUTH failed: {auth['reason']}. ボードゲームを再挑戦してください。",
        }

    token_data = derive_token(card_id, bitstring, mente_tier, fiku_id)
    id_card    = export_identity_card(fiku_id)

    return {
        "status":   "granted",
        "auth":     auth,
        "token":    token_data["token"],
        "scope":    token_data["scope"],
        "fiku":     id_card,
        "message":  f"🧚 {id_card.get('display_name','FIKU')} がMothBlastにログインしました。",
        "valid_until_iso": time.strftime(
            "%Y-%m-%dT%H:%M:%SZ",
            time.gmtime(token_data["valid_until"])
        ),
    }


if __name__ == "__main__":
    # Demo login with correct bitstring
    REF = "0100110011111"
    result = mothblast_login(
        card_id    = "72c9af8ec0b3",
        bitstring  = REF,
        mente_tier = "blossom",
        player_bits= [int(b) for b in REF],  # perfect match
        fiku_id    = "FIKU-0",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))

    # Demo partial match (should deny)
    bad = [0,0,0,0,1,1,0,0,1,1,1,1,1]
    result2 = mothblast_login(
        card_id    = "72c9af8ec0b3",
        bitstring  = REF,
        mente_tier = "blossom",
        player_bits= bad,
        fiku_id    = "FIKU-0",
    )
    print(json.dumps(result2, indent=2, ensure_ascii=False))
