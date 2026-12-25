# datasets/

Own data only. Nothing here comes from a Kaggle competition, and no key of any kind is stored.

- `teaching_corpus/`: `validate.py` (entry rules), `lenses.md`, `freedom.py` (freedom level; tier numbers are provisional, every result says 仮), `whitepaper.py` (two-signer bundle and key hand-over), `mentesearch_main.py` (contract `mentesearch-main/1`), `manga_mass.py` (`manga_mass_search/1`: scene key `(title) : (persona count)`, bubble mass, top-5 bigram evidence; area ratio is a line-length stand-in, theta 0.15 仮), `ledger/mass_evidence.json` (generated: `python -m datasets.teaching_corpus.manga_mass`), `fiku_title_call.py` (18 seats + Luna/Lenia anchors on the 8x6 FIKU grid, seven shapes), `plays/second_play.md` (second play, draft), `namespace.py` (identifier `gemini_candy_flash_botanicalCRN_(os: import:)`, a label only), `banquet/` (scene, 18 personas, five-act play).
- `venetian_solitaire/rules.json`: only the confirmed basic rules; nothing inferred.
- Tools: `tools/whitepaper_cli.py` (local keygen, sign, verify, hand-over), `tools/make_decks.py` (the three .pptx decks in `docs/decks/`).
- Tests: `python -m pytest tests/backend/test_teaching_corpus.py tests/backend/test_banquet.py tests/backend/test_freedom.py tests/backend/test_whitepaper.py tests/backend/test_whitepaper_cli.py tests/backend/test_mentesearch_main.py tests/backend/test_decks.py tests/backend/test_manga_mass.py tests/backend/test_fiku_title_call.py`
- Title call: direction notes in `docs/plans/2026-12-24_title_call_direction_notes.md` (BPM ramp 90→140 is a proposal from the project notes).
- `title_call_plan.py`: gridnode/1-shaped, unsigned stage-plan claims and the half-beat staggered timeline; outputs in `docs/title_call/` (`python -m datasets.teaching_corpus.title_call_plan`).
- BOOK rack: `schema/apollo_book_rack.graphql`, `python_vm_api/vm_bridge.py`, `datasets/teaching_corpus/fiku_7beats_coords.json`; plan in `docs/plans/2026-12-25_apollo_book_rack_and_bmi_vm.md` (design only: no Apollo, Unity or Next.js build here).
- Draft sound: `title_call_midi.py` -> `docs/title_call/audio/` (four MIDI files and a cue sheet; structure verified, not listened to).
- Unity/GUI: `unity_webgl_coords.py` -> `unity_webgl_coords.json`, `luna_rig_spec.json`; plan in `docs/plans/2026-12-25_unity_luna_and_fairy_gui.md` (no Unity project built).
- Integration: `python_vm_api/graphql_runtime.py` + `sample_queries.graphql` (executable in-process with graphql-core), `tests/backend/test_book_rack_integration.py`.
