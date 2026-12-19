# unitpack/2 — 270 Game-of-Life circuits on the 6 x 8 seed grid (botanical CRN file, public form)

`unitpack-2.json` is built by `kaggle/lego_circuit/unitpack.py` from the flavour wheel words and the seed grid. It is unsigned: the publisher signs it with their own σ2 key (`unitpack.sign`), anyone checks it with `unitpack.verify`.
("CRN" here is the game's botanical file; it has nothing to do with an IBM cloud resource name, and no such value is in this repo.)

## Names, as you asked
- **Circuit names** come from the flavour wheel picture: its 72 leaf words (SWEET 19, SOUR 15, BITTER 20, SPICY 18; see `flavorwheel.py`) are exactly the 72 sigil slots, slot *s* = leaf *s*. A circuit is `<leaf>.<unit>.<round>`, for example `mimosa.unit01.00`; all 270 names are different.
- **18 botanical units** are 18 of the wheel's words: mimosa, lilac, orange, cherry, apricot, violette, rose, jasmin (8 blossom words, `flower`) and rosemary, sage, basilicum, thyme, dill, cinnamon, saffron, parsley, fennell, mint (10 herb and spice words, `herb`). This replaces my earlier self-chosen list.
- **Seeds titles on the game cells (桝)**: the 6 x 8 grid of the Sativa/Indica chart has 47 named cells (55 distinct names, some cells hold two or three names joined by "&") and one blank cell. Every circuit sits on one cell (all 48 cells are used).

## Where the product names are
The chart's titles are product names of a commercial seed catalogue (the pictures carry ™ marks), so they are not in this public repository. Public form: each cell has only a commitment (`seed_commit`, blinded with a private secret).
Private form: `local/botanical_crn.private.json` has the same entries with `seed_title`, built from `local/chart_text.json` (my transcription of all the text in both pictures) and `local/seed_secret.hex`; the `local/` folder is git-ignored and was handed to you as a file. If you want the titles in the public files, tell me and I will add them.

## What this does not do
- No job was run on any device; `ibmq_tokyo` is only the name recorded from `docs/qpu_campaign/campaign_config.json`, and I cannot confirm that device is available. "IBM bike kit" is not defined in anything I have; not built.
- It is a classical Game of Life run (8x8 torus, 16 generations); no encryption, no quantum claim.
- `bedrock_models.md` lists the 9 featured models on the Bedrock page you named, read 2026-12-19; not the full catalogue.
