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
assert sc.LIMITS["outfit"] == od.COUNTS                                       # the code's limits are the outfit list

fd = _load("figure_draw")
COAT_PARTS, SCARF_PARTS, EXTRA_PARTS = fd.COAT_PARTS, fd.SCARF_PARTS, fd.EXTRA_PARTS


def build():
    return {"schema": "outfit-picker/1", "date": "2027-01-03",
            "names": fd.draw_data()["names"], "defaults": {"coat": 0, "scarf": 0, "extra": 0, "hue1": 200, "hue2": 340},
            "rules": ["every outfit covers the body from the shoulders to the ankles (the lowest edge of each outfit is at or below y = 300 of 340, and the torso starts at the shoulders)", "the figure is a plain drawing with no face features and no likeness of anyone",
                      "nothing in the page can remove a garment: there is no undress control", "colours are chosen by two sliders and a few buttons; nothing is stored or sent"],
            "reads": "face type (honeycomb) and wig (dashboard) from the shared save code; writes an optional 'outfit' into it",
            "defaults_when_missing": "face type: egg; wig: bob in a pink hue",
            "coats": fd.draw_data()["coats"], "scarves": fd.draw_data()["scarves"], "extras": fd.draw_data()["extras"]}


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
FIGURE
function fig(){var w=S.t.wig||{id:0,hue:330,size:100,length:100,fav:[]};return figure(S.t.face===null?0:S.t.face,w,S.o,true,"ふくの ぷれびゅー")}
function choices(title,key,names){var p=el("div");p.appendChild(el("h2",null,title));names.forEach(function(n,i){p.appendChild(btn(n,function(){S.o[key]=i;render()},S.o[key]===i))});return p}
function slider(label,key){var l=el("label",null,label);var r=el("input",{type:"range",min:0,max:359,"aria-label":label});r.value=S.o[key];r.addEventListener("input",function(){S.o[key]=+r.value;var pv=document.getElementById("pv");pv.parentNode.replaceChild(fig(),pv)});l.appendChild(r);return l}
function linkPanel(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"つなぐ(セーブコード)"));p.appendChild(el("p",{"class":"small"},"旅行記や ダッシュボードの コードを よみこむと、顔型と ウィッグが ここに でます。えらんだら コードを つくりなおして わたしてね。どこにも おくられません。"));
  var out=el("textarea",{readonly:"readonly","aria-label":"セーブコード"});out.value=S.code;p.appendChild(btn("コードを つくる",function(){var o=JSON.parse(JSON.stringify(S.t));o.outfit=JSON.parse(JSON.stringify(S.o));S.t=validate(o);S.code=enc(S.t);S.lmsg="コードを つくったよ。";render()}));p.appendChild(out);
  var inn=el("textarea",{"aria-label":"もらった コード"});p.appendChild(inn);p.appendChild(btn("よみこむ",function(){importText(inn.value)}));
  p.appendChild(el("p",{"class":"lmsg"},S.lmsg||""));var a=el("p");a.appendChild(el("a",{href:"dashboard_decks.html"},"ダッシュボードで ウィッグを えらびなおす →"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_life_hub.html"+(S.code?"#code="+S.code:"")},"入口に もどる"));a.appendChild(el("br"));a.appendChild(el("a",{href:"fairy_travel_start.html"},"← 旅行記に もどる"));p.appendChild(a);return p}
function importText(text){try{var o=dec(text);S.t=o;if(o.outfit)S.o=JSON.parse(JSON.stringify(o.outfit));S.lmsg="よみこんだよ。";S.code=""}catch(e){S.lmsg="コードが こわれて いるか、ちがう しゅるい みたい。"}render()}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(S.resting){var q=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");q.insertBefore(doorHanger(),q.firstChild);q.appendChild(el("br"));q.appendChild(btn("もどる",function(){S.resting=false;render()}));root.appendChild(q);return}
  root.appendChild(btn("やすむ",function(){S.resting=true;render()}));
  var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"ふくを えらぶ"));p.appendChild(fig());
  p.appendChild(el("p",{"class":"small"},"顔型と ウィッグは、旅行記と ダッシュボードの コードから。なければ「卵型」と「ボブ」です。どの ふくも、かたから あしくびまで ぜんぶ おおいます。"));
  p.appendChild(choices("ふく","coat",D.names.coat));p.appendChild(choices("マフラー","scarf",D.names.scarf));p.appendChild(choices("かざり","extra",D.names.extra));p.appendChild(slider("ふくの いろ","hue1"));p.appendChild(slider("マフラーと かざりの いろ","hue2"));root.appendChild(p);root.appendChild(linkPanel())}
var hc=hashCode();if(hc){importText(hc);if(history.replaceState)history.replaceState(null,"",location.pathname)}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).replace("SAVECODE", sc.JS_CODE).replace("FIGURE", fd.JS_FIGURE).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    data["limits"] = sc.LIMITS
    data.update({k: v for k, v in fd.draw_data().items() if k not in data})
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
