# Codespaces, the Copilot chair, luna-6 and the .next client layer (2026-12-25)

Status: files and tests are in this repository (`claude/ok-ky6ikk`). **Nothing was run inside a real Codespace**, no Copilot behaviour was tested, no Apollo gateway or Next.js page was started.

## 0. Repositories and keys
- `SUPERGENESIS-xlv/COMMUNICATE` is not part of this session's access; I have not read or written it. The container definition below lives in ChartUI so you can copy `.devcontainer/`, `.github/copilot-instructions.md`, `datasets/`, `python_vm_api/`, `schema/`, `frontend_next_spec/`, `tools/` and `tests/backend/` there yourself, or tell me to work in it once it is attached.
- API keys: only from Codespaces Secrets (declared as the optional secret `PAID_CHAIR_API_KEY`, no value anywhere) or your own environment. Nothing in this repository reads a key. An API key is not a signing key and is never used as one.
- Signing keys (Ed25519): made by their holder with `tools/whitepaper_cli.py keygen --out keys/<role>.sigkey` (the folder is git-ignored, mode 0600 file); only the public key and the `verify` output are shared.

## 1. Codespaces (`.devcontainer/`)
Image `python:3.12` + Node 22. `postCreateCommand` runs `setup.sh`: install `requirements-ci.txt` (pytest, python-pptx, graphql-core, cryptography, pyyaml; the old `requirements.txt` is not used because it lists MetaTrader5, which does not install on Linux), create `keys/`, `npm ci` and a TypeScript typecheck in `frontend_next_spec`, then the luna-6 / rack tests. Ports 3000 and 8000 are forwarded. Not yet run in a Codespace: first failure there is most likely a missing system package or a slow `requirements.txt` install; tell me the log.

## 2. The chair (議長): `datasets/teaching_corpus/copilot_chair.py` and `.github/copilot-instructions.md`
| Role | What it does | Where |
|---|---|---|
| Search router | answers every question first from the project's own files (plays, mass evidence, title-call coordinates, cue sheet, sample GraphQL operations) with paths and hashes, before any paid model sees it | `Chair.search` -> `Luna6.answer` |
| Quota watch and fallback | a paid call is an injected function. Quota signals (HTTP 402/429, `QuotaExhausted`, "insufficient_quota"-type messages) mark the quota exhausted and every later call goes to luna-6 without calling the paid model again; any other error falls back for that call only | `Chair.ask`, `is_quota_error` |
| Signature gatekeeper | never signs and holds no key. It reports the public key ids present (`Key_A`, `Key_B`) and forces the badge `PROVISIONAL / DEMO` for anything with fewer than two valid signers | `key_pair_state`, `badge_for` |
Limit: inside Copilot Chat itself I cannot detect or react to Copilot's own plan limits. The repo file only tells Copilot how to behave while it works. When Copilot stops answering, run luna-6 yourself: `python tools/luna6.py "第7拍 山"`. The repository custom-instructions file is the mechanism Copilot documents for repository-wide instructions; check that your plan reads it.

## 3. luna-6 (`datasets/teaching_corpus/luna6_offline_engine.py`)
Offline, deterministic, no model: matches the question to the closest play line by character bigrams (both plays), reports the line verbatim with its panel id, the scene key `(title) : (persona count)`, the relative bubble mass (仮) and the top-5 bigrams (from `mass_evidence.json` for the banquet, computed for the second play); for "第N拍" or a shape word it adds the beat's BPM, start time, the fixed cells L_3_2 and G_6_4, the MIDI cue time from `cue_sheet.csv` and the hash of the standard 35-note Luna file; the ring is read through the in-process GraphQL runtime (`RingDemo`, DEMO). With no match it says there is no source. Every answer ends with `[mode: luna-6 / offline-deterministic / no-api-quota-used]`. Tests run it with sockets disabled, and run the CLI under a Python whose socket functions raise.

## 4. The .next client layer (`frontend_next_spec/`)
- Types and operation documents are generated from the schema and the sample operations (`python tools/gen_ts_types.py`); a test fails if they drift or miss a schema name; `tsc --noEmit` passes against the real Apollo Client types.
- Hooks for all six operations; HTTP + WebSocket links; `ChairMode` = `chair` (gateway URL) or `luna6` (a local endpoint URL).
- Components: `Sig2Badge` (anything short of two signers = `PROVISIONAL / DEMO`), `KeyPairSlot` (`Key_A × Key_B`, ids from the new schema field `signerKeyIds`, `—` when empty), `RingGauge` (value and label from the server; the ring query is skipped and the DEMO query used unless the viewer ticks the opt-in; the opt-in sends consent only, since no gaze tracker exists), `ModeToggle` (luna-6 switch with the footer banner), `TwoPaneViewer` (item list / details; the artwork slot is empty).
- No company logo, no invented status value (no "CONNECTED", no percentages) appears in the layer; a test scans for them.
- Not built: the local endpoint that serves luna-6 over GraphQL (the toggle points at `NEXT_PUBLIC_LOCAL_GRAPHQL_URL`), the Apollo gateway, the gaze tracker, merging the dependencies into the root `package.json` (the root tsconfig excludes this folder).

## 5. Next decisions
1. Whether to attach `SUPERGENESIS-xlv/COMMUNICATE` so I can place these files there.
2. (Done 2026-12-25) the local luna-6 GraphQL endpoint `python_vm_api/local_graphql_server.py` (port 8000, loopback only) and its end-to-end test; see `docs/plans/2026-12-25_repo_transfer_checklist.md`.
3. Your first two signatures (run in the Codespace terminal or locally); share only public keys and `verify` output.
