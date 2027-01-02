#!/usr/bin/env python3
"""Builds play/alto_clef_lesson.html: a single-file page where the four gemFairies (characters of the game) go through the alto-clef unit. Strict CSP (style and script hashed, default-src 'none'), no network, no storage, no timers, no innerHTML, no style attributes.
The data are the JSON of play/alto_clef_lesson.json embedded in the page, so the page and the Python reference cannot differ. No score against anyone, no streak, answers can always be shown, a rest is always offered.
  python deck/alto_clef_page.py"""
import base64
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
import importlib.util as _ilu
_dhs = _ilu.spec_from_file_location("door_hanger", pathlib.Path(__file__).resolve().parent / "door_hanger.py")
dh = _ilu.module_from_spec(_dhs)
_dhs.loader.exec_module(dh)

CSS = """
html,body{margin:0;background:#e6dfd5;color:#1c1917;font-family:"Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:760px;margin:0 auto;padding:20px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:22px 0 8px}
.small{font-size:13px;color:#57534e}
.card{background:#f3eee6;border-radius:10px;padding:14px 16px;margin:10px 0}
button{font:inherit;padding:8px 12px;margin:3px;border:1px solid #1c1917;background:#f3eee6;color:#1c1917;border-radius:8px;cursor:pointer}
button:focus-visible{outline:3px solid #b9736c;outline-offset:2px}
button.on{background:#1c1917;color:#f3eee6}
.ok{color:#2f5d3a;font-weight:bold}.try{color:#8a4b45;font-weight:bold}
svg{display:block;max-width:100%;height:auto}
.rest{background:#ddd3c6;text-align:center;padding:30px;border-radius:10px}
""".strip()

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
var LETTERS=["C","D","E","F","G","A","B"];
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function sv(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,String(a[k]));return e}
function posJa(p){if(p>=0&&p<=8)return p%2===0?"第"+(p/2+1)+"線":"第"+((p-1)/2+1)+"間";return p<0?"第1線の"+(-p)+"つ下":"第5線の"+(p-8)+"つ上"}
function staff(p){
  var s=sv("svg",{viewBox:"0 0 360 200",role:"img","aria-label":"アルト譜表"});
  var i,y;
  for(i=0;i<5;i++){y=140-20*i;s.appendChild(sv("line",{x1:30,x2:340,y1:y,y2:y,stroke:"#1c1917","stroke-width":1.5}))}
  s.appendChild(sv("rect",{x:34,y:60,width:6,height:80,fill:"#1c1917"}));
  s.appendChild(sv("rect",{x:46,y:60,width:2.5,height:80,fill:"#1c1917"}));
  s.appendChild(sv("path",{d:"M 52 100 C 72 100, 78 80, 66 74 C 60 71, 56 77, 60 81",fill:"none",stroke:"#1c1917","stroke-width":3}));
  s.appendChild(sv("path",{d:"M 52 100 C 72 100, 78 120, 66 126 C 60 129, 56 123, 60 119",fill:"none",stroke:"#1c1917","stroke-width":3}));
  if(typeof p==="number"){
    var ny=140-10*p;
    function ledger(q){s.appendChild(sv("line",{x1:196,x2:244,y1:140-10*q,y2:140-10*q,stroke:"#1c1917","stroke-width":1.5}))}
    if(p<0){for(var q=-2;q>=p;q-=2)ledger(q)}else if(p>8){for(var r=10;r<=p;r+=2)ledger(r)}
    s.appendChild(sv("ellipse",{cx:220,cy:ny,rx:12,ry:8,fill:"#e6dfd5",stroke:"#1c1917","stroke-width":3}));
  }
  return s}
var fairy=D.lesson.fairies;var names=Object.keys(fairy);var cur=names[0];
var root=document.getElementById("app");
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  root.appendChild(el("h1",null,D.lesson.title));
  root.appendChild(el("p",{"class":"small"},"ゲームの妖精の学びの時間です。急ぎません。分からなくても大丈夫で、答えはいつでも見られます。"));
  var who=el("div",{"class":"card"});who.appendChild(el("div",null,"だれの覚え方で読む?"));
  names.forEach(function(n){var b=el("button",{type:"button","aria-pressed":String(n===cur)},n);if(n===cur)b.className="on";b.addEventListener("click",function(){cur=n;render()});who.appendChild(b)});
  who.appendChild(el("p",null,cur+":"+fairy[cur]));root.appendChild(who);
  root.appendChild(el("h2",null,"予習"));
  D.lesson.steps.forEach(function(st){var c=el("div",{"class":"card"});c.appendChild(el("strong",null,st.n+". "+st.title));c.appendChild(el("p",null,st.body));root.appendChild(c)});
  root.appendChild(el("h2",null,"アルト譜表の全部"));
  var tbl=el("div",{"class":"card"});
  tbl.appendChild(el("p",null,"線(下から):"+D.alto.lines_bottom_to_top.join("  ")));
  tbl.appendChild(el("p",null,"間(下から):"+D.alto.spaces_bottom_to_top.join("  ")));
  tbl.appendChild(el("p",{"class":"small"},"ト音記号との差:同じ位置で"+D.conversions.alto_vs_treble_steps_lower+"つ下。ヘ音記号との差:"+D.conversions.alto_vs_bass_steps_higher+"つ上。"));
  root.appendChild(tbl);
  root.appendChild(el("h2",null,"ためしてみる"));
  quizBox();
  root.appendChild(el("h2",null,"まだ書いていない単元"));
  var nw=el("div",{"class":"card"});D.lesson.not_written_yet.forEach(function(x){nw.appendChild(el("div",null,"・"+x))});
  nw.appendChild(el("p",{"class":"small"},"これは完全な音楽教育ではなく、アルト譜表の1単元です。"));root.appendChild(nw);
}
var qi=0,shown=false,resting=false,chosen=null;
function quizBox(){
  var box=el("div",{"class":"card"});root.appendChild(box);
  if(resting){var r=el("div",{"class":"rest"},"休んでいます。戻りたいときに、戻ってね。");var b=el("button",{type:"button"},"戻る");b.addEventListener("click",function(){resting=false;render()});r.appendChild(el("br"));r.appendChild(b);box.appendChild(r);return}
  if(qi>=D.quiz.length){box.appendChild(el("p",null,"おしまい。おつかれさま。最初から、もう一度もできます。"));var a=el("button",{type:"button"},"最初から");a.addEventListener("click",function(){qi=0;shown=false;chosen=null;render()});box.appendChild(a);return}
  var q=D.quiz[qi];var pos=null,text="",kind=q.kind;
  if(kind==="alto_position_to_note"){pos=q.position;text="アルト譜表の"+posJa(q.position)+"の音の名前(アルファベット)は?"}
  else if(kind==="alto_note_to_position"){text=q.note+" は、アルト譜表のどこ?"}
  else{pos=q.position;text=posJa(q.position)+":ト音記号では "+D.quiz_treble[String(q.position)]+"。アルト譜表では?(アルファベット)"}
  box.appendChild(el("div",{"class":"small"},"問 "+(qi+1)+" / "+D.quiz.length));
  box.appendChild(el("p",null,text));
  box.appendChild(staff(pos));
  var row=el("div",null);box.appendChild(row);
  var fb=el("p",{"aria-live":"polite"},"");
  function finish(right,ans){shown=true;fb.textContent=(right?"そのとおり!":"ちがうけれど、だいじょうぶ。")+" 答えは "+ans+" です。";fb.className=right?"ok":"try";next.hidden=false}
  if(kind==="alto_note_to_position"){for(var p=0;p<=8;p++){(function(p){var b=el("button",{type:"button"},posJa(p));b.addEventListener("click",function(){finish(p===q.answer_position,posJa(q.answer_position))});row.appendChild(b)})(p)}}
  else{LETTERS.forEach(function(L){var b=el("button",{type:"button"},L);b.addEventListener("click",function(){finish(L===q.answer,q.answer+(q.full?"("+q.full+")":""))});row.appendChild(b)})}
  var show=el("button",{type:"button"},"答えを見る");show.addEventListener("click",function(){var ans=kind==="alto_note_to_position"?posJa(q.answer_position):q.answer;fb.textContent="答えは "+ans+" です。見てもだいじょうぶ。";fb.className="";next.hidden=false});
  var rest=el("button",{type:"button"},"休む");rest.addEventListener("click",function(){resting=true;render()});
  var next=el("button",{type:"button"},"次へ");next.hidden=true;next.addEventListener("click",function(){qi++;render()});
  box.appendChild(fb);box.appendChild(show);box.appendChild(next);box.appendChild(rest);
}
render();
})();
""".strip()

CSS = CSS + "\n" + dh.CSS
JS = JS.replace("function render(){", dh.JS_FN + "function render(){", 1)
_REST = 'var r=el("div",{"class":"rest"},"休んでいます。戻りたいときに、戻ってね。");'
assert _REST in JS
JS = JS.replace(_REST, _REST + "r.insertBefore(doorHanger(),r.firstChild);", 1)
assert "doorHanger()" in JS


def _b64(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def build():
    data = json.loads((ROOT / "play/alto_clef_lesson.json").read_text(encoding="utf-8"))
    import importlib.util
    sp = importlib.util.spec_from_file_location("alto_clef_lesson", ROOT / "deck/alto_clef_lesson.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    data = dict(data, quiz_treble={str(p): m.name(m.pitch_at("treble", p)) for p in range(0, 9)})
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_b64(CSS), _b64(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>アルト譜表の予習(gemFairy)</title><style>%s</style></head>"
            "<body>" + dh.DEFS_SVG + "<main><div id=\"app\"></div><p class=\"small\">ゲームの中の学びの資料です。医療・法律・お金の助言ではありません。</p></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, blob, JS)


def main():
    (ROOT / "play/alto_clef_lesson.html").write_text(build(), encoding="utf-8")
    print("wrote play/alto_clef_lesson.html")


if __name__ == "__main__":
    main()
