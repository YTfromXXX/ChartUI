# LEGO circuit board — submission draft (Notebook + Writeup)

An explanation, not chain data. The "6-byte circuit" is a story-and-toy model used to teach structure.
Every figure and animation must carry the label: **illustration only, not real blockchain data**.
Not affiliated with or endorsed by Litecoin, LEGO or any other brand.

## 0. What "6-byte circuit" means here (from the author)

After the physical **octagon device** is built (two binary devices in which cubes of different mass coexist),
the 6-byte circuit is the **hole** where a quantum path intervenes. What passes through that hole is a
48-bit frame. It is a fictional device in a story; no such hardware exists and nothing here is physics.

| Byte | Meaning |
|---|---|
| 0 | Lane: METAL / ANIMAL / CRYPTO / META |
| 1 | Phase: peg-in, peg-out, cut-through, verify OK, verify warning |
| 2–3 | Intensity (density or tempo, normalized) |
| 4–5 | Check (hash fragment; the grid coordinate is folded in, not sent) |

`frame_pack` / `frame_unpack` in `parts.py` implement this layout and are tested.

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

## 4. Four-panel story (from `4マスストーリー_2026.md`) mapped to this notebook

The author's material is a staged "dive" animation through a skeleton watch. We keep the staging and use a
generic skeleton-watch model, with no maker's name or logo in any public file.

| Panel | Dive stage | Notebook content |
|---|---|---|
| 1 | Extreme long shot, then a fast zoom to the dial | The whole octagon device, with the LEGO board small in the corner |
| 2 | First layer: through the skeleton movement | LEGO parts layer: each part with its role and signed record (section 3) |
| 3 | Core: slow descent into the tourbillon | The hole: 6-byte frames flowing; hidden amounts shown as fog |
| 4 | Beyond: abstract space, then a quiet end | MWEB view vs proxy view side by side (section 1); closing score |

Secrecy is drawn as fog or transparency, never as a made-up number.

## 5. Not used from the material, and why

- "BCH raises the block size by *6-byte signatures*" mixes up two things. BCH raised the block size limit (to 32 MB); it is not a 6-byte signature scheme. The notebook does not repeat it.
- The 2026 MWEB incident and the Litecoin organization details in the material are unverified here, so they stay out until checked against primary sources.
- The ETH / Sol comparison is a separate topic and is not part of this submission.

## 6. Animation: through the hole

`frame_hole.html` (built by `make_hole.py` from `frame_hole.template.html`): two octagon devices with cubes of different mass, a central hole, and 6-byte frames passing through. Inside the hole the frame fades and its intensity bytes show as fog. The frames are made by `frame_pack`, so each one verifies.

## 7. Two-page memo

`memo_2page.md` is the draft memo for outside readers. Placeholders in [brackets] are for the team to fill in. It makes no claim of affiliation or vulnerability.

## 8. Panel 4: two views side by side, with the NEO rack

`panel4.html` (built by `make_panel4.py`) puts invented "public fields" on the left and the 6-byte proxy on the right,
and below them a price line from `neo.py` with the rack's state shaded.

- **Rack**: two attached indicators (a moving-average cross and an RSI-like one, both written here as textbook
  formulas; no third-party MT5 indicator is copied). The "kakuhen" state starts after 4 bars where all attached
  indicators agree and ends at the first disagreement.
- **Handle measure** (`neo.measure`): handles sit on the octagon's vertices, handle k has mass 1+k, density = total mass
  divided by the octagon's area (2·√2·R²). Two handles: mass 3, density 1.061. This is a rule of the game,
  not a physical measurement.
- All prices and fields are seeded inventions. Nothing is a market signal or advice.

## 9. GIFs

`gif/foundation_route.gif`, `gif/frame_hole.gif`, `gif/panel4.gif` (640 px wide, 8 fps, about 35 to 190 KB each),
made by `node render_gifs.js` (Playwright + ffmpeg). The script steps each page's clock by hand, so the output is repeatable.
Each GIF keeps the on-screen "illustration only, not chain data" label.

## 10. Adding indicator types on the LEGO circuit carpet (next session)

To add a type, write one function `f(prices, i) -> -1 | 0 | 1` and register it in `neo.INDICATORS`; the rack then
needs all attached indicators to agree, and `neo.measure` gives the handle mass and density for the new count.
Open choices to settle together: which types (trend, momentum, volatility, volume-like), the cap of 8 handles
(one per octagon vertex), and whether each type gets its own LEGO part. Only formulas we write ourselves.

## 11. Carpet: momentum indicator and the permanent Y axis

`carpet.html` (built by `make_carpet.py`, GIF in `gif/carpet.gif`) attaches a third handle: a momentum indicator
(rate of change over 10 bars, squeezed by `tanh`). Method chosen: fixed map, then clip.

- **Permanent Y axis**: every curve lives on the fixed range -1 to +1 (`neo.Y_MIN`, `neo.Y_MAX`). The page never
  rescales, so the same height always means the same value; extreme inputs are clipped at the edge, not stretched.
  A test checks that all curves stay inside it and that the page uses the same constants.
- Curves are drawn as smooth free curves (quadratic midpoints). The first 14 bars are a warm-up for the RSI-like line.
- Three handles: total mass 6, density 2.121. The momentum signal is +1 above 0.25, -1 below -0.25, otherwise 0.
- Still a toy: not a market signal.

## 12. Volume-style indicators: MFI attached, OBV registered

- **4th handle: MFI** (`mfi_side`, curve `(MFI-50)/50`), 14 bars, the close used as the typical price. Signal +1 above 60, -1 below 40.
- **OBV** (`obv_side`) is registered but not attached to the carpet; it waits for the selection discussion.
  Our version divides the signed volume of the last 10 bars by their total volume, so it is bounded by -1..+1 without rescaling.
- The volume series is invented (`synth_volumes`: larger when the price moves more). It is not traded volume.
- Four handles: mass 10, density 3.536. All five together: mass 15 (the octagon holds up to 8).
- Observation for the discussion: all curves come from one price series, so they move together. Extra
  indicators add little independent information unless they respond to a different input. This is a property of the toy, not a finding about markets.

## 13. Next: selection discussion in front of the Animal chart

Agenda: keep MFI, OBV, or both; whether to add a volatility type; one LEGO part per indicator; the cap on handles.

## 14. Orange spring, purple engine (`engine.py`)

- **Orange = spring.** The momentum curve is the target of a damped spring (stiffness 0.5, damping 0.7, so it overshoots).
  Its stored energy (scaled by 12, clipped to 0..1) is "how hard the spring is wound".
- **Purple = engine.** Positive money flow is torque. The spring's energy is released as extra torque only while purple is above
  0.2, so the engine fires when the money flow confirms the spring, and not otherwise. Speed `omega` is clipped to 0..4
  (the same range as the Animal chart's `vortexSpeed` clamp). The acceleration flag is on when purple confirms and the energy is above 0.5.
- On the carpet run (seed 5): top speed 1.86, the acceleration flag on for 1 bar; other seeds reach 2.1 to 2.3 with 2 to 3 bars.
  Rare by design, so the lit moments mean something. Tests cover the overshoot, no torque without purple, the gate, bounds and determinism.

### Where it plugs into the Animal chart (proposal, no ChartUI component changed yet)

`components/3d/AnimalIndicators.tsx` already takes `vortexSpeed`, `vortexAcceleration` and `atrPulse` (set in
`components/KnotChartWorkspace.tsx` around line 690). Mapping:

| Toy model | Animal chart prop | Effect on the existing seven-point vortex |
|---|---|---|
| engine `omega` | `vortexSpeed` | the vortex spins faster |
| engine `acceleration` | `vortexAcceleration` | the marked node grows and turns pale yellow |
| spring `energy` | `atrPulse` | the vortex "breathes" harder while the spring is wound |

This needs a decision on the live side: the chart's own inputs come from real series (RSI omega, ATR), so the toy values
should be a separate demo mode and must not replace them silently.

### Drawn on the carpet

`carpet.html` and `gif/carpet.gif` now show, under the curves, an orange coil whose block follows the spring position
(with a tick for the momentum target and the stored energy) and a purple rotor whose speed is `omega`, with a gold ring and
"ACCEL" while the acceleration flag is on. The rotor angle is the running sum of `omega`, so the GIF is repeatable.

## 15. Bollinger and RSI shapes on the lattice mesh (`shapes.py`, `mesh.html`, `gif/mesh.gif`)

Two MT5-compatible indicators were added to `neo.INDICATORS` and drawn as shapes. Both curves live on the permanent Y axis.

- **`bollinger_side`** (curve `bollinger_z`): middle = 20-bar simple average, bands = middle +/- 2 population standard deviations
  (the MT5 built-in definition). On the axis the close is its z-score (+/-3 sigma = +/-1), so the 2-sigma bands are the fixed lines +/-2/3.
- **`mt5_rsi_side`** (curve `mt5_rsi_value`): Wilder-smoothed 14-bar RSI as in the classic definition. It matches the widely quoted textbook sample
  (70.53, 66.32, 66.55, ...) to within 0.1; the small gap comes from the sample's rounded prices. The earlier simple-window `rsi_side` is a different
  variant and is kept only for the first demos.
- **Jagged cloud**: the band edges grow teeth, taller when the band width is changing fast (tooth = min(0.12, 1.5 x relative width change)).
- **Barbed wire**: a wave that winds around the close and swings as wide as the band is relative to its recent widest; a barb marks each crossing.
- **Lightning**: a bolt fires on the first bar a close leaves the bands, or when the bands release from a squeeze (width under 0.6 of its recent
  average, then up more than 15 %). It runs across the cloud between lattice rows (40 rows over -1..+1) and fades over 7 bars.
  The point is to flag the strike on the bar it happens; nothing is predicted.
- **No look-ahead**: every shape at a bar uses only bars up to it; a test recomputes on a prefix and gets identical shapes.
- The two MT5 screenshots were used only as a style idea (the first one's PowderBlue/Teal scheme sets the mesh page's colors). Nothing is copied from them.
- Still a toy on synthetic prices: not a market signal and not advice.

## 16. For traders: the NEO rack

`NEO_RACK.md` lists the six first chambers (`neo.CHAMBERS`), their parameters (`neo.DEFAULTS`, changed with `neo.with_params` or
`cylinder_report.py --set`), how to spin the cylinder (`neo.rotate`), what we already see, and a feedback form. One finding is written down there:
Bollinger is an event indicator, so under the all-agree rule it nearly silences the rack. Whether it should be a voter or only the lightning trigger is the
first question we ask.

## 17. MetaTrader 5 side (`mt5/`)

`mt5/DESIGN.md` (English first) plans the install steps, the parameter entry and the language builds. `mt5/NeoRack.mq5.template` + `mt5/i18n.json` +
`mt5/make_mql.py` generate `NeoRack_en.mq5`, `_ko.mq5` and `_ja.mq5`, with the inputs taken from `neo.DEFAULTS` so they cannot drift. The draft reads
MT5's built-in indicators through handles and only draws; it has been statically checked but **not compiled or run in MetaEditor**.
Korean and Japanese strings are drafts that need a native reader.

### Presets and export

`mt5/presets.py` makes `mt5/presets/*.set` and `mt5/PRESETS.md` (six starting points, what each does on the toy prices). `mt5/NeoExport.mq5` dumps bars and built-in
indicator values to CSV; `mt5/compare_export.py` compares them with a Python reference and with the toy rack. The `.set` format and both MQL5 files are unconfirmed on a real terminal.
`neo.run` now takes `rule` ("all" or "majority") and `bb_role` ("voter" or "lightning"), matching the MT5 inputs.

## 18. Knot numbers and the hand-tracking plan

`quipu.py` (tested) writes numbers as knots and builds letter-named cards; `docs/plans/2026-12_knot_punchcard_handtrack.md` records what the reference images show,
the proposed mapping to the NEO rack and a BTCUSD crossing, the hand-tracking plan, and the questions we need answered. `mt5/README.md` is the English trader README for the MT5 files.

### Holograms and the `.vdna` card

`holo.html` (made by `make_holo.py`) shows the 2D knot card (bagpipe shape, two loops cut at once, six cords at most), a camera-side and a subject-side hologram panel, and a beat strip.
`vdna.py` is a prototype `.vdna` file codec (structure only, never pixels). See the plan doc, section 6.

## 19. Still planned

- Story panels that expand sections 1–3.
- Animation (HTML canvas, exported to a short MP4/GIF).
- Civil-engineering mapping (load paths as signal paths), if that is what was meant.
