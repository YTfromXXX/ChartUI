#!/usr/bin/env python3
"""Rumour travel sugoroku (FairyLifeGame): a brief for the gemFairy engineers, and a first playable page. It opens in an aeroplane cabin (a still WebGL shader of the window sky, a faceless cabin-attendant drawing,
a seat-screen with an invented match), then a 20-square ring of INVENTED rumours (each named as an invention) whose keywords are real phenomena or folklore: the player may open a Wikipedia search to check it.
Loop: rumours can be visited round after round; 'checked' stamps give in-game 'souvenir points' (not money; no affiliate system, no commission). Music is the player's own file. Nothing is stored or sent;
the Wikipedia link sends its search word to Wikipedia only when the player clicks it."""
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

RUMOURS = [
    ("空港の ながい ろうか", "ろうかの 先に、いつも 水たまりが 見える。近づくと 消える、という うわさ。", "逃げ水"),
    ("さかさまの 街", "海の 上に、ひっくりかえった 街が うかぶ、という うわさ。", "蜃気楼"),
    ("もどらない 船", "夜の 港に、だれも のって いない 船が 入ってくる、という うわさ。", "幽霊船"),
    ("山の こえ", "山に 呼びかけると、少しだけ ちがう ことばで 返ってくる、という うわさ。", "やまびこ"),
    ("丘の 青い 火", "夜の 丘に、青い 火が ふわふわ ならぶ、という うわさ。", "鬼火"),
    ("きつねの 行列", "たんぼの 道に、ちいさな あかりが ならんで 歩く、という うわさ。", "狐火"),
    ("霧の 巨人", "朝の 山で、自分の かげが 大きな 巨人に なる、という うわさ。", "ブロッケン現象"),
    ("みどりの ひとすじ", "日が しずむ 一しゅんに、緑の 光が 走る、という うわさ。", "緑閃光"),
    ("夜に 光る 川", "夏の 川ぞいで、光の つぶが 水の 上を まわる、という うわさ。", "ホタル"),
    ("ねむらない 空", "ある 国では、夜でも 空が 明るい ままだ、という うわさ。", "白夜"),
    ("空の カーテン", "冬の 北の 空に、緑の カーテンが ゆれる、という うわさ。", "オーロラ"),
    ("ささやく 砂", "浜の 砂を ふむと、きゅっきゅっと 歌う、という うわさ。", "鳴き砂"),
    ("雪の かたりべ", "雪の 夜に、白い 着物の 人が 昔話を する、という うわさ。", "雪女"),
    ("すわる ちいさな かげ", "古い 家の 部屋に、子どもの かげが すわって いる、という うわさ。", "座敷わらし"),
    ("川の いたずら", "川の 近くで、小さな 手が 足を ちょんと つつく、という うわさ。", "河童"),
    ("森の 高い 鼻", "森の おくで、赤い 顔の ひとが 風を 呼ぶ、という うわさ。", "天狗"),
    ("海の 歌ひめ", "夕ぐれの 岩の 上で、だれかが 歌って いる、という うわさ。", "人魚"),
    ("学校の 数", "夜の 校舎には、ふしぎな はなしが 7 つ ある、という うわさ。", "学校の怪談"),
    ("空の わっか", "太陽の まわりに、大きな 光の わが できる、という うわさ。", "日暈"),
    ("まよいの 家", "山の 中で、まよい こむと、だれも いない りっぱな 家が ある、という うわさ。", "マヨイガ"),
]
N = len(RUMOURS)
SEED = 20270103


def _lcg(seed):
    st = [seed & 0x7FFFFFFF]

    def nxt(n):
        st[0] = (st[0] * 1103515245 + 12345) & 0x7FFFFFFF
        return (st[0] >> 16) % n
    return nxt


def rolls(seed=SEED, count=400):
    r = _lcg(seed)
    return [r(6) + 1 for _ in range(count)]


def position(seed, turns):
    return sum(rolls(seed)[:turns]) % N


def wikipedia_url(word):
    from urllib.parse import quote
    return "https://ja.wikipedia.org/w/index.php?search=" + quote(word, safe="")


BRIEF = {
    "title": "妖精の エンジニアライフ(下書き): 指示書",
    "to": "the gemFairy engineers", "status": "a brief and a first playable page; the rest is planned",
    "story_fiction": {"premise": "a classmate (invented) is chosen to play the commander in a giant-robot stage play; the engineers follow an invented couple's careers through the play's making",
                      "not_done": "no real friend, spouse or career is traced or written about; no existing franchise's names or characters are used; a real ticket's artwork is not stored (its words may be described by the owner and used as an idea)"},
    "pillars": ["modern, stylish design (our own palette and drawings)", "Pink_Pos_OS aeroplane gadgets and music knowledge as the tools of the engineers", "a shader-made cabin sky, then a watchable sports moment on the seat screen (invented match)",
                "Luna-6's journey as an in-game loop: 'souvenir points' for checking rumours, no affiliate system and no commission", "a music-backed rumour sugoroku with Wikipedia checking built in"],
    "scene_order": ["aeroplane cabin with a cabin attendant", "seat screen with an invented match", "the rumour sugoroku ring", "back to the cabin for the next round"],
    "rules": ["a cabin attendant is drawn faceless and fully uniformed; no real person's likeness", "every rumour is marked as an invention; the keyword is a real phenomenon or folklore to check", "nothing is bought, booked or signed; points are not money",
              "music is the player's own file and starts only after a click", "the Wikipedia link is a plain link: it sends its search word to Wikipedia only when clicked, and carries no commission code", "rest is always offered"],
    "source_note": "the owner pasted two literature-and-travel summaries written by another AI about two real authors; they are unverified, used only for the mood of 'a hotel as a temporary home'; a living author's reported residences are not recorded",
    "next": ["the ticket words from the owner (as an idea)", "outfits for the cabin attendant fairy", "a seat-screen match with simple rules", "more rumours, one keyword each"],
}


def build():
    return {"schema": "rumour-sugoroku/1", "date": "2027-01-03", "brief": BRIEF, "ring": N, "seed": SEED,
            "rumours": [{"title": t, "text": x, "keyword": k} for t, x, k in RUMOURS],
            "wikipedia": {"base": "https://ja.wikipedia.org/w/index.php?search=", "sent_when": "only when the player clicks the link", "commission": None},
            "points": {"per_checked_square": 1, "meaning": "in-game souvenir points, not money"},
            "shader": {"kind": "a still fragment shader (no animation loop): a cabin-window sky from dawn through noon to dusk, a slider sets the time of day", "fallback": "a short text if the device cannot draw it"},
            "music": {"source": "the player's own file", "autoplay": False, "stored": False, "sent": False}}


FRAG = """precision mediump float;uniform vec2 r;uniform float t;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+vec2(1.,1.)),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<4;i++){v+=a*n(p);p*=2.;a*=.5;}return v;}
void main(){vec2 uv=gl_FragCoord.xy/r;vec2 p=(uv-.5)*vec2(r.x/r.y,1.);
vec3 dawn=vec3(.98,.78,.62),noon=vec3(.45,.72,.95),dusk=vec3(.55,.35,.6);
vec3 top=mix(mix(dawn,noon,smoothstep(0.,.5,t)),dusk,smoothstep(.5,1.,t));
vec3 bot=vec3(.95,.92,.88)*(1.-.35*t);vec3 c=mix(bot,top,uv.y);
float cl=fbm(vec2(uv.x*4.+t*3.,uv.y*6.));c=mix(c,vec3(1.),smoothstep(.5,.8,cl)*.8*(1.-uv.y*.5));
float win=1.-smoothstep(.36,.38,length(vec2(p.x*.55,p.y)));c=mix(vec3(.18,.17,.16),c,win);gl_FragColor=vec4(c,1.);}"""

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#ece6dc;color:#1c1917;font:17px/1.7 "Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:620px;margin:0 auto;padding:12px}
.panel{background:#fffdf8;border-radius:16px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:18px;margin:0 0 6px}
.small{font-size:14px;color:#57534e}
button{font:inherit;padding:10px 14px;margin:4px;border:2px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:12px;cursor:pointer;min-height:44px}
button.on{background:#1c1917;color:#fffaf1}
button:focus-visible,input:focus-visible,a:focus-visible{outline:3px solid #1f6fe0;outline-offset:2px}
a{color:#0b4fb3}
canvas{display:block;width:100%;height:auto;border-radius:12px;background:#2b2a28}
.cabin{display:grid;grid-template-columns:1fr 88px;gap:8px;align-items:end}
.ca{width:88px;height:auto}
.seat{background:#0b0b0b;color:#f5f1e8;border-radius:10px;padding:8px 12px;margin-top:8px;font-size:15px}
.ring{display:grid;grid-template-columns:repeat(5,1fr);gap:4px}
.sq{border:2px solid #1c1917;border-radius:8px;background:#fffaf1;text-align:center;min-height:44px;font-size:15px}
.sq.done{background:#dfeedd}.sq.here{background:#fde7b0;font-weight:bold}
input[type=range],input[type=file]{width:100%}audio{width:100%}
.msg{min-height:1.6em}
textarea{font:inherit;width:100%;min-height:80px;padding:8px;margin:4px 0;border:2px solid #78716c;border-radius:10px;background:#fff;color:#1c1917}
.rest{text-align:center;padding:26px}
""".strip() + "\n" + dh.CSS

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function sv(t,a){var e=document.createElementNS(NS,t);if(a)for(var k in a)e.setAttribute(k,a[k]);return e}
function rng(seed){var st=seed&0x7fffffff;return function(n){st=(Math.imul(st,1103515245)+12345)&0x7fffffff;return (st>>>16)%n}}
DOORHANGER
var N=D.ring,r=rng(D.seed),rolls=[];for(var i=0;i<400;i++)rolls.push(r(6)+1);
var L=D.limits;
SAVECODE
var S={t:fresh(),code:"",lmsg:"",turns:0,total:0,pos:0,done:{},points:0,laps:0,time:40,resting:false,musicUrl:null,musicName:"",msg:""};
var root=document.getElementById("app"),shader={ok:null,gl:null,p:null};
var cv=el("canvas",{width:"360",height:"180","aria-label":"まどの そら(シェーダーで かいた え)"});   // one canvas and one GPU context for the whole visit: a new one per redraw ran out of contexts
function btn(label,fn,on){var b=el("button",{type:"button"},label);if(on)b.className="on";b.addEventListener("click",fn);return b}
function drawShader(canvas){var gl=shader.gl||canvas.getContext("webgl",{preserveDrawingBuffer:true});if(!gl){shader.ok=false;return}
  if(!shader.p){var vs="attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}";
    var mk=function(t,src){var o=gl.createShader(t);gl.shaderSource(o,src);gl.compileShader(o);return gl.getShaderParameter(o,gl.COMPILE_STATUS)?o:null};
    var v=mk(gl.VERTEX_SHADER,vs),f=mk(gl.FRAGMENT_SHADER,D.frag);if(!v||!f){shader.ok=false;return}
    var p=gl.createProgram();gl.attachShader(p,v);gl.attachShader(p,f);gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS)){shader.ok=false;return}
    gl.useProgram(p);var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
    var a=gl.getAttribLocation(p,"a");gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
    shader.gl=gl;shader.p=p;shader.ur=gl.getUniformLocation(p,"r");shader.ut=gl.getUniformLocation(p,"t")}
  gl.useProgram(shader.p);gl.viewport(0,0,canvas.width,canvas.height);gl.uniform2f(shader.ur,canvas.width,canvas.height);gl.uniform1f(shader.ut,S.time/100);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);shader.ok=true}
function ca(){var s=sv("svg",{viewBox:"0 0 88 150","class":"ca",role:"img","aria-label":"キャビンアテンダント(かおの ない え)"});
  s.appendChild(sv("path",{d:"M22,62 Q44,50 66,62 L70,140 H18 Z",fill:"#1f3a6b",stroke:"#1c1917","stroke-width":2}));s.appendChild(sv("path",{d:"M36,62 L44,80 L52,62 Z",fill:"#d9480f"}));
  s.appendChild(sv("circle",{cx:44,cy:36,r:18,fill:"#f3d9b1",stroke:"#1c1917","stroke-width":2}));s.appendChild(sv("path",{d:"M24,30 Q44,4 64,30 Q44,22 24,30 Z",fill:"#1f3a6b",stroke:"#1c1917","stroke-width":2}));return s}
function music(){var p=el("div");p.appendChild(el("label",null,"すきな 音楽(自分の ファイル。この たんまつの なかだけ)"));var i=el("input",{type:"file",accept:"audio/*","aria-label":"音楽の ファイル"});
  i.addEventListener("change",function(){var f=i.files&&i.files[0];if(!f)return;if(S.musicUrl)URL.revokeObjectURL(S.musicUrl);S.musicUrl=URL.createObjectURL(f);S.musicName=f.name;render()});p.appendChild(i);
  if(S.musicUrl){p.appendChild(el("p",{"class":"small"},"えらんだ 曲: "+S.musicName));p.appendChild(el("audio",{controls:"controls",src:S.musicUrl,"aria-label":"えらんだ 曲"}))}return p}
function linkPanel(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"つなぐ(セーブコード)"));p.appendChild(el("p",{"class":"small"},"すごろくの 進みと おみやげポイントを コードに して、市場や 旅行記に わたせます。ポイントは 市場と 同じ 財布です。どこにも おくられません。"));
  var out=el("textarea",{readonly:"readonly","aria-label":"セーブコード"});out.value=S.code;p.appendChild(btn("コードを つくる",function(){var o=JSON.parse(JSON.stringify(S.t));o.bag={points:S.points,owned:S.t.bag?S.t.bag.owned.slice():[]};var d=[];for(var k in S.done)d.push(+k);o.rumour={turns:S.turns,done:d};S.t=validate(o);S.code=enc(S.t);S.lmsg="コードを つくったよ。";render()}));p.appendChild(out);
  var inn=el("textarea",{"aria-label":"もらった コード"});p.appendChild(inn);p.appendChild(btn("よみこむ",function(){importText(inn.value)}));
  p.appendChild(el("p",{"class":"lmsg"},S.lmsg||""));var a=el("p");a.appendChild(el("a",{href:"hologram_duty_free.html"},"めんぜい ラウンジで ポイントを つかう →"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_life_hub.html"+(S.code?"#code="+S.code:"")},"入口に もどる"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_travel_start.html"},"← 旅行記に もどる"));p.appendChild(a);return p}
function importText(text){try{var o=dec(text);S.t=o;if(o.bag)S.points=o.bag.points;if(o.rumour){S.turns=o.rumour.turns;S.total=0;for(var i=0;i<S.turns;i++)S.total+=rolls[i];S.pos=S.total%N;S.laps=Math.floor(S.total/N);S.done={};o.rumour.done.forEach(function(x){S.done[x]=true})}S.lmsg="よみこんだよ。";S.code=""}catch(e){S.lmsg="コードが こわれて いるか、ちがう しゅるい みたい。"}render()}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(S.resting){var q=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");q.insertBefore(doorHanger(),q.firstChild);q.appendChild(el("br"));q.appendChild(btn("もどる",function(){S.resting=false;render()}));root.appendChild(q);return}
  root.appendChild(btn("やすむ",function(){S.resting=true;render()}));
  var c=el("div",{"class":"panel"});c.appendChild(el("h2",null,"ひこうきの なか"));var g=el("div",{"class":"cabin"});g.appendChild(cv);g.appendChild(ca());c.appendChild(g);
  var tl=el("label",null,"そらの じかん(あさ→ひる→ゆうがた)");var tr=el("input",{type:"range",min:0,max:100,"aria-label":"そらの じかん"});tr.value=S.time;tr.addEventListener("input",function(){S.time=+tr.value;drawShader(cv)});tl.appendChild(tr);c.appendChild(tl);
  c.appendChild(el("p",null,"キャビンアテンダント: 「シートベルトを しめてね。ゆっくり たびを はじめましょう。」"));c.appendChild(el("div",{"class":"seat"},"シートの 画面(デモ・そうさく): きょうの しあい  ほし 2 - 1 つき"));
  c.appendChild(music());root.appendChild(c);
  var w=el("div",{"class":"panel"});w.appendChild(el("h2",null,"うわさの すごろく"));w.appendChild(el("p",{"class":"small"},"どの うわさも そうさく(つくりばなし)です。ほんとうの ことは、Wikipedia で たしかめて みよう。"));
  w.appendChild(el("p",null,"手数 "+S.turns+" ／ ひとまわり "+S.laps+" ／ おみやげポイント "+S.points+"(ゲームの 点。お金では ありません)"));
  var ring=el("div",{"class":"ring"});D.rumours.forEach(function(x,i){ring.appendChild(el("div",{"class":"sq"+(S.done[i]?" done":"")+(i===S.pos?" here":"")},String(i+1)))});w.appendChild(ring);
  var cur=D.rumours[S.pos];var card=el("div",{"class":"panel"});card.appendChild(el("h2",null,(S.pos+1)+". "+cur.title));card.appendChild(el("p",null,cur.text));card.appendChild(el("p",{"class":"small"},"(そうさく) ほんとうの ことばは「"+cur.keyword+"」。"));
  var a=el("a",{href:D.wikipedia.base+encodeURIComponent(cur.keyword),target:"_blank",rel:"noopener noreferrer"},"Wikipedia で しらべる");card.appendChild(a);card.appendChild(el("p",{"class":"small"},"おした ときだけ、この ことばが Wikipedia に とどきます。手数料の しくみは ありません。"));
  card.appendChild(btn(S.done[S.pos]?"しらべた(もう スタンプ ずみ)":"しらべた ことに する",function(){if(!S.done[S.pos]){S.done[S.pos]=true;S.points+=D.points.per_checked_square;S.msg="スタンプを おしたよ。+1 点。"}render()},!!S.done[S.pos]));w.appendChild(card);
  w.appendChild(btn("さいころを ふる",function(){S.total+=rolls[S.turns];S.pos=S.total%N;S.laps=Math.floor(S.total/N);S.turns++;S.msg="さいころの 目: "+rolls[S.turns-1];render()}));
  w.appendChild(el("p",{"class":"msg"},S.msg||"さいころを ふってみよう。ゴールは ないよ。なんど でも まわって いいよ。"));root.appendChild(w);root.appendChild(linkPanel());
  drawShader(cv)}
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
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; media-src blob:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>うわさの 旅すごろく</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>うわさの 旅すごろく</h1><p class=\"small\">ゲームの なかの おはなしです(18 さい いじょう)。なにも おくらないし、ほぞんしません。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, dh.SYMBOL, blob, JS)


def main():
    (ROOT / "play/rumour_sugoroku.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/rumour_sugoroku.html").write_text(html(), encoding="utf-8")
    md = ["# " + BRIEF["title"], "", "**宛先**: gemFairy のエンジニア達。**状態**: 指示書と、最初に遊べるページ(`play/rumour_sugoroku.html`)。", "", "## 物語(すべて架空)", "- " + BRIEF["story_fiction"]["premise"].replace("a classmate (invented) is chosen to play the commander in a giant-robot stage play; the engineers follow an invented couple's careers through the play's making", "巨大ロボ劇の司令官役に選ばれた、架空の同級生。エンジニアの妖精達が、架空の夫婦の経歴を、劇づくりの中でたどる。"),
          "- **実在の ご友人、奥様、経歴は、たどらない。** 既存の作品の名前や登場人物は使わない。前売り券の実物の絵は保存せず、ことばの説明を着想にする。", "", "## 柱"] + ["- " + x for x in BRIEF["pillars"]] + ["", "## 場面の順", *["%d. %s" % (i + 1, x) for i, x in enumerate(BRIEF["scene_order"])], "", "## 決まりごと", *["- " + x for x in BRIEF["rules"]], "",
          "## 資料について", "- " + BRIEF["source_note"], "", "## 次", *["- " + x for x in BRIEF["next"]], ""]
    (ROOT / "docs/rumour_sugoroku_brief.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote play/rumour_sugoroku.json, .html and docs/rumour_sugoroku_brief.md")


if __name__ == "__main__":
    sys.exit(main())
