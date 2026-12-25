# frontend_next_spec: client layer for the BOOK rack (spec, not a running app)

- `src/generated/*` are produced by `python tools/gen_ts_types.py` from `schema/apollo_book_rack.graphql` and `python_vm_api/sample_queries.graphql`; a Python test regenerates them and fails on drift.
- `src/hooks.ts`: Apollo Client hooks for the six sample operations. `src/client.ts`: HTTP + WebSocket links; endpoints come from public env vars (`NEXT_PUBLIC_GRAPHQL_URL`, `NEXT_PUBLIC_LOCAL_GRAPHQL_URL`, ...). No key is read here.
- `src/components/*`: Bootstrap 5 two-pane viewer, `Sig2Badge` (anything short of two valid signers reads `PROVISIONAL / DEMO`), `KeyPairSlot` (`Key_A × Key_B`, ids from the schema, `—` when empty), `RingGauge` (value and label from the server; `DEMO` without consent), `ModeToggle` (luna-6 offline mode, shows the footer).
- Typecheck: `npm ci && npx tsc --noEmit -p .` (passes against the real Apollo Client types).
- Not built: the Apollo gateway/router, the local luna-6 endpoint that `NEXT_PUBLIC_LOCAL_GRAPHQL_URL` points to, the gaze tracker (the opt-in sends consent only; no gaze values are invented), any artwork. Importing this layer into the root Next.js app also needs `@apollo/client`, `graphql`, `graphql-ws` and `bootstrap` added to the root `package.json`.
- The root `tsconfig.json` excludes this folder so the existing `npm run typecheck` is unaffected.
