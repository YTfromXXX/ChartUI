# Transfer checklist: ChartUI -> SUPERGENESIS-xlv/COMMUNICATE and SUPERGENESIS-xlv/Sig2 (2026-12-25)

Neither target repository is part of this session's access; I have not read or written them. The copy list below was verified by copying it into an empty directory and running the tests there (117 passed; the live end-to-end test passes after `npm ci`).

## 0. What stays out (never copy)
`keys/`, `*.sigkey`, `local/`, `desktop/sonnet/local/`, `UpDoll/local/`, `node_modules/`, any `.env`, and any file with a key or token. Third-party images and logos are not in this repository and must not be added.

## 1. One command (recommended)
```bash
bash tools/make_transfer.sh transfer.tgz
```
It archives the tracked files of the committed branch (this checklist's list, plus empty `cure_oracle/__init__.py` and `kaggle/__init__.py`, the CI test files and `docs/mobile`). Verified: extracted into an empty directory, `bash .devcontainer/setup.sh` ran 142 tests green, with the front-end typecheck and the live end-to-end check. Drop `transfer.tgz` into the Codespace and run `tar -xzf transfer.tgz && bash .devcontainer/setup.sh`.

## 1b. Manual copy (run in the ChartUI checkout; `TARGET` is the other checkout)
```bash
TARGET=../COMMUNICATE   # or ../Sig2
git ls-files -- .devcontainer .github/copilot-instructions.md datasets python_vm_api schema frontend_next_spec tools ppc_sdk cure_oracle/qpu_lego kaggle/lego_circuit/flavorwheel.py docs/decks docs/title_call docs/papers docs/unitpack docs/plans requirements-ci.txt tests/ci_tests.txt .github/workflows pytest.ini tsconfig.json .gitignore | tar -cf - -T - | tar -xf - -C "$TARGET"
```
```bash
mkdir -p "$TARGET/cure_oracle" "$TARGET/kaggle" && : > "$TARGET/cure_oracle/__init__.py" && : > "$TARGET/kaggle/__init__.py"
```
(the two empty `__init__.py` files replace ChartUI's heavy package imports; skip them if the target already has working packages of the same name). Copy the tests that go with it:
```bash
for t in luna6_and_chair luna6_memory book_rack_integration local_graphql_endpoint codespaces_and_frontend_spec channels_and_shell_architect ci_workflow vm_bridge whitepaper_cli whitepaper decks title_call_midi title_call_plan unity_webgl_coords manga_mass mentesearch_main freedom fiku_title_call banquet teaching_corpus; do mkdir -p "$TARGET/tests/backend"; cp "tests/backend/test_$t.py" "$TARGET/tests/backend/"; done
```
If the target already has a `tsconfig.json`, `.gitignore` or `.github/`, merge by hand: the root `tsconfig.json` must exclude `frontend_next_spec`, and `.gitignore` must list `keys/`, `*.sigkey` and `frontend_next_spec/node_modules/`.

## 2. Check in the target
```bash
cd "$TARGET" && python -m pip install -r requirements-ci.txt && (cd frontend_next_spec && npm ci && npx tsc --noEmit -p .)
```
```bash
python -m pytest -q -p no:cacheprovider $(grep -v '^#' tests/ci_tests.txt)
```

## 3. Ports 8000 (luna-6 endpoint) and 3000 (.next UI)
```bash
python python_vm_api/local_graphql_server.py
```
In a second terminal:
```bash
curl -s http://127.0.0.1:8000/health
```
```bash
curl -s -X POST http://127.0.0.1:8000/graphql -H 'content-type: application/json' -d '{"query":"{ overlayRing { value label } }"}'
```
Expected: `status ok`; the ring `{"value":0.5,"label":"DEMO"}`. Then the front-end layer against the live endpoint (10 checks, all must read `ok`):
```bash
(cd frontend_next_spec && npx tsx scripts/e2e.ts http://127.0.0.1:8000/graphql)
```
Port 3000: the `.next` page works only after the layer is merged into the root Next.js app (add `@apollo/client`, `graphql`, `graphql-ws`, `bootstrap` to its `package.json`, import `BookRackPage`); then `npm run dev` and `curl -sI http://127.0.0.1:3000`. The UI must show: `Sig2 · PROVISIONAL / DEMO` and `Key_A — × Key_B —` while there are fewer than two signatures; the ring labelled `DEMO` while the opt-in box is off; and, in luna-6 mode, answers ending with `[mode: luna-6 / offline-deterministic / no-api-quota-used]`.
**In a browser Codespace** the UI is opened through forwarded addresses, not localhost, so start the endpoint with `--codespaces`:
```bash
python python_vm_api/local_graphql_server.py --codespaces
```
It still binds only to the loopback; it additionally accepts `Host: <CODESPACE_NAME>-8000.<domain>` and `Origin: https://<CODESPACE_NAME>-3000.<domain>` (built from the two non-secret variables the Codespace sets, nothing else). Keep ports 8000 and 3000 **Private** in the Ports tab. For the UI set `NEXT_PUBLIC_LOCAL_GRAPHQL_URL=https://<CODESPACE_NAME>-8000.<domain>/graphql`. The curl and `e2e.ts` checks above still use 127.0.0.1 from the Codespace terminal.

## 4. Double signature on your own machine (Ed25519; no API key is involved)
```bash
mkdir -p keys && python tools/whitepaper_cli.py keygen --out keys/role_author.sigkey
```
The command prints the PUBLIC key and its id; the private file stays in `keys/` (mode 0600, git-ignored). The second signer does the same with `keys/role_auditor.sigkey` on their own machine or container. Then, on the bundle (one signer after the other):
```bash
python tools/whitepaper_cli.py sign --bundle docs/papers/genesis_mesh_whitepaper_draft.bundle.json --key keys/role_author.sigkey --label role_author
```
```bash
python tools/whitepaper_cli.py verify --bundle docs/papers/genesis_mesh_whitepaper_draft.bundle.json
```
`verify` exits 0 only with two distinct valid signers (status `dual_signed`); the UI badge then changes from `PROVISIONAL / DEMO` to `DUAL_SIGNED`. Share only the two public keys and the `verify` output. The bundle's text must not change between the two signatures (any edit voids both).
