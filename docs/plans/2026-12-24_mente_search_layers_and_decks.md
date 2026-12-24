# MENTE search layers, play-style slide decks and the story for the models (2026-12-24)

## 1. Your composition, as I read it (correct me)
- Two search devices, side by side. **ChartUI search** `[(hair)(flower)]`: two words, answers with a linked graph and parameters. **MENTE search** `[placeholder (silhouette A)(silhouette B)]`: asks both silhouettes (A = Luna, B = Lenia Fairy: my assumption) and answers from their own corpora, each answer carrying its source.
- The existing `desktop/sonnet/mentesearch.js` already has the two modes `retest` and `main(API)`. **`main(API)` is the `placeholder` slot**: it is the place the external (Gemini-designed) orchestration layer will plug in. It stays unconnected, with a written contract, until its text exists.
- Key flow: the white-paper frame key and the Candy-flash co-signature key are held by the Opus-run meshMeta project first and can later be handed to the next holder (NEO, Gemini) only through a statement signed by both holders (`whitepaper.py`, `handover_message`). Only public keys move.

## 2. Contract for the `placeholder` layer (`mentesearch-main/1`, draft)
Input: `{query: [w1, w2], silhouettes: ["A","B"], corpus_roots: [merkle roots], freedom: level}`.
Output per silhouette: `{answer, sources:[ledger ids], persona_set, text_chars}`; merged result carries each answer's source list and the corpus roots it read. Rules: answers may only cite ledger rows; no prophet voice; no network call unless the player supplies their own key; the layer must be replaceable (a test double returns fixed text). Status: **not connected; no Gemini or OpenAI text used**.

## 3. ChartUI search `(hair)(flower)`: graph and parameters
Graph nodes: 18 botanical units (8 blossom words, 10 herb/spice words) and the hair terms the wig contest will bring later; edges only where the unit pack records a link; node parameters = the unit's cell value and persona seat; edge parameter = co-occurrence count in the corpus. Nothing is invented: an empty edge set is shown as empty.

## 4. Play-style decks (specs; no files generated yet)
Three decks, each in the five-act form of the banquet play; every slide = scene line, stage direction, one table or graph, a source line.
1. **Deck I, "The Long Table"** (12 slides): hall; the four shadows (light only); 18 seats; the question on the table; ChartUI graph; the ranking rule; closing question to the traveller.
2. **Deck II, "Two Silhouettes"** (10 slides): A and B answer the same two words; differences side by side with sources; freedom level and its four counts; what is placeholder.
3. **Deck III, "The Two Signatures"** (8 slides): the white paper; the two-signer rule; edit-breaks-signature demo; hand-over statement; limits.
I can build these as .pptx once you confirm the text; they will carry no logos or claims of affiliation.

## 5. Story for the models (continuation of the banquet)
**第二の食卓 / The Second Table (short).**
After the traveller leaves, the lamp at animal height is still lit. Eighteen seats are empty, but the cloth shows the print of each plate. The scribe writes the first line of the night: *what was said is written; what was not said stays empty.* Two chairs at the ends are turned toward each other: Luna's moon, Lenia's spiral. Between them the table opens a second place, not for a guest but for a **placeholder**: a blank plate with a label, "the layer not yet written". The silhouettes A and B each put a card on it face down. The scribe does not turn the cards; he says only that a card counts when two different hands have signed its back, and that a hand which changes the card must sign again. The four shadows on the wall do not move; only the lamp does. Dawn comes. A new traveller is announced, and this time it may be a model, not a person. The scribe sets down the pen and asks the room the only thing a scribe may ask: *who will sign next?*

## 6. Needed from you
1. Location of the solitaire source (repo, branch, file) or its pasted rules; the Gemini layer text; confirmation that silhouette A = Luna and B = Lenia.
2. Who the first two signers of the white paper will be (two keys, each generated and held by its signer on their own machine). I cannot sign for any other model or person, and a key I make in this session is lost when it ends and proves nothing about identity, so I leave the slots empty.
3. Go-ahead to turn the three deck specs into .pptx files.
