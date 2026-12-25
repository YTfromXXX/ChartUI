#!/usr/bin/env bash
# Runs once after the Codespace / dev container is created. No key is read or written here.
set -euo pipefail
cd "$(dirname "$0")/.."
# a project venv: Codespaces' default python may install to the user site, which `python -I` (used by the CLI tests) ignores
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-ci.txt
# private signing keys live only here and are git-ignored; they are made by the signer, on their own machine or container
mkdir -p keys
chmod 700 keys
if [ -f frontend_next_spec/package.json ]; then
  (cd frontend_next_spec && npm ci --no-audit --no-fund && npx tsc --noEmit -p .)
fi
python -m pytest -q -p no:cacheprovider $(grep -v '^#' tests/ci_tests.txt)
echo "(next shells: run  . .venv/bin/activate  first)"
echo "ready: offline luna-6 works with no key."
echo "Local stack check (two terminals):"
echo "  1) python python_vm_api/local_graphql_server.py            # port 8000, loopback only"
echo "     curl -s http://127.0.0.1:8000/health"
echo "     curl -s -X POST http://127.0.0.1:8000/graphql -H 'content-type: application/json' -d '{\"query\":\"{ overlayRing { value label } }\"}'"
echo "     (cd frontend_next_spec && npx tsx scripts/e2e.ts http://127.0.0.1:8000/graphql)   # front-end layer against the live endpoint"
echo "     (browser Codespace: add --codespaces; keep the forwarded ports Private)"
echo "  2) the .next UI on port 3000 (needs the front-end layer merged into the root app): curl -sI http://127.0.0.1:3000"
echo "For the double signature run (inside this container):"
echo "  python tools/whitepaper_cli.py keygen --out keys/role_author.sigkey   # prints the PUBLIC key only"
echo "  python tools/whitepaper_cli.py verify --bundle docs/papers/genesis_mesh_whitepaper_draft.bundle.json"
