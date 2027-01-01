"""Checker and storyboard writer for deck/deck_plan.json: the 200-click deck plan (chapter 1 written out, 2-8 outlined). Offline."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
KINDS = ("narration", "image_only", "animation", "input", "board", "pair_chat")
INPUT_TYPES = ("click", "reflect", "choice", "board_click", "memo")
PRESSURE = ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "他の人", "残りわずか", "残り時間", "見逃", "急い", "ここだけ", "最後のチャンス")
REAL = ("ティツィアーノ", "クリムト", "ウォーホル", "ヴェサリウス", "ハンター", "ベッリーニ", "ヴェロネーゼ", "バスキア", "華岡青洲")
FILM = ("ポケモン", "サトシ", "ピカチュウ", "ラティ")
BACKDROPS = ("canal_morning", "workshop_court", "archive_hall", "lagoon_night", "card_table", "red_port")


class DeckError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or HERE / "deck_plan.json").read_text(encoding="utf-8"))


def check(p):
    if p.get("format") != "deck-plan/1" or p.get("isProvisional") is not True:
        raise DeckError("not a provisional deck-plan/1")
    for needle in ("Fiction", "no film material", "no pressure", "no input collects personal data", "a stop is always available"):
        if needle not in p["note"]:
            raise DeckError("note must state: " + needle)
    d = p["deck"]
    if d["clicks"] != 200 or d["slide_per_click"] is not True or not d["stop"]:
        raise DeckError("200 clicks, one slide per click, with a stop")
    secs = p["sections"]
    if sum(s["clicks"] for s in secs) != 200 or len(secs) != 8 or [s["id"] for s in secs] != ["ch%d" % i for i in range(1, 9)]:
        raise DeckError("8 sections of clicks summing to 200")
    if [s["act"] for s in secs] != ["ki", "ki", "sho", "sho", "ten", "ten", "ketsu", "ketsu"]:
        raise DeckError("sections must follow ki, sho, ten, ketsu")
    if [s["detail"] for s in secs] != ["detailed"] * 8:
        raise DeckError("all eight chapters are detailed")
    if [i["n"] for i in p["chapter1"]] != list(range(1, 26)):
        raise DeckError("chapter 1 must be clicks 1..25")
    if [i["n"] for i in p["chapter2"]] != list(range(26, 51)):
        raise DeckError("chapter 2 must be clicks 26..50")
    if [i["n"] for i in p["chapter3"]] != list(range(51, 76)):
        raise DeckError("chapter 3 must be clicks 51..75")
    if [i["n"] for i in p["chapter4"]] != list(range(76, 101)):
        raise DeckError("chapter 4 must be clicks 76..100")
    if [i["n"] for i in p["chapter5"]] != list(range(101, 126)):
        raise DeckError("chapter 5 must be clicks 101..125")
    if [i["n"] for i in p["chapter6"]] != list(range(126, 151)):
        raise DeckError("chapter 6 must be clicks 126..150")
    if [i["n"] for i in p["chapter7"]] != list(range(151, 176)):
        raise DeckError("chapter 7 must be clicks 151..175")
    if [i["n"] for i in p["chapter8"]] != list(range(176, 201)):
        raise DeckError("chapter 8 must be clicks 176..200")
    items = p["chapter1"] + p["chapter2"] + p["chapter3"] + p["chapter4"] + p["chapter5"] + p["chapter6"] + p["chapter7"] + p["chapter8"]
    for it in items:
        n = it["n"]
        if it["kind"] not in KINDS or it["speaker"] not in p["characters"] or it["backdrop"] not in BACKDROPS:
            raise DeckError("click %d: bad kind, speaker or backdrop" % n)
        if it["kind"] in ("narration", "input", "board", "pair_chat"):
            t = it["text"]
            if not isinstance(t, str) or not (1 <= len(t) <= 60) or any(c in t for c in "<>@\n") or it["speaker"] == "none":
                raise DeckError("click %d: a spoken line needs a speaker and 1-60 plain characters" % n)
        if it["kind"] in ("image_only", "animation") and (it["text"] is not None or it["speaker"] != "none"):
            raise DeckError("click %d: image-only and animation clicks carry no text" % n)
        if it["kind"] == "image_only" and (it.get("image") not in p["images"] or p["images"][it["image"]]["source"] != "code_drawn"):
            raise DeckError("click %d: images must be code-drawn (owner-supplied pictures need a USE provenance record first)" % n)
        if it["kind"] == "animation":
            a = p["animations"].get(it.get("animation"))
            if not a or a["reducedMotion"] != "cut" or a["flashes"] != 0 or a["durationMs"] > 800:
                raise DeckError("click %d: animation must be known, <=800 ms, flash-free, cut when motion is reduced" % n)
        if it["kind"] not in ("image_only", "animation") and (it.get("image") or it.get("animation")):
            if it.get("image") and (it["image"] not in p["images"] or p["images"][it["image"]]["source"] != "code_drawn"):
                raise DeckError("click %d: images must be code-drawn (owner-supplied pictures need a USE provenance record first)" % n)
            if it.get("animation"):
                a2 = p["animations"].get(it["animation"])
                if not a2 or a2["reducedMotion"] != "cut" or a2["flashes"] != 0 or a2["durationMs"] > 800:
                    raise DeckError("click %d: animation must be known, <=800 ms, flash-free, cut when motion is reduced" % n)
        if it["input"]["type"] not in p["input_types"]:
            raise DeckError("click %d: unknown input type" % n)
        if it["input"]["type"] == "choice":
            o = it["input"]["options"]
            if len(o) != 3 or len({x["id"] for x in o}) != 3 or "rest" not in [x["id"] for x in o] or "preselected" in it["input"]:
                raise DeckError("click %d: a choice has 3 equal options, includes rest, none preselected" % n)
        if it["kind"] == "board" and it["game"] not in p["mini_games"]:
            raise DeckError("click %d: unknown mini game" % n)
        if n % 10 == 0 and not it.get("rest_offer"):
            raise DeckError("click %d: a rest offer at every 10th click" % n)
        if it.get("staging"):
            st = p["styles"].get(it["staging"]["style"])
            if not st or not any("点滅・ちらつきなし" in r for r in st["rules"]) or not any("(創作)" in r for r in st["rules"]):
                raise DeckError("click %d: staging needs a known, flash-free style that labels rumours as fiction" % n)
            if "うわさ" in (it["text"] or "") and "(創作)" not in it["text"]:
                raise DeckError("click %d: a rumour line is labelled (創作)" % n)
        if it.get("weather") and not ("デモ" in (it["text"] or "") or "DEMO" in (it.get("note") or "")):
            raise DeckError("click %d: a weather scene must show DEMO" % n)
    blob = json.dumps(p, ensure_ascii=False)
    for w in PRESSURE:
        if w in blob:
            raise DeckError("pressure wording: " + w)
    gm = p["guards_medical"]
    for it in items:
        for w in gm["banned"]:
            if w in (it["text"] or ""):
                raise DeckError("click %d: no claim of effect, treatment or diagnosis: %s" % (it["n"], w))
    for w in FILM:
        if w in blob:
            raise DeckError("real person or film name: " + w)
    for it in items:
        for w in REAL:
            if w in (it.get("note") or "") or (w in (it["text"] or "") and not (it["speaker"] == "luna6" and "報告あり" in it["text"])):
                raise DeckError("real person or film name outside a reported caption: " + w)
    if items[0]["kind"] != "image_only" or p["chapter1"][-1].get("rest_offer") is not True or p["chapter2"][-1].get("rest_offer") is not True or p["chapter3"][-1].get("rest_offer") is not True or p["chapter4"][-1].get("rest_offer") is not True or p["chapter5"][-1].get("rest_offer") is not True or p["chapter6"][-1].get("rest_offer") is not True or p["chapter6"][0]["kind"] != "image_only" or p["chapter5"][0]["kind"] != "image_only" or p["chapter4"][0]["kind"] != "image_only" or p["chapter2"][0]["kind"] != "image_only" or p["chapter3"][0]["kind"] != "image_only":
        raise DeckError("each detailed chapter opens with a title card and closes with a rest offer")
    _check_ch7(p)
    _check_ch8(p)
    h = p["route_hud"]
    if h["weather"]["slot"]["status"] != "not_integrated" or h["weather"]["slot"]["verified"] is not False or h["weather"]["label"] != "DEMO":
        raise DeckError("the weather provider must stay unintegrated and labelled DEMO")
    if set(h["route"]["states"]) != {"on_course", "resting", "paused"} or "never right or wrong" not in h["route"]["meaning"] or {"off_route", "wrong", "best"} - set(h["route"]["no_state_for"]):
        raise DeckError("route states describe pace and order only, never right or wrong")
    if "not for use while driving" not in h["driving_safety"]:
        raise DeckError("driving safety statement required")
    return True


def _check_ch7(p):
    ch = p["chapter7"]
    plan = json.loads((HERE.parent / "play/ch7_api_plan.json").read_text(encoding="utf-8"))
    if [(i["n"], i["speaker"], i["api"]) for i in ch] != [(c["n"], c["speaker"], c["api"]) for c in plan["clicks"]]:
        raise DeckError("chapter 7: each click carries the API and the speaker of play/ch7_api_plan.json")
    for i in ch:
        if "想定" not in i["text"] or i["kind"] not in ("narration", "input") or i["backdrop"] != "red_port":
            raise DeckError("click %d: an API line says 想定, in the red port" % i["n"])
    if "第7章 いたわり: 赤い港の姿" not in ch[0]["note"] or ch[0]["kind"] != "narration":
        raise DeckError("chapter 7 opens with its title card")
    rounds = [i["n"] for i in ch if i["input"]["type"] == "reflect"]
    if rounds != [155, 160, 165, 170] or any("ナース SUPERGENESIS-xlv の問診 %d/4" % (k + 1) not in ch[n - 151]["input"]["what"] or "答えは保存しない" not in ch[n - 151]["input"]["what"] for k, n in enumerate(rounds)):
        raise DeckError("four nurse interview rounds, answers never saved")
    if [i["n"] for i in ch if i["input"]["type"] == "choice"] != [157, 163, 169] or [i["n"] for i in ch if i["input"]["type"] == "memo"] != [172]:
        raise DeckError("three choices and one memo")
    if [i["n"] for i in ch if i.get("rest_offer")] != [160, 170, 175] or "休んでください" not in ch[-1]["text"]:
        raise DeckError("rest offers at 160, 170 and 175")
    blob = " ".join(i["text"] + (i.get("note") or "") for i in ch)
    for w in ("鍵を入力", "キーを入力", "購入", "売る", "買う", "投資", "@"):
        if w in blob:
            raise DeckError("chapter 7 never asks for a key and never trades: " + w)


def _check_ch8(p):
    ch = p["chapter8"]
    by = {i["n"]: i for i in ch}
    if ch[0]["kind"] != "image_only" or ch[0]["image"] != "ch8_title" or ch[-1]["kind"] != "image_only" or ch[-1]["image"] != "ch8_end" or ch[-1].get("rest_offer") is not True:
        raise DeckError("chapter 8 opens with its title card and closes with a rest card")
    if [i["n"] for i in ch if i.get("rest_offer")] != [180, 190, 200]:
        raise DeckError("rest offers at 180, 190 and 200")
    if {i["speaker"] for i in ch} != {"none", "luna6", "blue", "red", "purple"}:
        raise DeckError("chapter 8 has Luna-6, blue, red and purple")
    blue = [i["n"] for i in ch if i["speaker"] == "blue"]
    red = [i["n"] for i in ch if i["speaker"] == "red"]
    purple = [i["n"] for i in ch if i["speaker"] == "purple"]
    if len(blue) < 5 or len(red) < 4 or len(purple) < 4 or len(blue) <= max(len(red), len(purple)):
        raise DeckError("blue's own problem has the most lines; red and purple are supporting")
    if blue[:2] != [178, 179] or blue[-2:] != [196, 197] or max(blue[:2]) > min(red) or min(blue[-2:]) < max(purple) or not (max(red) < [n for n in blue if n not in (178, 179, 196, 197)][0] < min(purple)):
        raise DeckError("blue's problem opens the chapter and is answered after both supporting stories")
    mails = [i for i in ch if i.get("mail")]
    if [(m["n"], m["mail"]["from"]) for m in mails] != [(181, "red"), (189, "purple")]:
        raise DeckError("two mail cards, red first and purple second")
    for m in mails:
        if m["mail"]["stored"] is not False or not (m["mail"]["to_slot"].startswith("{") and m["mail"]["to_slot"].endswith("}")):
            raise DeckError("a mail card has an empty slot for the address and stores nothing")
    # storytelling order for each supporting gem: the mail, then the 'behind the scenes' line, then their own words
    for first, mail_n, behind_n, who in ((182, 181, 184, "red"), (189, 189, 192, "purple")):
        own = [i["n"] for i in ch if i["speaker"] == who]
        if not (mail_n < behind_n < min(x for x in own if x > behind_n)) or "裏側" not in by[behind_n]["text"] or by[behind_n]["speaker"] != "luna6":
            raise DeckError("%s: the mail first, then the behind-the-scenes line, then her own words" % who)
    if "表向き" not in by[183]["text"] or "表向き" not in by[191]["text"]:
        raise DeckError("each supporting gem first gives the outward side of the mail")
    if by[182]["text"].find("空欄") < 0 or "便りは命令を運ばない" not in by[182]["note"] or "催促: 0回" not in by[181]["note"]:
        raise DeckError("the mails leave the address blank, carry no command and show the reminder count")
    if by[198]["input"]["type"] != "choice" or [o["id"] for o in by[198]["input"]["options"]] != ["report", "blank", "rest"] or by[199]["input"]["type"] != "memo":
        raise DeckError("a three-way choice with rest and an optional memo")
    blob = " ".join((i["text"] or "") + (i.get("note") or "") for i in ch)
    for w in ("復讐", "憎", "許さない", "責め", "つけ回", "見張", "診断", "病気", "@", "icloud", "mail.com", "mail.online"):
        if w in blob:
            raise DeckError("chapter 8: banned wording: " + w)
    if "蛇のまま" not in by[197]["text"] or "報告" not in by[197]["text"] or "まだ一枚も刻めていません" not in by[178]["text"]:
        raise DeckError("blue's problem is the empty wall and the honest 'reported' card")


def _rows(p, chapter):
    ch = p["characters"]
    res = []
    for it in chapter:
        screen = ["背景: " + it["backdrop"]]
        if it.get("image"):
            screen.append(("画像のみ: " if it["kind"] == "image_only" else "画像: ") + it["image"])
        if it.get("animation"):
            a = p["animations"][it["animation"]]
            screen.append("動き: %s(%dms、%s)" % (it["animation"], a["durationMs"], a["description"]))
        if it.get("game"):
            screen.append("札あそび: " + it["game"])
        if it.get("staging"):
            screen.append("演出(%s): %s" % (it["staging"]["style"], "、".join(it["staging"]["elements"])))
        if it.get("weather"):
            screen.append("天気(DEMO表示)")
        if it.get("note"):
            screen.append(it["note"])
        if it.get("rest_offer"):
            screen.append("休む案内を出す")
        inp = it["input"]["what"]
        if it["input"]["type"] == "choice":
            inp += ": " + " / ".join(o["label"] for o in it["input"]["options"])
        res.append("| %d | %s | %s | %s | %s | %s |" % (it["n"], it["kind"], ch[it["speaker"]], it["text"] or "(なし)", "<br>".join(screen), inp))
    return res


HEAD = ["", "| クリック | 種別 | 話者 | 台本(セリフ) | 脚本(画面・動き) | ユーザーの入力 |", "|---|---|---|---|---|---|"]


def storyboard(p):
    check(p)
    out = ["# 台本と脚本: 第1章「碧の語り」(1〜25)、第2章「出どころを問う」(26〜50)、第3章「工房の分業」(51〜75)、第4章「札遊び」(76〜100)、第5章「紅との出会い」(101〜125)、第6章「客人の比較」(126〜150)、第7章「いたわり: 赤い港の姿」(151〜175)、第8章「札を並べる: 今夜はここまで」(176〜200)", "",
           "生成物: `deck/deck_plan.json` から `python nurse_station/deck/deck_plan.py` で作ります。手で直さず、JSON を直してください。"]
    for title, chapter in (("## 第1章 碧の語り", p["chapter1"]), ("## 第2章 出どころを問う: 札と台帳", p["chapter2"]), ("## 第3章 工房の分業: 手が連なる", p["chapter3"]), ("## 第4章 札遊び: 修道士と四匹の猫", p["chapter4"]), ("## 第5章 紅との出会い", p["chapter5"]), ("## 第6章 客人の比較: 体を見る流儀", p["chapter6"]), ("## 第7章 いたわり: 赤い港の姿", p["chapter7"]), ("## 第8章 札を並べる: 今夜はここまで", p["chapter8"])):
        out += ["", title] + HEAD + _rows(p, chapter)
    h = p["route_hud"]
    out += ["", "## ルート表示と天気(ドライバー=利用者、ナビゲーター=ルナ6)", "", "- ドライバー: " + h["roles"]["driver"], "- ナビゲーター: " + h["roles"]["navigator"], "- 道のり: " + h["route"]["meaning"],
            "- 表示する状態: " + ", ".join(h["route"]["states"]) + "(正しさや優劣の状態は持たない)", "- 天気の枠: " + h["weather"]["slot"]["named_by_owner"] + "(未連携・未確認)。" + h["weather"]["rule"], "- 安全: " + h["driving_safety"]]
    out += ["", "## 入力の種類", ""] + ["- `%s`: %s" % (k, v) for k, v in p["input_types"].items()]
    out += ["", "## 動き(すべて 0.8 秒以内・点滅なし・動きを減らす設定では切り替えのみ)", ""] + ["- `%s`: %s(%dms)" % (k, v["description"], v["durationMs"]) for k, v in p["animations"].items()]
    out += ["", "## 札あそび", ""] + ["- `%s`: %s" % (k, " / ".join(v["rules"])) for k, v in p["mini_games"].items()]
    out += ["", "## Keynote / PowerPoint", "", p["keynote"]["hint"], ""]
    return "\n".join(out)


if __name__ == "__main__":
    (HERE / "storyboard.md").write_text(storyboard(load()), encoding="utf-8")
    print("wrote storyboard.md")
