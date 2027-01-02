"""Checker for play/sonnet_ios_plan.json: the plan for a Sonnet Browser iOS app (design only: nothing is built or signed here). Offline."""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
ADDRESS = re.compile(r"\S+@\S+")
KEYISH = re.compile(r"(sk-[A-Za-z0-9]{10,}|AIza[0-9A-Za-z_-]{20,}|ghp_[A-Za-z0-9]{20,}|[A-Za-z0-9_\-+/=]{40,})")
ROLES = ["owner", "teacher", "assistant", "viewer", "gem_agent"]
FOLDERS = ["courses", "exams", "polls", "shop", "settings", "keys"]
LEVELS = ("none", "read", "write")


class PlanError(ValueError):
    pass


def load(rel="play/sonnet_ios_plan.json"):
    return json.loads((HERE / rel).read_text(encoding="utf-8"))


def check(p):
    if p.get("format") != "sonnet-ios-plan/1" or p.get("isProvisional") is not True:
        raise PlanError("not a provisional sonnet-ios-plan/1")
    for needle in ("DESIGN only", "nothing is built", "signed or published", "no Swift APP was compiled", "No key, token or address is stored", "No third-party", "not a qualification", "no pressure"):
        if needle not in p["note"]:
            raise PlanError("note must state: " + needle)
    a = p["app"]
    if a["platform"] != "iOS" or a["offline_pages"] is not True or a["web_view"] != "WKWebView" or a["canonical_source"] != "ple-harness: sonnet-browser/" or a["stores_personal_data"] is not False:
        raise PlanError("an iOS app that wraps the offline Sonnet Browser pages and stores no personal data")
    od = p["open_decisions"]
    if [d["id"] for d in od] != ["search_engine", "pptx_route", "first_release"] or any(d["chosen"] is not None for d in od) or any(len(d["options"]) < 3 for d in od):
        raise PlanError("three open decisions, at least three options each, nothing chosen for the owner")
    c = p["courses"]
    if c["hours_total"] != 38 or sum(x["hours"] for x in c["items"]) != 38 or len(c["items"]) != 2 or c["qualification"] is not False or c["real_persons"] is not False:
        raise PlanError("two courses that sum to 38 hours and certify nothing")
    if "national exam" not in c["not_affiliated_with"] or "国家試験" not in c["note"]:
        raise PlanError("the courses are not national-exam preparation")
    if p["exam"]["source"] != "play/wig_exam.json" or p["exam"]["real_participants"] is not False or p["exam"]["upload"] is not False:
        raise PlanError("the exam is the invented stylist test, no upload")
    ui = p["ui_design_basics"]
    if len(ui["cards"]) != 8 or any(not x["exercise"] or len(x["exercise"]) > 60 for x in ui["cards"]) or ui["timer"] is not False or ui["score_pressure"] is not False:
        raise PlanError("eight calm design-basics cards with short exercises and no timer")
    au = p["auth"]
    if au["roles"] != ROLES or au["folders"] != FOLDERS or set(au["matrix"]) != set(ROLES):
        raise PlanError("five roles and six folders")
    for r, row in au["matrix"].items():
        if list(row) != FOLDERS or any(v not in LEVELS for v in row.values()):
            raise PlanError("every role has a level for every folder")
    m = au["matrix"]
    if [r for r in ROLES if m[r]["keys"] != "none"] != ["owner"] or m["owner"]["keys"] != "write" or m["gem_agent"]["settings"] != "none" or m["viewer"]["courses"] != "read" or any(m["viewer"][f] == "write" for f in FOLDERS):
        raise PlanError("only the owner touches the keys, gem agents have no settings and viewers only read")
    if au["factors_required"] != 2 or au["sensitive_changes_need_two_factors"] is not True or au["address_slots"] != ["{ADDRESS_A}", "{ADDRESS_B}"] or au["keys"]["stored_in"] != "device keychain, entered by the user" or au["keys"]["in_repo"] is not False or au["keys"]["in_app_bundle"] is not False or au["keys"]["logged"] is not False or au["keys"]["sent_by_the_app"] is not False:
        raise PlanError("two factors, address slots only, keys only in the device keychain and never in the repo, bundle, logs or network")
    d = p["distribution"]
    if d["owner_must_provide"] != ["Apple Developer Program membership", "signing certificates and provisioning", "App Store Connect app record", "privacy policy address", "age-rating answers"] or d["first_route"] != "TestFlight" or d["i_can_sign_or_publish"] is not False:
        raise PlanError("the owner provides the account, the signing and the record; TestFlight first; Claude cannot sign or publish")
    if "no real-money payout" not in d["store_rules_in_mind"] or "digital goods use Apple's purchase system" not in d["store_rules_in_mind"]:
        raise PlanError("store rules in mind")
    ap = p["assets_policy"]
    if ap["third_party_ads_used"] is not False or ap["trademark_statements_copied"] is not False or ap["owner_images_need_use_record"] is not True or ap["sexualized_images_in_the_app"] is not False or ap["code_drawn_only"] is not True:
        raise PlanError("no third-party ads or trademark statements, USE records for the owner's images, nothing sexualized, code-drawn")
    if len(p["not_built"]) != 6 or len(p["guards"]) != 8:
        raise PlanError("six things not built and eight guards")
    blob = json.dumps({k: v for k, v in p.items() if k not in ("note", "guards")}, ensure_ascii=False)
    if ADDRESS.search(blob):
        raise PlanError("an address is never stored")
    if KEYISH.search(json.dumps({k: v for k, v in p.items() if k not in ("note",)}, ensure_ascii=False)):
        raise PlanError("no key-like string")
    for w in ("今すぐ", "限定", "催促", "お会計", "合格を保証", "国家試験に合格", "Marilyn", "マリリン", "IBM", "POP PASS"):
        if w in blob.replace("国家試験", ""):
            raise PlanError("banned wording: " + w)
    return True
