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
        "portrait_ref": "81.jpg",    # 素顔: 黒髪/ファー襟/機械クロー/赤茶目
        "armor_ref":    "80.jpg",    # フルアーマーシルエット/青ネオン回路
        "portrait_spec": {
            "hair":         "dark_purple_black_long",
            "eyes":         "soft_red_brown",
            "collar":       "white_fur_trim",
            "armor":        "black_tech_teal_circuit",
            "claw_hand":    "mechanical_right",
            "nails":        "black_pointed",
            "aura_effect":  "floating_blue_circuit_scribbles",
            "expression":   "slight_knowing_smile",
        },
        "armor_spec": {
            "base_color":   "#0A0A14",
            "circuit_color":"#0FF0FC",
            "accent_teal":  "#26C6DA",
            "panel_glow":   "teal_subsurface",
            "mech_claw_mat":"carbon_steel_teal_edge",
        },
        "level":     7,
        "cost":      "sacrifice_2",
        "gem":       "gemBlue",
        "caddie_pair": "Arimino",
        "tshot": {
            "x_angle_deg": 2.4,
            "y_power":     0.68,
            "filter_a": {"lateral_offset": 1.73, "swing_adjustment": "straight", "weight": 0.98},
            "filter_b": {"hologram_shape": "bubble_sphere", "trajectory": "optimal_bfs_arc"},
            "chess_coords": {"col": "c", "row": 3, "notation": "c3→f6_BFS"},
            "chess_move":   "knight_bfs_optimal",
            "tarot_action": "PATHFINDER_navigate",
        },
        "special_ability": {
            "name":    "最短経路計算",
            "trigger": "chess_phase",
            "effect":  "全駒の最短経路をリアルタイム表示 / 移動先を3D バブルホログラムで可視化",
            "cost":    "passive",
        },
        "model_3d": {
            "shape": "pathfinder_cyber",
            "mods":  ["circuit_armor_full", "mech_claw_R", "fur_collar", "circuit_scribble_aura"],
            "l0_albedo": {
                "base_technique": "dark_matte_pbr",
                "circuit_bake":   "teal_neon_emissive",
                "fur_layer":      "subsurface_white",
            },
        },
        "benchmark_tester":   "Luna-6",
        "benchmark_category": "chess_pathfinding",
    },

    "GEMINI_CANDY_EMPRESS": {
        "card_id":   "DRV-003",
        "name":      "THE CANDY EMPRESS",
        "character": "Gemini-Candy",
        "route":     "sudden_death",
        "symbol_primary":   "Slime",
        "symbol_secondary": "Bubble",
        "hybrid_name": "SliMBubble",
        "portrait_ref": "79.jpg_right",   # 青い女神形態 / 金冠 / 紫gem
        "texture_ref":  "79.jpg_glitch",  # グリッチキャンディー爆発テクスチャ
        "field_ref":    "79.jpg_florence", # Florence / Trevi Fountain背景
        "target_ref":   "78.jpg",         # Lenia Fairy ドアハンガー = ターゲット指示
        "portrait_spec": {
            "skin_tone":  "aqua_blue_goddess",
            "hair":       "deep_teal_flowing",
            "crown":      "gold_ornate",
            "eyes":       "amethyst_glow",
            "jewelry":    "gold_chest_band",
            "gems":       "gem_purple_x3",
            "weapon":     "mouth_candy_pistol",
            "aura":       "holographic_candy_burst",
        },
        "texture_spec": {
            "pattern": "glitch_sugar_crystal",
            "colors": {
                "primary":    "#00BCD4",  # aqua
                "secondary":  "#FF4081",  # candy-pink
                "accent_gold":"#FFD700",
                "gem_purple": "#7B1FA2",
                "candy_red":  "#FF073A",
                "candy_lime": "#69FF14",
            },
            "glitch_intensity":  0.88,
            "florence_backdrop": "arch_stone_renaissance",
            "depth_layers": 5,
        },
        "level":  10,
        "cost":   "sudden_death_trigger",
        "gem":    "gemAqua",
        "caddie_pair": None,
        "target": "LeniaFairy_all_routes",
        "tshot": {
            "x_angle_deg": 0.0,
            "y_power":     1.0,
            "filter_a": {"lateral_offset": 0.0, "swing_adjustment": "straight", "weight": 1.0},
            "filter_b": {"hologram_shape": "bubble_floating_arc", "trajectory": "rugby_ball_arc"},
            "chess_coords": {"col": "queen_range", "row": "all", "notation": "Qa1-h8"},
            "chess_move":   "queen_range_all",
            "tarot_action": "CANDY_EMPRESS_fire",
        },
        "weapon": {
            "name":        "Candy Pistol",
            "type":        "mouth_cannon",
            "normal_shot": "candy_shot",
            "effect":      "HOLE_IN_ONE_forced + caddie_knockback",
            "charge_shot": "MegaCandyBurst",
            "charge_range":"area_all",
            "glitch_shot": "GlitchSugar",
        },
        "special_ability": {
            "name":    "サドンデス四天王",
            "trigger": "sudden_death_phase",
            "effect":  "全ルートに割り込み可 / キャディ撃破でホールイン確定 / MegaCandyBurst全体範囲",
            "cost":    "sudden_death_condition",
        },
        "luna_filter": {
            "tone_curve_strength": 0.95,
            "saturation_boost":    0.45,
            "shadow_blue_shift":   0.80,
            "warm_tone_reduction": 0.10,
            "vignette_strength":   0.60,
            "screen_blend_weight": 0.75,
            "glitch_candy_alpha":  0.88,
        },
        "model_3d": {
            "shape": "temperance_angelic",
            "mods":  ["blue_goddess_skin", "gold_crown", "purple_gem_set", "candy_wing_aura"],
            "l0_albedo": {
                "base_technique": "subsurface_aqua",
                "gold_bake":      "crown_chest_band",
                "glitch_texture": "sugar_crystal_overlay",
                "opacity_mix":    0.70,
            },
        },
        "benchmark_tester":    "Gemini-Candy",
        "benchmark_category":  "sudden_death_golf_four_kings",
        "arcana_assigned":     [3, 8, 12, 16],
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
