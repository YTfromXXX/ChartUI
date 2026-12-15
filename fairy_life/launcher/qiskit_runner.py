"""
qiskit_runner.py — Cure-OS / PopKivy-OS Qiskit 量子回路実行ランナー
====================================================================
バックエンド自動選択:
  IBM_QUANTUM_TOKEN 環境変数あり → IBM Quantum 実機/シミュレーター
  なし                           → StatevectorSampler (ローカル厳密計算)

IBM Quantum トークンの設定方法:
  環境変数: export IBM_QUANTUM_TOKEN="<your-token>"
  または: claude.ai → Settings → Environments → Secrets に保存

回路一覧:
  build_cure_os_circuit()     Cure-OS BMI デコード      8q demo (192+64→8q)
  build_popkivy_circuit()     PopKivy-OS シグマ認証    13q demo (128+8→13q)
  build_a_popkivy_circuit()   4D 量子ウォーク          25q demo (256→25q)
  build_b_popkivy_circuit()   4ch シグマ認証           25q demo (164→25q)

公開 API:
  run_cure_os(punch_bits, shots)        → BMIDecodeResult 互換 dict
  run_popkivy(punch_bits, mente, shots) → popkivy_mod dict (popkivy_os 互換)
  run_all(punch_bits, mente, shots)     → 両回路を並列実行し統合結果を返す
  get_backend_info()                    → 接続先バックエンド情報
"""
from __future__ import annotations

import hashlib, json, math, os, time
from typing import NamedTuple

# ══════════════════════════════════════════════════════════════════════════
#  バックエンド選択
# ══════════════════════════════════════════════════════════════════════════

_BOTANICAL_CRN_PREFIX = "BOTANICAL:CRN:"

def _parse_botanical_crn(token: str) -> dict | None:
    """
    合成BOTANICAL:CRNトークンを解析。
    形式: BOTANICAL:CRN:<tier>:<instance_id>
    tier: sprout / blossom / bloom / synth
    """
    if not token.startswith(_BOTANICAL_CRN_PREFIX):
        return None
    tail = token[len(_BOTANICAL_CRN_PREFIX):]
    parts = tail.split(":", 1)
    tier        = parts[0].lower() if parts else "synth"
    instance_id = parts[1] if len(parts) > 1 else hashlib.sha256(token.encode()).hexdigest()[:16]
    return {
        "type":        "botanical_synth",
        "tier":        tier,
        "instance_id": instance_id,
        "crn":         token,
        "name":        f"botanical-{tier}",
        "qubits":      "sim-unlimited",
    }


def _get_ibm_backend(token: str, backend_name: str = "ibm_sherbrooke"):
    """
    IBM Quantum バックエンドを取得。
    ibm_marrakesh (27q) / ibm_sherbrooke (127q) / simulator_statevector
    """
    from qiskit_ibm_runtime import QiskitRuntimeService
    service = QiskitRuntimeService(token=token, channel="ibm_quantum_platform")
    # 利用可能な最小キュービット数のバックエンドを選択
    try:
        backend = service.backend(backend_name)
    except Exception:
        # フォールバック: 最初の利用可能なバックエンド
        backends = service.backends(operational=True, simulator=False)
        backend  = backends[0] if backends else service.backend("ibm_sherbrooke")
    return backend, service


def get_backend(backend_name: str | None = None):
    """
    バックエンドを自動選択して返す。
    backend_name: 'ibm_marrakesh', 'ibm_fez' など明示指定可能。
    戻り値: (backend_or_sampler, backend_type, info_dict)

    優先順位:
      1. BOTANICAL:CRN:<tier>  → 合成CRN + StatevectorSampler
      2. 通常トークン           → IBM Quantum 実機
      3. なし                  → StatevectorSampler (ローカル)
    """
    token = os.environ.get("IBM_QUANTUM_TOKEN", "").strip()
    # 環境変数での上書きも受け付ける
    if backend_name is None:
        backend_name = os.environ.get("IBM_QUANTUM_BACKEND", "ibm_sherbrooke")

    # ── 1a. 合成 BOTANICAL:CRN ─────────────────────────────────────────
    if token.startswith(_BOTANICAL_CRN_PREFIX):
        crn_info = _parse_botanical_crn(token)
        from qiskit.primitives import StatevectorSampler
        sampler = StatevectorSampler()
        return sampler, "botanical_synth", crn_info

    # ── 1b. Neo-Circuit:CRN (physical-collapse lineage) ───────────────
    if token.startswith("Neo-Circuit:CRN:"):
        tail  = token[len("Neo-Circuit:CRN:"):]
        parts = tail.split(":", 1)
        tier  = parts[0].lower() if parts else "local_aer"
        iid   = parts[1] if len(parts) > 1 else hashlib.sha256(token.encode()).hexdigest()[:16]

        if tier == "local_aer":
            try:
                from qiskit_aer import AerSimulator
                aer = AerSimulator(method="statevector")
                return aer, "neo_circuit_aer", {
                    "type": "neo_circuit_aer", "tier": "local_aer",
                    "instance_id": iid, "name": "AerSimulator-statevector",
                    "soul_mode": "collapse",
                }
            except ImportError:
                pass
            # Aer not available → StatevectorSampler fallback
            from qiskit.primitives import StatevectorSampler
            sampler = StatevectorSampler()
            return sampler, "botanical_synth", {
                "type": "botanical_synth", "tier": "local_aer_fallback",
                "instance_id": iid, "name": "StatevectorSampler",
                "soul_mode": "collapse",
            }
        else:
            # ibm_quantum tier — treat as regular IBM token
            token = iid  # instance_id = real backend name or token

    # ── 2. IBM Quantum 実機トークン ───────────────────────────────────
    if token:
        try:
            backend, service = _get_ibm_backend(token, backend_name=backend_name)
            return backend, "ibm_quantum", {
                "type":    "ibm_quantum",
                "name":    backend.name,
                "qubits":  backend.num_qubits,
                "token":   token[:8] + "...",
            }
        except Exception as e:
            print(f"[qiskit_runner] IBM Quantum 接続失敗: {e}  →  local fallback")

    # ── 3. ローカル厳密シミュレーション ──────────────────────────────
    from qiskit.primitives import StatevectorSampler
    sampler = StatevectorSampler()
    return sampler, "local_statevector", {
        "type":   "local_statevector",
        "name":   "StatevectorSampler",
        "qubits": "unlimited",
    }


def get_backend_info() -> dict:
    """バックエンド情報のみ取得 (回路実行なし)。"""
    _, btype, info = get_backend()
    return info


# ══════════════════════════════════════════════════════════════════════════
#  量子回路ビルダー
# ══════════════════════════════════════════════════════════════════════════

def build_cure_os_circuit(
    punch_bits: list[int],
    coin_angle: float = 0.785,
) -> "QuantumCircuit":
    """
    Cure-OS BMI デコード回路 (8-qubit demo)。
    q0-q5: EEG データ (6q)、q6-q7: アンシラ (2q)
    punch_bits 先頭 6bit で振幅符号化 → Ry → QFT 代理 → 測定
    """
    from qiskit.circuit import QuantumCircuit

    qc = QuantumCircuit(8, 6, name="cure_os")

    # ── 1. 振幅符号化: punch_bits → Ry 回転 ──────────────────────────────
    # 本番では EEG パワーを Ry 角に変換; デモはパンチカードビットを使用
    for i, bit in enumerate(punch_bits[:6]):
        angle = (math.pi / 2) * bit  # bit=1 → π/2, bit=0 → 0
        qc.ry(angle, i)

    # ── 2. データ-アンシラ CNOT エンタングル ──────────────────────────────
    for i in range(0, 6, 2):
        qc.cx(i, 6)   # 偶数ビット → アンシラ q6
    for i in range(1, 6, 2):
        qc.cx(i, 7)   # 奇数ビット → アンシラ q7

    # ── 3. QFT 代理 (4点 DFT — q0-q3) ───────────────────────────────────
    qc.h(0)
    qc.cp(math.pi / 2, 0, 1)
    qc.cp(math.pi / 4, 0, 2)
    qc.h(1)
    qc.cp(math.pi / 2, 1, 2)
    qc.h(2)
    qc.h(3)

    # ── 4. VQC 代理: coin_angle で Rz 回転 (分類層) ──────────────────────
    for i in range(6):
        qc.rz(coin_angle * (i + 1) * 0.1, i)

    # ── 5. シンドローム測定 ───────────────────────────────────────────────
    qc.measure(range(6), range(6))

    return qc


def build_popkivy_circuit(
    punch_bits: list[int],
    coin_angle: float = 1.96,
) -> "QuantumCircuit":
    """
    PopKivy-OS シグマ認証回路 (13-qubit)。
    q0-q4: Symbol A座標、q5-q9: Symbol B座標、q10-q12: フラグ
    """
    from qiskit.circuit import QuantumCircuit

    qc = QuantumCircuit(13, 13, name="popkivy_sigma")

    bits = (punch_bits + [0]*13)[:13]

    # ── 1. パンチカードパターン初期化 ─────────────────────────────────────
    for i, b in enumerate(bits):
        if b:
            qc.x(i)

    # ── 2. アダマール重ね合わせ (シグマチャレンジ) ───────────────────────
    for i in [0, 2, 3, 6, 7]:
        qc.h(i)

    # ── 3. 量子ウォーク: Toffoli 条件付き位相シフト ─────────────────────
    qc.ccx(1, 4, 5)   # A(1,4) → B(0)
    qc.ccx(8, 9, 10)  # B(3,4) → CAPTURE flag

    # ── 4. MENTE coin_angle 回転 ──────────────────────────────────────────
    qc.rz(coin_angle, 0)
    qc.ry(coin_angle, 5)
    qc.rz(coin_angle, 10)

    # ── 5. シグマ検証: スワップテスト ────────────────────────────────────
    qc.h(12)
    qc.cswap(12, 0, 5)
    qc.h(12)

    # ── 6. 測定 ──────────────────────────────────────────────────────────
    qc.measure(range(13), range(13))

    return qc


def build_a_popkivy_circuit(
    punch_bits:  list[int],
    coin_angle:  float = 1.96,
) -> "QuantumCircuit":
    """
    a_popkivy_os 4D量子ウォーク回路 (13-qubit demo)。
    本番: 192q-coord + 64q-key = 256q  /  デモ: 10q-coord + 3q-key = 13q
    q0-q2: X軸, q3-q5: Y軸, q6-q8: ZW軸, q9-q12: 空間鍵
    """
    from qiskit.circuit import QuantumCircuit

    qc   = QuantumCircuit(13, 13, name="a_popkivy_4d_13q")
    bits = (punch_bits + [0]*13)[:13]
    phi  = (1 + math.sqrt(5)) / 2
    zw_angle = coin_angle / phi   # ZW平面: θ/φ (黄金比による非対称)

    # ── 1. 4D座標: パンチカード bit 初期化 ───────────────────────────────
    for i, b in enumerate(bits[:9]):
        if b:
            qc.x(i)

    # ── 2. 空間鍵レジスタ: アダマール重ね合わせ ──────────────────────────
    for i in range(9, 13):
        qc.h(i)

    # ── 3. XY 平面回転 (θ = coin_angle) ─────────────────────────────────
    for i in range(0, 3):
        qc.ry(coin_angle, i)      # X軸
    for i in range(3, 6):
        qc.rz(coin_angle, i)      # Y軸

    # ── 4. ZW 平面回転 (θ/φ — 黄金比による非対称回転) ──────────────────
    for i in range(6, 9):
        qc.ry(zw_angle, i)        # ZW 軸

    # ── 5. 4D エンタングル: 各軸を空間鍵に結合 ──────────────────────────
    qc.cx(0, 9);  qc.cx(3, 10)
    qc.cx(6, 11); qc.cx(1, 12)

    # ── 6. 測定 ──────────────────────────────────────────────────────────
    qc.measure(range(13), range(13))

    return qc


def build_b_popkivy_circuit(
    punch_bits: list[int],
    soul_angle: float = 3.73,
) -> "QuantumCircuit":
    """
    b_popkivy_os 4chシグマ回路 (13-qubit demo)。
    本番: 128q-crypto + 36q-sigma(9q×4) = 164q  /  デモ: 9q-crypto + 4q-sigma = 13q
    q0-q8: 暗号状態、q9-q12: シグマバッファ (1ch demo)
    """
    from qiskit.circuit import QuantumCircuit

    qc   = QuantumCircuit(13, 13, name="b_popkivy_sigma4ch_13q")
    bits = (punch_bits + [0]*13)[:13]

    # ── 1. 暗号状態初期化 ────────────────────────────────────────────────
    for i, b in enumerate(bits[:9]):
        if b:
            qc.x(i)

    # ── 2. シグマバッファ: アダマール重ね合わせ ──────────────────────────
    for i in range(9, 13):
        qc.h(i)

    # ── 3. FIKU soul_mark 位相 (sha256[:4] → 位相角) ────────────────────
    qc.rz(soul_angle, 9)
    qc.rz(soul_angle, 10)

    # ── 4. スワップテスト (1ch) ──────────────────────────────────────────
    qc.h(12)
    qc.cswap(12, 0, 9)
    qc.h(12)

    # ── 5. 位相キックバック (マークルハッシュ代理) ──────────────────────
    qc.h(0)
    qc.cp(math.pi / 4, 9, 0)
    qc.h(0)

    # ── 6. Toffoli 制御: 暗号状態 → シグマ分岐 ──────────────────────────
    qc.ccx(0, 9, 12)
    qc.ccx(2, 10, 11)

    # ── 7. 測定 ──────────────────────────────────────────────────────────
    qc.measure(range(13), range(13))

    return qc


# ══════════════════════════════════════════════════════════════════════════
#  回路実行ヘルパー
# ══════════════════════════════════════════════════════════════════════════

def _run_circuit(qc, backend_obj, backend_type: str, shots: int) -> dict:
    """
    回路を指定バックエンドで実行し、測定カウントを返す。
    local_statevector → StatevectorSampler.run()
    ibm_quantum       → SamplerV2.run() via RuntimeJob
    """
    if backend_type in ("local_statevector", "botanical_synth"):
        # StatevectorSampler — トランスパイル不要、直接実行
        sampler = backend_obj
        job     = sampler.run([qc], shots=shots)
        result  = job.result()
        pub_res = result[0]
        counts  = pub_res.data.c.get_counts()   # classical register "c" or named
        return counts

    else:
        # IBM Quantum: transpile → SamplerV2 実行
        from qiskit_ibm_runtime import SamplerV2 as Sampler
        from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

        pm      = generate_preset_pass_manager(backend=backend_obj, optimization_level=1)
        isa_qc  = pm.run(qc)
        sampler = Sampler(backend_obj)
        job     = sampler.run([isa_qc], shots=shots)
        result  = job.result()
        pub_res = result[0]
        counts  = pub_res.data.c.get_counts()
        return counts


def _counts_to_probs(counts: dict, n_bits: int) -> list[float]:
    """測定カウント → 確率ベクトル (2^n_bits)。"""
    total  = sum(counts.values())
    probs  = [0.0] * (2 ** n_bits)
    for bitstr, cnt in counts.items():
        clean = bitstr.replace(" ", "")[-n_bits:]  # LSB側を使用
        idx   = int(clean, 2) if all(c in "01" for c in clean) else 0
        if idx < len(probs):
            probs[idx] = cnt / total
    return probs


def _dominant_band(probs6: list[float]) -> str:
    """6q Cure-OS 測定確率 → 支配的 EEG バンド。"""
    # q0-q5 の各ビット確率でバンドを推定
    band_map = {0: "GAMMA", 1: "BETA", 2: "ALPHA", 3: "THETA", 4: "DELTA", 5: "ALPHA"}
    # 最大確率ビット → バンド
    dominant_q = max(range(6), key=lambda i: probs6[1 << i] if (1 << i) < len(probs6) else 0)
    return band_map.get(dominant_q, "ALPHA")


# ══════════════════════════════════════════════════════════════════════════
#  公開 API
# ══════════════════════════════════════════════════════════════════════════

def run_cure_os(
    punch_bits:   list[int],
    shots:        int = 1024,
    backend_name: str | None = None,
) -> dict:
    """
    Cure-OS BMI 回路を実行。
    backend_name: 'ibm_marrakesh' / 'ibm_fez' など明示指定可能。
    戻り値: cure_os.BMIDecodeResult 互換 dict
    """
    backend_obj, btype, binfo = get_backend(backend_name)
    coin_angle = math.pi / 4  # blossom 基準 (MENTE≈2.5)
    qc = build_cure_os_circuit(punch_bits, coin_angle)

    t0     = time.time()
    counts = _run_circuit(qc, backend_obj, btype, shots)
    elapsed = round(time.time() - t0, 3)

    probs6  = _counts_to_probs(counts, 6)
    band    = _dominant_band(probs6)

    # 測定結果からauth_signを導出 (確率振幅の実部を使用)
    auth_sign = [round(math.sqrt(max(probs6[1 << i], 0)) * math.cos(coin_angle * (i+1) * 0.1), 6)
                 for i in range(6)]

    # コヒーレンス: 最大確率 / 全確率
    total_p   = sum(probs6)
    coherence = round(max(probs6) / total_p, 4) if total_p > 0 else 0.0

    # シンドローム: 偶数ビット確率の合計
    syndrome = 0 if sum(probs6[i] for i in range(0, 64, 2)) > 0.5 else 1

    return {
        "band":          band,
        "auth_sign":     auth_sign,
        "coherence":     coherence,
        "syndrome":      syndrome,
        "counts":        dict(list(counts.items())[:8]),  # 上位8エントリ
        "shots":         shots,
        "elapsed_s":     elapsed,
        "backend":       binfo,
        "circuit":       "cure_os_8q_demo",
        "qasm_ref":      "CURE_OS_QASM_v1_8qubit_demo",
    }


def run_popkivy(
    punch_bits:  list[int],
    mente_value: float = 2.5,
    shots:       int   = 1024,
    soul_mark:   str   = "",
) -> dict:
    """
    PopKivy-OS + a/b popkivy 回路を順次実行。
    戻り値: popkivy_os.calc_popkivy_mod() 互換 dict
    """
    backend_obj, btype, binfo = get_backend()
    coin_angle  = mente_value * math.pi / 4

    # soul_mark → soul_angle (上位バイト → 位相角)
    soul_angle  = (
        int(soul_mark[:2], 16) / 256 * 2 * math.pi
        if soul_mark and len(soul_mark) >= 2
        else 3.73
    )

    # a_popkivy 回路 (4D ウォーク)
    qc_a    = build_a_popkivy_circuit(punch_bits, coin_angle)
    t0      = time.time()
    counts_a = _run_circuit(qc_a, backend_obj, btype, shots)
    t_a      = round(time.time() - t0, 3)

    # b_popkivy 回路 (4ch シグマ)
    qc_b    = build_b_popkivy_circuit(punch_bits, soul_angle)
    t0      = time.time()
    counts_b = _run_circuit(qc_b, backend_obj, btype, shots)
    t_b      = round(time.time() - t0, 3)

    probs_a   = _counts_to_probs(counts_a, 8)   # 下位8q を評価 (13q→下位8q)
    probs_b   = _counts_to_probs(counts_b, 4)   # シグマ 4q (q9-q12)

    # walk_distance: 4D 座標確率分布のエントロピー代理
    entropy_a = -sum(p * math.log2(p) for p in probs_a if p > 0)
    walk_dist  = round(min(entropy_a / 4, 2.0), 4)   # 最大 2.0 に正規化

    # シグマ通過: q12 (スワップテスト補助ビット, MSB) が 1 になる確率
    swap_pass_prob = sum(probs_b[i] for i in range(len(probs_b)) if (i >> 3) & 1)
    sigma_passed   = swap_pass_prob >= 0.5
    sigma_fidelity = round(swap_pass_prob, 4)

    # walk_mod (三項演算子チェーン)
    steps    = max(3, int(mente_value * 2))
    walk_mod = (
        0.95 if steps < 3  else
        1.00 if steps <= 5 else
        1.02 if steps <= 7 else
        1.04
    )
    sigma_mod = 1.02 if sigma_passed else 0.90
    flags     = punch_bits[10:13] if len(punch_bits) >= 13 else [0]*3
    flag_mod  = round(1.0 + sum(flags) * 0.01, 4)

    # walk_distance ボーナス (420q スタイル)
    walk_mod_a   = round(1.0 + min(walk_dist, 2.0) * 0.015, 4)
    popkivy_mod  = round(walk_mod_a * sigma_mod * flag_mod, 6)

    # 空間鍵: counts_a 上位ビットストリングのハッシュ
    top_bitstr   = max(counts_a, key=counts_a.get, default="0"*25)
    spatial_key  = hashlib.sha256(f"{top_bitstr}:{coin_angle:.4f}".encode()).hexdigest()[:24]
    merkle_root  = hashlib.sha256(f"{spatial_key}:{soul_mark}".encode()).hexdigest()[:16]

    return {
        "popkivy_mod":    popkivy_mod,
        "coin_angle":     round(coin_angle, 4),
        "walk_steps":     steps,
        "walk_mod":       walk_mod,
        "walk_mod_a":     walk_mod_a,
        "walk_distance":  walk_dist,
        "sigma": {
            "passed":    sigma_passed,
            "fidelity":  sigma_fidelity,
            "swap_prob": swap_pass_prob,
        },
        "sigma_mod":      sigma_mod,
        "flag_mod":       flag_mod,
        "merkle_root":    merkle_root,
        "spatial_key_a":  spatial_key,
        "shots":          shots,
        "elapsed_s":      round(t_a + t_b, 3),
        "backend":        binfo,
        "circuits":       ["a_popkivy_13q_demo", "b_popkivy_13q_demo"],
        "_engine":        "qiskit_" + btype,
    }


def run_all(
    punch_bits:  list[int],
    mente_value: float = 2.5,
    soul_mark:   str   = "",
    shots:       int   = 1024,
) -> dict:
    """
    Cure-OS + PopKivy-OS 全回路を実行し統合結果を返す。
    cure_bridge._refresh_loop() から直接呼び出せる形式。
    """
    bmi    = run_cure_os(punch_bits, shots)
    popkivy = run_popkivy(punch_bits, mente_value, shots, soul_mark)

    return {
        "bmi":           bmi,
        "popkivy":       popkivy,
        "popkivy_mod":   popkivy["popkivy_mod"],
        "auth_sign":     bmi["auth_sign"],
        "band":          bmi["band"],
        "total_shots":   shots * 3,     # cure + a_popkivy + b_popkivy
        "backend":       bmi["backend"],
        "_engine":       "qiskit_full_pipeline",
    }


# ══════════════════════════════════════════════════════════════════════════
#  デモ実行
# ══════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import sys

    bits      = [int(b) for b in "0100110011111"]  # ibm_marrakesh
    soul_mark = "983c0018c6ba5ce9"                  # FIKU-0 スハル

    print("=== qiskit_runner デモ ===")
    info = get_backend_info()
    print(f"backend: {info['type']}  ({info['name']})")

    print("\n--- Cure-OS (8q BMI) ---")
    bmi = run_cure_os(bits, shots=512)
    print(f"band:      {bmi['band']}")
    print(f"auth_sign: {bmi['auth_sign'][:3]} ...")
    print(f"coherence: {bmi['coherence']}")
    print(f"elapsed:   {bmi['elapsed_s']}s")

    print("\n--- PopKivy-OS (25q × 2 circuits) ---")
    pk = run_popkivy(bits, mente_value=2.5, shots=512, soul_mark=soul_mark)
    print(f"popkivy_mod: {pk['popkivy_mod']}")
    print(f"walk_dist:   {pk['walk_distance']}")
    print(f"sigma:       passed={pk['sigma']['passed']}  fid={pk['sigma']['fidelity']}")
    print(f"merkle_root: {pk['merkle_root']}")
    print(f"elapsed:     {pk['elapsed_s']}s")
    print(f"engine:      {pk['_engine']}")

    if "--all" in sys.argv:
        print("\n--- run_all (統合) ---")
        full = run_all(bits, mente_value=2.5, soul_mark=soul_mark, shots=512)
        print(f"popkivy_mod: {full['popkivy_mod']}")
        print(f"band:        {full['band']}")
