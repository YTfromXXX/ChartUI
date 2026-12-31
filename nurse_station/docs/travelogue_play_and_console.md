# Fairy travelogue play, nurse-station console and model classes (2026-12-31)

Built and tested: the play (`play/fairy_play.json`), the console GUI (`gui/`), the model classification (`llm_taxonomy.json` + `llm_taxonomy.py`), an umbrella motion and the aqua-garden scene in `unity/humanoid_spec.json`. Not built: any Unity scene, any image or segmentation service, the two entry decks, the real channel for the workshop.

## 1. Who speaks in the play, and why they are not the historical people
You suggested two historical figures, an illustrator of the anatomy book and an anatomist-surgeon, as fairies speaking lines. **I made invented fairies instead**, named after plants, who stand for the ideas: *Sorrel* (gemRed, the surgeon's way of thinking), *Calla* (gemBlue, the illustrator and critic's eye), *Moll* (an earth-digging sprite) and *Yarrow* (gemGreen, the travel guide who calls the title). Reason: the project's rule is that real people are never made to speak (only quoted), and words put in a real person's mouth, even a long-dead one, would read as history. The play says so in its own note, and the console's validator **refuses** any character or line containing a real name (Vesalius, Calcar, Hunter, Titian, Byrne, Burke, Brodie, Knox, Stevenson and their katakana forms).
The story (6 scenes, channel 14): an aqua garden at night; the digger offers "something nobody will look for, and the owner is never asked about"; the surgeon-fairy refuses material of unknown origin even when in a hurry; the illustrator-fairy says she draws what she sees and also records whose hand helped; the digger offers seeds that can be planted openly instead; a weather forecast scene (a winged gemBlue fairy under an umbrella, under water: "the display is a demo, not a real forecast"); then the workshop door and the hand-over to **channel 15** (a placeholder: no workshop channel exists yet). There is no method, no graphic detail and no real event in it (tests check the scene text).

## 2. Colours: only the side menu changes
The body of the travelogue and the garden stay **aqua** (`#E6FAFF` / `#CFF3FA`); the side-menu fairy is **gemRed** (`#D7263D`, light `#FF7A8A`, dark `#8F1224`); the pop-up/forecast fairy is **gemBlue**; the guide is **gemGreen**. The console switches the side menu between gemRed / gemBlue / gemGreen and a test proves the body colours do not move.

## 3. Header and title call `{~}`
Header: "知識旅行 — {~}" with the default "医者と批評家" (the doctor and the critic-journalist). The title call fills the single `{~}` slot with 1-40 plain characters (no `< > & " '`, no braces, no control characters) and is shown with `textContent`, never as markup. The travel-guide role is generic (a gemGreen guide); no brand or logo is used.

## 4. The console (`nurse_station/gui/`)
A static page, no build step, no network, no storage: side menu (the fairy in the chosen gem, the department list with their nurse characters, local parts only), the title box, the play stage (cursor with previous/next and a hand-over line at the end) with the umbrella fairy, and the table of model classes. Run it:
```bash
python nurse_station/gui/build_demo.py          # rebuilds demo_data.js from the JSON files
python -m http.server --bind 127.0.0.1 -d nurse_station/gui 8300     # open http://127.0.0.1:8300/ (module scripts do not load from file://)
node --test nurse_station/gui/test/model.test.js
```
Checked in a real browser (Chromium via Playwright): no console errors, no request outside the page's own origin, the gem switch changes only the side menu, the six scenes reach "channel 15", a hostile title (`<img onerror=...>`) is refused and injects nothing. The page carries a strict CSP (`default-src 'none'; script-src 'self'; style-src 'self'`).

### 4b. Inside the Next.js monitor (ple-harness)
The same console is also a React client component at `/monitor/nurse` in the ple-harness app (route group `(monitor)`, Bootstrap side). It uses pinned copies of `gui/console_model.js` and `gui/demo_data.js` (synced with `intake/sync_from_chartui.py`, not edited there), colours are set through the CSSOM (no inline style attributes), and a browser check found no console errors and no outside requests on that page. The ple-harness pages other than this one still try to reach the not-yet-running gateway on 127.0.0.1:4000.

## 5. Pop-up weather frame and the aqua-garden scene
The central screen is the iframe monitor (`monitor/monitor_bridge.js`: sandboxed, fixed message types) showing a weather-map frame with the DEMO label always visible. **I did not use meteum.ai or any other site's maps**: no scraping; a real forecast needs an official API under its own terms (see `docs/assistants_design.md`). The "photographer-real" Unity fairy is a target in the spec (`scenes.aqua_garden`: gemBlue winged forecaster, umbrella, underwater caustics, reduced-motion off-switch, new motion `umbrella_hold`); no scene, model or image service has been chosen or run.

## 6. Entry decks A and B (outline only; you are making the decks)
Deck A: visitors who bring a ChatGPT key. Deck B: visitors who bring a Gemini free-tier key. Both should say the same safe things: the key is typed into the page's memory field only (`FreeTierKeyField`), never stored, never sent to this project, gone on reload; answers from a provider are labelled `[mode: provider / not verified / PROVISIONAL]` and never change a signature or a door; without a key everything runs on luna-6; check the provider's own terms and limits yourself (I have not checked either provider's current key rules). Both decks map to class **E2** below.

## 7. Model classes for luna-6 (`llm_taxonomy.json`, tested)
Eight kinds, classified by access, modality, determinism, memory, key policy, what leaves the machine, and a tier (T0 nothing leaves, T1 query text, T2 the person's media with consent, T3 agentic: plan-only):
| Class | Kind | Tier | Key | Notes |
|---|---|---|---|---|
| E1 | deterministic retrieval engine (luna-6) | T0 | none | everywhere |
| E2 | provider text model with the owner's key | T1 | memory-only / server | deck A and B keys |
| E3 | image generation or editing service | T2 | server | consent per photo, output marked AI-made |
| E4 | image segmentation model | T0 | none | on device, masks only, no identifying people |
| E5 | small self-run language model | T0 | none | labelled not verified |
| E6 | character animation (humanoid, expressions) | T0 | none | spec limits, reduced motion, captions |
| E7 | speech synthesis / recognition | T2 | server | microphone only when the person turns it on |
| E8 | agentic planner | T3 | memory-only / server | plan-only, a human runs every step |
Names you wrote (ChatGPT key, Gemini free-user key, nano-b3, sam3.1) are placed in classes and marked **unverified**: I did not check that "nano-b3" or "sam3.1" exist or what they can do. luna-6 is given only the class id, label and rules, never a vendor's claims. The two health departments are allowed **no** class that sends anything out. The validator refuses, for example, a T0 class that leaks data, an external call without a key policy, media without consent, agentic use that is not plan-only.

## 8. Images you sent
Two screenshots (a tour-company assistant window with a green fairy; two fairy portraits). I copied neither their layout nor their text nor their artwork; the fairies here are modest, abstract vector silhouettes drawn in code. No third-party art, brand or text is in the repository.

## 9. SF hospital interior skin and floor plan (2026-12-31)
From the two Keynote files you sent: `g:sNurseStation.key` holds **no text** (its slides are image-only), and `ytpromote.key` holds only a few words plus a different promotional design with third-party logos and a QR code, so **neither text nor design was taken from them**, and the `.key` files are not stored in any repository. The look follows the six pictures you attached, as a mood only: clinical white and aqua, scrub blue, burgundy accents, cyan hologram grid lines, brass and amber lamps, rack-hall glass. It is pure CSS (no images, nothing copied from any picture) and can be switched off with the "SF病院スキン" button. The floor plan maps every department to one room (reception, library, observation, server hall) plus a corridor for status; a test fails if a department is missing from the plan or placed twice.

## 10. gemRed belongings (`play/gem_red_kit.json`)
The side-menu fairy Sorrel (gemRed) carries four items you named: a gospel ("ゴルゴダの丘の福音書(天文学)": not one of the four canonical Gospels, so it is kept as an unverified, possibly fictional title), a Revelation item (quotation / "Suggestion"), a paper slot (NOTIFICATION) and a play ("{~}オイディプス", default title "王"; I read your "オイドュプス" as オイディプス). All start **unverified**, no passage of scripture is reproduced (short, attributed quotes only through `provenance_record.py`), and your pasted table of the four Gospels' people and places is stored as an unverified reference. On "Suggestion": your pasted note says the word does not appear in the main English translations of Revelation; that is plausible but I have not checked it.
The source slot ("music API, or a game site") is **not integrated**: no music service is chosen; a music API could be added later only under the E2 rules (key in memory or on the server, never stored). Nutaku.com is recorded as a name you gave, with no integration, no automation and no check of the site. The two pictures you sent (a red-winged tattooed fairy poster and a screenshot of a hair-tool brand's design) were not copied or used.

## 11. Lounge trip, music API design and affiliate slots (`play/lounge_trip.json`)
Luna-6 (gemBlue, aqua spin) narrates a short **fictional** after-work evening of an invented adult office worker (Aster) across two invented lounges: **A** (coin-locker IDM: green neon, 90-140 BPM) and **B** (a free title slot `ラウンジ{~}`, default "B"; blue light, 70-100 BPM). Each lounge has a small task that lives only in the page (check the ledger; read the deck's key-field notice) plus "stop for today". Romance stays light imagination, never explicit; the story ends by stopping.
**Not taken from your pictures:** the venues in them are real places with their own names and logos; none is named, copied or implied to be a partner (a test fails on those names). The slot you wrote as `{Lounge Neo}` is a free title; the default is generic.
**Music API design (E2, not connected):** the owner chooses a provider (none chosen); the key lives in page memory or as a server secret and is never stored; only metadata (title, artist, BPM, mood) is requested; no audio is fetched, stored or re-hosted; terms and regional availability are checked by the owner; answers are labelled not verified. BPM ranges per lounge are provisional.
**Travel and affiliate (not connected):** Trip.com is recorded as a name you gave, unverified, no integration. No link is shown until you supply a real, permitted one; every affiliate or paid link carries a visible "PR"; no tracking before the person agrees; no paid result presented as neutral advice; no invented reviews or partnerships.
**Deliberately not built:** anything meant to keep a person's attention pulled toward "the service above" (streaks, countdowns, guilt wording, push notifications). The page has a stop button ("休む") that is always visible, and tests forbid such wording.
