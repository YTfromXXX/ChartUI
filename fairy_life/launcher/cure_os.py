"""
Cure-OS  —  256-qubit BMI量子回路シミュレーター
=================================================
物理量子プロセッサの代理として、EEG/神経信号を
振幅符号化→QFT周波数分解→VQC分類するパイプラインを
純Python + 標準ライブラリのみで実装。

実際の量子ビット: 192 data + 64 ancilla = 256
シミュレーション:  8 qubit (2^8=256振幅で16ch神経信号を代表)

OpenQASM 2.0リファレンスは CURE_OS_QASM 文字列を参照。
"""
from __future__ import annotations
import cmath, math, json, time
from typing import NamedTuple

# ─────────────────────────────────────────────
#  QASM 2.0 リファレンス回路 (8-qubit demo)
# ─────────────────────────────────────────────
CURE_OS_QASM = """
OPENQASM 2.0;
include "qelib1.inc";

// Cure-OS: EEG振幅符号化 + QFT + VQC (8-qubit demo)
// 実装では 192 data qubits を使用する
qreg data[6];   // 神経信号チャネル (192 → 6 demo)
qreg anc[2];    // アンシラ / 誤り訂正 (64 → 2 demo)
creg meas[6];

// ── 1. 振幅符号化: Ry回転でEEGパワーをエンコード ──
// theta_i = arcsin(sqrt(P_i)) where P_i = normalized EEG power
ry(0.785) data[0];   // ch0: gamma band
ry(1.047) data[1];   // ch1: beta band
ry(1.571) data[2];   // ch2: alpha band
ry(0.524) data[3];   // ch3: theta band
ry(0.262) data[4];   // ch4: delta band
ry(0.785) data[5];   // ch5: mixed

// ── 2. エンタングルメント層 (CNOTラダー) ──
cx data[0], data[1];
cx data[1], data[2];
cx data[2], data[3];
cx data[3], data[4];
cx data[4], data[5];
cx data[5], data[0];  // 周回

// ── 3. 量子フーリエ変換 (QFT) ──
h data[0];
cp(pi/2) data[0], data[1];
cp(pi/4) data[0], data[2];
h data[1];
cp(pi/2) data[1], data[2];
h data[2];
swap data[0], data[2];

// ── 4. VQC: 適応回転ゲート (パラメータは古典最適化で更新) ──
ry(0.314) data[0];
rz(0.628) data[1];
ry(0.471) data[2];
rx(0.157) data[3];

// ── 5. アンシラによるシンドローム測定 ──
cx data[0], anc[0];
cx data[1], anc[0];
cx data[2], anc[1];
cx data[3], anc[1];

measure data -> meas;
"""

# ─────────────────────────────────────────────
#  EEGバンド定義
# ─────────────────────────────────────────────
EEG_BANDS = {
    "GAMMA": (30, 100),   # Hz
    "BETA":  (13, 30),
    "ALPHA": (8,  13),
    "THETA": (4,   8),
    "DELTA": (0.5, 4),
}

class BMIDecodeResult(NamedTuple):
    band:          str         # 優勢帯域
    band_powers:   dict        # {band: normalized power}
    auth_sign:     list[float] # 認証サイン (VQC出力)
    phase_vector:  list[float] # QFT位相成分
    syndrome:      int         # エラーシンドローム (0=clean)
    coherence:     float       # 帯域間コヒーレンス [0,1]
    qasm_ref:      str         # 使用したQASMリファレンス名

# ─────────────────────────────────────────────
#  振幅符号化シミュレーター
# ─────────────────────────────────────────────
def amplitude_encode(powers: list[float]) -> list[complex]:
    """EEGパワーを量子振幅にマッピング。正規化後 arcsin(√P) でRy角を計算。"""
    total = sum(powers) or 1.0
    norm  = [p / total for p in powers]
    n     = len(powers)
    state = [complex(0)] * (2**n)
    # 各チャネルの寄与を重ね合わせ
    for i, p in enumerate(norm):
        amp = math.sqrt(p)
        idx = 1 << i
        state[idx] = complex(amp, 0)
    # 正規化
    mag = math.sqrt(sum(abs(a)**2 for a in state)) or 1.0
    return [a / mag for a in state]


def mini_qft(state: list[complex]) -> list[complex]:
    """ミニQFT: 2^n点量子フーリエ変換 (DFT行列実装)。"""
    n = len(state)
    out = [complex(0)] * n
    for k in range(n):
        for j in range(n):
            angle = 2 * math.pi * j * k / n
            out[k] += state[j] * cmath.exp(complex(0, angle))
        out[k] /= math.sqrt(n)
    return out


def vqc_classify(qft_state: list[complex], params: list[float]) -> list[float]:
    """変分量子分類器: 位相角度 → 認証サイン (簡易実装)。"""
    magnitudes = [abs(a) for a in qft_state[:8]]
    signs = []
    for i, (m, p) in enumerate(zip(magnitudes, params)):
        rot   = m * math.cos(p) - (1 - m) * math.sin(p)
        signs.append(round(rot, 6))
    return signs


# ─────────────────────────────────────────────
#  Cure-OS メインパイプライン
# ─────────────────────────────────────────────
# VQCパラメータ (ユーザー脳波パターンで古典最適化される)
_DEFAULT_VQC_PARAMS = [0.314, 0.628, 0.471, 0.157, 0.785, 1.047, 0.524, 0.262]

# ─────────────────────────────────────────────
#  Cure-BMI 個別化 (per-FIKU VQCキャリブレーション)
# ─────────────────────────────────────────────
import hashlib as _hashlib

_BAND_ANGLES = {
    "GAMMA": 0.628,  # γ: 高周波注意 → Ry大
    "BETA":  0.471,  # β: 集中/覚醒
    "ALPHA": 0.785,  # α: リラックス
    "THETA": 0.314,  # θ: 瞑想/創造
    "DELTA": 0.157,  # δ: 深睡眠
}


def calibrate_vqc(
    fiku_id:   str,
    band_sig:  str = "ALPHA",
    soul_mark: str = "",
) -> list[float]:
    """
    per-FIKU VQCパラメータを導出する。
    fiku_id + soul_mark のハッシュ → 個人固有のRy角オフセットを計算。
    band_sig: 支配的なEEGバンド (Cure-OS decode_bmi().band)
    """
    seed = _hashlib.sha256(f"{fiku_id}:{soul_mark}:{band_sig}".encode()).hexdigest()
    base_angle = _BAND_ANGLES.get(band_sig, 0.471)

    # 8パラメータをシードから生成 (各2バイト → 0〜2π)
    params = []
    for i in range(8):
        raw = int(seed[i*2 : i*2+2], 16)          # 0–255
        offset = (raw / 255.0) * 0.4 - 0.2        # -0.2〜+0.2 ラジアン
        angle  = base_angle + offset * (1 + i * 0.1)
        params.append(round(angle % (2 * math.pi), 6))

    return params


def vqc_profile(
    fiku_id:    str,
    soul_mark:  str = "",
    raw_powers: dict | None = None,
) -> dict:
    """
    FIKU固有のBMIプロファイルを生成。
    個別化されたVQCパラメータでdecode_bmiを実行し、
    auth_signとband情報をプロファイルとして返す。
    """
    # 一旦デフォルトパラメータでband検出
    base = decode_bmi(raw_powers=raw_powers)
    # FIKU固有パラメータでキャリブレーション
    personalized_params = calibrate_vqc(fiku_id, base.band, soul_mark)
    # 個別化パラメータで再デコード
    result = decode_bmi(raw_powers=raw_powers, vqc_params=personalized_params)

    return {
        "fiku_id":           fiku_id,
        "band":              result.band,
        "band_powers":       result.band_powers,
        "auth_sign":         result.auth_sign,
        "vqc_params":        personalized_params,
        "coherence":         result.coherence,
        "syndrome":          result.syndrome,
        "phase_vector":      result.phase_vector,
        "personalized":      True,
        "qubit_config":      "192q-data + 64q-ancilla = 256q",
    }


def decode_bmi(
    raw_powers: dict[str, float] | None = None,
    vqc_params: list[float] | None = None,
) -> BMIDecodeResult:
    """
    BMI信号を量子回路でデコードし認証サインを抽出。
    raw_powers: {GAMMA, BETA, ALPHA, THETA, DELTA} → power値 (未指定はデモ値)
    """
    if raw_powers is None:
        # cure_oracle.bmi デモ値に相当
        raw_powers = {"GAMMA":0.18,"BETA":0.25,"ALPHA":0.30,"THETA":0.17,"DELTA":0.10}

    params = vqc_params or _DEFAULT_VQC_PARAMS
    bands  = ["GAMMA","BETA","ALPHA","THETA","DELTA"]
    powers = [raw_powers.get(b, 0.1) for b in bands]

    # 1. 振幅符号化
    state = amplitude_encode(powers)
    # 2. QFT
    qft_state = mini_qft(state)
    # 3. VQC
    auth_sign = vqc_classify(qft_state, params)
    # 4. 位相成分
    phases = [cmath.phase(a) for a in qft_state[:8]]
    # 5. シンドローム (簡易: 偶数パリティ)
    bits = [1 if abs(a) > 0.1 else 0 for a in state[:8]]
    syndrome = sum(bits) % 2
    # 6. コヒーレンス (バンド間相関)
    total = sum(powers) or 1.0
    max_p = max(powers)
    dominant_band = bands[powers.index(max_p)]
    coherence = round(max_p / total, 4)

    return BMIDecodeResult(
        band         = dominant_band,
        band_powers  = {b: round(p / total, 4) for b, p in zip(bands, powers)},
        auth_sign    = auth_sign[:6],
        phase_vector = [round(p, 4) for p in phases],
        syndrome     = syndrome,
        coherence    = coherence,
        qasm_ref     = "CURE_OS_QASM_v1_8qubit_demo",
    )


if __name__ == "__main__":
    result = decode_bmi()
    print("=== Cure-OS BMI Decode ===")
    print(f"Dominant band : {result.band}")
    print(f"Band powers   : {result.band_powers}")
    print(f"Auth sign     : {result.auth_sign}")
    print(f"Coherence     : {result.coherence}")
    print(f"Syndrome      : {'CLEAN' if result.syndrome==0 else 'ERROR'}")
    print(f"\n--- QASM Reference ---")
    print(CURE_OS_QASM[:400], "...")
