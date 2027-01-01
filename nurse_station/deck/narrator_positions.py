"""Checker for play/narrator_positions.json: a fictional narration-craft design (adults only; jealousy named, never acted on; origin in age, gender only changes the words of expectations). Offline."""
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
BANNED = ("女子高", "少女", "未成年", "児童", "中学", "高校生", "性的", "不倫", "愛人", "援助", "年寄り", "おばさん", "おじさん", "ロリ", "男は", "女は", "男だから", "女だから", "男なんて", "女なんて",
          "復讐", "憎", "許さない", "つけ回", "見張", "責め", "今すぐ", "限定", "必ず", "診断", "治療")
ADDRESS = re.compile(r"\S+@\S+")
PAIR_KEYS = {"id", "requested", "older", "younger", "value_seed", "jealousy_seed", "snake_stance", "caricature"}


class PositionsError(ValueError):
    pass


def load(rel="play/narrator_positions.json"):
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


def check(p):
    if p.get("format") != "narrator-positions/1" or p.get("isProvisional") is not True:
        raise PositionsError("not a provisional narrator-positions/1")
    for needle in ("FICTIONAL", "invented ADULT", "not facts about any real man, woman or age group", "named and never acted on", "origin of the feeling is placed in the AGE difference", "two symmetric pairs told in the same tone", "laughs at an arrangement", "no real person or artwork", "Nothing here is sexual"):
        if needle not in p["note"]:
            raise PositionsError("note must state: " + needle)
    if p["adult_only"] is not True:
        raise PositionsError("adults only")
    scan = {k: v for k, v in p.items() if k not in ("note", "guards")}
    scan["snake_stance"] = {k: v for k, v in p["snake_stance"].items() if k != "not"}               # the refusals are named there on purpose
    text = "\n".join(_texts(scan))
    for w in BANNED:
        if w in text:
            raise PositionsError("banned wording: " + w)
    if ADDRESS.search(json.dumps(p, ensure_ascii=False)):
        raise PositionsError("an address is never stored")
    v = p["narration_settings"]["voices"]
    if [x["id"] for x in v] != ["older_voice", "younger_voice", "undecided_voice"] or any(not 1 <= len(x["line"]) <= 60 for x in v):
        raise PositionsError("three voices with short lines")
    if "事前選択なし" not in p["narration_settings"]["rule"] or "休むも選べる" not in p["narration_settings"]["rule"]:
        raise PositionsError("the voice choice has no preselection and a rest")
    pairs = p["pairs"]
    if [x["id"] for x in pairs] != ["older_man_younger_woman", "older_woman_younger_woman", "older_man_younger_man", "older_woman_younger_man"] or [x["requested"] for x in pairs] != [True, True, False, False]:
        raise PositionsError("four pairs: the two requested first, then two symmetric ones")
    lens = []
    for x in pairs:
        if set(x) != PAIR_KEYS:
            raise PositionsError("every pair has the same fields (equal tone)")
        if not (x["older"]["adult"] and x["younger"]["adult"]) or x["older"]["stated_age_band"] != "40代(仮)" or x["younger"]["stated_age_band"] != "20代(仮)":
            raise PositionsError("every person is an adult with a provisional age band")
        if x["jealousy_seed"]["origin"] != "age" or "年齢の差" not in x["jealousy_seed"]["note"]:
            raise PositionsError("jealousy originates in the age difference")
        s = x["snake_stance"]
        if s["acts_on_it"] is not False or s["steps"] != ["熱を感じる", "名前を呼ぶ", "蛇のまま置く(0)", "確かめた日に、木へ(1)"]:
            raise PositionsError("the snake stance names the feeling and never acts on it")
        if "社会が貼る期待" not in x["value_seed"] or "実在の人々の性質ではない" not in x["value_seed"]:
            raise PositionsError("values are narration choices built on expectations, not real traits")
        if "貼られて" not in x["caricature"] or len(x["caricature"]) < 30:
            raise PositionsError("each sketch shows labels stuck on figures")
        lens.append((len(x["value_seed"]), len(x["caricature"]), len(s["line"])))
    for col in range(3):
        vals = [l[col] for l in lens]
        if max(vals) > 1.6 * min(vals):
            raise PositionsError("equal tone: the four pairs are told at similar length")
    sn = p["snake_stance"]
    if set(sn["not"]) != {"追いかける", "探る", "責める", "仕返しする"} or "蛇=0、木=1" not in sn["meaning"]:
        raise PositionsError("the snake stance refuses chasing, probing, blaming and revenge")
    cc = p["caricature_commentary"]
    if len(cc["format"]) != 5 or "休んでもかまいません" not in cc["format"][-1] or cc["claim_status"] != "設定(事実の主張ではない)" or "仕組み" not in cc["stance"] or "悪者にしない" not in cc["stance"]:
        raise PositionsError("the commentary laughs at the arrangement, makes no villain of jealousy, and ends with a rest")
    if len(p["guards"]) != 7:
        raise PositionsError("seven guards")
    return True
