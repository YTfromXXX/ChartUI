#!/usr/bin/env python3
"""The page and the spec for the 'pedestal card' game (reference: deck/pedestal_game.py). Builds play/pedestal_game.html (one file, strict CSP, no network, no storage, no timers, no text box; selects and buttons only) and play/pedestal_game.json.
The page's JS must reproduce the reference exactly (checked by the tests with node, over many seeds and level mixes).

  python deck/pedestal_page.py"""
import base64
import hashlib
import importlib.util
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
_sp = importlib.util.spec_from_file_location("pedestal_game", HERE / "deck/pedestal_game.py")
g = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(g)
CSS = """
*{box-sizing:border-box}body{margin:0;background:#00195E;color:#00195E;font-family:system-ui,-apple-system,"Hiragino Sans","Yu Gothic",sans-serif;line-height:1.6}
main{max-width:520px;margin:0 auto;background:#DCEBFF}
.bar{background:#00195E;color:#fff;padding:14px 16px}.top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
.brand{font-size:22px;font-weight:800}.slot{font-size:15px}
.body{padding:14px 16px 28px}h2{font-size:19px;margin:0 0 6px}p,li,label{font-size:15px}
.demo{display:inline-block;font-size:12px;font-weight:700;border:1px solid #00195E;border-radius:4px;padding:0 6px;background:#fff}
.chars{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:10px 0}
.chars div,.panel{background:#fff;border-radius:10px;padding:8px 12px}.panel{margin:10px 0}
select{font-size:16px;padding:6px 8px;border:2px solid #00195E;border-radius:8px;background:#fff;color:#00195E;max-width:100%}
button{font-size:15px;color:#fff;background:#00195E;border:2px solid #00195E;border-radius:999px;padding:9px 18px;margin:8px 8px 0 0;cursor:pointer}
button.ghost{background:#fff;color:#00195E}
button:focus-visible,select:focus-visible{outline:3px solid #F58242;outline-offset:2px}
#stage svg{width:100%;height:auto;display:block;background:#fff;border-radius:10px}
#log{max-height:260px;overflow:auto;margin:6px 0;padding-left:22px;font-size:14px}
#log li.win{font-weight:700}
.rest{font-size:14px}
"""
JS_TEMPLATE = """(function(){
/*sim-begin*/
var LV=@@LEVELS@@,MAXT=@@MAXT@@;
function mulberry32(a){a=a>>>0;return function(){a=(a+0x6D2B79F5)>>>0;var t=Math.imul(a^(a>>>15),1|a);t=((t+Math.imul(t^(t>>>7),61|t))>>>0)^t;return(((t^(t>>>14))>>>0)/4294967296);};}
function seat(p){return (Math.imul(p[0]*256+p[1]*16+p[2]+1,2654435761)>>>0)%52;}
function run(seed,lv){var rng=mulberry32(seed),ids=[],ped=[],i,k,j,t;for(i=0;i<16;i++)ids.push(i);
for(k=0;k<3;k++){j=k+Math.floor(rng()*(16-k));var x=ids[k];ids[k]=ids[j];ids[j]=x;ped.push(ids[k]);}
var target=seat(ped),votes=[],perm=[0,1,2];for(i=0;i<4;i++){var v=[];for(k=0;k<3;k++){var a=[];for(j=0;j<16;j++)a.push(0);v.push(a);}votes.push(v);}
for(k=0;k<3;k++){j=k+Math.floor(rng()*(3-k));var y=perm[k];perm[k]=perm[j];perm[j]=y;}
for(i=0;i<4;i++)for(k=0;k<LV[lv[i]].known;k++){var ps=perm[(i+k)%3];votes[i][ps][ped[ps]]=3;}
var inbox=[],out=[false,false,false,false],ev=[];
function belief(i,p){var best=0,card=-1;for(var c=0;c<16;c++)if(votes[i][p][c]>best){best=votes[i][p][c];card=c;}return [card,best];}
for(t=1;t<=MAXT;t++){for(i=0;i<4;i++){if(out[i])continue;
 for(var mi=0;mi<inbox.length;){var m=inbox[mi];if(m[1]===i&&m[0]<=t){votes[i][m[2]][m[3]]++;inbox.splice(mi,1);}else mi++;}
 var bs=[belief(i,0),belief(i,1),belief(i,2)],need=LV[lv[i]].votes,ok=true;for(k=0;k<3;k++)if(bs[k][0]<0||bs[k][1]<need)ok=false;
 if(ok&&!(bs[0][0]===bs[1][0]||bs[0][0]===bs[2][0]||bs[1][0]===bs[2][0])){var gs=seat([bs[0][0],bs[1][0],bs[2][0]]);out[i]=true;ev.push(['guess',t,i,gs,gs===target]);if(gs===target)return {pedestal:ped,target:target,events:ev,winner:i,ticks:t};continue;}
 var known=[];for(k=0;k<3;k++)if(bs[k][0]>=0)known.push(k);
 if(known.length){var p=known[Math.floor(rng()*known.length)],card=bs[p][0],others=[];for(k=0;k<4;k++)if(k!==i)others.push(k);var to=others[Math.floor(rng()*3)],wrong=false;
  if(rng()*100<LV[lv[i]].err){var c2=Math.floor(rng()*15);card=c2>=card?c2+1:c2;wrong=true;}
  var L2=Math.max(lv[i],lv[to]),lost=rng()*100<LV[L2].loss,lat=1+Math.floor(rng()*LV[L2].lat);ev.push(['send',t,i,to,p,card,lat,lost,wrong]);if(!lost)inbox.push([t+lat,to,p,card]);}}}
return {pedestal:ped,target:target,events:ev,winner:-1,ticks:MAXT};}
/*sim-end*/
var NAMES=@@CHARS@@,LNAME=@@LNAMES@@,SUITS=@@SUITS@@,RANKS=@@RANKS@@,NS='http://www.w3.org/2000/svg',$=function(i){return document.getElementById(i);};
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function pad(i){return (i<10?'0':'')+i;}
function cname(i){return SUITS[Math.floor(i/13)]+RANKS[i%13];}
var res=null,shown=0,stage=$('stage'),log=$('log'),sum=$('sum');
function levels(){return [1,2,3,4].map(function(i){return +$('lv'+(i-1)).value;});}
function cardBack(g,x,y,w,h,label){el('rect',{x:x,y:y,width:w,height:h,rx:'6',fill:'#DCEBFF',stroke:'#00195E','stroke-width':'2'},g);el('path',{d:'M'+(x+w*0.22)+' '+(y+h*0.8)+' V'+(y+h*0.46)+' a'+(w*0.28)+' '+(w*0.28)+' 0 0 1 '+(w*0.56)+' 0 V'+(y+h*0.8)+' Z',fill:'#7BBDFF',stroke:'#00195E','stroke-width':'1.5'},g);
 if(label!==null){var t=el('text',{x:x+w/2,y:y+h-4,'text-anchor':'middle','font-size':'13',fill:'#00195E'},g);t.textContent=label;}}
function draw(done){while(stage.firstChild)stage.removeChild(stage.firstChild);var s=el('svg',{viewBox:'0 0 300 220',role:'img','aria-label':done?'台座の3枚と、座っているトランプ':'台座の3枚と、座っているトランプ(まだ伏せてあります)'},stage);
 var t0=el('title',{},s);t0.textContent='pedestal and the seated playing card';
 for(var k=0;k<3;k++)cardBack(s,40+k*76,130,64,84,done?pad(res.pedestal[k]):'台座'+(k+1));
 el('rect',{x:'30',y:'120',width:'240',height:'8',rx:'3',fill:'#00195E'},s);
 var cx=110,cy=8,cw=80,ch=110;
 if(!done){cardBack(s,cx,cy,cw,ch,'?');return;}
 var red=Math.floor(res.target/13)%2===1,col=red?'#C0392B':'#00195E';
 el('rect',{x:cx,y:cy,width:cw,height:ch,rx:'8',fill:'#FFFFFF',stroke:'#00195E','stroke-width':'2'},s);
 var a=el('text',{x:cx+8,y:cy+22,'font-size':'20',fill:col,'font-weight':'bold'},s);a.textContent=RANKS[res.target%13];
 var b=el('text',{x:cx+cw/2,y:cy+ch/2+18,'text-anchor':'middle','font-size':'52',fill:col},s);b.textContent=SUITS[Math.floor(res.target/13)];}
function line(e){var t=e[1],li=document.createElement('li');
 if(e[0]==='send'){li.textContent='t'+t+' '+NAMES[e[2]]+' → '+NAMES[e[3]]+': 台座の'+(e[4]+1)+'番目は カード'+pad(e[5])+(e[7]?'(途中で消えました)':'(届くのは t'+(t+e[6])+')');}
 else{li.textContent='t'+t+' '+NAMES[e[2]]+'が「'+cname(e[3])+'」と答えました: '+(e[4]?'あたり!':'はずれ');if(e[4])li.className='win';}
 return li;}
function render(){while(log.firstChild)log.removeChild(log.firstChild);var n=0;
 res.events.forEach(function(e){if(e[1]<=shown){log.appendChild(line(e));n++;}});
 $('tick').textContent='t'+shown+' / '+res.ticks;var done=shown>=res.ticks;draw(done);
 while(sum.firstChild)sum.removeChild(sum.firstChild);
 if(done){var sends=0,lost=0,wrong=0;res.events.forEach(function(e){if(e[0]==='send'){sends++;if(e[7])lost++;if(e[8])wrong++;}});
  var p=document.createElement('p');p.textContent=(res.winner>=0?NAMES[res.winner]+'が、台座の「'+cname(res.target)+'」を当てました。':'誰も当てられませんでした(引き分け)。答えは「'+cname(res.target)+'」でした。')+' 送ったメッセージ '+sends+'、消えたもの '+lost+'、まちがいのもの '+wrong+'。';sum.appendChild(p);}
 $('step').disabled=done;$('all').disabled=done;}
function start(){res=run(+$('seed').value,levels());shown=0;render();}
$('step').addEventListener('click',function(){if(shown<res.ticks){shown++;render();}});
$('all').addEventListener('click',function(){shown=res.ticks;render();});
$('again').addEventListener('click',start);
['seed','lv0','lv1','lv2','lv3'].forEach(function(id){$(id).addEventListener('change',start);});
start();})();"""


def js():
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return (JS_TEMPLATE.replace("@@LEVELS@@", j({str(k): v for k, v in g.LEVELS.items()})).replace("@@MAXT@@", str(g.MAX_TICKS)).replace("@@CHARS@@", j(g.CHARS)).replace("@@LNAMES@@", j({str(k): v for k, v in g.NAMES.items()}))
            .replace("@@SUITS@@", j(g.SUITS)).replace("@@RANKS@@", j(g.RANKS)))


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def build_html():
    script = js()
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(script))
    opts = lambda cur: "".join('<option value="%d"%s>%d %s</option>' % (k, " selected" if k == cur else "", k, v) for k, v in g.NAMES.items())
    chars = "".join('<div><label for="lv%d">%s</label><br><select id="lv%d">%s</select></div>' % (i, c, i, opts([2, 1, 3, 2][i])) for i, c in enumerate(g.CHARS))
    seeds = "".join('<option value="%d">%d</option>' % (i, i) for i in range(20))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>台座の一枚(デモ)</title>\n<style>%s</style></head>\n<body><main>'
            '<header class="bar"><div class="top"><span class="brand">Sonnet Browser</span><span class="slot">(ゲーム):(台座の一枚)</span></div></header>'
            '<div class="body"><h2>台座の一枚</h2><p><span class="demo">模擬</span> タロット風の3枚の台座に、トランプが1枚座っています。4人のキャラクターが、模擬のメッセージ(遅れ、消える、まちがい)を送り合って、当てます。ネットには出ません。賭けも、お金も、ありません。</p>'
            '<div class="panel"><strong>キャラクターごとの難易度</strong><div class="chars">%s</div><label for="seed">場面の番号</label> <select id="seed">%s</select></div>'
            '<div id="stage"></div><p>いま: <strong id="tick"></strong></p><button id="step" type="button">ひと手すすめる</button><button id="all" type="button">最後まで</button><button id="again" type="button" class="ghost">はじめから</button>'
            '<div class="panel"><strong>やりとり</strong><ol id="log" aria-live="polite"></ol></div><div id="sum" class="panel"></div>'
            '<p class="rest">難易度が高いほど、最初に知っている台座が少なく、まちがいと消えるメッセージが増え、遅れます。休んでもかまいません。</p></div></main>\n<script>%s</script></body></html>\n') % (csp, CSS, chars, seeds, script)


def build_spec():
    uniform = {str(L): g.stats([L] * 4) for L in (1, 2, 3, 4)}
    mixes = {"2,1,3,2 (the page's default)": g.stats([2, 1, 3, 2]), "1,2,3,4": g.stats([1, 2, 3, 4]), "4,4,1,4": g.stats([4, 4, 1, 4])}
    return {"format": "pedestal-game/1", "isProvisional": True,
            "note": "A FICTIONAL, provisional game design, simulated only: one playing card sits on a pedestal of three of the sixteen 12-qubit (tarot-style) cards, and four CPUP characters exchange SIMULATED online messages to find it. There is no real network, no money, no stake and no gambling; the points of the game are not money. It is a design and a simulation, not a tested release. No pressure.",
            "rules": {"pedestal": "three distinct cards of the sixteen, in order", "seated_card": "an integer hash of the ordered triple gives one of 52 playing cards (suit = index // 13 in spade, heart, diamond, club; rank = index % 13)", "start": "the four characters together always know all three positions; how many each knows depends on its level",
                      "turn": ["receive the messages that have arrived", "if it holds a belief for all three positions (each with enough votes, and distinct), it answers once, and a wrong answer puts it out", "otherwise it sends one message to another character: a position and the card it believes there"], "message": "may be wrong (by the sender's level), dropped and delayed (by the worse level of the pair)",
                      "belief": "the card with the most votes for a position (ties to the lowest card); knowledge given at the start counts as 3 votes, a received message as 1", "end": "the first correct answer wins; if none by the last tick it is a draw", "max_ticks": g.MAX_TICKS},
            "levels": {str(k): dict(v, name=g.NAMES[k]) for k, v in g.LEVELS.items()}, "characters": g.CHARS, "difficulty_per_character": True, "random": "mulberry32, the same in Python and the page",
            "uniform_level_stats_200_games": uniform, "mixed_level_stats_200_games": mixes,
            "samples": [{"seed": s, "levels": [2, 1, 3, 2], "target": g.card_name(r["target"]), "pedestal": r["pedestal"], "winner": r["winner"], "ticks": r["ticks"], "events": len(r["events"])} for s in (0, 1, 2) for r in [g.run(s, [2, 1, 3, 2])]],
            "statuses": {"simulated_only": True, "real_network": False, "money": False, "gambling": False, "tested_with_players": False}, "preview": "play/pedestal_game.html"}


def check(s, html):
    if s.get("format") != "pedestal-game/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional pedestal-game/1")
    for needle in ("FICTIONAL", "SIMULATED", "no real network", "no stake", "no gambling", "not money", "not a tested release", "No pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s["statuses"] != {"simulated_only": True, "real_network": False, "money": False, "gambling": False, "tested_with_players": False}:
        raise ValueError("statuses")
    if s["uniform_level_stats_200_games"] != {str(L): g.stats([L] * 4) for L in (1, 2, 3, 4)}:
        raise ValueError("the level statistics must be recomputed")
    u = [s["uniform_level_stats_200_games"][str(L)] for L in (1, 2, 3, 4)]
    if not all(a["mean_ticks"] < b["mean_ticks"] for a, b in zip(u, u[1:])) or not all(a["win_rate"] >= b["win_rate"] for a, b in zip(u, u[1:])):
        raise ValueError("a higher level must take longer and must not win more often")
    if not s["difficulty_per_character"] or len(s["characters"]) != 4:
        raise ValueError("difficulty is set per character")
    blob = json.dumps({k: v for k, v in s.items() if k != "note"}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "残りわずか", "催促", "お会計", "IBM", "賭け金", "課金", "ガチャ", "https://"):
        if w in blob or w in html:
            raise ValueError("banned wording: " + w)
    if re.search(r"[\w.+-]+@[\w-]+\.", blob + html):
        raise ValueError("an address-like text")
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    jsx = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "script-src '%s'" % _h(jsx) not in csp or not csp.startswith("default-src 'none'"):
        raise ValueError("style and script are pinned by hash")
    if "<input" in html or "<textarea" in html or "<form" in html or 'style="' in html or "<img" in html or "<image" in html or "href=" in html:
        raise ValueError("no input, form, style attribute, picture or link")
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "new Function", "sendBeacon", "indexedDB", "setInterval", "setTimeout", "https://"):
        if bad in html:
            raise ValueError("forbidden: " + bad)
    if "ネットには出ません" not in html or "賭けも、お金も、ありません" not in html or "休んでもかまいません" not in html or len(re.findall(r'<select id="lv[0-3]"', html)) != 4:
        raise ValueError("simulation, no money, rest lines and four difficulty selects")
    return True


if __name__ == "__main__":
    spec, html = build_spec(), build_html()
    check(spec, html)
    (HERE / "play/pedestal_game.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "play/pedestal_game.html").write_text(html, encoding="utf-8")
    print("wrote play/pedestal_game.json and .html")
