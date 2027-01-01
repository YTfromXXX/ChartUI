"""Checker for play/market_tables.json and play/gem_branches.json: provisional market overview tied to ledger claims, and the gems' merged learning branches. Offline."""
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
BANNED = ("今すぐ", "限定", "必ず儲", "稼げ", "買うべき", "売るべき", "投資すべき", "おすすめの銘柄", "未成年に", "子どもに課金", "裸", "性的", "露出", "官能", "濡れ")
ADDRESS = re.compile(r"\S+@\S+")
NEW_CLAIMS = ["C%d" % i for i in range(75, 91)]
SECTIONS = ["adult_romance_games", "distribution", "dating_apps", "asset_markets"]


class MarketError(ValueError):
    pass


def load(rel):
    return json.loads((NS / rel).read_text(encoding="utf-8"))


def _texts(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _texts(v)
    elif isinstance(o, list):
        for v in o:
            yield from _texts(v)


def check_tables(t, ledger):
    if t.get("format") != "market-tables/1" or t.get("isProvisional") is not True:
        raise MarketError("not a provisional market-tables/1")
    for needle in ("NOT opened", "none verified", "provisional (仮)", "adult (18+)", "never applied to the kids' iOS app", "never used to target minors", "cannot buy, sell, trade, pay or hold any asset", "never added or compared"):
        if needle not in t["note"]:
            raise MarketError("note must state: " + needle)
    status = {c["id"]: c["status"] for c in ledger["claims"]}
    text = "\n".join(_texts({k: v for k, v in t.items() if k != "note"}))
    for w in BANNED:
        if w in text:
            raise MarketError("banned wording: " + w)
    if ADDRESS.search(text):
        raise MarketError("an address is never stored")
    seen = set()
    for sec in SECTIONS:
        for r in t[sec]["rows"]:
            if r["provisional"] is not True:
                raise MarketError("every number is provisional")
            if not r["claims"] or any(c not in status for c in r["claims"]):
                raise MarketError("every row cites ledger claims that exist")
            if any(status[c] == "verified" for c in r["claims"]):
                raise MarketError("nothing is verified yet: update the note and the rows together")
            if any(status[c] != r["status"] for c in r["claims"]):
                raise MarketError("the row status must match its claim")
            if r["status"] == "search-gap" and "分からない" not in r["value"]:
                raise MarketError("a gap row says it is not known")
            seen.update(r["claims"])
    if not set(NEW_CLAIMS) <= seen:
        raise MarketError("every new claim appears in a table")
    if t["adult_romance_games"]["age_rating"] != "18+ only" or [c["id"] for c in t["adult_romance_games"]["channels"]] != ["download", "streaming"]:
        raise MarketError("adult games are 18+ only with download and streaming channels")
    if len(t["balance"]["rules"]) != 4 or len(t["guards"]) != 4:
        raise MarketError("balance rules and guards")
    return True


def check_branches(b, ledger, tables):
    if b.get("format") != "gem-branches/1" or b.get("isProvisional") is not True:
        raise MarketError("not a provisional gem-branches/1")
    for needle in ("data-level knowledge file", "not a git merge", "canExecute is false", "a merge never turns a reported claim into a verified one"):
        if needle not in b["note"]:
            raise MarketError("note must state: " + needle)
    status = {c["id"]: c["status"] for c in ledger["claims"]}
    if set(b["branches"]) != {"gemRed", "gemBlue", "gemGreen", "gemYellow", "gemPurple"}:
        raise MarketError("five branches")
    trunk = set(b["trunk"]["claims"])
    if b["trunk"]["verified"] != 0 or any(status.get(c) == "verified" for c in trunk):
        raise MarketError("the trunk has nothing verified")
    if not set(NEW_CLAIMS) <= trunk or any(c not in status for c in trunk):
        raise MarketError("the trunk lists every claim and only real ones")
    union = set()
    for name, br in b["branches"].items():
        if not br["claims"] or not br["lens"] or not br["learned"]:
            raise MarketError("each branch has a lens, topics and claims")
        if any(c not in trunk for c in br["claims"]):
            raise MarketError("a branch claim missing from the trunk")
        union.update(br["claims"])
        for k in br["learned"]:
            if k not in tables and k != "balance":
                raise MarketError("a branch learned topic must exist in the tables")
    missing = set(NEW_CLAIMS) - union
    if missing:
        raise MarketError("unmerged claims: " + ",".join(sorted(missing)))
    m = b["merge"]
    if m["merged"] is not True or m["changes_status"] is not False or not set(m["conflicts_kept"]) <= trunk:
        raise MarketError("merge keeps conflicts and changes no status")
    if any(status[c] != "unverified" for c in m["conflicts_kept"] if c in ("C75", "C90")):
        raise MarketError("kept conflicts are the unverified ones")
    text = "\n".join(_texts(b))
    for w in BANNED:
        if w in text:
            raise MarketError("banned wording: " + w)
    if ADDRESS.search(json.dumps(b, ensure_ascii=False)):
        raise MarketError("an address is never stored")
    return True
