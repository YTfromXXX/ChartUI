# API catalog and slots: outline for the white paper (draft 0)

Working title: **Slots, not keys: a game-loop security design for an API catalog**
Status: outline only. Every claim below is marked *built and tested*, *built, not yet tested in the wild*, or *hypothesis*. Nothing here is a security audit.

## 1. Abstract (to write last)
One paragraph: players keep their own API keys; the operator sells signed *slots* (permissions) bound to a non-secret *key handle*; the game loop uses rolling codes bound to the first-signature time and the MENTE coefficient; everything that leaves the machine is chosen field by field, previewed, approved by two steps and logged by digest only.

## 2. Problem and non-goals
- Players want to attach outside services (an LLM, a score API, later data feeds) to a 3D chart game without handing a company their keys.
- Non-goals: custody of keys; payment processing; any claim of quantum security; any trading signal.

## 3. Terms
Key handle (`kh1-…`, one-way, shown openly) · claim record (12 items) · placeholder and distributed phrase · rolling code · slot (indicator / benchmark) · catalog entry (role, tier ceiling, needs key, needs slot, cost, sends) · manifest (exact payload + digest) · ticket · digest log.

## 4. Design
| Part | Where | Status |
|---|---|---|
| `.knot` envelope: Ed25519 signature checked first, AES-256-GCM, header as associated data | `knotseal.py`, `knot_open.html` | built and tested (Python + real browser) |
| Field-by-field selection, tiers, never-selectable classes | `sendgate.py` | built and tested |
| Two steps: signed ticket (who) + key-possession proof (HMAC, bound to API and purpose) | `sendgate.py` | built and tested |
| Claims, placeholder rule, distributed phrase, first-signature time in the login secret | `slots.py` | built and tested |
| Rolling code per 30 s tick, one use, skew 1, MENTE bound in | `slots.py`, `gameloop.py` | built and tested |
| Maintenance policy, lockout after 5 failures, phrase rotation on entering open | `gameloop.py` | built and tested (in memory) |
| Signed slots bound to a key handle | `slots.py` | built and tested |
| Catalog and deterministic route chooser (sends least first) | `slots.py` | built and tested |
| Dry run (what would be sent, size, reasons for refusal) | `dryrun.py` | built and tested |
| Hash-chained digest log (no contents) | `digestlog.py` | built and tested; end-cut needs an outside anchor |

## 5. Threat model (to complete)
Considered: leaked log (holds digests only) · replayed code (single use, one tick) · proof reused on another API (audience and purpose bound) · swapped payload after approval (digest check) · stolen claim record (holds a commitment, not the phrase) · online guessing (lockout) · tampered slot or file (signature) · browser without Ed25519 (refuses, says why).
Not covered: a compromised operator server (it holds issued phrases) · a compromised player device · timing and side channels · key management for the operator's signing key · denial of service · phishing of the phrase.

## 6. The game idea that rides on it (clearly labeled design, not security)
Hypothesis: more attached slots let a player extend benchmark and indicator parameters, which the 3D scene shows as larger reachable speed/mass in the chart space. Questions for this section: how a slot changes the scene without giving paying players an unfair edge (pay-to-win), and what the free baseline is. Evidence needed: a playtest, not a proof.

## 7. Geometry link (design, not security)
The aim is that each AI's value standard follows regular geometric patterns of the 3D space (knot, tube, lanes). Open item: define which quantities are measured (lane readings on the fixed -1..+1 axis, collision counts) so the claim is testable.

## 8. "Quantum" wording
Everything above uses classical cryptography (Ed25519, AES-GCM, HMAC-SHA-256). The paper must not say "quantum-secure". It can say: a post-quantum upgrade path (hybrid signatures, a larger-key AEAD) is future work. The "quantum decision" language may be used for the game's design vocabulary only, flagged as metaphor.

## 9. Economics and law (outside the code)
Slot pricing (a few dollars each), payments, tax, refunds, consumer protection, and loot-box / gambling rules if any random element decides what a buyer gets. Needs a payment provider and a lawyer. The route chooser is deterministic on purpose.

## 10. Evaluation plan
Unit tests (done) · browser test (done for open and digests) · a replay/guess simulation against `gameloop.py` · external review of the crypto design · a short usability test of the selection panel (do people understand what is sent).

## 11. Open questions for the authors
1. Which catalog roles beyond local-engine, sonnet-score-api, gemini-flash get enabled first?
2. Where do operator secrets live (HSM, secrets manager)?
3. What is the free baseline of slots?
4. Which regions will the slots be sold in?
