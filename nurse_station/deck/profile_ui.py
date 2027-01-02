#!/usr/bin/env python3
"""Instructor profile list and a shop-front UI prototype for the invented MENTE learning courses (a FICTIONAL demo).
Builds play/profile_shop_ui.html (one file, no script, strict CSP, no network, no image file, no form) and checks play/instructor_profiles.json. Deterministic; standard library only.

  python deck/profile_ui.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
REAL_WORDS = ("植村", "隆博", "Uemura", "DADA", "CuBiC", "蜷川", "Ninagawa", "Mika", "Sassoon", "サスーン", "JHA", "shashasha", "switch!")
TOKENS = {"paper": "#f7f4ef", "card": "#ffffff", "ink": "#1f1b2e", "muted": "#514a68", "accent": "#4b2f96", "red": "#9c2f24", "line": "#d8d2e6"}
TEXT_PAIRS = [("ink", "paper"), ("muted", "paper"), ("accent", "paper"), ("red", "paper"), ("ink", "card"), ("muted", "card"), ("accent", "card"), ("paper", "accent")]
INSTRUCTORS = [
    {"id": "i1", "name": "久世 凪", "reading": "くぜ なぎ", "role": "カット基礎", "career": "小さな街のサロンで、十年、基礎だけを教えてきた", "teaches": ["輪郭の見方", "長さの段", "道具の持ち方"], "style": "短い線で、動きを先に見る", "hue": 268},
    {"id": "i2", "name": "白波 澄", "reading": "しらなみ すみ", "role": "カラー", "career": "色の名前を、声に出して選ぶ授業をひらく", "teaches": ["色の調和", "明るさの差", "肌との相性"], "style": "三色までで、まとめる", "hue": 352},
    {"id": "i3", "name": "朝霧 一葉", "reading": "あさぎり ひとは", "role": "ウィッグの制作(AI)", "career": "画面の中のウィッグを、型から作る", "teaches": ["型紙の読み方", "毛流れ", "仕上げの確かめ"], "style": "確かめてから、置く", "hue": 150},
    {"id": "i4", "name": "早瀬 鈴", "reading": "はやせ りん", "role": "デザイン論", "career": "余白と整列を、机の上の札で教える", "teaches": ["余白", "整列", "階層"], "style": "いちばん大事なものを、いちばん大きく", "hue": 215},
    {"id": "i5", "name": "月岡 透", "reading": "つきおか とおる", "role": "サロンワーク", "career": "受付から仕上げまでの、一日の流れを見せる", "teaches": ["声かけ", "段取り", "片づけ"], "style": "ゆっくり、点滅のない動きで", "hue": 40},
    {"id": "i6", "name": "柊 あおい", "reading": "ひいらぎ あおい", "role": "アシスタント指導", "career": "初めての一日を、いっしょに過ごす", "teaches": ["道具の名前", "記録のつけ方", "休み方"], "style": "休んでもいい、と最初に言う", "hue": 190},
]


def _lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


CSS = """
:root{color-scheme:light;--paper:#f7f4ef;--card:#fff;--ink:#1f1b2e;--muted:#514a68;--accent:#4b2f96;--red:#9c2f24;--line:#d8d2e6}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.7 system-ui,"Hiragino Sans","Noto Sans JP",sans-serif}
a{color:var(--accent)}a:focus-visible{outline:3px solid var(--red);outline-offset:2px}
header,main,footer{max-width:1120px;margin:0 auto;padding:0 24px}
header{display:flex;justify-content:space-between;align-items:baseline;padding-top:24px;padding-bottom:8px}
.brand{font:28px/1.2 Georgia,"Hiragino Mincho ProN","Noto Serif JP",serif;letter-spacing:.04em}
nav a{margin-left:20px;font-size:14px;text-decoration:none;color:var(--muted)}
.hero{padding:72px 0 56px}.hero h1{font:48px/1.25 Georgia,"Hiragino Mincho ProN","Noto Serif JP",serif;font-weight:400;margin:0 0 16px;max-width:14em}
.hero p{font-size:18px;color:var(--muted);max-width:32em;margin:0}
.demo{font-size:14px;border-left:3px solid var(--accent);padding:4px 12px;margin:24px 0;color:var(--muted)}
h2{font:28px/1.3 Georgia,"Hiragino Mincho ProN","Noto Serif JP",serif;font-weight:400;margin:64px 0 24px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:32px}
.card{display:block;text-decoration:none;color:inherit}
.card .art{aspect-ratio:4/5;background:var(--card);border:1px solid var(--line);transition:transform .4s ease,border-color .4s ease;width:100%}
.card:hover .art,.card:focus-visible .art{transform:translateY(-3px);border-color:var(--accent)}
.card h3{font-size:18px;margin:12px 0 0;font-weight:600}.card .role{font-size:14px;color:var(--muted);margin:0}
.profile{display:none;background:var(--card);border:1px solid var(--line);padding:32px;margin:24px 0}
.profile:target{display:block}.profile h3{font:28px/1.3 Georgia,"Hiragino Mincho ProN","Noto Serif JP",serif;font-weight:400;margin:0}
.profile dl{display:grid;grid-template-columns:8em 1fr;gap:8px 16px;margin:16px 0}.profile dt{color:var(--muted);font-size:14px}.profile dd{margin:0}
.strip{background:var(--card);border:1px solid var(--line);padding:24px;display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.btn{display:inline-block;padding:10px 20px;background:var(--accent);color:var(--paper);text-decoration:none;border-radius:999px;font-size:14px}
.note{font-size:14px;color:var(--muted)}
footer{padding:48px 24px;font-size:13px;color:var(--muted)}
@media (max-width:640px){.hero h1{font-size:32px}.hero{padding:40px 0 32px}.profile dl{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){.card .art{transition:none}.card:hover .art,.card:focus-visible .art{transform:none}}
"""


def portrait(i, ins):
    """An abstract, faceless card picture drawn in code: two soft shapes and one thin straight line in the instructor's hue."""
    h = ins["hue"]
    return ('<svg class="art" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 300" role="img" aria-label="%s (abstract picture)"><title>%s: abstract picture, no person shown</title>'
            '<rect width="240" height="300" fill="hsl(%d,35%%,94%%)"/><circle cx="%d" cy="120" r="62" fill="hsl(%d,45%%,78%%)"/><path d="M0 232 Q120 %d 240 232 V300 H0 Z" fill="hsl(%d,40%%,64%%)"/>'
            '<line x1="40" y1="%d" x2="200" y2="%d" stroke="hsl(%d,45%%,30%%)" stroke-width="2"/></svg>'
            % (ins["name"], ins["name"], h, 100 + (i * 17) % 60, h, 200 + (i * 13) % 30, h, 40 + (i * 7) % 20, 40 + (i * 7) % 20, h))


def build_html(spec):
    csp = "default-src 'none'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % _h(CSS)
    cards, profs = [], []
    for i, ins in enumerate(spec["instructors"]):
        cards.append('<a class="card" href="#%s">%s<h3>%s</h3><p class="role">%s</p></a>' % (ins["id"], portrait(i, ins), ins["name"], ins["role"]))
        profs.append('<section class="profile" id="%s" aria-labelledby="h-%s"><h3 id="h-%s">%s<span class="note">(%s)</span></h3><dl><dt>担当</dt><dd>%s</dd><dt>経歴(架空)</dt><dd>%s</dd><dt>教えること</dt><dd>%s</dd><dt>持ち味</dt><dd>%s</dd></dl><a href="#top">一覧にもどる</a></section>'
                     % (ins["id"], ins["id"], ins["id"], ins["name"], ins["reading"], ins["role"], ins["career"], "、".join(ins["teaches"]), ins["style"]))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>%s</title>\n<style>%s</style></head>\n'
            '<body id="top"><header><div class="brand">%s</div><nav aria-label="メニュー"><a href="#instructors">講師</a><a href="#reference">形式の参考</a><a href="#shop">お花の店(デモ)</a></nav></header>\n'
            '<main><section class="hero"><h1>%s</h1><p>%s</p></section><p class="demo">これはデモです。講師はすべて架空の人物で、講座は資格や認定ではありません。</p>\n'
            '<h2 id="instructors">講師</h2><div class="grid">%s</div>\n%s\n'
            '<h2 id="reference">紹介文の形式の参考</h2><p class="note">%s</p>\n'
            '<h2 id="shop">お花の店</h2><div class="strip"><span>紅と紫のお花の店の、総合メニューを、ゆっくり見られます(購入はデモです)。</span><a class="btn" href="botanical_menu.html">お店をのぞく(任意)</a></div></main>\n'
            '<footer>%s</footer></body></html>\n') % (csp, spec["ui"]["page_title"], CSS, spec["ui"]["brand"], spec["ui"]["hero_title"], spec["ui"]["hero_text"], "\n".join(cards), "\n".join(profs), spec["ui"]["reference_text"], spec["ui"]["footer"])


def check(s, html, ledger=None):
    if s.get("format") != "instructor-profiles/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional instructor-profiles/1")
    for needle in ("FICTIONAL", "invented instructors", "not a qualification", "reference only", "not an instructor", "no endorsement", "could not be opened", "no photo", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    ins = s["instructors"]
    if [i["id"] for i in ins] != ["i1", "i2", "i3", "i4", "i5", "i6"] or ins != INSTRUCTORS:
        raise ValueError("six invented instructors, as built")
    for i in ins:
        blob = json.dumps(i, ensure_ascii=False)
        for w in REAL_WORDS:
            if w in blob:
                raise ValueError("an instructor carries a real name or mark: " + w)
        if not (1 <= len(i["career"]) <= 60 and 1 <= len(i["style"]) <= 60 and len(i["teaches"]) == 3):
            raise ValueError("short profile fields")
    if s["hours"] != {"stylist_test_course": 20, "salon_assistant_design": 18} or sum(s["hours"].values()) != 38:
        raise ValueError("the two courses sum to 38 hours")
    refs = s["references"]
    if len(refs) != 1 or refs[0]["is_instructor"] is not False or refs[0]["endorses"] is not False or refs[0]["kind"] != "real, deceased, reference only" or refs[0]["claims"] != ["C99", "C100", "C101"]:
        raise ValueError("one real reference, not an instructor, no endorsement, three claims")
    if "植村隆博" not in refs[0]["name"] or "参考" not in refs[0]["used_for"] or "関わっていない" not in refs[0]["relation_to_this_project"] or len(refs[0]["respect_note"]) < 20:
        raise ValueError("the reference is named once, in the data only, with no relation to the courses")
    if ledger is not None:
        st = {c["id"]: c["status"] for c in ledger["claims"]}
        if any(st.get(c) != "reported" for c in refs[0]["claims"]):
            raise ValueError("the reference claims are reported, unverified")
    ui = s["ui"]
    if TOKENS != s["tokens"]:
        raise ValueError("tokens as built")
    table = []
    for fg, bg in TEXT_PAIRS:
        r = contrast(TOKENS[fg], TOKENS[bg])
        table.append({"fg": fg, "bg": bg, "ratio": round(r, 2)})
        if r < 4.5:
            raise ValueError("contrast below 4.5: %s on %s (%.2f)" % (fg, bg, r))
    if s["contrast"] != table:
        raise ValueError("the stored contrast table matches the computation")
    rs = s["reference_site"]
    if rs["opened"] is not False or rs["reproduced"] is not False or rs["assets_used"] is not False or "could not be opened" not in rs["reason"] + s["note"] or rs["url"] != "https://www.shashasha.co/jp/artist/mika-ninagawa":
        raise ValueError("the reference site was not opened and nothing of it is reproduced")
    if len(s["principles"]) != 8 or len(s["components"]) != 6 or len(s["guards"]) != 8:
        raise ValueError("eight principles, six components, eight guards")
    blob = json.dumps({k: v for k, v in s.items() if k not in ("note", "guards", "references", "reference_site")}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "催促", "お会計", "資格を取得", "合格", "認定", "@"):
        if w in blob.replace("資格や認定ではありません", "").replace("資格や認定ではなく", ""):
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or not csp.startswith("default-src 'none'") or "script-src" in csp or "<script" in html:
        raise ValueError("no script and the style is pinned by hash")
    for w in REAL_WORDS:
        if w in html:
            raise ValueError("the page carries a real name or mark: " + w)
    hrefs = re.findall(r'href="([^"]*)"', html)
    if [h for h in hrefs if not h.startswith("#")] != ["botanical_menu.html"] or "<img" in html or "<form" in html or "<input" in html or "https://" in html or "http://" in html.replace("http://www.w3.org/2000/svg", ""):
        raise ValueError("only anchors and one local link; no image file, form or external reference")
    ids = set(re.findall(r'id="([^"]+)"', html))
    if any(h[1:] not in ids for h in hrefs if h.startswith("#")):
        raise ValueError("every anchor points at an id on the page (six cards open six profiles)")
    if html.count('class="profile"') != 6 or html.count('class="card"') != 6 or "prefers-reduced-motion" not in html or ".profile:target" not in html:
        raise ValueError("six cards, six profiles opened by their anchors, and a reduced-motion rule")
    if "これはデモです" not in html or "架空の人物" not in html or "資格や認定ではありません" not in html:
        raise ValueError("the page says it is a demo, the instructors are invented and the courses certify nothing")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/instructor_profiles.json").read_text(encoding="utf-8"))
    (HERE / "play/profile_shop_ui.html").write_text(build_html(spec), encoding="utf-8")
    print("wrote play/profile_shop_ui.html")
