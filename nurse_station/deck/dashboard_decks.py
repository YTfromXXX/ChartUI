#!/usr/bin/env python3
"""The front dashboard panel of SonnetBrowser: two turntables as the main equipment, a MIDI-style header (15 keys, 8 pads, 3 knobs) that chooses a wig, and a bottom parameter bar with a blackout mode.
All of it is drawn here; the look was inspired by three music apps the owner showed, but no app name, icon, track, artist or layout is copied. Music is the player's own files (two decks, two file pickers),
played only after a click through the browser's own audio; nothing is bundled, streamed, sent or stored. The wig preview is a plain drawing on a plain head."""
import base64
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
import importlib.util as _ilu


def _load(name):
    sp = _ilu.spec_from_file_location(name, pathlib.Path(__file__).resolve().parent / (name + ".py"))
    m = _ilu.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


dh = _load("door_hanger")
sc = _load("save_code")

WIGS = [
    {"id": "bob", "name": "ボブ", "back": 1, "parts": [{"t": "path", "d": "M55,112 C55,58 145,58 145,112 L150,152 L50,152 Z"}, {"t": "path", "d": "M56,112 C56,60 144,60 144,112 C120,92 80,92 56,112 Z"}]},
    {"id": "long", "name": "ロング", "back": 1, "parts": [{"t": "path", "d": "M52,112 C52,55 148,55 148,112 L158,205 L42,205 Z"}, {"t": "path", "d": "M56,112 C56,60 144,60 144,112 C120,92 80,92 56,112 Z"}]},
    {"id": "pony", "name": "ポニー", "parts": [{"t": "path", "d": "M58,108 C58,62 142,62 142,108 C120,92 80,92 58,108 Z"}, {"t": "path", "d": "M140,96 C176,102 180,152 160,178 C158,142 150,122 140,106 Z"}]},
    {"id": "bow", "name": "大きなリボン", "parts": [{"t": "path", "d": "M58,108 C58,62 142,62 142,108 C120,92 80,92 58,108 Z"}, {"t": "ellipse", "cx": 70, "cy": 56, "rx": 26, "ry": 14, "rot": -20}, {"t": "ellipse", "cx": 130, "cy": 56, "rx": 26, "ry": 14, "rot": 20}, {"t": "circle", "cx": 100, "cy": 60, "r": 9}]},
    {"id": "flower", "name": "花かざり", "parts": [{"t": "path", "d": "M56,110 C56,60 144,60 144,110 C122,94 78,94 56,110 Z"}, {"t": "circle", "cx": 78, "cy": 66, "r": 10, "fixed": "#f6a6c1"}, {"t": "circle", "cx": 100, "cy": 58, "r": 11, "fixed": "#f6e27a"}, {"t": "circle", "cx": 122, "cy": 66, "r": 10, "fixed": "#f6a6c1"}]},
    {"id": "wave", "name": "なみ", "back": 1, "parts": [{"t": "path", "d": "M52,110 C50,58 150,58 148,110 C156,130 138,140 150,160 C160,180 140,190 148,205 L52,205 C60,190 40,180 50,160 C60,140 44,130 52,110 Z"}, {"t": "path", "d": "M56,112 C56,60 144,60 144,112 C120,92 80,92 56,112 Z"}]},
    {"id": "fluffy", "name": "まるい ふわふわ", "back": 1, "parts": [{"t": "circle", "cx": 100, "cy": 90, "r": 62}]},
    {"id": "twin", "name": "ツインテール", "parts": [{"t": "path", "d": "M58,108 C58,62 142,62 142,108 C120,92 80,92 58,108 Z"}, {"t": "path", "d": "M58,100 C26,106 22,156 42,182 C44,146 50,126 60,110 Z"}, {"t": "path", "d": "M142,100 C174,106 178,156 158,182 C156,146 150,126 140,110 Z"}]},
]
KNOBS = [{"id": "hue", "name": "いろ", "min": 0, "max": 359, "value": 330}, {"id": "size", "name": "おおきさ", "min": 80, "max": 120, "value": 100}, {"id": "length", "name": "ながさ", "min": 60, "max": 140, "value": 100}]
COLOURS = {"light": {"bg": "#ece6dc", "text": "#1c1917", "panel": "#fffdf8", "muted": "#57534e"}, "bottom": {"bg": "#141414", "text": "#f5f1e8", "accent": "#f6c453", "muted": "#c9c3b6"}, "blackout": {"bg": "#000000", "text": "#f5f1e8", "accent": "#f6c453"}}


def build():
    return {"schema": "dashboard-decks/1", "date": "2027-01-03", "placement": "the front dashboard panel of SonnetBrowser (a component page; it is placed in front of the other screens)",
            "parts": {"header": "MIDI-style strip: 15 keys choose the colour (hue), 8 pads choose the wig shape, 3 knobs set colour, size and length", "decks": "two turntables, each with its own file picker; a crossfader mixes them by equal power",
                      "bottom": "transport (restart, play/pause, loop), master volume, crossfader, a heart that keeps the wig as a favourite", "blackout": "a dark mode that hides the header and keeps only the bottom bar, for low light"},
            "wigs": [{"id": w["id"], "name": w["name"]} for w in WIGS], "knobs": KNOBS, "colours": COLOURS,
            "music": {"source": "the player's own files", "bundled": False, "streamed": False, "autoplay": False, "stored": False, "sent": False, "starts_only_after_a_click": True},
            "inspiration": "three music apps' look (a dark player bar, a vinyl icon, a gradient play icon) was read from the owner's pictures; nothing of them is copied: no name, icon, track, artist or layout",
            "motion": "the record turns only while playing and stops for people who ask their device for less motion", "wig_preview": "a plain drawing on a plain head; never a real face",
            "link_to_travel_page": "the dashboard reads and writes the same save code as the travel start page (face, playlist titles, hotels, rooms are kept as they were; only the wig is set here); both pages link to each other"}


CSS = """
*{box-sizing:border-box}
body{margin:0;background:%(bg)s;color:%(text)s;font:16px/1.6 "Hiragino Sans","Yu Gothic",sans-serif}
body.dark{background:%(bo)s}
main{max-width:720px;margin:0 auto;padding:12px 12px 260px}
.panel{background:%(panel)s;border-radius:16px;padding:12px 16px;margin:10px 0}
body.dark .panel{background:#0b0b0b;color:%(bt)s}
h1{font-size:21px;margin:0 0 6px}h2{font-size:16px;margin:0 0 6px}
.small{font-size:14px;color:%(muted)s}body.dark .small{color:#c9c3b6}
button{font:inherit;padding:8px 12px;margin:3px;border:2px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:12px;cursor:pointer;min-height:44px}
button.on{background:#1c1917;color:#fffaf1}
button:focus-visible,input:focus-visible{outline:3px solid #f6c453;outline-offset:2px}
.keys{display:flex;gap:2px}.keys button{flex:1;min-width:0;min-height:56px;margin:0;padding:0;border-radius:0 0 8px 8px;background:#fff;border:2px solid #1c1917}
.keys button.on{box-shadow:inset 0 -10px 0 #f6c453;background:#fff;color:#1c1917}
.pads{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.pads button{margin:0;min-height:52px;font-size:13px;background:#2a2522;color:#f5f1e8;border-color:#0b0b0b}
.pads button.on{background:#f6c453;color:#1c1917}
.knobs label{display:block;font-size:14px}.knobs input{width:100%%}
.stage{display:grid;grid-template-columns:1fr 1.1fr 1fr;gap:6px;align-items:center}
.deck{width:100%%;height:auto}.head{width:100%%;height:auto;background:#fdf0d5;border-radius:14px}
.wig{fill:var(--wig,#e0457b)}
@keyframes sp{to{transform:rotate(360deg)}}
.spin{animation:sp 3s linear infinite;transform-origin:75px 75px}
@media (prefers-reduced-motion:reduce){.spin{animation:none}}
.bottom{position:fixed;left:0;right:0;bottom:0;background:%(bb)s;color:%(bt)s;padding:8px 12px;border-top:1px solid #3a3632}
.bottom .row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:center}
.bottom button{background:#262626;color:%(bt)s;border-color:#5a554e;min-width:48px}
.bottom button.go{background:%(acc)s;color:#0b0b0b;border-color:%(acc)s}
.bottom button.on{background:%(acc)s;color:#0b0b0b}
.bottom label{font-size:13px;color:%(bm)s}.bottom input[type=range]{width:110px;vertical-align:middle}
.bottom .fav{font-size:13px;color:%(bm)s;text-align:center;margin-top:4px}
.file{font-size:13px;max-width:100%%}
a{color:#0b4fb3}body.dark a{color:#9cc2ff}
textarea{font:inherit;width:100%%;min-height:80px;padding:8px;margin:4px 0;border:2px solid #78716c;border-radius:10px;background:#fff;color:#1c1917}
.rest{text-align:center;padding:26px}
""" % {"bg": COLOURS["light"]["bg"], "text": COLOURS["light"]["text"], "panel": COLOURS["light"]["panel"], "muted": COLOURS["light"]["muted"], "bo": COLOURS["blackout"]["bg"], "bt": COLOURS["bottom"]["text"],
       "bb": COLOURS["bottom"]["bg"], "acc": COLOURS["bottom"]["accent"], "bm": COLOURS["bottom"]["muted"]}
CSS = CSS.strip() + "\n" + dh.CSS

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
DOORHANGER
var L=D.limits;
SAVECODE
var S={wig:0,hue:330,size:100,length:100,fav:[],dark:false,loop:false,vol:80,xf:50,playing:false,resting:false,t:fresh(),msg:"",code:""};
var audio={A:new Audio(),B:new Audio()};
var root=document.getElementById("app"),bottom=document.getElementById("bottom"),body=document.body;
function btn(label,fn,on,cls){var b=el("button",{type:"button"},label);if(cls)b.className=cls;else if(on)b.className="on";b.addEventListener("click",fn);return b}
function gains(){var x=S.xf/100*Math.PI/2;return {A:Math.cos(x)*S.vol/100,B:Math.sin(x)*S.vol/100}}
function apply(){var g=gains();audio.A.volume=Math.max(0,Math.min(1,g.A));audio.B.volume=Math.max(0,Math.min(1,g.B));audio.A.loop=audio.B.loop=S.loop}
function spin(){["A","B"].forEach(function(l){var p=document.getElementById("plat"+l);if(p)p.setAttribute("class","platter"+(S.playing&&audio[l].src?" spin":""))})}
function toggle(){if(S.playing){audio.A.pause();audio.B.pause();S.playing=false;render();return}
  var ps=[];["A","B"].forEach(function(l){if(audio[l].src)ps.push(audio[l].play())});
  Promise.all(ps.map(function(p){return p&&p.catch?p.catch(function(){return "x"}):p})).then(function(r){S.playing=r.length>0&&r.indexOf("x")<0;render()})}
function picker(l){var w=el("div");w.appendChild(el("label",null,"デッキ "+l+" の 曲(自分の ファイル)"));var i=el("input",{type:"file",accept:"audio/*","class":"file","aria-label":"デッキ "+l+" の 音楽ファイル"});
  i.addEventListener("change",function(){var f=i.files&&i.files[0];if(!f)return;if(audio[l].src)URL.revokeObjectURL(audio[l].src);audio[l].src=URL.createObjectURL(f);audio[l].load();S.playing=false;render()});w.appendChild(i);return w}
function sv(t,a){var e=document.createElementNS(NS,t);if(a)for(var k in a)e.setAttribute(k,a[k]);return e}
function wigSvg(){var s=sv("svg",{viewBox:"0 0 200 230","class":"head",role:"img","aria-label":"ウィッグの ぷれびゅー: "+D.wigs[S.wig].name});
  function grp(list){var g=sv("g",{transform:"translate(100 110) scale("+(S.size/100).toFixed(3)+" "+((S.size/100)*(S.length/100)).toFixed(3)+") translate(-100 -110)"});
    list.forEach(function(p){var e=sv(p.t,{});if(p.t==="path")e.setAttribute("d",p.d);else if(p.t==="circle"){e.setAttribute("cx",p.cx);e.setAttribute("cy",p.cy);e.setAttribute("r",p.r)}else{e.setAttribute("cx",p.cx);e.setAttribute("cy",p.cy);e.setAttribute("rx",p.rx);e.setAttribute("ry",p.ry);e.setAttribute("transform","rotate("+p.rot+" "+p.cx+" "+p.cy+")")}
      e.setAttribute("fill",p.fixed||"hsl("+S.hue+",65%,52%)");e.setAttribute("stroke","#1c1917");e.setAttribute("stroke-width","2");g.appendChild(e)});return g}
  var parts=D.wigparts[S.wig],bk=D.back[S.wig];                                  // the back layer is drawn behind the face, the front layer (fringe, cap, ornaments) over it
  if(bk>0)s.appendChild(grp(parts.slice(0,bk)));
  s.appendChild(sv("ellipse",{cx:100,cy:120,rx:42,ry:52,fill:"#f3d9b1",stroke:"#1c1917","stroke-width":2}));
  if(parts.length>bk)s.appendChild(grp(parts.slice(bk)));
  s.appendChild(sv("path",{d:"M88,150 Q100,160 112,150",fill:"none",stroke:"#1c1917","stroke-width":2}));return s}
function deckEl(l){var s=sv("svg",{viewBox:"0 0 150 150","class":"deck",role:"img","aria-label":"ターンテーブル "+l});s.appendChild(sv("circle",{cx:75,cy:75,r:70,fill:"#2a2522",stroke:"#1c1917","stroke-width":3}));
  var g=sv("g",{"class":"platter",id:"plat"+l});g.appendChild(sv("circle",{cx:75,cy:75,r:60,fill:"#0b0b0b"}));[52,44,36,28].forEach(function(r){g.appendChild(sv("circle",{cx:75,cy:75,r:r,fill:"none",stroke:"#3a3632","stroke-width":1}))});
  g.appendChild(sv("circle",{cx:75,cy:75,r:16,fill:"#f6c453"}));g.appendChild(sv("circle",{cx:75,cy:75,r:3,fill:"#0b0b0b"}));g.appendChild(sv("path",{d:"M75,15 L75,30",stroke:"#f5f1e8","stroke-width":2}));s.appendChild(g);
  s.appendChild(sv("path",{d:"M140,20 L108,62",stroke:"#c9c3b6","stroke-width":4,"stroke-linecap":"round"}));s.appendChild(sv("circle",{cx:140,cy:20,r:6,fill:"#c9c3b6"}));return s}
function header(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"MIDI ヘッダー(ウィッグを えらぶ)"));
  var ks=el("div",{"class":"keys",role:"group","aria-label":"いろの けんばん"});for(var i=0;i<15;i++){(function(i){var h=i*24,b=el("button",{type:"button","aria-label":"いろ "+h+" 度","aria-pressed":String(S.hue===h)});if(S.hue===h)b.className="on";b.addEventListener("click",function(){S.hue=h;render()});ks.appendChild(b)})(i)}p.appendChild(ks);
  var pd=el("div",{"class":"pads",role:"group","aria-label":"ウィッグの パッド"});D.wigs.forEach(function(w,i){pd.appendChild(btn(w.name,function(){S.wig=i;render()},S.wig===i))});p.appendChild(pd);
  var kn=el("div",{"class":"knobs"});D.knobs.forEach(function(k){var l=el("label",null,k.name);var r=el("input",{type:"range",min:k.min,max:k.max,"aria-label":k.name});r.value=S[k.id];r.addEventListener("input",function(){S[k.id]=+r.value;var pv=document.getElementById("pv");if(pv){var ns=wigSvg();ns.id="pv";pv.parentNode.replaceChild(ns,pv)}});l.appendChild(r);kn.appendChild(l)});p.appendChild(kn);return p}
function stage(){var p=el("div",{"class":"panel"});var g=el("div",{"class":"stage"});var l=el("div"),m=el("div"),r=el("div");l.appendChild(deckEl("A"));var pv=wigSvg();pv.id="pv";m.appendChild(pv);r.appendChild(deckEl("B"));g.appendChild(l);g.appendChild(m);g.appendChild(r);
  p.appendChild(g);p.appendChild(picker("A"));p.appendChild(picker("B"));p.appendChild(el("p",{"class":"small"},"音楽は 自分の ファイルだけ。ボタンを おすまで ならびません。"));return p}
function linkPanel(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"旅行記と つなぐ(セーブコード)"));p.appendChild(el("p",{"class":"small"},"旅行記の ページで つくった コードを よみこむと、顔型・曲名・ホテルは そのまま、ウィッグだけ えらべます。えらんだら コードを つくりなおして、旅行記に わたしてね。どこにも おくられません。"));
  var out=el("textarea",{readonly:"readonly","aria-label":"セーブコード"});out.value=S.code;p.appendChild(btn("コードを つくる",function(){var o=JSON.parse(JSON.stringify(S.t));o.wig={id:S.wig,hue:S.hue,size:S.size,length:S.length,fav:S.fav.slice()};S.code=enc(o);S.msg="コードを つくったよ。";render()}));p.appendChild(out);
  var inn=el("textarea",{"aria-label":"もらった コード"});p.appendChild(inn);p.appendChild(btn("よみこむ",function(){importText(inn.value)}));
  p.appendChild(el("p",{"class":"msg"},S.msg));var a=el("p");a.appendChild(el("a",{href:"fairy_life_hub.html"+(S.code?"#code="+S.code:"")},"入口に もどる"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_travel_start.html"},"← 旅行記に もどる"));p.appendChild(a);return p}
function bar(){while(bottom.firstChild)bottom.removeChild(bottom.firstChild);var r=el("div",{"class":"row"});
  r.appendChild(btn("⏮ もどす",function(){audio.A.currentTime=0;audio.B.currentTime=0}));var go=btn(S.playing?"⏸ とめる":"▶ ながす",toggle,false,"go");r.appendChild(go);r.appendChild(btn("🔁 くりかえし",function(){S.loop=!S.loop;apply();render()},S.loop));
  var v=el("label",null,"音量 ");var vi=el("input",{type:"range",min:0,max:100,"aria-label":"音量"});vi.value=S.vol;vi.addEventListener("input",function(){S.vol=+vi.value;apply()});v.appendChild(vi);r.appendChild(v);
  var x=el("label",null,"A ");var xi=el("input",{type:"range",min:0,max:100,"aria-label":"クロスフェーダー A から B"});xi.value=S.xf;xi.addEventListener("input",function(){S.xf=+xi.value;apply()});x.appendChild(xi);x.appendChild(document.createTextNode(" B"));r.appendChild(x);
  r.appendChild(btn("♡ おきにいり",function(){if(S.fav.indexOf(S.wig)<0)S.fav.push(S.wig);render()},S.fav.indexOf(S.wig)>=0));r.appendChild(btn("ブラックアウト",function(){S.dark=!S.dark;render()},S.dark));bottom.appendChild(r);
  bottom.appendChild(el("div",{"class":"fav","aria-live":"polite"},S.fav.length?"おきにいり: "+S.fav.map(function(i){return D.wigs[i].name}).join("、"):"おきにいりは まだ ありません。"))}
function importText(text){try{var o=dec(text);S.t=o;if(o.wig){S.wig=o.wig.id;S.hue=o.wig.hue;S.size=o.wig.size;S.length=o.wig.length;S.fav=o.wig.fav.slice()}S.msg="よみこんだよ。";S.code=""}catch(e){S.msg="コードが こわれて いるか、ちがう しゅるい みたい。"}render()}
function render(){
  body.className=S.dark?"dark":"";while(root.firstChild)root.removeChild(root.firstChild);
  if(S.resting){var r=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");r.insertBefore(doorHanger(),r.firstChild);r.appendChild(el("br"));r.appendChild(btn("もどる",function(){S.resting=false;render()}));root.appendChild(r);bottom.hidden=true;return}
  bottom.hidden=false;root.appendChild(btn("やすむ",function(){S.resting=true;render()}));if(!S.dark)root.appendChild(header());
  root.appendChild(stage());if(!S.dark)root.appendChild(linkPanel());bar();apply();spin()}
var hc=hashCode();if(hc){importText(hc);if(history.replaceState)history.replaceState(null,"",location.pathname)}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).replace("SAVECODE", sc.JS_CODE).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    data["limits"] = sc.LIMITS
    data["wigparts"] = [w["parts"] for w in WIGS]
    data["back"] = [w.get("back", 0) for w in WIGS]
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; media-src blob:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>SonnetBrowser ダッシュボード</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>ダッシュボード(ウィッグと ターンテーブル)</h1><p class=\"small\">ゲームの なかの あそびです(18 さい いじょう)。音楽は 自分の ファイルだけ。なにも おくらないし、ほぞんしません。</p></div><div id=\"app\"></div></main>"
            "<div class=\"bottom\" id=\"bottom\" role=\"region\" aria-label=\"ボトムの パラメーター\"></div>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, dh.SYMBOL, blob, JS)


def main():
    (ROOT / "play/dashboard_decks.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/dashboard_decks.html").write_text(html(), encoding="utf-8")
    print("wrote play/dashboard_decks.json and play/dashboard_decks.html")


if __name__ == "__main__":
    sys.exit(main())
