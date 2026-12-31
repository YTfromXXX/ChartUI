# Paper stage: narrating a literary paper over changing backdrops (design, 2026-12-31)

Working title: **ヴェネチアン・ソリティア・コード(仮)**. Follows the Genesis Mesh paper; narrated by Luna-6 (gemBlue, aqua spin) in the NurseStation console. Code: `play/paper_stage.json`, `gui/console_model.js` (`validatePaperStage`, `stageActs`, `backdropShapes`), the "論文ステージ" panel, 6 tests in `tests/test_play_taxonomy_gui.py` and 1 in `gui/test/model.test.js`.

## 1. The framework
A paper is a list of **acts** (起承転結). Each act has: a backdrop (drawn in code), up to 5 narration lines (each at most 60 characters, plain text), and the **claims** it leans on. A claim is a sentence to be checked; it starts `unchecked` and can leave that state only through the research ledger (`tools/research_ledger.py`: an opened primary source, or two opened sources). Backdrops are chosen by id (`canal_morning`, `workshop_court`, `archive_hall`, `lagoon_night`, `card_table`); a change of act crossfades for at most 600 ms, and with reduced motion it is a plain cut. A stop button ("休む") is always shown.

## 2. The four acts (outline, fiction)
- **起 札の路地** (canal in the morning): the ledger paper is closed; the question "through whose hands did one card come here?".
- **承 工房の絵と金** (workshop court): paintings made by chains of hands; two lenses: gold-leaf Symbolism and serial reproduction; "what grows when an image is copied?".
- **転 紅と碧** (archive hall): *gemRed*, a girl whose mother's grave was disturbed by people who study bodies (imagined), meets *gemBlue*, a relative's daughter from the family of the one who dug; "reality misfired". An invented reader of Eastern and Orient traditions (客人) proposes comparing frameworks for seeing the same body. Narration only; no method, no real event, no medical claim.
- **結 札を並べる** (card table): cards are laid in order of known origin; unknown ones are set aside and wait (the provenance gate); the evening ends by stopping.
The invented characters stand for ideas; **Titian, Klimt and Warhol are subjects of the study, never speakers**, and no real person is a character. The disturbed-grave "what if" is a narrative device and says nothing about any real person or family.

## 3. Your readings versus what must be checked
Your framing (Klimt through feminist culture; Warhol through Black culture and a meta-view against the industry) is kept as **labelled interpretation**, not as fact; Warhol's case in particular needs a careful, sourced treatment. Historical statements to check before any is called verified: the 15th-century Venetian card trade (a state measure of 1441 is commonly cited), workshop chains of hands, Klimt and the Secession, Warhol and serial reproduction, and the history of solitaire (18th-century popularity; any Venice link is a literary device here). Eastern-medicine material is **description of frameworks only**, never medical advice or efficacy claims.

## 4. Style
"Eco" here means a library as a labyrinth, where signs are read and then re-read; "Brown" means short sections each ending on a question. Both are style notes only; no passage by either author is used.

## 5. What was not used
The four pictures (stills from an animated film, plus a collage) were not copied, stored or described shot by shot; the backdrops are original abstract shapes made in code, and a test fails if film names appear. No film character appears or is hinted at. Your suggestion to keep such names out of the text, so nothing needs correcting later, is enforced by that test.

## 6. Music (later)
YouTube, Spotify and Apple Music are recorded as owner-named candidates (unverified, not integrated). Before any use: read each provider's terms on background audio, embedding, regions and keys; keys stay in page memory or a server secret; metadata only; no audio re-hosted.

## 7. Next steps
(1) Open sources for the claims above and record them in the ledger. (2) Write the paper text per act, each paragraph linked to claim ids. (3) Add `lagoon_night` to a closing epilogue if wanted. (4) Compare the three music providers from their official documents.

## 8. Update 2026-12-31 (later): ledger, backstories, choice scene, comments
**Ledger** (`docs/research/venetian_solitaire_ledger.json`, balanced by `tools/research_ledger.py`: 7 claims, 7 sources, 0 opened, 0 verified, 1 search gap). Web search returned summaries only, and the four pages I tried to open (Dodgson 1903 at Heidelberg, the World of Playing Cards timeline, the National Gallery of Art's Titian page, David Parlett's patience history) did not open because their hosts are outside this session's allowed network. So the 1441 Venetian card order, Titian's workshop assistants and solitaire's late-18th-century date are recorded as **reported, not verified**; Klimt, Warhol and Eastern-medicine claims are unresearched; and "no source ties solitaire to Venice" is a recorded search gap. To verify them, allow those hosts (or paste the passages you read) and I will open and quote them.
**Backstories** (`play/gem_backstory.json`): fictional adult sheets for 紅 (gemRed) and 碧 (gemBlue): a short timeline of events, feelings and questions; wants, fears, voice and limits; writer's questions. They state what the characters know and feel, never how anything was done.
**MothBlast:** I borrowed no words from it: I have not seen its text and it is someone's work. The two voice slots stay empty until you give short phrases you read yourself (at most 200 characters, with the screen or page), added through `provenance_record.py` as quotes.
**"LOVE STORY" choice:** built as a neutral choice after the 転 act: LOVE STORY, MYSTERY and 休む, equal in form, none pre-selected, no pressure, scarcity or regret wording, changing only the narration's tone, stored nowhere. I did not build a scene that pushes the player toward one option; tests fail on pressure wording.
**Comments:** an in-page memo box per act (plain text, at most 200 characters, 20 per act, no links, addresses or markup; gone on reload).
