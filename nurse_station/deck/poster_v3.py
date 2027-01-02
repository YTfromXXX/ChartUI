#!/usr/bin/env python3
"""Poster plan 3: the code-drawn poster gains a music-researcher side (a staff with notes, the music-note eye gadget, a small harp silhouette) and a stage side (curtains, a spotlight, a floor, a faceless dancer silhouette); two INVENTED adult personas whose film and contemporary-music tastes are written as features (no titles, no real people) with realistic habits; a short respectful conversation between them. Builds play/poster_v3.html; checks play/poster_v3.json.

  python deck/poster_v3.py"""
import base64
import hashlib
import importlib.util
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
_sp = importlib.util.spec_from_file_location("poster_v2", HERE / "deck/poster_v2.py")
v2 = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(v2)
CSS = "body{margin:0;background:#f4efe6;color:#2b2350;font-family:system-ui,sans-serif;padding:12px;display:flex;flex-direction:column;align-items:center}h1{font-size:18px}h2{font-size:15px;margin:14px 0 4px}.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;max-width:480px}svg{max-width:96vw;height:auto;border-radius:10px}table{border-collapse:collapse;font-size:14px;max-width:480px}td,th{border:1px solid #b9a98f;padding:4px 8px}p,li{font-size:14px;max-width:480px}.card{border:1px solid #b9a98f;border-radius:10px;padding:6px 12px;margin:6px 0;max-width:456px;background:#fffdf8}.rest{font-size:13px}"


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def poster_svg():
    o = ['<rect width="480" height="640" fill="#f4efe6"/>']
    for j in range(27):
        for i in range(20):
            h = (i * 37 + j * 53) % 360
            o.append('<rect x="%d" y="%d" width="24" height="24" fill="hsl(%d,%d%%,%d%%)"/>' % (i * 24, j * 24, h, 40 + (i * j) % 30, 84 + (i + j) % 8))
    o.append('<path d="%s" stroke="#5b5570" stroke-width="1.2" opacity="0.5" fill="none"/>' % ("".join("M%d 0V640" % (i * 24) for i in range(21)) + "".join("M0 %dH480" % (j * 24) for j in range(28))))
    o.append('<polygon points="240,30 120,480 360,480" fill="#fff7d0" opacity="0.6"/>')                      # the spotlight
    o.append('<rect x="0" y="470" width="480" height="60" fill="#8a6a4a"/><line x1="0" y1="470" x2="480" y2="470" stroke="#5a4032" stroke-width="3"/>')  # the stage floor
    for side, sx in ((0, 1), (1, -1)):                                                                       # curtains
        x0 = 0 if side == 0 else 480
        o.append('<path d="M%d 0 L%d 0 Q%d 200 %d 470 L%d 470 Q%d 260 %d 0 Z" fill="#7b2118"/>' % (x0, x0 + sx * 96, x0 + sx * 40, x0 + sx * 70, x0, x0 + sx * 28, x0))
        for k in range(3):
            o.append('<path d="M%d 10 Q%d 220 %d 460" fill="none" stroke="#4d130d" stroke-width="2"/>' % (x0 + sx * (18 + k * 24), x0 + sx * (10 + k * 14), x0 + sx * (14 + k * 16)))
    o.append('<rect x="0" y="0" width="480" height="30" fill="#4d130d"/><path d="M0 30 Q30 52 60 30 Q90 52 120 30 Q150 52 180 30 Q210 52 240 30 Q270 52 300 30 Q330 52 360 30 Q390 52 420 30 Q450 52 480 30" fill="#4d130d"/>')
    o.append('<g transform="translate(240 150) scale(1.25)">%s</g>' % v2.eye_gadget())                       # the music-note eye gadget in the light
    for k in range(5):                                                                                       # a staff with notes
        o.append('<line x1="100" y1="%d" x2="380" y2="%d" stroke="#2b2350" stroke-width="1.6"/>' % (290 + k * 12, 290 + k * 12))
    for x, y in ((130, 326), (170, 314), (210, 302), (250, 314), (290, 290), (330, 302), (360, 326)):
        o.append('<ellipse cx="%d" cy="%d" rx="7" ry="5" fill="%s" transform="rotate(-18 %d %d)"/><line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2"/>' % (x, y, v2.ACCENT, x, y, x + 6, y, x + 6, y - 30, v2.ACCENT))
    o.append('<g transform="translate(108 440)"><circle cx="0" cy="-64" r="9" fill="#1e1b2e"/><path d="M-4 -54 Q-14 -20 -6 6 L-18 34 M2 -54 Q14 -30 22 -44 M-2 -30 Q18 -10 30 -40" fill="none" stroke="#1e1b2e" stroke-width="6" stroke-linecap="round"/><path d="M-6 6 L6 30" fill="none" stroke="#1e1b2e" stroke-width="6" stroke-linecap="round"/></g>')   # a faceless dancer
    o.append('<g transform="translate(326 366) scale(0.72)">')                                               # a small harp silhouette
    o.append('<path d="M34 22 C62 2 100 16 98 56" fill="none" stroke="#1e1b2e" stroke-width="6" stroke-linecap="round"/><line x1="34" y1="22" x2="34" y2="180" stroke="#1e1b2e" stroke-width="7"/><line x1="98" y1="56" x2="62" y2="182" stroke="#1e1b2e" stroke-width="9" stroke-linecap="round"/><rect x="24" y="180" width="54" height="9" rx="3" fill="#1e1b2e"/>')
    o.append("</g>")
    o.append('<mask id="cut"><rect x="0" y="540" width="480" height="70" fill="#ffffff"/><text x="240" y="597" text-anchor="middle" font-size="52" font-family="serif" fill="#000000">Sonnet Browser</text></mask><rect x="0" y="540" width="480" height="70" fill="#1e1b2e" mask="url(#cut)"/>')
    o.append('<text x="240" y="630" text-anchor="middle" font-size="16" font-weight="bold" fill="#2b2350">音楽を研究する人と、舞台のために(計画・デモ)</text>')
    return "".join(o)


def build_html(s):
    csp = "default-src 'none'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % _h(CSS)
    cards = "".join('<div class="card"><strong>%s(%s)</strong><br>好きな映画(特徴): %s<br>好きな現代音楽(特徴): %s<br>くせ・習慣: %s</div>' % (p["name"], p["role"], p["film_tastes_as_features"], p["music_tastes_as_features"], "、".join(p["habits"])) for p in s["personas"])
    talk = "".join("<li>%s: %s</li>" % (l["who"], l["line"]) for l in s["conversation"])
    sc = "".join("<tr><td>%s</td><td>%d / 20</td></tr>" % (k, v) for k, v in s["scoring"]["scores"].items())
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s"><title>ポスター第3案(デモ)</title><style>%s</style></head>\n<body><h1>ポスター第3案(デモ)</h1>'
            '<p class="demo">これはデモです。絵はすべてコードで描いたオリジナルで、登場人物は創作の大人です。実在の人物や作品名は出ません。点数は仮です。</p>'
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 640" width="480" height="640" role="img" aria-label="poster plan 3, code-drawn"><title>poster plan 3 (code-drawn, original)</title>%s</svg>'
            '<h2>創作の2人(大人)</h2>%s<h2>2人の会話(創作)</h2><ul>%s</ul><p>話したくなければ、やめてもかまいません。</p><h2>第3案の採点(%s・仮)</h2><table>%s<tr><th>合計</th><th>%d</th></tr></table><p class="rest">休んでもかまいません。</p></body></html>\n') % (csp, CSS, poster_svg(), cards, talk, s["scoring"]["frame"], sc, sum(s["scoring"]["scores"].values()))


def check(s, html):
    if s.get("format") != "poster-v3/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional poster-v3/1")
    for needle in ("FICTIONAL", "code-drawn", "no real person", "no film title", "adults", "not a romantic", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    ps = s["personas"]
    if len(ps) != 2 or any(p["invented"] is not True or p["adult"] is not True or p["real_person_used"] is not False or p["film_titles_named"] is not False or len(p["habits"]) != 3 for p in ps):
        raise ValueError("two invented adult personas, no real person, no film title, three habits")
    if {p["role"] for p in ps} != {"音楽研究者", "舞台の踊り手"}:
        raise ValueError("a music researcher and a stage dancer")
    cv = s["conversation"]
    if len(cv) != 6 or any(len(l["line"]) > 60 for l in cv) or {l["who"] for l in cv} != {p["name"] for p in ps}:
        raise ValueError("six short lines by the two personas")
    if s["interaction"] != {"claude_plays_a_romantic_partner": False, "between_invented_characters_only": True, "may_stop_any_time": True, "pressure": False, "sexual_content": False}:
        raise ValueError("the exchange is between invented characters only, respectful, stoppable, not romantic role-play with the owner")
    sc = s["scoring"]
    if len(sc["scores"]) != 5 or any(not 0 <= v <= 20 for v in sc["scores"].values()) or sc["scored_by"] != "Claude, a provisional view":
        raise ValueError("five items of 20, a provisional view")
    blob = json.dumps({k: v for k, v in s.items() if k != "note"}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "催促", "お会計", "IBM", "@", "Monroe", "植村", "蜷川", "性的な", "誘惑", "セクシー", "治る", "診断"):
        if w in blob or w in html:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "<script" in html or "<input" in html or "<image" in html or "href=" in html or "https://" in html or 'style="' in html:
        raise ValueError("style pinned by hash; no script, input, image, link or style attribute")
    if "<mask" not in html or "<polygon" not in html or "これはデモです" not in html or "話したくなければ、やめてもかまいません" not in html or "休んでもかまいません" not in html:
        raise ValueError("knockout, spotlight, demo, stop and rest lines")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/poster_v3.json").read_text(encoding="utf-8"))
    (HERE / "play/poster_v3.html").write_text(build_html(spec), encoding="utf-8")
    print("wrote play/poster_v3.html")
