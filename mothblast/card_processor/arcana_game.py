"""MothBlast Arcana Game System — extends tarot_engine.py.

4新シンボル (Toon / Fetish / Slime / Bubble) を従来4スート (Wands/Cups/Swords/Pentacles) に
重ねて人物画レベル + ゲーム座標を計算する。
遊戯王/ポケモンカードのレベルルールを一部適用。
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

# 既存タロットエンジンを参照
from tarot_engine import KNOT_MATRIX, MAJOR_ARCANA_SYMBOLS, calculate_iching_visuals, calculate_square_arcs

# ──────────────────────────────────────────────────────────────
# 4新シンボル定義  (PS-Flt記号デザイン用)
# ──────────────────────────────────────────────────────────────
NEW_SYMBOLS = {
    "Toon": {
        "label": "Toon",
        "desc": "cartoon / cel-shade / ASCII art 風レンダリング",
        "color": "#FFFF00",           # fairy yellow
        "coordinate_mode": "flat",    # 座標: 2D平面投影
        "filter_weight": 0.72,        # 横ぶれ補正係数 (Filter-A)
        "hologram_shape": "square",   # Filter-B: ホログラム形状
        "level_cap": 6,               # 最大レベル (低帯)
        "cost_threshold": 4,          # Lv4以上で1体生贄必要
        "suit_affinity": "Wands",     # 親和スート
    },
    "Fetish": {
        "label": "Fetish",
        "desc": "高精細 / ダーク / 成熟スタイルレンダリング",
        "color": "#BC13FE",           # l4 purple
        "coordinate_mode": "depth",
        "filter_weight": 1.35,
        "hologram_shape": "spiral",
        "level_cap": 10,
        "cost_threshold": 7,
        "suit_affinity": "Swords",
    },
    "Slime": {
        "label": "Slime",
        "desc": "流動 / 変形 / モーフィングスタイル",
        "color": "#39FF14",           # l1 neon green
        "coordinate_mode": "fluid",
        "filter_weight": 0.95,
        "hologram_shape": "organic",
        "level_cap": 8,
        "cost_threshold": 5,
        "suit_affinity": "Cups",
    },
    "Bubble": {
        "label": "Bubble",
        "desc": "透明 / エーテル / ホログラム風",
        "color": "#0FF0FC",           # l3 cyan
        "coordinate_mode": "sphere",
        "filter_weight": 1.10,
        "hologram_shape": "bubble",
        "level_cap": 9,
        "cost_threshold": 6,
        "suit_affinity": "Pentacles",
    },
}

# ──────────────────────────────────────────────────────────────
# 大アルカナ → ゲームシンボル割り当て
# ──────────────────────────────────────────────────────────────
# witch_craft(draft)のスケッチファイル名と照合
ARCANA_GAME_DATA: dict[int, dict[str, Any]] = {
    0:  {"file": "_the_fool.JPEG",          "new_symbol": "Toon",    "character_role": "caddie",   "gem": None},
    1:  {"file": "_the_magician.JPEG",       "new_symbol": "Fetish",  "character_role": "driver",   "gem": None},
    2:  {"file": "_the_highpriestess.JPEG",  "new_symbol": "Bubble",  "character_role": "support",  "gem": "gemBlue"},
    3:  {"file": "_the_empress.JPEG",        "new_symbol": "Slime",   "character_role": "support",  "gem": "gemGreen"},
    4:  {"file": "_the_emperor.JPEG",        "new_symbol": "Fetish",  "character_role": "driver",   "gem": None},
    5:  {"file": "_the_hierophant.JPEG",     "new_symbol": "Toon",    "character_role": "caddie",   "gem": None},
    6:  {"file": "_the_lovers.JPEG",         "new_symbol": "Bubble",  "character_role": "pair",     "gem": "gemRed"},
    7:  {"file": "_the_chariot.JPEG",        "new_symbol": "Fetish",  "character_role": "driver",   "gem": None},
    8:  {"file": "_the_strength.JPEG",       "new_symbol": "Slime",   "character_role": "caddie",   "gem": "gemGold"},
    9:  {"file": "_the_hermit.JPEG",         "new_symbol": "Toon",    "character_role": "support",  "gem": None},
    10: {"file": "_the_wheel.JPEG",          "new_symbol": "Bubble",  "character_role": "field",    "gem": None},
    11: {"file": "_the_justice.JPEG",        "new_symbol": "Toon",    "character_role": "referee",  "gem": None},
    12: {"file": "_the_hanged_man.JPEG",     "new_symbol": "Slime",   "character_role": "caddie",   "gem": None},
    13: {"file": "_the_death.JPEG",          "new_symbol": "Fetish",  "character_role": "field",    "gem": "gemPurple"},
    14: {"file": "_temperance.jpeg",         "new_symbol": "Bubble",  "character_role": "support",  "gem": "gemWhite"},
    15: {"file": "_the_devil.JPEG",          "new_symbol": "Fetish",  "character_role": "driver",   "gem": "gemRed"},
    16: {"file": "_the_tower.jpg",           "new_symbol": "Slime",   "character_role": "field",    "gem": None},
    17: {"file": "_the_stars.JPEG",          "new_symbol": "Bubble",  "character_role": "support",  "gem": "gemGold"},
    18: {"file": "_the_moon.JPEG",           "new_symbol": "Toon",    "character_role": "field",    "gem": None},
    19: {"file": "_the_sun.JPEG",            "new_symbol": "Toon",    "character_role": "driver",   "gem": "gemGold"},
    20: {"file": "_the_judgement.JPEG",      "new_symbol": "Fetish",  "character_role": "field",    "gem": None},
    21: {"file": "_the_world.JPEG",          "new_symbol": "Bubble",  "character_role": "support",  "gem": "gemGold"},
}

# ──────────────────────────────────────────────────────────────
# 人物画レベル計算 (Yu-Gi-Oh / Pokemon ルール参考)
# ──────────────────────────────────────────────────────────────
def calculate_portrait_level(arcana_id: int) -> dict[str, Any]:
    """
    大アルカナIDから人物画レベル(1-10)を算出。

    レベル = ceil((1 - variance_multiplier + abs(directional_bias)) × 10)
    → Lv1-3: コスト無し / Lv4-6: 1体生贄 / Lv7+: 2体生贄 or 特殊条件
    """
    knot = KNOT_MATRIX.get(arcana_id)
    if knot is None:
        return {"level": 1, "cost": "free", "sacrifice": 0}

    vm = float(knot["variance_multiplier"])      # 0.6-1.0
    db = float(knot["directional_bias"])         # -1.0 to 1.0
    raw = (1.0 - vm) + abs(db)                   # 0.0 to ~1.5
    level = max(1, min(10, math.ceil(raw * 7)))  # 1-10にマップ

    game_data = ARCANA_GAME_DATA.get(arcana_id, {})
    new_sym = game_data.get("new_symbol", "Toon")
    sym_data = NEW_SYMBOLS.get(new_sym, NEW_SYMBOLS["Toon"])
    level = min(level, sym_data["level_cap"])

    cost_threshold = sym_data["cost_threshold"]
    if level < cost_threshold:
        cost, sacrifice = "free", 0
    elif level < cost_threshold + 2:
        cost, sacrifice = "sacrifice_1", 1
    else:
        cost, sacrifice = "sacrifice_2", 2

    return {
        "level": level,
        "cost": cost,
        "sacrifice": sacrifice,
        "symbol": new_sym,
        "suit_affinity": sym_data["suit_affinity"],
    }


# ──────────────────────────────────────────────────────────────
# T-shot 座標計算 (Golf → Chess/Tarot ゲームフィールド統合)
# ──────────────────────────────────────────────────────────────
def calculate_tshot_coords(arcana_id: int, route: str = "tarot") -> dict[str, Any]:
    """
    アルカナカードからゴルフTショット座標を計算。

    tarotルート: Sonnet(ドライバー) + LeniaFairy(gemRed)(キャディ) → gemRed ATK係数適用
    chessルート: Luna-6(ドライバー) + アリミノ(キャディ)           → 3DAI精度補正

    戻り値:
      x_angle   : T-shot水平方向角度 (-45° to +45°)
      y_power   : T-shot打力 (0.0-1.0)
      filter_a  : PS-Flt A 横ぶれ補正値
      filter_b  : PS-Flt B ホログラム形状キー
      chess_col : チェス列マッピング (a-h)
      chess_row : チェス行マッピング (1-8)
    """
    knot = KNOT_MATRIX.get(arcana_id, {"variance_multiplier": 0.85, "directional_bias": 0.0})
    arcana_sym = MAJOR_ARCANA_SYMBOLS.get(arcana_id, {})
    game = ARCANA_GAME_DATA.get(arcana_id, {})
    new_sym = game.get("new_symbol", "Toon")
    sym_data = NEW_SYMBOLS[new_sym]

    db  = float(knot["directional_bias"])         # -1.0 to 1.0
    vm  = float(knot["variance_multiplier"])      # 0.6-1.0
    fw  = sym_data["filter_weight"]               # Filter-A係数

    # T-shot角度: directional_bias × 45°
    x_angle = round(db * 45.0, 4)

    # 打力: (1.0 - variance_multiplier) を反転して正規化
    base_power = 1.0 - (vm - 0.6) / 0.4          # 0.0-1.0
    route_boost = 1.1 if route == "tarot" else 0.97  # gemRed ATK↑
    y_power = round(min(1.0, base_power * route_boost), 4)

    # Filter-A 横ぶれ補正
    filter_a_offset = round(x_angle * fw, 4)
    filter_a_swing_adj = "left" if filter_a_offset < 0 else "right" if filter_a_offset > 0 else "center"

    # Filter-B ホログラム形状
    hologram = sym_data["hologram_shape"]

    # チェス盤マッピング (8×8 → アルカナ22枚の座標)
    chess_col_idx = (arcana_id * 3) % 8           # 0-7 → a-h
    chess_row_idx = (arcana_id // 3) % 8 + 1      # 1-8
    chess_col = chr(ord('a') + chess_col_idx)

    # 一打目Tショット → チェス盤上の駒初期位置に対応
    return {
        "arcana_id": arcana_id,
        "arcana_name": knot.get("name", ""),
        "market_symbol": arcana_sym.get("symbol", ""),
        "route": route,
        "new_symbol": new_sym,
        "x_angle_deg": x_angle,
        "y_power": y_power,
        "filter_a": {
            "lateral_offset": filter_a_offset,
            "swing_adjustment": filter_a_swing_adj,
            "weight": fw,
        },
        "filter_b": {
            "hologram_shape": hologram,
            "optimal_silhouette": f"{hologram}_{arcana_id:02d}",
        },
        "chess_coords": {
            "col": chess_col,
            "row": chess_row_idx,
            "notation": f"{chess_col}{chess_row_idx}",
        },
    }


# ──────────────────────────────────────────────────────────────
# 完全なカードデータ生成
# ──────────────────────────────────────────────────────────────
def build_card_data(arcana_id: int, route: str = "tarot") -> dict[str, Any]:
    """単一大アルカナカードのゲームデータを全フィールド含めて生成。"""
    arcana = MAJOR_ARCANA_SYMBOLS.get(arcana_id, {})
    knot = KNOT_MATRIX.get(arcana_id, {})
    game = ARCANA_GAME_DATA.get(arcana_id, {})
    portrait = calculate_portrait_level(arcana_id)
    tshot = calculate_tshot_coords(arcana_id, route)
    new_sym = game.get("new_symbol", "Toon")
    sym_data = NEW_SYMBOLS[new_sym]

    # ファイルハッシュ用IDを生成 (実ファイルがあれば後で上書き)
    file_name = game.get("file", f"_{arcana['card'].lower()}.JPEG")
    ghost_hash = hashlib.md5(f"arcana_{arcana_id}".encode()).hexdigest()[:8]

    return {
        "arcana_id": arcana_id,
        "roman_numeral": ["0","I","II","III","IV","V","VI","VII","VIII","IX","X",
                          "XI","XII","XIII","XIV","XV","XVI","XVII","XVIII","XIX",
                          "XX","XXI"][arcana_id],
        "name": knot.get("name", arcana.get("card", "")),
        "file": file_name,
        "ghost_hash": ghost_hash,
        "element": arcana.get("element", "EARTH"),
        "market_symbol": arcana.get("symbol", ""),
        # 新シンボルシステム
        "new_symbol": new_sym,
        "symbol_color": sym_data["color"],
        "coordinate_mode": sym_data["coordinate_mode"],
        # 伝統4スート + 新シンボルの合成
        "suit_affinity": sym_data["suit_affinity"],
        "character_role": game.get("character_role", "support"),
        "gem_variant": game.get("gem", None),
        # 人物画レベル
        "portrait_level": portrait["level"],
        "portrait_cost": portrait["cost"],
        "sacrifice_count": portrait["sacrifice"],
        # ゲーム座標
        "tshot": tshot,
        # Lenia/CPUP 参照値
        "variance_multiplier": float(knot.get("variance_multiplier", 0.85)),
        "directional_bias": float(knot.get("directional_bias", 0.0)),
    }


def build_all_cards(route: str = "tarot") -> list[dict[str, Any]]:
    """22枚の大アルカナ全カードデータを生成。"""
    return [build_card_data(i, route) for i in range(22)]


# ──────────────────────────────────────────────────────────────
# アルカナ複製 → Survival Ranking ロジック
# ──────────────────────────────────────────────────────────────
def run_survival_ranking(selected_ids: list[int], rounds: int = 5) -> dict[str, Any]:
    """
    初回2枚アルカナ選択 → 複製 → Survival Ranking ループ。

    各ラウンドでカードのpower_scoreを計算し下位カードを脱落させる。
    最終生存カード = ゲームの主人公カードになる。
    """
    if len(selected_ids) < 1:
        raise ValueError("最低1枚のアルカナIDが必要")

    # 初期デッキ: 選択2枚 → 各4枚複製 (合計8枚)
    deck: list[dict[str, Any]] = []
    for arcana_id in selected_ids:
        base = build_card_data(arcana_id, "tarot")
        for copy_idx in range(4):
            card = dict(base)
            card["copy_id"] = f"{arcana_id}_{copy_idx}"
            # 複製のたびに微小なランダム要素 (ハッシュベース)
            hash_val = int(hashlib.md5(f"{arcana_id}_{copy_idx}".encode()).hexdigest(), 16)
            jitter = ((hash_val % 100) - 50) / 1000.0
            card["power_score"] = round(
                base["portrait_level"] / 10.0
                + base["tshot"]["y_power"]
                + abs(base["directional_bias"])
                + jitter,
                4,
            )
            deck.append(card)

    history: list[dict[str, Any]] = []
    survivors = list(deck)

    for rnd in range(1, rounds + 1):
        survivors.sort(key=lambda c: c["power_score"], reverse=True)
        keep = max(2, len(survivors) - 2)   # 毎ラウンド2枚脱落
        eliminated = survivors[keep:]
        survivors = survivors[:keep]
        history.append({
            "round": rnd,
            "survivors": [c["copy_id"] for c in survivors],
            "eliminated": [c["copy_id"] for c in eliminated],
        })
        if len(survivors) <= 2:
            break

    return {
        "initial_deck_size": len(deck),
        "selected_arcana_ids": selected_ids,
        "rounds_played": len(history),
        "history": history,
        "champion": survivors[0] if survivors else None,
        "runner_up": survivors[1] if len(survivors) > 1 else None,
    }


if __name__ == "__main__":
    # 動作確認
    cards = build_all_cards("tarot")
    print(f"Generated {len(cards)} cards")
    sample = build_card_data(18, "tarot")  # THE MOON
    print(json.dumps(sample, ensure_ascii=False, indent=2))
    ranking = run_survival_ranking([0, 18])  # Fool + Moon
    print(f"\nSurvival Ranking champion: {ranking['champion']['name']}")
