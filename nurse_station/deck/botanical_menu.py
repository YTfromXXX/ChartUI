#!/usr/bin/env python3
"""The front menu of the botanical shops run by gemRed and gemPurple (fiction, a DEMO): two shelves of memory-card-like cards that are only LISTED, empty, until the owner registers them with a provenance record.
Builds play/botanical_menu.html (one file, no script, strict CSP, no network, no input) and checks play/botanical_menu.json. Deterministic; standard library only.

  python deck/botanical_menu.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
BRAND_WORDS = ("IBM", "UHS", "microSD", "SDHC", "SDXC", "Prome", "POP PASS", "CRN", "Nutaku")
URGENT = ("催促", "今すぐ", "限定", "残りわずか", "先着", "期限", "お会計", "支払いを", "早めに", "急い", "在庫", "後悔", "見逃", "クレジットカード", "カード番号")


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


CSS = """
:root{color-scheme:light}
body{margin:0;background:#efe9f7;color:#2b2350;font-family:system-ui,sans-serif;padding:14px;display:flex;flex-direction:column;align-items:center}
h1{font-size:19px;margin:4px 0}h2{font-size:16px;margin:0 0 6px}
.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;margin:4px 0;max-width:560px}
section{width:100%;max-width:560px;border-radius:12px;padding:10px 12px;margin:10px 0}
.red{background:#fbe9e6;border:2px solid #c0392b}.purple{background:#ece6f8;border:1px solid #8b78c8}
.shelf{display:flex;flex-wrap:wrap;gap:12px}
.card{margin:0;text-align:center;font-size:13px}
.red .card svg{width:150px;height:auto}.purple .card svg{width:110px;height:auto}
.tag{display:inline-block;font-size:11px;border:1px solid currentColor;border-radius:999px;padding:0 8px;margin-top:2px}
a{color:#2a2350;font-size:14px}
.rest{font-size:13px}
"""


def card_svg(shop, idx):
    """A memory-card-like card drawn in code: a notched shape, a light top band, a coloured lower band, an empty window. No speed-class mark, no logo, no capacity."""
    band = {"red": "#d2481c", "purple": "#6a4cb4"}[shop]
    body = '<path d="M8 6 H112 Q126 6 126 20 V150 Q126 164 112 164 H96 L90 150 H70 L64 164 H20 Q8 164 8 150 Z" fill="#ffffff" stroke="#b9acdf" stroke-width="2"/>'
    lower = '<path d="M8 84 H126 V150 Q126 164 112 164 H96 L90 150 H70 L64 164 H20 Q8 164 8 150 Z" fill="%s"/>' % band
    win = '<rect x="72" y="94" width="42" height="42" rx="3" fill="#f7f3ee" stroke="#ffffff" stroke-width="2"/>'
    if shop == "red":                                   # an empty wig stand: a head outline and a hair cap, in one colour per card
        hue = [150, 355, 215][idx % 3]
        art = '<circle cx="93" cy="118" r="11" fill="none" stroke="#8a7a6a" stroke-width="1.6"/><path d="M80 116 Q93 92 106 116 Q93 108 80 116 Z" fill="hsl(%d,55%%,40%%)"/><line x1="93" y1="129" x2="93" y2="136" stroke="#8a7a6a" stroke-width="1.6"/>' % hue
    else:                                               # an empty shelf of old-book spines
        art = "".join('<rect x="%d" y="%d" width="6" height="%d" fill="%s"/>' % (78 + i * 8, 136 - h, h, c) for i, (h, c) in enumerate(((28, "#8b78c8"), (22, "#b9a8f0"), (30, "#5b3fa0"), (20, "#d9b96a"), (26, "#8b78c8"))))
    slot = '<rect x="20" y="96" width="44" height="8" rx="2" fill="#ffffff" opacity="0.8"/><rect x="20" y="110" width="34" height="6" rx="2" fill="#ffffff" opacity="0.5"/>'
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 134 170" role="img" aria-label="card %s-%d (empty, a listing only)"><title>%s card %d: empty, a listing only (fiction, demo)</title>%s%s%s%s%s</svg>'
            % (shop, idx + 1, shop, idx + 1, body, lower, win, art, slot))


def build_html(spec):
    csp = "default-src 'none'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % _h(CSS)
    out = ['<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>ボタニカルショップ 総合メニュー(デモ)</title>\n<style>%s</style></head>\n<body>' % (csp, CSS),
           "<h1>ボタニカルショップ 総合メニュー</h1>",
           '<p class="demo">これはデモです。札は、まだ空の「登録前」です。実際の購入も支払いもありません。</p>']
    for key in ("red", "purple"):
        sh = spec["shops"][key]
        out.append('<section class="%s"><h2>%s</h2><p>%s</p><div class="shelf">' % (key, sh["name"], sh["blurb"]))
        for i, c in enumerate(c for c in spec["cards"] if c["shop"] == key):
            inner = '%s<figcaption>%s<br><span class="tag">%s</span></figcaption>' % (card_svg(key, i), c["title"], c["status_label"])
            out.append('<figure class="card">%s</figure>' % (('<a href="%s">%s</a>' % (c["lab_link"], inner)) if c.get("lab_link") else inner))
        out.append("</div></section>")
    b = spec["banners"][0]
    out.append('<p><a href="%s">%s</a></p><p class="rest">%s</p></body></html>\n' % (b["to"], b["label"], spec["rest"]))
    return "\n".join(out)


def check(s, html):
    if s.get("format") != "botanical-menu/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional botanical-menu/1")
    for needle in ("FICTIONAL", "a FICTIONAL demo", "only LISTED", "empty", "provenance record", "no photo", "never copied in", "no third-party mark", "no pressure", "no payment reminder"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s["fictional"] is not True or list(s["shops"]) != ["red", "purple"] or s["shops"]["red"]["front"] != "ai_wig" or s["shops"]["purple"]["front"] != "classical_dataset":
        raise ValueError("red's shop fronts the AI wig and purple's fronts the classical datasets, red first")
    cards = s["cards"]
    if [c["id"] for c in cards] != ["r1", "r2", "r3", "p1", "p2", "p3"] or [c["shop"] for c in cards] != ["red"] * 3 + ["purple"] * 3:
        raise ValueError("three cards for each shop, red first")
    for c in cards:
        if c["status"] != "unregistered" or c["status_label"] != "登録前" or c["content"] is not None or c["title_slot"] != "empty" or c["provenance"] != {"required": True, "record": None, "kind_of_record": "USE"}:
            raise ValueError("every card is an empty, unregistered listing that needs a USE provenance record first")
        if c["kind"] != {"red": "ai_wig", "purple": "classical_dataset"}[c["shop"]]:
            raise ValueError("card kinds follow their shop")
        if (c.get("lab_link") is not None) != (c["shop"] == "red") or (c["shop"] == "red" and c["lab_link"] != "red_shop_lab.html#" + c["id"]):
            raise ValueError("only the three red cards link to the lab, each to its own preset")
    r = s["registration"]
    if r["module"] != "provenance_record.py" or r["owner_images_copied_in"] is not False or r["owner_books_copied_in"] is not False or r["family_details_stored"] is not False or r["metadata_only"] is not True:
        raise ValueError("registration is metadata only, through the provenance record; nothing of the owner's or the family's is copied in")
    bn = s["banners"]
    if len(bn) != 1 or bn[0]["to"] != "botanical_shop.html" or bn[0]["urgent"] is not False or bn[0]["timer"] is not False or bn[0]["scarcity"] is not False or "任意" not in bn[0]["label"] or "デモ" not in bn[0]["label"]:
        raise ValueError("one calm, optional banner to the demo shop: no urgency, timer or scarcity")
    if len(s["not_built"]) != 3 or len(s["guards"]) != 7:
        raise ValueError("three things not built and seven guards")
    scan = json.dumps({k: v for k, v in s.items() if k not in ("note", "guards", "not_built")}, ensure_ascii=False) + html
    for w in BRAND_WORDS + URGENT:
        if w in scan:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or not csp.startswith("default-src 'none'") or "script-src" in csp or "<script" in html:
        raise ValueError("no script and the style is pinned by hash")
    hrefs = re.findall(r'href="([^"]*)"', html)
    if "<input" in html or "<form" in html or "<textarea" in html or "<image" in html or "http://" in html.replace("http://www.w3.org/2000/svg", "") or "https://" in html or sorted(hrefs) != sorted(["botanical_shop.html", "red_shop_lab.html#r1", "red_shop_lab.html#r2", "red_shop_lab.html#r3"]):
        raise ValueError("no input, no external reference; only the demo shop link and the three lab links")
    if html.count("<figure") != 6 or html.count('class="tag">登録前<') != 6 or "これはデモです" not in html or "休んでもかまいません" not in html:
        raise ValueError("six empty cards, a demo note and a rest")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/botanical_menu.json").read_text(encoding="utf-8"))
    (HERE / "play/botanical_menu.html").write_text(build_html(spec), encoding="utf-8")
    print("wrote play/botanical_menu.html")
