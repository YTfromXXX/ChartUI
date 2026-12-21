# Moving the Sonnet browser to its own repository: scope and what is blocked (2026-12-21)

**Done (2026-12-21): copied to `YTfromXXX/ple-harness`, branch `claude/sonnet-browser-1797837732`, folder `sonnet-browser/` (commit `93f82fd`), no pull request. 86 tests pass there. ChartUI keeps its copy.**
Earlier note, kept for the record: the repository you named first, `YTfromXXX/pre-harness`, was not found: this session has no access to it. The repositories this account can reach are `YTfromXXX/ChartUI`, `SIGMA-UW`, `meshMeta` and `ple-harness` (plus three under `metadoggstation`). Nothing was pushed anywhere else. The closest name is `ple-harness`; I did not assume it is the one.

## What "the standalone Sonnet browser" contains today (all in this repository)
- The pages and scripts: `desktop/sonnet/` (about 620 KB: `index.html`, the scripts `sigma2.js`, `candy.js`, `quiz.js`, `map.js`, `searchbay.js`, `mapsearch.js`, `netsearch.js`, `mentesearch.js`, `chartui.js`, `paperframe.js`, `newsbay.js`, `remixpad.js`, `remixaudio.js`, `albums.js`, `fiku.js`, `gems.js`, `logo.js`, the generated `*.data.js`, `logo_sonnet_browser.svg`, `dj_set_cover.svg`, `tools/make_logo_files.js`, `README.md`).
- Python twins that the tests check the browser against: `ppc_sdk/` (`sigma2`, `quiz`, `ocarina`, `candy`, `keyreg`, `passlogin`, `sonnetscore`, `sonnettab`, `inputs`, and what they import; about 1.5 MB with its data), `cure_oracle/qpu_lego/` (`layout`, `silhouette`, `exercise_claim`, `grid_claim`), and for the Pop Pass browser test `pinkpop/` (`service`, `pass_api`) and the modules it imports.
- Tests: `test_candy`, `test_map_page`, `test_mapsearch`, `test_searchbay`, `test_newsbay`, `test_remixpad`, `test_remixaudio`, `test_albums`, `test_fiku`, `test_ocarina`, `test_pass_browser`, `test_quiz`, `test_sigma2`, `test_keyreg`.
- Private, never copied: `desktop/sonnet/local/` (your thumbnail picture), `local/` (names and the commitment secret).

## Proposed way, once the repository is known
1. Copy, do not move: ChartUI keeps its copy until you say it may be removed (a deletion on a public repository is outward-facing and cannot be taken back by me).
2. Put everything on a **new branch** of the target repository (not its default branch), with the same layout (`desktop/sonnet/`, `ppc_sdk/`, the needed `cure_oracle/qpu_lego/` files, the tests), a short README, a `.gitignore` that keeps `desktop/sonnet/local/` and `local/` out, and the test runner configuration.
3. Run the copied tests there and report the result. No pull request unless you ask.
4. Decide afterwards whether ChartUI should drop its copy and depend on the new repository.

## What was done
You chose `ple-harness`. It was an empty Next.js starter (its package is named `yt-from-moneycrash`), so the browser went into a subfolder `sonnet-browser/` and the starter was left alone. Copied: `desktop/sonnet/`, `ppc_sdk/`, a small subset of `cure_oracle/` and `kaggle/lego_circuit/` (the Python twins), 13 test files and four design notes. Not copied: the Pop Pass server test (needs `pinkpop/`), the private folders, the UpDoll folder and the container-rack note. The copy has its own README, `.gitignore`, `pytest.ini` and `requirements-test.txt`.

## Still open
Whether ChartUI should drop its copy and depend on the new repository (not done; a deletion on a public repository is yours to decide), whether to open a pull request into the default branch, and whether the Pop Pass server test should move too.

## Update (2026-12-21, later): roles decided
- `YTfromXXX/ple-harness` is the **canonical** home of the Sonnet browser and the **virtual front end**; ChartUI is the **virtual back end**. ChartUI keeps its older copy of `desktop/sonnet/`, marked as frozen; new changes go to ple-harness (branch `claude/sonnet-browser-1797837732`, not yet merged into its `main`).
- Secured first, before the container rack (only what is needed): in ple-harness `sonnet-browser/contract/` (snapshot of the two Pop Pass routes, a GraphQL skeleton for a later Apollo layer, the field-to-route table) and the Pop Pass end-to-end test with the browser, rewritten to start this back end as a separate process (`CHARTUI_PATH`). Both pass against this checkout; without `CHARTUI_PATH` they skip. The Pop Pass server's own tests stay here. A real Apollo server is not built.
- Rack: one container holds one AI model slot (Lenia Fairy `quoAI` or Luna `sigAI`) with one botanical CRN file and 2 to 8 APIs; manifest checks in `rack/`.
