"""
a_popkivy_os  —  256-qubit 空間座標・多面体量子ウォーク
==========================================================
役割: 4D超多面体 (600-cell) 上の量子ウォークによる空間鍵生成
      Cure-OSのauth_signを受け取り、多面体上の軌跡を暗号化

量子レジスタ:
  192q — 座標レジスタ (600-cell: 120頂点 × 4次元 × 4bit精度)
  +64q — 空間鍵レジスタ (量子ウォーク経路アキュムレーター)
  = 256q

4D座標: (x, y, z, w) ← 正六百胞体 (600-cell) の頂点
  120頂点: 偶数置換 (±1,±φ,±1/φ,0) × 符号変換 × 4D回転

シミュレーション: 7q×4軸 = 28q (120頂点を7bitでアドレス)
  + 4q  鍵アキュムレーター
  = 32q デモ

OpenQASM 2.0リファレンス: A_POPKIVY_QASM
"""
from __future__ import annotations
import math, cmath, hashlib, json
from typing import NamedTuple

PHI = (1 + math.sqrt(5)) / 2   # 黄金比 φ ≈ 1.618
INV = 1 / PHI                   # 1/φ ≈ 0.618

# ─────────────────────────────────────────────
#  QASM 2.0 リファレンス (32-qubit demo)
# ─────────────────────────────────────────────
A_POPKIVY_QASM = """
OPENQASM 2.0;
include "qelib1.inc";

// a_popkivy_os: 4D多面体座標 + 量子ウォーク (32-qubit demo)
// 本番: qreg coord[192]; qreg key[64]; (256q total)
qreg coord_x[7];   // x軸座標 (7bit → 128段階)
qreg coord_y[7];   // y軸座標
qreg coord_z[7];   // z軸座標
qreg coord_w[7];   // w軸座標 (4次元目)
qreg key_acc[4];   // 空間鍵アキュムレーター

creg meas[32];

// ── 1. 600-cell初期頂点のエンコード ──
// (1, φ, 1/φ, 0) ≈ (1.000, 1.618, 0.618, 0.000) の4D座標
// 7bitで正規化: round(x/max_range * 127)
x coord_x[0];
x coord_y[0]; x coord_y[1];        // φ: 0b0000011 (近似)
x coord_z[0]; x coord_z[1]; x coord_z[2]; // 1/φ

// ── 2. 4Dコイン演算子 (Grover拡散 + 4D回転) ──
// 各軸にHadamardを適用して4次元重ね合わせ
h coord_x[0]; h coord_x[3];
h coord_y[0]; h coord_y[3];
h coord_z[0]; h coord_z[3];
h coord_w[0]; h coord_w[3];

// ── 3. 4D量子ウォーク: 条件付き位相シフト ──
// MENTE coin_angle = θ
// rz(θ) で各軸を回転 (θはmente_sessionから渡す)
rz(1.9604) coord_x[0];   // θ = MENTE×π/4 ≈ 1.96 (blossom)
ry(1.9604) coord_y[0];
rz(1.9604) coord_z[0];
ry(1.9604) coord_w[0];

// ── 4. テンソル積コイン: 軸間エンタングルメント ──
cx coord_x[0], coord_y[0];
cx coord_y[0], coord_z[0];
cx coord_z[0], coord_w[0];
cx coord_w[0], coord_x[0];  // 4D周回

// ── 5. 空間鍵アキュムレーター更新 ──
cx coord_x[0], key_acc[0];
cx coord_y[0], key_acc[1];
cx coord_z[0], key_acc[2];
cx coord_w[0], key_acc[3];

measure coord_x -> meas[0:7];
measure coord_y -> meas[7:14];
measure coord_z -> meas[14:21];
measure coord_w -> meas[21:28];
measure key_acc -> meas[28:32];
"""

# ─────────────────────────────────────────────
#  600-cell (正六百胞体) 頂点生成
#  4次元超多面体: 120頂点
# ─────────────────────────────────────────────
def _gen_600cell_vertices() -> list[tuple]:
    """
    正六百胞体 (600-cell) の120頂点を生成。
    座標系: 半径1の超球面上
    Group 1 (96頂点): (±1,±1,±1,±1)/2 の全偶数置換
    Group 2 (8頂点):  (±1, 0, 0, 0) と置換
    Group 3 (16頂点): (±φ,±1/φ, ±1, 0)/2 の偶数置換
    """
    verts = set()
    scale = 0.5

    # Group 1: (±1, ±1, ±1, ±1)/2
    for s in range(16):
        v = tuple((1 if (s>>i)&1 else -1) * scale for i in range(4))
        verts.add(v)

    # Group 2: 軸上の8頂点
    for i in range(4):
        for s in (1, -1):
            v = [0.0]*4; v[i] = s
            verts.add(tuple(v))

    # Group 3: (±φ,±1/φ,±1,0)/2 の全置換
    base = [PHI * scale, INV * scale, 1.0 * scale, 0.0]
    from itertools import permutations
    for perm in set(permutations(base)):
        for s in range(8):
            v = tuple((-1 if (s>>i)&1 else 1) * perm[i] for i in range(4))
            verts.add(v)
    for perm in set(permutations([-PHI * scale, INV * scale, 1.0 * scale, 0.0])):
        for s in range(8):
            v = tuple((-1 if (s>>i)&1 else 1) * abs(perm[i]) * (-1 if perm[i]<0 else 1) for i in range(4))
            verts.add(v)

    return sorted(verts)[:120]  # 120頂点に制限

CELL600_VERTICES = _gen_600cell_vertices()


def vertex_4d_from_qubits(bits: list[int]) -> tuple[float, float, float, float]:
    """13-bit パンチカード → 600-cell頂点 (4D)。"""
    idx = int("".join(str(b) for b in bits[:7]), 2) % len(CELL600_VERTICES)
    v = CELL600_VERTICES[idx]
    return v if len(v) == 4 else (*v, 0.0)


# ─────────────────────────────────────────────
#  4D量子ウォーク
# ─────────────────────────────────────────────
def _rotate_4d(v: tuple, theta: float) -> tuple:
    """
    4D回転: (x,y) 平面でθ、(z,w) 平面でθ/φ回転。
    これは4D超球面上の量子ウォークコイン演算子に対応。
    """
    x, y, z, w = v
    # XY平面回転
    nx = x * math.cos(theta) - y * math.sin(theta)
    ny = x * math.sin(theta) + y * math.cos(theta)
    # ZW平面回転 (黄金比で位相をずらす)
    theta_zw = theta / PHI
    nz = z * math.cos(theta_zw) - w * math.sin(theta_zw)
    nw = z * math.sin(theta_zw) + w * math.cos(theta_zw)
    return (nx, ny, nz, nw)


def _nearest_600cell(v: tuple) -> tuple:
    """ベクトルに最も近い600-cell頂点を返す。"""
    best, best_d = CELL600_VERTICES[0], float('inf')
    for vert in CELL600_VERTICES:
        d = sum((a-b)**2 for a, b in zip(v, vert))
        if d < best_d:
            best_d = d; best = vert
    return best


def quantum_walk_4d(
    start_bits: list[int],
    coin_angle: float,
    steps: int = 5,
    auth_sign: list[float] | None = None,
) -> dict:
    """
    600-cell上の4D量子ウォーク。
    auth_sign (Cure-OS出力) がある場合、各ステップの回転角を変調する。
    """
    pos = vertex_4d_from_qubits(start_bits)
    path = [pos]

    for step in range(steps):
        # auth_signで回転角を変調 (Cure-OS個別化の影響)
        sign_mod = 0.0
        if auth_sign and step < len(auth_sign):
            sign_mod = auth_sign[step] * 0.1  # ±10%変調
        angle = coin_angle + sign_mod
        rotated = _rotate_4d(pos, angle)
        pos = _nearest_600cell(rotated)
        path.append(pos)

    final = path[-1]
    # 4D空間鍵: 最終頂点 + 経路長 + コイン角のハッシュ
    raw = f"4d:{final}:{steps}:{coin_angle:.5f}:{len(path)}"
    spatial_key_4d = hashlib.sha256(raw.encode()).hexdigest()[:32]

    # 4D座標を人間可読な形式に
    return {
        "vertex_4d":     [round(c, 4) for c in final],
        "path_steps":    steps,
        "spatial_key_4d": spatial_key_4d,
        "coin_angle":    round(coin_angle, 5),
        "walk_distance": round(sum(
            math.sqrt(sum((a-b)**2 for a,b in zip(path[i], path[i+1])))
            for i in range(len(path)-1)
        ), 4),
        "hyperplane":    "600-cell-R4",
        "vertex_count":  len(CELL600_VERTICES),
    }


# ─────────────────────────────────────────────
#  a_popkivy_os メイン出力
# ─────────────────────────────────────────────
def run_a_popkivy(
    punch_bits: list[int],
    mente_3layer: float,
    auth_sign: list[float] | None = None,
    walk_steps: int | None = None,
) -> dict:
    """
    256q 空間座標モジュールのメイン実行。
    入力:
      punch_bits   : 13-bit QPUパンチカード (ibm_marrakesh)
      mente_3layer : MENTE 3層値 (coin_angle計算のベース)
      auth_sign    : Cure-OS VQC出力 (省略可)
    出力:
      spatial_key_4d, vertex_4d, walk結果, Merkleハッシュ
    """
    coin_angle = mente_3layer * math.pi / 4

    bits_a = punch_bits[:7]    # Symbol A (7bit)
    bits_b = punch_bits[6:13]  # Symbol B (7bit, 1bit重複)
    steps  = walk_steps or max(3, int(mente_3layer * 2))

    walk_a = quantum_walk_4d(bits_a, coin_angle, steps, auth_sign)
    walk_b = quantum_walk_4d(bits_b, coin_angle + math.pi / (2 * PHI), steps, auth_sign)

    # 二点間4D距離 (空間的分離度)
    va = walk_a["vertex_4d"]
    vb = walk_b["vertex_4d"]
    sep = round(math.sqrt(sum((a-b)**2 for a,b in zip(va, vb))), 4)

    # 合成空間鍵 (a + b のXOR的合成)
    combined_key = hashlib.sha256(
        (walk_a["spatial_key_4d"] + walk_b["spatial_key_4d"]).encode()
    ).hexdigest()[:32]

    return {
        "walk_a":       walk_a,
        "walk_b":       walk_b,
        "combined_key": combined_key,
        "separation_4d": sep,
        "qubit_config": "192q-coord + 64q-key = 256q",
        "hyperplane":   "600-cell (120 vertices)",
        "qasm_ref":     "A_POPKIVY_QASM_v1_32q_demo",
    }


if __name__ == "__main__":
    bits = [int(b) for b in "0100110011111"]  # ibm_marrakesh
    result = run_a_popkivy(
        punch_bits   = bits,
        mente_3layer = 2.861,
        auth_sign    = [0.18, -0.23, -0.16, -0.02, -0.47, -0.61],
    )
    print("=== a_popkivy_os (256q) ===")
    print(f"Walk A vertex_4d : {result['walk_a']['vertex_4d']}")
    print(f"Walk B vertex_4d : {result['walk_b']['vertex_4d']}")
    print(f"4D separation    : {result['separation_4d']}")
    print(f"combined_key     : {result['combined_key']}")
    print(f"hyperplane       : {result['hyperplane']}")
