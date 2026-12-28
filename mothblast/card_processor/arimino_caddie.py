"""MothBlast Arimino Boys/Girls — 初回ログインキャディキャラクター定義.

82.jpg: バット翼ヘアマネキン / マゼンタ+ホットピンク / ハートマーク / チェーンチョーカー
85.webp: 戦闘形態 / 虹色ブレイド / 緑ネオン回路 / ライフル (Free Fire style)
"""

from __future__ import annotations

ARIMINO_CADDIE = {
    "id": "CADDIE_ARIMINO",
    "name": "アリミノボーイズ/ガールズ",
    "role": "caddie",
    "trigger": "chess_route_start",
    "paired_driver": "LUNA6_PATHFINDER",

    # 外見定義 (82.jpg 参照)
    "portrait_ref": "82.jpg",         # 頭部マネキン / 羽型ヘア
    "battle_ref":   "85.webp",        # 戦闘形態 / 虹色+緑ネオン
    "portrait_spec": {
        "hair_style":       "bat_wing_split",        # 左右に広がるバット翼型
        "hair_color_L":     "#8B1A6E",               # 左: マゼンタ/パープル
        "hair_color_R":     "#FF1493",               # 右: ホットピンク/フクシア
        "hair_base":        "#DB7093",               # ベース: パステルピンク
        "hair_highlight":   "#FF69B4",               # ハイライト
        "face_mark":        "heart_L_undereye",      # 左目下ハートマーク
        "face_mark_color":  "#1A1A1A",               # ブラック
        "lips":             "dark_purple_matte",
        "lashes":           "bold_false_glitter",
        "eye_color":        "dark_warm_brown",
        "accessory":        ["chain_choker", "layered_necklace_No3X"],
        "skin_tone":        "neutral_cool",
    },

    # 戦闘形態 (85.webp 参照)
    "battle_spec": {
        "hair_upgrade":     "rainbow_braids",        # 虹色ブレイド (purple→blue→teal→green)
        "hair_braid_colors":["#9C27B0", "#2196F3", "#00BCD4", "#39FF14"],
        "armor":            "black_bodysuit_neon_green",
        "circuit_color":    "#39FF14",               # 緑ネオン回路 (Slime neon)
        "weapon":           "assault_rifle_scoped",
        "gloves":           "armored_teal_accent",
        "stance":           "combat_ready",
        "environment":      "sci_fi_city_field",
    },

    # ゲームパラメーター
    "hp": 85,
    "speed": 9,
    "caddie_bonus": {
        "effect": "chess_path_assist",
        "value":  "+1 BFS step visibility",
    },
    "defeat_condition": "hole_in_condition",   # 撃破 = ホールイン判定
    "symbol": "Bubble",
    "gem":    "gemPink",

    # カラーパレット (全形態統合)
    "palette": {
        "magenta":    "#8B1A6E",
        "hot_pink":   "#FF1493",
        "pastel_pink":"#DB7093",
        "dark_lip":   "#4A0030",
        "neon_lime":  "#39FF14",   # 戦闘時ネオン
        "rainbow_1":  "#9C27B0",
        "rainbow_2":  "#2196F3",
        "rainbow_3":  "#00BCD4",
        "rainbow_4":  "#39FF14",
        "black":      "#1A1A1A",
        "chain":      "#808080",
    },

    # 3Dモデル仕様
    "model_3d": {
        "shape":    "chibi_fashion",           # 初回ログイン = 親しみやすいデザイン
        "mods":     ["bat_wing_hair", "heart_mark", "chain_choker"],
        "battle_mods": ["rainbow_braid", "neon_circuit_bodysuit", "rifle_holster"],
        "l0_albedo": {
            "hair_shader":    "gradient_split_toon",
            "skin_technique": "cel_shade_warm",
            "armor_shader":   "matte_black_neon_emissive",
        },
    },

    "benchmark_relevance": "Luna-6_chess_route_caddie",
    "unlock_condition":    "initial_login",    # 初回ログインで自動解禁
}


# アリミノ登場ルート対応表
ARIMINO_ROUTE_MAP = {
    "chess_start":    "caddie_appear",       # チェスフェーズ開始時に登場
    "golf_accompany": "caddie_active",       # ゴルフ場でキャディとして同行
    "under_attack":   "defensive_dodge",     # 相手Driverから攻撃を受けた時
    "defeated":       "hole_in_trigger",     # 撃破されたらホールイン確定
    "battle_mode":    "85.webp_reference",   # 戦闘形態発動 (防衛成功時)
}


def get_arimino_caddie() -> dict:
    """アリミノキャディデータを返す。"""
    return ARIMINO_CADDIE


def get_arimino_palette() -> dict[str, str]:
    """カラーパレットのみ返す。"""
    return ARIMINO_CADDIE["palette"]


if __name__ == "__main__":
    import json
    print("=== アリミノボーイズ/ガールズ ===")
    print(json.dumps(ARIMINO_CADDIE, ensure_ascii=False, indent=2))
