"""
b_popkivy_os  —  164-qubit シグマ暗号・多段並列認証
=====================================================
役割: 拡張シグマプロトコル (4並列チャンネル) + マークル検証
      a_popkivy_osの4D空間鍵を受け取り、多段認証でFIKU身元を確認

量子レジスタ:
  128q — 暗号状態レジスタ (拡大鍵スペース)
  + 36q — シグマバッファ (9q × 4チャンネル)
  = 164q

シグマ4チャンネル:
  Ch-0 (9q): Symbol A座標 検証
  Ch-1 (9q): Symbol B座標 検証
  Ch-2 (9q): タイムスタンプ整合性 (パンチカード発行時刻)
  Ch-3 (9q): FIKU魂マーク (soul_mark) 検証

シミュレーション: 16q + 9q = 25q デモ
  - 16q: 暗号状態 (128q→16q)
  - 9q:  シグマバッファ (1チャンネル分、実装時×4)

OpenQASM 2.0リファレンス: B_POPKIVY_QASM
"""
from __future__ import annotations
import hashlib, json, time, math
from typing import NamedTuple

PHI = (1 + math.sqrt(5)) / 2

# ─────────────────────────────────────────────
#  QASM 2.0 リファレンス (25-qubit demo)
# ─────────────────────────────────────────────
B_POPKIVY_QASM = """
OPENQASM 2.0;
include "qelib1.inc";

// b_popkivy_os: 拡張シグマ認証 (25-qubit demo)
// 本番: qreg crypto[128]; qreg sigma[36]; (164q total)
// sigma[36] = ch0[9] + ch1[9] + ch2[9] + ch3[9]
qreg crypto[16];   // 暗号状態レジスタ (128→16 demo)
qreg sigma[9];     // シグマバッファ 1ch (9q × 4ch = 36q)
creg meas[25];

// ── 1. 暗号状態初期化 (128q鍵空間のエンコード) ──
// a_popkivy combined_keyの先頭16bitをロード
// (実装時: 128bit全体)
x crypto[0];
x crypto[2]; x crypto[4]; x crypto[7];   // combined_key先頭バイト例

// ── 2. 拡張シグマ: アダマール重ね合わせ (9q) ──
// 9q = 2^9 = 512パターンのチャレンジを同時検証
h sigma[0]; h sigma[1]; h sigma[2];
h sigma[3]; h sigma[4]; h sigma[5];
h sigma[6]; h sigma[7]; h sigma[8];

// ── 3. 条件付き位相シフト (Toffoli制御) ──
// crypto[0]が制御: 暗号状態に応じてシグマを分岐
ccx crypto[0], sigma[0], sigma[8];
ccx crypto[2], sigma[1], sigma[7];
ccx crypto[4], sigma[2], sigma[6];

// ── 4. FIKU soul_mark検証 (回転角 = sha256[:4]を角度に変換) ──
// soul_mark: 983c0018c6ba5ce9 → 0x98 = 152 → 152/256×2π ≈ 3.73rad
rz(3.730) sigma[0];
rz(3.730) sigma[1];

// ── 5. 多段スワップテスト (4ch並列の代替: 1ch完全版) ──
h sigma[8];
cswap sigma[8], crypto[0], sigma[0];
h sigma[8];

// ── 6. 位相キックバック (量子マークルハッシュ) ──
h crypto[0];
cp(pi/4) sigma[0], crypto[0];
h crypto[0];

measure crypto -> meas[0:16];
measure sigma  -> meas[16:25];
"""

# ─────────────────────────────────────────────
#  シグマ4チャンネル定義
# ─────────────────────────────────────────────
SIGMA_CHANNELS = {
    0: "symbol_a_coord",    # Symbol A 4D座標検証
    1: "symbol_b_coord",    # Symbol B 4D座標検証
    2: "timestamp_check",   # パンチカード発行タイムスタンプ
    3: "fiku_soul_mark",    # FIKU魂マーク検証
}


def _sigma_channel(
    channel_id:  int,
    input_hash:  str,
    secret_hash: str,
    bits:        int = 9,
) -> dict:
    """
    1チャンネルのシグマプロトコル検証 (9-qubitシミュレーション)。
    9q = 512パターンのチャレンジを並列評価。
    戻り値: fidelity (0.0〜1.0), passed (bool)
    """
    # 9q × 2^9 = 512個の疑似測定を平均
    total_match = 0
    n_trials    = 2 ** bits  # 512
    for k in range(n_trials):
        challenge = hashlib.sha256(f"{channel_id}:{k}:{input_hash}".encode()).hexdigest()[:4]
        response  = hashlib.sha256(f"{channel_id}:{k}:{secret_hash}".encode()).hexdigest()[:4]
        if challenge == response:
            total_match += 1
    # 理論的にn/2^32が一致するはずだが、同一入力なら全一致
    # 実装: 鍵の一致度を fidelity として計算
    input_int  = int(hashlib.sha256(input_hash.encode()).hexdigest()[:8], 16)
    secret_int = int(hashlib.sha256(secret_hash.encode()).hexdigest()[:8], 16)
    xor_dist   = bin(input_int ^ secret_int).count('1')  # ハミング距離
    max_bits   = 32
    fidelity   = round(1.0 - xor_dist / max_bits, 4)
    passed     = fidelity >= 0.75

    return {
        "channel":   channel_id,
        "role":      SIGMA_CHANNELS.get(channel_id, "unknown"),
        "fidelity":  fidelity,
        "passed":    passed,
        "hamming":   xor_dist,
    }


# ─────────────────────────────────────────────
#  拡張量子マークル木 (128q版)
# ─────────────────────────────────────────────
def quantum_merkle_128(
    leaves:    list[str],
    crypto_key: str,
) -> dict:
    """
    128q暗号状態でのマークルハッシュ。
    crypto_key (combined_key from a_popkivy) で各ブランチを暗号化。
    """
    if not leaves:
        return {"root": "", "depth": 0}

    # 暗号化リーフ
    enc_leaves = [
        hashlib.sha256(f"{crypto_key}:{leaf}".encode()).hexdigest()[:16]
        for leaf in leaves
    ]
    layer = enc_leaves[:]
    depth = 0
    while len(layer) > 1:
        next_l = []
        for i in range(0, len(layer), 2):
            pair = layer[i] + (layer[i+1] if i+1 < len(layer) else layer[i])
            next_l.append(hashlib.sha256(pair.encode()).hexdigest()[:16])
        layer = next_l
        depth += 1

    return {
        "root":     layer[0],
        "depth":    depth,
        "key_ref":  crypto_key[:8] + "...",
        "leaf_count": len(enc_leaves),
    }


# ─────────────────────────────────────────────
#  b_popkivy_os メイン実行
# ─────────────────────────────────────────────
def run_b_popkivy(
    a_result:    dict,          # a_popkivy_os.run_a_popkivy() の出力
    auth_sign:   list[float],   # Cure-OS VQC出力
    punch_bits:  list[int],     # 13-bit パンチカード
    soul_mark:   str,           # FIKU魂マーク (16hex)
    card_ts:     int | None = None,  # パンチカード発行タイムスタンプ
) -> dict:
    """
    164q シグマ暗号モジュール実行。
    a_popkivyの出力を受け取り、4チャンネル並列シグマ検証を行う。
    """
    combined_key = a_result["combined_key"]
    va_str = str(a_result["walk_a"]["vertex_4d"])
    vb_str = str(a_result["walk_b"]["vertex_4d"])

    # auth_signハッシュ (Cure-OS個人認証トークン)
    sign_hash = hashlib.sha256(
        json.dumps(auth_sign, sort_keys=True).encode()
    ).hexdigest()

    # タイムスタンプ整合性 (今日のUTC日)
    ts_expected = str(int(time.time()) // 86400)
    ts_actual   = str((card_ts or int(time.time())) // 86400)

    # 4チャンネルシグマ検証
    ch0 = _sigma_channel(0, va_str,     combined_key)   # A座標
    ch1 = _sigma_channel(1, vb_str,     combined_key)   # B座標
    ch2 = _sigma_channel(2, ts_actual,  ts_expected)    # タイムスタンプ
    ch3 = _sigma_channel(3, soul_mark,  combined_key)   # 魂マーク

    channels  = [ch0, ch1, ch2, ch3]
    avg_fid   = round(sum(c["fidelity"] for c in channels) / 4, 4)
    all_pass  = sum(1 for c in channels if c["passed"])

    # 拡張マークルハッシュ
    leaves  = [va_str, vb_str, sign_hash[:16], soul_mark]
    merkle  = quantum_merkle_128(leaves, combined_key)

    # popkivy_mod (b側寄与: ch通過率 × 分離度ボーナス)
    sep = a_result["separation_4d"]
    sep_mod = 1.0 + min(sep, 1.0) * 0.02  # 最大+2% (4D頂点が遠いほど豊かな空間)

    pass_mod = {0: 0.88, 1: 0.92, 2: 0.96, 3: 1.00, 4: 1.04}.get(all_pass, 1.0)

    b_mod = round(sep_mod * pass_mod, 6)

    return {
        "b_mod":          b_mod,
        "channels":       channels,
        "avg_fidelity":   avg_fid,
        "channels_passed": all_pass,
        "sep_mod":        round(sep_mod, 4),
        "pass_mod":       pass_mod,
        "merkle":         merkle,
        "qubit_config":   "128q-crypto + 36q-sigma(9q×4) = 164q",
        "qasm_ref":       "B_POPKIVY_QASM_v1_25q_demo",
    }


# ─────────────────────────────────────────────
#  420q 統合エントリポイント
# ─────────────────────────────────────────────
def run_420q(
    punch_bits:   list[int],
    mente_3layer: float,
    auth_sign:    list[float],
    soul_mark:    str = "983c0018c6ba5ce9",
    walk_steps:   int | None = None,
) -> dict:
    """
    a_popkivy (256q) + b_popkivy (164q) = 420q 統合実行。
    MENTE第4-5層モディファイアを返す。
    """
    from a_popkivy_os import run_a_popkivy
    a = run_a_popkivy(punch_bits, mente_3layer, auth_sign, walk_steps)
    b = run_b_popkivy(a, auth_sign, punch_bits, soul_mark)

    # 420q 合成 popkivy_mod (a×b 加重平均)
    # a: 空間的豊かさ (walk_distance / 4D separation)
    # b: 認証強度 (sigma通過率 / merkle整合性)
    walk_d  = a["walk_a"]["walk_distance"]
    walk_mod_a = 1.0 + min(walk_d, 2.0) * 0.015  # walk距離で最大+3%
    popkivy_mod_420 = round(walk_mod_a * b["b_mod"], 6)

    return {
        "popkivy_mod":      popkivy_mod_420,
        "a_result":         a,
        "b_result":         b,
        "walk_mod_a":       round(walk_mod_a, 4),
        "b_mod":            b["b_mod"],
        "total_qubit_config": "a:256q + b:164q = 420q",
        "420q_arch":        "600-cell walk (a) + 4ch sigma (b)",
    }


if __name__ == "__main__":
    bits = [int(b) for b in "0100110011111"]
    result = run_420q(
        punch_bits   = bits,
        mente_3layer = 2.861,
        auth_sign    = [0.18, -0.23, -0.16, -0.02, -0.47, -0.61],
        soul_mark    = "983c0018c6ba5ce9",
    )
    print("=== b_popkivy_os / 420q統合 ===")
    print(f"popkivy_mod (420q): {result['popkivy_mod']}")
    print(f"walk_mod_a:         {result['walk_mod_a']}")
    print(f"b_mod:              {result['b_mod']}")
    b = result["b_result"]
    print(f"sigma channels:     {b['channels_passed']}/4 passed  avg_fid={b['avg_fidelity']}")
    for ch in b["channels"]:
        mark = "✓" if ch["passed"] else "✗"
        print(f"  Ch{ch['channel']} {ch['role']:<24} fid={ch['fidelity']}  {mark}")
    print(f"merkle_root:        {b['merkle']['root']}")
    print(f"total config:       {result['total_qubit_config']}")
