#!/usr/bin/env python3
"""A family learning page for children: the four clefs (treble, bass, alto, tenor) with solfege names, what the alto clef is and is NOT (not a number, not Egyptian writing), two old number systems as separate fun facts, and a line that cuts circles (a drawing computed here, with a check of Euler's relation).
Separate from the 18+ app: a static page with no network, no storage, no timers and no data collected. Original text; the two pictures the owner showed are not stored: the figure is redrawn from numbers computed here.
  python deck/kids_clefs_page.py   # writes play/kids_clefs_and_circles.json and .html"""
import base64
import hashlib
import importlib.util
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
import importlib.util as _ilu
_dhs = _ilu.spec_from_file_location("door_hanger", pathlib.Path(__file__).resolve().parent / "door_hanger.py")
dh = _ilu.module_from_spec(_dhs)
_dhs.loader.exec_module(dh)
HERE = pathlib.Path(__file__).resolve().parent


def _al():
    sp = importlib.util.spec_from_file_location("alto_clef_lesson", HERE / "alto_clef_lesson.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


SOLFEGE = [("ド", "ハ", "C"), ("レ", "ニ", "D"), ("ミ", "ホ", "E"), ("ファ", "ヘ", "F"), ("ソ", "ト", "G"), ("ラ", "イ", "A"), ("シ", "ロ", "B")]
CLEF_JA = {"treble": "ト音きごう", "bass": "へ音きごう", "alto": "アルトきごう", "tenor": "テノールきごう"}
ANGLES = {"A": 100, "B": 215, "C": 325}                      # three points on the unit circle (a top vertex and two at the bottom)


def geometry():
    """A triangle on a circle of radius 1 around O = (0, 0), its incircle (centre I, radius r) and the line through O and I cutting the big circle at P and Q."""
    pts = {k: (math.cos(math.radians(v)), math.sin(math.radians(v))) for k, v in ANGLES.items()}
    dist = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])
    a, b, c = dist(pts["B"], pts["C"]), dist(pts["C"], pts["A"]), dist(pts["A"], pts["B"])
    I = tuple((a * pts["A"][i] + b * pts["B"][i] + c * pts["C"][i]) / (a + b + c) for i in (0, 1))
    s = (a + b + c) / 2
    area = abs((pts["B"][0] - pts["A"][0]) * (pts["C"][1] - pts["A"][1]) - (pts["C"][0] - pts["A"][0]) * (pts["B"][1] - pts["A"][1])) / 2
    r = area / s
    d = math.hypot(*I)
    u = (I[0] / d, I[1] / d)
    return {"R": 1.0, "r": round(r, 10), "d": round(d, 10), "O": [0.0, 0.0], "I": [round(I[0], 10), round(I[1], 10)], "A": list(map(lambda x: round(x, 10), pts["A"])), "B": list(map(lambda x: round(x, 10), pts["B"])), "C": list(map(lambda x: round(x, 10), pts["C"])),
            "P": [round(-u[0], 10), round(-u[1], 10)], "Q": [round(u[0], 10), round(u[1], 10)], "d_squared": round(d * d, 10), "R2_minus_2Rr": round(1.0 - 2 * r, 10)}


def pos_ja(p):
    """Where a staff position is, in words for children (p = 0 is the bottom line)."""
    if 0 <= p <= 8:
        return "だい%dせん" % (p // 2 + 1) if p % 2 == 0 else "だい%dかん" % ((p - 1) // 2 + 1)
    return "ごせんの した、かせん%dほんめ" % ((-p + 1) // 2) if p < 0 else "ごせんの うえ、かせん%dほんめ" % ((p - 8 + 1) // 2)


def clef_cards():
    al = _al()
    out = []
    for c in ("treble", "bass", "alto", "tenor"):
        lines, spaces = al.staff_names(c)
        p = al.position_of(c, al.MIDDLE_C)
        out.append({"clef": c, "ja": CLEF_JA[c], "lines": lines, "spaces": spaces, "middle_c_position": p, "middle_c_where": pos_ja(p)})
    return out


def build():
    al = _al()
    g = geometry()
    return {
        "format": "kids-clefs-and-circles/1", "isProvisional": True,
        "note": "A family learning page, separate from the 18+ app. Original text; no picture of the owner is stored: the figure is redrawn from numbers computed here. No network, no storage, no timers, no data collected. Not medical, legal or financial advice.",
        "solfege": [{"do_re_mi": a, "japanese_letter": b, "english_letter": c} for a, b, c in SOLFEGE],
        "clefs": clef_cards(),
        "same_note_four_places": {"note": "C4 (middle C)", "positions": {c["clef"]: c["middle_c_position"] for c in clef_cards()}, "point": "the clef changes where the note is WRITTEN, not how it sounds"},
        "shifts_in_steps": {"alto_vs_treble": al.shift_from("treble", "alto"), "alto_vs_bass": al.shift_from("bass", "alto"), "tenor_vs_treble": al.shift_from("treble", "tenor"), "tenor_vs_bass": al.shift_from("bass", "tenor")},
        "alto_clef_is": {"what": "a C clef: the letter C, decorated over the centuries; its middle points at the line where middle C is written", "not_a_number": True, "not_egyptian_writing": True, "looks_like": "a number 3 or a letter B or K, by chance"},
        "old_numbers_separate_facts": {"brahmi": "ancient Indian numerals; said to be ancestors of our digits 1 to 9; a different thing from clefs", "egyptian": "Egyptian hieroglyph numerals (a stroke for 1, a heel-bone shape for 10, a coil of rope for 100, a lotus for 1000); a different thing from clefs", "relation_to_clefs": "none: they only look a little alike"},
        "tenor_note": "the tenor clef of this page is a C clef on line 4; it is not the treble clef with a small 8 that tenor singers' parts use",
        "ledger_line": {"what": "a short line that goes through a note outside the five lines (like the line that cuts the big circle in the picture)", "example": "middle C in the treble clef sits on one ledger line below the staff"},
        "geometry": g,
        "euler": {"statement": "d^2 = R^2 - 2 R r (d = distance between the two centres, R and r the radii)", "checked_numbers": {"d_squared": g["d_squared"], "R2_minus_2Rr": g["R2_minus_2Rr"]}, "for_whom": "for an older reader, with a grown-up; children only need 'two circles, two centres, one straight line'"},
        "questions": [{"ask": "alto", "answer_position": 4}, {"ask": "tenor", "answer_position": 6}, {"ask": "treble", "answer_position": -2}],
        "rules": ["short words and short sentences", "no timer, no score against anyone, no streak: answers can always be shown and a rest is always offered", "no photo, no name and no detail of any child is written anywhere", "a separate page, not part of the 18+ app"]}


CSS = """
html,body{margin:0;background:#f6efe4;color:#1c1917;font-family:"Hiragino Maru Gothic ProN","Hiragino Sans","Yu Gothic",sans-serif;line-height:1.7}
main{max-width:760px;margin:0 auto;padding:20px}
h1{font-size:26px;margin:0 0 6px}h2{font-size:20px;margin:26px 0 8px}
.small{font-size:14px;color:#57534e}
.card{background:#fffaf1;border-radius:14px;padding:14px 16px;margin:10px 0;border:2px solid #e3d6c1}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #d8c9b0;padding:6px 8px;text-align:center}
button{font:inherit;padding:10px 14px;margin:4px;border:2px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:12px;cursor:pointer}
button:focus-visible{outline:3px solid #b9736c;outline-offset:2px}
svg{display:block;max-width:100%;height:auto}
.rest{background:#eadfce;text-align:center;padding:26px;border-radius:14px}
.ok{color:#2f5d3a;font-weight:bold}
""".strip()

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function sv(t,a,txt){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,String(a[k]));if(txt!==undefined)e.textContent=txt;return e}
function staff(pos,label,cclefLine){
  var s=sv("svg",{viewBox:"0 0 360 200",role:"img","aria-label":label});
  var i;for(i=0;i<5;i++)s.appendChild(sv("line",{x1:30,x2:340,y1:140-20*i,y2:140-20*i,stroke:"#1c1917","stroke-width":1.5}));
  if(cclefLine){var cy=140-20*(cclefLine-1);
    s.appendChild(sv("rect",{x:34,y:60,width:6,height:80,fill:"#1c1917"}));s.appendChild(sv("rect",{x:46,y:60,width:2.5,height:80,fill:"#1c1917"}));
    s.appendChild(sv("path",{d:"M 52 "+cy+" C 72 "+cy+", 78 "+(cy-20)+", 66 "+(cy-26)+" C 60 "+(cy-29)+", 56 "+(cy-23)+", 60 "+(cy-19),fill:"none",stroke:"#1c1917","stroke-width":3}));
    s.appendChild(sv("path",{d:"M 52 "+cy+" C 72 "+cy+", 78 "+(cy+20)+", 66 "+(cy+26)+" C 60 "+(cy+29)+", 56 "+(cy+23)+", 60 "+(cy+19),fill:"none",stroke:"#1c1917","stroke-width":3}))}
  else s.appendChild(sv("text",{x:40,y:112,"font-size":18,fill:"#1c1917"},label));
  function ledger(q){s.appendChild(sv("line",{x1:196,x2:244,y1:140-10*q,y2:140-10*q,stroke:"#1c1917","stroke-width":1.5}))}
  if(pos<0){for(var q=-2;q>=pos;q-=2)ledger(q)}else if(pos>8){for(var r=10;r<=pos;r+=2)ledger(r)}
  s.appendChild(sv("ellipse",{cx:220,cy:140-10*pos,rx:12,ry:8,fill:"#fffaf1",stroke:"#1c1917","stroke-width":3}));
  return s}
function circles(){
  var g=D.geometry,S=130,cx=180,cy=170;
  function X(x){return cx+S*x}function Y(y){return cy-S*y}
  var s=sv("svg",{viewBox:"0 0 360 340",role:"img","aria-label":"おおきな円と、ちいさな円と、2つの中心を通る線"});
  s.appendChild(sv("circle",{cx:X(0),cy:Y(0),r:S,fill:"none",stroke:"#5b4fc7","stroke-width":2}));
  s.appendChild(sv("circle",{cx:X(g.I[0]),cy:Y(g.I[1]),r:S*g.r,fill:"none",stroke:"#5b4fc7","stroke-width":2}));
  s.appendChild(sv("polygon",{points:["A","B","C"].map(function(k){return X(g[k][0])+","+Y(g[k][1])}).join(" "),fill:"none",stroke:"#1c1917","stroke-width":2}));
  s.appendChild(sv("line",{x1:X(g.P[0]),y1:Y(g.P[1]),x2:X(g.Q[0]),y2:Y(g.Q[1]),stroke:"#b9736c","stroke-width":3}));
  [["O",g.O,8,-8],["I",g.I,-22,20],["P",g.P,7,-6],["Q",g.Q,-18,18],["A",g.A,7,-6],["B",g.B,-18,4],["C",g.C,7,18]].forEach(function(p){
    s.appendChild(sv("circle",{cx:X(p[1][0]),cy:Y(p[1][1]),r:3.5,fill:"#1c1917"}));
    s.appendChild(sv("text",{x:X(p[1][0])+p[2],y:Y(p[1][1])+p[3],"font-size":17,"font-weight":"bold",fill:"#1c1917"},p[0]))});
  return s}
var cur=0,shown=false,resting=false;
var root=document.getElementById("app");
function add(t,txt,cls){var e=el(t,cls?{"class":cls}:null,txt);root.appendChild(e);return e}
function card(){var c=el("div",{"class":"card"});root.appendChild(c);return c}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  add("h1","おんぷと、えんと、ふしぎな きごう");
  add("p","ゆっくり よんでね。わからなくても だいじょうぶ。つかれたら やすんでね。","small");
  add("h2","1. ドレミと、ハニホヘトイロ");
  var c1=card();var tb=el("table");var r1=el("tr"),r2=el("tr"),r3=el("tr");
  D.solfege.forEach(function(x){r1.appendChild(el("td",null,x.do_re_mi));r2.appendChild(el("td",null,x.japanese_letter));r3.appendChild(el("td",null,x.english_letter))});
  tb.appendChild(r1);tb.appendChild(r2);tb.appendChild(r3);c1.appendChild(tb);
  c1.appendChild(el("p",null,"うたうときは「ド レ ミ」。日本の ふるい よびかたは「ハ ニ ホ ヘ ト イ ロ」。英語の アルファベットは「C D E F G A B」。みんな おなじ おとの ことだよ。"));
  add("h2","2. おなじ おと、4つの きごう");
  D.clefs.forEach(function(k){var c=card();c.appendChild(el("strong",null,k.ja));
    c.appendChild(staff(k.middle_c_position,k.ja,k.clef==="alto"?3:(k.clef==="tenor"?4:0)));
    c.appendChild(el("p",null,"まんなかの ド(C4)は、"+k.middle_c_where+" に かくよ。"));
    c.appendChild(el("p",{"class":"small"},"せん(下から):"+k.lines.join(" ")+"   ま(下から):"+k.spaces.join(" ")))});
  add("p","きごうが かえるのは「かく ばしょ」。おとの ひびきは かわらないよ。","small");
  add("h2","3. アルトきごうって なあに?");
  var c3=card();c3.appendChild(staff(4,"アルトきごう",3));
  c3.appendChild(el("p",null,"アルトきごうは「3」に にているし、「B」や「K」にも みえるね。でも、すうじでも、エジプトの もじでも ないんだ。むかしの ひとが アルファベットの「C」を かざって つくった きごう(ハ音きごう)だよ。"));
  c3.appendChild(el("p",null,"まんなかの くぼみが、「ここが まんなかの ド」という せんを さしているよ。ヴィオラという がっきの がくふで よく つかわれるよ。"));
  c3.appendChild(el("p",null,"テノールきごうも おなじ「C」の なかま。ただし、うたの がくふに ある「ちいさな 8 の ついた ト音きごう」とは べつの ものだよ。","small"));
  add("h2","4. むかしの すうじ(べつの おはなし)");
  var c4=card();
  c4.appendChild(el("p",null,"ブラフミーすうじ:ずっと むかしの インドの すうじ。いまの 1〜9 の ごせんぞと いわれているよ。"));
  c4.appendChild(el("p",null,"エジプトの すうじ:1 は たてぼう、10 は ほねの かたち、100 は ロープの わ、1000 は はすの はな。"));
  c4.appendChild(el("p",null,"どちらも おんがくの きごうとは かんけいが ないよ。すこし にているだけ。"));
  add("h2","5. えんを きる せん");
  var c5=card();c5.appendChild(circles());
  c5.appendChild(el("p",null,"大きな円の まんなかが O、ちいさな円の まんなかが I。さんかくは、ちいさな円の まわりを かこんでいるよ。O と I を とおる まっすぐな せんは、大きな円を P と Q で きって おわるよ。"));
  c5.appendChild(el("p",null,"がくふにも、おんぷを つらぬく せんが あるよ。「かせん」。ごせんの そとの おとを かくときに ひくんだ。"));
  var c6=card();c6.appendChild(el("strong",null,"おとなと いっしょに(もっと ふしぎ)"));
  var g=D.geometry;
  c6.appendChild(el("p",null,"O と I の きょり d、大きな円の はんけい R、ちいさな円の はんけい r には、オイラーの ひみつの きまりが ある:d×d = R×R − 2×R×r。このずでは、左が "+g.d_squared.toFixed(6)+"、右が "+g.R2_minus_2Rr.toFixed(6)+"(ほぼ おなじ)。"));
  add("h2","6. ためしてみよう");
  quiz();
  add("p","べんきょうの しりょうです。おいしゃさん・ほうりつ・おかねの アドバイスでは ありません。","small");
}
function quiz(){
  var c=card();
  if(resting){c.className="rest";c.appendChild(el("p",null,"やすんでいるよ。もどりたくなったら もどってね。"));var b=el("button",{type:"button"},"もどる");b.addEventListener("click",function(){resting=false;render()});c.appendChild(b);return}
  var q=D.questions[cur%D.questions.length];var k=D.clefs.filter(function(x){return x.clef===q.ask})[0];
  c.appendChild(el("p",null,k.ja+"で、まんなかの ド(C4)は どこ?"));
  c.appendChild(staff(q.answer_position,k.ja,q.ask==="alto"?3:(q.ask==="tenor"?4:0)));
  var fb=el("p",{"aria-live":"polite"},"");
  var show=el("button",{type:"button"},"こたえを みる");show.addEventListener("click",function(){fb.textContent="こたえ:"+k.middle_c_where+"。みて だいじょうぶ。";fb.className="ok"});
  var next=el("button",{type:"button"},"つぎ");next.addEventListener("click",function(){cur++;render()});
  var rest=el("button",{type:"button"},"やすむ");rest.addEventListener("click",function(){resting=true;render()});
  c.appendChild(fb);c.appendChild(show);c.appendChild(next);c.appendChild(rest);
}
render();
})();
""".strip()

CSS = CSS + "\n" + dh.CSS
JS = JS.replace("function render(){", dh.JS_FN + "function render(){", 1)
_REST = 'c.className="rest";c.appendChild(el("p",null,"やすんでいるよ。もどりたくなったら もどってね。"));'
assert _REST in JS
JS = JS.replace(_REST, 'c.className="rest";c.appendChild(doorHanger());c.appendChild(el("p",null,"やすんでいるよ。もどりたくなったら もどってね。"));', 1)
assert "doorHanger()" in JS


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>おんぷと、えんと、ふしぎな きごう</title><style>%s</style></head>"
            "<body>" + dh.DEFS_SVG + "<main><div id=\"app\"></div></main><script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, blob, JS)


def main():
    (ROOT / "play/kids_clefs_and_circles.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "play/kids_clefs_and_circles.html").write_text(html(), encoding="utf-8")
    print("wrote play/kids_clefs_and_circles.json and .html")


if __name__ == "__main__":
    main()
