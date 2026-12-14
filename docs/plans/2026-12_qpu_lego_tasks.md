# QPU as LEGO cells: layouts, algorithm paths, tasks (2026-12-10)

Status key: **built** (code + tests) · **plan** (designed, not built) · **needs you** (a decision or access only you have).

## 1. What I found in the repo

| Your words | What exists |
|---|---|
| Luna's LAB, skeleton (19) | `cure_initial.py`: API-B is split **[2 : 4 : 6 : 7] = 19 parts** ("chaos / skeleton sync"). |
| Luna's LAB, epidermis (3) | `cure_oracle/round_circuit.py`: a 13-qubit register = 10 guide qubits (5 for Suharu, 5 for Linaris) + **3 event qubits** (entanglement shot, superposition dash, **Luna event**). `sonnet_score.py` reads the Luna event as a key change. *This is my reading of "3"; I found no component literally called LAB. Correct me if you meant something else.* |
| `qpu.py` | Does not exist. `cure_oracle/qpu_router.py` is the API router; it limits a circuit to **2-8 qubits** and shots to 100k (local/fake) or 20k (IBM). Its table lists `ibm_marrakesh` as a **156-qubit** device. |
| Keccak audit chain | `qpu_router.py` logs through `AuditLogger.get().log(role, action, resource, outcome)` into `cure_audit/audit.jsonl`. |

Two arms and the tattoo: you said this is entirely optional per API. **Built:** `kaggle/lego_circuit/dual.py` now takes `arm["tattoo"]` per API (default on, switchable off, tested).

**Decision (2026-12-14): one MENTE coefficient per cell.** v1 has 17, v2 has 32, v1 + flowering 23, v2 + flowering 38, the sonnet engine 28 (each petal is its own one-qubit cell, so each petal has its own coefficient). Per-qubit lists are refused. The whole per-cell vector can be fingerprinted (`qpu.mente_commit`, "mv1:" + 16 hex) and bound into the rolling code, so changing any single cell's coefficient changes the code.

## 2. What is built (tests: `tests/backend/test_qpu_lego.py`, 8 tests)

Package `cure_oracle/qpu_lego/` (no existing file changed, repo revision not bumped):

| File | Role |
|---|---|
| `sim.py` | Exact statevector simulator for **one cell** (at most 16 qubits), numpy. Checked on Bell, GHZ, rotations, CX = H·CZ·H. |
| `qpu.py` | `V1` = 136 qubits (17 cells of 8), `V2` = 256 (32 cells of 8). Notation line, parser, layout fingerprint, qubit addresses, hologram coordinates, MENTE slots, resource ledger, hardware job packing, block-wise sampling, analysis. |
| `flowering_engine_from_qpu.py` | `+6` petals (one-qubit cells), one per chamber of the NEO rack. A petal is a coin whose chance of 1 follows the chamber reading (-1 -> 0, 0 -> 0.5, +1 -> 1). |
| `sonnet_exercise_engine_from_qpu.py` | **420 = 14 lines x 10 syllables x 3 qubits**, in 28 cells of 15. One measurement = one practice sheet (stress pattern, pitch steps, distance from iambic). |

Notation (my reading of `GHOST/SHELL "//" :: TOTAL/CELL "||"`, free to redefine): `GHOST 17 // SHELL 136 :: TOTAL 136 || CELL 8x17`. SHELL = physical qubits, GHOST = logical units (one per cell), `//` = shell folded into ghosts, `||` = cells side by side and independent. A line that disagrees with itself (ghosts, shell, total, cells) is refused.

| Layout | Notation | Qubits | Cells | Bricks free (1024/qubit) | Bricks optional (2024/qubit) | Jobs on a 156-qubit device |
|---|---|---|---|---|---|---|
| qpu-v1 | `17 // 136 :: 136 \|\| 8x17` | 136 | 17 | 139,264 | 275,264 | 1 (136) |
| qpu-v2 | `32 // 256 :: 256 \|\| 8x32` | 256 | 32 | 262,144 | 518,144 | 2 (152 + 104) |
| v1 + flowering | `23 // 142 :: 142 \|\| 8x17,1x6` | 142 | 23 | 145,408 | 287,408 | 1 (142) |
| v2 + flowering | `38 // 262 :: 262 \|\| 8x32,1x6` | 262 | 38 | 268,288 | 530,288 | 2 (156 + 106) |
| sonnet-exercise | `28 // 420 :: 420 \|\| 15x28` | 420 | 28 | 430,080 | 850,080 | 3 (150 + 150 + 120) |

Totals per layout also include: hologram points = qubits, MENTE coefficients = cells (a design choice; per-qubit is possible), shots = cells x 4096, and the size of one cell's state (8 qubits: 4 KB; 15 qubits: 512 KB).

## 3. Honest limits (please keep these in every public description)

- A 136-, 256- or 420-qubit **state is never simulated as a whole**: it would need 2^136 (about 10^41), 2^256 (10^77) or 2^420 (10^126) amplitudes. What runs is each cell on its own, and cells are independent, so the joint state is a **product of small blocks, with no entanglement between blocks**. That is a layout and a sampling plan, not a quantum computer and not a quantum advantage.
- Inside a cell, the circuit is a GHZ-like chain with independent flips. Measured (and tested) pairwise correlation inside a cell is 0.25 at MENTE 0.5; across cells it is at noise level. A faked run that copies one cell into another is detected by `analyze`.
- Hardware: only the **job packing** exists. It does not check a real device's coupling map, queue, or noise. 136 fits one 156-qubit device by count; 256 and 420 need several jobs (that is exactly the `||` cut). No credentials, tokens or account names are in the repo, and none are needed for what is built.
- All cryptography in this project is classical. Nothing here is "quantum-secure".

## 4. Algorithm paths and analysis

| Path | What it is | Status |
|---|---|---|
| P0 Product-cell sampling | Each cell sampled on its own stream (`SeedSequence` spawn), repeatable by seed. | **built** |
| P1 Analysis | Per-qubit bias, correlation inside cells, largest correlation across cells vs the `1/sqrt(shots)` noise level, with a verdict. | **built** |
| P2 Bridges | Link neighbouring cells (a CX between two cells) so the register is no longer a product. Whole-register simulation is impossible; options are stabiliser or matrix-product-state simulation for limited entanglement (needs Qiskit Aer or similar), or real hardware. | **plan** |
| P3 Hardware jobs | Run each packed job on a real device, compare counts with the exact cell simulation. Needs a device account, a coupling-map check and a shot budget. | **needs you** (access) |
| P4 Error mitigation | Compare device counts with the cell model; estimate bias per qubit. | **plan** |
| P5 MENTE schedule | Feed per-cell MENTE coefficients from the game loop (one per cell per tick) into `sample`. The vector check (`validate_mente`) and fingerprint exist; the schedule itself does not. | **plan** |

## 5. Task list (the three "next steps" folded in)

| # | Task | Status | Notes |
|---|---|---|---|
| T1 | **Studio render check on a real GPU** | needs you / plan | Open the Animal chart, press Glass Tube, record 12 frames, download the PNG, and send me a screenshot (or run on a machine with a GPU browser). The headless browser here draws 3D blank, so I cannot do this part. |
| T2 | **Replay and guessing simulation against `gameloop.py`** | plan | Replay captured codes (must fail: single use), clock-skew limits, wrong-MENTE codes, lockout. Back-of-envelope (to be confirmed by the simulation): a code has 10^8 values, 3 ticks are accepted, and a handle is locked for 300 s after 5 failures, so at most 1,440 guesses a day: about 4 x 10^-5 chance per day, roughly 60 years on average for one handle. This ignores a stolen phrase or a compromised operator. |
| T3 | **Link the digest log to the Keccak audit chain** | plan | Recommended: do not touch `qpu_router.py`'s chain. Periodically write one entry, `AuditLogger.get().log(role, "digestlog.anchor", resource=<our head hash>, "success")`. That anchors our log's head (catching cut-off ends) without merging the two chains. Needs your decision on the role name and how often. |
| T4 | Cell-level MENTE binding in the rolling code | **partly built** | Built and tested: `mente_commit` (fingerprint of the per-cell vector; any one cell, the order or the layout changes it) and `slots.rolling_code` / `check_code` accept it. Not built: the signed claims in `slots.py` still carry one `mente` number (0..1); to carry the vector, the claim would hold the "mv1:" fingerprint instead, and `gameloop.py` would check the player's vector against it. Not done because it changes the exact 12-item claim set. |
| T5 | Bridges (P2) with a stabiliser/MPS simulator | plan | Needs Qiskit Aer (optional dependency). |
| T6 | Hardware job runner (P3) | needs you | Your account, your shot budget; I will not add credentials to the repo. |
| T7 | Hologram view of the layouts | plan | Draw `hologram()` points as bricks; bricks per qubit are the **visual detail level** (1024 free, 2024 optional). 430,080 to 850,080 bricks need instancing and a level-of-detail step on phones. |

## 6. Cryptography ideas (classical, labelled as ideas)

1. **Layout fingerprint in the claims.** `layout_id` (name + version + cells, hashed) could ride in the signed slot claims, so a score or slot says which layout it belongs to. It identifies a plan; it proves nothing about hardware.
2. **Ghost/shell key hierarchy.** Derive one key per cell from a master secret (HKDF with the cell number), so exposing one cell's key does not expose the others, and a ghost (cell) can be revoked alone.
3. **Notation line as a signed header.** The `GHOST // SHELL :: TOTAL || CELL` line, in a `.knot`, is human-readable and checked by the parser before use.
4. **Per-cell rolling codes** (T4).

## 7. Marketing, said honestly

Good, true angles: *"Build a 136-qubit map out of LEGO: every 8-qubit brick is a real circuit you can run on your own laptop."* · *"Slots, not keys: you keep your key."* · *"See exactly what leaves your machine before it leaves."* · a classroom kit: the sonnet exercise sheet, the knot meshes (`chartui mesh`), the layout ledger.
Avoid: "quantum computer", "136-qubit processor", "quantum-secure", "unbreakable"; any logo or implied endorsement from IBM, Google, Anthropic or others; showing a hardware result unless a real job ran (then show the job ID and date). Make the 1024 / 2024 bricks a **cosmetic detail level**, not an advantage in play, and keep any random draw out of paid items (loot-box rules). Prices, tax and refunds are for your payment provider and a lawyer.

## 7b. Sonnet exercise on PinkPop OS (built 2026-12-14)

`pinkpop/sonnet_exercise_api.py`, mounted in `pinkpop/service.py`, prefix `/api/v1/sonnet-exercise`. The signed claim is `sonnetexercise/1`
(`cure_oracle/qpu_lego/exercise_claim.py`): integer-only canonical JSON (MENTE as permille), σ2 Ed25519 over
`b"sonnetexercise/1 sigma2\0" + claim without sigma`. It is separate from `sonnetscore/1`, which is unchanged.

- `/layout`, `/sheet`: public computation, rate limited (`EXERCISE_RATE_LIMIT`, default 20/min per address). `/sheet` needs numpy (503 without).
- `/verify`: the key comes from the Pop Pass registry for that round and seat; the player's private key never reaches the server.
  Verification itself needs no numpy. `regenerated` says whether the sheet was recomputed from the seed and MENTE (None without numpy).
- `store=true`: appends `{i, t, round, seat, key_id, claim_digest, layout, prev, h}` to `<PINKPOP_DATA_ROOT>/sonnet_exercise/log.jsonl`.
  Digests only. The same claim from the same key is stored once. `/log` (operator) shows the last 50 entries and the chain check.
- Checked live on loopback: Pop Pass login, key registration, sheet (about 270 ms), local signing, verify and store, repeat (not stored again),
  tampered claim (refused), `/log` without token (403).
- Not done: no external URL was given, so nothing was fetched. "Fairy" does not exist in this repo. The MENTE fingerprint is now in the 12-claim
  `slots.py` set (see below).

Fingerprint in the signed slot claims (built 2026-12-14): the 12 claim items are unchanged. The `mente` item is now either one coefficient
(0..1, as before) or `mv1:` + 16 hex, the fingerprint of one coefficient per cell (`layout.mente_commit`). `validate_claims` accepts both and refuses
anything else (bool, wrong prefix or length). `gameloop.Operator.login` matches a fingerprint claim only with the same fingerprint (exact,
constant-time); a single number, a different vector or nothing is refused, and the rolling code is derived from it, so a code made for another vector fails.
Old claims with a number keep working.

## 8. Questions for you

1. Is "skeleton 19 / epidermis 3" what I found (`cure_initial` split and `round_circuit` events)?
2. For T3, which audit role name and how often should the anchor be written?
3. Is 8 qubits per cell for v1/v2 and 15 for the sonnet engine fine, or do you want other cell sizes (any size up to 16 works)?
