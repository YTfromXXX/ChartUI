# LEGO circuit board — submission draft (Notebook + Writeup)

An explanation, not chain data. The "6-byte circuit" is a toy model used to teach structure.
Every figure and animation must carry the label: **illustration only, not real blockchain data**.
Not affiliated with or endorsed by Litecoin, LEGO or any other brand.

## 1. Whiteboard: two ways to look at MWEB

| | MWEB direct visualization | 6-byte circuit proxy (structural) |
|---|---|---|
| What you draw | Public fields only: commitments, kernels, peg-in/out | A fixed 6-byte state per part: input, gate, wire, output, peg-in, peg-out |
| Amounts / addresses | Hidden by design, so they cannot be drawn | Not modelled; the toy has no amounts |
| Strength | Honest about real data | Readable, animatable, LEGO-mappable |
| Weakness | Mostly opaque bytes | A model: it teaches shape, not facts |
| Label to show | "public fields of real data" | "toy model, not chain data" |

Rule for the notebook: never present the proxy as if it were the real chain.

## 2. Simple game loop (one tick = one beat)

1. **Input**: the player places or swaps a LEGO part.
2. **Update**: the part's 6-byte state changes; the circuit re-evaluates.
3. **Sign**: the part record is signed with a fresh challenge (section 3).
4. **Draw**: the CG-style monitor animates the signal through the circuit.
5. **Score**: valid signed parts add to the score; replayed or expired ones add nothing.

## 3. LEGO part analysis with dynamic signatures

`parts.py` (tested in `tests/backend/test_lego_parts.py`) shows the idea:

- Each part (`brick_2x4` wire, `plate_1x2` gate, `tile_1x1` input, `round_1x1` output, `slope_2x2` peg-in, `technic_pin` peg-out) has a public fingerprint of its 6-byte state.
- "Dynamic" means the signature covers a **fresh challenge**: nonce, tick and expiry. An old record cannot be replayed (`replay`), a late one fails (`expired`), an edited one fails (`bad-signature`).
- Signing uses the σ2 Ed25519 key already in `ppc_sdk/sigma2.py`; checking is offline.
- Link to MWEB: real kernels also carry signatures that bind a transaction to its public fields. Ours is a simplified Ed25519 stand-in, not the real scheme.

## 4. Planned (waiting for the 4-panel story)

- Story panels that expand sections 1–3.
- Animation (HTML canvas, exported to a short MP4/GIF).
- Civil-engineering mapping (load paths as signal paths), if that is what was meant.
