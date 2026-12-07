# A toy model for explaining MWEB's public structure — 2-page memo (draft)

**From:** [team name] — independent authors, not affiliated with or endorsed by any foundation or company
**Date:** [date] · **Version:** [v1] · **Signed:** [paper SHA-256 + public key, see the last section]
**Contact:** [reply channel the team controls]

## 1. What this is, and what it is not

This is a teaching model and a short animation. It tries to answer one question: *how do you show
people the shape of MWEB without pretending to show what it hides?*

It is **not** a vulnerability report, a protocol proposal, or chain data. Nothing here claims a flaw in any
software. If we ever think we found one, we will send it privately through the project's own security
policy first and publish nothing before the maintainers agree.

## 2. The question

MWEB hides amounts (Pedersen commitments) and recipients (stealth addresses), and cut-through removes
intermediate outputs. So a "direct visualization" can only draw what is public: commitments as opaque
points, kernels, peg-in and peg-out events, counts and block heights. Most of it looks like noise to a newcomer.

We compare two honest ways to teach it:

| | Direct view of public fields | Structural proxy (our toy model) |
|---|---|---|
| Shows | Real public fields | A fixed 48-bit frame per event |
| Hidden things | Cannot be drawn | Drawn as fog, never as a number |
| Strength | Truthful | Readable, animatable |
| Limit | Opaque | A model: shape, not fact |

The rule we follow: the proxy is always labelled "illustration, not chain data".

## 3. The toy model

A frame is 6 bytes: lane (1), phase (1), intensity (2), check (2). Phases are peg-in, peg-out,
cut-through, verify OK and verify warning. The check is a hash fragment of the first four bytes plus a grid
coordinate that is not sent. In the story the frames pass through the "hole" of a fictional octagon device;
inside the hole the intensity is drawn as fog, mirroring that MWEB amounts are not readable.

The model uses no real transactions. The device and the story are fiction.

## 4. Signed parts

Each toy "LEGO part" (wire, gate, input, output, peg-in, peg-out) is described by a short record and signed
with an Ed25519 key. The signature also covers a fresh challenge (nonce, tick, expiry), so a replayed record is
rejected, a late one expires, and an edited one fails. This only illustrates the idea that you sign what is
public and bind it to a challenge. It is a simplified stand-in, not MWEB's kernel signature scheme, and we do
not claim it matches it.

## 5. What you can check

- Source, tests and the animation: [repository link], file `kaggle/lego_circuit/`.
- The frame layout round-trips and the check rejects edits (unit tests).
- Every figure carries a "not chain data" label.

## 6. What we are asking

Nothing large. Would a maintainer or community member be willing to read these two pages and tell us
**where the model is wrong or misleading**? Corrections to the MWEB description matter most to us. We would
rather fix the explanation than leave a wrong picture in someone's head.

## 7. What we are not saying

- No claim of endorsement, partnership, access or review by anyone.
- No claim about any incident, attack or fix; we have not verified such reports.
- No claim that the toy frame is how MWEB encodes anything.

## 8. Authorship

We sign the SHA-256 of this memo with the team's Ed25519 key (`sign_document` in `parts.py`) and publish the
public key and signature beside it. The signature shows who wrote the text; it is not a credential and
grants no access.

```
sha256:    [fill after final edit]
public key: [team public key]
signature:  [fill after signing]
```
