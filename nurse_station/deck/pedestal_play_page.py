#!/usr/bin/env python3
"""The playable page for the 'pedestal card' game with the player as the fifth participant, and its spec. Builds play/pedestal_play.html (one file, strict CSP, no network, no storage, no timers, no text box) and play/pedestal_play.json. The page's JS (between /*sess-begin*/ and /*sess-end*/) must reproduce deck/pedestal_session.py exactly, which the tests check with node over many seeds, level mixes and random action scripts.

  python deck/pedestal_play_page.py"""
import base64
import hashlib
import importlib.util
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
_sp = importlib.util.spec_from_file_location("pedestal_session", HERE / "deck/pedestal_session.py")
ss = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(ss)
g = ss.g
CSS = """
*{box-sizing:border-box}body{margin:0;background:#00195E;color:#00195E;font-family:system-ui,-apple-system,"Hiragino Sans","Yu Gothic",sans-serif;line-height:1.6}
main{max-width:520px;margin:0 auto;background:#DCEBFF}
.bar{background:#00195E;color:#fff;padding:14px 16px}.top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
.brand{font-size:22px;font-weight:800}.slot{font-size:15px}
.body{padding:14px 16px 28px}h2{font-size:19px;margin:0 0 6px}h3{font-size:16px;margin:0 0 4px}p,li,label{font-size:15px}
.demo{display:inline-block;font-size:12px;font-weight:700;border:1px solid #00195E;border-radius:4px;padding:0 6px;background:#fff}
.chars{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:10px 0}
.chars div,.panel{background:#fff;border-radius:10px;padding:8px 12px}.panel{margin:10px 0}
select{font-size:16px;padding:6px 8px;border:2px solid #00195E;border-radius:8px;background:#fff;color:#00195E;max-width:100%}
button{font-size:15px;color:#fff;background:#00195E;border:2px solid #00195E;border-radius:999px;padding:9px 18px;margin:8px 8px 0 0;cursor:pointer}
button.ghost{background:#fff;color:#00195E}button:disabled{opacity:.45;cursor:default}
button:focus-visible,select:focus-visible{outline:3px solid #F58242;outline-offset:2px}
#stage svg{width:100%;height:auto;display:block;background:#fff;border-radius:10px}
#log,#got{max-height:220px;overflow:auto;margin:6px 0;padding-left:22px;font-size:14px}
li.win{font-weight:700}.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.rest{font-size:14px}
"""
JS_TEMPLATE = """(function(){
/*sess-begin*/
var LV=@@LEVELS@@,MAXT=@@MAXT@@,HUMAN=4;
function mulberry32(a){a=a>>>0;return function(){a=(a+0x6D2B79F5)>>>0;var t=Math.imul(a^(a>>>15),1|a);t=((t+Math.imul(t^(t>>>7),61|t))>>>0)^t;return(((t^(t>>>14))>>>0)/4294967296);};}
function seat(p){return (Math.imul(p[0]*256+p[1]*16+p[2]+1,2654435761)>>>0)%52;}
function newState(seed,lv){var rng=mulberry32(seed),ids=[],ped=[],i,k,j;for(i=0;i<16;i++)ids.push(i);
for(k=0;k<3;k++){j=k+Math.floor(rng()*(16-k));var x=ids[k];ids[k]=ids[j];ids[j]=x;ped.push(ids[k]);}
var votes=[],perm=[0,1,2];for(i=0;i<5;i++){var v=[];for(k=0;k<3;k++){var a=[];for(j=0;j<16;j++)a.push(0);v.push(a);}votes.push(v);}
for(k=0;k<3;k++){j=k+Math.floor(rng()*(3-k));var y=perm[k];perm[k]=perm[j];perm[j]=y;}
for(i=0;i<5;i++)for(k=0;k<LV[lv[i]].known;k++){var ps=perm[(i+k)%3];votes[i][ps][ped[ps]]=3;}
return {rng:rng,levels:lv.slice(),tick:0,ped:ped,target:seat(ped),votes:votes,inbox:[],out:[false,false,false,false,false],events:[],done:false,winner:-1};}
function belief(st,i,p){var best=0,card=-1;for(var c=0;c<16;c++)if(st.votes[i][p][c]>best){best=st.votes[i][p][c];card=c;}return [card,best];}
function cpuPhase(st){st.tick++;var t=st.tick,rng=st.rng,lv=st.levels,i,k,mi,m;
for(i=0;i<4;i++){if(st.out[i])continue;
 for(mi=0;mi<st.inbox.length;){m=st.inbox[mi];if(m[1]===i&&m[0]<=t){st.votes[i][m[2]][m[3]]++;st.inbox.splice(mi,1);}else mi++;}
 var bs=[belief(st,i,0),belief(st,i,1),belief(st,i,2)],need=LV[lv[i]].votes,ok=true;for(k=0;k<3;k++)if(bs[k][0]<0||bs[k][1]<need)ok=false;
 if(ok&&!(bs[0][0]===bs[1][0]||bs[0][0]===bs[2][0]||bs[1][0]===bs[2][0])){var gs=seat([bs[0][0],bs[1][0],bs[2][0]]);st.out[i]=true;st.events.push(['guess',t,i,gs,gs===st.target]);if(gs===st.target){st.done=true;st.winner=i;return;}continue;}
 var known=[];for(k=0;k<3;k++)if(bs[k][0]>=0)known.push(k);
 if(known.length){var p=known[Math.floor(rng()*known.length)],card=bs[p][0],others=[];for(k=0;k<5;k++)if(k!==i)others.push(k);var to=others[Math.floor(rng()*4)],wrong=false;
  if(rng()*100<LV[lv[i]].err){var c2=Math.floor(rng()*15);card=c2>=card?c2+1:c2;wrong=true;}
  var L2=Math.max(lv[i],lv[to]),lost=rng()*100<LV[L2].loss,lat=1+Math.floor(rng()*LV[L2].lat);st.events.push(['send',t,i,to,p,card,lat,lost,wrong]);if(!lost)st.inbox.push([t+lat,to,p,card]);}}
for(mi=0;mi<st.inbox.length;){m=st.inbox[mi];if(m[1]===HUMAN&&m[0]<=t){st.votes[HUMAN][m[2]][m[3]]++;st.inbox.splice(mi,1);}else mi++;}}
function humanAct(st,a){var t=st.tick,rng=st.rng,lv=st.levels,kind=a[0];
 if(kind==='send'){var to=a[1],p=a[2],card=a[3];if(!(to>=0&&to<4&&p>=0&&p<3&&card>=0&&card<16))throw new Error('bad send');var L2=Math.max(lv[HUMAN],lv[to]),lost=rng()*100<LV[L2].loss,lat=1+Math.floor(rng()*LV[L2].lat);st.events.push(['send',t,HUMAN,to,p,card,lat,lost,false]);if(!lost)st.inbox.push([t+lat,to,p,card]);}
 else if(kind==='answer'){var tri=[a[1],a[2],a[3]];if(st.out[HUMAN]||tri[0]===tri[1]||tri[0]===tri[2]||tri[1]===tri[2]||tri.some(function(c){return !(c>=0&&c<16);}))throw new Error('bad answer');var gs=seat(tri);st.out[HUMAN]=true;st.events.push(['guess',t,HUMAN,gs,gs===st.target]);if(gs===st.target){st.done=true;st.winner=HUMAN;return;}}
 else if(kind!=='wait')throw new Error('bad action');
 if(t>=MAXT)st.done=true;}
function play(seed,lv,script){var st=newState(seed,lv);cpuPhase(st);var i=0;while(!st.done){var a=i<script.length?script[i]:['wait'];i++;humanAct(st,a);if(st.done)break;cpuPhase(st);}
 return {pedestal:st.ped,target:st.target,events:st.events,winner:st.winner,ticks:st.tick,human_votes:st.votes[HUMAN]};}
/*sess-end*/
var NAMES=@@NAMES@@,SUITS=@@SUITS@@,RANKS=@@RANKS@@,NS='http://www.w3.org/2000/svg',$=function(i){return document.getElementById(i);};
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function pad(i){return (i<10?'0':'')+i;}
function cname(i){return SUITS[Math.floor(i/13)]+RANKS[i%13];}
var st=null,gaveUp=false,stage=$('stage'),log=$('log'),got=$('got'),sum=$('sum');
function levels(){return [0,1,2,3,4].map(function(i){return +$('lv'+i).value;});}
function cardBack(g,x,y,w,h,label){el('rect',{x:x,y:y,width:w,height:h,rx:'6',fill:'#DCEBFF',stroke:'#00195E','stroke-width':'2'},g);el('path',{d:'M'+(x+w*0.22)+' '+(y+h*0.8)+' V'+(y+h*0.46)+' a'+(w*0.28)+' '+(w*0.28)+' 0 0 1 '+(w*0.56)+' 0 V'+(y+h*0.8)+' Z',fill:'#7BBDFF',stroke:'#00195E','stroke-width':'1.5'},g);
 if(label!==null){var t=el('text',{x:x+w/2,y:y+h-4,'text-anchor':'middle','font-size':'13',fill:'#00195E'},g);t.textContent=label;}}
function draw(done){while(stage.firstChild)stage.removeChild(stage.firstChild);var s=el('svg',{viewBox:'0 0 300 220',role:'img','aria-label':done?'台座の3枚と、座っているトランプ':'台座の3枚と、座っているトランプ(まだ伏せてあります)'},stage);
 var t0=el('title',{},s);t0.textContent='pedestal and the seated playing card';
 for(var k=0;k<3;k++)cardBack(s,40+k*76,130,64,84,done?pad(st.ped[k]):'台座'+(k+1));
 el('rect',{x:'30',y:'120',width:'240',height:'8',rx:'3',fill:'#00195E'},s);
 var cx=110,cy=8,cw=80,ch=110;
 if(!done){cardBack(s,cx,cy,cw,ch,'?');return;}
 var red=Math.floor(st.target/13)%2===1,col=red?'#C0392B':'#00195E';
 el('rect',{x:cx,y:cy,width:cw,height:ch,rx:'8',fill:'#FFFFFF',stroke:'#00195E','stroke-width':'2'},s);
 var a=el('text',{x:cx+8,y:cy+22,'font-size':'20',fill:col,'font-weight':'bold'},s);a.textContent=RANKS[st.target%13];
 var b=el('text',{x:cx+cw/2,y:cy+ch/2+18,'text-anchor':'middle','font-size':'52',fill:col},s);b.textContent=SUITS[Math.floor(st.target/13)];}
function clear(n){while(n.firstChild)n.removeChild(n.firstChild);}
function li(text,cls){var e=document.createElement('li');e.textContent=text;if(cls)e.className=cls;return e;}
function render(){var over=st.done||gaveUp;clear(log);clear(got);clear(sum);
 st.events.forEach(function(e){var t=e[1];
  if(e[0]==='guess'){log.appendChild(li('t'+t+' '+NAMES[e[2]]+'が「'+cname(e[3])+'」と答えました: '+(e[4]?'あたり!':'はずれ'),e[4]?'win':''));}
  else if(e[2]===HUMAN){log.appendChild(li('t'+t+' あなた → '+NAMES[e[3]]+': 台座の'+(e[4]+1)+'番目は カード'+pad(e[5])+' と送りました'));}
  else if(e[3]!==HUMAN){log.appendChild(li('t'+t+' '+NAMES[e[2]]+' → '+NAMES[e[3]]+': メッセージを送りました(内容は、あなたには見えません)'));}});
 st.events.forEach(function(e){if(e[0]==='send'&&e[3]===HUMAN&&!e[7]&&e[1]+e[6]<=st.tick)got.appendChild(li(NAMES[e[2]]+'から(t'+(e[1]+e[6])+'に届きました): 台座の'+(e[4]+1)+'番目は カード'+pad(e[5])));});
 $('tick').textContent='t'+st.tick+' / '+MAXT;
 var notes=[];for(var p=0;p<3;p++){var b=belief(st,HUMAN,p);notes.push('台座の'+(p+1)+'番目: '+(b[0]<0?'まだ分かりません':'カード'+pad(b[0])+'(票 '+b[1]+')'));}$('notes').textContent=notes.join(' / ');
 draw(over);
 if(over){var w=st.winner;var p2=document.createElement('p');p2.textContent=gaveUp&&!st.done?'ここまでにしました。答えは「'+cname(st.target)+'」でした。休んでください。':(w===HUMAN?'あなたが、台座の「'+cname(st.target)+'」を当てました!':(w>=0?NAMES[w]+'が、台座の「'+cname(st.target)+'」を当てました。':'誰も当てられませんでした(引き分け)。答えは「'+cname(st.target)+'」でした。'));sum.appendChild(p2);}
 ['wait','send','answer'].forEach(function(id){$(id).disabled=over||(id==='answer'&&st.out[HUMAN]);});$('giveup').disabled=over;preview();}
function preview(){var a=[0,1,2].map(function(i){return +$('a'+i).value;}),ok=a[0]!==a[1]&&a[0]!==a[2]&&a[1]!==a[2];$('preview').textContent=ok?'その並びだと「'+cname(seat(a))+'」が座ります。':'3枚とも、ちがうカードにしてください。';return ok;}
function next(){if(!st.done)cpuPhase(st);render();}
function start(){st=newState(+$('seed').value,levels());gaveUp=false;cpuPhase(st);render();}
$('wait').addEventListener('click',function(){humanAct(st,['wait']);next();});
$('send').addEventListener('click',function(){humanAct(st,['send',+$('to').value,+$('pos').value,+$('card').value]);next();});
$('answer').addEventListener('click',function(){if(!preview())return;humanAct(st,['answer',+$('a0').value,+$('a1').value,+$('a2').value]);next();});
$('giveup').addEventListener('click',function(){gaveUp=true;render();});
$('again').addEventListener('click',start);
['seed','lv0','lv1','lv2','lv3','lv4'].forEach(function(id){$(id).addEventListener('change',start);});
['a0','a1','a2'].forEach(function(id){$(id).addEventListener('change',preview);});
start();})();"""


def js():
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return (JS_TEMPLATE.replace("@@LEVELS@@", j({str(k): v for k, v in g.LEVELS.items()})).replace("@@MAXT@@", str(g.MAX_TICKS)).replace("@@NAMES@@", j(ss.NAMES5)).replace("@@SUITS@@", j(g.SUITS)).replace("@@RANKS@@", j(g.RANKS)))


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def build_html():
    script = js()
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(script))
    lvopts = lambda cur: "".join('<option value="%d"%s>%d %s</option>' % (k, " selected" if k == cur else "", k, v) for k, v in g.NAMES.items())
    cards = lambda sel: "".join('<option value="%d"%s>%02d</option>' % (i, " selected" if i == sel else "", i) for i in range(16))
    chars = "".join('<div><label for="lv%d">%s</label><br><select id="lv%d">%s</select></div>' % (i, c, i, lvopts(d)) for i, (c, d) in enumerate(zip(ss.NAMES5, [2, 1, 3, 2, 2])))
    seeds = "".join('<option value="%d">%d</option>' % (i, i) for i in range(20))
    names4 = "".join('<option value="%d">%s</option>' % (i, c) for i, c in enumerate(g.CHARS))
    poss = "".join('<option value="%d">%d番目</option>' % (i, i + 1) for i in range(3))
    ans = "".join('<label for="a%d">%d番目</label> <select id="a%d">%s</select> ' % (i, i + 1, i, cards(i)) for i in range(3))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>台座の一枚 — あなたも参加(デモ)</title>\n<style>%s</style></head>\n<body><main>'
            '<header class="bar"><div class="top"><span class="brand">Sonnet Browser</span><span class="slot">(ゲーム):(台座の一枚)</span></div></header>'
            '<div class="body"><h2>台座の一枚 — あなたも参加</h2><p><span class="demo">模擬</span> あなたは5人目です。タロット風の3枚の台座に、トランプが1枚座っています。台座の3枚を当てると、座っているトランプが分かります。ネットには出ません。賭けも、お金も、ありません。</p>'
            '<div class="panel"><strong>難易度</strong>(あなたの段階は、最初のヒントの数と、通信の質を変えます)<div class="chars">%s</div><label for="seed">場面の番号</label> <select id="seed">%s</select></div>'
            '<div id="stage"></div><p>いま: <strong id="tick"></strong></p>'
            '<div class="panel"><h3>あなたのノート</h3><p id="notes"></p><strong>あなたに届いたメッセージ</strong><ul id="got"></ul></div>'
            '<div class="panel"><h3>あなたの番</h3><div class="row"><button id="wait" type="button">なにもしない</button></div>'
            '<p>メッセージを送る(正直でも、そうでなくても、かまいません)</p><div class="row"><select id="to" aria-label="相手">%s</select><select id="pos" aria-label="台座の位置">%s</select><select id="card" aria-label="カード">%s</select><button id="send" type="button">送る</button></div>'
            '<p>台座の3枚を答える(1回だけ)</p><div class="row">%s</div><p id="preview"></p><button id="answer" type="button">答える</button></div>'
            '<button id="giveup" type="button" class="ghost">ここまでにする(休む)</button><button id="again" type="button" class="ghost">はじめから</button>'
            '<div class="panel"><strong>みんなのやりとり</strong><ol id="log" aria-live="polite"></ol></div><div id="sum" class="panel"></div>'
            '<p class="rest">あなたには、あなた宛てのメッセージだけが見えます。休んでもかまいません。</p></div></main>\n<script>%s</script></body></html>\n') % (csp, CSS, chars, seeds, names4, poss, cards(0), ans, script)


def build_spec():
    return {"format": "pedestal-play/1", "isProvisional": True,
            "note": "A FICTIONAL, provisional game design, simulated only: the player is the fifth participant of the pedestal-card game. There is no real network, no money, no stake and no gambling; the points of the game are not money. The design and the simulation are checked, but it has not been tested with players (not a tested release). No pressure.",
            "human_rules": {"index": 4, "sees": "only the messages that reached the human; the characters' messages to each other are shown without content", "acts_once_per_tick_after_the_characters": ["wait", "send a message (any card) to a character", "answer once with a pedestal of three distinct cards"], "may_bluff": True, "wrong_answer": "puts the human out of answering, as for the characters", "human_level": "changes the number of cards known at the start and the quality of the human's channel", "give_up": "a calm way to end; the answer is shown"},
            "baseline_policies_200_games_cpu_level_2": {"silent": {str(h): ss.human_stats(2, h, False) for h in (1, 2, 3, 4)}, "helper": {str(h): ss.human_stats(2, h, True) for h in (1, 2, 3, 4)}},
            "finding": "a stand-in that answers as soon as it has all three positions wins less when it also shares what it knows, because the characters then answer first", "random": "mulberry32, the same in Python and the page",
            "statuses": {"simulated_only": True, "real_network": False, "money": False, "gambling": False, "tested_with_players": False}, "preview": "play/pedestal_play.html"}


def check(s, html):
    if s.get("format") != "pedestal-play/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional pedestal-play/1")
    for needle in ("FICTIONAL", "simulated only", "no real network", "no stake", "no gambling", "not money", "not a tested release", "No pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s["statuses"] != {"simulated_only": True, "real_network": False, "money": False, "gambling": False, "tested_with_players": False}:
        raise ValueError("statuses")
    b = s["baseline_policies_200_games_cpu_level_2"]
    if b != {"silent": {str(h): ss.human_stats(2, h, False) for h in (1, 2, 3, 4)}, "helper": {str(h): ss.human_stats(2, h, True) for h in (1, 2, 3, 4)}}:
        raise ValueError("the baseline statistics must be recomputed")
    r = [b["silent"][str(h)]["human_win_rate"] for h in (1, 2, 3, 4)]
    if not all(x >= y for x, y in zip(r, r[1:])) or r[0] <= r[3]:
        raise ValueError("a higher human level must not win more often")
    if s["human_rules"]["index"] != 4 or s["human_rules"]["may_bluff"] is not True:
        raise ValueError("the human is the fifth participant and may bluff")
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
    if "ネットには出ません" not in html or "賭けも、お金も、ありません" not in html or "休んでもかまいません" not in html or "ここまでにする(休む)" not in html or len(re.findall(r'<select id="lv[0-4]"', html)) != 5 or "あなた宛てのメッセージだけが見えます" not in html:
        raise ValueError("simulation, no money, rest, five difficulty selects and the fair view")
    return True


if __name__ == "__main__":
    spec, html = build_spec(), build_html()
    check(spec, html)
    (HERE / "play/pedestal_play.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "play/pedestal_play.html").write_text(html, encoding="utf-8")
    print("wrote play/pedestal_play.json and .html")
