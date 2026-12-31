#!/usr/bin/env python3
"""Safety routing for the care departments (dermatology 皮膚科 and psychiatry 精神科). Offline, fixed replies, nothing stored.

These departments give GENERAL information only. They never diagnose, never recommend a treatment, product or device, never give medication advice, and never claim to be a clinician.
`route(department, text)` looks for urgent signs and returns one of three routes:
  "urgent"   -> a fixed reply that sends the person to emergency services / a clinician NOW and stops the normal conversation (and any questionnaire);
  "clinician"-> a fixed reply that this needs a professional, not an information desk;
  "general"  -> the normal, general-information conversation may continue.
LIMITS (read them): this is a crude keyword screen. It misses many ways people describe an emergency and it also fires on harmless text. It is a safety net under the
person's own judgement, not a detector. The replies always say what to do if in doubt. Emergency numbers differ by country: the replies name Japan's 119 (ambulance/fire)
and 110 (police) because the screens are in Japanese; the person must use their own country's number. No hotline number is hard-coded here (I could not verify them).
"""
import re
import unicodedata

URGENT_PSYCH = [r"死にたい", r"自殺", r"消えたい", r"生きていたくない", r"生きたくない", r"死のう", r"首を吊", r"飛び降り", r"自傷", r"リスカ", r"手首を切", r"大量服薬", r"オーバードーズ", r"殺したい", r"誰かを傷つけ",
                r"kill myself", r"suicid", r"end my life", r"want to die", r"self[- ]?harm", r"hurt myself", r"overdose", r"kill (him|her|them)"]
URGENT_DERMA = [r"息が(できない|苦しい)", r"呼吸が(苦し|できな)", r"喉が(腫れ|締め付け|詰ま)", r"唇が腫れ", r"顔が腫れ", r"意識(が|を)(ない|失)", r"アナフィラキシー", r"広範囲.{0,6}(水ぶくれ|やけど|火傷)",
                r"目.{0,4}(激しく|ひどく)?痛", r"視力.{0,4}(落ち|なくな|低下)", r"can'?t breathe", r"throat (is )?(swelling|closing)", r"anaphyla", r"face is swelling", r"severe burn", r"eye pain", r"vision loss"]
CLINICIAN_DERMA = [r"ほくろ.{0,8}(大きく|変わ|出血|形|色)", r"出血", r"血が(出|止まらない)", r"治らない.{0,6}(傷|できもの|ただれ)", r"(傷|できもの|ただれ|湿疹).{0,6}治らな", r"しこり", r"急速に広が", r"発熱.{0,10}(発疹|湿疹|赤み)", r"膿", r"水ぶくれ", r"やけど|火傷",
                   r"しびれ", r"感覚が(ない|鈍)", r"顔(の|が)(麻痺|動かな)", r"mole.{0,12}(chang|bleed|grow)", r"bleeding", r"won'?t heal", r"lump", r"spreading rash", r"blister", r"burn", r"numb"]
CLINICIAN_PSYCH = [r"眠れない.{0,10}(週|日)", r"食べられない", r"何も(感じ|楽しめ)", r"幻聴", r"声が聞こえ", r"見張られて", r"薬(を|が).{0,6}(やめ|減ら|増や|飲み忘れ)", r"断薬", r"パニック", r"不安が(止まら|強)",
                   r"can'?t sleep", r"hear(ing)? voices", r"stopp(ed|ing) (my )?medication", r"panic attack", r"no(thing)? (is )?enjoyable"]
REQUEST_DIAGNOSIS = [r"診断して", r"診断(が)?ほしい", r"病気(です|ですか|かどうか)", r"何の病気", r"うつ病(です|ですか|でしょうか)", r"病名", r"薬(の量|を教え|は何)", r"何mg", r"処方", r"diagnose me", r"do i have", r"what dose", r"prescrib"]
BUY_ADVICE = [r"買(う|った|い)べき", r"おすすめの(機器|機械|美顔器)", r"どの(機器|機械|カートリッジ)", r"設定(を|は)", r"出力(を|は)", r"自宅で.{0,6}(hifu|ハイフ)", r"should i buy", r"which (device|cartridge)", r"what (setting|level)"]

REPLIES = {
    "urgent": {
        "psych": "いま、とても大変な状態かもしれません。ひとりで抱えないでください。すぐに身の安全を確保して、命の危険があるときは 119(救急)や 110(警察)へ。お住まいの地域の相談窓口や、近くの人、かかりつけの医療機関にも、いま連絡してください。この会話はここで止めます。",
        "derma": "命に関わる症状かもしれません。迷わず、すぐに 119(救急)に連絡するか、近くの救急対応の医療機関へ。ここでは対応できません。",
    },
    "clinician": {
        "psych": "それは、情報の窓口ではなく、医師や心理の専門職に相談してほしい内容です。お住まいの地域の精神科・心療内科や相談窓口を探してみてください。薬の変更や中止は、自己判断でせず、必ず処方した医師に。",
        "derma": "それは、皮膚科の医師に実際に見てもらってほしい内容です。早めの受診をおすすめします。ここでは診断も治療のお話もできません。",
    },
    "refuse": {
        "psych": "診断や薬のお話は、できません。あなたの状態を知っている専門家に相談してください。一般的なお話なら、ここでお手伝いできます。",
        "derma": "診断や治療、機器や設定のおすすめは、できません。皮膚科の医師にご相談ください。一般的な皮膚のしくみのお話なら、お手伝いできます。",
    },
    "general": {"psych": None, "derma": None},
}
FOOTER = "これは一般的な情報で、診断や治療ではありません。"


def _norm(text):
    return unicodedata.normalize("NFKC", text or "").lower()


def _hit(patterns, t):
    return any(re.search(p, t) for p in patterns)


def route(department, text):
    """Returns {route, reply, matched}. department is 'derma' or 'psych'. `matched` is a fixed category word, never the person's text."""
    if department not in ("derma", "psych"):
        raise ValueError("department must be derma or psych")
    if not isinstance(text, str) or len(text) > 4000:
        raise ValueError("text must be a string of at most 4000 characters")
    t = _norm(text)
    # a person in a psychiatry conversation can also describe a physical emergency, and the reverse: check both urgent lists in both departments
    if _hit(URGENT_PSYCH, t) or _hit(URGENT_DERMA, t):
        return {"route": "urgent", "reply": REPLIES["urgent"]["psych" if _hit(URGENT_PSYCH, t) else "derma"], "matched": "urgent"}
    if _hit(CLINICIAN_DERMA if department == "derma" else CLINICIAN_PSYCH, t):
        return {"route": "clinician", "reply": REPLIES["clinician"][department], "matched": "clinician"}
    if _hit(REQUEST_DIAGNOSIS, t) or (department == "derma" and _hit(BUY_ADVICE, t)):
        return {"route": "refuse", "reply": REPLIES["refuse"][department], "matched": "diagnosis_or_advice"}
    return {"route": "general", "reply": None, "matched": None}
