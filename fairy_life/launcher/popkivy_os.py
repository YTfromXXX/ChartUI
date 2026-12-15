"""
PopKivy-OS  —  量子シグマ暗号・空間座標回路
=====================================================

              ┌──────────────────────────────────────┐
  v1 (保存)   │ 136q = 128q 状態 + 8q シグマ          │
              │ 正二十面体 (12頂点)  3D 量子ウォーク    │  → _legacy_136q()
              └──────────────────────────────────────┘
                            ↓  USE_420Q スイッチ
              ┌──────────────────────────────────────┐
  v2 (稼働)   │ 420q = a_popkivy:256q + b_popkivy:164q│
              │ 600-cell (120頂点)  4D 量子ウォーク    │  → _active_420q()
              │ 4ch 並列シグマ認証 + per-FIKU soul_mark│
              └──────────────────────────────────────┘

公開 API (後方互換):
  calc_popkivy_mod() — USE_420Q で内部実装を三項選択
  旧関数群はすべて保存  (フォールバック / 教育的参照)

USE_420Q を False にするだけで旧 136q 実装に戻る。
"""
from __future__ import annotations
import math, hashlib, json, time
from typing import NamedTuple

# ══════════════════════════════════════════════════════════════════════════
#  ★ グローバル切り替えスイッチ
#     True  → a_popkivy_os (256q) + b_popkivy_os (164q) = 420q pipeline
#     False → 旧 136q シミュレーション (フォールバック)
# ══════════════════════════════════════════════════════════════════════════
USE_420Q: bool = True

# ─────────────────────────────────────────────
#  QASM 2.0 リファレンス v1 (136q → 13q demo)
#  ※ v2 は a_popkivy_os.A_POPKIVY_QASM / b_popkivy_os.B_POPKIVY_QASM を参照
# ─────────────────────────────────────────────
POPKIVY_QASM = """
OPENQASM 2.0;
include "qelib1.inc";

// PopKivy-OS v1: 多面体座標 + シグマ認証 (13-qubit demo)
// [v1-legacy] 128q state + 8q sigma = 136q (本番)
// [v2-active] a_popkivy: 192q+64q=256q / b_popkivy: 128q+36q=164q (420q合計)
qreg coord_a[5];   // Symbol A 座標 (96 → 5 demo)
qreg coord_b[5];   // Symbol B 座標
qreg flag[3];      // CAPTURE / CRASH / PASS
creg meas[13];

// ── 1. パンチカードパターンをレジスタに初期化 ──
// ibm_marrakesh: 0100110011111
x coord_a[1];       // q1=1
x coord_a[4];       // q4=1
x coord_b[0];       // q5=1
x coord_b[3];       // q8=1
x coord_b[4];       // q9=1
x flag[0]; x flag[1]; x flag[2];

// ── 2. アダマール重ね合わせ (シグマチャレンジ) ──
h coord_a[0]; h coord_a[2]; h coord_a[3];
h coord_b[1]; h coord_b[2];

// ── 3. 量子ウォーク: トフォリゲートで条件付き位相シフト ──
ccx coord_a[1], coord_a[4], coord_b[0];
ccx coord_b[3], coord_b[4], flag[0];

// ── 4. MENTE角度回転 (coin_angle = MENTE × π/4) ──
rz(0.628) coord_a[0];
ry(0.628) coord_b[0];
rz(0.628) flag[0];

// ── 5. シグマ検証: スワップテスト ──
h flag[2];
cswap flag[2], coord_a[0], coord_b[0];
h flag[2];

measure coord_a -> meas[0:5];
measure coord_b -> meas[5:10];
measure flag    -> meas[10:13];
"""

# ─────────────────────────────────────────────
#  v1 多面体 — 正二十面体 12頂点 (3D)
#  ※ v2 では 600-cell 120頂点 (4D) を使用
#     → a_popkivy_os._gen_600cell_vertices() 参照
# ─────────────────────────────────────────────
PHI_RATIO = (1 + math.sqrt(5)) / 2  # 黄金比 φ

ICOSAHEDRON_VERTICES = [          # [v1-legacy] 3D 12頂点
    ( 0,  1,  PHI_RATIO), ( 0, -1,  PHI_RATIO),
    ( 0,  1, -PHI_RATIO), ( 0, -1, -PHI_RATIO),
    ( 1,  PHI_RATIO, 0),  (-1,  PHI_RATIO, 0),
    ( 1, -PHI_RATIO, 0),  (-1, -PHI_RATIO, 0),
    ( PHI_RATIO, 0,  1),  (-PHI_RATIO, 0,  1),
    ( PHI_RATIO, 0, -1),  (-PHI_RATIO, 0, -1),
]


def vertex_from_qubits(bits: list[int]) -> tuple[float, float, float]:
    """[v1] 5-bit → 正二十面体頂点 (mod 折り返し)。"""
    idx = int("".join(str(b) for b in bits), 2) % len(ICOSAHEDRON_VERTICES)
    return ICOSAHEDRON_VERTICES[idx]


# ─────────────────────────────────────────────
#  v1 量子ウォーク (3D 正二十面体)
#  ※ v2 は 4D XY/ZW 二重平面回転 → a_popkivy_os._rotate_4d() 参照
# ─────────────────────────────────────────────
def quantum_walk_step(
    position:   tuple[float, float, float],
    coin_angle: float,
) -> tuple[tuple, int]:
    """[v1] 離散量子ウォーク 1ステップ — Ry(coin_angle) → 隣接頂点スナップ。"""
    x, y, z = position
    # コイン回転 (XY 平面のみ / v1)
    new_x = x * math.cos(coin_angle) - y * math.sin(coin_angle)
    new_y = x * math.sin(coin_angle) + y * math.cos(coin_angle)
    new_z = z   # v1: Z 軸は不変 (v2: ZW 平面は θ/φ で回転)
    best, best_d = ICOSAHEDRON_VERTICES[0], float('inf')
    for v in ICOSAHEDRON_VERTICES:
        d = (v[0]-new_x)**2 + (v[1]-new_y)**2 + (v[2]-new_z)**2
        if d < best_d:
            best_d = d; best = v
    return best, 1


def run_quantum_walk(
    start_bits: list[int],
    coin_angle: float,
    steps:      int = 5,
) -> dict:
    """[v1] 正二十面体グラフ上の量子ウォーク → 空間鍵生成。"""
    pos  = vertex_from_qubits(start_bits)
    path = [pos]
    for _ in range(steps):
        pos, _ = quantum_walk_step(pos, coin_angle)
        path.append(pos)
    final = path[-1]
    raw   = f"{final[0]:.6f},{final[1]:.6f},{final[2]:.6f}:{coin_angle:.4f}"
    return {
        "start":       path[0],
        "final":       final,
        "steps":       steps,
        "spatial_key": hashlib.sha256(raw.encode()).hexdigest()[:24],
        "coin_angle":  round(coin_angle, 4),
    }


# ─────────────────────────────────────────────
#  v1 量子マークル木
#  ※ v2 は crypto_key (combined_key) で各ブランチを暗号化
#     → b_popkivy_os.quantum_merkle_128() 参照
# ─────────────────────────────────────────────
def quantum_merkle_hash(leaves: list[str]) -> dict:
    """[v1] 128q → 13q デモ相当のマークルハッシュ (暗号鍵なし)。"""
    if not leaves:
        return {"root": "", "depth": 0, "branches": []}
    layer    = [hashlib.sha256(l.encode()).hexdigest()[:16] for l in leaves]
    branches = [layer[:]]
    while len(layer) > 1:
        next_layer = []
        for i in range(0, len(layer), 2):
            pair = layer[i] + (layer[i+1] if i+1 < len(layer) else layer[i])
            next_layer.append(hashlib.sha256(pair.encode()).hexdigest()[:16])
        layer = next_layer
        branches.append(layer[:])
    return {"root": layer[0], "depth": len(branches), "branches": branches}


# ─────────────────────────────────────────────
#  v1 シグマプロトコル (8q スワップテスト代理)
#  ※ v2 は 9q × 4ch 並列 → b_popkivy_os._sigma_channel() 参照
# ─────────────────────────────────────────────
def sigma_verify(
    auth_sign:  list[float],
    spatial_key: str,
    punch_bits:  list[int],
) -> dict:
    """[v1] 8q シグマ検証 — auth_sign × spatial_key × punch_bits の内積推定。"""
    sign_hash = hashlib.sha256(json.dumps(auth_sign, sort_keys=True).encode()).hexdigest()[:8]
    key_hash  = hashlib.sha256(spatial_key.encode()).hexdigest()[:8]
    bit_hash  = hashlib.sha256("".join(str(b) for b in punch_bits).encode()).hexdigest()[:8]
    combined  = hashlib.sha256(f"{sign_hash}{key_hash}{bit_hash}".encode()).hexdigest()
    meas_int  = int(combined[:2], 16) % 16
    fidelity  = round(1.0 - meas_int / 16.0, 4)
    return {
        "passed":    fidelity >= 0.75,
        "fidelity":  fidelity,
        "challenge": combined[:8],
        "meas_int":  meas_int,
    }


# ══════════════════════════════════════════════════════════════════════════
#  内部実装 A: v1 136q パイプライン (保存・フォールバック)
# ══════════════════════════════════════════════════════════════════════════
def _legacy_136q(
    mente_value: float,
    punch_bits:  list[int],
    auth_sign:   list[float] | None = None,
    walk_steps:  int | None = None,
) -> dict:
    """
    [v1 — 136q] 旧 PopKivy-OS 実装。
    正二十面体 3D ウォーク × 8q シグマ × マークルハッシュ。
    USE_420Q=False 時、または 420q インポートが失敗した際のフォールバック。
    """
    coin_angle = mente_value * math.pi / 4

    bits_a = punch_bits[:5]   if len(punch_bits) >= 5  else [0]*5
    bits_b = punch_bits[5:10] if len(punch_bits) >= 10 else [0]*5
    flags  = punch_bits[10:13] if len(punch_bits) >= 13 else [0]*3

    steps  = walk_steps or max(3, int(mente_value * 2))
    walk_a = run_quantum_walk(bits_a, coin_angle, steps)
    walk_b = run_quantum_walk(bits_b, coin_angle + math.pi/8, steps)

    leaves = [f"{walk_a['final']}", f"{walk_b['final']}", "".join(str(b) for b in flags)]
    merkle = quantum_merkle_hash(leaves)

    _sign  = auth_sign if auth_sign is not None else [0.5, 0.3, 0.7, 0.2, 0.8, 0.4]
    sigma  = sigma_verify(_sign, walk_a["spatial_key"], punch_bits)

    # 三項演算子で walk_mod を決定 (steps の深さに応じてモディファイア変化)
    walk_mod = (
        0.95 if steps < 3  else   # 浅い: 単純経路
        1.00 if steps <= 5 else   # 標準: ibm_marrakesh 推奨レンジ
        1.02 if steps <= 7 else   # 深い: 複雑多面体経路
        1.04                      # 超深層: 高次元拡散
    )
    sigma_mod = 1.02 if sigma["passed"] else 0.90   # 認証成否で ±修正
    flag_mod  = round(1.0 + sum(flags) * 0.01, 4)  # 各フラグ +1%

    return {
        "popkivy_mod":   round(walk_mod * sigma_mod * flag_mod, 6),
        "coin_angle":    round(coin_angle, 4),
        "walk_steps":    steps,
        "walk_mod":      walk_mod,
        "sigma":         sigma,
        "sigma_mod":     sigma_mod,
        "flag_mod":      flag_mod,
        "merkle_root":   merkle["root"],
        "spatial_key_a": walk_a["spatial_key"],
        "spatial_key_b": walk_b["spatial_key"],
        "vertex_a":      [round(v, 4) for v in walk_a["final"]],
        "vertex_b":      [round(v, 4) for v in walk_b["final"]],
        "qasm_ref":      "POPKIVY_QASM_v1_13qubit",
        "_engine":       "136q-legacy",
    }


# ══════════════════════════════════════════════════════════════════════════
#  内部実装 B: v2 420q パイプライン (稼働中)
# ══════════════════════════════════════════════════════════════════════════
def _active_420q(
    mente_value: float,
    punch_bits:  list[int],
    auth_sign:   list[float] | None = None,
    walk_steps:  int | None = None,
    soul_mark:   str = "",
) -> dict:
    """
    [v2 — 420q] a_popkivy_os (256q) + b_popkivy_os (164q) 統合パイプライン。
    600-cell 4D ウォーク × 4ch シグマ × per-FIKU soul_mark 検証。
    インポート失敗時は _legacy_136q() に自動フォールバック。
    """
    try:
        from b_popkivy_os import run_420q

        _sign = auth_sign if auth_sign is not None else [0.5, 0.3, 0.7, 0.2, 0.8, 0.4]

        result = run_420q(
            punch_bits   = punch_bits,
            mente_3layer = mente_value,
            auth_sign    = _sign,
            soul_mark    = soul_mark,
            walk_steps   = walk_steps,
        )

        # v2 結果を v1 互換フォーマットに整形 (後方互換)
        a = result.get("a_result", {})
        b = result.get("b_result", {})

        walk_a_v  = a.get("walk_a", {}).get("vertex_4d", [0]*4)
        walk_b_v  = a.get("walk_b", {}).get("vertex_4d", [0]*4)
        walk_dist = a.get("walk_a", {}).get("walk_distance", 0)

        # 三項演算子で walk_steps を整理
        effective_steps = walk_steps if walk_steps is not None else max(3, int(mente_value * 2))

        return {
            "popkivy_mod":   result["popkivy_mod"],
            "coin_angle":    round(mente_value * math.pi / 4, 4),
            "walk_steps":    effective_steps,
            "walk_mod":      result.get("walk_mod_a", 1.0),
            "b_mod":         result.get("b_mod", 1.0),
            # シグマ情報 (v2: 4ch 分 avg を sigma 互換に変換)
            "sigma": {
                "passed":   b.get("channels_passed", 0) >= 2,     # 2ch以上で通過
                "fidelity": b.get("avg_fidelity", 0.0),
                "channels": b.get("channels_passed", 0),
            },
            "sigma_mod":     1.02 if b.get("channels_passed", 0) >= 2 else 0.90,
            "flag_mod":      round(1.0 + sum(punch_bits[10:13]) * 0.01, 4)
                             if len(punch_bits) >= 13 else 1.0,
            "merkle_root":   b.get("merkle", {}).get("root", ""),
            "spatial_key_a": a.get("combined_key", "")[:24],
            "spatial_key_b": a.get("combined_key", "")[8:32],
            "vertex_a":      [round(v, 4) for v in walk_a_v],
            "vertex_b":      [round(v, 4) for v in walk_b_v],
            "walk_distance": round(walk_dist, 4),
            "hyperplane":    "600-cell (120 vertices)",
            "separation_4d": a.get("separation_4d", 0),
            "qasm_ref":      "A_POPKIVY_QASM_v2_256q + B_POPKIVY_QASM_v1_164q",
            "_engine":       "420q-active",
            "_detail":       result,     # b_popkivy_os の完全出力を格納
        }

    except Exception as e:
        # 420q インポート失敗 → 旧実装に安全フォールバック
        fallback = _legacy_136q(mente_value, punch_bits, auth_sign, walk_steps)
        fallback["_fallback_reason"] = str(e)
        fallback["_engine"]          = "136q-fallback"
        return fallback


# ══════════════════════════════════════════════════════════════════════════
#  公開 API — 三項演算子で v1/v2 を選択
# ══════════════════════════════════════════════════════════════════════════
def calc_popkivy_mod(
    mente_value: float,
    punch_bits:  list[int],
    auth_sign:   list[float] | None = None,
    walk_steps:  int | None = None,
    soul_mark:   str = "",
) -> dict:
    """
    PopKivy-OS MENTE 第4層モディファイア (後方互換 API)。

    USE_420Q=True  → _active_420q()  : 600-cell 4D × 4ch シグマ (420q)
    USE_420Q=False → _legacy_136q()  : 正二十面体 3D × 8q シグマ (136q)

    設計思想の核心 (v1/v2 共通):
      「多面体空間における量子ウォークの深さと
       シグマ検証の成功確率が MENTE に反映される」
    """
    return (
        _active_420q(mente_value, punch_bits, auth_sign, walk_steps, soul_mark)
        if USE_420Q
        else _legacy_136q(mente_value, punch_bits, auth_sign, walk_steps)
    )


# ══════════════════════════════════════════════════════════════════════════
#  デモ実行
# ══════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    bits = [int(b) for b in "0100110011111"]  # ibm_marrakesh

    print(f"=== PopKivy-OS  (USE_420Q={USE_420Q}) ===")
    result = calc_popkivy_mod(
        mente_value = 2.496,
        punch_bits  = bits,
        auth_sign   = [0.18, -0.23, -0.16, -0.02, -0.47, -0.61],
        soul_mark   = "983c0018c6ba5ce9",
    )
    print(f"engine      : {result['_engine']}")
    print(f"popkivy_mod : {result['popkivy_mod']}")
    print(f"coin_angle  : {result['coin_angle']}")
    print(f"walk_steps  : {result['walk_steps']}")
    print(f"merkle_root : {result['merkle_root']}")
    print(f"sigma passed: {result['sigma']['passed']}  fidelity={result['sigma']['fidelity']}")
    if result["_engine"].startswith("420q"):
        print(f"hyperplane  : {result.get('hyperplane')}")
        print(f"separation4D: {result.get('separation_4d')}")
        print(f"b_mod       : {result.get('b_mod')}")
    print()

    # USE_420Q=False で旧実装を直接確認
    print("--- legacy 136q (直接呼び出し) ---")
    leg = _legacy_136q(2.496, bits, [0.18, -0.23, -0.16, -0.02, -0.47, -0.61])
    print(f"engine      : {leg['_engine']}")
    print(f"popkivy_mod : {leg['popkivy_mod']}")
    print(f"vertex_a    : {leg['vertex_a']}")
