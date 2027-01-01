"""Checker for play/fabrica_plan.json: a provisional design plan (content, stages, app, operations) with no money claims, no addresses and no personal data. Offline."""
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
BANNED = ("出金用", "換金", "現金化", "利回り", "配当", "稼げ", "儲か", "今すぐ", "限定", "公開中", "提供中", "リリース済")
MONEY = re.compile(r"[0-9０-９]+\s*(円|％|%|万人|億|ドル)")
ADDRESS = re.compile(r"\S+@\S+")
SLOT = re.compile(r"^\{[A-Z_]+\}$")


class FabricaError(ValueError):
    pass


def load(rel="play/fabrica_plan.json"):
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


def check(p, taxonomy=None):
    if p.get("format") != "fabrica-plan/1" or p.get("isProvisional") is not True:
        raise FabricaError("not a provisional fabrica-plan/1")
    for needle in ("PROVISIONAL", "never presented as money, credit or anything that can be withdrawn", "PLANNED only", "only as empty slots", "all-ages", "no personal data"):
        if needle not in p["note"]:
            raise FabricaError("note must state: " + needle)
    text = "\n".join(_texts({k: v for k, v in p.items() if k != "figures"}))
    for w in BANNED:
        if w in text.replace("出金や換金はない", ""):
            raise FabricaError("banned wording: " + w)
    if MONEY.search(text):
        raise FabricaError("a figure with a money or market unit in prose")
    if ADDRESS.search(json.dumps(p, ensure_ascii=False)):
        raise FabricaError("an address is never stored")
    if not p["figures"] or any(f["status"] != "仮" for f in p["figures"]):
        raise FabricaError("every figure is provisional (仮)")
    pl = p["platforms"]
    if [x["id"] for x in pl] != ["new_age", "windows", "android", "ios"] or any(x["status"] != "計画中" for x in pl):
        raise FabricaError("four platforms, all planned")
    pt = p["points"]
    if pt["withdrawable"] is not False or pt["exchangeable_for_money"] is not False or "出金や換金はない" not in pt["note"]:
        raise FabricaError("points cannot be withdrawn or exchanged")
    c, s, a, o = (p["layers"][k] for k in ("content", "stages", "app", "operations"))
    if c["real_persons_data"] is not False or c["fictional_only"] is not True:
        raise FabricaError("content is fictional only")
    if s["self_chosen"] is not True or s["collects_personal_data"] is not False or s["asks_age"] is not False or len(s["labels"]) != 3:
        raise FabricaError("stages are self-chosen labels and collect nothing")
    if a["all_ages"] is not True or a["sexual_content"] is not False or a["status"] != "計画中" or a["characters"]["heroines"]["age"] != "unspecified_or_adult":
        raise FabricaError("the app is all-ages, planned, with heroines unspecified or adult")
    b = a["characters"]["boy"]
    if not (b["chooses_to_join"] and b["can_decline"] and b["rest_button"] and b["no_pressure"]) or "断る場面" not in a["scenes"] or "休む場面" not in a["scenes"]:
        raise FabricaError("the boy chooses, can decline and rest")
    if o["simulation_only"] is not True or o["touches_real_servers"] is not False:
        raise FabricaError("operations are simulation only")
    m = p["mail"]
    if not all(SLOT.match(x) for v in m["slots"].values() for x in v) or set(m["slots"]) != {"gemRed", "gemBlue", "gemGreen"}:
        raise FabricaError("mail appears only as empty slots")
    if not {"mail carries no commands", "the gems read and draft, they never execute"} <= set(m["rules"]):
        raise FabricaError("mail rules")
    g = p["gems"]["gemGreen"]
    if g["departments"] != ["study-labs-forms"]:
        raise FabricaError("gemGreen keeps study-labs-forms only")
    if taxonomy is not None and not any("study-labs-forms" in cl["departments"] for cl in taxonomy["classes"].values()):
        raise FabricaError("study-labs-forms must exist in the taxonomy")
    if len(p["round"]["steps"]) != 4 or len(p["open_decisions"]) != 3:
        raise FabricaError("round steps and open decisions")
    return True
