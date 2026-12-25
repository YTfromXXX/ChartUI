# cure_bridge projection, NonceStore and the letter rack subgraph (draft, 2026-12-27)

Source of the request: the cassette design pasted from the owner's notes (private matrices, colour letters S|R|B|P, `syncSigmaCoordinate`). The two SUPERGENESIS-xlv repositories cannot be read from this session, so nothing here was compared with them.

## cure_bridge (`python_vm_api/cure_bridge.py`)
- `resolve_matrix_projection(channelId, cell, colorMap)` -> `MatrixProjection` (schema: `matrixProjection` query). Returns the 8x6 grid of display tokens for the game that owns the cell (L = Luna / FAIRY_LIFE_GAME, G = Lenia Fairy / SPIRAL_FAIRY), the letter and hashed id of the cell, and the channel's offline door state. `isProvisional` is always true.
- Private matrices: `MATRIX_PATH_LUNA` / `MATRIX_PATH_LENIA`, confined to `CASSETTE_PRIVATE_DIR` (default `/opt/cassette/private`) or the committed demo directory. Raw labels and hex values in those files never leave; errors carry fixed phrases without paths. The committed demo matrices (`datasets/teaching_corpus/cassette_demo/`) are fake and for tests only.
- Not implemented: `syncSigmaCoordinate` (the mutation in the pasted notes). It needs the signature format of the SUPERGENESIS side, which I cannot see.

## NonceStore (`python_vm_api/nonce_store.py`)
`NonceStoreProtocol` (one method) with `SqliteNonceStore` (standard; file in the git-ignored `chartui_local/`, mode 0600, atomic across threads and processes, expired rows purged), `InMemoryNonceStore`, and `RedisNonceStore` (takes a redis-py-style client; no Redis package imported). `accept_request` checks the time skew before recording; `accept_receipt` uses the receipt's `head` as the nonce. Tested: one winner among 16 threads and among 6 processes; TTL expiry; persistence across instances.

## letter rack subgraph (`schema/letter_rack.graphql`, `python_vm_api/letter_rack.py`)
`letterBenchmark(query, colorLetter)` / `letterBenchmarkAll(query)` run luna-6 (OFFLINE) and candy (AUTO) concurrently and report mode, text length, wall-clock milliseconds and whether the answer is source-backed (with the sha256 of the answer text). No score and no winner exist in the schema (tested); every result is `isProvisional` with a 仮 note. A provider's `PLAN:` lines become an unexecuted `simulationPlan` of allow-listed verbs only; the module imports no OS, process or network library. The colour letter labels the partition; it does not change the query. Not composed into the main schema: a gateway would do that.
