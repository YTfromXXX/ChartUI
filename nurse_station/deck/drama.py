"""Checker for play/red_istanbul_drama.json: an original, fictional play (no reproduction of any work, no sexual act or violence on stage). Offline."""
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
SEXUAL = ("ソープ", "売春", "性行為", "裸", "露出", "官能", "セックス", "体を売", "客を取")
VIOLENT = ("殺", "暴行", "血", "刺", "殴", "死体", "拷問")
MEDICAL = ("治る", "治療", "診断", "処方", "薬を", "効く", "病名")
PRESSURE = ("今すぐ", "限定", "至急", "後悔", "見逃", "急い")
REAL = ("シャファク", "Shafak", "パムク", "Pamuk", "アタテュルク", "エルドアン")
ADDRESS = re.compile(r"\S+@\S+")


class DramaError(ValueError):
    pass


def load(rel="play/red_istanbul_drama.json"):
    return json.loads((NS / rel).read_text(encoding="utf-8"))


def check(d):
    if d.get("format") != "drama/1" or d.get("isProvisional") is not True:
        raise DramaError("not a provisional drama/1")
    for needle in ("ORIGINAL play", "does not reproduce", "All characters are fictional", "OFF STAGE", "no sexual act, no violence and no medical detail", "comfort, not treatment or advice", "labelled so"):
        if needle not in d["note"]:
            raise DramaError("note must state: " + needle)
    if [a["id"] for a in d["acts"]] != ["a1", "a2", "a3", "a4", "a5"]:
        raise DramaError("five acts")
    blob = json.dumps({k: v for k, v in d.items() if k not in ("note", "guards", "provenance")}, ensure_ascii=False)
    for w in SEXUAL + VIOLENT + MEDICAL + PRESSURE + REAL:
        if w in blob:
            raise DramaError("banned wording: " + w)
    if ADDRESS.search(blob):
        raise DramaError("an address is never stored")
    for a in d["acts"]:
        if not a["label"].startswith("(創作"):
            raise DramaError("every act is labelled as fiction")
        for l in a["lines"]:
            if l["who"] not in d["speakers"] or not 1 <= len(l["text"]) <= 60 or any(c in l["text"] for c in "<>@\n"):
                raise DramaError("a spoken line needs a known speaker and 1-60 plain characters")
            if "dir" in l and len(l["dir"]) > 60:
                raise DramaError("a short stage direction")
    a3 = d["acts"][2]
    txt3 = " ".join(l["text"] for l in a3["lines"])
    if "想像" not in a3["label"] or "ここから先は、ギュルの想像です" not in txt3 or "(声)" not in txt3:
        raise DramaError("the meeting at the grave is labelled as imagination")
    c4 = d["acts"][3]
    ct = " ".join(l["text"] + l.get("dir", "") for l in c4["lines"])
    if "赤いハイヒール" not in c4["title"] or "青いナース" not in c4["title"] or "想像" not in c4["label"] or "赤" not in ct or "青" not in ct or "紫" not in ct:
        raise DramaError("the climax brings the red heels and the blue nurse together under a violet sky")
    if not {"gul_young", "neslin", "gul", "luna6"} <= {l["who"] for l in c4["lines"]} or "点滅なし" not in json.dumps(c4, ensure_ascii=False) or "靴を脱ぎ" not in ct or "静けさ" not in ct:
        raise DramaError("the climax: both personas speak, the heat is set down, the colour change is slow and flash-free")
    a4 = d["acts"][4]
    if not any("揺れ" in l["text"] for l in a4["lines"]) or "点滅なし" not in json.dumps(a4, ensure_ascii=False):
        raise DramaError("the trees sway far away, flash-free")
    if "休んでもかまいません" not in a4["lines"][-1]["text"] or a4["lines"][-1]["who"] != "luna6":
        raise DramaError("the play ends with a rest offer from the narrator")
    if not any(l["who"] in ("neslin", "dila") for l in d["acts"][0]["lines"]) or not any("名前" in l["text"] for l in d["acts"][0]["lines"]):
        raise DramaError("the nurses comfort and the women are called by name")
    pv = d["provenance"]
    if pv["based_on_it"] is not False or pv["quoted"] is not False or pv["claims"] != ["C94"] or "nobody is identified" not in pv["photo"]:
        raise DramaError("provenance: not based on, not quoted, no one identified from a photo")
    if len(d["guards"]) != 6:
        raise DramaError("six guards")
    return True
