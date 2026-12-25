#!/usr/bin/env bash
# am.sh: game-engine state 101 (FIKU[] and local control initialised), then the project's own setup script.
#
#   bash FOLD/src/am.sh               validate, run .devcontainer/setup.sh, show the LAST lines only
#   bash FOLD/src/am.sh --check-only  validate only (FIKU, ports, key presence); runs no setup
#
# Environment (all optional):
#   FIKU            comma-separated 8x6 cell ids (default "L_3_2,G_6_4"); must contain the two fixed anchors, no duplicates
#   AM_API_PORT     local GraphQL endpoint port (default 8000)      AM_UI_PORT   .next UI port (default 3000)
#   AM_ALLOW_BUSY_PORTS=1   do not fail when a port is already in use
#   GEMINI_FLASH_API_KEY    optional; this script only reports whether it is set, never prints or stores it
# Logs: the full setup output goes to chartui_local/am_setup.log (git-ignored) and nowhere else. This script makes no network
# call and sends nothing anywhere. Works with bash 3.2 (macOS).
set -euo pipefail
set +x
cd "$(dirname "$0")/../.."

CHECK_ONLY=0
[ "${1:-}" = "--check-only" ] && CHECK_ONLY=1
API_PORT="${AM_API_PORT:-8000}"
UI_PORT="${AM_UI_PORT:-3000}"
FIKU="${FIKU:-L_3_2,G_6_4}"
PY="$(command -v python3 || command -v python || true)"
[ -n "$PY" ] || { echo "am.sh: python is required" >&2; exit 2; }

# ---- FIKU[]: valid, unique cells on the 8x6 grid, both fixed anchors present ----
FIKU_COUNT="$(FIKU="$FIKU" "$PY" - <<'PY'
import os, re, sys
cells = [c.strip() for c in os.environ["FIKU"].split(",") if c.strip()]
rx = re.compile(r"^([GL])_([0-7])_([0-5])$")
bad = [c for c in cells if not rx.match(c)]
if bad:
    sys.exit("invalid FIKU cell(s): %s (expected L_x_y or G_x_y, x 0..7, y 0..5)" % ", ".join(bad))
if len(set(cells)) != len(cells):
    sys.exit("FIKU has duplicate cells")
missing = [a for a in ("L_3_2", "G_6_4") if a not in cells]
if missing:
    sys.exit("FIKU must contain the fixed anchors; missing: %s" % ", ".join(missing))
print(len(cells))
PY
)" || { echo "am.sh: FIKU check failed" >&2; exit 3; }

# ---- local ports: numbers in range and, unless allowed, not already in use on the loopback ----
for p in "$API_PORT" "$UI_PORT"; do
  case "$p" in ''|*[!0-9]*) echo "am.sh: port '$p' is not a number" >&2; exit 4;; esac
  { [ "$p" -ge 1024 ] && [ "$p" -le 65535 ]; } || { echo "am.sh: port $p is outside 1024..65535" >&2; exit 4; }
done
[ "$API_PORT" != "$UI_PORT" ] || { echo "am.sh: the two ports must differ" >&2; exit 4; }
if [ "${AM_ALLOW_BUSY_PORTS:-0}" != "1" ]; then
  for p in "$API_PORT" "$UI_PORT"; do
    "$PY" - "$p" <<'PY' || { echo "am.sh: port $p is already in use (set AM_ALLOW_BUSY_PORTS=1 to continue)" >&2; exit 5; }
import socket, sys
s = socket.socket()
try:
    s.bind(("127.0.0.1", int(sys.argv[1])))
except OSError:
    sys.exit(1)
finally:
    s.close()
PY
  done
fi

if [ -n "${GEMINI_FLASH_API_KEY:-}" ]; then KEY_STATE="set (value not shown)"; else KEY_STATE="not set (luna-6 offline mode works without it)"; fi
echo "[am] state=101 FIKU=${FIKU_COUNT} cells grid=8x6 beats=19 e-control=local api-port=${API_PORT} ui-port=${UI_PORT}"
echo "[am] GEMINI_FLASH_API_KEY: ${KEY_STATE}"
[ "$CHECK_ONLY" = "1" ] && { echo "[am] check-only: nothing was run"; exit 0; }

mkdir -p chartui_local
chmod 700 chartui_local
LOG="chartui_local/am_setup.log"
set +e
bash .devcontainer/setup.sh >"$LOG" 2>&1
RC=$?
set -e
echo "[am] full log (local only): $LOG  (exit code $RC)"
echo "[am] test summary: $(grep -E '[0-9]+ (passed|failed|error)' "$LOG" | tail -n 1 || true)"
tail -n 8 "$LOG"
exit "$RC"
