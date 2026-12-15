"""
FairyLife_OS — MENTE Session
4-layer MENTE score:
  φ×√2 × gta_mod × genshin_mod × bmi_mod × popkivy_mod

Layer 4 (PopKivy-OS): 量子ウォーク深度 × シグマ検証 × フラグ
  coin_angle = MENTE_3layer × π/4  → 多面体座標回転角
  popkivy_mod ∈ [0.90, 1.07]

Shares _MENTE_CONST with cure_oracle/bmi.py
"""

from __future__ import annotations
import math

# φ × √2  (shared with cure_oracle.bmi._MENTE_CONST)
PHI        = 1.6180339887498948482
SQRT2      = math.sqrt(2)
MENTE_BASE = PHI * SQRT2  # ≈ 2.2882

# ── EEG band → MENTE modifier ────────────────────────────────────────────────
# Higher band = higher focus / sync → amplifies MENTE
BMI_BAND_MOD: dict[str, float] = {
    "GAMMA": 1.05,   # 30+ Hz — peak focus
    "BETA":  1.02,   # 13-30  — active thinking
    "ALPHA": 1.00,   # 8-13   — relaxed / baseline
    "THETA": 0.97,   # 4-8    — drowsy / creative
    "DELTA": 0.93,   # 0.5-4  — deep sleep / low engagement
}

# ── Civilization modifiers (from GTA bridge) ─────────────────────────────────
CIV_MOD: dict[str, float] = {
    "red":    1.03,
    "blue":   0.98,
    "green":  1.00,
    "gold":   0.96,
    "purple": 1.06,
}

# ── CPUP tier thresholds ─────────────────────────────────────────────────────
TIERS = [
    {"name": "sprout",  "emoji": "🌱", "model": "claude-haiku-5-5",   "max": 2.0},
    {"name": "blossom", "emoji": "🌸", "model": "claude-sonnet-5-5",  "max": 2.5},
    {"name": "bloom",   "emoji": "🌺", "model": "claude-opus-5-5",    "max": float("inf")},
]


def calc_gta_mod(gta: dict) -> float:
    mod = 1.0
    money = gta.get("money", 0)
    if money >= 10_000_000:
        mod += 0.06
    elif money >= 1_000_000:
        mod += 0.03
    wanted = gta.get("wanted", 0)
    if wanted == 0:
        mod += 0.01
    elif wanted >= 4:
        mod -= 0.04
    civ = gta.get("civ", "green")
    mod *= CIV_MOD.get(civ, 1.0)
    return max(0.5, mod)


def calc_genshin_mod(gs: dict) -> float:
    resin = gs.get("resin", 0)
    if resin >= 155:
        return 0.92
    if resin >= 100:
        return 0.96
    if resin < 40:
        return 1.08
    return 1.0


def calc_bmi_mod(bmi: dict) -> float:
    """bmi dict: {"band": "ALPHA", "sig": "ALPHA-π.785-ε.010", ...}"""
    band = bmi.get("band", "ALPHA") if bmi else "ALPHA"
    return BMI_BAND_MOD.get(band, 1.0)


def calc_mente(
    gta: dict | None = None,
    genshin: dict | None = None,
    bmi: dict | None = None,
    popkivy: dict | None = None,     # PopKivy-OS出力 (省略可)
    punch_bits: list[int] | None = None,
) -> dict:
    gta_mod     = calc_gta_mod(gta or {})
    genshin_mod = calc_genshin_mod(genshin or {})
    bmi_mod     = calc_bmi_mod(bmi or {})

    # 3-layer値 (PopKivy coin_angle計算のベース)
    value_3layer = MENTE_BASE * gta_mod * genshin_mod * bmi_mod

    # Layer 4: PopKivy-OS モディファイア
    popkivy_mod = 1.0
    popkivy_detail: dict = {}
    if popkivy is not None:
        popkivy_mod = popkivy.get("popkivy_mod", 1.0)
        popkivy_detail = popkivy
    elif punch_bits:
        # punch_bitsが渡されたら自動計算
        try:
            from popkivy_os import calc_popkivy_mod
            bmi_auth = None
            if bmi:
                try:
                    from cure_os import decode_bmi
                    band_powers = {}
                    if bmi.get("band"):
                        band_powers = {bmi["band"]: 0.4, "ALPHA": 0.3}
                    bmi_result  = decode_bmi(band_powers or None)
                    bmi_auth    = bmi_result.auth_sign
                except Exception:
                    pass
            pk = calc_popkivy_mod(value_3layer, punch_bits, bmi_auth)
            popkivy_mod    = pk["popkivy_mod"]
            popkivy_detail = pk
        except Exception:
            pass

    value = round(value_3layer * popkivy_mod, 6)
    tier  = next((t for t in TIERS if value < t["max"]), TIERS[-1])

    return {
        "value":        value,
        "value_3layer": round(value_3layer, 6),
        "base":         round(MENTE_BASE, 6),
        "gta_mod":      round(gta_mod, 4),
        "genshin_mod":  round(genshin_mod, 4),
        "bmi_mod":      round(bmi_mod, 4),
        "popkivy_mod":  round(popkivy_mod, 4),
        "bmi_band":     (bmi or {}).get("band", "ALPHA"),
        "bmi_sig":      (bmi or {}).get("sig", "ALPHA-π.785-ε.010"),
        "tier":         tier["name"],
        "tier_emoji":   tier["emoji"],
        "model":        tier["model"],
        "civ":          (gta or {}).get("civ", "green"),
        "popkivy":      popkivy_detail,
    }


if __name__ == "__main__":
    REF_BITS = [0,1,0,0,1,1,0,0,1,1,1,1,1]  # ibm_marrakesh
    demo = calc_mente(
        gta={"money": 2_000_000, "wanted": 0, "civ": "purple"},
        genshin={"resin": 35},
        bmi={"band": "GAMMA", "sig": "GAMMA-φ.618-ε.005"},
        punch_bits=REF_BITS,
    )
    print(f"MENTE = {demo['value']:.4f}  [{demo['tier_emoji']} {demo['tier']}]")
    print(f"  3-layer base : {demo['value_3layer']}")
    print(f"  gta×{demo['gta_mod']}  gs×{demo['genshin_mod']}  bmi×{demo['bmi_mod']}  popkivy×{demo['popkivy_mod']}")
    print(f"  EEG band: {demo['bmi_band']}  sig: {demo['bmi_sig']}")
    print(f"  → route to: {demo['model']}")
    if demo['popkivy']:
        pk = demo['popkivy']
        print(f"  coin_angle={pk.get('coin_angle')}  walk={pk.get('walk_steps')}steps  sigma={pk.get('sigma',{}).get('passed')}")
        print(f"  merkle_root={pk.get('merkle_root')}")
