# Who does what: roles, equipment and the Sig2 front-end "interior" (2026-12-25)

Status: roles and rules are decided here; the equipment list says what exists today and what is only design.

## 1. Roles (and how a commit names them)
| Role label | Does | Never does |
|---|---|---|
| `architect` | implementation, tests, GraphQL and Unity bridge, CI | sign; hold or ask for keys |
| `orchestrator` | owns the `mentesearch-main/1` contract and the visual/audio parameters | hold keys; fill a placeholder with invented text |
| `chair` | search router and quota watcher (`copilot_chair.py`, `.github/copilot-instructions.md`) | sign; call a paid model without an injected key |
| `luna-6` | fully offline answers and its local hash-chained memory | any network call; any key |
| human holders | make their own Ed25519 keys and sign | share a private key |

**Commit rule (kept from the repository's CLAUDE.md): no AI model identifiers in commit messages or PR bodies.** The role labels above are therefore written without model names, and a trailer such as `Role: architect` is the most a commit may carry. Which model played a role stays in these documents, not in git history.

## 2. Public repositories: keys and identities
- `YTfromXXX/ChartUI` and `SUPERGENESIS-xlv/Sig2` are intended to be public. Everything committed is world-readable forever.
- No Gmail address, API key, token or private signing key is ever committed, put in a `--label`, in a log, or in chat. A signature label is stored **in the public bundle**; use a pseudonym (`userA_free_tier`), never an email address.
- An email address and a provider's free-tier API key identify a person to a provider; they are not signing keys and are never used as one. Free-tier keys come from the user's own provider account, live in Codespaces Secrets or in the page's memory only (`FreeTierKeyField`: no browser storage, no cookie, no log, no send), and reach the provider only from the user's own session.
- Signing uses a local Ed25519 key made by `tools/whitepaper_cli.py keygen`; only the public key and the `verify` output are shared. One person holding two keys must say so in the label (`ownerA_same_person`); the bundle then shows two keys, not two independent people.
- Continuous integration (`.github/workflows/ci.yml`) has a read-only token and uses no secrets.

## 3. Equipment of the Sig2 front end (the "interior")
| Equipment | Function | State |
|---|---|---|
| Leviathan shell, 3 dorsal sockets | take Platonic-solid framework bubbles (tetrahedron 4 faces, cube 6, octahedron 8, dodecahedron 12, icosahedron 20; one per channel theme) | rules coded (`shell_architect.py`), no 3D scene |
| Five actions COMPILE / DEPLOY / MORPH / SYNC / EMERGE | a fixed order with refusals: DEPLOY needs a compiled shell and an enterable channel, SYNC needs the beat's BPM (90..140), EMERGE needs an AVAILABLE door | coded and tested |
| Channel dock, Ch.1..19 + slot 20 | channel = a beat of the film skeleton; `zapChannel` / `channelDock` return the door state and the channel's BOOK items | coded (GraphQL, TS hooks, `ChannelDock`), tested |
| Door hangers | AVAILABLE / NO_ENTRY / DO_NOT_DISTURB / ZZZ (rules in `channels.json`); channel 17 opens only when the white paper is DUAL_SIGNED; luna-6 mode shows only ZZZ or AVAILABLE, but a closed gate stays closed | coded; icon ids only, no artwork |
| Two silhouettes A and B | independent, sourced answers (`mentesearch-main/1`) | coded |
| luna-6 engine + memory | offline answers; every exchange can be appended to `local_memory/luna6_history.jsonl` with a hash chain | coded; the chain detects edits, not a full rewrite (record `head_claim()` outside the file for that) |
| Chair | offline search first, quota fallback to luna-6, forces `PROVISIONAL / DEMO` | coded; cannot see Copilot's own plan limits |
| Sig2 badge and `Key_A × Key_B` slot | signature state and the two public key ids | coded |
| Free-tier key field | memory-only entry of the user's own key | coded; no provider is called by this layer |
| Ring, braces, BMI presentation | opt-in only; DEMO otherwise | coded; no gaze tracker, HRV ignored |
| Unity WebGL scene | positions, colours, shell and dock data in JSON | JSON only; no Unity project |
| 3D AI "game channels" with a model per channel | not built; needs a decision on which models, where they run, and who pays |

## 4. The next game loop (proposal)
1. Zap to a channel on the dock (the door tells you whether you may enter).
2. Connect a bubble to a socket (the solid matches the channel's theme).
3. COMPILE, DEPLOY to the channel, SYNC to the beat's BPM, EMERGE: the channel's BOOK items open.
4. Ask luna-6 or the silhouettes about what emerged; with `--remember` the exchange enters the hash-chained memory.
5. Signing a paper moves doors: one signature turns its channel DO_NOT_DISTURB, two open channel 17.
No score, ranking or win condition is defined or claimed.

## 5. Open decisions
Which models serve the 3D AI channels and where they run; whether channel assignments (theme, polyhedron, category) stay as proposed; artwork for door hangers (own or licensed).
