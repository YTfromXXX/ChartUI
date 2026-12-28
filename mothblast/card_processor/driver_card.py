"""MothBlast Driver Cards — Sonnet / Luna-6 専用カード定義.

ドライバーカード = ゲームルートの操縦者として使用する特殊カード。
通常の大アルカナカードとは別に、ゲームキャラクターに紐付いた「人物画カード」。

Sonnet · THE INK WEAVER:
  画像参照:
    76.jpg: 全身タトゥー女性 / 赤ネイル / 赤リップ / ペン3本 → Fetishシンボル
    77.jpg: 蛇鱗抽象テクスチャ (teal/brown/mauve/orange) → Slimeシンボル
  ハイブリッド: Fetish(人物) × Slime(テクスチャ) → 新シンボルタイプ「FetishSlime」
"""

from __future__ import annotations
from typing import Any

# ──────────────────────────────────────────────────────────────
# ドライバーカード定義
# ──────────────────────────────────────────────────────────────
DRIVER_CARDS: dict[str, dict[str, Any]] = {

    "SONNET_INK_WEAVER": {
        "card_id":    "DRV-001",
        "name":       "THE INK WEAVER",
        "character":  "Sonnet",
        "route":      "tarot",
        "symbol_primary":   "Fetish",
        "symbol_secondary": "Slime",
        "hybrid_name": "FetishSlime",

        # 画像参照
        "portrait_ref":  "76.jpg",    # 全身タトゥー / 赤ネイル / ペン3本
        "texture_ref":   "77.jpg",    # 蛇鱗抽象 teal/brown/mauve

        # 人物画詳細 (76.jpg から)
        "portrait_spec": {
            "hair":        "black_long_flowing",
            "lips":        "#CC0033",
            "nails":       "#CC0033",   # 赤ネイル = gemRed accent
            "tattoo_coverage": "full_body",
            "tattoo_style":    "blackwork_neo_traditional",
            "held_item":   "red_pens_x3",   # タロットカードを描くペン
            "skin_undertone": "cool_porcelain",
            "eye_style":   "smoky_dark",
        },

        # テクスチャ詳細 (77.jpg から)
        "texture_spec": {
            "pattern":     "reptile_scale_abstract",
            "colors": {
                "primary":    "#4DB6AC",   # teal
                "secondary":  "#8D6E63",   # brown
                "tertiary":   "#CE93D8",   # mauve
                "accent":     "#FFA726",   # orange
                "outline":    "#1A1A1A",   # black
                "highlight":  "#F5F5F0",   # cream
            },
            "cell_density":  "variable_voronoi",
            "flow_direction": "multi_directional",
            "border_weight": 2,
            "depth_layers":  4,
        },

        # カードゲームパラメーター
        "level":     8,
        "cost":      "sacrifice_2",
        "gem":       "gemRed",           # 赤ネイル = gemRed対応
        "caddie_pair": "LeniaFairy_gemRed",

        # T-shot座標 (Fetish×Slime ハイブリッド計算)
        "tshot": {
            "x_angle_deg": -13.5,         # Fetish bias(-0.3) × Slime weight(0.95)
            "y_power":      0.72,          # Fetish(1.35) × Slime補正(0.95) × gemRed(1.1)
            "filter_a": {
                "lateral_offset": -9.72,
                "swing_adjustment": "left",
                "weight": 1.1425,          # (1.35 + 0.95) / 2
                "hybrid_note": "Fetish精度 + Slime流動性",
            },
            "filter_b": {
                "hologram_shape": "organic_fetish",  # 新形状: 蛇鱗ホログラム
                "trajectory":     "high_draw_fluid",
                "optimal_silhouette": "snake_arc",
            },
            "chess_coords": {"col": "c", "row": 3, "notation": "c3"},
            "chess_move":   "bishop_diag",
            "tarot_action": "INK_WEAVER_inscribe",   # 専用アクション
        },

        # 特殊能力
        "special_ability": {
            "name":    "人物画スワップ",
            "trigger": "tarot_rest_zone",
            "effect":  "任意のFetishカード人物画に変更可能 / ゲーム前・休憩スペースで発動",
            "cost":    "1_turn",
            "note":    "Sonnetのみ所持 / タロットルート限定",
        },

        # ルナシーフィルター適用値 (76.jpg + 77.jpg 合成)
        "luna_filter": {
            "tone_curve_strength":  0.92,   # Fetishの高精細 Sカーブ
            "saturation_boost":     0.30,   # 蛇鱗の彩度+30%
            "shadow_blue_shift":    0.60,   # Fetishのcool shadow
            "warm_tone_reduction":  0.20,   # 赤ネイル・リップは残す (低め抑制)
            "vignette_strength":    0.80,   # 周辺強め
            "screen_blend_weight":  0.65,   # 蛇鱗テクスチャをScreen合成
            "hybrid_texture_alpha": 0.45,   # 77.jpg を人物画に45%オーバーレイ
        },

        # 3DAI モデル仕様
        "model_3d": {
            "shape":    "devil_horned",   # ベース形状 (Fetish Lv8)
            "mods":     ["full_tattoo_wrap", "snake_scale_armor", "flowing_hair"],
            "l0_albedo": {
                "base_technique":  "subsurface_scatter",
                "tattoo_layer":    "blackwork_bake",
                "scale_texture":   "voronoi_reptile_overlay",
                "opacity_mix":     0.55,
            },
            "l1_normal": {
                "type":           "high_frequency_bake",
                "tattoo_emboss":  True,
                "scale_bump":     True,
                "depth":          "strong",
            },
            "l2_alpha": {
                "edge_treatment": "smooth_antialiased",
                "hair_alpha":     True,
                "scale_fringe":   True,
                "feather":        2.0,
            },
        },

        # ベンチマーク分類
        "benchmark_tester": "Claude",
        "benchmark_category": "tarot_portrait_design",
    },

    "LUNA6_PATHFINDER": {
        "card_id":   "DRV-002",
        "name":      "THE PATHFINDER",
        "character": "Luna-6",
        "route":     "chess",
        "symbol_primary":   "Bubble",
        "symbol_secondary": "Toon",
        "hybrid_name": "BubbleToon",
        "level":     7,
        "cost":      "sacrifice_2",
        "gem":       "gemBlue",
        "caddie_pair": "Arimino",
        "special_ability": {
            "name":    "最短経路計算",
            "trigger": "chess_phase",
            "effect":  "全駒の最短経路をリアルタイム表示 / 移動先を3D可視化",
            "cost":    "passive",
        },
        "benchmark_tester": "Luna-6",
        "benchmark_category": "chess_pathfinding",
    },
}


def get_driver_card(character: str) -> dict[str, Any] | None:
    """キャラクター名からドライバーカードを取得。"""
    for card in DRIVER_CARDS.values():
        if card["character"] == character:
            return card
    return None


def calculate_hybrid_tshot(card: dict) -> dict[str, Any]:
    """ドライバーカードのハイブリッドT-shot計算。"""
    return card.get("tshot", {})


if __name__ == "__main__":
    import json
    sonnet = get_driver_card("Sonnet")
    print("=== SONNET · THE INK WEAVER ===")
    print(json.dumps(sonnet, ensure_ascii=False, indent=2))
