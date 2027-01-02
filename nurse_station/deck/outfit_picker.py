#!/usr/bin/env python3
"""The outfit screen of the fairy travel log: a plain figure with the face type chosen on the honeycomb and the wig chosen on the dashboard (both read from the shared save code), dressed in one of six outfits
with a scarf and a head ornament, two colours by slider. Every outfit covers the body from the shoulders to the ankles and the figure has no likeness of anyone; nothing here can undress it.
The choice is written back to the shared save code (an optional 'outfit'); nothing is stored or sent."""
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
sc = _load("save_code")
od = _load("outfit_data")
dw = _load("dashboard_decks")
ft = _load("fairy_travel_start")
assert sc.LIMITS["outfit"] == od.COUNTS                                       # the code's limits are the outfit list

SKIN = "#f3d9b1"
SLEEVES_L = "M72,182 L50,250 L62,254 L78,200 Z"
SLEEVES_R = "M128,182 L150,250 L138,254 L122,200 Z"
# each part: (kind, geometry, role). roles: c1 main colour, c1l lighter main colour, c2 second colour, skin, line (stroke only)
COAT_PARTS = [
    [("path", "M72,180 H128 L152,305 H48 Z", "c1"), ("path", SLEEVES_L, "c1"), ("path", SLEEVES_R, "c1"), ("circle", (56, 256, 7), "skin"), ("circle", (144, 256, 7), "skin")],
    [("path", "M66,180 H134 L160,322 H40 Z", "c1"), ("path", "M100,186 V322", "line"), ("path", "M66,182 L44,262 L58,266 L74,204 Z", "c1"), ("path", "M134,182 L156,262 L142,266 L126,204 Z", "c1"), ("circle", (50, 270, 7), "skin"), ("circle", (150, 270, 7), "skin")],
    [("path", "M60,178 Q100,168 140,178 L168,300 Q100,324 32,300 Z", "c1"), ("path", "M80,190 H120 L128,300 H72 Z", "c1l")],
    [("path", "M68,180 H132 L140,252 H60 Z", "c1"), ("path", "M68,182 L48,250 L60,254 L74,200 Z", "c1"), ("path", "M132,182 L152,250 L140,254 L126,200 Z", "c1"), ("path", "M64,252 H98 L94,322 H60 Z", "c1l"), ("path", "M102,252 H136 L140,322 H106 Z", "c1l"), ("circle", (54, 258, 7), "skin"), ("circle", (146, 258, 7), "skin")],
    [("path", "M76,180 H124 L126,226 H74 Z", "c1"), ("path", SLEEVES_L, "c1"), ("path", SLEEVES_R, "c1"), ("path", "M58,226 Q100,204 142,226 Q172,300 150,318 H50 Q28,300 58,226 Z", "c1l"), ("circle", (56, 256, 7), "skin"), ("circle", (144, 256, 7), "skin")],
    [("path", "M62,180 H138 L156,322 H44 Z", "c1"), ("path", "M66,232 H134 V242 H66 Z", "c2"), ("path", "M62,182 L36,270 L60,276 L74,206 Z", "c1"), ("path", "M138,182 L164,270 L140,276 L126,206 Z", "c1")],
]
SCARF_PARTS = [
    [],
    [("path", "M72,170 Q100,192 128,170 L130,186 Q100,208 70,186 Z", "c2"), ("path", "M108,190 L126,190 L130,256 L112,256 Z", "c2")],
    [("ellipse", (82, 184, 14, 8, -20), "c2"), ("ellipse", (118, 184, 14, 8, 20), "c2"), ("circle", (100, 186, 6), "c2")],
    [("circle", (72, 182, 7), "c2"), ("circle", (86, 192, 7), "c2"), ("circle", (100, 196, 7), "c2"), ("circle", (114, 192, 7), "c2"), ("circle", (128, 182, 7), "c2"), ("circle", (100, 196, 3), "#f6e27a")],
]
EXTRA_PARTS = [
    [],
    [("circle", (70, 80, 6), "#f6a6c1"), ("circle", (85, 73, 6), "#f6e27a"), ("circle", (100, 70, 6), "#f6a6c1"), ("circle", (115, 73, 6), "#f6e27a"), ("circle", (130, 80, 6), "#f6a6c1")],
    [("path", "M132,72 L135,81 L144,81 L137,87 L140,96 L132,90 L124,96 L127,87 L120,81 L129,81 Z", "#f6e27a")],
    [("band", "M60,100 Q100,56 140,100", "c2")],
]


def _part(p):
    k, g, r = p
    return {"k": k, "g": list(g) if isinstance(g, tuple) else g, "r": r}


def build():
    return {"schema": "outfit-picker/1", "date": "2027-01-03",
            "names": {"coat": od.COATS, "scarf": od.SCARVES, "extra": od.EXTRAS}, "defaults": {"coat": 0, "scarf": 0, "extra": 0, "hue1": 200, "hue2": 340},
            "rules": ["every outfit covers the body from the shoulders to the ankles (the lowest edge of each outfit is at or below y = 300 of 340, and the torso starts at the shoulders)", "the figure is a plain drawing with no face features and no likeness of anyone",
                      "nothing in the page can remove a garment: there is no undress control", "colours are chosen by two sliders and a few buttons; nothing is stored or sent"],
            "reads": "face type (honeycomb) and wig (dashboard) from the shared save code; writes an optional 'outfit' into it",
            "defaults_when_missing": "face type: egg; wig: bob in a pink hue",
            "coats": [[_part(p) for p in c] for c in COAT_PARTS], "scarves": [[_part(p) for p in c] for c in SCARF_PARTS], "extras": [[_part(p) for p in c] for c in EXTRA_PARTS]}


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#efe9df;color:#1c1917;font:17px/1.7 "Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:620px;margin:0 auto;padding:12px}
.panel{background:#fffdf8;border-radius:16px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:18px;margin:0 0 6px}
.small{font-size:14px;color:#57534e}
button{font:inherit;padding:10px 14px;margin:4px;border:2px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:12px;cursor:pointer;min-height:44px}
button.on{background:#1c1917;color:#fffaf1}
button:focus-visible,input:focus-visible,textarea:focus-visible,a:focus-visible{outline:3px solid #1f6fe0;outline-offset:2px}
a{color:#0b4fb3}
.fig{display:block;width:220px;max-width:70%;height:auto;margin:6px auto;background:#fdf0d5;border-radius:14px}
input[type=range]{width:100%}
textarea{font:inherit;width:100%;min-height:80px;padding:8px;margin:4px 0;border:2px solid #78716c;border-radius:10px;background:#fff;color:#1c1917}
.msg,.lmsg{min-height:1.6em}
.rest{text-align:center;padding:26px}
""".strip() + "\n" + dh.CSS

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function sv(t,a){var e=document.createElementNS(NS,t);if(a)for(var k in a)e.setAttribute(k,a[k]);return e}
DOORHANGER
var L=D.limits;
SAVECODE
var S={t:fresh(),o:JSON.parse(JSON.stringify(D.defaults)),resting:false,code:"",lmsg:""};
var root=document.getElementById("app");
function btn(label,fn,on){var b=el("button",{type:"button","aria-pressed":String(!!on)},label);if(on)b.className="on";b.addEventListener("click",fn);return b}
function col(r){var o=S.o;return r==="c1"?"hsl("+o.hue1+",60%,60%)":r==="c1l"?"hsl("+o.hue1+",55%,76%)":r==="c2"?"hsl("+o.hue2+",65%,50%)":r==="skin"?"#f3d9b1":r}
function drawPart(g,p){var e;if(p.k==="path"){e=sv("path",{d:p.g});if(p.r==="line"){e.setAttribute("fill","none");e.setAttribute("stroke","#1c1917");e.setAttribute("stroke-width","2");g.appendChild(e);return}}
  else if(p.k==="band"){e=sv("path",{d:p.g,fill:"none",stroke:col(p.r),"stroke-width":8,"stroke-linecap":"round"});g.appendChild(e);return}
  else if(p.k==="circle"){e=sv("circle",{cx:p.g[0],cy:p.g[1],r:p.g[2]})}
  else{e=sv("ellipse",{cx:p.g[0],cy:p.g[1],rx:p.g[2],ry:p.g[3],transform:"rotate("+p.g[4]+" "+p.g[0]+" "+p.g[1]+")"})}
  e.setAttribute("fill",col(p.r));e.setAttribute("stroke","#1c1917");e.setAttribute("stroke-width","2");g.appendChild(e)}
function figure(){var f=S.t.face===null?0:S.t.face,w=S.t.wig||{id:0,hue:330,size:100,length:100,fav:[]};
  var s=sv("svg",{viewBox:"0 0 200 340","class":"fig",id:"pv",role:"img","aria-label":"ふくの ぷれびゅー: "+D.names.coat[S.o.coat]+"、"+D.faces[f].name+"、ウィッグ "+D.wig_names[w.id]});
  s.appendChild(sv("path",{d:"M90,164 H110 V184 H90 Z",fill:"#f3d9b1",stroke:"#1c1917","stroke-width":2}));
  var body=sv("g",{id:"body"});D.coats[S.o.coat].forEach(function(p){drawPart(body,p)});s.appendChild(body);
  [80,120].forEach(function(x){s.appendChild(sv("ellipse",{cx:x,cy:330,rx:14,ry:6,fill:"#1c1917"}))});
  var parts=D.wigparts[w.id],bk=D.back[w.id];
  function grp(list,id){var g=sv("g",{id:id,transform:"translate(100 110) scale("+(w.size/100).toFixed(3)+" "+((w.size/100)*(w.length/100)).toFixed(3)+") translate(-100 -110)"});
    list.forEach(function(p){var e=sv(p.t,{});if(p.t==="path")e.setAttribute("d",p.d);else if(p.t==="circle"){e.setAttribute("cx",p.cx);e.setAttribute("cy",p.cy);e.setAttribute("r",p.r)}else{e.setAttribute("cx",p.cx);e.setAttribute("cy",p.cy);e.setAttribute("rx",p.rx);e.setAttribute("ry",p.ry);e.setAttribute("transform","rotate("+p.rot+" "+p.cx+" "+p.cy+")")}
      e.setAttribute("fill",p.fixed||"hsl("+w.hue+",65%,52%)");e.setAttribute("stroke","#1c1917");e.setAttribute("stroke-width","2");g.appendChild(e)});return g}
  if(bk>0)s.appendChild(grp(parts.slice(0,bk),"wigback"));
  s.appendChild(sv("path",{id:"face",d:D.faces[f].d,transform:"translate(100 120) scale(0.84 0.9) translate(-50 -60)",fill:"#f3d9b1",stroke:"#1c1917","stroke-width":2.5}));
  if(parts.length>bk)s.appendChild(grp(parts.slice(bk),"wigfront"));
  s.appendChild(sv("path",{d:"M88,150 Q100,160 112,150",fill:"none",stroke:"#1c1917","stroke-width":2}));
  var sc=sv("g",{id:"scarf"});D.scarves[S.o.scarf].forEach(function(p){drawPart(sc,p)});s.appendChild(sc);
  var ex=sv("g",{id:"extra"});D.extras[S.o.extra].forEach(function(p){drawPart(ex,p)});s.appendChild(ex);return s}
function choices(title,key,names){var p=el("div");p.appendChild(el("h2",null,title));names.forEach(function(n,i){p.appendChild(btn(n,function(){S.o[key]=i;render()},S.o[key]===i))});return p}
function slider(label,key){var l=el("label",null,label);var r=el("input",{type:"range",min:0,max:359,"aria-label":label});r.value=S.o[key];r.addEventListener("input",function(){S.o[key]=+r.value;var pv=document.getElementById("pv");pv.parentNode.replaceChild(figure(),pv)});l.appendChild(r);return l}
function linkPanel(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"つなぐ(セーブコード)"));p.appendChild(el("p",{"class":"small"},"旅行記や ダッシュボードの コードを よみこむと、顔型と ウィッグが ここに でます。えらんだら コードを つくりなおして わたしてね。どこにも おくられません。"));
  var out=el("textarea",{readonly:"readonly","aria-label":"セーブコード"});out.value=S.code;p.appendChild(btn("コードを つくる",function(){var o=JSON.parse(JSON.stringify(S.t));o.outfit=JSON.parse(JSON.stringify(S.o));S.t=validate(o);S.code=enc(S.t);S.lmsg="コードを つくったよ。";render()}));p.appendChild(out);
  var inn=el("textarea",{"aria-label":"もらった コード"});p.appendChild(inn);p.appendChild(btn("よみこむ",function(){try{var o=dec(inn.value);S.t=o;if(o.outfit)S.o=JSON.parse(JSON.stringify(o.outfit));S.lmsg="よみこんだよ。";S.code=""}catch(e){S.lmsg="コードが こわれて いるか、ちがう しゅるい みたい。"}render()}));
  p.appendChild(el("p",{"class":"lmsg"},S.lmsg||""));var a=el("p");a.appendChild(el("a",{href:"dashboard_decks.html"},"ダッシュボードで ウィッグを えらびなおす →"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_travel_start.html"},"← 旅行記に もどる"));p.appendChild(a);return p}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(S.resting){var q=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");q.insertBefore(doorHanger(),q.firstChild);q.appendChild(el("br"));q.appendChild(btn("もどる",function(){S.resting=false;render()}));root.appendChild(q);return}
  root.appendChild(btn("やすむ",function(){S.resting=true;render()}));
  var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"ふくを えらぶ"));p.appendChild(figure());
  p.appendChild(el("p",{"class":"small"},"顔型と ウィッグは、旅行記と ダッシュボードの コードから。なければ「卵型」と「ボブ」です。どの ふくも、かたから あしくびまで ぜんぶ おおいます。"));
  p.appendChild(choices("ふく","coat",D.names.coat));p.appendChild(choices("マフラー","scarf",D.names.scarf));p.appendChild(choices("かざり","extra",D.names.extra));p.appendChild(slider("ふくの いろ","hue1"));p.appendChild(slider("マフラーと かざりの いろ","hue2"));root.appendChild(p);root.appendChild(linkPanel())}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).replace("SAVECODE", sc.JS_CODE).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    data["limits"] = sc.LIMITS
    data["faces"] = [{"name": f["name"], "d": f["d"]} for f in ft.FACES]
    data["wig_names"] = [w["name"] for w in dw.WIGS]
    data["wigparts"] = [w["parts"] for w in dw.WIGS]
    data["back"] = [w.get("back", 0) for w in dw.WIGS]
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>妖精の ふくを えらぶ</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>妖精の ふくを えらぶ</h1><p class=\"small\">ゲームの なかの おはなしです(18 さい いじょう)。なにも おくらないし、ほぞんしません。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, dh.SYMBOL, blob, JS)


def main():
    (ROOT / "play/outfit_picker.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/outfit_picker.html").write_text(html(), encoding="utf-8")
    print("wrote play/outfit_picker.json and play/outfit_picker.html")


if __name__ == "__main__":
    sys.exit(main())
