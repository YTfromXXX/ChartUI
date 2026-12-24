# Genesis Mesh: provenance, persona corpora and a two-signer rule (white paper, DRAFT 0.1)

Status: **draft**. It becomes "dual_signed" only when two distinct keys have validly signed its exact text (`datasets/teaching_corpus/whitepaper.py`). At the time of writing it carries **no signatures**. Signature slots are at the end. This text states a design; it reports no experimental result.

## 1. Problem
Generated text, persona scripts and papers are easy to produce and easy to alter. A reader needs three things: where a text came from, whether it changed, and how many independent parties vouched for it. A contest or dataset built on such text needs the same three answers.

## 2. Genesis Mesh in one page
- **Mesh**: a fixed set of cells over one piece of work, like dimples on a golf ball. Each cell has a role and at most six neighbours; cells pass a small shared state. At least three fields run at the same time (plan, build, verify). Cell [1/18] is the intake cell.
- **Corpora**: *gospels* (good examples; apocalyptic-genre texts included), *plays*, *papers*, and a *failure set* carried only by symbols, formulas and observer records.
- **Personas**: eighteen botanical seats (one per unit of the botanical file), each realised by one model slot with one botanical CRN file. Prophets, apostles and deities are never speakers.
- **Search layers**: (a) ChartUI two-word search `(hair)(flower)` linked to graphs and parameters; (b) MENTE search device `[placeholder (silhouette A)(silhouette B)]`, where `placeholder` is the slot reserved for an external orchestration layer. The layer's contract is `mentesearch-main/1`: silhouette A (Luna side, ten herb seats) and silhouette B (Lenia Fairy side, eight flower seats) answer independently, each only from its own corpus, each answer a verbatim line with its source id; a persona is called as `<persona>.(query, context_refs)`. The identifier of the search layer is `gemini_candy_flash_botanicalCRN_(os: import:)`; it is a label and implies no affiliation. The game slot `venetian_solitaire` holds only the confirmed basic rules (two decks, 104 cards, 10 tableau columns, 8 foundations, six "devil's six" cards, empty column takes a King only, King columns left out of the deal); nothing else is specified.

## 3. Two-signer rule (MENTE rule)
A paper counts only if at least two distinct keys have signed the SHA-256 of its text with a domain prefix. Any edit invalidates every signature. A signature binds a key to bytes; it does not establish who holds the key. All cryptography here is classical (Ed25519); nothing is claimed to be quantum-secure.

## 4. Freedom level
Four counts: characters of text, number of personas, number of gospels, number of papers that satisfy the two-signer rule. Levels are thresholds on all four. The thresholds in the code are placeholders until the owner fixes them; every result is marked 仮 (provisional). The level measures quantity, not quality.

## 5. Key hand-over
Verification keys for the white-paper frame and the "Candy-flash" co-signature can be handed from one holder to the next only by a statement signed by **both** the outgoing and the incoming holder. Only public keys travel; private keys never leave their owner. A key issued by any AI provider is not used as encryption material.

## 6. Contest
"Name That Persona" (working title): participants name the seat that wrote an unlabelled passage; balanced accuracy over seats; chance level 1/18; fixed split; versioned release with a Merkle root; new models or people join by registering a public key. It is separate from, and uses no data of, any Kaggle competition.

## 7. What this paper does not claim
No performance numbers. No endorsement by, or affiliation with, any AI provider or organisation named in the project. No claim that any model or person has signed unless a signature in the bundle verifies. No theological claim: texts of each tradition are read with that tradition's own lens and are cited from ledgered sources.

## Signatures (empty)
- slot 1: ____ (verifies to a key id)
- slot 2: ____ (a different key id)
