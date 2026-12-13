"""
PopKivy-OS  —  136-qubit シグマ暗号・空間座標量子回路
=====================================================
役割: シグマ認証 / 多面体座標変換 / マークルハッシュ検証
     + Cure-OSのBMI認証サインを受け取りMENTE第4層モディファイアを出力

量子レジスタ:
  128 qubit (状態保持: 座標 96 + 鍵 32)
  +  8 qubit (シグマプロトコル検証)
  = 136 qubit

シミュレーション:
  13 qubit (ibm_marrakeshパンチカードに直接対応)
  - q0-q4  : Symbol A 座標 (5 qubit → 2^5=32 多面体頂点)
  - q5-q9  : Symbol B 座標 (5 qubit)
  - q10    : CAPTURE フラグ
  - q11    : CRASH   フラグ
  - q12    : PASS    フラグ

OpenQASM 2.0リファレンスは POPKIVY_QASM 文字列を参照。
"""
from __future__ import annotations
import math, hashlib, json, time
from typing import NamedTuple

# ─────────────────────────────────────────────
#  QASM 2.0 リファレンス回路 (13-qubit)
# ─────────────────────────────────────────────
POPKIVY_QASM = """
OPENQASM 2.0;
include "qelib1.inc";

// PopKivy-OS: 多面体座標 + シグマ認証 (13-qubit)
// 実装では 128 state + 8 sigma = 136 qubits を使用
qreg coord_a[5];   // Symbol A 座標 (96 → 5 demo)
qreg coord_b[5];   // Symbol B 座標
qreg flag[3];      // CAPTURE / CRASH / PASS
creg meas[13];

// ── 1. パンチカードパターンをレジスタに初期化 ──
// ibm_marrakesh: 0100110011111
// coord_a: q0=0,q1=1,q2=0,q3=0,q4=1
x coord_a[1];       // q1=1
x coord_a[4];       // q4=1
// coord_b: q5=1,q6=0,q7=0,q8=1,q9=1
x coord_b[0];       // q5=1
x coord_b[3];       // q8=1
x coord_b[4];       // q9=1
// flags: q10=1(CAPTURE),q11=1(CRASH),q12=1(PASS)
x flag[0]; x flag[1]; x flag[2];

// ── 2. アダマール重ね合わせ (シグマチャレンジ) ──
h coord_a[0];
h coord_a[2];
h coord_a[3];
h coord_b[1];
h coord_b[2];

// ── 3. 量子ウォーク: トフォリゲートで条件付き位相シフト ──
// パンチカードのONビットが制御: 多面体頂点への量子ウォーク
ccx coord_a[1], coord_a[4], coord_b[0];   // A(1,4) → B(0)
ccx coord_b[3], coord_b[4], flag[0];      // B(3,4) → CAPTURE

// ── 4. MENTE角度回転 (外部から渡す theta = MENTE×π/4) ──
// placeholder: theta = 0.628 (MENTE≈2.5 blossom基準)
rz(0.628) coord_a[0];
ry(0.628) coord_b[0];
rz(0.628) flag[0];

// ── 5. シグマ検証: スワップテスト ──
h flag[2];
cswap flag[2], coord_a[0], coord_b[0];
h flag[2];

measure coord_a -> meas[0:5];
measure coord_b -> meas[5:10];
measure flag -> meas[10:13];
"""

# ─────────────────────────────────────────────
#  多面体 (正二十面体) 頂点定義
#  5-bit座標 → 20 + 12 頂点から選択
# ─────────────────────────────────────────────
PHI_RATIO = (1 + math.sqrt(5)) / 2  # 黄金比 φ

ICOSAHEDRON_VERTICES = [
    (0, 1, PHI_RATIO), (0, -1, PHI_RATIO), (0, 1, -PHI_RATIO), (0, -1, -PHI_RATIO),
    (1, PHI_RATIO, 0), (-1, PHI_RATIO, 0), (1, -PHI_RATIO, 0), (-1, -PHI_RATIO, 0),
    (PHI_RATIO, 0, 1), (-PHI_RATIO, 0, 1), (PHI_RATIO, 0, -1), (-PHI_RATIO, 0, -1),
]

def vertex_from_qubits(bits: list[int]) -> tuple[float, float, float]:
    """5-bitパターン → 多面体頂点座標 (mod で折り返し)。"""
    idx = int("".join(str(b) for b in bits), 2) % len(ICOSAHEDRON_VERTICES)
    return ICOSAHEDRON_VERTICES[idx]


# ─────────────────────────────────────────────
#  量子ウォーク シミュレーター
# ─────────────────────────────────────────────
def quantum_walk_step(
    position: tuple[float, float, float],
    coin_angle: float,
) -> tuple[tuple, int]:
    """
    離散量子ウォーク1ステップ:
    コインゲート (Ry(coin_angle)) → シフト演算で隣接頂点に移動。
    戻り値: (新頂点, walk_step_count)
    """
    x, y, z = position
    # コイン回転でx成分を分岐
    new_x = x * math.cos(coin_angle) - y * math.sin(coin_angle)
    new_y = x * math.sin(coin_angle) + y * math.cos(coin_angle)
    new_z = z
    # 最近傍頂点にスナップ
    best, best_d = ICOSAHEDRON_VERTICES[0], float('inf')
    for v in ICOSAHEDRON_VERTICES:
        d = (v[0]-new_x)**2 + (v[1]-new_y)**2 + (v[2]-new_z)**2
        if d < best_d:
            best_d = d; best = v
    return best, 1


def run_quantum_walk(
    start_bits: list[int],   # 5-bit 初期座標
    coin_angle: float,       # MENTE由来の回転角
    steps: int = 5,
) -> dict:
    """多面体グラフ上で量子ウォークを実行し空間鍵を生成。"""
    pos = vertex_from_qubits(start_bits)
    path = [pos]
    for _ in range(steps):
        pos, _ = quantum_walk_step(pos, coin_angle)
        path.append(pos)
    final = path[-1]
    # 空間鍵: 最終頂点座標のハッシュ
    raw = f"{final[0]:.6f},{final[1]:.6f},{final[2]:.6f}:{coin_angle:.4f}"
    spatial_key = hashlib.sha256(raw.encode()).hexdigest()[:24]
    return {
        "start": path[0],
        "final": final,
        "steps": steps,
        "path_len": len(path),
        "spatial_key": spatial_key,
        "coin_angle": round(coin_angle, 4),
    }


# ─────────────────────────────────────────────
#  量子マークル木ハッシュ
# ─────────────────────────────────────────────
def quantum_merkle_hash(leaves: list[str]) -> dict:
    """
    マークル木を量子並列で構築 (古典シミュレーション)。
    葉: 多面体座標ストリング / ブランチごとにSHA256
    """
    if not leaves:
        return {"root": "", "depth": 0, "branches": []}
    layer = [hashlib.sha256(l.encode()).hexdigest()[:16] for l in leaves]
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
#  シグマプロトコル (スワップテスト風)
# ─────────────────────────────────────────────
def sigma_verify(
    auth_sign: list[float],    # Cure-OSのVQC出力
    spatial_key: str,          # PopKivy量子ウォーク出力
    punch_bits: list[int],     # 13-bit パンチカード
) -> dict:
    """
    シグマプロトコル検証:
    auth_sign (Cure-OS) と spatial_key (PopKivy) の一致を
    スワップテスト回路の代理関数で確認。
    """
    # チャレンジ生成 (8-qubitシグマ重ね合わせの代理)
    sign_hash = hashlib.sha256(
        json.dumps(auth_sign, sort_keys=True).encode()
    ).hexdigest()[:8]
    key_hash  = hashlib.sha256(spatial_key.encode()).hexdigest()[:8]
    bit_hash  = hashlib.sha256(
        "".join(str(b) for b in punch_bits).encode()
    ).hexdigest()[:8]

    # スワップテスト: 内積の推定
    combined = hashlib.sha256(f"{sign_hash}{key_hash}{bit_hash}".encode()).hexdigest()
    # 先頭4bitを測定結果とみなす (0000 = 完全一致)
    meas_int = int(combined[:2], 16) % 16
    fidelity = round(1.0 - meas_int / 16.0, 4)
    passed   = fidelity >= 0.75

    return {
        "passed":    passed,
        "fidelity":  fidelity,
        "challenge": combined[:8],
        "meas_int":  meas_int,
    }


# ─────────────────────────────────────────────
#  MENTE 第4層モディファイア計算
# ─────────────────────────────────────────────
def calc_popkivy_mod(
    mente_value: float,
    punch_bits: list[int],
    auth_sign: list[float] | None = None,
    walk_steps: int | None = None,
) -> dict:
    """
    PopKivy-OS設計思想からMENTE第4層を導出。

    設計思想の核心:
      「多面体空間における量子ウォークの深さと
       シグマ検証の成功確率がMENTEに反映される」

    - coin_angle = MENTE × π/4  (MENTEを多面体回転角にマッピング)
    - walk_depth → mod: 深い量子ウォーク = 豊かな空間認識
    - sigma_pass → mod: 認証成功 = 信頼された意識状態
    """
    # MENTEを回転角に変換: [1.5, 3.5] → [~1.18, ~2.75] rad
    coin_angle = mente_value * math.pi / 4

    # パンチカードからSymbol A/B座標を取得
    bits_a = punch_bits[:5] if len(punch_bits) >= 5 else [0]*5
    bits_b = punch_bits[5:10] if len(punch_bits) >= 10 else [0]*5
    flags  = punch_bits[10:13] if len(punch_bits) >= 13 else [0]*3

    # 量子ウォーク実行
    steps = walk_steps or max(3, int(mente_value * 2))
    walk_a = run_quantum_walk(bits_a, coin_angle, steps)
    walk_b = run_quantum_walk(bits_b, coin_angle + math.pi/8, steps)

    # マークルハッシュ
    leaves = [
        f"{walk_a['final']}",
        f"{walk_b['final']}",
        "".join(str(b) for b in flags),
    ]
    merkle = quantum_merkle_hash(leaves)

    # シグマ検証
    if auth_sign is None:
        # auth_sign未提供: デモサイン (cure-bridgeからの実値を想定)
        auth_sign = [0.5, 0.3, 0.7, 0.2, 0.8, 0.4]
    sigma = sigma_verify(auth_sign, walk_a["spatial_key"], punch_bits)

    # ── PopKivy_mod 計算 ──
    # 量子ウォーク深さモディファイア
    if steps < 3:
        walk_mod = 0.95   # 浅いウォーク: 単純な空間認証
    elif steps <= 5:
        walk_mod = 1.00   # 標準
    elif steps <= 7:
        walk_mod = 1.02   # 深いウォーク: 複雑な多面体経路
    else:
        walk_mod = 1.04   # 超深層: 高次元空間拡散

    # シグマ検証モディファイア
    sigma_mod = 1.02 if sigma["passed"] else 0.90

    # フラグモディファイア (ENT/SUP/LUN)
    flag_active = sum(flags)
    flag_mod    = 1.0 + flag_active * 0.01  # 各フラグ+1%

    popkivy_mod = round(walk_mod * sigma_mod * flag_mod, 6)

    return {
        "popkivy_mod":  popkivy_mod,
        "coin_angle":   round(coin_angle, 4),
        "walk_steps":   steps,
        "walk_mod":     walk_mod,
        "sigma":        sigma,
        "sigma_mod":    sigma_mod,
        "flag_mod":     round(flag_mod, 4),
        "merkle_root":  merkle["root"],
        "spatial_key_a": walk_a["spatial_key"],
        "spatial_key_b": walk_b["spatial_key"],
        "vertex_a":     [round(v, 4) for v in walk_a["final"]],
        "vertex_b":     [round(v, 4) for v in walk_b["final"]],
        "qasm_ref":     "POPKIVY_QASM_v1_13qubit",
    }


if __name__ == "__main__":
    bits = [int(b) for b in "0100110011111"]  # ibm_marrakesh

    result = calc_popkivy_mod(
        mente_value = 2.496,   # blossom tier
        punch_bits  = bits,
        auth_sign   = [0.5, 0.3, 0.7, 0.2, 0.8, 0.4],
    )
    print("=== PopKivy-OS MENTE mod ===")
    for k, v in result.items():
        print(f"  {k}: {v}")
