#!/usr/bin/env python3
"""An ORIGINAL, code-drawn poster for the Sonnet Browser, two invented '99-point' example sheets (Gemini-Candy variant and Sonnet-browser variant, provisional DEMO scores) and the honest-marketing rules. Builds play/poster_plan.html and checks play/poster_plan.json.
No photo, no person, no celebrity, no third-party trademark or licence statement, no pressure. Deterministic; standard library only.

  python deck/poster_plan.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
CSS = "body{margin:0;background:#f4efe6;color:#2b2350;font-family:system-ui,sans-serif;padding:12px;display:flex;flex-direction:column;align-items:center}h1{font-size:18px}h2{font-size:15px;margin:12px 0 4px}.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;max-width:480px}svg{max-width:96vw;height:auto;border-radius:10px}ol,ul{max-width:480px;font-size:14px}table{border-collapse:collapse;font-size:14px;max-width:480px}td,th{border:1px solid #b9a98f;padding:4px 8px}.rest{font-size:13px}"


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def poster_svg():
    """A flat, original poster: a record-like disc, a quiet bow made of two curves, and the words. No photo, no person."""
    o = ['<rect width="480" height="560" fill="#e9e1d3"/>', '<circle cx="240" cy="210" r="120" fill="#1e1b2e"/>', '<circle cx="240" cy="210" r="44" fill="#c0796f"/>', '<circle cx="240" cy="210" r="5" fill="#e9e1d3"/>']
    for i in range(24):
        a = i * 15
        o.append('<line x1="240" y1="70" x2="240" y2="52" stroke="#1e1b2e" stroke-width="3" transform="rotate(%d 240 210)"/>' % a)
    o.append('<path d="M150 400 C190 340 230 380 240 400 C250 380 290 340 330 400 C290 440 250 420 240 400 C230 420 190 440 150 400 Z" fill="#1e1b2e"/><circle cx="240" cy="400" r="9" fill="#c0796f"/>')
    o.append('<text x="240" y="490" text-anchor="middle" font-size="30" font-family="serif" fill="#2b2350">Sonnet Browser</text><text x="240" y="520" text-anchor="middle" font-size="14" fill="#2b2350">しずかに、ことばで探す(デモ)</text>')
    return "".join(o)


def build_html(s):
    csp = "default-src 'none'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % _h(CSS)
    rows = "".join("<tr><td>%s</td><td>%d</td></tr>" % (k, v) for k, v in s["example_sheets"][0]["scores"].items())
    rows2 = "".join("<tr><td>%s</td><td>%d</td></tr>" % (k, v) for k, v in s["example_sheets"][1]["scores"].items())
    rules = "".join("<li>%s</li>" % r for r in s["marketing_rules"])
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s"><title>ポスター案(デモ)</title><style>%s</style></head>\n<body><h1>ポスター案と99点の例(デモ)</h1>'
            '<p class="demo">これはデモです。絵はすべてコードで描いたオリジナルで、写真も人物も、他社の印や許諾の文も使いません。点数は仮で、あなたが見直すための例です。</p>'
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 560" width="480" height="560" role="img" aria-label="original poster"><title>original code-drawn poster</title>%s</svg>'
            '<h2>例の表A: %s(仮・創作)</h2><table>%s</table><h2>例の表B: %s(仮・創作)</h2><table>%s</table><h2>宣伝の規則</h2><ul>%s</ul><p class="rest">休んでもかまいません。</p></body></html>\n') % (csp, CSS, poster_svg(), s["example_sheets"][0]["label"], rows, s["example_sheets"][1]["label"], rows2, rules)


def check(s, html):
    if s.get("format") != "poster-plan/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional poster-plan/1")
    for needle in ("FICTIONAL", "code-drawn", "is stored or used", "third-party", "no real person", "provisional", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    ex = s["example_sheets"]
    if [e["id"] for e in ex] != ["gemini_candy", "sonnet_browser"] or any(e["invented"] is not True or e["real_person_used"] is not False or e["max_score"] != 99 or max(e["scores"].values()) != 99 or len(e["scores"]) != 5 for e in ex):
        raise ValueError("two invented example sheets, five items each, top score 99, no real person")
    poster = s["poster"]
    if poster["drawn_by"] != "code" or poster["photos_used"] is not False or poster["people_shown"] is not False or poster["third_party_marks"] is not False or poster["licence_statement"] is not False:
        raise ValueError("original poster: code-drawn, no photo, no person, no third-party marks or licence statements")
    refused = {r["what"]: r for r in s["refused"]}
    if set(refused) != {"the third owner-supplied advertising photo as a marketing asset", "real persons' names as personas or endorsers", "the sexualized fairy pictures in any marketing"}:
        raise ValueError("three refused items, as decided")
    if len(s["marketing_rules"]) != 7 or any(w in s["marketing_rules"][i] for i, w in ((0, "Monroe"), (1, "Monroe"))):
        raise ValueError("seven marketing rules")
    blob = json.dumps({k: v for k, v in s.items() if k not in ("note", "refused", "marketing_rules")}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "残りわずか", "催促", "お会計", "IBM", "@", "Monroe", "モンロー", "植村", "蜷川", "MIKA"):
        if w in blob:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "<script" in html or "<input" in html or "<image" in html or "href=" in html or "https://" in html:
        raise ValueError("style pinned by hash; no script, input, image or link")
    if "これはデモです" not in html or "休んでもかまいません" not in html:
        raise ValueError("demo and rest lines")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/poster_plan.json").read_text(encoding="utf-8"))
    (HERE / "play/poster_plan.html").write_text(build_html(spec), encoding="utf-8")
    print("wrote play/poster_plan.html")
