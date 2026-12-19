# Silhouette pipeline and co-signature colour effect (2026-12-19)

Sources read: `Gemini方法.rtf`-style exports "Fairy-com" (SAM 3.1 architecture use case, AI film pipeline) and "G想定NEXT" (figurine prompt devices, OSVM age areas, U-32 thesis chain, YouTube figurine bridge), plus the architecture picture
"penguin: 骨格(19) 表皮(3)" (detector, tracker, memory bank, with the text and image encoders drawn as chip modules).

## Built (toy scale, offline)
- `cure_oracle/qpu_lego/silhouette.py` (numpy-free): `ToySegmenter` (a labelled synthetic grid, not a vision model), `Tracker` (memory bank of 3, propagates the previous masks and splits a merged detection between the tracks by nearest propagated centroid),
  `points` (22 = skeleton 19 + epidermis 3, integer 0..255), `fiku_hint` (coarse: LINE, MOUNTAIN, CIRCLE, OTHER; CROSS, TRIANGLE, SPIRAL, KNOT not detected).
- Claim `silhouette/1`: the prompt is a blinded commitment (as in `gridnode/1`), the mask is bound by a digest, signed with the player's own σ2 key. Other registered keys can co-sign the same bytes.
  `effect(level)`: level = 1 + valid distinct registered co-signers, max 7, with 7 colours, blades and spin rate. The verifier computes the level; a client-sent level is not read.
- `kaggle/lego_circuit/make_silhouette_sim.py` draws the contact sheet (penguins stay two tracks while touching; the ocarina stand-in; the 7 effect levels).
- The "white ocarina monitor" silhouette is a stand-in drawn in code (egg body plus mouthpiece), not an asset from the notes.

## Not built / not claimed
- No real segmentation model. "SAM 3.1" is treated only as a plug-in name the notes use; I could not confirm such a release, and nothing was called. A real model would implement `segment(frame, prompt)`; any key stays with the player and is never put in the repo.
- No 3D anime puppet, no spinning search window front end (only the render spec above), no figurine hardware, no film pipeline.
- Not adopted from the notes: the "BMI memory" demo decrypts with an XOR stream and calls it quantum-resistant; it is not a cipher we would use. We keep all crypto classical and never claim quantum security.
- The "botanical CRN" accelerator plan (18+ species, ibm_fes single-unit analysis, warm staged acceleration) is not started: it needs a real job on the player's own account, and the notes name "tomorrow 10 December" while today is 19 December, so the date needs confirming.

## Mapping notes
- "骨格(19) 表皮(3)" in the picture matches the earlier reading of the Luna LAB split (skeleton 19, epidermis 3); this is the first time the user's own material shows it.
- Colour letter removed from `gridnode/2` (paper section 8) and the effect level here follow the same rule: what a viewer sees is derived from verified signatures, not from a claimed field.
