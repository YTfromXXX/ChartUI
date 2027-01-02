#!/usr/bin/env python3
"""The Colour Magician: an all-ages page (separate from the 18+ app, like the children's page) with an ORIGINAL glassware background drawn in code and a colour-mixing guide.
The background borrows only the idea of a white table with clear glasses, marbles, coloured liquids and long shadows; it has no label, no text, no logo, no person.
Nothing is stored or sent. The Magician is a hat-and-star icon with no face."""
import base64
import hashlib
import importlib.util as _ilu
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name):
    sp = _ilu.spec_from_file_location(name, pathlib.Path(__file__).resolve().parent / (name + ".py"))
    m = _ilu.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


dh = _load("door_hanger")
COLOURS = [("pink", "もも", "#e0457b"), ("blue", "あお", "#1f6fe0"), ("green", "みどり", "#2fa84f"), ("yellow", "きいろ", "#f1d52b")]
NAMES = {("pink", "blue"): "あおむらさき", ("blue", "green"): "あおみどり", ("green", "yellow"): "きみどり", ("pink", "yellow"): "だいだい", ("pink", "green"): "くすんだ はいいろ", ("blue", "yellow"): "みどり"}
PAIRS = [tuple(sorted(p, key=lambda k: [c[0] for c in COLOURS].index(k))) for p in NAMES]
PAIRS = sorted(PAIRS, key=lambda p: ([c[0] for c in COLOURS].index(p[0]), [c[0] for c in COLOURS].index(p[1])))
SEED = 20270103
BG_W, BG_H = 400, 600


def _hex(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b):
    """A simple stand-in for mixing paints: the geometric mean of each channel, sqrt(a*b). (A plain multiply made pink+blue almost black; an average made blue+yellow grey.) It is a teaching model, not physics."""
    x, y = _hex(a), _hex(b)
    return "#%02x%02x%02x" % tuple(round((p * q) ** 0.5) for p, q in zip(x, y))


HEX = {k: h for k, _, h in COLOURS}


def _lcg(seed):
    st = [seed & 0x7FFFFFFF]

    def nxt(n):
        st[0] = (st[0] * 1103515245 + 12345) & 0x7FFFFFFF
        return (st[0] >> 16) % n
    return nxt


def quiz_pair(seed):
    return PAIRS[_lcg(seed)(len(PAIRS))]


def background():
    """Original glassware scene as SVG elements: long shadows, clear glasses (top view), coloured liquids, marbles, a mint leaf. No text."""
    r = _lcg(SEED)
    out = []
    for i in range(7):                                                   # long diagonal shadows
        x, y = r(BG_W), r(BG_H)
        out.append('<rect x="%d" y="%d" width="38" height="170" rx="19" transform="rotate(-38 %d %d)" fill="#8a94a6" fill-opacity="0.16"/>' % (x, y, x, y))
    for i in range(16):                                                  # glasses seen from above: a ring, a faint fill, a highlight; some hold colour
        x, y, rad = r(BG_W), r(BG_H), 22 + r(22)
        fill = HEX[COLOURS[r(4)][0]] if r(3) == 0 else "#dfe9f5"
        out.append('<circle cx="%d" cy="%d" r="%d" fill="%s" fill-opacity="0.42" stroke="#9fb3cc" stroke-width="2"/>' % (x, y, rad, fill))
        out.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#ffffff" stroke-opacity="0.7" stroke-width="2"/>' % (x, y, rad // 2))
    for k in range(4):                                                   # bottle shapes, no label: a pear-shaped body and a neck, in the four colours
        x, y, rot = 40 + r(BG_W - 80), 40 + r(BG_H - 80), r(360)
        c = HEX[COLOURS[k][0]]
        out.append('<g transform="translate(%d %d) rotate(%d)"><path d="M-14,-46 h28 v12 c10,10 22,26 22,52 c0,22 -14,32 -36,32 c-22,0 -36,-10 -36,-32 c0,-26 12,-42 22,-52 z" fill="%s" fill-opacity="0.78" stroke="#ffffff" stroke-opacity="0.6" stroke-width="2"/></g>' % (x, y, rot, c))
    for i in range(10):                                                  # marbles
        x, y, rad = r(BG_W), r(BG_H), 6 + r(6)
        c = HEX[COLOURS[r(4)][0]] if r(2) == 0 else "#cfd8e6"
        out.append('<circle cx="%d" cy="%d" r="%d" fill="%s" fill-opacity="0.75"/><circle cx="%d" cy="%d" r="%d" fill="#ffffff" fill-opacity="0.85"/>' % (x, y, rad, c, x - rad // 3, y - rad // 3, max(2, rad // 3)))
    out.append('<path d="M200,300 c10,-16 26,-14 30,0 c-14,6 -24,8 -30,0 z" fill="#5cc25a" fill-opacity="0.9"/>')      # a mint-like leaf
    return "".join(out)


def build():
    return {"schema": "colour-magician/1", "date": "2027-01-03", "audience": "all ages; a separate page from the main app, collects nothing",
            "borrowed_idea": "a white table with clear glasses, marbles, coloured liquids and long shadows (from a product photo that is NOT stored or used: its bottles carry a company's name)",
            "background": {"text_inside": False, "logo": False, "person": False, "seed": SEED, "size": [BG_W, BG_H]},
            "colours": [{"id": k, "name": n, "hex": h} for k, n, h in COLOURS], "mix_rule": "geometric mean per channel, sqrt(a*b): a simple teaching model, not physics",
            "pairs": [{"a": a, "b": b, "name": NAMES[(a, b)], "hex": mix(HEX[a], HEX[b])} for a, b in PAIRS],
            "magician": "a hat with a star; no face; the Major Arcana card 1 (魔術師) as a guide", "quiz_seed": SEED, "no_score": True}


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f4f7fb;color:#1c1917;font:17px/1.7 "Hiragino Maru Gothic ProN","Hiragino Sans","Yu Gothic",sans-serif}
#bg{position:fixed;inset:0;z-index:0}#bg svg{width:100%;height:100%;display:block}
main{position:relative;z-index:1;max-width:560px;margin:0 auto;padding:12px}
.panel{background:#fffffff2;border-radius:16px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:18px;margin:0 0 6px}
.small{font-size:14px;color:#57534e}
button{font:inherit;padding:10px 14px;margin:4px;border:2px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:12px;cursor:pointer;min-height:44px}
button.on{background:#1c1917;color:#fffaf1}
button:focus-visible{outline:3px solid #1f6fe0;outline-offset:2px}
.dot{display:inline-block;width:22px;height:22px;border-radius:50%;vertical-align:middle;margin-right:6px;border:2px solid #1c1917}
.big{display:block;width:120px;height:120px;border-radius:50%;border:3px solid #1c1917;margin:8px auto}
.magi{display:block;width:84px;height:84px;margin:0 auto}
.rest{text-align:center;padding:26px}
""".strip() + "\n" + dh.CSS + "\n" + "\n".join(".k-%s{background:%s}" % (k, h) for k, _, h in COLOURS) + "\n.k-mix{background:#ffffff}"

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function sv(t,a){var e=document.createElementNS(NS,t);if(a)for(var k in a)e.setAttribute(k,a[k]);return e}
function rng(seed){var st=seed&0x7fffffff;return function(n){st=(Math.imul(st,1103515245)+12345)&0x7fffffff;return (st>>>16)%n}}
function hex(c){return [1,3,5].map(function(i){return parseInt(c.substr(i,2),16)})}
function mix(a,b){var x=hex(a),y=hex(b);return "#"+x.map(function(p,i){var v=Math.round(Math.sqrt(p*y[i]));return (v<16?"0":"")+v.toString(16)}).join("")}
DOORHANGER
var H={},N={};D.colours.forEach(function(c){H[c.id]=c.hex;N[c.id]=c.name});
var mode="mix",pick=[],resting=false,quizSeed=D.quiz_seed,quizMsg="",quizDone=false;
var root=document.getElementById("app"),paint=sv("svg",{"class":"big"});
function btn(label,fn,on,extra){var b=el("button",{type:"button"},label);if(on)b.className="on";b.addEventListener("click",fn);return b}
function pairFor(a,b){var i=D.pairs.length;while(i--){var p=D.pairs[i];if((p.a===a&&p.b===b)||(p.a===b&&p.b===a))return p}return null}
function swatch(hexv){var s=sv("svg",{viewBox:"0 0 120 120","class":"big","role":"img","aria-label":"いろ "+hexv});s.appendChild(sv("circle",{cx:60,cy:60,r:56,fill:hexv}));return s}
function magician(){var s=sv("svg",{viewBox:"0 0 84 84","class":"magi","role":"img","aria-label":"いろの まじゅつし(ぼうしと ほし)"});s.appendChild(sv("path",{d:"M42,6 L64,62 L20,62 Z",fill:"#3b2f7a",stroke:"#1c1917","stroke-width":2}));s.appendChild(sv("ellipse",{cx:42,cy:64,rx:32,ry:8,fill:"#3b2f7a",stroke:"#1c1917","stroke-width":2}));s.appendChild(sv("path",{d:"M42,24 L45,33 L54,33 L47,38 L50,47 L42,42 L34,47 L37,38 L30,33 L39,33 Z",fill:"#f1d52b",stroke:"#1c1917","stroke-width":1}));return s}
function colourBtns(onPick,sel){var w=el("div");D.colours.forEach(function(c){var b=el("button",{type:"button","aria-pressed":String(sel.indexOf(c.id)>=0)});if(sel.indexOf(c.id)>=0)b.className="on";b.appendChild(el("span",{"class":"dot k-"+c.id}));b.appendChild(document.createTextNode(c.name));b.addEventListener("click",function(){onPick(c.id)});w.appendChild(b)});return w}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(resting){var r=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");r.insertBefore(doorHanger(),r.firstChild);r.appendChild(el("br"));r.appendChild(btn("もどる",function(){resting=false;render()}));root.appendChild(r);return}
  var t=el("div",{"class":"panel"});t.appendChild(magician());t.appendChild(el("p",null,"こんにちは。わたしは いろの まじゅつし。ふたつの いろを かさねると、どんな いろに なるかな?"));t.appendChild(btn("まぜてみる",function(){mode="mix";pick=[];render()},mode==="mix"));t.appendChild(btn("いろあて",function(){mode="quiz";quizMsg="";quizDone=false;render()},mode==="quiz"));t.appendChild(btn("やすむ",function(){resting=true;render()}));root.appendChild(t);
  if(mode==="mix"){var m=el("div",{"class":"panel"});m.appendChild(el("h2",null,"ふたつ えらんでね"));m.appendChild(colourBtns(function(id){var i=pick.indexOf(id);if(i>=0)pick.splice(i,1);else{pick.push(id);if(pick.length>2)pick.shift()}render()},pick));
    if(pick.length===2){var p=pairFor(pick[0],pick[1]);m.appendChild(swatch(p.hex));m.appendChild(el("p",{"class":"res"},N[pick[0]]+" と "+N[pick[1]]+" → "+p.name+" ("+p.hex+")"))}else m.appendChild(el("p",{"class":"small"},"えらんだ いろが ここで まざるよ。"));
    root.appendChild(m);return}
  var q=el("div",{"class":"panel"});q.appendChild(el("h2",null,"この いろは、どの ふたつ?"));var pr=D.pairs[rng(quizSeed)(D.pairs.length)];q.appendChild(swatch(pr.hex));
  D.pairs.forEach(function(p){var b=el("button",{type:"button"},N[p.a]+" + "+N[p.b]);b.addEventListener("click",function(){if(p===pr){quizMsg="あたり! "+pr.name+" だったね。";quizDone=true}else quizMsg="ちがったけど だいじょうぶ。もういちど えらんでね。";render()});q.appendChild(b)});
  q.appendChild(el("p",{"class":"msg"},quizMsg||"えらんでみてね。まちがえても なにも おこらないよ。"));
  if(quizDone)q.appendChild(btn("つぎの いろ",function(){quizSeed++;quizMsg="";quizDone=false;render()}));root.appendChild(q)}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    bg = '<div id="bg" aria-hidden="true"><svg viewBox="0 0 %d %d" preserveAspectRatio="xMidYMid slice"><rect width="%d" height="%d" fill="#f7f9fc"/>%s</svg></div>' % (BG_W, BG_H, BG_W, BG_H, background())
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>いろの まじゅつし</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>%s"
            "<main><div class=\"panel\"><h1>いろの まじゅつし</h1><p class=\"small\">だれでも あそべます。なにも おくらないし、ほぞんしません。ゲームの なかの あそびです。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, dh.SYMBOL, bg, blob, JS)


def main():
    (ROOT / "play/colour_magician.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/colour_magician.html").write_text(html(), encoding="utf-8")
    print("wrote play/colour_magician.json and play/colour_magician.html")


if __name__ == "__main__":
    sys.exit(main())
