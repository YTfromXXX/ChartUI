"""Checker for play/istanbul_scenes.json: two fictional scenes for the Istanbul port, with reported captions and no culprit named."""
import json
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
REAL = ("ディオクレティアヌス", "コンスタンティヌス", "ムラト", "メフメト", "パムク", "ドゥルーズ", "ガタリ", "ユスティニアヌス", "バシリスクス")
NOVEL_NAMES = ("エニシテ", "シェキュレ", "エステル", "オスマン親方", "ブラック", "オリーブ", "コウノトリ")
FILM = ("ポケモン", "サトシ", "ピカチュウ", "ラティ")
CULPRIT = ("が火をつけ", "が焼いた", "が燃やした", "の仕業", "犯人は")
PRESSURE = ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "残りわずか", "見逃", "急い")
GRAPHIC = ("血", "死体", "遺体", "悲鳴", "焼け死")


class IstanbulError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or NS / "play/istanbul_scenes.json").read_text(encoding="utf-8"))


def check(v, stage=None):
    if v.get("format") != "istanbul-scenes/1" or v.get("isProvisional") is not True:
        raise IstanbulError("not a provisional istanbul-scenes/1")
    for needle in ("FICTIONAL", "MOOD", "no character, plot line or passage", "no culprit is named", "is NOT made", "Nothing graphic"):
        if needle not in v["note"]:
            raise IstanbulError("note must state: " + needle)
    for pid, p in v["personas"].items():
        spoken = pid + p["name"] + p["role"]
        if p["fictional"] is not True or not p["analog_note"].strip() or any(r in spoken for r in REAL + NOVEL_NAMES):
            raise IstanbulError("personas are fictional, invented (not a real person or a novel's character) and state their function")
    if [s["id"] for s in v["scenes"]] != ["miniature_workshop", "ash_layers"]:
        raise IstanbulError("two scenes in order")
    for s in v["scenes"]:
        lines = s["lines"]
        if not 4 <= len(lines) <= 10 or lines[-1]["who"] != "luna6" or lines[0]["who"] != "luna6":
            raise IstanbulError("a scene opens and ends with the narrator")
        if stage is not None and any(c not in stage["claims"] for c in s["claims"]):
            raise IstanbulError("a scene cites a claim the stage does not list")
        for l in lines:
            t = l["text"]
            if l["who"] not in v["personas"] or not 1 <= len(t) <= 70 or any(c in t for c in "<>@\n"):
                raise IstanbulError("bad line in " + s["id"])
            if any(r in t for r in REAL) and not (l["who"] == "luna6" and ("報告あり・未確認" in t)):
                raise IstanbulError("a real name appears outside a reported caption")
            if any(g in t for g in GRAPHIC):
                raise IstanbulError("nothing graphic")
    blob = json.dumps(v["scenes"], ensure_ascii=False)
    for w in FILM + PRESSURE + CULPRIT + NOVEL_NAMES:
        if w in blob:
            raise IstanbulError("banned wording: " + w)
    gap = [l["text"] for l in v["scenes"][1]["lines"] if "見つかっていません" in l["text"]]
    if not gap or "アレクサンドリアの図書館を焼いた" not in gap[0]:
        raise IstanbulError("the scene states that no source shows the library was burned by Diocletian")
    if "proposal" not in v["insert"]["status"]:
        raise IstanbulError("the insertion stays a proposal")
    return True
