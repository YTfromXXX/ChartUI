# am: game-engine state 101, Git practice and key storage (draft, 2026-12-26)

Scope note: `FOLD/src/am.txt` of `SUPERGENESIS-xlv/COMMUNICATE` is not readable from this session. The two quoted definitions below (`FIKU[] or "your e-controll on DEVEROPMENT"` and state code `101`) are taken as you wrote them; correct this file when you compare it with the real `am.txt`.

## 1. Files
| File | What it is |
|---|---|
| `FOLD/src/am.sh` | validates `FIKU`, the two local ports and the key's presence, runs `.devcontainer/setup.sh`, prints only the last 8 lines; the full log stays in `chartui_local/am_setup.log` (git-ignored). `--check-only` runs the validation alone. No network call, nothing is sent anywhere. |
| `FOLD/src/am.dockerfile` | Python 3.12 + Node 22 + sqlite3 + `requirements-ci.txt`, non-root user, no key in any layer. Written and statically checked; **not built here (no Docker daemon in this session)**. |
| `docs/plans/2026-12-26_gcp_and_unity_bridge.md` | SQL examples (tested with DuckDB) and the Cloud Storage / Unity WebGL settings. |

## 2. State code 101
| Item | Meaning here |
|---|---|
| `FIKU[]` | the list of cells in use, passed as the environment variable `FIKU="L_3_2,G_6_4,..."` (a shell cannot export an array, so it is comma-separated). Cells are `L_x_y` or `G_x_y` on the 8x6 grid (x 0..7, y 0..5), unique, and always contain the two fixed anchors L_3_2 (Luna) and G_6_4 (Lenia Fairy). Default: just the two anchors. |
| 8x6 cells, 19 beats | the grid of `gridnode/1` and the 19 beats (= the 19 channels of the dock). |
| "your e-controll on DEVEROPMENT" | local control by the developer: the endpoint is started by you, on the loopback; keys are made and held by you; nothing is controlled remotely and `am.sh` uploads nothing. |
| 101 | printed by `am.sh` as `[am] state=101 ...` when `FIKU`, the ports and the environment passed validation. Any failure exits with a non-zero code (3 FIKU, 4 port value, 5 port busy) and no state line. |

## 3. Git practice
- Branch work as before: `YTfromXXX/ChartUI` on `claude/ok-ky6ikk`; no force-push, no history rewriting.
- Commit messages carry no AI model names, no email addresses and no keys (a role trailer such as `Role: architect` is fine).
- Moving files between the two accounts: `bash tools/make_transfer.sh transfer.tgz` (tracked files only). Do not copy tokens or key files between accounts; to let one account push to the other's repository, invite it as a collaborator or use a fork and a pull request.
- Ignored by git: `keys/`, `*.sigkey`, `local_memory/`, `chartui_local/`, `local/`, `node_modules/`.

## 4. Where each secret lives (kept apart)
| Secret | Lives in | Never in |
|---|---|---|
| API key (for example `GEMINI_FLASH_API_KEY`) | Google Cloud Secret Manager, or GitHub Codespaces Secrets, or your own shell session | the repository, `.git` history, a Docker layer, a label, a log, chat |
| Ed25519 private signing key (`Key_A`, `Key_B`) | `keys/` (mode 0600), on the holder's machine | anywhere else; never copied between accounts |
| public keys and `verify` output | the repository and, as ledger leaves, a Merkle ledger in the style of `YTfromXXX/meshMeta` | - |
An API key is not a signing key and the two are never interchanged.

Secret Manager, run by you (the project id comes from your shell, not from the repository; the value is read with a hidden prompt, so it is not in your shell history):
```bash
export GCP_PROJECT="<your project id>"
read -rs -p "key: " K; echo; printf '%s' "$K" | gcloud secrets create gemini-flash-api-key --data-file=- --project="$GCP_PROJECT"; unset K
```
Use it at run time without writing it to a file:
```bash
GEMINI_FLASH_API_KEY="$(gcloud secrets versions access latest --secret=gemini-flash-api-key --project="$GCP_PROJECT")" bash FOLD/src/am.sh
```
(These two commands could not be run here: no Google Cloud credentials in this session.)

Ledger leaf for a verification (format to be confirmed against meshMeta's schema before use): the canonical JSON `{"type":"verify","key_ids":[...],"status":"dual_signed","digest":"<paper digest>"}`, hashed with SHA-256 as meshMeta does for its leaves. The ledger holds public information only.

## 5. Without a key
`GEMINI_FLASH_API_KEY` is optional. Without it everything runs: luna-6 answers offline and deterministically, the chair falls back to it, and `am.sh` says so.
