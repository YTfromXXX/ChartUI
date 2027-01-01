"""Checker for play/gem_purple_profile.json: a fictional character profile with title-only favourites. Offline."""
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
BANNED = ("今すぐ", "限定", "必ず", "後悔", "見逃", "つけ回", "後をつけ", "盗み見", "治る", "診断", "投資すべき", "買うべき")
ADDRESS = re.compile(r"\S+@\S+")


class ProfileError(ValueError):
    pass


def load(rel="play/gem_purple_profile.json"):
    return json.loads((NS / rel).read_text(encoding="utf-8"))


def check(p, ledger=None):
    if p.get("format") != "gem-profile/1" or p.get("isProvisional") is not True:
        raise ProfileError("not a provisional gem-profile/1")
    for needle in ("FICTIONAL adult", "resembles no real person", "TITLE, YEAR and CREATOR only", "NOT checked by any search", "no affiliation is claimed", "never follows or watches any real person"):
        if needle not in p["note"]:
            raise ProfileError("note must state: " + needle)
    if p["fictional"] is not True or p["adult"] is not True or p["canExecute"] is not False or p["look"]["drawn_by"] != "code" or "顔は描かない" not in p["look"]["note"]:
        raise ProfileError("fictional adult, cannot act, code-drawn, no face")
    t = p["look"]["tattoo"]
    if t["drawn_by"] != "code" or t["segments"] != 15 or t["svg"] != "play/gem_purple_back.svg" or "後ろ姿の下絵" not in t["visible_when"] or "表さない" not in t["meaning_note"] or len(t["guards"]) != 3:
        raise ProfileError("the tattoo is a code-drawn design sheet with 15 segments, shown from behind only, representing no real group")
    if "百足龍" not in t["motif"] or "背骨に沿う" not in t["placement"]:
        raise ProfileError("the tattoo is a centipede-like dragon along the spine")
    if not any("節" in x for x in p["strengths"]) or len(p["strengths"]) != 4:
        raise ProfileError("strengths name the segment-by-segment reading")
    films, manga = p["favorites"]["films"], p["favorites"]["manga"]
    if len(films) != 3 or len(manga) != 3 or "確かめていない" not in p["favorites"]["caveat"]:
        raise ProfileError("three films and three manga with the caveat")
    for w in films + manga:
        if not w["title"] or not w["creator"] or not w["why"] or len(w["why"]) > 60:
            raise ProfileError("each favourite has a title, a creator and a short reason")
        if w["year"] is not None and not 1900 <= w["year"] <= 2027:
            raise ProfileError("a plausible year")
    if sum(1 for w in manga if w["year"] is None and w["creator"] == "(架空)") != 1:
        raise ProfileError("exactly one favourite is marked as an invented title")
    scan = {k: v for k, v in p.items() if k not in ("note", "limits")}
    scan["favorites"] = {k: [{f: v for f, v in w.items() if f not in ("creator",)} for w in (films if k == "films" else manga)] for k in ("films", "manga")}
    blob = json.dumps(scan, ensure_ascii=False)
    for w in BANNED:
        if w in blob:
            raise ProfileError("banned wording: " + w)
    if ADDRESS.search(json.dumps(p, ensure_ascii=False)):
        raise ProfileError("an address is never stored")
    if len(p["limits"]) != 5 or set(p["relations"]) != {"gemRed", "gemBlue", "gemGreen", "gemYellow"} or "休んでもかまいません" not in p["rest"]:
        raise ProfileError("limits, relations and a rest")
    if ledger is not None:
        status = {c["id"]: c["status"] for c in ledger["claims"]}
        if any(c not in status or status[c] == "verified" for c in p["knowledge_branch"]["claims"]):
            raise ProfileError("branch claims exist and none is verified")
    return True
