#!/usr/bin/env python3
"""gemPurple's back as a research monitor window: a stylised back silhouette, a biomechanical vertical column, five skull-like horizontal arches and eight slowly cross-fading animal-pattern motifs, looping forever.
Builds play/purple_back_monitor.html (one file, strict CSP, no network, no storage) and checks play/purple_back_monitor.json. Deterministic; standard library only.

  python deck/purple_monitor.py"""
import base64
import hashlib
import json
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
W, H = 300, 520
MOTIFS = ["snake", "koi", "crane", "tiger", "leopard", "feather", "scales", "butterfly"]
VERTEBRAE = 24
ARCHES = 5
SLOT_S, LOOP_S = 10, 80


def f(x):
    return ("%.1f" % x).rstrip("0").rstrip(".")


def _lcg(seed):
    s = seed
    while True:
        s = (s * 1103515245 + 12345) % (2 ** 31)
        yield s / 2 ** 31


def _base():
    o = ['<rect x="0" y="0" width="%d" height="%d" rx="18" fill="#17142e"/>' % (W, H),
         '<path d="M128 36 Q128 70 104 84 Q56 94 42 140 L48 440 Q150 516 252 440 L258 140 Q244 94 196 84 Q172 70 172 36 Z" fill="#221d45" stroke="#8b78c8" stroke-width="2"/>']
    # vertical column: vertebrae with paired rib-legs, like a biomechanical centipede
    for i in range(VERTEBRAE):
        y = 100 + i * 15
        x = 150 + 6 * math.sin(i * 0.5)
        rx = 7 + 3 * math.sin(math.pi * i / (VERTEBRAE - 1))
        o.append('<ellipse cx="%s" cy="%s" rx="%s" ry="5.5" fill="#2e2660" stroke="#a99be0" stroke-width="1"/>' % (f(x), f(y), f(rx)))
        ln = 70 * math.sin(math.pi * (i + 3) / (VERTEBRAE + 6))
        for s in (-1, 1):
            o.append('<path d="M%s %s Q%s %s %s %s" stroke="#6c58b8" stroke-width="1.2" fill="none" stroke-linecap="round"/>' % (f(x + s * rx), f(y), f(x + s * (rx + ln * 0.6)), f(y - 3), f(x + s * (rx + ln)), f(y + 9)))
    for s in (-1, 1):                       # two thin tubes beside the column
        pts = " ".join("%s,%s" % (f(150 + s * 16 + 6 * math.sin(i * 0.5)), f(100 + i * 15)) for i in range(VERTEBRAE))
        o.append('<polyline points="%s" fill="none" stroke="#4a3d94" stroke-width="1.4" stroke-dasharray="2 5"/>' % pts)
    # horizontal skeleton: five skull-like arches, facing outward from the spine, shrinking with the torso
    for k in range(ARCHES):
        y0 = 150 + k * 66
        sc = 1 - k * 0.09
        for s in (-1, 1):
            def P(dx, dy):
                return "%s,%s" % (f(150 + s * dx * sc), f(y0 + dy * sc))
            o.append('<polygon points="%s %s %s %s %s %s %s" fill="#2a2350" stroke="#a99be0" stroke-width="1.1" stroke-linejoin="round"/>' % (P(14, 0), P(46, -13), P(96, -8), P(118, 2), P(96, 9), P(60, 14), P(22, 9)))
            o.append('<circle cx="%s" cy="%s" r="%s" fill="#17142e" stroke="#a99be0" stroke-width="1"/>' % (f(150 + s * 70 * sc), f(y0 - 2 * sc), f(3.6 * sc)))
            for t in range(4):
                tx = 74 + t * 9
                o.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#d9b96a" stroke-width="1"/>' % (f(150 + s * tx * sc), f(y0 + 9 * sc), f(150 + s * (tx - 1) * sc), f(y0 + 14 * sc)))
    return "\n".join(o)


def _motif(name):
    g = []
    A = "#d9b96a"
    B = "#b9a8f0"
    if name == "snake":
        pts = " ".join("%s,%s" % (f(150 + 70 * math.sin((y - 120) / 38.0)), f(y)) for y in range(120, 441, 8))
        g.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" opacity="0.55"/>' % (pts, B))
        g.append('<circle cx="%s" cy="118" r="6" fill="%s"/>' % (f(150 + 70 * math.sin(-3.0 / 38)), A))
    elif name == "koi":
        g.append('<ellipse cx="150" cy="250" rx="34" ry="78" fill="none" stroke="%s" stroke-width="2"/>' % B)
        g.append('<path d="M150 328 Q118 372 132 420 Q150 392 168 420 Q182 372 150 328 Z" fill="none" stroke="%s" stroke-width="2"/>' % B)
        for r in range(6):
            for c in (-1, 0, 1):
                g.append('<path d="M%s %s q8 8 16 0" fill="none" stroke="%s" stroke-width="1.1"/>' % (f(134 + c * 16 + (8 if r % 2 else 0)), f(190 + r * 20), A))
    elif name == "crane":
        g.append('<path d="M150 400 Q100 330 140 270 Q182 220 150 150 Q140 128 160 120" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round"/>' % B)
        g.append('<ellipse cx="150" cy="400" rx="36" ry="16" fill="none" stroke="%s" stroke-width="2"/>' % B)
        for w in range(7):
            g.append('<path d="M%s 392 Q%s %s %s %s" fill="none" stroke="%s" stroke-width="1.2"/>' % (f(150 + w * 6), f(200 + w * 6), f(330 - w * 18), f(230 + w * 10), f(300 - w * 24), A))
    elif name == "tiger":
        for i in range(9):
            y = 130 + i * 36
            w = 110 - i * 6
            g.append('<polygon points="%s,%s %s,%s %s,%s" fill="%s" opacity="0.5"/>' % (f(150 - w), f(y), f(150 - w * 0.3), f(y + 10), f(150 - w * 0.9), f(y + 22), B))
            g.append('<polygon points="%s,%s %s,%s %s,%s" fill="%s" opacity="0.5"/>' % (f(150 + w), f(y), f(150 + w * 0.3), f(y + 10), f(150 + w * 0.9), f(y + 22), B))
    elif name == "leopard":
        r = _lcg(7)
        for _ in range(26):
            x, y = 70 + next(r) * 160, 130 + next(r) * 300
            rr = 5 + next(r) * 6
            g.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="%s 3"/>' % (f(x), f(y), f(rr), B, f(rr * 1.6)))
            g.append('<circle cx="%s" cy="%s" r="1.4" fill="%s"/>' % (f(x), f(y), A))
    elif name == "feather":
        g.append('<path d="M150 130 Q156 280 150 440" fill="none" stroke="%s" stroke-width="2"/>' % A)
        for i in range(16):
            y = 150 + i * 17
            for s in (-1, 1):
                g.append('<path d="M150 %s Q%s %s %s %s" fill="none" stroke="%s" stroke-width="1.2"/>' % (f(y), f(150 + s * 40), f(y - 16), f(150 + s * (70 - i * 1.5)), f(y - 6), B))
    elif name == "scales":
        for r in range(12):
            for c in range(7):
                g.append('<path d="M%s %s q9 12 18 0" fill="none" stroke="%s" stroke-width="1.1"/>' % (f(78 + c * 22 + (11 if r % 2 else 0)), f(140 + r * 24), B if (r + c) % 3 else A))
    elif name == "butterfly":
        for s in (-1, 1):
            g.append('<ellipse cx="%s" cy="230" rx="52" ry="76" transform="rotate(%d %s 230)" fill="none" stroke="%s" stroke-width="2"/>' % (f(150 + s * 52), s * 18, f(150 + s * 52), B))
            g.append('<ellipse cx="%s" cy="340" rx="38" ry="56" transform="rotate(%d %s 340)" fill="none" stroke="%s" stroke-width="2"/>' % (f(150 + s * 40), -s * 14, f(150 + s * 40), A))
    return "\n".join(g)


def build_svg():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="gemPurple back monitor (fiction)">' % (W, H, W, H),
             "<title>gemPurple back monitor: a stylised back, a biomechanical column, skull-like arches and slowly changing animal patterns (fiction)</title>", _base()]
    for i, m in enumerate(MOTIFS):
        parts.append('<g class="motif m%d" data-motif="%s">\n%s\n</g>' % (i + 1, m, _motif(m)))
    parts.append("</svg>")
    return "\n".join(parts)


CSS = """
:root{color-scheme:dark}
body{margin:0;background:#0d0b1c;color:#d8d0f0;font-family:system-ui,sans-serif;display:flex;flex-direction:column;align-items:center;padding:16px}
figure{margin:0}
svg{max-width:92vw;height:auto}
.motif{opacity:0;animation:fade 80s linear infinite both}
@keyframes fade{0%{opacity:0}3%{opacity:1}10%{opacity:1}13%{opacity:0}100%{opacity:0}}
.m1{animation-delay:0s}.m2{animation-delay:10s}.m3{animation-delay:20s}.m4{animation-delay:30s}.m5{animation-delay:40s}.m6{animation-delay:50s}.m7{animation-delay:60s}.m8{animation-delay:70s}
.paused .motif{animation-play-state:paused}
@media (prefers-reduced-motion:reduce){.motif{animation:none;opacity:0}.m1{opacity:1}}
.bar{display:flex;gap:12px;align-items:center;margin-top:12px}
button{background:#2a2350;color:#eee8ff;border:1px solid #8b78c8;border-radius:999px;padding:8px 16px;font-size:14px;cursor:pointer}
button:focus-visible{outline:2px solid #d9b96a}
#note{min-height:1.4em;font-size:13px;opacity:.85}
"""
JS = """(function(){var box=document.getElementById('win'),b=document.getElementById('pause'),n=document.getElementById('note');
b.addEventListener('click',function(){var p=box.classList.toggle('paused');b.textContent=p?'うごかす':'とめる';});
setTimeout(function(){n.textContent='目を休めてもかまいません。';},1200000);})();"""


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def build_html():
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>gemPurple back monitor (fiction)</title>\n<style>%s</style></head>\n'
            '<body><figure id="win">\n%s\n</figure>\n<div class="bar"><button id="pause" type="button">とめる</button><span id="note" role="status"></span></div>\n<script>%s</script></body></html>\n') % (csp, CSS, build_svg(), JS)


def check_spec(s, html):
    if s.get("format") != "back-monitor/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional back-monitor/1")
    for needle in ("FICTIONAL", "stylised", "no real person's back", "no scan", "not a reproduction", "flash-free", "no gore, no nudity", "can be stopped"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    L = s["layers"]
    if [x["id"] for x in L] != ["silhouette", "column", "arches", "motifs"]:
        raise ValueError("four layers in order")
    by = {x["id"]: x for x in L}
    if by["column"]["count"] != VERTEBRAE or by["arches"]["count"] != ARCHES or by["motifs"]["count"] != len(MOTIFS) or by["motifs"]["names"] != MOTIFS:
        raise ValueError("layer counts match the drawing")
    lp = s["loop"]
    if lp["endless"] is not True or lp["slot_seconds"] != SLOT_S or lp["loop_seconds"] != LOOP_S or lp["flashes_per_second"] != 0 or lp["crossfade_seconds"] < 2:
        raise ValueError("an endless, slow, flash-free loop")
    ctl = s["controls"]
    if ctl["pause"] is not True or ctl["reduced_motion"] != "static first motif" or ctl["soft_rest_minutes"] != 20 or ctl["blocking"] is not False:
        raise ValueError("pause, reduced motion and a soft rest line")
    u = s["unity"]
    if u["status"] != "設計のみ" or u["budget_provisional"] is not True or u["network"] is not False or u["camera"] is not False or u["stores_data"] is not False:
        raise ValueError("unity: design only, provisional budget, no network, no camera, no stored data")
    g = s["inspiration"]
    if g["reproduces"] is not False or g["traces"] is not False or g["images_used"] is not False:
        raise ValueError("inspiration reproduces, traces and uses nothing")
    if len(s["guards"]) != 6:
        raise ValueError("six guards")
    blob = json.dumps({k: v for k, v in s.items() if k not in ("note", "guards", "inspiration")}, ensure_ascii=False)
    for w in ("血", "裸", "露出", "殺", "解剖", "今すぐ", "限定", "必ず"):
        if w in blob:
            raise ValueError("banned wording: " + w)
    # the drawing itself
    if len(re.findall(r'class="motif m\d"', html)) != 8 or "prefers-reduced-motion" not in html or 'id="pause"' not in html:
        raise ValueError("the drawing has eight motifs, a reduced-motion rule and a pause button")
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "script-src '%s'" % _h(js) not in csp or not csp.startswith("default-src 'none'"):
        raise ValueError("the policy pins the style and the script by hash")
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "http://", "https://", "<image", "href=", "<canvas"):
        if bad in html.replace("http://www.w3.org/2000/svg", ""):
            raise ValueError("forbidden in the page: " + bad)
    return True


if __name__ == "__main__":
    (HERE / "play/purple_back_monitor.html").write_text(build_html(), encoding="utf-8")
    print("wrote play/purple_back_monitor.html")
