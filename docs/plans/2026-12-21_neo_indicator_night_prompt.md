# Night hand-off (2026-12-21): Neo Indicator engineer prompt + ple-harness list for tomorrow

Decision (2026-12-21): tonight uses a recorded FIXTURE feed only. No live MT5 connection, no account of any kind.

## A. Prompt for the engineer continuing the Neo Indicator series tonight

You continue the "Neo Indicator series" research tonight. Goal: study how the 3D models of Lena Fairy (Lenia Fairy, quoAI, FIKU-B) and Luna (sigAI, FIKU-A), UpDoll-uploaded into different spaces, can move and speak in step with the trading STATE of a Neo Indicator series on MT5.

Scope and safety (hard rules)
- Read-only. Take only a state feed from MT5 (indicator buffers, or exported CSV/JSON of a demo or history account). No order sending, no account credentials, no keys in any file or log. Players keep their own keys.
- The output is animation and dialogue only. It must not give buy/sell advice; every line is a description of the indicator state ("momentum rising"), never an instruction to trade.
- Use existing pieces: `sonnet-browser/` in ple-harness (canonical front end), ChartUI as virtual back end, `fikurack/1` and `silhouette/1` claims, FIKU sigma cells (Luna L_3_2, Lenia G_6_4), gems and album presets. All crypto is classical; never claim "quantum-secure".

Tasks, in order
1. Define a small state vocabulary from the indicator (for example: trend up/flat/down, volatility low/mid/high, signal fresh/stale, session open/closed). Write it as a JSON schema `neostate/1` with a version and a hash of the vocabulary.
2. Map each state to (a) a motion preset per fairy (use the Famidance style names already in CLAUDE.md for the style, BPM from state), and (b) a dialogue prompt template with slots for state values. Luna and Lenia must differ in tone (Luna: calm, post-classical; Lenia: trance, spiral). Same state, two different outputs.
3. Make the spatial part explicit: for each "space" the model was uploaded into, record the space id, scale, and anchor; show that the same state drives the same motion class in each space.
4. Add tests with a recorded fixture feed (no live MT5): same feed gives the same motion and line selection (deterministic), unknown state falls back to idle, no line contains trade-instruction words.
5. Write a 1-page result: what worked, what is guessed, open questions. Do not claim performance of the indicator.

Deliver: schema, mapping table, fixture, tests, 1-page note. Commit on a branch; do not push to main.

## B. What to prepare on the ple-harness side by tomorrow (branch `claude/ple-entry`)

Done: entry branch from the Pi template (a039b69), RUNBOOK.md.

Tomorrow (12-22), Claude side
1. `docs/GENESIS_MESH.md` design: golf-ball mesh = a fixed set of dimple cells in a virtual space; at least 3 fields run at the same time inside one task (proposal: plan field, build field, verify field), cell [1/18] = intake. State clearly what is real at evaluation (model calls only, 2 CPU / 4 GB) and what is vocabulary.
2. Fair-play checker script (static scan: no task names, no reads of grader/artifacts paths, no network hosts, no key patterns). Runs without Docker.
3. Results reader script: per-task score, time, tokens from `eval/run.py` output.
4. Annealing helper as a generic module with unit tests (no task-specific data); NOT wired into the harness until the baseline is measured.
5. Local checks that need no Docker (yaml, files, lockfile, python compile).

Tomorrow, owner side (blocking everything else)
1. Hugging Face: accept the dataset terms, create a read token.
2. Pick the run machine and open the Google Cloud project; set a budget alert.
3. Run `kit check` and the 3-task baseline; send me the logs.

Not changed until the baseline exists: `harness.py`, `submission.yaml` name, `artifacts/`.
