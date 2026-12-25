# Gemini-Candy API: spec for the optional key-backed mode, and what goes to whom (draft, 2026-12-26)

"Gemini-Candy" is a label only (no affiliation with any provider is claimed). This spec covers only how an optional provider key joins the stack; luna-6 stays the default and needs no key.

## 1. Rules
1. The key lives in Google Cloud Secret Manager, Codespaces Secrets, or one shell session. Never in the repo, an image layer, a log, a label, chat, or the browser's storage (`FreeTierKeyField` keeps it in page memory only).
2. A provider key is never a signing key. Papers are signed only by two local Ed25519 keys (`docs/plans/2026-12-25_signing_guide_users_and_owner.md`).
3. Any answer that came from a provider is labelled `[mode: provider / not verified / PROVISIONAL]`; it never changes a signature status or a door state.
4. Quota or key missing -> the chair falls back to luna-6 (offline) and says so. Spend is capped by a budget alert set by the owner first (alerts do not stop spending; set a quota too).
5. Calls leave only from the owner's own session (Codespace or Cloud Run), never from the browser with a stored key.

## 2. Interface (design; not implemented here)
- GraphQL: `candy(query: String!, mode: CandyMode = AUTO): Luna6Answer!` with `enum CandyMode {AUTO OFFLINE PROVIDER}`; AUTO = PROVIDER only if `GEMINI_FLASH_API_KEY` is set in the server environment, else OFFLINE.
- The resolver reads the key from the environment at call time, sends only the query text, and never echoes the key or request headers.
- Tests to write with it: no key -> OFFLINE answer; key set + mocked transport -> labelled provider answer; the key string never appears in any response, log or exception.

## 3. Budget sketch (your table; amounts are yours to confirm in the console)
Order of work: budget alert + quota first; Secret Manager (cheap); Cloud Storage; BigQuery/DuckDB queries (DuckDB is enough at this data size); Cloud Run last (it exposes an endpoint: add auth, keep the loopback-only server for local use). Free-tier limits change; check the current pricing pages before relying on any "free" figure.

## 4. Distribution (done by you; no tool here can reach those repositories)
| To | What | How |
|---|---|---|
| SUPERGENESIS-xlv/COMMUNICATE | `transfer.tgz` contents incl. this spec and `FOLD/src/*` | clone ChartUI (public), `bash tools/make_transfer.sh`, extract, `bash FOLD/src/am.sh` |
| Sig2 (front-end customers) | front-end layer `frontend_next_spec/`, signing guide | same archive; no keys |
| Gemini-Candy side | this spec + the white paper draft (`docs/papers/`) | copy files only; the paper stays PROVISIONAL until two signatures |
