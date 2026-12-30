# Department cloud-apollo-graph-server: the Apollo / GraphQL server (draft, 2026-12-30)

Address: `cloud-apollo-graph-server@<your domain>`. Persona engine: luna-6 by default. Charge: Apollo server, schema merge, gateway limits.

## Where things stand (facts from this repository)
- The merged schema (`schema/apollo_book_rack.graphql` + `schema/letter_rack.graphql`, rules in `python_vm_api/schema_merge.py`) runs **in Python (graphql-core)** and is served by the loopback-only local endpoint. **No Apollo Server (Node) exists yet.**
- The front-end layer (`frontend_next_spec`, Apollo Client hooks) is typed from the base schema only; it has no types for the letter-rack queries yet.

## Plan for an Apollo Server gateway (not built)
1. Apollo Server (Node) in front of the Python endpoint, or in place of it; the Python resolvers stay the source of truth for door states, signature statuses and luna-6.
2. **Production limits**: introspection off, query depth and cost limits, request size cap, persisted queries or an operation allow-list (the nine sample operations are a ready list), no stack traces in errors, CORS allow-list of your own origins only.
3. **Keys**: the gateway never holds a provider key in the browser path; `GEMINI_FLASH_API_KEY` stays server-side and optional (candy falls back to luna-6).
4. **Mutations**: none today. `submitHandshake` stays a design (`ple-harness/docs/handshake-mutation.md`): consuming a nonce is not repeatable.
5. **Schema ownership**: the base schema is canonical; subgraphs add `Letter*` names only; the generator for the TypeScript types must read the merged schema before the letter-rack hooks exist.
