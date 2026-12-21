# A hash is not a hiding place: concealing small-label fields in cassette claims

Draft 1, 2026-12-19. Toy data from the public design notes. All primitives are classical (SHA-256, HMAC-SHA-256). Code: `kaggle/lego_circuit/hash_conceal.py`, test `test_hash_conceal_plain_is_inverted_commitment_is_not`.

## 1. Question
The cassette design notes keep raw labels out of the OS by sending `str_hash` and a one-letter `color_letter` (`expose_raw_labels: false`). Does that conceal the label?

## 2. Setting
Labels: 4 main notes and 8 sub-notes = 12. Grid: 8 x 5 = 40 cells (a toy size used only in this study; the real grid, as in the chart and in `gridnode/1`, is 8 x 6 = 48 cells: the validator was corrected on 2026-12-21 from rows 0..4 to 0..5). A field is a label, optionally with its cell.

| Search space | Size | Entropy |
|---|---|---|
| label | 12 | 3.58 bits |
| label x cell | 480 | 8.91 bits |

## 3. Results (measured on this container, one Python thread, about 3.0 million SHA-256 per second)
1. **Bare `sha256(label)` conceals nothing.** Hashing the 12 public labels inverts every digest in about 4 microseconds. The test confirms all 12 are recovered. Adding the cell makes it 480 guesses, about 0.16 ms.
2. **A secret salt only moves the problem to the salt.** A salt known to the OS side, or short, adds nothing. To hold a one-hour single-thread search for the 12-label space, the salt needs about 37 bits; a real key needs 128 or more. At that point it is a MAC, not a salt.
3. **A keyed tag (HMAC over game, cell, nonce, label) hides the label from anyone without the key**, and a fresh nonce makes equal labels produce different tags. But whoever can verify the tag can test all 12 guesses. A verifier that can check a label can also guess it. Keyed tags therefore suit "only the cassette owner checks", not "the OS checks but must not learn".
4. **A commitment with a random 128-bit blinder** (`sha256(domain | length | label | r)`) is the only form tested that hides the label from a verifier with unlimited guesses, because the guess must also cover `r`. It stays binding: opening with another label fails. Each new blinder gives an unlinkable commitment of the same label. The cost is that the player keeps `r` and reveals it when they choose to open.

## 4. Recommendation for the claim format
- Replace `str_hash` with `commit`: `sha256(DOMAIN | label | r)`; the OS stores only the commitment, never `r`.
- Keep `color_letter` only if leaking one of four classes is acceptable. It is 2 bits of the 3.58, so it is a leak, not a label.
- Put the commitment inside the signed claim (as we do with the MENTE fingerprint), so it cannot be swapped after signing.
- If the OS must verify without learning the label, use zero-knowledge proofs; that is out of scope here and not built.

## 4b. Implemented: `gridnode/1`
`cure_oracle/qpu_lego/grid_claim.py` (numpy-free). The claim has `format, game, cell, color, commit, merkle_root, nonce, iat` and a σ2 signature over
`b"gridnode/1 sigma2\0" + canonical JSON`. `commit` is `c1:` + SHA-256 of the blinded label, the same construction as the study module (a test checks they agree).
The validator refuses a bare `sha256:` hash, a cell off the game's 8 x 6 grid (G_ for SPIRAL_FAIRY, L_ for FAIRY_LIFE_GAME; x 0..7, y 0..5), an unknown colour letter, extra keys.
`Ledger.accept` checks the signature and registered key, a 600 s time window and one use per (key id, nonce). `open_commit` is the player's voluntary reveal and also
checks the label belongs to the claim's colour letter. Endpoint and storage (2026-12-19): `pinkpop/grid_api.py` mounts `POST /api/v1/grid/sync` and `GET /api/v1/grid/node/{game}/{cell}` (public, rate limited, commitments only) and
`GET /api/v1/grid/nodes` (operator). The key comes from the Pop Pass registry for that round and seat. Accepted claims are appended and fsynced to
`<PINKPOP_DATA_ROOT>/grid/nonces.jsonl` (key id, nonce, cell, colour letter, commitment, root; no label, blinder or signature) and reloaded at start. The record is written before the
nonce is consumed in memory, so a failed write answers 503 and the claim can be retried. A damaged file stops the service from starting the guard (503) instead of running with a partial one.
Tested: replay, restart, damage, failed write, wrong signer, malformed claims, rate limit. Not built: log rotation or compaction of the nonce file, a nonce expiry (the file grows with every accepted claim),
a hash chain over it, and the zero-knowledge variant.

## 5. Limits
- Timing is one CPU thread. GPU or cluster rates were not measured; the conclusion (microseconds for 12 or 480 guesses) does not depend on them.
- Real label sets may be larger than the toy one. The argument scales: concealment needs either a secret the verifier lacks or a random blinder, never size alone below about 2^80.
- Only the hashing step is studied. Traffic patterns, timing and which cell is updated remain visible to the OS.

## 6. Experiment: how much does a deterministic tag leak? (run 2026-12-19)
Code: `kaggle/lego_circuit/tag_leak.py` (`python3 tag_leak.py`, seeded, about 2.5 s), test `test_tag_leak_deterministic_tags_leak_fresh_ones_do_not`.
Simulation with real HMAC-SHA-256 and the commitment from section 3. The observer sees (cell, tag) per update plus the public colour letter, and knows the 12 labels and their
frequencies. Each update picks one of 40 cells at random; labels follow either a uniform prior or a skewed one (weight 1/rank, a stand-in for "players favour a few labels"; assumed, not measured from real play).
40 trials per cell of the table; values are means. `link` = chance two updates with the same label look linked; `acc` = labels named correctly by frequency analysis; `base` = guessing the most frequent label;
`letter` = best guess from the colour letter alone.

| prior | tag | updates n | link | acc | base | letter only |
|---|---|---|---|---|---|---|
| skewed | global (`HMAC(label)`) | 20 | 1.00 | 0.38 | 0.32 | 0.50 |
| skewed | global | 100 | 1.00 | 0.61 | 0.33 | 0.49 |
| skewed | global | 500 | 1.00 | 0.75 | 0.32 | 0.48 |
| skewed | global | 2000 | 1.00 | 0.88 | 0.32 | 0.48 |
| skewed | per cell | 500 | 0.025 | 0.37 | 0.33 | 0.48 |
| skewed | per cell | 2000 | 0.025 | 0.53 | 0.32 | 0.48 |
| skewed | fresh nonce | any | 0.000 | = base | 0.32 | 0.48 |
| skewed | commitment | any | 0.000 | = base | 0.32 | 0.48 |
| uniform | global | 2000 | 1.00 | 0.08 | 0.09 | 0.34 |

Results.
1. **A global deterministic tag links every pair of updates with the same label** (link 1.00, false links 0) however long the key is. The label itself stays unknown only while label frequencies are flat: with the uniform prior the names stay at chance (0.08), but the partition is fully visible.
2. **With uneven label use, names follow from counting.** At 500 updates the observer names 75% of labels, against 32% from the prior and 48% from the colour letter alone; at 2000 updates, 88%. Key length does not change this.
3. **Binding the cell into the tag helps but does not fix it.** Linking falls to 0.025 (about one in 40, the chance two updates share a cell), but each cell still accumulates repeats: skewed labels are named at 53% after 2000 updates (about 50 per cell), up from the 32% base.
4. **A fresh nonce or blinder leaves nothing beyond the prior**: no links, accuracy equal to the base rate in every run.
5. **The public colour letter is a leak of its own**: it lifts the guess from 0.32 to 0.48 (skewed) and from 0.08 to 0.33 (uniform) with no tags at all, whatever scheme is used.

Limits: toy label set; the skewed prior is an assumption; one attack (frequency matching of repeated tags); no side channels (timing, which cells update). Real play with a few favoured labels would sit near the skewed rows.
Consequence for the claim format: `gridnode/1` uses fresh blinders, so these leaks do not apply to `commit`; the colour letter remains the one disclosed field and should be dropped if that matters: it discloses 2 of the 3.58 bits of the label (12 labels fall to 3 candidates).

## 7. Next experiments
- (done, section 6) frequency leak of deterministic tags.
- Cost of opening protocols: size of a signed claim carrying 28 commitments (not measured).

## 8. If the colour letter is removed (rules, 2026-12-19; analysis only, nothing changed in code)
Evidence for the numbers: section 6. Facts about the code: `grid_claim.py`.

| Area | Rule |
|---|---|
| Privacy | The OS stops learning 2 bits per update: a guess from the claim alone falls from 0.48 to 0.32 (skewed labels) and from 0.33 to 0.08 (uniform). What remains visible is the cell, the time, the root and the signer. |
| Signature | The colour is inside the signed bytes. A claim without it is a different message, so it needs a new format string and domain (`gridnode/2`, `b"gridnode/2 sigma2\0"`). Old v1 claims must not verify as v2, and the reverse, which separate domains guarantee. |
| Validation | One check disappears: `open_commit` could no longer test that the opened label belongs to the claimed colour, so any of the 12 labels would open. The binding to the commitment is unchanged. |
| Lookups | Anything the server answered by colour (`leniaNodesByColor` in the design notes) cannot be answered from server data. Options: the player filters locally after opening their own commitments, or sends a signed query naming the colour they choose to reveal. |
| Tier and perfume mapping | Luna's `perfume_link` and `mente_tier_target` hang off the colour. They must move to the player's side, or the player may reveal the colour only when they claim a reward, as a separate signed opening. |
| Stored data | Ledger lines and checkpoint nodes carry `color` today. A v2 ledger would simply omit the key; the loader should read it with a default so old files still load. |
| Middle path | Replace the letter by a coarse hint chosen per update by the player (for example one bit) or by an optional field the player may leave out. This keeps some lookup while limiting the leak to what the player picks. Not measured. |

Recommendation: drop the letter from the signed claim, keep a separate opt-in signed "reveal" record for rewards and lookups.
