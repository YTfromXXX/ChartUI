#!/usr/bin/env bash
# Runs once after the Codespace / dev container is created. No key is read or written here.
set -euo pipefail
cd "$(dirname "$0")/.."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements-dev.txt
# private signing keys live only here and are git-ignored; they are made by the signer, on their own machine or container
mkdir -p keys
chmod 700 keys
if [ -f frontend_next_spec/package.json ]; then
  (cd frontend_next_spec && npm ci --no-audit --no-fund && npx tsc --noEmit -p .)
fi
python -m pytest -q tests/backend/test_luna6_and_chair.py tests/backend/test_book_rack_integration.py
echo "ready: offline luna-6 works with no key. For the double signature run (inside this container):"
echo "  python tools/whitepaper_cli.py keygen --out keys/role_author.sigkey   # prints the PUBLIC key only"
echo "  python tools/whitepaper_cli.py verify --bundle docs/papers/genesis_mesh_whitepaper_draft.bundle.json"
