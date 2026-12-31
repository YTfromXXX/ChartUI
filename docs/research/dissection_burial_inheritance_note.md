# Medicine, dissection law, cemeteries and inheritance: a first research note (2026-12-31)

Why this exists: you are reading about the history where medical advances collided with churches and graveyards, and want to follow when, in Japan and Korea, medical dissection stopped being treated as a crime, and how mathematics and medicine can share one careful method. This is a starting note, not a finding. Nothing here is legal or medical advice.

## What one web search found (see `dissection_law_ledger.json`, balanced by `tools/research_ledger.py`)
- **Japan**: there is no single "day". The search describes a sequence: an old tradition of forbidding or avoiding dissection; a first recorded dissection of an executed prisoner by Yamawaki Tōyō in Kyoto in 1754 and the Edo observation 17 years later that led to *Kaitai Shinsho*; a 1908 police-offence ordinance fining unauthorised dissection or keeping of bodies; and the **Corpse Dissection and Preservation Act of 1949 (Act No. 204)**, which makes dissection lawful with the permission of the head of the public health centre (certain accredited doctors exempt) for medical education or research. A Meiji-2 (1869) permission was **not** confirmed. All of it is second-hand (a search summary and page titles); none of the pages was opened.
- **Korea**: one review dates hands-on dissection to 1910; a scholarly article says Western views of the body and dissection entered Joseon from the late 17th century and challenged the Neo-Confucian view of the body. **No source naming a statute that banned dissection, or an early cadaver law, was found.**
- Verified so far: **0** claims. Gaps: 2.

## Questions for people who can answer them (a legal historian, a medical historian, a Korean-law specialist)
1. In Japan, which rule (and which day) first made dissection with permission lawful, and which rule made it unlawful without it: the 1908 ordinance, earlier Meiji notices, or the Criminal Code's offence of damaging a corpse with the 1949 Act as the lawful exception?
2. Was the 1754 dissection permitted by an authority beforehand, and what did the Tokugawa legal framework say about bodies of the executed?
3. For Korea: was there ever a statute or only custom (Confucian filial duty about the body)? What did the Government-General's medical regulations (1910-1945) and the post-1945 laws say about donated or unclaimed bodies?
4. Cemeteries and inheritance, which this pass did **not** research: in Japan the Buddhist temple-parishioner (danka) system and the graveyard and burial law; in Europe church-run graveyards; how bodies, graves and inheritance interact with donation for dissection. Each needs its own sources.

## Why "boundary day" is a poor question, and a better frame
Law changes in steps (custom, notice, ordinance, statute, exception, case law). A table of **dated steps with a source and a status for each** is more honest than one date. The ledger does exactly that.

## Mathematics and medicine in one method (the Pacioli check)
Luca Pacioli's *Summa de arithmetica* (1494) is the standard reference for double-entry bookkeeping. The idea used here is only its balancing rule: every claim is a debit that must be paid by at least one source (a credit), and every source must back at least one claim; a claim may be called *verified* only with an opened primary source or two opened independent sources. `python tools/research_ledger.py docs/research/dissection_law_ledger.json` prints the balance (`claims=8 sources=6 opened=0 verified=0 gaps=2`) and refuses an unpaid claim, an orphan source or a false "verified". About the pasted description of the Paciolist app: it reads like a machine-made summary with links; I did not open it or check its feature claims, and the project does not depend on any app.

## What is deliberately not here
- The treating doctors you described are real people and your own treatment: nothing about them or about any medication is stored in this repository, and no "doctor persona" imitates them. The psychiatry department stays a general information desk with a safety router (`docs/care_departments.md`).
- The book on your shelf (a "mad scientist" illustrated guide) and the shop page were not fetched; if you want it used as a source, add it to the ledger as a `book` with the pages you read.
- Opinions of "each psychiatrist" on the legal boundary are not generated: a persona's guess would look like expertise it does not have. The questions above go to people who can answer them.
