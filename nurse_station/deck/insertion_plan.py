"""Checker for play/insertion_plan.json: where Bellini, Hanaoka and the cinema mood go in the deck, with guards (no recipe or dose, no injury, reported-and-dramatized labels)."""
import json
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
REAL = ("華岡青洲", "青洲", "ベッリーニ", "ティツィアーノ", "ジョルジョーネ", "有吉佐和子", "Hanaoka", "Bellini", "Titian", "Giorgione")
DANGEROUS = ("mg", "グラム", "配合", "分量", "作り方", "調合", "煎じ", "チョウセンアサガオ", "マンダラゲ", "ダチュラ", "datura", "血", "死んだ", "失明した", "痛がる")
PRESSURE = ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "残りわずか", "見逃", "急い")


class PlanError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or NS / "play/insertion_plan.json").read_text(encoding="utf-8"))


def check(p, stage=None, deck=None):
    if p.get("format") != "insertion-plan/1" or p.get("isProvisional") is not True:
        raise PlanError("not a provisional insertion-plan/1")
    for needle in ("was not opened or quoted", "SUBJECTS", "reported and dramatized", "No recipe, dose", "No injury is depicted", "mood only"):
        if needle not in p["note"]:
            raise PlanError("note must state: " + needle)
    ids = [i["id"] for i in p["items"]]
    if ids != ["bellini", "hanaoka", "coin_locker_cinema"]:
        raise PlanError("items are bellini, hanaoka, coin_locker_cinema")
    chapters = {"ch%d" % n for n in range(1, 9)} if deck is None else {s["id"] for s in deck["sections"]}
    for it in p["items"]:
        if it["chapter"] not in chapters or it["speaks"] is not False or "owner decides" not in it["status"] and "owner describes" not in it["status"]:
            raise PlanError("item %s: a chapter, no speaking role, and a decision left to the owner" % it["id"])
        if stage is not None and any(c not in stage["claims"] for c in it["claims"]):
            raise PlanError("item %s cites a claim the stage does not list" % it["id"])
        if it["kind"] == "mood" and it["claims"]:
            raise PlanError("a mood carries no historical claim")
        if it.get("stand_in") and it["stand_in"] not in ("orso", "isha"):
            raise PlanError("unknown stand-in")
        if it.get("cyber_stand_in") and it["cyber_stand_in"] not in p["personas"]:
            raise PlanError("the cyber stand-in must be a listed persona")
    for pid, q in p["personas"].items():
        if q["fictional"] is not True or any(r in pid + q["name"] + q["role"] for r in REAL) or not q["analog_note"].strip():
            raise PlanError("personas are fictional, unnamed after real people, and state their function")
    sc = p["scene"]
    if not 4 <= len(sc["lines"]) <= 10 or sc["lines"][0]["who"] != "luna6" or "報告あり・未確認" not in sc["lines"][0]["text"] or sc["lines"][-1]["who"] != "luna6":
        raise PlanError("the scene opens with a 'reported, unverified' caption and ends with the narrator")
    for l in sc["lines"]:
        if l["who"] not in p["personas"] or not 1 <= len(l["text"]) <= 70 or any(c in l["text"] for c in "<>@\n"):
            raise PlanError("bad line")
        if any(r in l["text"] for r in REAL):
            raise PlanError("a scene line names a real person")
    blob = json.dumps(sc, ensure_ascii=False)
    for w in DANGEROUS:
        if w in blob:
            raise PlanError("dangerous detail: " + w)
    for w in PRESSURE:
        if w in blob:
            raise PlanError("pressure wording: " + w)
    if stage is not None and any(c not in stage["claims"] for c in sc["claims"]):
        raise PlanError("the scene cites a claim the stage does not list")
    if not any("小説" in l["text"] for l in sc["lines"]):
        raise PlanError("the scene must say the family story is tied to a novel")
    if len(p["guards"]) < 5 or not any("recipe" in g for g in p["guards"]) or not any("injury" in g for g in p["guards"]):
        raise PlanError("guards required")
    need = {c["finding"] for c in p["corrections"]}
    if len(p["corrections"]) != 4 or not any("Aichi" in f for f in need) or not any("novel" in f for f in need):
        raise PlanError("the four corrections are required")
    v = p.get("cyber_variant_outline")
    if v is not None and (v["stand_in"] not in p["personas"] or "no harm is shown" not in v["rule"] or any(r in json.dumps(v, ensure_ascii=False) for r in REAL)):
        raise PlanError("the cyber variant names a listed persona, shows no harm and names no real person")
    if p["layer"]["id"] != "D_consent_and_experiment" or "owner decides" not in p["layer"]["note"]:
        raise PlanError("the fourth layer stays a proposal")
    return True
