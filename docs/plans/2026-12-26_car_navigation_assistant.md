# Car-navigation assistant core: driving-safety state machine and 20 Hz replay receipt (draft, 2026-12-26)

Code: `mobile/nav_core/nav_core.py` (Python reference; Go/Swift ports can follow the same vector approach). Tests: `tests/backend/test_nav_core.py`.

## What this is, and is not
- It is an **offline, simulated** core. Input is a 20 Hz JSON stream (`source: simulated_20hz_json`). There is no GPS, no CAN bus, and no CarPlay / Android Automotive certification; every receipt carries `real_gps:false`, `real_can_bus:false`, `carplay_certified:false` and the verifier rejects a receipt that claims otherwise. Platform approval stays on hold as before (`docs/mobile/automotive_design.md`).
- A receipt is **UNSIGNED / SIMULATED**. It shows that its frames are consistent (hash chain, lock rules), not that a drive took place, and it never reads DUAL_SIGNED.
- The replay contract `nav-replay/1` (20 Hz = 50 ms grid, at most 15 s = 300 frames, integer fields only, canonical JSON, sha256 chain starting at 64 zeros) is **my reading** of the Sig2 20 Hz / 15 s contract. This session cannot read the `sg2` branch: compare field names and rules with it before joining the two; where they differ, the Sig2 contract wins and this module changes.

## Frame (names are `schema/apollo_book_rack.graphql`: NavFrame, NavEntry, NavReceipt)
`{tMs, xMm, yMm, speedMmps, state, channelId, cell, color}`; `state` is `PARKED | DRIVING`, `channelId` 1..19, `cell` matches `^[GL]_[0-7]_[0-5]$` (Luna L_3_2 and Lenia Fairy G_6_4 never move), `color` is S|R|B|P. All numbers are integers. Coordinates are local simulation millimetres, not latitude/longitude. A logged entry adds `seq, doorState, isProvisional, cue, prev, hash`; the receipt header carries `realGps, realCanBus, carplayCertified` (all false), `signatureStatus` (UNSIGNED) and `isProvisional` (true).
Mapping from the first version: t_ms->tMs, x_mm->xMm, y_mm->yMm, speed_mmps->speedMmps, lock->doorState, real_gps->realGps, real_can_bus->realCanBus, carplay_certified->carplayCertified, rate_hz->rateHz, duration_ms->durationMs, signature_status->signatureStatus ("UNSIGNED / SIMULATED" became "UNSIGNED"), replay_contract->replayContract. A test compares the code's key sets with the schema types, so they cannot drift. The time and geometry fields are still my own: the Sig2 `sg2` schema has not been seen.

## Safety state machine
| Rule | Value |
|---|---|
| Lock when | any frame with speed > 0, or state DRIVING (a stop at a light is still DRIVING) |
| Unlock when | 20 consecutive stopped, non-DRIVING frames (1 s): lock fast, unlock slow |
| While locked, allowed | `voice_cue` (<= 40 characters, from the cue sheet's `beat` rows) and `beat` notices only |
| While locked, refused | long text, wardrobe / dress-up screens, video, free text, provider answers (`doorState` reads DO_NOT_DISTURB) |

## Receipt (`.receipt`)
Canonical JSON: format `nav-receipt/1`, counts, `head`, and one entry per frame `{seq, frame fields, lock, cue, prev, hash}`. Issued only after the vehicle has stood still for 1 s. `verify_receipt` recomputes the chain, replays the lock rules, checks the claims and the head.

## Not done
No Go/Swift port yet; no real sensor adapters; no audio output (cues are text for a platform text-to-speech); no connection to channel doors or luna-6 answers yet (voice cues come only from the cue sheet).
