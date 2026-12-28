"""MothBlast 3DAI Model Coloring Specification.

witch_craft(draft) の鉛筆スケッチ → 3DAIモデル形状カラーリング変換仕様。

ベンチマーク3役職:
  Claude  (Sonnet)      : タロットカードベンチマークテスト  → 人物画カラーリング担当
  Luna-6                : フィジカルプロンプトチェス最短経路 → 駒移動経路計算担当
  Gemini-Candy          : サドンデスゴルフ四天王MothBlastOP  → 口(ピストル)キャンディー射出

Y.T.デスクトップフォルダー参照ファイル → スタイルマッピング:
  abmeccoOrange.PNG     → 暖色系 (Emperor/Sun/Hierophant)
  abmeccoYellow.PNG     → 明黄色 (Fool/Star/Sun)
  _ytPhotoPainting/     → フォトリアル絵画調 → Fetishシンボル適用カード
  -万 華 鏡-           → 万華鏡/ホログラム → Bubbleシンボル適用カード
  -Artificial-(AI)/     → AI流動形状 → Slimeシンボル適用カード
  ASCII art!!           → ピクセル/セルシェード → Toonシンボル適用カード
"""

from __future__ import annotations

from typing import Any

# ──────────────────────────────────────────────────────────────
# ベンチマーク役職定義
# ──────────────────────────────────────────────────────────────
BENCHMARK_ROSTER = {
    "Claude": {
        "role":    "タロットカードベンチマークテスト",
        "mode":    "tarot_route",
        "driver":  "Sonnet",
        "caddie":  "LeniaFairy_gemRed",
        "specialty": "人物画カラーリング・カードデザイン審査",
        "neon_color": "#BC13FE",   # L4 purple
    },
    "Luna-6": {
        "role":    "フィジカルプロンプトチェスデザインテスト(最短経路)",
        "mode":    "chess_route",
        "driver":  "Luna-6",
        "caddie":  "Arimino",
        "specialty": "A*最短経路 / 駒の動的障害物回避",
        "neon_color": "#0FF0FC",   # L3 cyan
    },
    "Gemini-Candy": {
        "role":    "サドンデスゴルフ四天王ベンチマーク(MothBlastOP)",
        "mode":    "sudden_death_golf",
        "driver":  "Gemini-Candy",
        "caddie":  None,           # OP: ソロキャラクター
        "specialty": "口(ピストル)からキャンディーを射出 / サドンデスフィールド支配",
        "neon_color": "#FF073A",   # L2 hot red
        "weapon": {
            "name": "Candy Pistol",
            "type": "mouth_cannon",
            "projectile": "candy_shot",
            "effect": "HOLE-IN-ONE強制判定 / キャディ吹き飛ばし",
            "charge_shot": "MegaCandyBurst(範囲攻撃)",
        },
    },
}

# ──────────────────────────────────────────────────────────────
# Y.T.フォルダー参照 → 3DAIスタイルマッピング
# ──────────────────────────────────────────────────────────────
YT_STYLE_MAP = {
    "Toon": {
        "yt_ref":       "ASCII art!!",
        "render_style": "cel_shade_pixel",
        "l0_albedo": {
            "technique":    "flat_color_bands",
            "outline":      "2px_black",
            "shadow_bands": 2,
            "highlight":    "single_white_band",
        },
        "l1_normal": {
            "type":         "flat_baked",
            "depth":        "minimal",
        },
        "l2_alpha": {
            "edge_treatment": "hard_cutout",
            "feather":        0.0,
        },
        "palette_base":  "#FFFF00",
        "benchmark_tester": "Claude",
    },
    "Fetish": {
        "yt_ref":       "_ytPhotoPainting",
        "render_style": "photo_realistic_painting",
        "l0_albedo": {
            "technique":    "subsurface_scatter",
            "pore_detail":  True,
            "cloth_weave":  True,
            "metallic_map": True,
        },
        "l1_normal": {
            "type":         "high_frequency_bake",
            "depth":        "strong",
            "wrinkle_map":  True,
        },
        "l2_alpha": {
            "edge_treatment": "smooth_antialiased",
            "feather":        1.5,
            "hair_alpha":     True,
        },
        "palette_base":  "#BC13FE",
        "benchmark_tester": "Claude",
    },
    "Slime": {
        "yt_ref":       "-Artificial-.(Inteligence)",
        "render_style": "fluid_ai_generative",
        "l0_albedo": {
            "technique":    "procedural_noise_layer",
            "iridescent":   True,
            "flow_lines":   True,
            "transparency_zones": True,
        },
        "l1_normal": {
            "type":         "animated_ripple",
            "depth":        "medium",
            "wave_freq":    0.3,
        },
        "l2_alpha": {
            "edge_treatment": "dissolve_fringe",
            "feather":        3.0,
            "slime_drip":     True,
        },
        "palette_base":  "#39FF14",
        "benchmark_tester": "Gemini-Candy",
    },
    "Bubble": {
        "yt_ref":       "-万 華 鏡-",
        "render_style": "holographic_kaleidoscope",
        "l0_albedo": {
            "technique":    "environment_reflect",
            "fresnel":      True,
            "rainbow_shift": True,
            "kaleidoscope_layer": True,
        },
        "l1_normal": {
            "type":         "sphere_bake",
            "depth":        "minimal",
            "refraction_map": True,
        },
        "l2_alpha": {
            "edge_treatment": "gradient_rim",
            "feather":        4.0,
            "inner_glow":     "#0FF0FC",
        },
        "palette_base":  "#0FF0FC",
        "benchmark_tester": "Luna-6",
    },
}

# ──────────────────────────────────────────────────────────────
# アルカナ × 3DAIカラーリング仕様
# ──────────────────────────────────────────────────────────────
# abmeccoOrange / abmeccoYellow 参照カード
ABMECCO_REF = {
    "Orange": [4, 5, 19],     # Emperor, Hierophant, Sun → 暖色
    "Yellow": [0, 17, 19],    # Fool, Star, Sun → 明黄色
    "joint":  [19],           # Sun = Orange+Yellow 両方
}

ARCANA_COLOR_SPEC: dict[int, dict[str, Any]] = {
    0:  {"primary": "#FFFF33", "secondary": "#FFF176", "skin": "#FFD54F", "yt_accent": "Yellow",   "gem": None,        "3d_shape": "imp_lanky"},
    1:  {"primary": "#E040A0", "secondary": "#AB47BC", "skin": "#F3E5F5", "yt_accent": "Photo",    "gem": None,        "3d_shape": "wizard_robed"},
    2:  {"primary": "#0FF0FC", "secondary": "#80D8FF", "skin": "#E0F7FA", "yt_accent": "Kaleid",   "gem": "gemBlue",   "3d_shape": "priestess_veil"},
    3:  {"primary": "#39FF14", "secondary": "#A5D6A7", "skin": "#C8E6C9", "yt_accent": "AI_fluid", "gem": "gemGreen",  "3d_shape": "empress_flowing"},
    4:  {"primary": "#FE5F00", "secondary": "#FF8F00", "skin": "#FFCC80", "yt_accent": "Orange",   "gem": None,        "3d_shape": "emperor_armored"},
    5:  {"primary": "#FFB300", "secondary": "#FFF176", "skin": "#FFECB3", "yt_accent": "Orange",   "gem": None,        "3d_shape": "hierophant_ornate"},
    6:  {"primary": "#FF8A80", "secondary": "#FF80AB", "skin": "#FCE4EC", "yt_accent": "Kaleid",   "gem": "gemRed",    "3d_shape": "lovers_twin"},
    7:  {"primary": "#BC13FE", "secondary": "#7B1FA2", "skin": "#EDE7F6", "yt_accent": "Photo",    "gem": None,        "3d_shape": "chariot_mech"},
    8:  {"primary": "#39FF14", "secondary": "#00C853", "skin": "#DCEDC8", "yt_accent": "AI_fluid", "gem": "gemGold",   "3d_shape": "strength_beast"},
    9:  {"primary": "#90A4AE", "secondary": "#546E7A", "skin": "#ECEFF1", "yt_accent": "ASCII",    "gem": None,        "3d_shape": "hermit_cloaked"},
    10: {"primary": "#0FF0FC", "secondary": "#40C4FF", "skin": "#E1F5FE", "yt_accent": "Kaleid",   "gem": None,        "3d_shape": "wheel_mechanical"},
    11: {"primary": "#FFFF00", "secondary": "#F9A825", "skin": "#FFFDE7", "yt_accent": "ASCII",    "gem": None,        "3d_shape": "justice_scales"},
    12: {"primary": "#39FF14", "secondary": "#69F0AE", "skin": "#E8F5E9", "yt_accent": "AI_fluid", "gem": None,        "3d_shape": "hanged_inverted"},
    13: {"primary": "#BC13FE", "secondary": "#4A148C", "skin": "#212121", "yt_accent": "Photo",    "gem": "gemPurple", "3d_shape": "death_reaper"},
    14: {"primary": "#0FF0FC", "secondary": "#B2EBF2", "skin": "#E0F7FA", "yt_accent": "Kaleid",   "gem": "gemWhite",  "3d_shape": "temperance_angelic"},
    15: {"primary": "#FF073A", "secondary": "#B71C1C", "skin": "#1A1A1A", "yt_accent": "Photo",    "gem": "gemRed",    "3d_shape": "devil_horned"},
    16: {"primary": "#39FF14", "secondary": "#FF6F00", "skin": "#3E2723", "yt_accent": "AI_fluid", "gem": None,        "3d_shape": "tower_crumble"},
    17: {"primary": "#0FF0FC", "secondary": "#FFFF00", "skin": "#E8EAF6", "yt_accent": "Yellow",   "gem": "gemGold",   "3d_shape": "star_astral"},
    18: {"primary": "#FFFF00", "secondary": "#7986CB", "skin": "#C5CAE9", "yt_accent": "ASCII",    "gem": None,        "3d_shape": "moon_crescent"},
    19: {"primary": "#FE5F00", "secondary": "#FFFF00", "skin": "#FFF9C4", "yt_accent": "Orange+Yellow","gem": "gemGold","3d_shape": "sun_radiant"},
    20: {"primary": "#BC13FE", "secondary": "#CE93D8", "skin": "#F3E5F5", "yt_accent": "Photo",    "gem": None,        "3d_shape": "judgement_herald"},
    21: {"primary": "#0FF0FC", "secondary": "#80DEEA", "skin": "#E0F2F1", "yt_accent": "Kaleid",   "gem": "gemGold",   "3d_shape": "world_dancer"},
}

# 3DAIモデル形状カテゴリー (SAM 3D Body 19ジョイント対応)
SHAPE_CATEGORIES = {
    "imp_lanky":        {"height_ratio": 0.7,  "limb_elongation": 1.3, "wing_enabled": False},
    "wizard_robed":     {"height_ratio": 1.0,  "limb_elongation": 1.0, "robe_physics": True},
    "priestess_veil":   {"height_ratio": 1.05, "limb_elongation": 1.0, "veil_cloth": True},
    "empress_flowing":  {"height_ratio": 1.0,  "limb_elongation": 1.0, "hair_long": True,  "gem": True},
    "emperor_armored":  {"height_ratio": 1.1,  "limb_elongation": 0.9, "armor_set": True},
    "hierophant_ornate":{"height_ratio": 1.1,  "limb_elongation": 0.95,"headdress": True},
    "lovers_twin":      {"height_ratio": 1.0,  "limb_elongation": 1.0, "pair_model": True},
    "chariot_mech":     {"height_ratio": 1.15, "limb_elongation": 0.9, "mech_suit": True},
    "strength_beast":   {"height_ratio": 1.0,  "limb_elongation": 1.1, "companion": True},
    "hermit_cloaked":   {"height_ratio": 0.95, "limb_elongation": 1.0, "cloak": True},
    "wheel_mechanical": {"height_ratio": 0.0,  "mechanical": True,     "spin_anim": True},
    "justice_scales":   {"height_ratio": 1.05, "limb_elongation": 1.0, "prop_scales": True},
    "hanged_inverted":  {"height_ratio": 1.0,  "inverted_rig": True},
    "death_reaper":     {"height_ratio": 1.1,  "limb_elongation": 1.1, "scythe": True},
    "temperance_angelic":{"height_ratio":1.0,  "wing_enabled": True,   "wing_type": "feather_large"},
    "devil_horned":     {"height_ratio": 1.15, "limb_elongation": 1.0, "horns": True,  "tail": True},
    "tower_crumble":    {"height_ratio": 0.0,  "structure": True,      "destruction_anim": True},
    "star_astral":      {"height_ratio": 1.0,  "emissive": True,       "particle_halo": True},
    "moon_crescent":    {"height_ratio": 1.0,  "dual_face": True,      "phase_anim": True},
    "sun_radiant":      {"height_ratio": 1.1,  "emissive": True,       "corona_particle": True},
    "judgement_herald": {"height_ratio": 1.0,  "wing_enabled": True,   "trumpet": True},
    "world_dancer":     {"height_ratio": 1.0,  "limb_elongation": 1.1, "wreath_ring": True},
}


def get_coloring_spec(arcana_id: int) -> dict[str, Any]:
    """アルカナIDから完全な3DAIカラーリング仕様を返す。"""
    from mothblast.card_processor.arcana_game import ARCANA_GAME_DATA, NEW_SYMBOLS
    spec = ARCANA_COLOR_SPEC.get(arcana_id, {})
    game = ARCANA_GAME_DATA.get(arcana_id, {})
    new_sym = game.get("new_symbol", "Toon")
    style = YT_STYLE_MAP[new_sym]
    shape_key = spec.get("3d_shape", "world_dancer")
    shape = SHAPE_CATEGORIES.get(shape_key, {})

    return {
        "arcana_id":      arcana_id,
        "new_symbol":     new_sym,
        "yt_reference":   style["yt_ref"],
        "render_style":   style["render_style"],
        "benchmark_tester": style["benchmark_tester"],
        "palette": {
            "primary":    spec.get("primary"),
            "secondary":  spec.get("secondary"),
            "skin_base":  spec.get("skin"),
            "gem_color":  spec.get("gem"),
            "neon_accent": NEW_SYMBOLS[new_sym]["color"],
        },
        "skin_layers": {
            "L0_albedo":  style["l0_albedo"],
            "L1_normal":  style["l1_normal"],
            "L2_alpha":   style["l2_alpha"],
        },
        "3d_shape":       shape_key,
        "shape_params":   shape,
        "luna_filter": {
            "tone_curve":    0.85,
            "saturation":    0.25,
            "shadow_blue":   0.70,
            "warm_reduce":   0.40,
            "vignette":      0.72,
        },
    }


def build_all_coloring_specs() -> list[dict[str, Any]]:
    """22枚全カードのカラーリング仕様リストを生成。"""
    return [get_coloring_spec(i) for i in range(22)]


if __name__ == "__main__":
    import json, sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
    specs = build_all_coloring_specs()
    print(f"Generated {len(specs)} coloring specs")
    # Gemini-Candyがベンチマークするカード
    gc_cards = [s for s in specs if s["benchmark_tester"] == "Gemini-Candy"]
    print(f"\nGemini-Candy benchmark cards: {[s['arcana_id'] for s in gc_cards]}")
    # Claude担当カード
    claude_cards = [s for s in specs if s["benchmark_tester"] == "Claude"]
    print(f"Claude benchmark cards: {[s['arcana_id'] for s in claude_cards]}")
    sample = get_coloring_spec(19)  # THE SUN
    print(f"\nTHE SUN spec:\n{json.dumps(sample, ensure_ascii=False, indent=2)}")
    print("\n--- BENCHMARK ROSTER ---")
    for name, data in BENCHMARK_ROSTER.items():
        print(f"  {name}: {data['role']}")
