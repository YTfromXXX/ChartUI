"""Checker and walker for play/red_istanbul_walk.json (a free walk in a fictional red Istanbul) and play/cinema_plan.json (titles and content notes only). Offline."""
import json
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
BANNED_FAITH = ("異教徒", "邪教", "不信心", "異端者", "邪悪な宗教")
HARM = ("殺", "刺", "殴", "つけ回", "後をつけ", "盗み見", "復讐", "許さない", "憎", "血", "死体")
SEXUAL = ("露出", "胸", "太もも", "セクシー", "官能")
PRESSURE = ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "残りわずか", "見逃", "急い")
REAL = ("ハネケ", "マッケイ", "ギブスン", "ギブソン", "アンダーソン", "アダム", "ミヒャエル", "ポール")
WORKS = ("ケース", "ウォールストリート", "ダーク", "マーク・ウォールバーグ", "バート・レイノルズ")


class WalkError(ValueError):
    pass


def load(rel="play/red_istanbul_walk.json"):
    return json.loads((NS / rel).read_text(encoding="utf-8"))


def check_walk(w):
    if w.get("format") != "red-walk/1" or w.get("isProvisional") is not True:
        raise WalkError("not a provisional red-walk/1")
    for needle in ("FREE WALK", "a rest is always offered", "JEALOUSY", "does not follow, confront or harm anyone", "same or the opposite sex", "never attached to any religion", "Nothing here is travel advice", "no real person speaks"):
        if needle not in w["note"]:
            raise WalkError("note must state: " + needle)
    rv = w["rival_variants"]
    if set(rv) != {"unspecified", "he", "she"} or any(not v for v in rv.values()):
        raise WalkError("three rival wordings")
    places = w["places"]
    if set(places) != {"market", "tea_house", "alley", "ferry", "cellar", "roof"} or w["start"] != "market":
        raise WalkError("six places starting at the market")
    blob = json.dumps(places, ensure_ascii=False)
    for word in BANNED_FAITH + HARM + SEXUAL + PRESSURE + REAL + WORKS:
        if word in blob:
            raise WalkError("banned wording: " + word)
    for pid, p in places.items():
        lines = p["lines"]
        if not 2 <= len(lines) <= 5 or any(l["who"] not in w["speakers"] or not 1 <= len(l["text"].replace("{rival}", "あの男の人")) <= 60 or any(c in l["text"] for c in "<>@\n") for l in lines):
            raise WalkError("bad lines in " + pid)
        if p.get("ending") and lines[-1]["who"] != "luna6":
            raise WalkError("the ending is the narrator's")
    j = places["tea_house"]
    txt = " ".join(l["text"] for l in j["lines"])
    if j.get("jealousy") is not True or "{rival}" not in txt or "追いかけない" not in txt or "名前を呼べる" not in txt:
        raise WalkError("the jealousy scene names the feeling and does not follow anyone")
    if "グロテスク" in " ".join(l["text"] for pid in places for l in places[pid]["lines"] if pid != "alley"):
        raise WalkError("the grotesque appears only as the alley's bright ornament")
    al = " ".join(l["text"] for l in places["alley"]["lines"])
    if "明るい" not in al or "埋まっていた色" not in al:
        raise WalkError("the grotesque is bright ornament")
    if not places["roof"].get("ending") or w["min_places_before_roof"] < 3 or not w["rest"]:
        raise WalkError("a roof ending after at least three places, with a rest")
    return True


def walk(w, order, rival="unspecified", rest_after=None):
    """Return the lines of a free walk: the listener chooses `order` (places other than the roof); the roof comes last after at least `min_places_before_roof` places.
    `rest_after` stops the walk early after that many places (a rest is always allowed)."""
    check_walk(w)
    if rival not in w["rival_variants"]:
        raise WalkError("unknown rival wording")
    if len(set(order)) != len(order) or any(p not in w["places"] or p == "roof" for p in order):
        raise WalkError("each place once, never the roof by choice")
    seq = [w["start"]] + [p for p in order if p != w["start"]]
    out = []
    for n, pid in enumerate(seq, 1):
        out.append((pid, [(l["who"], l["text"].replace("{rival}", w["rival_variants"][rival])) for l in w["places"][pid]["lines"]]))
        if rest_after is not None and n >= rest_after:
            return out, "rested"
    if len(seq) < w["min_places_before_roof"]:
        return out, "keep_walking"
    out.append(("roof", [(l["who"], l["text"]) for l in w["places"]["roof"]["lines"]]))
    return out, "ended"


def check_cinema(c, stage=None):
    if c.get("format") != "cinema-plan/1" or c.get("isProvisional") is not True:
        raise WalkError("not a provisional cinema-plan/1")
    for needle in ("TITLES and content notes only", "NOVEL, not a film", "never 'acts out' a work", "owner's own adult choice", "not travel advice"):
        if needle not in c["note"]:
            raise WalkError("note must state: " + needle)
    st = c["stations"]
    if [s["id"] for s in st] != c["order"] or c["order"] != ["casablanca", "agadir", "marrakech", "fez"]:
        raise WalkError("four stations in the owner's order")
    for s in st:
        if s["kind"] not in ("film", "novel") or (s["id"] == "fez") != (s["kind"] == "novel"):
            raise WalkError("Neuromancer is a novel and the others are films")
        if stage is not None and any(x not in stage["claims"] for x in s["claims"]):
            raise WalkError("a station cites a claim the stage does not list")
        if not 2 <= len(s["lines"]) <= 4 or any(not 1 <= len(l["text"]) <= 60 for l in s["lines"]):
            raise WalkError("station lines")
        text = " ".join(l["text"] for l in s["lines"])
        for bad in HARM + SEXUAL + PRESSURE + REAL + WORKS:
            if bad in text:
                raise WalkError("banned wording in a station: " + bad)
        if s["id"] in ("agadir", "marrakech") and "何も描かない" not in s["content_note"]:
            raise WalkError("adult-rated titles carry a content note and nothing of them is depicted")
    if "暗いまま" not in " ".join(l["text"] for l in st[1]["lines"]) or "場面は、出しません" not in " ".join(l["text"] for l in st[2]["lines"]):
        raise WalkError("gemRed may leave a screen dark and no scene is shown")
    if len(c["never"]) < 4:
        raise WalkError("guards required")
    return True
