"""Checker and storyboard writer for play/gem_red_animation.json: the long ash-layers animation script centred on gemRed. Offline."""
import json
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
REAL = ("ファーティマ", "ヘシオドス", "ディオクレティアヌス", "ピエール・モンテ", "ウォーホル", "クリムト", "ティツィアーノ")
HARM = ("首吊", "首を吊", "絞首", "縊", "縛り首", "吊るされて死", "血", "死体", "遺体", "悲鳴", "拷問", "虐待", "殺")
SEXUAL = ("露出", "胸", "太もも", "肌を見せ", "セクシー", "官能")
BLAME = ("許さない", "復讐", "憎", "責めたい", "罰を")
PRESSURE = ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "残りわずか", "見逃", "急い")
FILM = ("ポケモン", "サトシ", "ピカチュウ", "ラティ")
MEDICAL = ("治る", "効く", "効果が", "治療", "診断", "処方")


class ScriptError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or NS / "play/gem_red_animation.json").read_text(encoding="utf-8"))


def check(a, stage=None):
    if a.get("format") != "animation-script/1" or a.get("isProvisional") is not True:
        raise ScriptError("not a provisional animation-script/1")
    for needle in ("FICTIONAL adult", "MARIONETTES", "no person is hung, shown hurt or in danger", "not horror", "marked reported and unverified", "no real person speaks", "not travel advice", "nothing is shown that harms an animal", "nothing flashes"):
        if needle not in a["note"]:
            raise ScriptError("note must state: " + needle)
    pr = a["production"]
    if pr["flash"] is not False or pr["reduced_motion"] != "cut" or pr["max_shot_seconds"] > 8 or pr["caption_max_chars"] > 60 or pr["images"] != "code_drawn" or pr["not_for_driving"] is not True or not pr["stop"]:
        raise ScriptError("production limits: flash-free, cut when motion is reduced, shots of at most 8 s, code-drawn, not for driving, a stop")
    p = a["profile"]
    if p["fictional"] is not True or p["adult"] is not True or p["gem"] != "gemRed" or p["id"] != "red":
        raise ScriptError("the profile is a fictional adult, gemRed")
    for need in ("復讐を語らない", "特定の人や職業を責めない"):
        if need not in p["limits"]:
            raise ScriptError("the profile keeps the limits of her sheet")
    if "持ち主のイラストは使わない" not in p["appearance"]["style"]:
        raise ScriptError("the appearance is code-drawn and does not use the owner's artwork")
    if len(p["travel_cards"]) != 6 or not all(c["stop"] and c["card"] and c["question"] for c in p["travel_cards"]):
        raise ScriptError("six travel cards with a stop, a card and a question")
    pj = json.dumps({k: v for k, v in p.items() if k != "limits"}, ensure_ascii=False)          # the limits list names what she refuses
    for w in SEXUAL + BLAME:
        if w in pj:
            raise ScriptError("profile wording: " + w)
    m = a["muses"]
    if [x["id"] for x in m] != ["calliope", "clio", "euterpe", "thalia", "melpomene", "terpsichore", "erato", "polyhymnia", "urania"] or any(x["kind"] != "marionette" or not 1 <= x["line_position"] <= 5 for x in m):
        raise ScriptError("nine Muses, all marionettes, on a five-line staff")
    acts = [x["id"] for x in a["acts"]]
    shots = a["shots"]
    if [s["id"] for s in shots] != ["s%02d" % i for i in range(1, len(shots) + 1)] or len(shots) < 30:
        raise ScriptError("at least 30 numbered shots")
    total = 0
    seen_acts = []
    for s in shots:
        if s["act"] not in acts:
            raise ScriptError("%s: unknown act" % s["id"])
        if not seen_acts or seen_acts[-1] != s["act"]:
            seen_acts.append(s["act"])
        if not 3 <= s["seconds"] <= pr["max_shot_seconds"] or s["flash"] is not False:
            raise ScriptError("%s: 3 to 8 seconds and no flash" % s["id"])
        total += s["seconds"]
        for k in ("camera", "visual", "action", "sound"):
            if not s[k].strip():
                raise ScriptError("%s: %s is required" % (s["id"], k))
        blob = s["visual"] + s["action"]
        if any(w in blob for w in HARM):
            raise ScriptError("%s: nothing harmful is shown" % s["id"])
        if stage is not None and any(c not in stage["claims"] for c in s["claims"]):
            raise ScriptError("%s: cites a claim the stage does not list" % s["id"])
        for l in s["lines"]:
            t = l["text"]
            if l["who"] not in a["speakers"] or not 1 <= len(t) <= pr["caption_max_chars"] or any(c in t for c in "<>@\n"):
                raise ScriptError("%s: bad line" % s["id"])
            if any(r in t for r in REAL) and not (l["who"] == "luna6" and "報告あり・未確認" in t):
                raise ScriptError("%s: a real name outside a reported caption" % s["id"])
            if any(w in t for w in HARM + PRESSURE + FILM + MEDICAL) or (l["who"] == "red" and any(w in t for w in BLAME)):
                raise ScriptError("%s: banned wording" % s["id"])
    if seen_acts != acts:
        raise ScriptError("the acts run in order")
    if total < 200:
        raise ScriptError("a long script: at least 200 seconds")
    factual = [l for s in shots for l in s["lines"] if l["who"] == "luna6" and any(k in l["text"] for k in ("創建", "陥落", "建てられ", "文字", "二胡は", "工尺譜は", "ミューズは九人", "グロテスクの語"))]
    if any("報告あり・未確認" not in l["text"] for l in factual):
        raise ScriptError("every factual caption is marked reported and unverified")
    by_id = {s["id"]: s for s in shots}
    if not any("想像" in l["text"] for s in shots for l in s["lines"]) or "c_erhu_gongche" not in by_id["s23"]["claims"]:
        raise ScriptError("the erhu playing gongche is labelled the story's imagination")
    if "宙づり" not in " ".join(l["text"] for l in by_id["s33"]["lines"]) or "休符" not in " ".join(l["text"] for l in by_id["s33"]["lines"]):
        raise ScriptError("the suspension is a rest, not an ending")
    if shots[-1].get("rest_offer") is not True or shots[-1]["act"] != "wall":
        raise ScriptError("the script ends at a rest camp")
    if "台帳の壁には、まだ一枚も刻めません。" not in " ".join(l["text"] for l in by_id["s36"]["lines"]):
        raise ScriptError("the wall honestly has no verified card yet")
    return True


def runtime(a):
    return sum(s["seconds"] for s in a["shots"])


def storyboard(a):
    check(a)
    sp = a["speakers"]
    sec = runtime(a)
    out = ["# 長いアニメーション台本: %s" % a["title"]["ja"], "", "生成物: `play/gem_red_animation.json` から `python nurse_station/deck/animation_script.py` で作ります。手で直さず、JSON を直してください。",
           "", "全%dカット・約%d分%d秒。動きは、点滅なし。動きを減らす設定では、カットの切り替えだけ。すべてコードで描く。" % (len(a["shots"]), sec // 60, sec % 60), "",
           "## 紅(gemRed)のプロフィール(架空の成人)", ""]
    p = a["profile"]
    out += ["- 名前: %s(%s)" % (p["name"], p["reading"]), "- 役: " + p["role"], "- 姿: " + p["appearance"]["style"] + " / モチーフ: " + "、".join(p["appearance"]["motifs"]), "- 声: " + p["voice"],
            "- 望み: " + "、".join(p["wants"]), "- 恐れ: " + "、".join(p["fears"]), "- 越えない一線: " + "、".join(p["limits"]), "- 技: " + "、".join(p["skills"]), "- 持ち物: " + "、".join(p["kit"]), "- 同行者: " + "、".join(p["companions"]),
            "- 弧: 始め=%s / 途中=%s / 終わり=%s" % (p["arc"]["start"], p["arc"]["middle"], p["arc"]["end"]), "", "旅の札と問い:", ""]
    out += ["- %s: 札「%s」/ 問い「%s」" % (c["stop"], c["card"], c["question"]) for c in p["travel_cards"]]
    out += ["", "## ミューズ(操り人形・五線の弦に音符のように吊る)", "", "| 名 | 受け持ち | 弦の位置 | 飾り |", "|---|---|---|---|"]
    out += ["| %s | %s | %d | %s |" % (m["name"], m["domain"], m["line_position"], m["ornament"]) for m in a["muses"]]
    cur = None
    t = 0
    for s in a["shots"]:
        if s["act"] != cur:
            cur = s["act"]
            out += ["", "## " + [x["label"] for x in a["acts"] if x["id"] == cur][0], "", "| カット | 秒 | 累計 | カメラ | 絵 | 動き | 音 | セリフ・字幕 |", "|---|---|---|---|---|---|---|---|"]
        t += s["seconds"]
        lines = "<br>".join("%s: %s" % (sp[l["who"]], l["text"]) for l in s["lines"]) or "(なし)"
        out.append("| %s | %d | %d:%02d | %s | %s | %s | %s | %s |" % (s["id"], s["seconds"], t // 60, t % 60, s["camera"], s["visual"], s["action"] + ("(休む案内)" if s.get("rest_offer") else ""), s["sound"], lines))
    out += ["", "## 注意", "", "- ミューズは**操り人形**で、操り棒から吊られる。**人が吊るされる描写、傷つく描写、危険な描写はない**。「グロテスク」は、地中の部屋の装飾(grottesche)の意味で、怖さではない。",
            "- 事実は、ルナ6の「報告あり・未確認」の字幕だけ。実在の人物は話さない。場所は中立に呼び、旅の案内ではない。生きものが傷つく描写はない。", "- 二胡が工尺譜を奏でる場面は、物語の想像(未確認)。"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (NS / "deck/gem_red_animation.md").write_text(storyboard(load()), encoding="utf-8")
    print("wrote deck/gem_red_animation.md")
