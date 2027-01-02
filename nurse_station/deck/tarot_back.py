#!/usr/bin/env python3
"""Tarot card BACK designs built from the owner's silhouette design (deck/tarot_back_silhouette.json: the outline traced from the owner's tile sheets, and the 36-colour palette of the colour sheet). The owner's pictures themselves are not stored.
The backs are ROTATION-SYMMETRIC: turned upside down they look the same, so a reversed card cannot be told from the back. The silhouette is not symmetric, so it is used as an upright/rotated PAIR about the card centre; every decoration is checked to map onto itself under a 180-degree turn.
  python deck/tarot_back.py   # writes play/tarot_back.json and play/tarot_back_gallery.html"""
import base64
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
import importlib.util as _ilu
_dhs = _ilu.spec_from_file_location("door_hanger", pathlib.Path(__file__).resolve().parent / "door_hanger.py")
dh = _ilu.module_from_spec(_dhs)
_dhs.loader.exec_module(dh)
S = json.loads((ROOT / "deck/tarot_back_silhouette.json").read_text(encoding="utf-8"))
W, H = 700, 1200                                   # a tarot card is 70 x 120 mm: 7 : 12
SIL_W, SIL_H = S["size"]
INK, PAPER = "#0b0b0b", "#f5f1e8"
PALETTE = S["palette36"]
ARCANA = ["愚者", "魔術師", "女教皇", "女帝", "皇帝", "教皇", "恋人", "戦車", "力", "隠者", "運命の輪", "正義", "吊るされた男", "死神", "節制", "悪魔", "塔", "星", "月", "太陽", "審判", "世界"]
PATTERN_COLOURS = [0, 6, 12, 18, 24, 30]           # one colour per mirrored pair of tiles in the pattern designs
LIGHT_BG, LIGHT_TILE, LIGHT_INK = "#f5f1e8", "#ffffff", "#0b0b0b"     # the LIGHT family: a paper-coloured card with ink silhouettes
MIN_CONTRAST = 3.0                                 # WCAG's threshold for graphics


def _lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(h):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


LIGHT_POP_OK = [k for k, c in enumerate(PALETTE) if contrast(c, LIGHT_BG) >= MIN_CONTRAST]            # colours that read on the paper-coloured card
_TILE_OK = [k for k, c in enumerate(PALETTE) if contrast(c, LIGHT_TILE) >= MIN_CONTRAST]               # colours that read on a white tile
LIGHT_PATTERN_COLOURS = [_TILE_OK[round(i * (len(_TILE_OK) - 1) / 5)] for i in range(6)]               # six of them, spread over the list


def sil(cx, cy, h, rot, fill):
    return {"t": "sil", "cx": cx, "cy": cy, "h": h, "rot": rot, "fill": fill}


def frame(bg, line):
    return [{"t": "rect", "x": 0, "y": 0, "w": W, "h": H, "rx": 28, "fill": bg, "stroke": None}, {"t": "rect", "x": 22, "y": 22, "w": W - 44, "h": H - 44, "rx": 12, "fill": None, "stroke": line}]


def centre_ornament(c):
    return [{"t": "line", "x1": 120, "y1": 600, "x2": 580, "y2": 600, "stroke": c}, {"t": "poly", "pts": [(350, 570), (380, 600), (350, 630), (320, 600)], "fill": c}]


def design_mono():
    return frame(INK, PAPER) + [sil(350, 325, 430, 0, PAPER), sil(350, 875, 430, 180, PAPER)] + centre_ornament(PAPER)


def design_pop(k):
    c = PALETTE[k]
    return frame(INK, "#ffffff") + [{"t": "rect", "x": 48, "y": 48, "w": 34, "h": H - 96, "rx": 0, "fill": c, "stroke": None}, {"t": "rect", "x": W - 82, "y": 48, "w": 34, "h": H - 96, "rx": 0, "fill": c, "stroke": None},
                                    sil(350, 325, 430, 0, c), sil(350, 875, 430, 180, c)] + centre_ornament(c)


def design_pattern(coloured):
    """3 x 4 tiles: cell i is upright for i < 6 and turned 180 degrees for i >= 6, so cell i and cell 11 - i mirror each other through the centre."""
    tw, th, gx, gy = 178, 236, 22, 24
    x0, y0 = (W - (3 * tw + 2 * gx)) / 2, (H - (4 * th + 3 * gy)) / 2
    out = frame(INK, PAPER)
    for i in range(12):
        r, c = divmod(i, 3)
        x, y = x0 + c * (tw + gx), y0 + r * (th + gy)
        col = PALETTE[PATTERN_COLOURS[min(i, 11 - i) % 6]] if coloured else PAPER
        out.append({"t": "rect", "x": x, "y": y, "w": tw, "h": th, "rx": 0, "fill": "#000000", "stroke": "#ffffff"})
        out.append(sil(x + tw / 2, y + th / 2, th - 30, 0 if i < 6 else 180, col))
    return out


def design_light_mono():
    return frame(LIGHT_BG, LIGHT_INK) + [sil(350, 325, 430, 0, LIGHT_INK), sil(350, 875, 430, 180, LIGHT_INK)] + centre_ornament(LIGHT_INK)


def design_light_pop(k):
    c = PALETTE[k]
    return frame(LIGHT_BG, LIGHT_INK) + [{"t": "rect", "x": 48, "y": 48, "w": 34, "h": H - 96, "rx": 0, "fill": c, "stroke": None}, {"t": "rect", "x": W - 82, "y": 48, "w": 34, "h": H - 96, "rx": 0, "fill": c, "stroke": None},
                                         sil(350, 325, 430, 0, c), sil(350, 875, 430, 180, c)] + centre_ornament(c)


def design_light_pattern(coloured):
    """The same 3 x 4 mirrored tiles, on a paper-coloured card: white tiles with ink borders, ink or colour silhouettes."""
    tw, th, gx, gy = 178, 236, 22, 24
    x0, y0 = (W - (3 * tw + 2 * gx)) / 2, (H - (4 * th + 3 * gy)) / 2
    out = frame(LIGHT_BG, LIGHT_INK)
    for i in range(12):
        r, c = divmod(i, 3)
        x, y = x0 + c * (tw + gx), y0 + r * (th + gy)
        col = PALETTE[LIGHT_PATTERN_COLOURS[min(i, 11 - i) % 6]] if coloured else LIGHT_INK
        out.append({"t": "rect", "x": x, "y": y, "w": tw, "h": th, "rx": 0, "fill": LIGHT_TILE, "stroke": LIGHT_INK})
        out.append(sil(x + tw / 2, y + th / 2, th - 30, 0 if i < 6 else 180, col))
    return out


def designs():
    d = {"mono": design_mono(), "pattern-mono": design_pattern(False), "pattern-pop": design_pattern(True)}
    for k in range(36):
        d["pop-%d" % k] = design_pop(k)
    d["light-mono"], d["light-pattern-mono"], d["light-pattern-pop"] = design_light_mono(), design_light_pattern(False), design_light_pattern(True)
    for k in LIGHT_POP_OK:
        d["light-pop-%d" % k] = design_light_pop(k)
    return d


# ---------- symmetry ----------
def _r(v):
    return round(float(v), 3)


def turned(p):
    """The same primitive after a 180-degree turn about the card centre."""
    t = p["t"]
    q = dict(p)
    if t == "rect":
        q["x"], q["y"] = W - p["x"] - p["w"], H - p["y"] - p["h"]
    elif t == "line":
        q["x1"], q["y1"], q["x2"], q["y2"] = W - p["x1"], H - p["y1"], W - p["x2"], H - p["y2"]
    elif t == "poly":
        q["pts"] = [(W - x, H - y) for x, y in p["pts"]]
    elif t == "sil":
        q["cx"], q["cy"], q["rot"] = W - p["cx"], H - p["cy"], (p["rot"] + 180) % 360
    return q


def canon(p):
    t = p["t"]
    if t == "rect":
        return (t, _r(p["x"]), _r(p["y"]), _r(p["w"]), _r(p["h"]), p["fill"], p["stroke"])
    if t == "line":
        a, b = sorted([(_r(p["x1"]), _r(p["y1"])), (_r(p["x2"]), _r(p["y2"]))])
        return (t, a, b, p["stroke"])
    if t == "poly":
        return (t, tuple(sorted((_r(x), _r(y)) for x, y in p["pts"])), p["fill"])
    return (t, _r(p["cx"]), _r(p["cy"]), _r(p["h"]), p["rot"] % 360, p["fill"])


def is_rotation_symmetric(prims):
    return sorted(map(canon, prims), key=repr) == sorted(map(lambda p: canon(turned(p)), prims), key=repr)


# ---------- SVG ----------
def sil_use(p):
    h = p["h"]
    w = h * SIL_W / SIL_H
    # width and height are required: a <use> of a <symbol> without them is stretched to the whole viewport (a bug that made the silhouettes about three times too large in the page version)
    return '<use href="#nef" width="%d" height="%d" transform="translate(%s %s) rotate(%d) scale(%s) translate(%s %s)" fill="%s"/>' % (SIL_W, SIL_H, _r(p["cx"]), _r(p["cy"]), p["rot"], _r(h / SIL_H), _r(-SIL_W / 2), _r(-SIL_H / 2), p["fill"])


def svg_inner(prims):
    out = []
    for p in prims:
        t = p["t"]
        if t == "rect":
            out.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s"%s/>' % (_r(p["x"]), _r(p["y"]), _r(p["w"]), _r(p["h"]), p["rx"], p["fill"] or "none", p["stroke"] or "none", ' stroke-width="4"' if p["stroke"] else ""))
        elif t == "line":
            out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="3"/>' % (p["x1"], p["y1"], p["x2"], p["y2"], p["stroke"]))
        elif t == "poly":
            out.append('<polygon points="%s" fill="%s"/>' % (" ".join("%s,%s" % pt for pt in p["pts"]), p["fill"]))
        else:
            out.append(sil_use(p))
    return "".join(out)


def symbol_defs():
    return '<symbol id="nef" viewBox="0 0 %d %d"><path fill-rule="evenodd" d="%s"/></symbol>' % (SIL_W, SIL_H, S["path"])


def standalone_svg(name):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d"><defs><path id="nef" fill-rule="evenodd" d="%s"/></defs>%s</svg>' % (W, H, W // 2, H // 2, S["path"], svg_inner(designs()[name]).replace('<use href="#nef"', '<use href="#nef"'))


# ---------- the three-card draw (deterministic) ----------
def shuffle22(seed):
    """An LCG shuffle of the 22 cards that the page repeats exactly; returns the order of card numbers."""
    state = seed & 0x7FFFFFFF
    a = list(range(22))
    for i in range(21, 0, -1):
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        j = (state >> 16) % (i + 1)                      # the HIGH bits: the low bits of an LCG have short periods
        a[i], a[j] = a[j], a[i]
    return a


def spread(seed):
    return shuffle22(seed)[:3]


def build():
    ds = designs()
    return {"format": "tarot-back/1", "isProvisional": True,
            "note": "Card backs built from the owner's silhouette design (outline traced once from the owner's tile sheets; the pictures themselves are not stored). Tarot is entertainment: not medical, legal or financial advice; no hurry; a rest is fine.",
            "card": {"width": W, "height": H, "ratio": "7:12", "mm": [70, 120]},
            "designs": {"mono": "white silhouette pair on black", "pattern-mono": "3 x 4 tiles, mirrored pairs, white", "pattern-pop": "3 x 4 tiles, mirrored pairs, palette colours", "pop-0..pop-35": "colour silhouette pair with side bars, one per palette colour",
                        "light-mono": "ink silhouette pair on a paper-coloured card", "light-pattern-mono": "3 x 4 white tiles with ink borders and ink silhouettes", "light-pattern-pop": "the same with colour silhouettes", "light-pop-K": "colour silhouette pair with side bars on paper, only for the palette colours that read on paper"},
            "light": {"background": LIGHT_BG, "tile": LIGHT_TILE, "ink": LIGHT_INK, "min_contrast": MIN_CONTRAST, "ink_contrast_on_background": round(contrast(LIGHT_INK, LIGHT_BG), 1),
                      "pop_allowed": LIGHT_POP_OK, "pop_excluded": [k for k in range(36) if k not in LIGHT_POP_OK], "pop_contrast": {str(k): round(contrast(PALETTE[k], LIGHT_BG), 2) for k in range(36)},
                      "pattern_colours": LIGHT_PATTERN_COLOURS, "pattern_contrast_on_tile": {str(k): round(contrast(PALETTE[k], LIGHT_TILE), 2) for k in LIGHT_PATTERN_COLOURS},
                      "why": "a colour is offered on the light card only if it reaches a 3 : 1 contrast with the paper (WCAG's level for graphics); the pale colours would disappear", "source": "the owner showed the designs on light cards with inverted colours; this family is built from that look"},
            "design_ids": list(ds), "rotation_symmetric": {k: is_rotation_symmetric(v) for k, v in ds.items()}, "palette36": PALETTE,
            "silhouette": {"size": [SIL_W, SIL_H], "loops": S["loops"], "points": S["points"], "path_chars": len(S["path"]), "source_sha256": S["source_sha256"], "orientation": "profile facing left; used as an upright/rotated pair"},
            "why_symmetric": "a card turned upside down looks the same from the back, so a reversed card cannot be recognised",
            "arcana": ARCANA, "draw": {"method": "LCG shuffle of 22 cards, first three; seeds 1, 2, 3 ...", "examples": {str(s): spread(s) for s in (1, 2, 3)}, "no_timer": True, "names_only": True},
            "provenance": {"owner_design": "the owner's tile sheets (a silhouette with colour variations), pasted by the owner; the owner asked to adopt the card-back design into the source code", "stored_in_repository": "the traced outline and the palette only", "subject": "a silhouette of an ancient sculpted bust (a long-public artwork); only the outline is used",
                           "rights": "the owner says it is their design; that cannot be checked from here; removed on request"},
            "rules": ["rotation-symmetric backs", "no timer, no pressure, a rest is always fine", "names of the cards only: no predictions, no advice", "no network, no storage"]}


CSS = """
html,body{margin:0;background:#ece6dc;color:#1c1917;font-family:"Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:860px;margin:0 auto;padding:16px}
.panel{background:#f3eee6;border-radius:14px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:17px;margin:0 0 6px}
.small{font-size:13px;color:#57534e}
button{font:inherit;padding:8px 12px;margin:3px;border:1px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:8px;cursor:pointer}
button.on{background:#1c1917;color:#f3eee6}
button:focus-visible{outline:3px solid #b9736c;outline-offset:2px}
.sw{width:30px;height:30px;padding:0;border-radius:6px;border:2px solid #1c1917}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-start}
.card{width:150px;padding:0;border:none;background:none}
.card svg{display:block;width:150px;height:auto;border-radius:8px}
.front{width:150px;height:257px;border:3px solid #1c1917;border-radius:10px;background:#fffaf1;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:20px;text-align:center}
.front .no{font-size:14px;color:#57534e}
.swatches{display:flex;flex-wrap:wrap;gap:4px}
.rest{text-align:center;padding:26px}
""".strip()

for _i in range(36):
    CSS += "\n.c%d{background:%s}" % (_i, PALETTE[_i])

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function back(id){var s=document.createElementNS(NS,"svg");s.setAttribute("viewBox","0 0 "+D.card.width+" "+D.card.height);s.setAttribute("aria-hidden","true");var u=document.createElementNS(NS,"use");u.setAttribute("href","#back-"+id);s.appendChild(u);return s}
var design="mono",family="dark",colour=0,seed=1,flipped=[false,false,false],resting=false;
function allowed(i){return family==="dark"||D.light.pop_allowed.indexOf(i)>=0}
function current(){var pre=family==="light"?"light-":"";return design==="pop"?pre+"pop-"+colour:pre+design}
var root=document.getElementById("app");
function lcg(s){var st=s&0x7fffffff,a=[];for(var i=0;i<22;i++)a.push(i);
  for(var k=21;k>0;k--){st=(Math.imul(st,1103515245)+12345)&0x7fffffff;var j=(st>>>16)%(k+1);var t=a[k];a[k]=a[j];a[j]=t}return a}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(resting){var r=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");var b=el("button",{type:"button"},"戻る");b.addEventListener("click",function(){resting=false;render()});r.appendChild(el("br"));r.appendChild(b);root.appendChild(r);return}
  var p1=el("div",{"class":"panel"});p1.appendChild(el("h2",null,"うらの デザイン"));
  [["dark","くろい カード"],["light","あかるい カード"]].forEach(function(f){var fb=el("button",{type:"button","aria-pressed":String(family===f[0])},f[1]);if(family===f[0])fb.className="on";fb.addEventListener("click",function(){family=f[0];if(!allowed(colour)){colour=D.light.pop_allowed[0]}render()});p1.appendChild(fb)});
  p1.appendChild(el("br"));
  [["mono","しろ と くろ"],["pop","いろつき"],["pattern-mono","もよう(しろ)"],["pattern-pop","もよう(いろ)"]].forEach(function(d){
    var b=el("button",{type:"button","aria-pressed":String(design===d[0])},d[1]);if(design===d[0])b.className="on";b.addEventListener("click",function(){design=d[0];render()});p1.appendChild(b)});
  if(design==="pop"){var sw=el("div",{"class":"swatches"});for(var i=0;i<36;i++){if(!allowed(i))continue;(function(i){var b=el("button",{type:"button","class":"sw c"+i,"aria-label":"いろ "+(i+1),"aria-pressed":String(colour===i)});b.addEventListener("click",function(){colour=i;render()});sw.appendChild(b)})(i)}p1.appendChild(sw)}
  p1.appendChild(el("p",{"class":"small"},"どの うらも、さかさまに しても おなじに みえるよ(さかさまの カードが うらから わからない)。"));root.appendChild(p1);
  var p2=el("div",{"class":"panel"});p2.appendChild(el("h2",null,"3まい ひいてみよう"));
  var order=lcg(seed).slice(0,3);var row=el("div",{"class":"row"});
  order.forEach(function(n,k){
    var b=el("button",{type:"button","class":"card","aria-label":flipped[k]?(n+" "+D.arcana[n]):"うら(おして ひらく)"});
    if(flipped[k]){var f=el("div",{"class":"front"});f.appendChild(el("div",{"class":"no"},String(n)));f.appendChild(el("div",null,D.arcana[n]));b.appendChild(f)}else b.appendChild(back(current()));
    b.addEventListener("click",function(){flipped[k]=!flipped[k];render()});row.appendChild(b)});
  p2.appendChild(row);
  var again=el("button",{type:"button"},"ひきなおす");again.addEventListener("click",function(){seed++;flipped=[false,false,false];render()});
  var z=el("button",{type:"button"},"休む");z.addEventListener("click",function(){resting=true;render()});
  p2.appendChild(again);p2.appendChild(z);
  p2.appendChild(el("p",{"class":"small"},"タロットは たのしむ ものです。なまえを みるだけで、みらいを いいあてる ものでは ありません。いそがなくて いいよ。"));root.appendChild(p2);
}
render();
})();
""".strip()

CSS = CSS + "\n" + dh.CSS
JS = JS.replace("function render(){", dh.JS_FN + "function render(){", 1)
_REST = 'var r=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");'
assert _REST in JS
JS = JS.replace(_REST, _REST + "r.insertBefore(doorHanger(),r.firstChild);", 1)
assert "doorHanger()" in JS


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    ds = designs()
    syms = dh.SYMBOL + symbol_defs() + "".join('<symbol id="back-%s" viewBox="0 0 %d %d">%s</symbol>' % (k, W, H, svg_inner(v)) for k, v in ds.items())
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>タロットの うらの デザイン</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>タロットの うらの デザイン</h1><p class=\"small\">あなたの デザインを もとに つくった カードの うらです。医療・法律・お金の助言ではありません。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, syms, blob, JS)


def main():
    (ROOT / "play/tarot_back.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "play/tarot_back_gallery.html").write_text(html(), encoding="utf-8")
    print("wrote play/tarot_back.json and play/tarot_back_gallery.html")


if __name__ == "__main__":
    sys.exit(main())
