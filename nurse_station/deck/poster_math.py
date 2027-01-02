#!/usr/bin/env python3
"""Poster plan 4, the serious-mathematician variant: a black page with text and logic. A definition C(n)=ceil(n/12), r(n)=12*C(n)-n, a lemma proved for every natural number and checked here for n = 1..5000, a table for 256, 744, 756 and an arbitrary n, the remark that a qubit count is not a signing key length, and the SHA-256 digest of the statements with EMPTY signature slots (the holder's own Ed25519 key; the chair never signs). Builds play/poster_math.html; checks play/poster_math.json. Standard library only.

  python deck/poster_math.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
CSS = "body{margin:0;background:#111;color:#eee;font-family:system-ui,sans-serif;padding:12px;display:flex;flex-direction:column;align-items:center}h1{font-size:18px}.demo{font-size:13px;background:#2a2410;border:1px solid #8a7a3a;border-radius:8px;padding:6px 10px;max-width:480px;color:#f3e7b0}svg{max-width:96vw;height:auto;border-radius:6px}p{font-size:14px;max-width:480px}.rest{font-size:13px}"
STATEMENTS = ["定義: C(n) = ⌈n / 12⌉, r(n) = 12·C(n) − n", "補題: 任意の自然数 n ≥ 1 について 0 ≤ r(n) ≤ 11", "補題: r(n) = 0 ⇔ 12 | n", "事実: 256 = 2^8, 744 = 2^3·3·31, 756 = 2^2·3^3·7", "注意: 量子ビット数は、署名の鍵の長さではない", "注意: 256量子ビットと、8スピンの256通り(2^8)は別"]


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def C(n):
    return -(-n // 12)


def r(n):
    return 12 * C(n) - n


def factor(n):
    out, p = {}, 2
    while n > 1:
        while n % p == 0:
            out[p] = out.get(p, 0) + 1
            n //= p
        p += 1
    return "·".join("%d%s" % (q, "" if e == 1 else "^%d" % e) for q, e in out.items())


def digest():
    return hashlib.sha256("\n".join(STATEMENTS).encode("utf-8")).hexdigest()


def rows():
    return [{"n": n, "factors": factor(n), "C": C(n), "r": r(n)} for n in (256, 744, 756)]


def poster_svg(s):
    t = lambda x, y, txt, size=15, fill="#eeeeee", anchor="start", fam="serif", w="normal": '<text x="%d" y="%d" font-size="%d" fill="%s" text-anchor="%s" font-family="%s" font-weight="%s">%s</text>' % (x, y, size, fill, anchor, fam, w, txt)
    o = ['<rect width="480" height="730" fill="#0d0d0d"/>', t(30, 44, "配置の補題(計画)", 24, "#ffffff", w="bold"), t(30, 68, "Sonnet Browser ・ 12量子ビットのカード", 14, "#9a9aa8"), '<line x1="30" y1="80" x2="450" y2="80" stroke="#555" stroke-width="1"/>']
    y = 110
    for st in STATEMENTS[:3]:
        o.append(t(30, y, st.replace("&", "&amp;").replace("<", "&lt;"), 15)); y += 26
    o.append(t(30, y, "(証明) 12(C−1) &lt; n ≤ 12C より 0 ≤ r &lt; 12。 r=0 ⇔ n=12C。 ∎", 14, "#b8c4ff")); y += 34
    o.append('<line x1="30" y1="%d" x2="450" y2="%d" stroke="#555"/>' % (y - 16, y - 16))
    cols = (30, 110, 300, 370)
    for x, h in zip(cols, ("n", "素因数分解", "C(n)", "r(n)")):
        o.append(t(x, y + 4, h, 14, "#9a9aa8", fam="sans-serif"))
    y += 30
    for row in s["table"]:
        for x, v in zip(cols, (row["n"], row["factors"], row["C"], row["r"])):
            o.append(t(x, y, str(v), 16, "#ffffff" if row["r"] == 0 else "#eeeeee", fam="monospace"))
        y += 28
    o.append(t(30, y, "n (任意)", 16, fam="monospace") + t(300, y, "⌈n/12⌉", 16, fam="monospace") + t(370, y, "12C−n", 16, fam="monospace")); y += 36
    o.append('<line x1="30" y1="%d" x2="450" y2="%d" stroke="#555"/>' % (y - 16, y - 16))
    for st in STATEMENTS[3:]:
        o.append(t(30, y, st, 14, "#d8d8d8")); y += 24
    o.append(t(30, y + 4, "参考(一般の知識・未確認): j(τ) = 1/q + 744 + 196884q + …, 744 = 3×248", 13, "#9a9aa8")); y += 34
    d = digest()
    o.append(t(30, y, "SHA-256(上の命題)", 14, "#9a9aa8", fam="sans-serif")); y += 20
    o.append(t(30, y, d[:32], 14, "#7fe0a8", fam="monospace")); y += 18
    o.append(t(30, y, d[32:], 14, "#7fe0a8", fam="monospace")); y += 30
    o.append('<rect x="30" y="%d" width="420" height="78" fill="none" stroke="#666" stroke-dasharray="5 4"/>' % (y - 16))
    o.append(t(40, y + 4, "署名の欄(空・未署名)", 14, "#ffffff", fam="sans-serif", w="bold"))
    o.append(t(40, y + 26, "保有者の Ed25519 署名: ＿＿＿＿＿＿＿＿", 14, fam="sans-serif"))
    o.append(t(40, y + 46, "耐量子署名(方式は未定): ＿＿＿＿＿＿＿＿", 14, fam="sans-serif")); y += 86
    o.append(t(40, y - 6, "議長(Claude)は署名しない", 13, "#9a9aa8", fam="sans-serif"))
    o.append('<rect x="0" y="650" width="480" height="60" fill="#e8e8e8"/><mask id="cut"><rect x="0" y="650" width="480" height="60" fill="#ffffff"/><text x="240" y="698" text-anchor="middle" font-size="46" font-family="serif" fill="#000000">Sonnet Browser</text></mask><rect x="0" y="650" width="480" height="60" fill="#0d0d0d" mask="url(#cut)"/>')
    o.append(t(240, 724, "できたこと: 計算と検査 ・ まだ: 署名と実機(計画・デモ)", 13, "#9a9aa8", "middle", "sans-serif"))
    return "".join(o)


def build_html(s):
    csp = "default-src 'none'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % _h(CSS)
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s"><title>ポスター第4案・数学者版(デモ)</title><style>%s</style></head>\n<body><h1>ポスター第4案・数学者版(デモ)</h1>'
            '<p class="demo">これはデモです。絵と文字はコードで描いたオリジナルです。署名は、していません(欄は空)。実機では動かしていません。</p>'
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 730" width="480" height="730" role="img" aria-label="mathematician poster, black background"><title>mathematician poster, black background (code-drawn)</title>%s</svg>'
            '<p class="rest">休んでもかまいません。</p></body></html>\n') % (csp, CSS, poster_svg(s))


def check(s, html):
    if s.get("format") != "poster-math/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional poster-math/1")
    for needle in ("FICTIONAL", "code-drawn", "Nothing is signed", "not a key length", "no hardware", "never signs", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s["statements"] != STATEMENTS or s["digest_sha256"] != digest():
        raise ValueError("the statements and their digest must match")
    if s["table"] != rows():
        raise ValueError("the table must be recomputed")
    if [(x["n"], x["C"], x["r"]) for x in s["table"]] != [(256, 22, 8), (744, 62, 0), (756, 63, 0)]:
        raise ValueError("table values")
    for n in range(1, 5001):
        if not (0 <= r(n) <= 11) or (r(n) == 0) != (n % 12 == 0) or C(n) * 12 < n or (C(n) - 1) * 12 >= n:
            raise ValueError("lemma fails at %d" % n)
    sg = s["signatures"]
    if sg != {"ed25519_holder": None, "post_quantum": None, "post_quantum_scheme": "undecided", "signed_by_claude": False, "chair_signs": False, "qubit_count_is_key_length": False, "quantum_hardware_used": False}:
        raise ValueError("signature slots must be empty and the chair never signs")
    blob = json.dumps({k: v for k, v in s.items() if k != "note"}, ensure_ascii=False)
    for w in ("署名済み", "署名しました", "今すぐ", "限定", "催促", "お会計", "IBM", "@", "Monroe", "治る", "診断"):
        if w in blob or w in html:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "<script" in html or "<input" in html or "<image" in html or "href=" in html or "https://" in html or 'style="' in html:
        raise ValueError("style pinned by hash; no script, input, image, link or style attribute")
    if "<mask" not in html or "これはデモです" not in html or "署名の欄(空・未署名)" not in html or digest() not in html.replace("</text><text", "").replace('"', "") and (digest()[:32] not in html or digest()[32:] not in html) or "休んでもかまいません" not in html:
        raise ValueError("knockout, demo, empty signature box, digest and rest lines")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/poster_math.json").read_text(encoding="utf-8"))
    (HERE / "play/poster_math.html").write_text(build_html(spec), encoding="utf-8")
    print("wrote play/poster_math.html")
