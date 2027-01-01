"""Checker for play/cs2_tables.json: provisional research tables tied to ledger claims. Offline."""
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
BANNED = ("殺", "血", "死", "残虐", "倒す", "撃ち殺", "今すぐ", "限定", "必ず勝", "稼げ", "おすすめの感度", "この設定にしよう")
ADDRESS = re.compile(r"\S+@\S+")
REAL = ("s1mple", "NiKo", "ZywOo", "ドナルド", "シマ")
GEMS = ["gemRed", "gemBlue", "gemGreen", "gemYellow", "gemPurple"]


class TablesError(ValueError):
    pass


def load(rel="play/cs2_tables.json"):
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


def check(t, ledger):
    if t.get("format") != "cs2-tables/1" or t.get("isProvisional") is not True:
        raise TablesError("not a provisional cs2-tables/1")
    for needle in ("NOT opened", "none verified", "provisional (仮)", "kids' iOS scene", "FICTIONAL teaching personas", "No real person is named", "nothing is a medical claim"):
        if needle not in t["note"]:
            raise TablesError("note must state: " + needle)
    status = {c["id"]: c["status"] for c in ledger["claims"]}
    text = "\n".join(_texts({k: v for k, v in t.items() if k != "note"}))
    for w in BANNED + REAL:
        if w in text:
            raise TablesError("banned wording: " + w)
    if ADDRESS.search(text):
        raise TablesError("an address is never stored")
    def cited(ids, expect=None):
        if not ids or any(i not in status for i in ids):
            raise TablesError("every row cites ledger claims that exist")
        if any(status[i] == "verified" for i in ids):
            raise TablesError("nothing is verified yet: update the note and the rows together")
        if expect is not None and any(status[i] != expect for i in ids):
            raise TablesError("the row status must match its claim")
    for m in t["market"]:
        if m["provisional"] is not True:
            raise TablesError("every number is provisional")
        cited(m["claims"], m["status"])
    if [g["gem"] for g in t["gems"]] != GEMS:
        raise TablesError("five gems in order")
    for g in t["gems"]:
        cited(g["claims"])
        if not (g["role"] and g["style"] and g["weapon_kinds"] and g["lesson"] and g["input_note"]):
            raise TablesError("each gem has role, style, weapon kinds, input note and lesson")
    if [g.get("proposed_new", False) for g in t["gems"]] != [False, False, False, True, True]:
        raise TablesError("only gemYellow and gemPurple are proposed as new")
    w = t["weapons"]
    if [c["id"] for c in w["categories"]] != ["pistol", "rifle", "smg", "heavy"] or [c["id"] for c in w["economy_rounds"]] != ["full", "half", "eco", "anti_eco"] or "ゲームの中の道具の分類" not in w["caution"]:
        raise TablesError("in-game weapon categories and economy rounds only")
    if re.search(r"[0-9]+\s*(ドル|\$|円)", json.dumps(w, ensure_ascii=False)):
        raise TablesError("no prices in the weapon table")
    cited(w["claims"])
    ids = [d["id"] for d in t["input"]["devices"]]
    if ids != ["mouse", "keyboard", "controller", "tournament_rules"]:
        raise TablesError("input devices")
    for d in t["input"]["devices"]:
        cited(d["claims"], d.get("status"))
    if "手を休める" not in t["input"]["child_note"] or "すすめない" not in t["input"]["child_note"]:
        raise TablesError("the child note puts rest first and recommends no settings")
    if len(t["expansion"]) < 4:
        raise TablesError("expansion list")
    return True
