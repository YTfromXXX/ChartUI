# Hugging Face datasets and the next Kaggle projects (plan, 2026-12-24)

Status: plan only. Nothing uploaded. PLE (deadline 2027-01-05) keeps priority; this runs in the gaps.

## 0. Facts and open points
- "PetFinder.my - AI Fur Good": **not found** by web search (2026-12-24). PetFinder.my's known Kaggle contests are the 2019 adoption-speed contest and the 2021-22 Pawpularity contest. Needed from you: the exact URL, start and end dates, and its Rules page.
- Kaggle competition data is normally **not redistributable**. Plan: never put competition files (images, tables, labels) in our Hugging Face datasets. Only our own created data goes there. Check the Rules page of each competition before anything else.
- Write-ups: link to them and cite; do not copy their text or code into a dataset unless the licence on the write-up allows it (check each one).
- Uploading to Hugging Face needs **your** account and a fresh write token on your machine (the one pasted earlier must be revoked). I prepare the files and the upload command; you run it.
- The "Cから4" in your message is ambiguous to me (plan C of the deploy plan, items 1-4 of the PLE list, or something else). I read it as "datasets built from our own material, listed in order". Tell me if you meant otherwise.

## 1. Dataset family (all our own material, one HF dataset repo each, private first)
| id | content | source of truth |
|---|---|---|
| `botanical-crn` | the 18 botanical units (unit01..18), flavour/strain table, seeds names, CRN digest | ChartUI `cure_oracle` files; no keys, no IBM CRN |
| `teaching-corpus` | per-model "gospel" and "apocalypse path" texts: see section 2 | written by us from open sources |
| `sources-ledger` | for every quoted passage: work, translation, licence, URL, retrieval date | hand-checked |
| `orchestration-runs` | table of runs: model (Sonnet or Ops), botanical element, competition/task, fixed split, metric before/after | produced by our scripts |
| `leaderboard` | ranking by section 3 | derived from `orchestration-runs` |

Each repo gets a dataset card: purpose, licence, what is not included, how it was made, known limits.

## 2. Teaching corpus: "gospel" and "apocalypse path"
Reading of your idea, to confirm: for each model, one **gospel** = a corpus of positive lessons/examples the model gives the animals (task data entries), and one **apocalypse path** = a corpus of failure cases and warnings (what goes wrong). First seed words: Ra, Allah, John, Jonah.
Rules for the religious/archaeological material (so the dataset is usable and respectful):
- Each tradition stays itself: Egyptian (Ra), Islamic (Allah, with Quran passages from a licensed translation), Christian (John, Jonah) and Hebrew-Bible (Jonah). No claim that they are the same figure, no mockery, no invented scripture presented as real. Anything we write ourselves (plays, narration, formulas) is labelled "original, fictional/educational".
- Mesopotamian material (signs, the serpent in texts) is quoted only from open editions (for example open cuneiform corpora and public-domain translations), each with its licence in the ledger.
- Forms per entry: a short play script, a narration, and (where it fits) a formula or table; all linked to the same seed word and to the ledger.
- No machine-made "quotes" of prophets or scripture: a quote needs a ledger row or it is not a quote.

## 3. Ranking (defined so it can be measured)
"Which botanical element gives which animal the most learning" becomes: for a task set (the animals = the rows or classes of a competition-like task, using only data we may use), run the same pipeline with one botanical element added as a feature/prompt, with a **fixed split and seed**; rank elements by the metric gain over the no-element baseline. Report mean, spread over seeds, and the baseline. No gain claims without the baseline. Ties are shown as ties.

## 4. Schedule (PLE first)
| Date | Work | Owner |
|---|---|---|
| 12-24 | Confirm the competition URL and rules; decide public or private datasets | you |
| 12-25 to 27 | Build `botanical-crn` and `sources-ledger` skeleton; dataset-card template; validation script (schema, licence present, no keys) | me |
| 12-28 to 1-2 | Collect seed passages for the 4 words with ledger rows; first play/narration drafts | me, with your review |
| 1-3 to 1-5 | Only if PLE is submitted: HF repo creation (private) and first upload | you run, I prepare |
| January | `orchestration-runs` and `leaderboard` once a competition with usable rules is fixed; write-up notes | both |

## 5. Decisions needed
1. Exact competition URL and its rules (permission to use data and to publish derived work).
2. Public or private on Hugging Face for the first upload (private recommended).
3. OK to treat "gospel / apocalypse path" as positive-lesson and failure-case corpora as above.

## 6. Revision (2026-12-24, after the owner's correction)
- **Exemplars include apocalyptic-genre texts** (genre tag `apocalyptic`). They are good examples, not warnings.
- **The failure set is carried only by symbols, formulas and observer records** (people and signs that remember; observers who imitate iconoclasm). Failure entries are `formula` or `paper`, need a formal part, and use observers as the only speakers. No prophet voice.
- **Rubric adopted as a lens** (`datasets/teaching_corpus/lenses.md`): `apostolic_rule` with two checks (two testimonies by prophets and apostles; read in light of apostolic preaching summarised in the early creeds, not as myth). It is a Christian-tradition lens and is **only applied to Christian texts**; Jewish and Islamic texts get their own transmission lenses (`torah_mesorah`, `quran_isnad`). Lens results are assessments with sources, not verdicts on which tradition is right.
- **Plays about Moses and Aaron, Abraham and Muhammad (SAWS)**: prophets are never speakers or on-stage characters; they appear only through cited quotation, narration and scholars' or observers' commentary. This follows the widespread Islamic convention against depicting prophets and keeps us from inventing speech for any of them. Honorific "SAWS" is kept in narration that follows Muslim usage and omitted in neutral scholarly papers; the choice is stated per entry.
- **Research strands for the new plays and papers** (each source goes in the ledger with licence before use): early alphabet archaeology (Proto-Sinaitic to Phoenician, Ugaritic abecedaries and letter order), letter-order systems (Hebrew and Arabic abjad orders, Indic scripts ordered by place of articulation, Hangul's featural design), recitation traditions that are documented (Torah cantillation, Quranic tajwid, Vedic recitation) and acoustic phonetics (formants, spectrograms). Measured acoustics is kept apart from speculation about "wave meaning of letters", which is labelled speculation.
- **Signatures**: each paper/play entry may carry a σ2 signature (classical Ed25519-style claim, like our other claims) over its text hash, so later changes are visible. Never "quantum-secure".
- Implemented: `datasets/teaching_corpus/validate.py` (rules above as checks), `lenses.md`, an example file and 6 tests.

## 7. Added 2026-12-24 (owner/Gemini-side confirmation)
- **Seat data for the authorship contest**: write and collect at least 30-50 labelled lines per seat (18 seats), generated by our own runs with a generation log. Starts **after the PLE submission** and the current base tests. Scripts with known speakers are counted by their labels, never through a classifier; a classifier is applied only to the task "name the seat of an unlabelled passage".
- **Mass evidence for sources-ledger**: `datasets/teaching_corpus/ledger/mass_evidence.json` lists, for each line, the five character bigrams that add most to its bubble mass (with additive contributions). Area ratio is a line-length stand-in and theta 0.15 is 仮 in every row, until real panel layouts (about two pages) are supplied.
