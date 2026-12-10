# Knot punch cards, hand tracking and the BTCUSD crossing — first confirmation (draft)

Status: ideas confirmed from the images, one small tested piece (`kaggle/lego_circuit/quipu.py`), the rest is design. No hand-tracking code exists yet.

## 1. What the four images show (idea sources only; nothing is copied)

1. **Knot-rope figure (Japanese, five panels).** (1) two loops tied side by side on a main cord; (2) overhand knots with growing numbers of turns, labelled 1 to 9, with a note that 1 also has a "two-pass" form (the figure-eight idea);
   (3) pendant cords hitched to a main cord; (4) pendant cords with clusters of knots drawn as pink dots (counts per cord); (5) shorter **auxiliary cords** on a main cord.
2. **Knot-writing sheet (from the captions, sources named on the sheet).** Figure 1: the quipu way of writing 1 to 9 (figure-eight for 1, long knots with 2 to 9 turns).
   Figure 2: Okinawan straw counting: (a) grain amounts, each unit (俵, 斗, 升, 合, 勺, 才) a different cord with its own count; (b) a head-count at a meeting, cords named in **iroha order** (イ ロ ハ ニ ホ ヘ ト), a loop marking a road.
   Figure 3: a pawnshop's straw record (counts 1 to 3, the month, a bundle tied up with the same knots).
3. **Knot sequence.** 1 as a figure-eight that tightens into a short knot, then 2 to 9 as long knots with more and more turns; on the right a marker labelled "100/10" that I cannot read with certainty (a place marker?).
4. **Hand alphabet chart.** Line drawings of one-hand letters A to Z and the numbers 1 to 10 (a stock image, so the drawings are not to be reused).

## 2. What these give us

- **Number arrays:** the quipu rule is a positional decimal system. Units place: figure-eight = 1, one long knot with n turns = n (2-9). Tens and above: a cluster of n single knots. Zero is no knot. Implemented and tested in `quipu.py` (round trip for 0-2999 and large values; invalid knots rejected).
- **Alphabet writing:** the iroha cord names are the idea we reuse: a **card** is a set of cords named by letters (A, B, C...), each cord holding one number (`quipu.card`). Letters name *where*, knots say *how much*.
- **Hand input:** the chart suggests 36 symbols: 26 letters plus 1-10. Numbers and letters could name the cord and its knots, so one hand can "write" a card.
  Two letters (J and Z) move; a still frame cannot tell them apart, so they need a motion rule. Whether a camera can read all 36 reliably is **unknown** until tested.

## 3. Proposed mapping to the NEO rack and BTCUSD (design, not built)

| Knot card | Rack / chart |
|---|---|
| Cord A to F | The six chambers (`neo.CHAMBERS`) |
| Number on a cord | The chamber's reading on the permanent Y axis, scaled to an integer (for example (value + 1) x 50, 0 to 100) |
| Main cord | The time axis (one tie-in per bar) |
| Crossing | The moment the close leaves the Bollinger bands (the existing lightning event), or the Z-plane crossing gate of `cure_oracle/punchcard.py` |
| "Cut the bow loop, re-tie each diffused rope" | At a crossing the old card is closed (read out and stored), the loop is drawn cut, and every cord is re-tied with the new bar's values; a new card starts |
| Punch card | The card is also punched into the existing 8-track x 16-step grid (`cure_oracle/punchcard.py`), one punch per knot |

Rules to keep: the card is a *display and logging* format. It does not decide trades, it uses the same permanent Y axis, and it is computed from past bars only.

## 4. Hand-tracking side (plan)

1. Input device: the repository already depends on `@react-three/xr`, which can expose hand joints on a headset or phone. Camera-only tracking would need a separate library; not chosen yet.
2. A recogniser maps joint positions to a symbol and a confidence; below a threshold it outputs nothing. A two-step "confirm" gesture avoids stray symbols.
3. Commands: letter = select cord, digit = tie a knot value on it, a held fist = close the card, a swipe = cut the loop. All to be tested with real users; accessibility alternatives (keyboard, touch) stay available.
4. Safety: no automatic orders from hand input. Hand tracking only edits the card.

## 5. Open questions for you

1. Which "punch card item for the car navigation" do you mean? The closest existing code is `cure_oracle/punchcard.py` (skewered octahedra, 8 x 16 grids) and `cure_oracle/punch_card_os_engine.py` (.hdna cards). `docs/plans/2026-12_sonnet_browser_carnav.md` has no punch-card item; point me to it if it is elsewhere.
2. What does "100/10" on the third image mean to you?
3. Should the card values be per chamber (six cords) or per indicator reading including shapes (more cords)?
4. Which device first: headset hand tracking, phone camera, or a mouse/keyboard stand-in?

## 6. Your answers (2026-12-10) and what changed

1. **The 2D figure** is panel (4) of the first image: **two bow-knot loops cut at the same time**. Its outline resembles a **bagpipe** (a bag, a chanter, drones). `holo.html` draws it that way: two loops on a main cord, a chanter, and cords below.
2. **Cords:** the 2D card is fixed at **at most six cords** (A to F), one per chamber. Enforced by `vdna.py` (a seventh cord is refused).
3. **"100/10"** is recorded as your definition: *an angled, asymmetric line splits and forms a spiral, and the mark is the way the flat (plane) device is switched at that stage.* Our reading: it is the switch between the **2D card** and the **3D spiral**. Not implemented as a switch yet; the card and the spiral are still separate pieces.
4. **Input devices:** a PC camera and a smartphone. Two hologram panels (a **camera side** and a **subject side**) show a predicted trajectory that keeps one beat; they are on screen in `holo.html`.

### "Punch card" as the name of the Sonnet-Score API's media extensions

What already exists: `.hdna` (music DNA card, `cure_oracle/hdna.py`: structure only, no audio samples, about 2 KB) and the score extensions `.cure`, `.imp`, `.hyb` (`sonnet_score_public_engine.py`).
Nothing covers video. Proposal: call this whole family **punch cards**, keep every existing extension as it is, and add **`.vdna`** for video and hologram scenes, built the same way as `.hdna`:

- it stores a *description* (six cords, the cut events, the rhythm points), never pixels, so a camera picture is **never stored** in a card;
- unknown chunks are refused, so nothing else can be hidden in it;
- prototype codec and tests: `kaggle/lego_circuit/vdna.py` (the page's card is 113 bytes). It is not wired into `cure_oracle` and changes no existing file or revision.

Other names considered: `.knot` (only the 2D card). `.vdna` is recommended because it mirrors `.hdna` and covers the video side too. **Your sentence ended with "when the optimal extension is added..."; please finish it.**

### 3D glass tube (idea, not built)

The 2D card data is drawn **inside a transparent glass tube tied in a knot**; matter inside collides and the collisions glow.
Plan: a tube along a knot curve (`TubeGeometry`), glass with transmission (drei's transmission material), the card's cords as streams of particles (a cord's knot count = how many), collisions where streams cross emit light, bloom from `@react-three/postprocessing` (already a dependency).
The bow-loop cut becomes the moment the tube opens and the streams re-form. To be tried in the Animal chart's demo mode after the 2D card is settled.

### What the prototype does and does not do

`holo.html` (built by `make_holo.py`): the knot card cut and re-tied on an 8-beat cycle at 90 BPM, a camera-side panel (live camera picture, local only; a placeholder otherwise), a subject-side panel with the past bars and a damped straight-line continuation, and a 16-step beat strip.
Tap or Space scores timing against the beat (lock = share of the last 8 taps within 80 ms). **No hand or face is recognised**; tapping stands in for input. The page has no code that sends, records or saves the camera picture (a test checks this), and Stop camera releases it.
The "prediction" is only a rhythm to follow, not a forecast.

## 7. Your answers (2026-12-10, second round)

- **Next step = glass-tube 3D streams fed by BTCUSD-style data.** First version: `kaggle/lego_circuit/tube.html` (built by `make_tube.py`): a glass tube tied as a trefoil, six streams (one per chamber), a lane drifts with the chamber's reading on the fixed -1..+1 axis, a flash where two lanes meet. It draws on a 2D canvas (no WebGL), is dragged to turn, and uses the seeded **toy** series. A live BTCUSD feed is not connected (the page has no network code on purpose); a feed would be a separate, explicit step. React Three Fiber version with real glass material is next.
- **Names.** `.knot` = your original 2D **crypto (暗号)** file for the Gemini-Candy-Flash-API. So `.knot` is the name for the 2D card file, and `.vdna` stays only for video/hologram scenes. The prototype codec `vdna.py` is not renamed. **Not done:** the encryption itself. I will not invent a cipher; I propose Ed25519 signing (already in `ppc_sdk/sigma2`) for authenticity, and a vetted AEAD (for example AES-256-GCM from `cryptography`) for confidentiality, with key handling to be agreed first.
- **Your proposal (player at a mirror, finger-tracing the candy mesh, assistants, scalping-indicator trajectory, sphere in weeks 1-2 then oracle-crystal prisms from week 3, "handling" and "diving" postures, timestamp icon at the rope knot)** is recorded as the design direction. Nothing in it is built yet beyond the pieces above; hand tracking, sound accents and the posture modes are separate future steps.

## 8. Third round: `.vdna` + `.meshmeta` in a React Three Fiber glass tube, signed and encrypted

From your two pasted images: the galaxy-cluster picture (lensing arcs, diffraction spikes) is a look reference for glow and bending light, and the translation screenshot states the task: *build the R3F glass version for `.vdna` and `.meshmeta` "DATA"; signed and encrypted through the Gemini-Candy-Flash-API, with a placeholder and `GEMINI_FLASH_API_KEY`.*

Built:
- `kaggle/lego_circuit/meshmeta.py`: the `.meshmeta` description (knot kind, radius, turns, at most 6 lanes, bloom, palette). Strict keys, at most 2048 bytes, canonical JSON, no pixels.
- `kaggle/lego_circuit/knotseal.py`: the `.knot` envelope. AES-256-GCM encryption plus an Ed25519 signature (the sigma2 key type); the signature is checked before decrypting; the header is the GCM associated data.
- `components/3d/GlassTubeKnot.tsx`: the R3F viewer (transmission glass, instanced streams, collision flashes, bloom), fed by `lib/glassTubeDemo.json` (toy data). Type-checks; **not yet looked at in a real GPU browser** (the headless one here draws 3D blank).
- `.env.example` with empty placeholders.

Decision to confirm: the **Gemini key is not the encryption key.** `.knot` encryption uses `KNOT_SEAL_SECRET`; `GEMINI_FLASH_API_KEY` is only checked for being set (`gemini_flash_status()`), and no call is made. Reason: a vendor key can be rotated or revoked, and that would lock you out of your own files. If you want Gemini to do something with a `.knot` (for example, comment on a scene), that is a separate, explicit step that sends only what you choose.

Next: decrypt and verify in the browser (WebCrypto), mount the viewer in the Animal chart demo, check on a real GPU browser, CSV/JSON loader for your own BTCUSD export.

## 9. Fourth round: browser open step, send gate, key handle and two steps

Your direction: add a Gemini API step at the browser decrypt/verify stage with an explicit choice of what is sent, and treat the Gemini key like an e-mail address or phone number: an account identifier with two-step authentication across several APIs (Sonnet-Score-API and others).

One design correction, to confirm: an API key is a **secret**, not an identifier. E-mail and phone are shown and sent; a key must never be. So the identifier is a **key handle** (`kh1-XXXX-XXXX-XXXX-XXXX`, a one-way derivation, safe to show and log), and the second step proves you hold the key by answering a short challenge, so the key is never sent. This is the same shape as e-mail/phone 2FA, without exposing the key.

Built:
- `knot_open.html` (`make_open.py`): paste or load a knot, then WebCrypto verifies the Ed25519 signature first, derives the key with HKDF and decrypts with AES-GCM. Tested in headless Chromium: demo opens; a wrong secret and a flipped byte are refused. Then a panel lets you tick exactly which fields may be sent (or a tier: none / summary / curves / scene), choose the bar range and a purpose, and shows the exact JSON and its SHA-256. "Send" is a disabled placeholder; the page has no network code.
- `sendgate.py`: the same manifest in Python, plus the two steps. Factor 1 = an approval ticket signed with the Ed25519 key, bound to the payload digest, the audience and the purpose, valid 60 seconds, once. Factor 2 = an HMAC answer to a challenge made from the API key, bound to the same audience and purpose. Audiences are a fixed list (`gemini-flash`, `sonnet-score-api`), so a proof for one API cannot be replayed to another. `release()` calls a sender you pass in; with none it refuses. Tests cover wrong key, wrong signer, other payload, other API, tampering, expiry, replay.
- The browser and Python compute the **same digest** for the same selection (pinned in a test), so a ticket made for what you saw is the one that is checked.

Format proposals for "what is sent" (you asked for several): (A) checklist of fields, built; (B) tiers, built; (C) a per-send ticket that names the digest, built; (D) not built yet: a dry-run mode that shows what Gemini would receive and an estimated size before approval, and a local log of digests only (never contents).

Limits: the key proof is symmetric, so the verifier must be your own process that holds the key (not a third-party server). No call to Gemini or Sonnet-Score-API is made anywhere. Not a security audit.

## 10. Fifth round: Sonnet-Score-API claims, distributed login value, slots, API catalog

From your spec: 8+ claim items; the default `"placeholder"` is replaced by a distributed arbitrary value (BIP-style) depending on maintenance state; the first signature's timestamp and that value together are a dynamic login; the cipher rides in the game loop next to the MENTE coefficient and CPUP characters; the operator sells "a few dollars" extension slots (indicator slots, benchmark-parameter extension); the API catalog / "API slot machine" is the next white-paper topic.

Built in `kaggle/lego_circuit/slots.py` (31 tests green):
- **12 claims** (`iss, aud, handle, iat0, exp, state, value, mente, cpup, indicator_slots, benchmark_slots, nonce`), exact set, validated. `iat0` is the first signature's timestamp.
- **Placeholder rule.** `value` starts as `"placeholder"`. In `maintenance` it stays; in `open`/`live` the operator replaces it with a commitment `v1:<hash prefix>` of a random 6-word phrase (BIP-39 word list) given to the player once. The claims never contain the phrase, so they are safe to log. The literal placeholder can never log in (tested). *Assumption: maintenance keeps the placeholder and open/live distribute; tell me if you meant the opposite.*
- **Dynamic login.** secret = phrase | `iat0` | key handle. Changing `iat0` changes the secret.
- **Game loop.** `rolling_code(secret, tick)`: an 8-digit code per 30-second tick, one use, one tick of clock skew. A captured code goes stale.
- **Slots.** `issue_slot` / `verify_slot`: operator-signed permissions (Ed25519), bound to the player's **key handle**, with expiry. Tamper, wrong operator, wrong handle and expiry are refused.
- **Catalog and route chooser.** `CATALOG` holds `local-engine`, `sonnet-score-api`, `gemini-flash`, and a disabled `market-data-feed` (a role slot, no vendor chosen). `plan_route(role, tier, slots_owned)` ranks usable entries: sends nothing first, then fewer keys, then lower cost; entries needing a slot you do not own are skipped.

Boundaries I set (please confirm):
1. **No key custody.** Sonnet-Score and the operating company should not store or relay a player's real Gemini key. The player keeps it; the company sells and verifies *slots* (permissions) against the key handle. A custodial vault of customer keys is a breach target and a terms-of-service risk with the key's vendor.
2. **No payment code.** Prices ("a few dollars") live outside this code. Payment, tax, refunds and consumer rules are for a payment provider and a lawyer.
3. **Slot machine = display only.** If slots are *sold*, a random draw deciding what a buyer gets can fall under loot-box / gambling rules in some countries. The route chooser here is deterministic; the "slot machine" can be the picture, not the pricing logic.
4. The operator's signing key and issued phrases need real storage (an HSM or a secrets manager). The operator must keep each issued phrase as a shared secret to verify rolling codes; that store is the crown jewel.

APIs beyond the two (roles, no vendors picked): `local-engine` (offline compute, always first), `market-data-feed` (price input, your own provider), `notify` (alerts), `storage` (backups of signed `.knot` files only), `score-verify` (third-party verification of σ2 scores). Only roles you approve go in `CATALOG`; each starts disabled.

## 11. Sixth round: dry run, digest log, game-loop policy, white-paper outline

You confirmed: the company never holds players' real keys; maintenance keeps the placeholder and open/live distributes; work on the paper while continuing the dry run and digest log, as API-device security work.

Built (33 tests green):
- `dryrun.py`: `preview()` shows exactly what would be sent, its size, an approximate token count (bytes / 4, a rough guide) and every reason it would be refused (API not enabled, data tier above that API's ceiling, missing slot, size cap). No ticket, no proof, no network.
- `digestlog.py`: hash-chained log of previews, sends and refusals. Digests, sizes and short reasons only, never contents. Editing, deleting, reordering or adding a key is caught. A cut-off end is only caught if the latest `head()` is kept somewhere else.
- `sendgate.Gate.release(..., log=)` writes `sent` / `refused` entries.
- `gameloop.py`: the operator-side manager. Maintenance refuses all logins; entering open from maintenance rotates every phrase; back to maintenance revokes; login needs the rolling code bound to first-signature time, key handle and **MENTE** (a client with another coefficient derives another code); single use; 5 failures lock a handle for 5 minutes; what a session may use comes from the claims.
- `docs/whitepaper/api_catalog_slots_outline.md`: outline with a built/tested/hypothesis label on every part, a threat model, and the "quantum" wording rule.

Two honest notes on your idea. (1) "More Gemini-Candy-Flash slots give more speed and mass in the space" is a *game design* hypothesis; it is not a security property, and it needs a fairness answer (what do free players get). (2) The cryptography here is classical (Ed25519, AES-GCM, HMAC). It should not be described as quantum-secure; "quantum decision" can stay as design language, labeled as metaphor.

## 12. Correction: `.meshmeta` is the repo's own format; my tube description is now `.tubespec`

While planning the next step I found that the repo already has a `.meshmeta` (`mesh_meta.py`: STL triangle pointers, emoji byte pointers, Ed25519 signature; `meshmeta_v2.py`: Keccak Merkle tree and signature array; TypeScript mirror `lib/meshMetaV2.ts`). That is almost certainly the "DATA" in your screenshot. The tube-drawing description I had called `.meshmeta` in sections 8-11 reused its name by mistake.

Fix (commit "Rename tube description to .tubespec"): my format is now **`.tubespec`** (`tubespec.py`, kind 3 in a `.knot`). A `.knot` envelope can now also carry the real **`.meshmeta`** (kind 2) as opaque bytes. Sections 8-11 above say "meshmeta" where `.tubespec` is meant. I did not touch `mesh_meta.py` or `meshmeta_v2.py`. Digests of the "scene" tier changed because a field name changed; the browser and Python agree on the new value.

## 13. Seventh round: free slots, two-API security, crypto choice, researcher commands, studio

Your answers: the second slot of each kind is paid; Gemini slots for gamers/benchmark users, Sonnet-Score for education and research; spend the effort on running two APIs in parallel securely; pick crypto that keeps scalping speed; put the glass-tube viewer into the Animal chart as a golden-ratio phone relay and a Yamato-ratio flip-book, in English; commands for researchers after install; "point === triangle", "point === car" style definitions.

Built (38 tests in `tests/backend/test_lego_parts.py`):
- `slots.py`: `FREE_SLOTS` (1 indicator, 1 benchmark), `paid_slots_needed`, `effective_slots`, `PROFILE`. No price and no payment in code; the profile is a stated intent, not a check of who someone is.
- `sendgate.py`: `Gate.check` (no side effects), `Gate.consume`, `Gate.tattoo`.
- `dual.py`: `release_pair`: both arms checked before either sends; separate challenge, ticket and payload per arm; parallel with timeout; independent failure (only the exception class name is returned); results accepted only with the arm's own tattoo; each outcome in the digest log.
- `bench_crypto.py` and the numbers in `docs/RESEARCHERS.md`: every step is well under a millisecond here, so the design keeps HMAC for per-tick work and Ed25519 for approvals only.
- `lib/chartuiGeometry.mjs` + `bin/chartui.mjs` (+ `"bin"` in `package.json`): `mesh`, `equal`, `slots`, `verify-log`. Tests (needs node) check: STL is watertight (every edge shared by two triangles, Euler characteristic 0), the repo's `mesh_meta` reads it and builds a `.meshmeta`, equality exit codes, slot policy equals the Python one, and the JS log audit agrees with the Python chain including non-ASCII text.
- `components/3d/GlassTubeStudio.tsx`, `flipbookLayout.ts`, a **Glass Tube** button on the Animal chart. Type-checked; layout maths checked; **not yet seen rendering on a GPU browser**.
- `docs/RESEARCHERS.md` (English).

Bugs found and fixed on the way: `torus_knot` used p = q = 3, which is three overlapping loops, not a knot (now q is chosen coprime to p; same fix in the viewer); the figure-eight tube at the default radius passes through itself slightly (`chartui mesh` now reports this, so use radius at most 0.35).

Open interpretation, please confirm: you wrote "from `qpu.py`: after `gameloop.py` has two arms with a tattoo". There is no `qpu.py`; the closest is `cure_oracle/qpu_router.py`, which keeps a Keccak-256 audit chain. I read "two arms" as the two parallel APIs and "tattoo" as a per-arm mark, built as `Gate.tattoo` (a keyed hash over API, payload digest and tick, checked on each reply). Linking our digest log to the Keccak chain in `qpu_router.py` is not done.

## 14. Eighth round: QPU layouts and tasks

Moved to its own file: `docs/plans/2026-12_qpu_lego_tasks.md` (layouts v1 136 / v2 256 / flowering +6 / sonnet exercise 420 as LEGO cells, the algorithm paths, the task list with the GPU render check, the guessing simulation and the Keccak anchor, crypto ideas and honest marketing wording). Code: `cure_oracle/qpu_lego/`, tests: `tests/backend/test_qpu_lego.py`. The tattoo is now optional per API (`dual.py`).
