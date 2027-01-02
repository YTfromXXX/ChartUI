#!/usr/bin/env python3
"""Poster plan 2: an ORIGINAL, code-drawn poster built from features READ IN WORDS from the owner's material pictures (which are not stored or copied): fine pattern, a concentric word wheel of the wig-search attributes, the same shape repeated in varied colours, a grid laid over a colour collage, a knocked-out text logo, and a gadget whose eye holds music notes (also written as a separate transparent SVG).
Builds play/poster_v2.html and play/eye_gadget.svg; checks play/poster_v2.json. Deterministic; standard library only.

  python deck/poster_v2.py"""
import base64
import hashlib
import json
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
CSS = "body{margin:0;background:#f4efe6;color:#2b2350;font-family:system-ui,sans-serif;padding:12px;display:flex;flex-direction:column;align-items:center}h1{font-size:18px}.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;max-width:480px}svg{max-width:96vw;height:auto;border-radius:10px}ul{max-width:480px;font-size:14px}.rest{font-size:13px}"
SECTORS = [("形", 215), ("お団子", 335), ("色", 45), ("大きさ", 150)]
ACCENT = "#d2481c"


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def eye_gadget():
    """A small metal case with an eye; the pupil holds two music notes. Origin at the centre, about 130 x 92."""
    return ('<rect x="-66" y="-46" width="132" height="92" rx="14" fill="#c9ccd6" stroke="#5b5f73" stroke-width="3"/><line x1="-66" y1="-14" x2="66" y2="-14" stroke="#5b5f73" stroke-width="2"/>'
            '<path d="M-48 8 Q0 -30 48 8 Q0 46 -48 8 Z" fill="#ffffff" stroke="#1e1b2e" stroke-width="3"/><circle cx="0" cy="8" r="17" fill="#2b2350"/><circle cx="0" cy="8" r="17" fill="none" stroke="%s" stroke-width="3"/>'
            '<ellipse cx="-6" cy="16" rx="4" ry="3" fill="#ffffff"/><line x1="-2" y1="16" x2="-2" y2="0" stroke="#ffffff" stroke-width="2"/><ellipse cx="7" cy="13" rx="4" ry="3" fill="#ffffff"/><line x1="11" y1="13" x2="11" y2="-2" stroke="#ffffff" stroke-width="2"/><line x1="-2" y1="0" x2="11" y2="-2" stroke="#ffffff" stroke-width="3"/>') % ACCENT


def gadget_svg():
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-76 -56 152 112" width="304" height="224" role="img" aria-label="eye gadget with music notes, transparent background"><title>eye gadget with music notes (code-drawn, transparent background)</title>%s</svg>\n' % eye_gadget()


def _arc(cx, cy, r0, r1, a0, a1):
    p = lambda r, a: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    x0, y0, x1, y1, x2, y2, x3, y3 = *p(r1, a0), *p(r1, a1), *p(r0, a1), *p(r0, a0)
    return "M%.1f %.1f A%g %g 0 0 1 %.1f %.1f L%.1f %.1f A%g %g 0 0 0 %.1f %.1f Z" % (x0, y0, r1, r1, x1, y1, x2, y2, r0, r0, x3, y3)


def poster_svg():
    o = ['<rect width="480" height="600" fill="#f4efe6"/>']
    for j in range(25):                                   # a colour collage of blocks, then a grid laid over it
        for i in range(20):
            h = (i * 37 + j * 53) % 360
            o.append('<rect x="%d" y="%d" width="24" height="24" fill="hsl(%d,%d%%,%d%%)"/>' % (i * 24, j * 24, h, 40 + (i * j) % 30, 84 + (i + j) % 8))
    o.append('<path d="%s" stroke="#5b5570" stroke-width="1.2" opacity="0.6" fill="none"/>' % "".join("M%d 0V600" % (i * 24) for i in range(21)) + "".join("M0 %dH480" % (j * 24) for j in range(26)))
    for r in range(2):                                    # the same shape repeated in varied colours
        for c in range(8):
            o.append('<circle cx="%d" cy="%d" r="21" fill="hsl(%d,62%%,48%%)"/><circle cx="%d" cy="%d" r="8" fill="#f4efe6"/>' % (30 + c * 60, 34 + r * 50, (c * 45 + r * 20) % 360, 30 + c * 60, 34 + r * 50))
    cx, cy = 240, 320                                     # a concentric word wheel of the search attributes
    for k, (name, hue) in enumerate(SECTORS):
        a0 = -90 + 90 * k
        o.append('<path d="%s" fill="hsl(%d,45%%,40%%)"/>' % (_arc(cx, cy, 44, 92, a0, a0 + 90), hue))
        for s in range(3):
            o.append('<path d="%s" fill="hsl(%d,%d%%,%d%%)" stroke="#f4efe6" stroke-width="2"/>' % (_arc(cx, cy, 94, 146, a0 + s * 30, a0 + s * 30 + 30), hue, 55, 52 + s * 10))
        m = math.radians(a0 + 45)
        o.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="15" font-weight="bold" fill="#ffffff">%s</text>' % (cx + 76 * math.cos(m), cy + 76 * math.sin(m) + 5, name))
    o.append('<circle cx="240" cy="320" r="147" fill="none" stroke="#2b2350" stroke-width="3"/><g transform="translate(240 320) scale(0.78)">%s</g>' % eye_gadget())
    o.append('<mask id="cut"><rect x="0" y="484" width="480" height="84" fill="#ffffff"/><text x="240" y="548" text-anchor="middle" font-size="58" font-family="serif" fill="#000000">Sonnet Browser</text></mask><rect x="0" y="484" width="480" height="84" fill="#1e1b2e" mask="url(#cut)"/>')
    o.append('<text x="240" y="590" text-anchor="middle" font-size="18" font-weight="bold" fill="#2b2350">ことばで探す ・ ことばで学ぶ(デモ)</text>')
    return "".join(o)


def build_html(s):
    csp = "default-src 'none'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % _h(CSS)
    feats = "".join("<li>%s</li>" % f["read_as"] for f in s["features_read_in_words"])
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s"><title>ポスター第2案(デモ)</title><style>%s</style></head>\n<body><h1>ポスター第2案(デモ)</h1>'
            '<p class="demo">これはデモです。絵はすべてコードで描いたオリジナルで、送られた素材の写真や画像は、保存も貼り込みもしていません。素材から言葉で読み取った特徴だけを、描き直しました。点数は仮です。</p>'
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 600" width="480" height="600" role="img" aria-label="poster plan 2, code-drawn"><title>poster plan 2 (code-drawn, original)</title>%s</svg>'
            '<h2>素材から読み取った特徴(言葉)</h2><ul>%s</ul><p class="rest">休んでもかまいません。</p></body></html>\n') % (csp, CSS, poster_svg(), feats)


def check(s, html, gadget):
    if s.get("format") != "poster-v2/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional poster-v2/1")
    for needle in ("FICTIONAL", "code-drawn", "not stored", "read in words", "third-party", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    fw = s["features_read_in_words"]
    if [f["material"] for f in fw] != [1, 2, 3, 4] or any(f["stored"] is not False or f["copied"] is not False for f in fw):
        raise ValueError("four materials read in words, none stored or copied")
    if s["logo"] != {"text": "Sonnet Browser", "method": "text-only knockout by a mask", "source_logo_file_seen": False, "third_party_marks": False}:
        raise ValueError("the logo is the typed words only, cut out by a mask")
    g = s["gadget"]
    if g["drawn_by"] != "code" or g["transparent_background_file"] != "play/eye_gadget.svg" or g["composited_on_owner_photos"] is not False or g["brand_marks"] is not False:
        raise ValueError("the gadget is code-drawn, a separate transparent file, not composited on photos")
    if s["wheel"]["names_from_material_2_used"] is not False or [x[0] for x in SECTORS] != s["wheel"]["sectors"]:
        raise ValueError("the wheel carries our own attributes, no names from the material")
    blob = json.dumps({k: v for k, v in s.items() if k != "note"}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "残りわずか", "催促", "お会計", "IBM", "@", "Monroe", "植村", "蜷川", "Kush", "Haze", "Skunk"):
        if w in blob or w in html:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "<script" in html or "<input" in html or "<image" in html or "href=" in html or "https://" in html or 'style="' in html:
        raise ValueError("style pinned by hash; no script, input, image, link or style attribute")
    if "<mask" not in html or "これはデモです" not in html or "休んでもかまいません" not in html or "<text" in gadget or "<script" in gadget or "<image" in gadget or "href" in gadget:
        raise ValueError("knockout mask, demo and rest lines, a plain gadget file")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/poster_v2.json").read_text(encoding="utf-8"))
    (HERE / "play/poster_v2.html").write_text(build_html(spec), encoding="utf-8")
    (HERE / "play/eye_gadget.svg").write_text(gadget_svg(), encoding="utf-8")
    print("wrote play/poster_v2.html and play/eye_gadget.svg")
