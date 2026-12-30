# Assistants, nurse roles and the emergency command layer: design (draft, 2026-12-30)

Status: design plus the two pieces that are built and tested (`command_layer.py`, `purr_fairy.py`; the nurse roster in `departments.example.json`). Nothing was run against any third-party service. Reference images you shared were not copied; nothing from them is in this repository.

## 0. Side-menu fairy colour
The side-menu fairy uses **gemBlue** (`#2E6BE6`, light `#8FB4FF`, dark `#173F94`: the same values as `Gems.gemBlue()` in the Sonnet browser). In this repository's code there was **no side-menu fairy using gemRed to change**: the Sonnet browser colours only its Luna/Lenia sides (gemPurple / gemGreen) and the six-gem ring. So gemBlue is set as the default `gem` of every nurse character and is the colour of the purr-fairy screens; if a gemRed side-menu fairy exists in another front end, its colour is the only thing to change there.

## 1. Mail assistant (department `cloud-vultr-server-ops`): weather monitor and travel talk
Wish: a realistic 3D weather gadget showing a weather-map monitor, able to talk about Tripadvisor-style travel content, using photos and an image-generation API, drawn with the Unity engine.
- **Data**: a `WeatherProvider` adapter (forecast + map tiles) and a `TravelProvider` adapter. Only an offline DEMO provider exists in design. I did not access meteum.ai or Tripadvisor: do not scrape either. Use each service's official, keyed API under its own terms (attribution and display rules; Tripadvisor's content API has its own), keep keys on the server, show the provider's name on screen, and label any value that is not live as DEMO.
- **Conversation**: luna-6 (offline) cannot talk about live weather or reviews. With the optional candy route (owner's key, luna-6 fallback) an answer is labelled `[mode: provider / not verified / PROVISIONAL]` and never states a forecast as fact without the provider's value next to it.
- **Photos and the image API**: user photos stay on the device unless the person chooses to send one; no photos of other people without their consent; generated or edited images are marked as AI-made; the image API's key lives only on the server.
- **Unity "MetaHuman"**: MetaHuman is Epic's character system for Unreal Engine. Whether MetaHuman characters may be used in Unity depends on Epic's current licence: check it before planning. The fallback is our own character on Unity's humanoid rig (the 19-bone / 3-skin-pass spec in `luna_rig_spec.json`). "Focus on the zIndex glow" is read as a render order: map plane (back), chart plane (middle, depth-of-field focus), glow and fairy plane (front, bloom). It is a car-screen concern too: anything animated or detailed is parked-only (see `docs/mobile/automotive_design.md` in ChartUI).
- Not built: all of the above (no Unity project, no providers).

## 2. Game assistant (department `cloud-apollo-graph-server`): the fairy beside the game
Wish: a 3D AI fairy on the right of the screen reacting to notifications and to an online-game video while "autopiloting", using pop-up-ad and browser computer-vision ideas.
- **What this design does**: a **passive companion**. With the person's explicit, per-session permission (the browser's own screen-share prompt), frames are analysed on the device (never uploaded, never stored) to notice that a banner or an event appeared; the fairy reacts. It shows the *plan* for the game the owner is running (FairySpiral / FairyLifeGame, whose plans are `executed: false` data) and waits for the person.
- **What it does not do**: it does not click, type or play for the person in third-party online games, and it does not interact with advertisements (pop-ups, iframes). Automating third-party games usually breaks their rules and can get accounts banned; automated ad interaction is ad fraud. Autopilot exists only for our own game and only through approved plans (Plan Approver in ple-harness).
- **Privacy**: a screen can show other people's messages; the capture is local, blurred by default outside the game window, and off until the person turns it on.
- Not built.

## 3. Nurse characters per department and the command layer
Each department has three nurse characters (pseudonyms; none is a real person), each with a **role** and a fixed highest **level**:
| Level | Meaning | Who may hold it |
|---|---|---|
| L0 | notify (tell a human something happened) | watcher, scribe, greeter nurses |
| L1 | propose (a plan, `executed: false`) | dispatcher nurse |
| L2 | approve (one trusted human signature) | humans only |
| L3 | break-glass (two distinct trusted human signatures) | humans only |
`cloud-vultr-server-ops`: ao (watcher), mio (dispatcher), sei (scribe). `cloud-apollo-graph-server`: gin (watcher), rin (dispatcher), tae (scribe). A nurse record always has `canExecute: false`; the registry refuses a nurse above L1.

**Letting commands pass between mail addresses "in an emergency" (your request) is built as a review layer, not as execution.** `command_layer.evaluate` accepts an envelope only at L2/L3, checks the department's verb allow-list (vultr: `status snapshot restart-proxy rotate-log`; apollo: `status reload-schema clear-cache`), plain-word arguments, a 300 s / 30 s time window, **trusted Ed25519 public keys** (an e-mail address is never an identity), the right number of distinct signatures, and a one-time nonce (consumed last). The result is `REVIEW` or `REJECT` with `executed: false` always. A human then runs an approved command themselves. **E-mail only tells a human that a command is waiting; it never carries or triggers one**, because a sender address can be forged. Tested: 25 cases (signature counting, untrusted keys, replay, bad verbs/arguments/reasons, TTL, no OS or network modules).

## 4. Purr fairy (phone, portrait)
`purr_fairy.py` and `purr_fairy_examples/` (five SVG screens, 390x844 with safe-area margins; a test checks every box and text width against the screen). Read "情欲" as 欲求 (what the cat seems to want), not anything sexual. Five states: くつろぎ, ごはんの催促, かまって, 遊びたい, いつもと違う？; each has a pose, an expression, a gesture and one short in-character line (two bubble rows at most). The audio part is a crude, **provisional** demo (steady 25-50 Hz purr vs an added 220-520 Hz cry-like component, both reported in the literature but to be verified); audio alone gives at most "calm / asking / unclear", so the other states come from the person's tap (before meal, after play, seems off). "いつもと違う？" is never raised by the app by itself and always points to a vet; nothing diagnoses. Only one base fairy silhouette is drawn (poses are described, not yet drawn); all processing stays on the phone.

## 5. MR viewpoint device and a Kaggle rehearsal (proposal)
- **MR device**: a read-only display for the door-dock picture (`dock_demo.svg`), the department status lights and the fairy overlays; no input leaves it. Capability ladder as elsewhere: MR scene -> 2D picture -> text list.
- **Kaggle rehearsal**: before any submission, run the benchmark kit's `validate` and `check` on the owner's machine/VM, run three tasks, and record wall time and disk in `ple-harness/docs/vm-tuning.md`; the MR or phone screen only shows those numbers (read-only). Submissions go through the official Kaggle CLI with the owner's own token; one account per person; no CAPTCHA or sign-in automation.
