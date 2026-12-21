# rack — the FIKU container rack manifest (`fikurack/1`)

Decided 2026-12-21: **every container holds exactly one virtual AI model slot together with one botanical CRN file and 2 to 8 selected APIs.**
- Model slot: **Lenia Fairy = `quoAI`** (FIKU-B, game SPIRAL_FAIRY) or **Luna = `sigAI`** (FIKU-A, game FAIRY_LIFE_GAME). The slot is empty until the operator chooses a model; the operator (or the player) holds the key. No key, token or password is ever written into a manifest or an image.
- Botanical CRN file: a selection of the 18 botanical units of `docs/unitpack/unitpack-2.json` (the game's botanical file; not an IBM cloud resource name). The manifest stores the digest of the chosen units' entries; `validate(manifest, crn_file)` recomputes it.
- APIs (the container's network is limited to their hosts): `chartui_backend` (the virtual backend, loopback; required), and 1 to 7 of `mapbox`, `purpleair`, `huggingface`, `gemini`, `news_feeds` (hosts supplied per container, plain domain names only).
- Research use: `mode` is `computer_use_research`, a human can always take over, the audit log is hash-chained, and cpu, memory, step and wall-clock limits are required.
- Containers are built side by side and may differ (different units and APIs); an identical twin is refused.

`examples/luna.json` (sigAI, flower units 01 to 08, chartui_backend + mapbox + purpleair) and `examples/lenia.json` (quoAI, herb units 09 to 18, chartui_backend + huggingface + news_feeds) are proposals, not final choices.
`manifest.py` only checks: it starts no container, calls no API and holds no key. Tests: `tests/backend/test_rack_manifest.py`.
