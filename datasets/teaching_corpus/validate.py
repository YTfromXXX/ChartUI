"""teachingcorpus/1 validator (own data only; nothing here fetches anything).

Entry kinds
  exemplar : good examples. Apocalyptic-genre texts are exemplars (genre tag).
  failure  : failure set. Carried only by symbols/formulas and by observer
             records (people and signs remembering, iconoclasm-aware observers).
             No prophet voice, no narration in a prophet's name.
Rules enforced here
  * every quotation points to a ledger row that names work, translation,
    licence, url and retrieval date;
  * no speaker may be a prophet, apostle or deity (they appear only through
    cited quotation, never as an invented voice or an on-stage character);
  * an interpretive lens may only be applied to its own tradition;
  * failure entries need a formal part (formula) and no prophet voice.
These are structure checks, not claims about whose reading is correct.
"""
import re

KINDS = {"exemplar", "failure"}
FORMS = {"play", "narration", "formula", "paper"}
TRADITIONS = {"egyptian", "mesopotamian", "jewish", "christian", "islamic", "comparative", "original"}
# lens -> traditions it may be applied to (None = any)
LENSES = {
    "apostolic_rule": {"christian"},
    "torah_mesorah": {"jewish"},
    "quran_isnad": {"islamic"},
    "philological": None,
    "archaeological": None,
    "acoustic": None,
}
SPEAKER_ROLES = {"narrator", "chorus", "scholar", "observer", "fictional_person"}
FORBIDDEN_VOICES = {
    "ra", "re", "allah", "god", "yhwh", "moses", "musa", "aaron", "harun", "abraham",
    "ibrahim", "muhammad", "mohammed", "prophet", "john", "yohanna", "jonah", "yunus",
    "jesus", "isa", "apostle",
}
LEDGER_FIELDS = ("work", "translation", "licence", "url", "retrieved")


def _norm(s):
    return re.sub(r"[^a-z]", "", str(s).lower())


def check_ledger(ledger):
    errs = []
    for lid, row in ledger.items():
        for f in LEDGER_FIELDS:
            if not str(row.get(f, "")).strip():
                errs.append("ledger %s: missing %s" % (lid, f))
    return errs


def check_entry(e, ledger):
    errs = []
    i = e.get("id", "?")
    if e.get("kind") not in KINDS:
        errs.append("%s: kind must be one of %s" % (i, sorted(KINDS)))
    if e.get("form") not in FORMS:
        errs.append("%s: form must be one of %s" % (i, sorted(FORMS)))
    trad = e.get("tradition")
    if trad not in TRADITIONS:
        errs.append("%s: unknown tradition" % i)
    if not e.get("seed_words"):
        errs.append("%s: seed_words required" % i)
    if e.get("origin") not in {"original", "quoted"}:
        errs.append("%s: origin must be original or quoted" % i)
    for lens in e.get("lenses", []):
        if lens not in LENSES:
            errs.append("%s: unknown lens %s" % (i, lens))
        elif LENSES[lens] is not None and trad not in LENSES[lens]:
            errs.append("%s: lens %s only applies to %s" % (i, lens, sorted(LENSES[lens])))
    for q in e.get("quotes", []):
        row = ledger.get(q.get("ledger_id"))
        if row is None:
            errs.append("%s: quote without ledger row" % i)
    if e.get("origin") == "quoted" and not e.get("quotes"):
        errs.append("%s: origin quoted but no quotes" % i)
    for s in e.get("speakers", []):
        if s.get("role") not in SPEAKER_ROLES:
            errs.append("%s: speaker role %r not allowed" % (i, s.get("role")))
        if _norm(s.get("name")) in FORBIDDEN_VOICES:
            errs.append("%s: %s may appear only as a cited quotation, not as a speaker" % (i, s.get("name")))
    if e.get("kind") == "failure":
        if e.get("form") not in {"formula", "paper"}:
            errs.append("%s: failure entries are formula or paper" % i)
        if not str(e.get("formal", {}).get("formula", "")).strip():
            errs.append("%s: failure entry needs formal.formula" % i)
        if any(s.get("role") != "observer" for s in e.get("speakers", [])):
            errs.append("%s: failure entries use observers only" % i)
    if "image" in e or "images" in e:
        errs.append("%s: no images (no depiction of prophets)" % i)
    return errs


def validate(entries, ledger):
    errs = check_ledger(ledger)
    for e in entries:
        errs += check_entry(e, ledger)
    return errs
