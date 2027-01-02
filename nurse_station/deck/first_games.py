#!/usr/bin/env python3
"""The two games that ship first in SonnetBrowser, in one static page: a tarot-card duel and the METADOGG solitaire sugoroku, with the player's own music.
Both games are open to everyone (no game is locked to a gender). Tarot is entertainment, the numbers are game points, nothing is stored or sent.
Music: a file the player picks on their own device plays through the browser's own player (a blob URL); nothing is bundled, uploaded or streamed.
The rules are computed twice (here and in the page) so that a test can compare them."""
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
tb = _load("tarot_back")

MAJOR = ["愚者", "魔術師", "女教皇", "女帝", "皇帝", "教皇", "恋人", "戦車", "力", "隠者", "運命の輪", "正義", "吊るされた男", "死神", "節制", "悪魔", "塔", "星", "月", "太陽", "審判", "世界"]
TRACK_LEN, COLLECT, ROLLS = 16, 8, 300
WIN_ROUNDS, HAND = 3, 5


def _lcg(seed):
    st = [seed & 0x7FFFFFFF]

    def nxt(n):
        st[0] = (st[0] * 1103515245 + 12345) & 0x7FFFFFFF
        return (st[0] >> 16) % n                                  # the HIGH bits
    return nxt


def _shuffle(items, r):
    a = list(items)
    for i in range(len(a) - 1, 0, -1):
        j = r(i + 1)
        a[i], a[j] = a[j], a[i]
    return a


def beats(a, b):
    """The Fool (0) beats the World (21); otherwise the higher number wins."""
    if a == 0 and b == 21:
        return True
    if a == 21 and b == 0:
        return False
    return a > b


def duel_deal(seed):
    order = _shuffle(range(22), _lcg(seed))
    return order[:HAND], order[HAND:2 * HAND]


def duel(seed, choose=lambda remaining: 0):
    """Play a whole duel; `choose` picks an index into the player's REMAINING hand. Returns (player wins, app wins, rounds played)."""
    p, c = duel_deal(seed)
    ps = cs = rounds = 0
    for k in range(HAND):
        if ps == WIN_ROUNDS or cs == WIN_ROUNDS:
            break
        mine = p.pop(choose(p))
        if beats(mine, c[k]):
            ps += 1
        else:
            cs += 1
        rounds += 1
    return ps, cs, rounds


def sugoroku_setup(seed):
    r = _lcg(seed)
    track = _shuffle([n for n in range(1, COLLECT + 1) for _ in range(2)], r)
    return track, [r(6) + 1 for _ in range(ROLLS)]


def sugoroku_replay(seed, turns):
    track, rolls = sugoroku_setup(seed)
    pos, nxt = 0, 1
    for k in range(turns):
        if nxt > COLLECT:
            break
        pos = (pos + rolls[k]) % TRACK_LEN
        if track[pos] == nxt:
            nxt += 1
    return pos, nxt


def build():
    return {"schema": "first-games/1", "date": "2027-01-03",
            "decision": "Two games ship first, open to everyone: the tarot-card duel and the METADOGG solitaire sugoroku; the player's own music plays alongside.",
            "games": {"tarot_duel": {"title": "タロット・デュエル", "cards": MAJOR, "hand": HAND, "wins_needed": WIN_ROUNDS, "rule": "each round both sides play one card; the higher number wins the round, except the Fool beats the World; first to 3 round wins",
                                     "backs": ["mono", "light-mono"], "note": "entertainment, not advice; the back is 180-degree symmetric"},
                      "metadogg_sugoroku": {"title": "METADOGG ソリティア双六", "track": TRACK_LEN, "collect": COLLECT, "rule": "roll a die, move round the track, and collect the numbers 1 to 8 in order when you land on the next one; undo any time; no turn limit"}},
            "music": {"source": "a file the player chooses on their own device", "bundled": False, "uploaded": False, "autoplay": False, "stored": False},
            "images": {"from_folders": "none used yet: the owner's folders were listed by name and size only; pictures are added one by one after the owner names them and each is checked first", "slots": ["duel_table_background", "sugoroku_board_background"]},
            "seed_default": 20270103}


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#ece6dc;color:#1c1917;font:16px/1.6 "Hiragino Sans","Yu Gothic",sans-serif}
main{max-width:640px;margin:0 auto;padding:12px}
.panel{background:#f3eee6;border-radius:14px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0 0 6px}h2{font-size:17px;margin:0 0 6px}
.small{font-size:13px;color:#57534e}
button{font:inherit;padding:8px 12px;margin:3px;border:1px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:8px;cursor:pointer}
button.on{background:#1c1917;color:#f3eee6}
button:focus-visible{outline:3px solid #b9736c;outline-offset:2px}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-start}
.card{width:96px;padding:0;border:none;background:none}
.face{width:96px;height:165px;border:3px solid #1c1917;border-radius:8px;background:#fffaf1;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;font-size:15px}
.face .no{font-size:13px;color:#57534e}
.face.won{background:#dfeedd}.face.lost{background:#efdfdd}
.cb{width:96px;height:auto;display:block;border-radius:6px}
.track{display:grid;grid-template-columns:repeat(8,1fr);gap:4px}
.sq{border:2px solid #1c1917;border-radius:8px;background:#fffaf1;text-align:center;padding:2px 0;min-height:52px;font-size:18px}
.sq.done{background:#e2ded6;color:#78716c}.sq.here{background:#fde7b0}
.dog{display:block;margin:0 auto;width:26px;height:22px}
.msg{min-height:1.6em}
input[type=file]{max-width:100%}audio{width:100%;margin-top:6px}
""".strip() + "\n" + dh.CSS

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var NS="http://www.w3.org/2000/svg";
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function sv(t,a){var e=document.createElementNS(NS,t);if(a)for(var k in a)e.setAttribute(k,a[k]);return e}
function rng(seed){var st=seed&0x7fffffff;return function(n){st=(Math.imul(st,1103515245)+12345)&0x7fffffff;return (st>>>16)%n}}
function shuffle(a,r){a=a.slice();for(var i=a.length-1;i>0;i--){var j=r(i+1);var t=a[i];a[i]=a[j];a[j]=t}return a}
function beats(a,b){if(a===0&&b===21)return true;if(a===21&&b===0)return false;return a>b}
DOORHANGER
var page="menu",resting=false,seed=D.seed_default,musicUrl=null,musicName="";
var duel=null,sg=null;
var root=document.getElementById("app");
function btn(label,fn,on){var b=el("button",{type:"button"},label);if(on)b.className="on";b.addEventListener("click",fn);return b}
function newDuel(){var o=shuffle(Array.apply(null,{length:22}).map(function(_,i){return i}),rng(seed));duel={p:o.slice(0,5),c:o.slice(5,10),k:0,ps:0,cs:0,last:null,over:false}}
function play(i){if(duel.over)return;var mine=duel.p.splice(i,1)[0],theirs=duel.c[duel.k];var w=beats(mine,theirs);if(w)duel.ps++;else duel.cs++;duel.k++;duel.last={m:mine,t:theirs,w:w};if(duel.ps===3||duel.cs===3)duel.over=true;render()}
function face(n,cls){var f=el("div",{"class":"face "+(cls||"")});f.appendChild(el("div",{"class":"no"},String(n)));f.appendChild(el("div",null,D.games.tarot_duel.cards[n]));return f}
function backSvg(){var s=sv("svg",{"viewBox":"0 0 "+D.card.w+" "+D.card.h,"class":"cb","aria-hidden":"true"});var u=sv("use",{href:"#back-mono"});s.appendChild(u);return s}
function newSg(){var r=rng(seed);var t=[];for(var n=1;n<=D.games.metadogg_sugoroku.collect;n++){t.push(n);t.push(n)}t=shuffle(t,r);var rolls=[];for(var k=0;k<D.rolls;k++)rolls.push(r(6)+1);sg={track:t,rolls:rolls,turns:0}}
function replay(){var pos=0,nx=1;for(var k=0;k<sg.turns;k++){if(nx>D.games.metadogg_sugoroku.collect)break;pos=(pos+sg.rolls[k])%D.games.metadogg_sugoroku.track;if(sg.track[pos]===nx)nx++}return {pos:pos,nx:nx}}
function dog(){var s=sv("svg",{"viewBox":"0 0 26 22","class":"dog","role":"img","aria-label":"いぬの こま"});s.appendChild(sv("ellipse",{cx:5,cy:8,rx:4,ry:7,fill:"#6b4f3a"}));s.appendChild(sv("ellipse",{cx:21,cy:8,rx:4,ry:7,fill:"#6b4f3a"}));s.appendChild(sv("circle",{cx:13,cy:12,r:8,fill:"#d9b48a",stroke:"#1c1917","stroke-width":1.5}));s.appendChild(sv("circle",{cx:10,cy:11,r:1.2,fill:"#1c1917"}));s.appendChild(sv("circle",{cx:16,cy:11,r:1.2,fill:"#1c1917"}));s.appendChild(sv("ellipse",{cx:13,cy:15,rx:2,ry:1.4,fill:"#1c1917"}));return s}
function music(){var p=el("div",{"class":"panel"});p.appendChild(el("h2",null,"すきな 音楽"));p.appendChild(el("p",{"class":"small"},"自分で もっている 曲を えらんでね。この たんまつの なかだけで ながれます。おくらないし、ほぞんしません。"));
  var inp=el("input",{type:"file",accept:"audio/*","aria-label":"音楽の ファイルを えらぶ"});inp.addEventListener("change",function(){var f=inp.files&&inp.files[0];if(!f)return;if(musicUrl)URL.revokeObjectURL(musicUrl);musicUrl=URL.createObjectURL(f);musicName=f.name;render()});p.appendChild(inp);
  if(musicUrl){p.appendChild(el("p",{"class":"small"},"えらんだ 曲: "+musicName));var a=el("audio",{controls:"controls",src:musicUrl,"aria-label":"えらんだ 曲"});p.appendChild(a)}else p.appendChild(el("p",{"class":"small"},"まだ えらんでいません(えらばなくても あそべます)。"));return p}
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(resting){var r=el("div",{"class":"panel rest"},"やすんでいるよ。もどりたくなったら もどってね。");r.insertBefore(doorHanger(),r.firstChild);r.appendChild(el("br"));r.appendChild(btn("戻る",function(){resting=false;render()}));root.appendChild(r);return}
  var top=el("div",{"class":"panel"});top.appendChild(btn("はじめの 画面",function(){page="menu";render()},page==="menu"));top.appendChild(btn("タロット・デュエル",function(){page="duel";newDuel();render()},page==="duel"));top.appendChild(btn("METADOGG ソリティア双六",function(){page="sg";newSg();render()},page==="sg"));top.appendChild(btn("休む",function(){resting=true;render()}));root.appendChild(top);
  root.appendChild(music());
  if(page==="menu"){var m=el("div",{"class":"panel"});m.appendChild(el("h2",null,"どちらも だれでも あそべます"));m.appendChild(el("p",null,"タロット・デュエルは、カードを 1 まい ずつ だして 3 回 かてば かち。METADOGG ソリティア双六は、さいころで すすんで 1 から 8 まで じゅんばんに あつめます。"));m.appendChild(el("p",{"class":"small"},"ゲームの なかの あそびです。数字は ゲームの ポイントで、お金では ありません。タロットは 娯楽で、助言では ありません。"));root.appendChild(m);return}
  if(page==="duel"){var d=el("div",{"class":"panel"});d.appendChild(el("h2",null,"タロット・デュエル"));d.appendChild(el("p",{"class":"small"},"配り "+seed+"。高い数が かち。ただし「愚者」は「世界」に かつ。"));
    var sc=el("p",null,"あなた "+duel.ps+" — あいて "+duel.cs);d.appendChild(sc);
    var msg=el("p",{"class":"msg"},duel.over?(duel.ps>duel.cs?"あなたの かち。おつかれさま。":"こんかいは あいての かち。また あそぼうね。"):(duel.last?"つぎの カードを えらんでね。":"カードを 1 まい えらんでね。"));d.appendChild(msg);
    if(duel.last){var lr=el("div",{"class":"row"});lr.appendChild(face(duel.last.m,duel.last.w?"won":"lost"));lr.appendChild(face(duel.last.t,duel.last.w?"lost":"won"));d.appendChild(el("p",{"class":"small"},"さっき: 左が あなた、右が あいて"));d.appendChild(lr)}
    d.appendChild(el("p",{"class":"small"},"あいての のこり "+(5-duel.k)+" まい"));var cr=el("div",{"class":"row"});for(var i=duel.k;i<5;i++)cr.appendChild(backSvg());d.appendChild(cr);
    if(!duel.over){d.appendChild(el("p",{"class":"small"},"あなたの て"));var hr=el("div",{"class":"row"});duel.p.forEach(function(n,i){var b=el("button",{type:"button","class":"card","aria-label":D.games.tarot_duel.cards[n]+" "+n+" を だす"});b.appendChild(face(n));b.addEventListener("click",function(){play(i)});hr.appendChild(b)});d.appendChild(hr)}
    d.appendChild(btn("あたらしい 配り",function(){seed++;newDuel();render()}));root.appendChild(d);return}
  var g=el("div",{"class":"panel"});var st=replay(),done=st.nx>D.games.metadogg_sugoroku.collect;g.appendChild(el("h2",null,"METADOGG ソリティア双六"));
  g.appendChild(el("p",{"class":"small"},"さいころを ふって すすむ。つぎに ひろう 数字の ますに とまると あつまります(1 から 8 まで)。配り "+seed+"。"));
  g.appendChild(el("p",null,"手数 "+sg.turns+" / つぎに ひろう 数字: "+(done?"ぜんぶ あつめた":st.nx)));
  var tr=el("div",{"class":"track"});sg.track.forEach(function(n,i){var c=el("div",{"class":"sq"+(n<st.nx?" done":"")+(i===st.pos?" here":"")});if(i===st.pos)c.appendChild(dog());c.appendChild(el("div",null,String(n)));tr.appendChild(c)});g.appendChild(tr);
  g.appendChild(el("p",{"class":"msg"},done?"ぜんぶ あつまったよ。おつかれさま。":(sg.turns?"さいころの 目: "+sg.rolls[sg.turns-1]:"さいころを ふってみよう。")));
  if(!done)g.appendChild(btn("さいころを ふる",function(){sg.turns++;render()}));
  g.appendChild(btn("ひとつ もどす",function(){if(sg.turns>0){sg.turns--;render()}}));g.appendChild(btn("あたらしい 配り",function(){seed++;newSg();render()}));root.appendChild(g)}
render();
})();
""".replace("DOORHANGER", dh.JS_FN.strip()).strip()


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    data.update({"card": {"w": tb.W, "h": tb.H}, "rolls": ROLLS, "seed_default": 20270103})
    ds = tb.designs()
    syms = dh.SYMBOL + tb.symbol_defs() + '<symbol id="back-mono" viewBox="0 0 %d %d">%s</symbol>' % (tb.W, tb.H, tb.svg_inner(ds["mono"]))
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; media-src blob:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>SonnetBrowser はじめの ゲーム</title><style>%s</style></head>"
            "<body><svg width=\"0\" height=\"0\" aria-hidden=\"true\" focusable=\"false\"><defs>%s</defs></svg>"
            "<main><div class=\"panel\"><h1>はじめの ゲーム</h1><p class=\"small\">ゲームの なかの あそびです(18 さい いじょう)。医療・法律・お金の助言ではありません。</p></div><div id=\"app\"></div></main>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, syms, blob, JS)


def main():
    data = build()
    (ROOT / "play/first_games.json").write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "play/first_games.html").write_text(html(), encoding="utf-8")
    print("wrote play/first_games.json and play/first_games.html")


if __name__ == "__main__":
    sys.exit(main())
