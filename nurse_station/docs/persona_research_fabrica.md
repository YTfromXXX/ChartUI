# Persona research, next stage: a "Fabrica" for personas (concept, 2026-12-31)

## 0. What this note is not
- **Not a quotation of the book.** I did not open the shop page for the illustrated "mad scientist" guide, and I will not reproduce its text: it is a published work. If you want its Vesalius entry used, **you** read it and put in short, attributed quotations (at most 200 characters each) through `provenance_record.py` (kind `quote`) and the research ledger (kind `book`, with the pages you read); I then work from those.
- **Not from the book either**: everything under section 1 is general history I know, marked unverified. Check it against the book and against proper sources before it goes into the ledger.
- No operational description of grave robbing. The historical interest here is the structure (shortage, illicit supply, crime, reform), not the methods.

## 1. The history, in outline (general knowledge; unverified)
- **Vesalius and the *Fabrica* (1543).** *De humani corporis fabrica* was printed in Basel by Oporinus. Its illustrations were made in Venice and are widely attributed to the circle of Titian's workshop (Jan Stephan van Calcar is the name usually given); the blocks travelled north to be printed. So the production was a chain of hands: dissection and observation, drawing, block-cutting, printing, proofing, with text and image designed together. His dissections used bodies of executed criminals arranged with Padua's authorities; a well-known story has him collecting bones from a gibbet near Louvain as a young man.
- **The "Jekyll and Hyde" doctor.** The usual answer to the model for Dr Jekyll is Deacon William Brodie (a respectable Edinburgh cabinet-maker who led a double life), not a physician. The surgeon-anatomist John Hunter (18th century) is sometimes proposed as an inspiration; he obtained bodies through "resurrection men", the paid body-snatchers of the time. What the book says on this I do not know.
- **The structure that matters.** Britain's Murder Act of 1752 gave anatomists only the bodies of executed murderers; teaching grew; supply fell short; an illicit market arose; in 1828 Burke and Hare murdered people in Edinburgh to sell the bodies; the Anatomy Act of 1832 then let unclaimed bodies go to anatomy schools, which in turn fell hardest on the poor. Modern practice rests on consent and donation. Hunter's acquisition of the skeleton of the "Irish Giant" Charles Byrne, against Byrne's reported wish for burial, is a standing example of a contested origin.
- Japan today (opened and verified): the 1949 Act requires permission, family consent, a dissection room and due respect, and ties unclaimed bodies to claimants and heirs (`docs/research/`, in ChartUI).

## 2. The lesson, as rules for persona research
| Failure in the history | Rule here | Where it lives |
|---|---|---|
| Material of unknown origin was used because it was needed | Unknown origin is **quarantined**, never "used for now" | `provenance_record.py` (`unknown` -> QUARANTINE; a batch with one held record is not admitted) |
| Hidden hands: who drew, who cut, who paid | Every record names its kind, terms, a human reviewer and a hash | same record fields |
| Shortage and deadline pressure pushed people past the line | Deadlines (the competition) never relax provenance | process rule; the ledger shows the balance |
| Consent of the dead and their families was ignored | `consented` records carry a reference to the written consent, never a name | `provenance_record.py` |
| Lack of respect | Personal and health material is not stored; the care departments keep nothing (`care_safety.py`) | `docs/care_departments.md` |
| Claims repeated without checking | A claim is "verified" only with an opened primary source or two opened sources | `tools/research_ledger.py` (the Pacioli check) |

## 3. The next stage: "Fabrica for personas"
A pipeline whose stages mirror the printing chain, each stage leaving a record:
1. **Observe**: collect material (interviews, quotations, statutes, the owner's own writing) through the provenance gate. Nothing scraped, nothing of unknown origin.
2. **Draw**: write persona sheets (role, voice, limits, what it must never say) from admitted material only.
3. **Cut**: a human reviews and redacts; personal details and anything about a real person's treatment are removed.
4. **Print**: publish to the registry (`departments.example.json`) as **provisional**; it becomes "signed" only with two distinct human signatures (the Sig2 rule). Persona sheets never claim to be a real person.
5. **Proof**: periodic audit: ledger balance, share verified, number quarantined, plus the care-safety tests.

**Cast (all fictional).** *Sensei*: a science-teacher archetype whose habit is "how do we know?": it asks for the source, runs the check, and keeps the ledger (not modelled on any real teacher). The nurse characters per department keep their roles (watch, greet, record; never execute). For education, two **role cards**, a health teacher and a psychiatrist, can stage a scripted ethics debate (for example "when is a body or a datum rightly used?"): the output is ledger entries and a list of questions for human experts, never clinical advice, and the attendee list contains persona ids only; no real person is named or presumed to attend.

**Not to build**: personas of real doctors or teachers; any simulation that rehearses obtaining material illicitly; any data collection that skips the gate.

## 4. Open decisions for you
Which short passages of the book you want to quote (with page numbers); whether *Sensei* becomes a registry department (`study-sensei-guide`, two more aliases); whether the debate runs only as scripts or is ever staged with real people (then consent, a facilitator and no recording by default).
