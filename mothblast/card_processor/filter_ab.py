"""PS-Flt A/B — Gemini フィルター実装.

Flt-A: 横ぶれ補正 → スイングシルエット / シューティングシルエットに適用
Flt-B: ホログラム形状 → 最適スイング/射撃シルエットを決定

ゴルフ Tショット → チェス(PPC) / タロット(T.F.S.B) への適用ロジックを含む。
"""

from __future__ import annotations

import math
from typing import Any


# ──────────────────────────────────────────────────────────────
# PS-Flt A: 横ぶれ補正
# ──────────────────────────────────────────────────────────────
# ルナシーフィルターパラメーター (Gemini筆記)
LUNA_FILTER_PARAMS = {
    "tone_curve_strength":  0.85,  # Sカーブ強さ (0-1)
    "saturation_boost":     0.25,  # +25% (15〜35の中央値)
    "shadow_blue_shift":    0.70,  # 青・紫シャドウ強さ
    "warm_tone_reduction":  0.40,  # ピンクオレンジ抜き度
    "vignette_strength":    0.72,  # 周辺減光強さ
    "screen_blend_weight":  0.55,  # 花/花火/リミナル光Screen合成
}


def apply_filter_a(
    swing_angle_deg: float,
    filter_weight: float,
    luna_params: dict | None = None,
) -> dict[str, Any]:
    """
    Filter-A: 横ぶれ補正。

    スイング角度 (swing_angle_deg) に対してフィルター係数を掛けて
    補正済み角度を返す。ルナシーフィルターのSカーブを横方向に適用。

    Args:
        swing_angle_deg : スイング角度 (-45° to 45°)
        filter_weight   : NEW_SYMBOLS[symbol]["filter_weight"]
        luna_params     : ルナシーフィルターパラメーター (省略時デフォルト使用)

    Returns:
        corrected_angle : 補正済みスイング角度
        lateral_offset  : 横ずれ距離 (正=右, 負=左)
        shoot_silhouette: シューティングシルエット識別子
        swing_silhouette: スイングシルエット識別子
    """
    p = luna_params or LUNA_FILTER_PARAMS

    # Sカーブ適用 (横方向)
    theta = math.radians(swing_angle_deg)
    s_curve = math.tanh(theta * p["tone_curve_strength"] * 2.0)
    corrected_rad = math.atan(s_curve) * filter_weight
    corrected_deg = math.degrees(corrected_rad)

    lateral_offset = round(math.sin(corrected_rad) * 100.0, 4)  # cm単位換算
    warmth_suppression = 1.0 - p["warm_tone_reduction"]          # 暖色抑制

    # シルエット識別
    if abs(corrected_deg) < 5.0:
        swing_silhouette = "center_straight"
        shoot_silhouette = "forward_lock"
    elif corrected_deg < 0:
        swing_silhouette = "draw_hook"
        shoot_silhouette = "left_flank"
    else:
        swing_silhouette = "fade_slice"
        shoot_silhouette = "right_flank"

    return {
        "input_angle_deg":   round(swing_angle_deg, 4),
        "corrected_angle_deg": round(corrected_deg, 4),
        "lateral_offset_cm": lateral_offset,
        "s_curve_value":     round(s_curve, 6),
        "warmth_suppression": round(warmth_suppression, 4),
        "swing_silhouette":  swing_silhouette,
        "shoot_silhouette":  shoot_silhouette,
    }


# ──────────────────────────────────────────────────────────────
# PS-Flt B: ホログラム形状 → 最適シルエット
# ──────────────────────────────────────────────────────────────
HOLOGRAM_SHAPES = {
    "square":  {"tshot_power_mod": 0.95, "trajectory": "flat_low",    "silhouette": "power_drive"},
    "spiral":  {"tshot_power_mod": 1.10, "trajectory": "high_draw",   "silhouette": "advanced_hook"},
    "organic": {"tshot_power_mod": 1.00, "trajectory": "mid_straight","silhouette": "balanced_swing"},
    "bubble":  {"tshot_power_mod": 1.05, "trajectory": "high_fade",   "silhouette": "floating_arc"},
}

# シルエット × ゲームモードマッピング
SILHOUETTE_GAME_MAP = {
    "power_drive":    {"chess_move": "rook_push",   "tarot_action": "THE_TOWER_strike"},
    "advanced_hook":  {"chess_move": "knight_leap",  "tarot_action": "THE_CHARIOT_charge"},
    "balanced_swing": {"chess_move": "bishop_diag",  "tarot_action": "TEMPERANCE_balance"},
    "floating_arc":   {"chess_move": "queen_range",  "tarot_action": "THE_STAR_guidance"},
}


def apply_filter_b(
    hologram_shape: str,
    arcana_id: int,
    y_power: float,
) -> dict[str, Any]:
    """
    Filter-B: ホログラム形状から最適シルエット + ゲーム行動を決定。

    Args:
        hologram_shape : NEW_SYMBOLS[symbol]["hologram_shape"]
        arcana_id      : アルカナID (0-21)
        y_power        : Filter-A済みのT-shot打力 (0-1)

    Returns:
        optimal_silhouette : 最適シルエットキー
        modified_power     : ホログラム補正後の打力
        trajectory         : 弾道タイプ
        chess_move         : 対応チェス手
        tarot_action       : 対応タロットアクション
        tshot_description  : 一打目説明文
    """
    shape_data = HOLOGRAM_SHAPES.get(hologram_shape, HOLOGRAM_SHAPES["organic"])
    silhouette = shape_data["silhouette"]
    game_map = SILHOUETTE_GAME_MAP.get(silhouette, {})

    modified_power = round(y_power * shape_data["tshot_power_mod"], 4)
    modified_power = max(0.1, min(1.0, modified_power))

    # 一打目説明 (アルカナ × シルエット)
    roman = ["0","I","II","III","IV","V","VI","VII","VIII","IX","X",
             "XI","XII","XIII","XIV","XV","XVI","XVII","XVIII","XIX","XX","XXI"]
    tshot_desc = (
        f"{roman[arcana_id]}番アルカナ {hologram_shape}型ホログラム → "
        f"{shape_data['trajectory']}弾道 / {silhouette}"
    )

    return {
        "hologram_shape":    hologram_shape,
        "optimal_silhouette": silhouette,
        "trajectory":        shape_data["trajectory"],
        "modified_power":    modified_power,
        "chess_move":        game_map.get("chess_move", "pawn_push"),
        "tarot_action":      game_map.get("tarot_action", "standard_draw"),
        "tshot_description": tshot_desc,
    }


# ──────────────────────────────────────────────────────────────
# 統合: Filter A → Filter B
# ──────────────────────────────────────────────────────────────
def apply_filter_ab(card_data: dict[str, Any]) -> dict[str, Any]:
    """
    カードデータにFilter-A(横ぶれ) → Filter-B(ホログラム) を順次適用。

    一打目TショットをチェスPPC / タロットT.F.S.Bゲームフィールドに変換。
    """
    tshot = card_data.get("tshot", {})
    new_sym_name = card_data.get("new_symbol", "Toon")

    # Filter-A
    flt_a_data = tshot.get("filter_a", {})
    fa = apply_filter_a(
        swing_angle_deg=tshot.get("x_angle_deg", 0.0),
        filter_weight=flt_a_data.get("weight", 1.0),
    )

    # Filter-B
    flt_b_data = tshot.get("filter_b", {})
    hologram = flt_b_data.get("hologram_shape", "organic")
    fb = apply_filter_b(
        hologram_shape=hologram,
        arcana_id=card_data.get("arcana_id", 0),
        y_power=tshot.get("y_power", 0.5),
    )

    # 一打目統合判定
    chess_coords = tshot.get("chess_coords", {})
    final_tshot = {
        "final_angle_deg": fa["corrected_angle_deg"],
        "final_power":     fb["modified_power"],
        "trajectory":      fb["trajectory"],
        "chess_notation":  chess_coords.get("notation", "a1"),
        "chess_move":      fb["chess_move"],
        "tarot_action":    fb["tarot_action"],
        "swing_silhouette": fa["swing_silhouette"],
        "shoot_silhouette": fa["shoot_silhouette"],
        "optimal_silhouette": fb["optimal_silhouette"],
        "tshot_description": fb["tshot_description"],
    }

    return {
        "filter_a": fa,
        "filter_b": fb,
        "final_tshot": final_tshot,
        "luna_filter": LUNA_FILTER_PARAMS,
    }
