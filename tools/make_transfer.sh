#!/usr/bin/env bash
# Builds transfer.tgz from the TRACKED files of this checkout (nothing untracked, no keys, no local/, no node_modules).
#   bash tools/make_transfer.sh [output.tgz]      run in the ChartUI root, on the branch you want to move
# Then drop the archive into the target Codespace and run:  tar -xzf transfer.tgz && bash .devcontainer/setup.sh
set -euo pipefail
export COPYFILE_DISABLE=1   # macOS tar: no ._ AppleDouble files in the archive
cd "$(dirname "$0")/.."
OUT="${1:-transfer.tgz}"
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT";; esac
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "warning: tracked files have uncommitted changes; the archive holds the COMMITTED versions" >&2
fi
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
git ls-files -- .devcontainer .github/copilot-instructions.md .github/workflows datasets python_vm_api schema frontend_next_spec tools ppc_sdk \
  cure_oracle/qpu_lego kaggle/lego_circuit/flavorwheel.py docs/decks docs/title_call docs/papers docs/unitpack docs/plans docs/mobile mobile/go mobile/swift mobile/nav_core FOLD/src \
  requirements-ci.txt tests/ci_tests.txt pytest.ini tsconfig.json .gitignore | tar -cf - -T - | tar -xf - -C "$STAGE"
# empty package markers replace ChartUI's heavy package imports (skip if the target already has working packages of the same name)
mkdir -p "$STAGE/cure_oracle" "$STAGE/kaggle" "$STAGE/tests/backend"
: > "$STAGE/cure_oracle/__init__.py"
: > "$STAGE/kaggle/__init__.py"
grep -v '^#' tests/ci_tests.txt | while read -r t; do [ -n "$t" ] && git ls-files -- "$t" | tar -cf - -T - | tar -xf - -C "$STAGE"; done
rm -rf "$STAGE/frontend_next_spec/node_modules"
tar -C "$STAGE" -czf "$OUT" .
echo "wrote $OUT"
echo "files : $(tar -tzf "$OUT" | grep -vc '/$')"
if command -v sha256sum >/dev/null 2>&1; then H="$(sha256sum "$OUT" | cut -d' ' -f1)"; else H="$(shasum -a 256 "$OUT" | cut -d' ' -f1)"; fi
echo "sha256: $H"
