#!/usr/bin/env python3
"""Harp meetings: two scoring frames for poster plan 2, the design philosophy of the Sonnet Browser stated as a PLAN (a research application for music researchers that would provide hologram devices to composite 3D images of music for plays into ballet performers and films), three invented meetings, and two code-drawn harp pictures placed beside the philosophy (the owner's harp photos are not stored; only their shapes were read in words).
Builds play/harp_meeting.html, checks play/harp_meeting.json. Deterministic; standard library only.

  python deck/harp_meeting.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
CSS = "body{margin:0;background:#f7f2ea;color:#2b2350;font-family:system-ui,sans-serif;padding:12px;display:flex;flex-direction:column;align-items:center}h1{font-size:18px}h2{font-size:15px;margin:14px 0 4px}.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;max-width:520px}.row{display:flex;flex-wrap:wrap;gap:12px;max-width:520px;align-items:flex-start}svg{border-radius:10px;background:#fffdf8}table{border-collapse:collapse;font-size:14px;max-width:520px;margin:4px 0}td,th{border:1px solid #b9a98f;padding:4px 8px}p,li{font-size:14px;max-width:520px}.rest{font-size:13px}"
PHILOSOPHY = "Sonnet Browser は、戯曲のための音楽を、バレエの奏者や、映画の中の3D映像に合成するための、ホログラム装置を提供する、音楽研究者向けのアプリケーション(計画)である。"


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def harp_svg(body, trim, label):
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 130 200" width="190" height="292" role="img" aria-label="%s"><title>%s</title>' % (label, label)]
    for i in range(14):
        x = 40 + i * 4
        top = 28 + (x - 38) * 0.5
        bot = 178 if x <= 62 else 182 - (x - 62) * 3.5
        o.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#9a9aa8" stroke-width="1"/>' % (x, top, x, bot))
    o.append('<path d="M34 22 C62 2 100 16 98 56" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round"/>' % body)
    o.append('<line x1="34" y1="22" x2="34" y2="180" stroke="%s" stroke-width="7" stroke-linecap="round"/>' % body)
    o.append('<line x1="98" y1="56" x2="62" y2="182" stroke="%s" stroke-width="9" stroke-linecap="round"/>' % body)
    o.append('<rect x="24" y="180" width="54" height="9" rx="3" fill="%s"/>' % trim)
    for k in range(3):
        o.append('<circle cx="%d" cy="16" r="2.6" fill="%s"/>' % (34 + k * 0, trim) if False else '<circle cx="34" cy="%d" r="3" fill="%s"/>' % (40 + k * 22, trim))
    o.append("</svg>")
    return "".join(o)


def build_html(s):
    csp = "default-src 'none'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % _h(CSS)
    frames = "".join('<h2>%s</h2><table>%s<tr><th>合計(仮)</th><th>%d</th></tr></table>' % (f["title"], "".join("<tr><td>%s</td><td>%d / 20</td></tr>" % (k, v) for k, v in f["scores"].items()), sum(f["scores"].values())) for f in s["scoring_frames"])
    meet = "".join("<h2>会議%d: %s</h2><ul>%s</ul><p><strong>まとめ(提案):</strong> %s</p>" % (i + 1, m["topic"], "".join("<li>%s: %s</li>" % (a, t) for a, t in m["voices"].items()), m["proposal"]) for i, m in enumerate(s["meetings"]))
    pics = "".join('<figure style="margin:0"></figure>' if False else "<div>%s<p>%s</p></div>" % (harp_svg(c, t, p["label"]), p["read_in_words"]) for p, (c, t) in zip(s["harp_pictures"], (("#b8903a", "#7a5a1e"), ("#e0b878", "#8a6a3a"))))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s"><title>ハープの会議(デモ)</title><style>%s</style></head>\n<body><h1>ハープと設計思想の会議(デモ)</h1>'
            '<p class="demo">これはデモです。登場人物は創作で、実在の人物は出ません。ハープの絵はコードで描いた簡略な絵で、送られた写真は、保存も貼り込みもしていません。点数は仮で、私の見立てです。</p>'
            '<h2>設計思想(計画)</h2><p>%s</p><p>まだ作っていません。ホログラム装置は、私たちでは作れないため、提供は、計画です。</p><div class="row">%s</div>%s%s<p class="rest">休んでもかまいません。</p></body></html>\n') % (csp, CSS, s["philosophy"], pics, frames, meet)


def check(s, html):
    if s.get("format") != "harp-meeting/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional harp-meeting/1")
    for needle in ("FICTIONAL", "code-drawn", "not stored", "read in words", "third-party", "no real person", "a plan", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s["philosophy"] != PHILOSOPHY or s["status"] != "a plan, not built" or s["hologram_device_built"] is not False or s["hologram_device_in_scope_of_this_project"] is not False:
        raise ValueError("the philosophy as given, stated as a plan, with no device built")
    fr = s["scoring_frames"]
    if [f["id"] for f in fr] != ["look", "philosophy_fit"] or any(len(f["scores"]) != 5 or any(not 0 <= v <= 20 for v in f["scores"].values()) or f["scored_by"] != "Claude, a provisional view" for f in fr):
        raise ValueError("two scoring frames, five items of 20 each, scored as a provisional view")
    if len(s["meetings"]) != 3 or any(m["chair_votes"] is not False or m["chair_signs"] is not False or set(m["voices"]) != {"red", "blue", "green", "yellow", "purple"} or m["decided"] is not False for m in s["meetings"]):
        raise ValueError("three invented meetings, the five gems speak, the chair neither votes nor signs, nothing decided for the owner")
    pics = s["harp_pictures"]
    if len(pics) != 2 or any(p["source_picture_stored"] is not False or p["copied"] is not False or p["drawn_by"] != "code" or p["read_by"] != "Claude, in words" for p in pics):
        raise ValueError("two harp pictures read in words, drawn in code, sources neither stored nor copied")
    blob = json.dumps({k: v for k, v in s.items() if k != "note"}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "催促", "お会計", "IBM", "@", "Monroe", "植村", "蜷川", "治る", "診断"):
        if w in blob or w in html:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "<script" in html or "<input" in html or "<image" in html or "href=" in html or "https://" in html:
        raise ValueError("style pinned by hash; no script, input, image or link")
    if s["philosophy"] not in html or "まだ作っていません" not in html or "これはデモです" not in html or "休んでもかまいません" not in html:
        raise ValueError("the page states the philosophy, that it is not built, the demo and a rest")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/harp_meeting.json").read_text(encoding="utf-8"))
    (HERE / "play/harp_meeting.html").write_text(build_html(spec), encoding="utf-8")
    print("wrote play/harp_meeting.html")
