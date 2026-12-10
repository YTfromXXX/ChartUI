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
