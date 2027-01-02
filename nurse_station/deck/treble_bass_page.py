#!/usr/bin/env python3
"""Builds play/treble_bass_lesson.html: a single-file page where the four gemFairies go through the treble- and bass-clef unit. Strict CSP, no network, no storage, no timers, no innerHTML, no style attributes. The data are the JSON of play/treble_bass_lesson.json embedded in the page.
The clef shapes are simple hand-made drawings (not a font), and the page says so. No score against anyone, answers can always be shown, a rest is always offered.
  python deck/treble_bass_page.py"""
import importlib.util
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
import importlib.util as _ilu
_dhs = _ilu.spec_from_file_location("door_hanger", pathlib.Path(__file__).resolve().parent / "door_hanger.py")
dh = _ilu.module_from_spec(_dhs)
_dhs.loader.exec_module(dh)


def _page():
    sp = importlib.util.spec_from_file_location("alto_clef_page", HERE / "alto_clef_page.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


ap = _page()
CSS = ap.CSS

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
var LETTERS=["C","D","E","F","G","A","B"];
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function sv(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,String(a[k]));return e}
function posJa(p){
  if(p>=0&&p<=8)return p%2===0?"第"+(p/2+1)+"線":"第"+((p-1)/2+1)+"間";
  if(p===-1)return "第1線の下の間";if(p===-2)return "下の加線1本目";if(p===9)return "第5線の上の間";if(p===10)return "上の加線1本目";
  return p<0?"第1線の"+(-p)+"つ下":"第5線の"+(p-8)+"つ上"}
function clefGlyph(s,clef){
  if(clef==="treble"){
    s.appendChild(sv("path",{d:"M 56 40 C 72 40, 72 64, 56 84 L 56 150 C 56 176, 36 176, 36 162",fill:"none",stroke:"#1c1917","stroke-width":3}));
    s.appendChild(sv("path",{d:"M 56 84 C 30 84, 34 124, 58 122 C 74 120, 72 98, 56 98",fill:"none",stroke:"#1c1917","stroke-width":3}));
  }else{
    s.appendChild(sv("circle",{cx:46,cy:80,r:6,fill:"#1c1917"}));
    s.appendChild(sv("path",{d:"M 46 75 C 76 74, 76 112, 40 152",fill:"none",stroke:"#1c1917","stroke-width":3}));
    s.appendChild(sv("circle",{cx:84,cy:70,r:3.5,fill:"#1c1917"}));s.appendChild(sv("circle",{cx:84,cy:90,r:3.5,fill:"#1c1917"}));
  }}
function staff(clef,p){
  var s=sv("svg",{viewBox:"0 0 360 200",role:"img","aria-label":clef==="treble"?"ト音譜表":"ヘ音譜表"});
  var i;for(i=0;i<5;i++)s.appendChild(sv("line",{x1:30,x2:340,y1:140-20*i,y2:140-20*i,stroke:"#1c1917","stroke-width":1.5}));
  clefGlyph(s,clef);
  function ledger(q){s.appendChild(sv("line",{x1:196,x2:244,y1:140-10*q,y2:140-10*q,stroke:"#1c1917","stroke-width":1.5}))}
  if(typeof p==="number"){
    if(p<0){for(var q=-2;q>=p;q-=2)ledger(q)}else if(p>8){for(var r=10;r<=p;r+=2)ledger(r)}
    s.appendChild(sv("ellipse",{cx:220,cy:140-10*p,rx:12,ry:8,fill:"#e6dfd5",stroke:"#1c1917","stroke-width":3}));
  }
  return s}
var fairy=D.lesson.fairies,names=Object.keys(fairy),cur=names[0];
var root=document.getElementById("app");
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  root.appendChild(el("h1",null,D.lesson.title));
  root.appendChild(el("p",{"class":"small"},"ゲームの妖精の学びの時間です。急ぎません。分からなくても大丈夫で、答えはいつでも見られます。記号の形は、かんたんに描いたものです。"));
  var who=el("div",{"class":"card"});who.appendChild(el("div",null,"だれの覚え方で読む?"));
  names.forEach(function(n){var b=el("button",{type:"button","aria-pressed":String(n===cur)},n);if(n===cur)b.className="on";b.addEventListener("click",function(){cur=n;render()});who.appendChild(b)});
  who.appendChild(el("p",null,cur+":"+fairy[cur]));root.appendChild(who);
  root.appendChild(el("h2",null,"予習"));
  D.lesson.steps.forEach(function(st){var c=el("div",{"class":"card"});c.appendChild(el("strong",null,st.n+". "+st.title));c.appendChild(el("p",null,st.body));root.appendChild(c)});
  root.appendChild(el("h2",null,"二つの譜表の全部"));
  ["treble","bass"].forEach(function(c){var k=D.clefs[c];var b=el("div",{"class":"card"});
    b.appendChild(el("strong",null,c==="treble"?"ト音譜表":"ヘ音譜表"));b.appendChild(staff(c,k.landmark.position));
    b.appendChild(el("p",null,"線(下から):"+k.lines.join("  ")));b.appendChild(el("p",null,"間(下から):"+k.spaces.join("  ")));
    b.appendChild(el("p",{"class":"small"},"記号が決める音:"+k.landmark.note+"("+posJa(k.landmark.position)+")。中央のドは "+posJa(k.middle_c_position)+"。"));root.appendChild(b)});
  root.appendChild(el("p",{"class":"small"},"同じ位置の音は、ヘ音譜表のほうが "+D.bass_vs_treble_steps_lower+" つ下。"));
  root.appendChild(el("h2",null,"ためしてみる"));
  quizBox();
  root.appendChild(el("h2",null,"まだ書いていない単元"));
  var nw=el("div",{"class":"card"});D.lesson.not_written_yet.forEach(function(x){nw.appendChild(el("div",null,"・"+x))});
  nw.appendChild(el("p",{"class":"small"},"これは完全な音楽教育ではなく、ト音記号とヘ音記号の1単元です。"));root.appendChild(nw);
}
var qi=0,resting=false;
function quizBox(){
  var box=el("div",{"class":"card"});root.appendChild(box);
  if(resting){var r=el("div",{"class":"rest"},"休んでいます。戻りたいときに、戻ってね。");var b=el("button",{type:"button"},"戻る");b.addEventListener("click",function(){resting=false;render()});r.appendChild(el("br"));r.appendChild(b);box.appendChild(r);return}
  if(qi>=D.quiz.length){box.appendChild(el("p",null,"おしまい。おつかれさま。最初から、もう一度もできます。"));var a=el("button",{type:"button"},"最初から");a.addEventListener("click",function(){qi=0;render()});box.appendChild(a);return}
  var q=D.quiz[qi],k=q.kind,clef=q.clef||"treble",pos=null,text="";
  var cj=clef==="treble"?"ト音譜表":"ヘ音譜表";
  if(k==="position_to_note"){pos=q.position;text=cj+"の"+posJa(q.position)+"の音の名前(アルファベット)は?"}
  else if(k==="note_to_position"){text=cj+":"+q.note+" は、どこ?"}
  else{pos=q.position;text=posJa(q.position)+":ト音譜表では "+q.treble+"。ヘ音譜表では?(アルファベット)";clef="bass"}
  box.appendChild(el("div",{"class":"small"},"問 "+(qi+1)+" / "+D.quiz.length));
  box.appendChild(el("p",null,text));
  box.appendChild(staff(k==="treble_vs_bass"?"treble":clef,pos));
  var row=el("div",null);box.appendChild(row);
  var fb=el("p",{"aria-live":"polite"},"");var next=el("button",{type:"button"},"次へ");next.hidden=true;
  function finish(right,ans){fb.textContent=(right?"そのとおり!":"ちがうけれど、だいじょうぶ。")+" 答えは "+ans+" です。";fb.className=right?"ok":"try";next.hidden=false}
  if(k==="note_to_position"){for(var p=-2;p<=10;p++){(function(p){var b=el("button",{type:"button"},posJa(p));b.addEventListener("click",function(){finish(p===q.answer_position,posJa(q.answer_position))});row.appendChild(b)})(p)}}
  else{LETTERS.forEach(function(L){var b=el("button",{type:"button"},L);b.addEventListener("click",function(){finish(L===q.answer,q.answer+(q.full?"("+q.full+")":""))});row.appendChild(b)})}
  var show=el("button",{type:"button"},"答えを見る");show.addEventListener("click",function(){var ans=k==="note_to_position"?posJa(q.answer_position):q.answer;fb.textContent="答えは "+ans+" です。見てもだいじょうぶ。";fb.className="";next.hidden=false});
  var rest=el("button",{type:"button"},"休む");rest.addEventListener("click",function(){resting=true;render()});
  next.addEventListener("click",function(){qi++;render()});
  box.appendChild(fb);box.appendChild(show);box.appendChild(next);box.appendChild(rest);
}
render();
})();
""".strip()

JS = JS.replace("function render(){", dh.JS_FN + "function render(){", 1)
_REST = 'var r=el("div",{"class":"rest"},"休んでいます。戻りたいときに、戻ってね。");'
assert _REST in JS
JS = JS.replace(_REST, _REST + "r.insertBefore(doorHanger(),r.firstChild);", 1)
assert "doorHanger()" in JS


def build():
    data = json.loads((ROOT / "play/treble_bass_lesson.json").read_text(encoding="utf-8"))
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (ap._b64(CSS), ap._b64(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>ト音記号とヘ音記号の予習(gemFairy)</title><style>%s</style></head>"
            "<body>" + dh.DEFS_SVG + "<main><div id=\"app\"></div><p class=\"small\">ゲームの中の学びの資料です。医療・法律・お金の助言ではありません。</p></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, blob, JS)


def main():
    (ROOT / "play/treble_bass_lesson.html").write_text(build(), encoding="utf-8")
    print("wrote play/treble_bass_lesson.html")


if __name__ == "__main__":
    main()
