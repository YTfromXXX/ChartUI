# Bike kit, 400-year hologram map, metal table and FIKU mail (2026-12-19)

Code (all pure Python, in `kaggle/lego_circuit/`): `bikekit.py`, `metaltable.py`, `fikumail.py`. Tests: `test_bikekit_needs_the_key_to_change_qubits_and_maps_400_years`, `test_metal_table_and_sigma_cells`, `test_fikumail_lines_commands_templates_and_inbox`.
Nothing contacts a service, sends or reads mail, or holds a key.

## Bike kit (as you described it)
A virtual 3-4 qubit terminal. It starts at 3 qubits; 4 needs the API key to be present (`IBM_DASH_API_KEY` is only tested for "not empty"; I cannot confirm any such service, and the value is never read or logged).
It is a tiny classical simulation (no quantum computer, no security claim).

## 400-year hologram map ("400 light-years" = 400 years of light travel)
`holo_map(kit, 400, 100)`: ring at r years has fraction r/400; every qubit gets RY(pi x fraction), then CNOTs 0->1->2->3. Example (4 qubits):

| ly | most likely outcome | its probability |
|---|---|---|
| 0 | 0000 | 1.000 |
| 100 | 0000 | 0.531 |
| 200 | (all 16 equal) | 0.0625 |
| 300 | 1010 | 0.531 |
| 400 | 1010 | 1.000 |
The hologram front end would draw each ring's 16 (or 8) probabilities as brightness; that drawing is not built.

## Metal table (sigma space)
`metaltable.py`: 14 rare metals (Li, Co, Ga, Ge, In, Nb, Ta, W, Re, Pd, Ir, Pt, Nd, Dy) with atomic number and industry group, from general knowledge. No prices, no advice. Sigma-space cell = (Z mod 8, Z // 8 mod 6), the same 8 x 6 grid as the seed cells (14 metals fall on 13 cells). It is a bookkeeping rule, not knowledge about the metals.

## FIKU and the two mail parties (`fikumail/1`)
- Game URL A and B: the query `x` and `y` (0..255) become each party's position; the URL is parsed and never fetched. FIKU from the two positions: LINE, or KNOT when within 8 cells.
- A message from A to B (or B to A) holds the FIKU placement and either a **line** (セリフ, printable, at most 120 characters, may come from a template with only the slots `{fiku} {pos_a} {pos_b} {metal} {ly}`) or one **command**: `hologram.map [years 1..400]`, `kit.qubits [3|4]`, `metal.show [symbol]`, `fiku.place [ax, ay, bx, by]`.
- It is signed with the sender's own σ2 key. `Inbox.accept` checks the signature, that the key is registered for that party (a spoof, with A's key claiming to be B, fails), the 900 s window and a new nonce, then returns the data. `dispatch` is the only place a command takes effect, and only on the kit, the metal table and arithmetic. `kit.qubits 4` still fails without the key.
- The two e-mail addresses never go into a message or the repo. Each stays in your private environment (`FIKU_MAIL_A`, `FIKU_MAIL_B` are empty placeholders in `.env.example`); a keyed handle `mh1-...` matches mail to a party. Mail is only the transport: a command arriving by mail is just a candidate until it verifies.

## Not built
- Reading or sending mail (needs your mail account and consent); the hologram drawing; the 3D character; any real service call.
- Whether "IBM-DASH-API" exists, and what it would return, is unknown to me.
