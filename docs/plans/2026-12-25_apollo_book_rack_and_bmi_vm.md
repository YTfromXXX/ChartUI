# Apollo BOOK rack, Python VM bridge and BMI presentation mapping (design + skeleton, 2026-12-25)

Status: schema, Python bridge and data file are implemented and tested. **No Apollo server, Unity build or Next.js page is built or run.** Everything tuned is provisional (仮).

## 1. Files
| File | What it is |
|---|---|
| `schema/apollo_book_rack.graphql` | SDL for the BOOK rack subgraph: `BookRackItem`, `FikuBeatFrame`, `BmiTelemetryInput`, `Query.bookRack/fikuBeat/bmiPresentation`, `Subscription.streamFikuBeat` |
| `python_vm_api/vm_bridge.py` | resolver-side functions and a whitelist runner with input/output SHA-256 |
| `datasets/teaching_corpus/fiku_7beats_coords.json` | seven beats, 20 seats each, timeline and title cues, generated from `title_call_plan.py` (a test fails if it drifts) |
| `tests/backend/test_vm_bridge.py` | 11 tests (the schema parse test needs `graphql-core`, listed in `requirements-dev.txt`) |

## 2. What the rack holds today
- `WHITEPAPER`: the white paper draft bundle, status **UNSIGNED** (0 valid signatures; same rule as the CLI: 1 signer = PROVISIONAL, 2+ distinct = DUAL_SIGNED).
- `DRAMA_FILM`: 9 scenes (4 banquet, 5 second play) with relative bubble mass, silhouette shares and `(title) : (persona count)`, plus the title-call item with its first-beat coordinates.
- `GOSPEL` and `APOCALYPSE`: **empty**. No such corpus is stored yet; the rack returns an empty list rather than inventing items.

## 2b. Added 2026-12-25: package assets and an executable check
- `BookRackItem.assets`, `FikuBeatFrame.unitySeats/kelvinA/kelvinB` and `Query.overlayRing` were added. The item `film:package` lists the three decks (12 + 12 + 8 = 32 slides), the standard Luna MIDI (35 notes, 3.5-cell rule) and its two options, the all-tracks MIDI, the Unity JSON and the coordinates JSON, each with its SHA-256 and size read from disk at query time.
- `python_vm_api/graphql_runtime.py` binds the SDL to the bridge with graphql-core and `python_vm_api/sample_queries.graphql` holds six sample operations for the `.next` front end. `tests/backend/test_book_rack_integration.py` runs them (queries, the opt-in refusal, and the beat subscription). This is still not an Apollo server.

## 3. Differences from the pasted prompt (and why)
1. `bubbleMass` is nullable. A paper has no bubbles; a 0.0 would be an invented measurement.
2. `SilhouetteRatio` holds shares of total mass (`a`, `b`, `unsidedShare`, sum 1). Researchers belong to neither silhouette, so an A:B pair alone would mislead.
3. The "sandboxed Python VM" is a **whitelist of deterministic functions**: no code from a request is executed, no path or URL from a request is read, no network. It re-runs each call once in the same process and reports whether the hashes match. It is not a security boundary and does not prove cross-machine reproducibility.
4. `bmiPresentation` takes `baseBpm` (default 90) because BPM is a per-beat ramp.
5. HRV is accepted and **ignored in v1**; no defensible mapping exists. Band powers move BPM by at most 8 BPM as plain numbers; the output never states or implies a mental or health state.

## 4. BMI rules (hard)
- Opt-in: `consent: true` is required; the default experience needs no biosignal at all.
- Raw values are never stored or returned (`storedRaw` is always false); processing is meant to stay on the viewer's device.
- Output is only three presentation settings: panel weight (from gaze dwell only, clamped 0.2..0.8), mass threshold (0.10..0.20 around the provisional 0.15), BPM (clamped 90..140).
- No diagnosis, no emotion or "arousal" labels, no use for anything but pacing and the observer log.
- Photosensitivity: the half-beat stagger at 140 BPM is 4.7 events per second. The front end must use fades, not flashes (at most 3 flashes per second), and offer a reduce-motion switch.

## 5. Front-end arrangement (design only)
- **`.next` (母艦)**: tabs for the four BOOK categories, a two-pane viewer (panel view / script text), Apollo Client pointed at the gateway.
- **Bootstrap grid (12 columns)**: mass threshold slider (default 0.15 仮), silhouette share bar (A / B / unsided), signature badge (UNSIGNED / PROVISIONAL / DUAL_SIGNED), observer-failure log panel.
- **Unity WebGL**: receives `FikuBeatFrame` (cells, BPM, title cues) and maps cell (x,y) to a column position and mass to brightness. The anchors L_3_2 and G_6_4 never move. Build files (`Build.data/.wasm/.framework.js`) are not part of this repository.
- **Apollo**: Router + this subgraph (federation) is the intended shape; nothing is deployed. The sonnet-browser contract schema in ple-harness is a separate graph and is not merged here.

## 6. Still open
- Real panel layouts to replace the line-length stand-in; GOSPEL/APOCALYPSE corpora; the first two signatures (done on your machine); a decision on which front end calls this first.
