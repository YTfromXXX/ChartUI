#!/usr/bin/env python3
"""The first screen of the fairy travel log, one static page: (1) the honeycomb of six face types, (2) a memory card with a playlist of TITLES and a save code to share by hand,
(3) a trip sheet: the hotel of day 0 and day 1 and the music rooms of each day (one 'Day_Candy' room and two or more 'Section_Candy' rooms, all optional).
Nothing is sent or stored: the save code is a text the player copies and gives to a friend themselves; it holds only what the player typed. No real venue, picture or booking is used.
The code's checksum (FNV-1a) detects a broken paste; it is NOT a signature and says nothing about who made the code."""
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

FACES = [
    {"name": "卵型", "note": "まるみの バランスが とれた かたち", "d": "M50,8 C75,8 88,35 86,62 C84,92 66,112 50,112 C34,112 16,92 14,62 C12,35 25,8 50,8 Z"},
    {"name": "丸型", "note": "やわらかく 親しみやすい かたち", "d": "M50,20 C74,20 92,38 92,62 C92,86 74,106 50,106 C26,106 8,86 8,62 C8,38 26,20 50,20 Z"},
    {"name": "面長型", "note": "すらりと 落ち着いた かたち", "d": "M50,4 C72,4 82,30 82,60 C82,95 68,116 50,116 C32,116 18,95 18,60 C18,30 28,4 50,4 Z"},
    {"name": "ハート型", "note": "ひろい おでこと やさしい あご", "d": "M14,40 C14,14 40,10 50,30 C60,10 86,14 86,40 C86,74 64,100 50,114 C36,100 14,74 14,40 Z"},
    {"name": "ベース型", "note": "まっすぐな あごの 力強い かたち", "d": "M18,16 H82 V78 Q82,112 50,112 Q18,112 18,78 Z"},
    {"name": "逆三角形型", "note": "すっきり シャープな かたち", "d": "M14,22 Q50,4 86,22 Q84,70 50,114 Q16,70 14,22 Z"},
]
ROOM_KINDS = ["エントランスラウンジ", "メインフロア", "小さな DJ バー", "屋上の テラス", "野外ステージ", "思い出の 閉店した 店"]
LIMITS = {"playlist": 20, "text": 40, "sections_min": 2, "sections_max": 4}
DEFAULT_STATE = {"v": 1, "face": None, "playlist": [], "h0": "", "h1": "", "rooms": {"d0": {"day": "", "sec": ["", ""]}, "d1": {"day": "", "sec": ["", ""]}}}


def fnv(s):
    h = 0x811C9DC5
    data = s.encode("utf-16-le")
    for i in range(0, len(data), 2):
        h ^= data[i] | (data[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return "%08x" % h


def encode(state):
    j = json.dumps(state, ensure_ascii=False, separators=(",", ":"))
    return base64.urlsafe_b64encode(j.encode("utf-8")).decode().rstrip("=") + "." + fnv(j)


def decode(code):
    b, _, ck = code.strip().rpartition(".")
    j = base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)).decode("utf-8")
    if fnv(j) != ck:
        raise ValueError("checksum")
    return validate(json.loads(j))


def _s(x):
    if not isinstance(x, str) or len(x) > LIMITS["text"]:
        raise ValueError("text")
    return x


def validate(o):
    if not isinstance(o, dict) or o.get("v") != 1:
        raise ValueError("version")
    face = o.get("face")
    if face is not None and (not isinstance(face, int) or isinstance(face, bool) or not 0 <= face < 6):
        raise ValueError("face")
    pl = o.get("playlist")
    if not isinstance(pl, list) or len(pl) > LIMITS["playlist"]:
        raise ValueError("playlist")
    rooms = {}
    for d in ("d0", "d1"):
        r = o["rooms"][d]
        sec = r["sec"]
        if not isinstance(sec, list) or not LIMITS["sections_min"] <= len(sec) <= LIMITS["sections_max"]:
            raise ValueError("sec")
        rooms[d] = {"day": _s(r["day"]), "sec": [_s(x) for x in sec]}
    return {"v": 1, "face": face, "playlist": [_s(x) for x in pl], "h0": _s(o["h0"]), "h1": _s(o["h1"]), "rooms": rooms}


def build():
    return {"schema": "fairy-travel-start/1", "date": "2027-01-03", "screens": ["honeycomb of six face types", "memory card (playlist titles and a save code)", "trip sheet (day 0 and day 1)"],
            "faces": FACES, "room_kinds": ROOM_KINDS, "limits": LIMITS,
            "rooms_rule": "each day has one Day_Candy room and two or more Section_Candy rooms to fill IF the player likes; hopping is never a quota: none, one or many are all fine; no drink is offered or suggested",
            "memory_card": {"holds": "titles the player typed (no audio, no links), the face type, hotel names, room names", "save_code": "text the player copies and hands to a friend; nothing is sent or stored", "checksum": "FNV-1a, detects a broken paste only; it is not a signature"},
            "sources_read": {"tokyo_club_map_pages": "three public pages were read for titles and floor structure only; one of the venues is listed there as closed; no venue name, picture or text is used in the app",
                             "flight_search_site": "its front page is a dynamic screen and could not be read; no booking or search is done", "pictures": "none copied or stored"},
            "data_cube": {"status": "planned, not built", "idea": "an outdoor-festival cube: each far stage is heard and shown as if from the same distance, by levelling loudness and size; no location is read", "needs": "the player's own music files; nothing streamed"},
            "who_makes_hotel_designs": "the player's own travel agency or the gemRed fairies' kit, written by the player; the page books nothing and shows no price"}


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f4efe6;color:#1c1917;font:17px/1.7 "Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:600px;margin:0 auto;padding:12px}
.panel{background:#fffdf8;border-radius:16px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:18px;margin:0 0 6px}
.small{font-size:14px;color:#57534e}
button{font:inherit;padding:10px 14px;margin:4px;border:2px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:12px;cursor:pointer;min-height:44px}
button.on{background:#1c1917;color:#fffaf1}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #1f6fe0;outline-offset:2px}
input[type=text],textarea{font:inherit;width:100%;padding:8px;margin:4px 0;border:2px solid #78716c;border-radius:10px;background:#fff}
textarea{min-height:90px}
.hex{cursor:pointer}.hex polygon{fill:#fdf0d5;stroke:#1c1917;stroke-width:2}.hex.sel polygon{fill:#f6c453}.hex:focus-visible polygon{stroke:#1f6fe0;stroke-width:4}
.hex text{font-size:12px;fill:#1c1917;text-anchor:middle;font-family:inherit}
.face{display:block;width:110px;height:132px;margin:6px auto}
.card{display:block;width:230px;max-width:100%;height:auto;margin:8px auto}
ul.pl{padding-left:22px}
.msg{min-height:1.6em}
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
function fresh(){return {v:1,face:null,playlist:[],h0:"",h1:"",rooms:{d0:{day:"",sec:["",""]},d1:{day:"",sec:["",""]}}}}
var S=fresh(),tab="honey",resting=false,msg="",code="";
function fnv(s){var h=0x811c9dc5;for(var i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,0x01000193)>>>0}return ("00000000"+h.toString(16)).slice(-8)}
function enc(o){var j=JSON.stringify(o);return btoa(unescape(encodeURIComponent(j))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"")+"."+fnv(j)}
function str(x){if(typeof x!=="string"||x.length>L.text)throw new Error("text");return x}
function validate(o){if(!o||typeof o!=="object"||o.v!==1)throw new Error("v");var f=o.face;if(f!==null&&!(typeof f==="number"&&f%1===0&&f>=0&&f<6))throw new Error("face");
  if(!Array.isArray(o.playlist)||o.playlist.length>L.playlist)throw new Error("pl");var r={};["d0","d1"].forEach(function(d){var q=o.rooms[d];if(!Array.isArray(q.sec)||q.sec.length<L.sections_min||q.sec.length>L.sections_max)throw new Error("sec");r[d]={day:str(q.day),sec:q.sec.map(str)}});
  return {v:1,face:f,playlist:o.playlist.map(str),h0:str(o.h0),h1:str(o.h1),rooms:r}}
function dec(c){var i=c.trim().lastIndexOf(".");if(i<0)throw new Error("fmt");var b=c.trim().slice(0,i).replace(/-/g,"+").replace(/_/g,"/");while(b.length%4)b+="=";var j=decodeURIComponent(escape(atob(b)));if(fnv(j)!==c.trim().slice(i+1))throw new Error("ck");return validate(JSON.parse(j))}
var root=document.getElementById("app");
function btn(label,fn,on){var b=el("button",{type:"button"},label);if(on)b.className="on";b.addEventListener("click",fn);return b}
function field(label,get,set){var w=el("div");w.appendChild(el("label",null,label));var i=el("input",{type:"text",maxlength:String(L.text),"aria-label":label,list:"kinds"});i.value=get();i.addEventListener("input",function(){set(i.value)});w.appendChild(i);return w}
function faceSvg(idx){var s=sv("svg",{viewBox:"0 0 100 120","class":"face",role:"img","aria-label":D.faces[idx].name+" の わくの え"});s.appendChild(sv("path",{d:D.faces[idx].d,fill:"#f3d9b1",stroke:"#1c1917","stroke-width":3}));return s}
function honey(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"ハニカムラブ"));p.appendChild(el("p",{"class":"small"},"6 つの 顔型と、まんなかの「あなた」。どの かたちも すてき。上も 下も ありません。"));
  var svg=sv("svg",{viewBox:"0 0 300 290",width:"100%",role:"group","aria-label":"ハニカムの 7 つの 六角形"});var cx=150,cy=145,R=46,dx=R*Math.sqrt(3);
  var cells=[[0,0,"あなた",-1]];for(var k=0;k<6;k++){var a=(k*60)*Math.PI/180;cells.push([Math.cos(a)*dx*1.05,Math.sin(a)*dx*1.05,D.faces[k].name,k])}
  cells.forEach(function(c){var g=sv("g",{"class":"hex"+(S.face===c[3]&&c[3]>=0?" sel":""),tabindex:"0",role:"button","aria-label":c[2],"aria-pressed":String(S.face===c[3])});var pts=[];for(var j=0;j<6;j++){var b=(j*60-30)*Math.PI/180;pts.push((cx+c[0]+Math.cos(b)*R).toFixed(1)+","+(cy+c[1]+Math.sin(b)*R).toFixed(1))}
    g.appendChild(sv("polygon",{points:pts.join(" ")}));var t=sv("text",{x:cx+c[0],y:cy+c[1]+4});t.textContent=c[2];g.appendChild(t);
    function pick(){S.face=c[3]>=0?c[3]:null;render()}g.addEventListener("click",pick);g.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){e.preventDefault();pick()}});svg.appendChild(g)});
  p.appendChild(svg);if(S.face!==null){p.appendChild(faceSvg(S.face));p.appendChild(el("p",{"class":"res"},D.faces[S.face].name+": "+D.faces[S.face].note))}else p.appendChild(el("p",{"class":"small"},"六角形を えらんでね。「あなた」を えらぶと もとに もどります。"));
  p.appendChild(el("p",{"class":"small"},"つぎの だんかい: ウィッグ、服、MR の 部屋(じゅんび中)。"));return p}
function card(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"メモリーカード"));
  var s=sv("svg",{viewBox:"0 0 230 160","class":"card",role:"img","aria-label":"BCRN の メモリーカード(えが かいた もの)"});s.appendChild(sv("path",{d:"M10,30 Q10,10 30,10 H160 L220,50 V140 Q220,152 208,152 H22 Q10,152 10,140 Z",fill:"#fdf0d5",stroke:"#1c1917","stroke-width":3}));s.appendChild(sv("path",{d:"M10,84 H220 V140 Q220,152 208,152 H22 Q10,152 10,140 Z",fill:"#d9480f"}));
  var t=sv("text",{x:24,y:60,"font-size":22,"font-family":"serif",fill:"#1c1917"});t.textContent="S1";s.appendChild(t);var t2=sv("text",{x:24,y:126,"font-size":20,fill:"#ffffff","font-family":"sans-serif"});t2.textContent="BCRN カード";s.appendChild(t2);p.appendChild(s);
  p.appendChild(el("p",{"class":"small"},"すきな 曲の 名前を 書いて いれてね(音や リンクは いれません。最大 "+L.playlist+" 曲)。"));
  var inp=el("input",{type:"text",maxlength:String(L.text),"aria-label":"曲の 名前"});p.appendChild(inp);p.appendChild(btn("いれる",function(){var v=inp.value.trim();if(v&&S.playlist.length<L.playlist){S.playlist.push(v)}render()}));
  var ul=el("ul",{"class":"pl"});S.playlist.forEach(function(x,i){var li=el("li",null,x+" ");li.appendChild(btn("けす",function(){S.playlist.splice(i,1);render()}));ul.appendChild(li)});p.appendChild(ul);
  p.appendChild(el("h2",null,"セーブコード(ともだちと わける)"));p.appendChild(el("p",{"class":"small"},"コードを コピーして、自分で ともだちに わたして ね。どこにも おくられません。コードは、まちがい よけの しるしが ついて いますが、だれが つくったかは しょうめい しません。"));
  var out=el("textarea",{readonly:"readonly","aria-label":"セーブコード"});out.value=code;p.appendChild(btn("コードを つくる",function(){code=enc(S);msg="コードを つくったよ。";render()}));p.appendChild(out);
  var inn=el("textarea",{"aria-label":"もらった コード"});p.appendChild(inn);p.appendChild(btn("よみこむ",function(){try{S=dec(inn.value);msg="よみこんだよ。";code=""}catch(e){msg="コードが こわれて いるか、ちがう しゅるい みたい。"}render()}));p.appendChild(el("p",{"class":"msg"},msg));return p}
function trip(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"旅の しおり"));p.appendChild(el("p",{"class":"small"},"じぶんの 旅行会社や gemRed の しおりを 見ながら、自分で 書いてね。ここでは よやくも 値段も ありません。"));
  var dl=el("datalist",{id:"kinds"});D.room_kinds.forEach(function(k){var o=el("option");o.value=k;dl.appendChild(o)});p.appendChild(dl);
  [["d0","0 日目","h0"],["d1","1 日目","h1"]].forEach(function(d){var h=el("div");h.appendChild(el("h2",null,d[1]));h.appendChild(field("ホテル",function(){return S[d[2]]},function(v){S[d[2]]=v}));
    h.appendChild(field("Day_Candy の 部屋(ひとつ)",function(){return S.rooms[d[0]].day},function(v){S.rooms[d[0]].day=v}));
    S.rooms[d[0]].sec.forEach(function(x,i){h.appendChild(field("Section_Candy の 部屋 "+(i+1),function(){return S.rooms[d[0]].sec[i]},function(v){S.rooms[d[0]].sec[i]=v}))});
    if(S.rooms[d[0]].sec.length<L.sections_max)h.appendChild(btn("部屋を ふやす",function(){S.rooms[d[0]].sec.push("");render()}));p.appendChild(h)});
  p.appendChild(el("p",{"class":"small"},"ハシゴは、気が むいた ときだけ。0 回でも、何回でも いいよ。お酒の すすめは しません。"));
  var c=el("div",{"class":"panel"});c.appendChild(el("h2",null,"データキューブ(じゅんび中)"));c.appendChild(el("p",{"class":"small"},"野外フェスで、とおい ステージも、おなじ 距離から たのしめる 立方体。じぶんの 音楽の ファイルだけを つかう予定です。まだ つくって いません。"));p.appendChild(c);return p}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(resting){var r=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");r.insertBefore(doorHanger(),r.firstChild);r.appendChild(el("br"));r.appendChild(btn("もどる",function(){resting=false;render()}));root.appendChild(r);return}
  var top=el("div",{"class":"panel"});[["honey","ハニカム"],["card","メモリーカード"],["trip","旅の しおり"]].forEach(function(t){top.appendChild(btn(t[1],function(){tab=t[0];msg="";render()},tab===t[0]))});top.appendChild(btn("やすむ",function(){resting=true;render()}));root.appendChild(top);
  root.appendChild(tab==="honey"?honey():tab==="card"?card():trip())}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    blob = json.dumps(build(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>妖精の 旅行記(はじまり)</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>妖精の 旅行記(はじまり)</h1><p class=\"small\">ゲームの なかの おはなしです(18 さい いじょう)。なにも おくらないし、ほぞんしません。医療・法律・お金の助言ではありません。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, dh.SYMBOL, blob, JS)


def main():
    (ROOT / "play/fairy_travel_start.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/fairy_travel_start.html").write_text(html(), encoding="utf-8")
    print("wrote play/fairy_travel_start.json and play/fairy_travel_start.html")


if __name__ == "__main__":
    sys.exit(main())
