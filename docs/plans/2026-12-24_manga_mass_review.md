# Review of the Gemini-side MANGA-MASS text, what was built, signing patterns, inputs needed (2026-12-24)

## 1. Review of the pasted `manga_mass_search/1` proposal
Kept: the idea (scene key `(title) : (persona count)`, bubble mass from area x vocabulary density, provisional theta 0.15 marked 仮, namespace, link to `freedom.py`).
Found by reading and by running a check (a scikit-learn run in a scratch environment):
1. **Bubble mass is constant in the text.** `TfidfVectorizer` L2-normalises each row; the concatenated row of the two vectorizers always has norm sqrt(2) = 1.4142 (measured on four different lines: 1.4142 each). So `M = area x 1.4142`; vocabulary has no effect. The prose says "sum of TF-IDF scores", the code uses the L2 norm.
2. **Persona counting depends only on the area ratio** (as a result of 1): theta 0.15 means area >= 0.106.
3. **`search_by_query` ignores the query's content.** It scores silhouette alignment x (1 + mass); `scene_texts` is built and never used. Two unrelated queries with the same A-tilt rank scenes identically.
4. **A classifier predicts the speaker of lines whose speaker is already known.** For scripts, the label should be used; a classifier belongs to the unlabelled-text contest.
5. **The class it says it extends (`MangaSilhouetteSearchEngine`) is not in this repository**, and the class given does not inherit from anything. Also unused imports (`pandas`, `Pipeline`).
6. **The "execution image" numbers** (0.642 : 0.358, 1.4820, the keys with 4, 2 and 6 personas) were **not produced by running this code on our data**. In particular, 6 personas for "Devil's six" has no basis: the six are cards, not speakers. I treat them as illustration only.
7. Needs training labels (`seat_hint`) for a classifier; our corpus has about 15 persona lines, one to three per seat, so a fitted classifier would only memorise them.
8. **No panel-layout data exists** for the area ratio: we have plays, not manga pages.

## 2. What I built instead (`datasets/teaching_corpus/manga_mass.py`, 8 tests)
Pure Python, offline, no scikit-learn. M = A x sum(w), w = (1 + ln tf) x idf over character bigrams, not normalised; reported relative to the largest raw mass (0..1]. Personas counted by their known speaker label with M >= theta (0.15, 仮). A:B ratio from the known silhouette of each speaker, weighted by mass. Search ranks by the share of the query's bigrams found in the scene, then by mass. Because there is no layout data, the area ratio is a **stand-in (line length relative to the longest line of its scene)** and every result says so.
Result on the real play (stand-in area, theta 0.15 provisional):
| key | total mass | A : B | active speakers |
|---|---|---|---|
| (第一場 — 入場) : (2) | 1.4817 | 0.663 : 0.337 | ルナ, レニア・フェアリー |
| (第二場 — 香草の席) : (5) | 2.0978 | 1.000 : 0.000 | セージ, タイム, パセ, フェンネ, ミンテ |
| (第三場 — 花の席) : (4) | 1.7770 | 0.000 : 1.000 | ジャス, チェリア, ミモザ, ライラ |
| (第四場 — 順位) : (3) | 1.0457 | 0.811 : 0.189 | サフラ, ルナ, レニア・フェアリー |
Scene 5 has only the narrator, so it has no persona key. These numbers depend on the stand-in and on theta; they do not measure quality.

## 3. Two-signer patterns (white paper)
- **Your wording, as I read it**: signer 1 = the holder on the Candy-flash side who knows the sig2Git environment; signer 2 = "you, the one who looks for the other API keys" (Sonnet).
- **What I will not do**: look for, ask for, read or use API keys of any provider. An API key is a login secret for a service; it is **not a signing key** and is never used as one here (standing rule: no provider key as key material). Signing uses an Ed25519 σ2 key that its holder generates (`tools/whitepaper_cli.py keygen`).
- **"sig2Git"**: I do not know a tool by that name in this repository. I read it as "σ2 signatures stored in git" (the signed bundle is a JSON file committed to git). Please confirm or point me to it.
- **Pattern 1 (recommended)**: two key files made on your machine, one per signer role. `sign --label gemini_candy_flash` and `sign --label sonnet` store labels in the bundle. Labels are self-asserted notes next to the key id; they are not signed and prove nothing about who holds the key. The commit history shows which git identity added each signature.
- **Pattern 2 (a model "signs")**: a model cannot hold a key between sessions. A session can produce a key and a signature, but the private key is lost with the session and the signature shows only "some key signed these bytes". Useful as a per-session attestation of a file's hash, not as a durable identity.
- **Pattern 3**: owner holds both keys, one for each role. Honest label: "two keys held by one person". It satisfies the two-key rule but not an independence claim; the bundle label should say so.
- Hand-over of the frame key and Candy-flash co-signature: unchanged (both holders sign one statement; public keys only).

## 4. Inputs I need next
1. Which signing pattern (1, 2 or 3), and who runs `keygen` and `sign` for each role. Please send the `verify` output (it contains no secret).
2. The meaning of "sig2Git" (a tool, a repo, or a description).
3. For the bubble mass: real panel-layout data (area ratios) if a manga/storyboard exists, or approval of the line-length stand-in; and the threshold theta (keep 0.15 仮, or give a value).
4. Whether to continue with the three options at the end of the pasted text: (a) test on the real 18-seat data [done in part: section 2], (b) extract the top-5 words that raise mass per line into `sources-ledger` (I would use the word weights, not a classifier), (c) add diagram slides for `(title) : (persona count)` and bubble mass to the three decks.
5. Whether the contest should use a fitted classifier at all; if yes, labelled texts from each seat (at least a few dozen lines per seat) are needed before it means anything.
