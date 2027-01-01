"""Checker and storyboard writer for deck/deck_plan.json: the 200-click deck plan (chapter 1 written out, 2-8 outlined). Offline."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
KINDS = ("narration", "image_only", "animation", "input", "board", "pair_chat")
INPUT_TYPES = ("click", "reflect", "choice", "board_click", "memo")
PRESSURE = ("今すぐ", "限定", "みんな", "選ばないと", "後悔", "他の人", "残りわずか", "残り時間", "見逃", "急い", "ここだけ", "最後のチャンス")
REAL = ("ティツィアーノ", "クリムト", "ウォーホル", "ヴェサリウス", "ハンター", "ベッリーニ", "ヴェロネーゼ", "バスキア", "華岡青洲")
FILM = ("ポケモン", "サトシ", "ピカチュウ", "ラティ")
BACKDROPS = ("canal_morning", "workshop_court", "archive_hall", "lagoon_night", "card_table", "red_port", "graveyard_cedar")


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
    if {i["speaker"] for i in ch} != {"none", "luna6", "blue", "red", "purple", "obaa", "mago", "haha"}:
        raise DeckError("chapter 8 has Luna-6, blue, red, purple and the family")
    spk = lambda who: [i["n"] for i in ch if i["speaker"] == who]
    if spk("blue") != [178, 179, 195, 199] or spk("red") != [193, 194] or spk("purple") != [197, 198] or len(spk("blue")) <= max(len(spk("red")), len(spk("purple"))):
        raise DeckError("blue's own problem has the most lines; red and purple are supporting")
    # the voice choice: one, with rest, none preselected, equal options; the variants come from the narrator positions design
    v = by[177]["input"]
    if v["type"] != "choice" or [o["id"] for o in v["options"]] != ["older_voice", "younger_voice", "rest"] or "preselected" in v or "選ばなくても" not in by[177]["text"]:
        raise DeckError("one voice choice: older, younger or rest, none preselected, and the story goes on without a choice")
    np_ = json.loads((HERE.parent / "play/narrator_positions.json").read_text(encoding="utf-8"))
    voices = {x["id"]: x["line"] for x in np_["narration_settings"]["voices"]}
    if by[178]["voice_variants"] != {"older_voice": voices["older_voice"], "younger_voice": voices["younger_voice"]} or "まだ一枚も刻めていません" not in by[178]["text"]:
        raise DeckError("the voice variants of blue's line are those of the narrator positions design")
    # graves of many countries and eras, then the family, water first, then the flowers
    if by[181]["image"] != "grave_forms" or by[184]["image"] != "cedar_graves" or any(by[n]["backdrop"] != "graveyard_cedar" for n in range(184, 192)):
        raise DeckError("grave forms first, then the family in the cedar graveyard")
    for n in (181, 182, 183):
        if "報告あり・未確認" not in by[n]["text"] or not by[n].get("claims"):
            raise DeckError("click %d: a grave form is a reported claim, unverified" % n)
    if "優劣はありません" not in by[183]["text"] or "優劣はつけない" not in by[181]["note"]:
        raise DeckError("no form of grave is ranked above another")
    if not (by[184]["speaker"] == "luna6" and "お水" in by[184]["text"] and "(創作)" in by[184]["text"] and by[185]["speaker"] == "obaa" and "お水" in by[185]["text"] and "お水" in by[188]["text"]):
        raise DeckError("the family goes first to give water, and the scene is labelled fiction")
    fam = {i["speaker"] for i in ch if 185 <= i["n"] <= 188}
    if fam != {"obaa", "mago", "haha"}:
        raise DeckError("the family has a grandmother, a grandchild and a mother")
    # the flower choices: two, each with rest, equal options, none preselected, after the water
    fl = [i for i in ch if i["input"]["type"] == "choice" and i["n"] != 177]
    if [i["n"] for i in fl] != [189, 190] or [[o["id"] for o in i["input"]["options"]] for i in fl] != [["white", "yellow", "rest"], ["single", "bunch", "rest"]] or any("preselected" in i["input"] for i in fl) or min(i["n"] for i in fl) <= 188:
        raise DeckError("two flower choices after the water, each with rest and nothing preselected")
    bn = [i for i in ch if i.get("banner")]
    if [i["n"] for i in bn] != [191] or bn[0]["banner"] != {"to": "play/botanical_menu.html", "label": "お花の店をのぞく(任意・デモ)", "calm": True, "urgent": False, "timer": False}:
        raise DeckError("one calm, optional banner to the botanical menu, at click 191: no urgency, no timer")
    # claims resolve in the ledger and none is verified
    ledger = json.loads((HERE.parent / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
    stage = json.loads((HERE.parent / "play/paper_stage.json").read_text(encoding="utf-8"))
    by_claim = {c["stageClaim"]: c for c in ledger["claims"] if c.get("stageClaim")}
    for i in ch:
        for c in i.get("claims", []):
            if c not in by_claim or c not in stage["claims"] or by_claim[c]["status"] == "verified":
                raise DeckError("click %d: a claim that exists in the ledger and the stage, unverified" % i["n"])
    # the mails: the mail, then 'behind the scenes', then their own words; blank address, no command
    mails = [i for i in ch if i.get("mail")]
    if [(m["n"], m["mail"]["from"]) for m in mails] != [(192, "red"), (196, "purple")]:
        raise DeckError("two mail cards, red first and purple second")
    for m in mails:
        if m["speaker"] != "luna6" or m["mail"]["stored"] is not False or not (m["mail"]["to_slot"].startswith("{") and m["mail"]["to_slot"].endswith("}")):
            raise DeckError("a mail card has an empty slot for the address and stores nothing")
        if "宛先は空欄" not in m["text"] or "表向き" not in m["text"] or "裏側" not in m["text"] or "便りは命令を運ばない" not in m["note"]:
            raise DeckError("the mails leave the address blank, give the outward side, then the behind-the-scenes, and carry no command")
    if "催促: 0回" not in by[192]["note"]:
        raise DeckError("the reminder count is shown on the first mail")
    if by[199]["input"]["type"] != "memo" or "書かなくてもよい" not in by[199]["input"]["what"]:
        raise DeckError("an optional memo at the end")
    blob = " ".join((i["text"] or "") + (i.get("note") or "") for i in ch)
    for w in ("復讐", "憎", "許さない", "責め", "つけ回", "見張", "診断", "病気", "@", "icloud", "mail.com", "mail.online", "伊達", "新明和", "政宗"):
        if w in blob:
            raise DeckError("chapter 8: banned wording: " + w)
    if "蛇のまま" not in by[199]["text"] or "報告" not in by[199]["text"] or "まだ一枚も刻めていません" not in by[178]["text"]:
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
        if it.get("banner"):
            screen.append("バナー(任意・急かさない): " + it["banner"]["label"])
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
