#!/usr/bin/env python3
"""The entrance of the fairy travel log (FairyLifeGame): one static page that shows where the player stands (read from the shared save code) and opens the other pages.
When a code has been pasted, every link to a page of the travel log carries it after '#code=' and the page reads it on opening (the part after '#' is never sent to any server, and the page removes it from the address at once).
A page can hand its new code back the same way through its 'back to the entrance' link. Nothing is stored or sent; the order of the pages is only a suggestion."""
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
hf = _load("hologram_duty_free")

# pages that read the shared code (they take '#code=...')
TRAVEL_PAGES = [
    {"file": "fairy_travel_start.html", "name": "ハニカムと メモリーカード", "what": "顔型を えらぶ。すきな 曲の 名前と、旅の しおり。", "order": 1},
    {"file": "dashboard_decks.html", "name": "ダッシュボード", "what": "2 台の ターンテーブルと、ウィッグを えらぶ MIDI。", "order": 2},
    {"file": "outfit_picker.html", "name": "ふくを えらぶ", "what": "6 つの ふく、マフラー、かざり、色。", "order": 3},
    {"file": "mr_stage.html", "name": "MR の ステージ", "what": "ためして、ステージに あげて、ふりかえる。", "order": 4},
    {"file": "rumour_sugoroku.html", "name": "うわさの 旅すごろく", "what": "つくりばなしの うわさを、Wikipedia で たしかめる。", "order": 0},
    {"file": "hologram_duty_free.html", "name": "めんぜい ラウンジの 市場", "what": "おみやげポイントで、つくりものの 品を かう(ゲーム)。", "order": 0},
]
OTHER_PAGES = [
    {"file": "first_games.html", "name": "はじめの ゲーム", "what": "タロット・デュエルと、METADOGG ソリティア双六。"},
    {"file": "colour_magician.html", "name": "いろの まじゅつし", "what": "全年齢。色を まぜて あそぶ。"},
    {"file": "tarot_back_gallery.html", "name": "タロットの うら", "what": "59 しゅるいの 裏面の デザイン。"},
    {"file": "era_play.html", "name": "ERA の 劇", "what": "ゲームの なかの 戯曲。"},
    {"file": "era_solitaire.html", "name": "ERA の ソルフェージュ・ソリティア", "what": "音階を のぼる ソリティア。"},
    {"file": "alto_clef_lesson.html", "name": "アルト譜表の じゅぎょう", "what": "音楽の ゲームの 学び。"},
    {"file": "treble_bass_lesson.html", "name": "ト音・ヘ音の じゅぎょう", "what": "音楽の ゲームの 学び。"},
    {"file": "kids_clefs_and_circles.html", "name": "こども向け(おんがくと えん)", "what": "こども向け。何も おくらない。"},
]


def summary(state):
    """What the entrance says about a save code (the page computes the same)."""
    s = state.get("stage") or {"tried": False, "staged": False, "looked": False}
    steps = sum([state.get("face") is not None, state.get("wig") is not None, state.get("outfit") is not None, s["tried"], s["staged"], s["looked"]])
    bag = state.get("bag")
    rum = state.get("rumour")
    return {"face": None if state.get("face") is None else ft.FACES[state["face"]]["name"], "wig": None if not state.get("wig") else dw.WIGS[state["wig"]["id"]]["name"],
            "coat": None if not state.get("outfit") else od.COATS[state["outfit"]["coat"]], "stage": steps, "points": None if not bag else bag["points"], "goods": 0 if not bag else len(bag["owned"]),
            "checked": None if not rum else len(rum["done"]), "songs": len(state.get("playlist", []))}


def build():
    return {"schema": "fairy-life-hub/1", "date": "2027-01-03", "travel_pages": TRAVEL_PAGES, "other_pages": OTHER_PAGES,
            "handoff": "a pasted code is carried to a page after '#code='; the page reads it on opening and removes it from the address; the part after '#' is never sent to a server",
            "order_note": "the numbers 1 to 4 are only a suggestion; the sugoroku and the market can be visited at any time; nothing is required",
            "rules": ["nothing is stored or sent", "no timer, no streak, no reminder; rest is always offered", "the page only shows what the code contains and opens other pages"]}


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#efe9df;color:#1c1917;font:17px/1.7 "Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:640px;margin:0 auto;padding:12px}
.panel{background:#fffdf8;border-radius:16px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:18px;margin:0 0 6px}
.small{font-size:14px;color:#57534e}
button{font:inherit;padding:10px 14px;margin:4px;border:2px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:12px;cursor:pointer;min-height:44px}
button:focus-visible,textarea:focus-visible,a:focus-visible{outline:3px solid #1f6fe0;outline-offset:2px}
a{color:#0b4fb3}
ul.pages{list-style:none;padding:0;margin:0}ul.pages li{border-bottom:1px solid #e3dccf;padding:8px 0}ul.pages a{font-weight:bold}
ul.now{padding-left:20px;margin:4px 0}
textarea{font:inherit;width:100%;min-height:80px;padding:8px;margin:4px 0;border:2px solid #78716c;border-radius:10px;background:#fff;color:#1c1917}
.msg,.lmsg{min-height:1.6em}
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
var S={t:fresh(),loaded:false,code:"",lmsg:"",resting:false};
var root=document.getElementById("app");
function btn(label,fn){var b=el("button",{type:"button"},label);b.addEventListener("click",fn);return b}
function href(file,carry){return (carry&&S.loaded)?file+"#code="+enc(S.t):file}
function importText(text){try{S.t=dec(text);S.loaded=true;S.lmsg="よみこんだよ。";S.code=""}catch(e){S.lmsg="コードが こわれて いるか、ちがう しゅるい みたい。"}render()}
function steps(){var t=S.t,s=t.stage||{tried:false,staged:false,looked:false};return [t.face!==null,!!t.wig,!!t.outfit,s.tried,s.staged,s.looked].filter(function(x){return x}).length}
function now(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"いまの ようす"));var t=S.t,ul=el("ul",{"class":"now"});
  function li(s){ul.appendChild(el("li",null,s))}
  if(!S.loaded){p.appendChild(el("p",{"class":"small"},"コードを よみこむと、ここに ようすが でます。なくても、どの ページにも いけます。"));return p}
  li("顔型: "+(t.face===null?"まだ":D.faces[t.face]));li("ウィッグ: "+(t.wig?D.wigs[t.wig.id]:"まだ"));li("ふく: "+(t.outfit?D.coats[t.outfit.coat]:"まだ"));li("MR ステージ: できた "+steps()+" / 6");
  li("すきな 曲: "+t.playlist.length+" 曲");li("うわさの すごろく: "+(t.rumour?"しらべた "+t.rumour.done.length+" / "+D.limits.rumour_squares+"(手数 "+t.rumour.turns+")":"まだ"));
  li("おみやげポイント: "+(t.bag?t.bag.points+"(もちもの "+t.bag.owned.length+" こ)":"まだ"));p.appendChild(ul);return p}
function list(title,pages,note,carry){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,title));if(note)p.appendChild(el("p",{"class":"small"},note));var ul=el("ul",{"class":"pages"});
  pages.forEach(function(x){var li=el("li");var a=el("a",{href:href(x.file,carry)},(x.order?x.order+". ":"")+x.name);li.appendChild(a);li.appendChild(el("div",{"class":"small"},x.what));ul.appendChild(li)});p.appendChild(ul);return p}
function codeBox(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"つなぐ(セーブコード)"));p.appendChild(el("p",{"class":"small"},"どこかの ページで つくった コードを ここに はると、リンクが その コードを もって ページを ひらきます。コードは この たんまつの なかだけで つかわれ、どこにも おくられません。"));
  var inn=el("textarea",{"aria-label":"もらった コード"});p.appendChild(inn);p.appendChild(btn("よみこむ",function(){importText(inn.value)}));
  var out=el("textarea",{readonly:"readonly","aria-label":"セーブコード"});out.value=S.code;p.appendChild(btn("いまの コードを 見る",function(){S.code=S.loaded?enc(S.t):"";S.lmsg=S.loaded?"コードを だしたよ。":"まだ なにも よみこんで いないよ。";render()}));p.appendChild(out);
  p.appendChild(el("p",{"class":"lmsg"},S.lmsg||""));return p}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(S.resting){var q=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");q.insertBefore(doorHanger(),q.firstChild);q.appendChild(el("br"));q.appendChild(btn("もどる",function(){S.resting=false;render()}));root.appendChild(q);return}
  root.appendChild(btn("やすむ",function(){S.resting=true;render()}));
  root.appendChild(now());
  root.appendChild(list("旅行記の ページ",D.travel_pages.filter(function(x){return x.order>0}),"1 から 4 は、おすすめの じゅんばんです。どこから でも いいよ。",true));
  root.appendChild(list("あそぶ",D.travel_pages.filter(function(x){return !x.order}),"いつでも、すきな ときに。",true));
  root.appendChild(list("ほかの ページ",D.other_pages,"この ページの コードは つかいません。"));
  root.appendChild(codeBox())}
var hc=hashCode();if(hc){importText(hc);if(history.replaceState)history.replaceState(null,"",location.pathname)}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).replace("SAVECODE", sc.JS_CODE).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    data["limits"] = sc.LIMITS
    data["faces"] = [f["name"] for f in ft.FACES]
    data["wigs"] = [w["name"] for w in dw.WIGS]
    data["coats"] = od.COATS
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>妖精の 旅行記(入口)</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>妖精の 旅行記(入口)</h1><p class=\"small\">ゲームの なかの おはなしです(18 さい いじょう)。なにも おくらないし、ほぞんしません。医療・法律・お金の助言ではありません。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, dh.SYMBOL, blob, JS)


def main():
    (ROOT / "play/fairy_life_hub.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/fairy_life_hub.html").write_text(html(), encoding="utf-8")
    print("wrote play/fairy_life_hub.json and play/fairy_life_hub.html")


if __name__ == "__main__":
    sys.exit(main())
