# datasets/

Own data only. Nothing here comes from a Kaggle competition, and no key of any kind is stored.

- `teaching_corpus/`: `validate.py` (entry rules), `lenses.md`, `freedom.py` (freedom level; tier numbers are provisional, every result says 仮), `whitepaper.py` (two-signer bundle and key hand-over), `mentesearch_main.py` (contract `mentesearch-main/1`), `manga_mass.py` (`manga_mass_search/1`: scene key `(title) : (persona count)`, bubble mass, top-5 bigram evidence; area ratio is a line-length stand-in, theta 0.15 仮), `ledger/mass_evidence.json` (generated: `python -m datasets.teaching_corpus.manga_mass`), `namespace.py` (identifier `gemini_candy_flash_botanicalCRN_(os: import:)`, a label only), `banquet/` (scene, 18 personas, five-act play).
- `venetian_solitaire/rules.json`: only the confirmed basic rules; nothing inferred.
- Tools: `tools/whitepaper_cli.py` (local keygen, sign, verify, hand-over), `tools/make_decks.py` (the three .pptx decks in `docs/decks/`).
- Tests: `python -m pytest tests/backend/test_teaching_corpus.py tests/backend/test_banquet.py tests/backend/test_freedom.py tests/backend/test_whitepaper.py tests/backend/test_whitepaper_cli.py tests/backend/test_mentesearch_main.py tests/backend/test_decks.py tests/backend/test_manga_mass.py`
