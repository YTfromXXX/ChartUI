# WP-01 editing notes

## Source structure (`source.md`)
1. Opening brief:
   - Sonnet browser, built on the HDNA browser, with a monochrome assistant;
   - Market Sphere banners;
   - the "101 command-line PCs" lab.
2. Lesson plan 1, home economics × quantum economy:
   - Phase 1: a Go board of independent students (classical bits).
   - Phase 2: holding hands (entanglement), dice splitting the ball,
     a fan formation catching the pieces.
3. Lesson plan 2, the full home-economics version:
   - a cassette array as the initial state, and a VOTE deck (interference);
   - a home-economics band: trio and quintet;
   - the sailor uniform as an aerodynamic device;
   - event cues: Maillard reaction, skimming, bias cut.

## Points to fix before publication
- **Line 134, a quote attributed to a real person:** "ピーター・ティールが語った".
  We have no source. Either find the original text, or rewrite it as "an
  argument that…" without the name.
- **Metaphor vs claim:**
  - "Holding hands = entanglement" and "dice = superposition" are only
    teaching analogies.
  - Note in the paper where they break down. For example, measurement yields
    one result; it does not catch every branch at once.
- **"身に覚えのないIPOトークン" (line 6):** the context is unclear. If it
  refers to a suspicious token you received, keep it out of the paper and
  handle it separately as a security matter.
- **Remnants of copied text:** "コードは注意してご使用ください。" and similar
  lines get removed in `paper.md`.

## Slots for real data, filled only after a run
- IBM QPU snapshot (`qpu.json` from `ple-key-check`):
  - the published qubit counts and operational status, for the
    "QPU arrangement" section;
  - run through `ppc qpu-check` (operational → active, under maintenance →
    verify).
- Gemini usage (`key_check.json`): token usage, if the assistant section
  includes a working demo.
