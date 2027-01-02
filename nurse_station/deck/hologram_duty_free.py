#!/usr/bin/env python3
"""The hologram travel world and its in-game duty-free market, furnished for the GemBlue 'event'. One static page: a still WebGL shader sky (blue hologram grid and rings), three gates
(a low short route, a high long route, the duty-free lounge), a fictional cabin attendant's weekly shift sheet, and the market: twelve INVENTED goods priced in in-game souvenir points.
It is a game: no real brand, money, payment, order or tax procedure. The event is a game event: blue goods cost one point less. Nothing is stored or sent."""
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

START_POINTS, MAX_QTY, EVENT_DISCOUNT = 30, 3, 1
BAG_MAX = sc.LIMITS["bag_max"]
ITEMS = [
    ("handkerchief", "そらいろの ハンカチ", "おみやげ", 3, True), ("tin", "ちいさな ひこうきの かんづめ(なかは ひみつの おはなし)", "ひこうき", 5, False), ("soap", "ほしがたの せっけん(かおりは ゆうがたの くも)", "おみやげ", 4, False),
    ("bookmark", "ホログラムの しおり", "ひかり", 2, True), ("glass", "あおい ガラスの たま", "ひかり", 6, True), ("notes", "うわさの ふせん(20 まい)", "おみやげ", 2, False),
    ("poster", "まどの そらの ポスター", "ひかり", 4, True), ("pillow", "ひこうきの まくら(てのひらサイズ)", "ひこうき", 5, False), ("dice", "さいころ(6 つ セット)", "おみやげ", 3, False),
    ("starmap", "よぞらの ほしの ちず", "ひかり", 7, True), ("songcard", "うたの カード(じぶんで かく)", "ひこうき", 3, False), ("notebook", "みどりいろの ノート", "おみやげ", 2, False),
]
CATEGORIES = ["おみやげ", "ひこうき", "ひかり"]


def price(item, event=True):
    _, _, _, p, blue = item
    return max(1, p - EVENT_DISCOUNT) if (event and blue) else p


def total(cart, event=True):
    by = {i[0]: i for i in ITEMS}
    return sum(price(by[k], event) * q for k, q in cart.items())


SHIFT = [("月〜水", "低い空の 短い 路線", "ちかくを ゆっくり。乗客の ため息を ききながら、あたたかい お茶を わたす。"), ("木", "地上で 待機", "街の 人の ようすを 見て、メモを とる日。"), ("金〜日", "高い空の 長い 路線", "夜を こえて 遠くへ。朝日の 空で、あたらしい はじまりを つげる。")]

BRIEF = {"world": "a cyber-space hologram trip: three gates (a low short route, a high long route, the duty-free lounge); a fictional cabin-attendant fairy keeps a weekly shift sheet",
         "source_note": "the owner pasted another AI's literary reading of a living author's novels as an aeroplane-crew metaphor; it is unverified (some titles in it do not match real works); only the shape 'a short low route and a long high route, and a weekly shift' is borrowed, with invented characters; no sentence is copied",
         "market": "in-game only: twelve invented goods priced in souvenir points; no real brand, money, payment, order or tax procedure",
         "duty_free_note": "duty-free rules differ by country and time; this is a game, not advice; read the official guide before a real trip",
         "event": "GemBlue's hologram night: a game event; blue goods cost one point less (never below one)", "blue_fairy": "Calla, the painting fairy of gemBlue",
         "link_to_travel_page": "the market reads and writes the shared save code: points and goods are kept in its optional bag; the rest of a code (face, songs, hotels, wig) is kept as it was"}


def build():
    return {"schema": "hologram-duty-free/1", "date": "2027-01-03", "brief": BRIEF, "start_points": START_POINTS, "max_per_item": MAX_QTY, "event_discount": EVENT_DISCOUNT,
            "categories": CATEGORIES, "items": [{"id": i, "name": n, "category": c, "points": p, "blue": b} for i, n, c, p, b in ITEMS],
            "shift": [{"days": d, "route": r, "note": n} for d, r, n in SHIFT],
            "gates": [{"name": "ひくい そら(ちかい たび)", "idea": "a short low route"}, {"name": "たかい そら(とおい たび)", "idea": "a long high route"}, {"name": "めんぜい ラウンジ", "idea": "the game market"}],
            "colours": {"bg": "#06122b", "text": "#e6f4ff", "panel": "#0d2147", "muted": "#a9c7e6", "accent": "#5ad1ff", "on": "#06122b"},
            "shader": {"kind": "a still fragment shader, one GPU context for the whole visit; a slider sets the hue", "fallback": "a short text if the device cannot draw it"}}


FRAG = """precision mediump float;uniform vec2 r;uniform float t;
void main(){vec2 uv=gl_FragCoord.xy/r;vec2 p=(uv-.5)*vec2(r.x/r.y,1.);
vec3 a=mix(vec3(.02,.07,.17),vec3(.05,.03,.2),t);vec3 c=a*(1.-.4*uv.y);
float hz=.0;float y=p.y+.12;
if(y<0.){float z=1./(-y*6.+.05);float gx=abs(fract(p.x*z*1.2)-.5);float gz=abs(fract(z*.6+.0)-.5);float g=smoothstep(.47,.5,max(gx,gz));c+=vec3(.15,.6,1.)*g*(1.-uv.y*1.4)*.8;}
float d=length(vec2(p.x,p.y-.12));float ring=smoothstep(.012,.0,abs(fract(d*5.)-.5)-.44)*smoothstep(.9,.2,d);c+=mix(vec3(.2,.8,1.),vec3(.7,.5,1.),t)*ring*.7;
c+=vec3(.05,.1,.2)*sin(gl_FragCoord.y*1.6)*.15;gl_FragColor=vec4(c,1.);}"""

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#06122b;color:#e6f4ff;font:17px/1.7 "Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:640px;margin:0 auto;padding:12px}
.panel{background:#0d2147;border:1px solid #2a4a86;border-radius:16px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:18px;margin:0 0 6px;color:#e6f4ff}
.small{font-size:14px;color:#a9c7e6}
button{font:inherit;padding:10px 14px;margin:4px;border:2px solid #5ad1ff;background:#0b1d3f;color:#e6f4ff;border-radius:12px;cursor:pointer;min-height:44px}
button.on{background:#5ad1ff;color:#06122b}
button:disabled{opacity:1;color:#a9c7e6;border-color:#2a4a86}
button:focus-visible,input:focus-visible{outline:3px solid #ffffff;outline-offset:2px}
canvas{display:block;width:100%;height:auto;border-radius:12px;background:#06122b}
.gates{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.gate{border:2px solid #5ad1ff;border-radius:12px;padding:8px;text-align:center;font-size:15px}
table{width:100%;border-collapse:collapse;font-size:15px}td,th{border-bottom:1px solid #2a4a86;padding:6px;text-align:left;vertical-align:top}
.item{border-bottom:1px solid #2a4a86;padding:8px 0}.item .nm{font-weight:bold}.tag{display:inline-block;border:1px solid #5ad1ff;border-radius:8px;padding:0 6px;font-size:13px;margin-left:6px}
input[type=range]{width:100%}
.msg{min-height:1.6em}
a{color:#8fdcff}
textarea{font:inherit;width:100%;min-height:80px;padding:8px;margin:4px 0;border:2px solid #5ad1ff;border-radius:10px;background:#0b1d3f;color:#e6f4ff}
.rest{text-align:center;padding:26px}
""".strip() + "\n" + dh.CSS

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
DOORHANGER
var L=D.limits;
SAVECODE
var S={t:fresh(),code:"",event:true,cat:"ぜんぶ",cart:{},points:D.start_points,owned:[],msg:"",hue:30,resting:false};
var shader={ok:null,gl:null,p:null};
var cv=el("canvas",{width:"360",height:"150","aria-label":"ホログラムの そら(シェーダーで かいた え)"});   // one canvas, one GPU context for the whole visit
var root=document.getElementById("app");
function btn(label,fn,on,dis){var b=el("button",{type:"button"},label);if(on)b.className="on";if(dis)b.disabled=true;b.addEventListener("click",fn);return b}
function price(it){return (S.event&&it.blue)?Math.max(1,it.points-D.event_discount):it.points}
function total(){var t=0;D.items.forEach(function(it){if(S.cart[it.id])t+=price(it)*S.cart[it.id]});return t}
function drawShader(){var gl=shader.gl||cv.getContext("webgl",{preserveDrawingBuffer:true});if(!gl){shader.ok=false;return}
  if(!shader.p){var mk=function(t,src){var o=gl.createShader(t);gl.shaderSource(o,src);gl.compileShader(o);return gl.getShaderParameter(o,gl.COMPILE_STATUS)?o:null};
    var v=mk(gl.VERTEX_SHADER,"attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}"),f=mk(gl.FRAGMENT_SHADER,D.frag);if(!v||!f){shader.ok=false;return}
    var p=gl.createProgram();gl.attachShader(p,v);gl.attachShader(p,f);gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS)){shader.ok=false;return}
    gl.useProgram(p);var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);var a=gl.getAttribLocation(p,"a");gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
    shader.gl=gl;shader.p=p;shader.ur=gl.getUniformLocation(p,"r");shader.ut=gl.getUniformLocation(p,"t")}
  gl.useProgram(shader.p);gl.viewport(0,0,cv.width,cv.height);gl.uniform2f(shader.ur,cv.width,cv.height);gl.uniform1f(shader.ut,S.hue/100);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);shader.ok=true}
function linkPanel(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"旅行記と つなぐ(セーブコード)"));p.appendChild(el("p",{"class":"small"},"旅行記の ページの コードを よみこむと、ポイントと もちものが ここに でます。かいものを したら、コードを つくりなおして 旅行記に わたしてね。どこにも おくられません。"));
  var out=el("textarea",{readonly:"readonly","aria-label":"セーブコード"});out.value=S.code;p.appendChild(btn("コードを つくる",function(){var o=JSON.parse(JSON.stringify(S.t));o.bag={points:S.points,owned:S.owned.slice()};S.code=enc(o);S.lmsg="コードを つくったよ。";render()}));p.appendChild(out);
  var inn=el("textarea",{"aria-label":"もらった コード"});p.appendChild(inn);p.appendChild(btn("よみこむ",function(){importText(inn.value)}));
  p.appendChild(el("p",{"class":"lmsg"},S.lmsg||""));var a=el("p");a.appendChild(el("a",{href:"rumour_sugoroku.html"},"うわさの 旅すごろくで ポイントを ためる →"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_life_hub.html"+(S.code?"#code="+S.code:"")},"入口に もどる"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_travel_start.html"},"← 旅行記に もどる"));p.appendChild(a);return p}
function importText(text){try{var o=dec(text);S.t=o;if(o.bag){S.points=o.bag.points;S.owned=o.bag.owned.slice();S.cart={}}S.lmsg="よみこんだよ。";S.code=""}catch(e){S.lmsg="コードが こわれて いるか、ちがう しゅるい みたい。"}render()}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(S.resting){var q=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");q.insertBefore(doorHanger(),q.firstChild);q.appendChild(el("br"));q.appendChild(btn("もどる",function(){S.resting=false;render()}));root.appendChild(q);return}
  root.appendChild(btn("やすむ",function(){S.resting=true;render()}));
  var w=el("div",{"class":"panel"});w.appendChild(el("h2",null,"ホログラム旅行"));w.appendChild(cv);var hl=el("label",null,"ひかりの いろ(あお→むらさき)");var hr=el("input",{type:"range",min:0,max:100,"aria-label":"ひかりの いろ"});hr.value=S.hue;hr.addEventListener("input",function(){S.hue=+hr.value;drawShader()});hl.appendChild(hr);w.appendChild(hl);
  var g=el("div",{"class":"gates"});D.gates.forEach(function(x){g.appendChild(el("div",{"class":"gate"},x.name))});w.appendChild(g);
  w.appendChild(el("p",{"class":"small"},"サイバー空間の ホログラムの 旅です。ここは ゲームの 世界で、本当の 空港や お店では ありません。"));root.appendChild(w);
  var sh=el("div",{"class":"panel"});sh.appendChild(el("h2",null,"キャビンアテンダントの 妖精の シフト(そうさく)"));var tb=el("table");D.shift.forEach(function(r){var tr=el("tr");[r.days,r.route,r.note].forEach(function(x){tr.appendChild(el("td",null,x))});tb.appendChild(tr)});sh.appendChild(tb);root.appendChild(sh);
  var m=el("div",{"class":"panel"});m.appendChild(el("h2",null,"めんぜい ラウンジの 市場(ゲームの なか)"));
  m.appendChild(el("p",{"class":"small"},"ぜんぶ つくりものの 品で、値段は「おみやげポイント」。お金でも、本当の 注文でも ありません。免税の きまりは 国や 時期で ちがいます。あそびで、助言では ありません。旅行の 前に、公式の あんないを 読んでね。"));
  m.appendChild(btn("GemBlue イベント(あおい 品は 1 点 おとく)",function(){S.event=!S.event;S.msg="";render()},S.event));
  var cats=el("div");["ぜんぶ"].concat(D.categories).forEach(function(c){cats.appendChild(btn(c,function(){S.cat=c;render()},S.cat===c))});m.appendChild(cats);
  m.appendChild(el("p",{"class":"pts"},"もっている ポイント: "+S.points));
  D.items.forEach(function(it){if(S.cat!=="ぜんぶ"&&it.category!==S.cat)return;var row=el("div",{"class":"item"});var n=el("div",{"class":"nm"},it.name);if(it.blue)n.appendChild(el("span",{"class":"tag"},"あお"));row.appendChild(n);
    var q=S.cart[it.id]||0;row.appendChild(el("div",{"class":"small"},it.category+" / "+price(it)+" 点"+((S.event&&it.blue)?"(イベント)":"")+" / かごに "+q+" こ"));
    row.appendChild(btn("かごに いれる",function(){if(q>=D.max_per_item){S.msg="1 つの 品は "+D.max_per_item+" こ までだよ。"}else{S.cart[it.id]=q+1;S.msg=""}render()},false,q>=D.max_per_item));
    row.appendChild(btn("ひとつ もどす",function(){if(q>0){S.cart[it.id]=q-1;if(!S.cart[it.id])delete S.cart[it.id]}render()},false,q===0));m.appendChild(row)});
  var tt=total();m.appendChild(el("p",{"class":"tot"},"かごの ごうけい: "+tt+" 点"));
  m.appendChild(btn("かいものを おわる",function(){if(tt===0){S.msg="かごが からっぽだよ。"}else if(tt>S.points){S.msg="ポイントが たりないよ。かごを へらして みてね。"}else{var n=0;D.items.forEach(function(it){n+=S.cart[it.id]||0});if(S.owned.length+n>L.bag_max){S.msg="もちものは "+L.bag_max+" こ までだよ。"}else{D.items.forEach(function(it){if(S.cart[it.id]){for(var i=0;i<S.cart[it.id];i++)S.owned.push(it.id)}});S.points-=tt;S.cart={};S.msg="おかいもの できたよ(ゲームの 点)。"}}render()}));
  m.appendChild(btn("はじめから",function(){S.cart={};S.points=D.start_points;S.owned=[];S.msg="はじめに もどしたよ。";render()}));
  m.appendChild(el("p",{"class":"msg"},S.msg));
  var grp=[];D.items.forEach(function(it){var c=S.owned.filter(function(x){return x===it.id}).length;if(c)grp.push(it.name+" × "+c)});m.appendChild(el("p",{"class":"small bag"},grp.length?"もちもの: "+grp.join("、"):"もちものは まだ ありません。"));root.appendChild(m);root.appendChild(linkPanel());
  drawShader()}
var hc=hashCode();if(hc){importText(hc);if(history.replaceState)history.replaceState(null,"",location.pathname)}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).replace("SAVECODE", sc.JS_CODE).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    data["frag"] = FRAG
    data["limits"] = sc.LIMITS
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>ホログラム旅行と めんぜい ラウンジ</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>ホログラム旅行と めんぜい ラウンジ</h1><p class=\"small\">ゲームの なかの おはなしです(18 さい いじょう)。なにも おくらないし、ほぞんしません。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, dh.SYMBOL, blob, JS)


def main():
    (ROOT / "play/hologram_duty_free.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/hologram_duty_free.html").write_text(html(), encoding="utf-8")
    print("wrote play/hologram_duty_free.json and play/hologram_duty_free.html")


if __name__ == "__main__":
    sys.exit(main())
