"""MothBlast · タロット休憩スペース (Tarot Rest Space) 定義.

83.jpg: FuRyu デビルMiku → 石台座 / 悪魔の角の装飾柱 / 蠍の尾キャンドル
84.jpg: キャットMiku後面 → 肉球タイル / 猫耳ヘッドホン音響 / ボクシング遊具
接続: GTA submission style UI + Lenia Fairy["~"] トリップアドバイザーデートゲーム
"""

from __future__ import annotations
from typing import Literal

# ━━ 休憩スペース 3D プロップセット ━━
REST_SPACE_PROPS = {
    "stone_altar_table": {
        "ref": "83.jpg",           # FuRyu Miku 石台座
        "shape": "circular_stone_pedestal",
        "color": {"base": "#8D7B6A", "top": "#A09080", "glow": "#FF69B4"},
        "size":  {"w": 1.2, "h": 0.9, "unit": "m"},
        "function": "DRV001_portrait_swap_trigger",
        "interact": "sonnet_ability_zone",
        "gta_prop": "bar_table_stone_01",
        "pink_pop": True,
    },
    "devil_horn_candelabra": {
        "ref": "83.jpg",           # 悪魔角装飾
        "shape": "twisted_horn_x2",
        "color": {"base": "#2A0A2A", "horn": "#3D1A3D", "flame": "#FF4081"},
        "candle_top": "#FFB3BA",   # ピンクキャンドル
        "size":  {"w": 0.3, "h": 1.5, "unit": "m"},
        "function": "ambient_light_source",
        "gta_prop": "prop_candle_gothic_01",
        "pink_pop": True,
    },
    "devil_tail_swing": {
        "ref": "83.jpg",           # 蠍の尾 → ブランコ遊具に変換
        "shape": "scorpion_tail_swing",
        "color": {"tail": "#1A0A2A", "seat": "#FF69B4", "rope": "#E0AAFF"},
        "animation": "gentle_sway",
        "function": "ambient_decoration + young_healing",
        "gta_prop": "prop_swing_fancy_01",
        "pink_pop": True,
    },
    "cat_paw_floor": {
        "ref": "84.jpg",           # 肉球タイル
        "shape": "hexagonal_tile_paw_print",
        "color_A": "#FFB3BA",      # ライトピンク
        "color_B": "#FFDDE1",      # ホワイトピンク
        "paw_color": "#FF69B4",    # 肉球プリント濃いピンク
        "tile_size": {"w": 0.4, "h": 0.4, "unit": "m"},
        "function": "floor_covering",
        "gta_prop": "prop_floor_tile_pink_01",
        "pink_pop": True,
    },
    "cat_ear_speaker": {
        "ref": "84.jpg",           # キャットMiku ヘッドホン → スピーカーシステム
        "shape": "cat_ear_stereo_tower",
        "color": {"body": "#1A0A2A", "ear": "#FF69B4", "grill": "#E0AAFF"},
        "function": "bgm_ambient_player",
        "audio": "LUNA_SEA_style_ambient_lofi",
        "gta_prop": "prop_speaker_cat_01",
        "pink_pop": True,
    },
    "boxing_bag_plush": {
        "ref": "84.jpg",           # ボクシンググローブ → ぬいぐるみサンドバッグ
        "shape": "plush_punching_bag",
        "color": {"bag": "#FF69B4", "glove": "#FF1493", "chain": "#C8A84B"},
        "function": "stress_relief_prop",
        "interact": "tap_for_candy_drop",
        "gta_prop": "prop_punchbag_plush_01",
        "pink_pop": True,
    },
    "bubble_tea_counter": {
        "ref": "original",
        "shape": "neon_counter_L_shape",
        "color": {"counter": "#2A0A1A", "top": "#FF69B4", "neon": "#FF073A"},
        "menu_items": ["ストロベリーバブルティー", "ピーチタロット", "マゼンタラテ"],
        "function": "restore_tshot_gauge",
        "gta_prop": "prop_counter_boba_01",
        "pink_pop": True,
    },
    "tarot_display_rack": {
        "ref": "original",
        "shape": "rotating_card_rack",
        "color": {"frame": "#2A0A2A", "card_back": "#FF4081", "glow": "#E0AAFF"},
        "cards_shown": 3,
        "function": "preview_next_arcana",
        "gta_prop": "prop_rack_tarot_01",
        "pink_pop": True,
    },
    "lenia_fairy_perch": {
        "ref": "78.jpg",           # ドアハンガーの妖精
        "shape": "glowing_mushroom_seat",
        "color": {"mushroom": "#FF69B4", "glow": "#BAFFC9", "gem": "#39FF14"},
        "function": "fairy_greeter_spawn_point",
        "gta_prop": "prop_mushroom_fantasy_01",
        "fairy_link": "FAIRY_DATE_ENTRY",
        "pink_pop": True,
    },
}

# ━━ GTA submission スタイル ミッション定義 ━━
GTA_SUBMISSION = {
    "mission_id":   "TAROT_REST_ZONE_01",
    "mission_name": "PORTRAIT SWAP — INK WEAVER",
    "type":         "ambient_safe_zone",
    "blip_color":   "#FF69B4",
    "blip_icon":    "tarot_card",
    "objectives": [
        {"id": 1, "text": "タロット休憩スペースに入る", "trigger": "zone_enter"},
        {"id": 2, "text": "石台座に触れてSonnet人物画を選択", "trigger": "altar_interact"},
        {"id": 3, "text": "新しい人物画でFetishカードを変更する", "trigger": "swap_confirm"},
    ],
    "reward":       "portrait_unlocked + 1_turn_skip",
    "fail_cond":    "leave_zone_before_confirm",
    "ui_style": {
        "radar_color": "#FF4081",
        "hud_color":   "#FF69B4",
        "font":        "compact_sans",
        "checkmark":   "✦",
    },
    "connected_to": ["golf_hole_approach", "tarot_card_selection", "fairy_date_lobby"],
}

# ━━ Lenia Fairy["~"] トリップアドバイザーデートゲーム ━━
FAIRY_DATE_PARAMS = {
    "schema": "Fairy[destination, mood, companion, budget]",
    "fairy_guide": "Lenia Fairy (gemGreen / gemRed)",
    "interface_style": "Tripadvisor_pink_pop",

    "destinations": {
        "Fairy['Trevi']": {
            "place":    "Florence · Trevi Fountain エリア",
            "ref":      "79.jpg_florence_backdrop",
            "mood":     "romantic_adventure",
            "rating":   4.8,
            "cost":     "2_tshot_tokens",
            "encounter":"Gemini-Candy (ライバル出現率 40%)",
            "gem_drop": "gemAqua",
        },
        "Fairy['Forest']": {
            "place":    "Circuit Forest · Luna-6 Territory",
            "ref":      "80.jpg_forest",
            "mood":     "mysterious_healing",
            "rating":   4.6,
            "cost":     "1_tshot_token",
            "encounter":"Luna-6 (同行率 60%)",
            "gem_drop": "gemBlue",
        },
        "Fairy['PinkPop']": {
            "place":    "タロット休憩スペース内 · バブルティーゾーン",
            "ref":      "rest_space_local",
            "mood":     "healing_sweet",
            "rating":   5.0,
            "cost":     "FREE",
            "encounter":"アリミノボーイズ/ガールズ (常時)",
            "gem_drop": "gemPink",
        },
        "Fairy['GolfField']": {
            "place":    "MothBlast ゴルフ場 サンセットホール",
            "ref":      "golf_course_original",
            "mood":     "competitive_fun",
            "rating":   4.5,
            "cost":     "3_tshot_tokens",
            "encounter":"全ドライバー (対戦モード)",
            "gem_drop": "gemRed",
        },
    },

    "mood_filters": {
        "healing":      {"color": "#FFB3BA", "bgm": "lofi_pink"},
        "adventure":    {"color": "#FF4081", "bgm": "action_pop"},
        "romantic":     {"color": "#E0AAFF", "bgm": "fairy_waltz"},
        "competitive":  {"color": "#FF073A", "bgm": "sudden_death_ost"},
    },

    "review_format": {
        "template": "⭐{rating} · {fairy_name}が{destination}を訪問 · {mood}",
        "max_chars": 140,
        "share_to":  ["mothblast_lobby", "sig_search_window"],
    },

    "age_safe_design": {
        "young": ["cat_paw_floor", "boxing_bag_plush", "devil_tail_swing", "bubble_tea_counter"],
        "adult": ["tarot_display_rack", "devil_horn_candelabra", "stone_altar_table"],
        "both":  ["cat_ear_speaker", "lenia_fairy_perch", "bubble_tea_counter"],
        "note":  "全プロップがピンクポップで統一 → 年齢問わず癒しデザイン",
    },
}

# ━━ ルーム接続マップ ━━
ROOM_CONNECTIONS = {
    "tarot_rest_space": {
        "in_from":  ["tarot_card_selection_screen", "golf_hole_1"],
        "out_to":   ["golf_tee_box", "fairy_date_lobby", "arcana_selection"],
        "gta_zone": "PINK_ZONE_01",
        "trigger":  "sonnet_portrait_swap",
    },
}


def build_rest_space_scene() -> dict:
    """休憩スペースの完全シーンデータを構築。"""
    return {
        "scene_id":    "TAROT_REST_SPACE_v1",
        "props":        REST_SPACE_PROPS,
        "gta_mission":  GTA_SUBMISSION,
        "fairy_dates":  FAIRY_DATE_PARAMS,
        "connections":  ROOM_CONNECTIONS,
        "ambient": {
            "lighting":  "pink_warm_soft",
            "bgm":       "lofi_pink_healing",
            "particle":  "floating_hearts_and_stars",
            "fog_color": "#FF69B450",
        },
    }
