"""
FairyLife_OS — Main Launcher
起動順序:
  1. cure-bridge  (port 7333) → バックグラウンドスレッド
  2. cure-api     (port 8700) → uvicorn サブプロセス (optional)
  3. genshin-proxy(port 7332) → node サブプロセス (optional)
  4. gta-bridge   (port 7331) → node サブプロセス (optional)
  5. Tauri ウィンドウ OR フォールバックブラウザ

起動速度優先のため:
  - cure-bridge は stdlib のみ (依存ゼロ、即時起動)
  - 外部サービスは非ブロッキング起動 (起動を待たない)
  - Tauri がある場合は Tauri、なければ webbrowser モジュール
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).parent.parent.parent  # ChartUI root
INFRA = ROOT / "fairy_life" / "infra"
LAUNCHER_DIR = Path(__file__).parent

LION_BROWSER_HTML = ROOT / "tmp" / "lion_browser.html"  # artifact export path
BRIDGE_PORT       = 7333
CURE_API_PORT     = 8700

_procs: list[subprocess.Popen] = []


def _run(cmd: list[str], cwd: Path | None = None) -> subprocess.Popen | None:
    try:
        p = subprocess.Popen(
            cmd,
            cwd=str(cwd) if cwd else None,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _procs.append(p)
        return p
    except FileNotFoundError:
        print(f"[launcher] skipped (not found): {cmd[0]}")
        return None


def _start_cure_bridge() -> None:
    sys.path.insert(0, str(LAUNCHER_DIR))
    from cure_bridge import start as bridge_start  # type: ignore
    t = Thread(target=bridge_start, args=(BRIDGE_PORT,), daemon=True)
    t.start()
    time.sleep(0.3)
    print(f"[launcher] cure-bridge → http://127.0.0.1:{BRIDGE_PORT}")


def _start_cure_api() -> None:
    _run(
        ["python", "-m", "uvicorn", "cure_api.server:app",
         "--port", str(CURE_API_PORT), "--host", "127.0.0.1"],
        cwd=ROOT,
    )
    print(f"[launcher] cure-api   → http://127.0.0.1:{CURE_API_PORT} (starting…)")


def _start_genshin_proxy() -> None:
    genshin_dir = INFRA / "genshin-proxy"
    if (genshin_dir / "server.js").exists():
        _run(["node", "server.js"], cwd=genshin_dir)
        print("[launcher] genshin-proxy → :7332 (starting…)")


def _start_gta_bridge() -> None:
    gta_dir = INFRA / "gta-bridge"
    if (gta_dir / "bridge.js").exists():
        _run(["node", "bridge.js"], cwd=gta_dir)
        print("[launcher] gta-bridge    → :7331 (starting…)")


def _open_window() -> None:
    tauri_bin = ROOT / "fairy_life" / "launcher" / "src-tauri" / "target" / "release" / "fairylife-os"
    if tauri_bin.exists():
        print("[launcher] opening Tauri window…")
        _run([str(tauri_bin)])
    else:
        url = f"http://127.0.0.1:{BRIDGE_PORT}/health"
        print(f"[launcher] Tauri not built → opening browser at {url}")
        webbrowser.open(url)


def _shutdown(sig, frame) -> None:
    print("\n[launcher] shutting down…")
    for p in _procs:
        try:
            p.terminate()
        except Exception:
            pass
    sys.exit(0)


def main() -> None:
    signal.signal(signal.SIGINT,  _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    print("=" * 48)
    print("  FairyLife_OS — HexaBubble v0.1-CandyPop")
    print("  MENTE = φ×√2 × GTA × Genshin × BMI")
    print("=" * 48)

    # Stage 1: cure-bridge (stdlib only — fastest)
    _start_cure_bridge()

    # Stage 2: external services (non-blocking)
    _start_cure_api()
    _start_genshin_proxy()
    _start_gta_bridge()

    # Stage 3: open UI window
    _open_window()

    print("[launcher] running. Ctrl-C to quit.\n")

    # Print live MENTE every 10s
    try:
        sys.path.insert(0, str(LAUNCHER_DIR))
        from mente_session import calc_mente  # type: ignore
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        _shutdown(None, None)


if __name__ == "__main__":
    main()
