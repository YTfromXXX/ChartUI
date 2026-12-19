# A hash is not a hiding place: concealing small-label fields in cassette claims

Draft 1, 2026-12-19. Toy data from the public design notes. All primitives are classical (SHA-256, HMAC-SHA-256). Code: `kaggle/lego_circuit/hash_conceal.py`, test `test_hash_conceal_plain_is_inverted_commitment_is_not`.

## 1. Question
The cassette design notes keep raw labels out of the OS by sending `str_hash` and a one-letter `color_letter` (`expose_raw_labels: false`). Does that conceal the label?

## 2. Setting
Labels: 4 main notes and 8 sub-notes = 12. Grid: 8 x 5 = 40 cells. A field is a label, optionally with its cell.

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
The validator refuses a bare `sha256:` hash, a cell off the game's 8x5 grid (G_ for SPIRAL_FAIRY, L_ for FAIRY_LIFE_GAME), an unknown colour letter, extra keys.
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

## 6. Next experiments
- Frequency leak: with a deterministic tag, how many cell updates reveal the label partition? (not run)
- Cost of opening protocols: size of a signed claim carrying 28 commitments (not measured).
