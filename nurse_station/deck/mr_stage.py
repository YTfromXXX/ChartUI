#!/usr/bin/env python3
"""The MR room of the fairy travel log: a try-on room (three light moods) and a stage where drawn models wear the wigs one after another in the fairy's outfit, with a small audience and a six-step progress list.
It reads the face type, wig and outfit from the shared save code and writes back three optional yes/no flags (tried, staged, looked back). The progress is only a count of steps done, kept on the device: no ranking, nothing sent
without the player copying a code to someone themselves. The models are plain drawings with no likeness of anyone; a live relay of a real show would need the organiser's and every model's consent and is NOT built."""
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
fd = _load("figure_draw")
dw = _load("dashboard_decks")

STEPS = ["顔型を えらぶ", "ウィッグを えらぶ", "ふくを えらぶ", "MR の 部屋で ためす", "ステージに あげる", "やすんで ふりかえる"]
MOODS = ["あさ", "ゆうがた", "よる"]
DEFAULTS = {"coat": 0, "scarf": 0, "extra": 0, "hue1": 200, "hue2": 340}


def progress(state):
    """How many of the six steps a save code shows as done (the page computes the same)."""
    s = state.get("stage") or {"tried": False, "staged": False, "looked": False}
    return sum([state.get("face") is not None, state.get("wig") is not None, state.get("outfit") is not None, s["tried"], s["staged"], s["looked"]])


def centre_wig(wig_id, spot_shift):
    """The wig in the middle of the stage line after moving the spotlight by spot_shift (the player's wig is in the middle at first)."""
    return (wig_id + spot_shift) % len(dw.WIGS)


def build():
    return {"schema": "mr-stage/1", "date": "2027-01-03", "steps": STEPS, "moods": MOODS, "defaults": DEFAULTS, "models_on_stage": 5,
            "rules": ["the progress is a count of steps done, kept on the device; no ranking of people", "the models are plain drawings with no likeness of anyone", "a live relay of a real show is not built: it needs the organiser's and every model's consent",
                      "there is no timer, no streak and no reminder; rest is always offered and 'looking back' is itself a step", "nothing is sent: a save code is copied by the player"],
            "reads": "face type, wig and outfit from the shared save code; writes three yes/no flags (tried, staged, looked back)",
            "applause": "a counter on the page only; it is not saved and not shown to anyone"}


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#efe9df;color:#1c1917;font:17px/1.7 "Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:640px;margin:0 auto;padding:12px}
.panel{background:#fffdf8;border-radius:16px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:18px;margin:0 0 6px}
.small{font-size:14px;color:#57534e}
button{font:inherit;padding:10px 14px;margin:4px;border:2px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:12px;cursor:pointer;min-height:44px}
button.on{background:#1c1917;color:#fffaf1}
button:focus-visible,textarea:focus-visible,a:focus-visible{outline:3px solid #1f6fe0;outline-offset:2px}
a{color:#0b4fb3}
.room{border-radius:14px;padding:6px;margin:6px 0}.mood0{background:#fdf0d5}.mood1{background:#f6c9a0}.mood2{background:#b9c4e6}
.fig{display:block;width:200px;max-width:60%;height:auto;margin:4px auto}
.runway{display:flex;gap:4px;align-items:flex-end;justify-content:center;background:#d8cfc0;border-radius:12px;padding:8px 4px}
.mini{width:72px;height:auto;display:block}.spot{outline:3px solid #f6c453;border-radius:10px;background:#fff6dc}
.aud{display:flex;gap:6px;justify-content:center;margin:6px 0}.aud svg{width:22px;height:22px}
ol.steps{padding-left:22px;margin:4px 0}ol.steps li.done{font-weight:bold}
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
FIGURE
var S={t:fresh(),mood:0,spot:null,applause:0,resting:false,code:"",lmsg:"",msg:"",summary:""};
var root=document.getElementById("app");
function btn(label,fn,on){var b=el("button",{type:"button","aria-pressed":String(!!on)},label);if(on)b.className="on";b.addEventListener("click",fn);return b}
function st(){return S.t.stage||{tried:false,staged:false,looked:false}}
function outfit(){return S.t.outfit||D.defaults}
function wig(){return S.t.wig||{id:0,hue:330,size:100,length:100,fav:[]}}
function face(){return S.t.face===null?0:S.t.face}
function setStage(k){var s=st();var n={tried:s.tried,staged:s.staged,looked:s.looked};n[k]=true;S.t.stage=n}
function steps(){var s=st();return [S.t.face!==null,!!S.t.wig,!!S.t.outfit,s.tried,s.staged,s.looked]}
function done(){return steps().filter(function(x){return x}).length}
function spot(){return S.spot===null?((wig().id-2)%D.wig_names.length+D.wig_names.length)%D.wig_names.length:S.spot}
function room(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"MR の 部屋(ためす)"));
  D.moods.forEach(function(m,i){p.appendChild(btn(m,function(){S.mood=i;render()},S.mood===i))});
  var r=el("div",{"class":"room mood"+S.mood});r.appendChild(figure(face(),wig(),outfit(),true,"MR の 部屋"));p.appendChild(r);
  p.appendChild(btn("MR の 部屋で ためす",function(){setStage("tried");S.msg="ひかりの なかで くるっと ためしたよ。";render()}));
  p.appendChild(el("p",{"class":"small"},"顔型・ウィッグ・ふくは、旅行記などの コードから。なければ「卵型」「ボブ」「ワンピース」です。"));return p}
function stage(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"ステージ"));
  if(!st().staged){p.appendChild(el("p",{"class":"small"},"ためしたら、ステージに あげて みよう。モデルが つぎつぎに ウィッグを つけて あるきます(ぜんぶ 絵の モデルです)。"));p.appendChild(btn("ステージに あげる",function(){setStage("staged");S.msg="ステージに あがったよ。";render()}));return p}
  var n=D.wig_names.length,sp=spot(),rw=el("div",{"class":"runway",role:"group","aria-label":"ステージの モデル"});
  for(var j=0;j<D.models_on_stage;j++){var id=(sp+j)%n,w=wig(),mw={id:id,hue:(w.hue+j*40)%360,size:w.size,length:w.length,fav:[]};var h=el("div",{"class":j===2?"spot":""});h.appendChild(figure(face(),mw,outfit(),false,"モデル "+(j+1)));rw.appendChild(h)}
  p.appendChild(rw);p.appendChild(el("p",{"class":"mid"},"まんなかの ウィッグ: "+D.wig_names[(sp+2)%n]));
  p.appendChild(btn("← まえの ウィッグ",function(){S.spot=(sp+n-1)%n;render()}));p.appendChild(btn("つぎの ウィッグ →",function(){S.spot=(sp+1)%n;render()}));
  var au=el("div",{"class":"aud","aria-hidden":"true"});for(var k=0;k<9;k++){var a=sv("svg",{viewBox:"0 0 22 22"});a.appendChild(sv("circle",{cx:11,cy:8,r:5,fill:"#8a7f70"}));a.appendChild(sv("path",{d:"M2,22 Q11,8 20,22 Z",fill:"#8a7f70"}));au.appendChild(a)}p.appendChild(au);
  p.appendChild(btn("はくしゅ",function(){S.applause++;render()}));p.appendChild(el("span",{"class":"applause"},"はくしゅ "+S.applause+" かい"));return p}
function progress(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"できた こと"));var ol=el("ol",{"class":"steps"});var ds=steps();D.steps.forEach(function(s,i){ol.appendChild(el("li",{"class":ds[i]?"done":""},(ds[i]?"✓ ":"○ ")+s))});p.appendChild(ol);
  p.appendChild(el("p",{"class":"count"},"できた "+done()+" / "+D.steps.length));p.appendChild(el("p",{"class":"small"},"ぜんぶ やらなくて いいよ。ひとと くらべる ものでは ありません。やすんでも いいよ。"));
  p.appendChild(btn("やすんで ふりかえる",function(){setStage("looked");S.summary="きょうは "+done()+" こ できたね。ここまで でも じゅうぶん。ゆっくり やすんでね。";render()}));p.appendChild(el("p",{"class":"summary"},S.summary));return p}
function linkPanel(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"つなぐ(セーブコード)"));p.appendChild(el("p",{"class":"small"},"旅行記・ダッシュボード・ふくの 画面の コードを よみこむと、妖精が ここに でます。おわったら コードを つくりなおして わたしてね。どこにも おくられません。"));
  var out=el("textarea",{readonly:"readonly","aria-label":"セーブコード"});out.value=S.code;p.appendChild(btn("コードを つくる",function(){var o=JSON.parse(JSON.stringify(S.t));o.stage=st();S.t=validate(o);S.code=enc(S.t);S.lmsg="コードを つくったよ。";render()}));p.appendChild(out);
  var inn=el("textarea",{"aria-label":"もらった コード"});p.appendChild(inn);p.appendChild(btn("よみこむ",function(){importText(inn.value)}));
  p.appendChild(el("p",{"class":"lmsg"},S.lmsg||""));var a=el("p");a.appendChild(el("a",{href:"outfit_picker.html"},"ふくを えらびなおす →"));a.appendChild(el("br"));a.appendChild(el("a",{href:"dashboard_decks.html"},"ウィッグを えらびなおす →"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_life_hub.html"+(S.code?"#code="+S.code:"")},"入口に もどる"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_travel_start.html"},"← 旅行記に もどる"));p.appendChild(a);return p}
function importText(text){try{var o=dec(text);S.t=o;S.spot=null;S.lmsg="よみこんだよ。";S.code=""}catch(e){S.lmsg="コードが こわれて いるか、ちがう しゅるい みたい。"}render()}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(S.resting){var q=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");q.insertBefore(doorHanger(),q.firstChild);q.appendChild(el("br"));q.appendChild(btn("もどる",function(){S.resting=false;render()}));root.appendChild(q);return}
  root.appendChild(btn("やすむ",function(){S.resting=true;render()}));
  root.appendChild(progress());root.appendChild(room());root.appendChild(stage());root.appendChild(el("p",{"class":"msg"},S.msg));root.appendChild(linkPanel())}
var hc=hashCode();if(hc){importText(hc);if(history.replaceState)history.replaceState(null,"",location.pathname)}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).replace("SAVECODE", sc.JS_CODE).replace("FIGURE", fd.JS_FIGURE).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    data["limits"] = sc.LIMITS
    data.update(fd.draw_data())
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>MR の ステージ</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>MR の ステージ</h1><p class=\"small\">ゲームの なかの おはなしです(18 さい いじょう)。なにも おくらないし、ほぞんしません。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, dh.SYMBOL, blob, JS)


def main():
    (ROOT / "play/mr_stage.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/mr_stage.html").write_text(html(), encoding="utf-8")
    print("wrote play/mr_stage.json and play/mr_stage.html")


if __name__ == "__main__":
    sys.exit(main())
