"""
setup_qiskit_account.py  ─  一回限りのアカウント保存スクリプト
────────────────────────────────────────────────────────────────
IBM Quantum トークンを ~/.qiskit/qiskit-ibm.json に保存します。
一回実行した後は IBM_QUANTUM_TOKEN 環境変数が不要になります。

Usage:
  IBM_QUANTUM_TOKEN=<your_token> python qpu/setup_qiskit_account.py

注意: このスクリプト実行後は synth_qpu_orchestrator.py を
  python qpu/synth_qpu_orchestrator.py --day1 --now
  で直接実行できます (環境変数不要)。
"""
import os
import sys

def main():
    token = os.environ.get("IBM_QUANTUM_TOKEN")
    if not token:
        print("[ERROR] IBM_QUANTUM_TOKEN が設定されていません")
        print("  実行方法: IBM_QUANTUM_TOKEN=<your_token> python qpu/setup_qiskit_account.py")
        sys.exit(1)

    from qiskit_ibm_runtime import QiskitRuntimeService

    print(f"  トークン確認: {token[:8]}...{token[-4:]} ({len(token)}文字)")
    print("  IBM Quantum Platform に接続中 (ibm_quantum_platform チャンネル)...")

    try:
        # アカウントを保存 (overwrite=True で上書き)
        QiskitRuntimeService.save_account(
            channel="ibm_quantum_platform",
            token=token,
            overwrite=True,
        )
        print("  ✓ アカウント保存完了 → ~/.qiskit/qiskit-ibm.json")

        # 保存されたアカウントで接続テスト
        print("  接続テスト中...")
        svc = QiskitRuntimeService()
        backends = svc.backends(operational=True)
        names = [b.name for b in backends[:6]]
        print(f"  ✓ 接続成功! 利用可能バックエンド: {names}")
        print()
        print("  ─ 次のステップ ─────────────────────────────────")
        print("  python qpu/synth_qpu_orchestrator.py --dry-run")
        print("  python qpu/synth_qpu_orchestrator.py --day1 --now")
        print("  ────────────────────────────────────────────────")

    except Exception as e:
        print(f"  [ERROR] {type(e).__name__}: {e}")
        print()
        print("  ヒント:")
        print("  1. トークンが正しいか確認: https://quantum.ibm.com/account")
        print("  2. 試用期間が有効か確認 (残り2日)")
        sys.exit(1)

if __name__ == "__main__":
    main()
