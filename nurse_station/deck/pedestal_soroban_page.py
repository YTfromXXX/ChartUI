#!/usr/bin/env python3
"""The pedestal-card game (with the player as the fifth participant) with a SOROBAN CONTROLLER: every card number (0..15) is set on a rod with two upper beads (5 each) and five lower beads (1 each), drawn sideways. The answer takes three rods (the three pedestal cards) and a message takes one. Only the controls change: the game logic is byte-for-byte the session block of play/pedestal_play.html. Beads work by click and by keyboard (Enter or Space), and each rod also has minus and plus buttons.
Builds play/pedestal_soroban.html (one file, strict CSP, no network, no storage, no timers, no text box) and play/pedestal_soroban.json.

  python deck/pedestal_soroban_page.py"""
import base64
import hashlib
import importlib.util
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
_sp = importlib.util.spec_from_file_location("pedestal_play_page", HERE / "deck/pedestal_play_page.py")
pp = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(pp)
ss, g = pp.ss, pp.g


# ---- the reference for the controller (the JS between /*ctl-begin*/ and /*ctl-end*/ must agree) ----
def rod_of(d):
    u = min(2, d // 5)
    return {"u": u, "l": d - 5 * u}


def val_of(r):
    return 5 * r["u"] + r["l"]


def click_bead(r, kind, i):
    """Clicking bead i (0 = nearest the beam): a bead that is moved in goes back out with those beyond it; a bead that is out comes in with those between it and the beam."""
    u, l = r["u"], r["l"]
    if kind == "h":
        u = i if i < u else i + 1
    else:
        l = i if i < l else i + 1
    return {"u": u, "l": l}


def step_rod(r, dlt):
    return rod_of(max(0, min(15, val_of(r) + dlt)))


CSS = pp.CSS + """
.rodrow{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:8px 0}
.rodrow .name{min-width:3.4em;font-size:14px}.rodrow .host{flex:1 1 100%;order:3;min-width:0}.rodrow strong{margin-left:auto;font-size:15px;order:2}.rodrow .name{order:0}.rodrow .step{order:1}
button.step{margin:0;padding:4px 12px;font-size:18px;line-height:1}
.bead{cursor:pointer}.bead:focus{outline:none;stroke:#F58242;stroke-width:4}
"""
LABELS = {"a0": "台座の1番目", "a1": "台座の2番目", "a2": "台座の3番目", "s": "送るカード"}
JS_UI = """
var NAMES=@@NAMES@@,SUITS=@@SUITS@@,RANKS=@@RANKS@@,NS='http://www.w3.org/2000/svg',$=function(i){return document.getElementById(i);};
/*ctl-begin*/
function rodOf(d){var u=Math.min(2,Math.floor(d/5));return {u:u,l:d-5*u};}
function valOf(r){return 5*r.u+r.l;}
function clickBead(r,kind,i){var u=r.u,l=r.l;if(kind==='h')u=(i<u)?i:i+1;else l=(i<l)?i:i+1;return {u:u,l:l};}
function stepRod(r,dlt){return rodOf(Math.max(0,Math.min(15,valOf(r)+dlt)));}
/*ctl-end*/
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function pad(i){return (i<10?'0':'')+i;}
function cname(i){return SUITS[Math.floor(i/13)]+RANKS[i%13];}
var st=null,gaveUp=false,stage=$('stage'),log=$('log'),got=$('got'),sum=$('sum');
var LABELS=@@LABELS@@,rods={a0:rodOf(0),a1:rodOf(1),a2:rodOf(2),s:rodOf(0)};
function levels(){return [0,1,2,3,4].map(function(i){return +$('lv'+i).value;});}
function bead(s,x,on,kind,i,id){var c=el('circle',{cx:x,cy:28,r:'12.5',fill:on?(kind==='h'?'#F58242':'#7BBDFF'):'#DCEBFF',stroke:'#00195E','stroke-width':'2',tabindex:'0',role:'button','class':'bead','data-kind':kind,'data-idx':String(i),'aria-label':LABELS[id]+' '+(kind==='h'?'天':'地')+'の球'+(i+1)+(on?'(寄っています)':'(離れています)')},s);
 function act(){rods[id]=clickBead(rods[id],kind,i);changed(id);var again=$('rod-'+id).querySelector('circle[data-kind="'+kind+'"][data-idx="'+i+'"]');if(again)again.focus();}
 c.addEventListener('click',act);c.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();act();}});}
function drawRod(id){var host=$('rod-'+id);while(host.firstChild)host.removeChild(host.firstChild);var r=rods[id];
 var s=el('svg',{viewBox:'0 0 300 56',role:'group','aria-label':LABELS[id]+'のそろばんの軸'},host);
 el('line',{x1:'10',y1:'28',x2:'290',y2:'28',stroke:'#00195E','stroke-width':'3'},s);el('rect',{x:'106',y:'4',width:'8',height:'48',fill:'#00195E'},s);
 for(var j=0;j<2;j++)bead(s,j<r.u?(96-27*j):(49-27*j),j<r.u,'h',j,id);
 for(var i=0;i<5;i++)bead(s,i<r.l?(124+27*i):(283-27*(4-i)),i<r.l,'e',i,id);}
function changed(id){drawRod(id);$('val-'+id).textContent='カード'+pad(valOf(rods[id]));if(id!=='s')preview();}
function triple(){return [valOf(rods.a0),valOf(rods.a1),valOf(rods.a2)];}
function preview(){var a=triple(),ok=a[0]!==a[1]&&a[0]!==a[2]&&a[1]!==a[2];$('preview').textContent=ok?'その並びだと「'+cname(seat(a))+'」が座ります。':'3枚とも、ちがうカードにしてください。';return ok;}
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
 ['wait','send','answer'].forEach(function(id){$(id).disabled=over||(id==='answer'&&st.out[HUMAN]);});$('giveup').disabled=over;
 ['a0','a1','a2','s'].forEach(function(id){$('dn-'+id).disabled=over;$('up-'+id).disabled=over;});preview();}
function next(){if(!st.done)cpuPhase(st);render();}
function start(){st=newState(+$('seed').value,levels());gaveUp=false;cpuPhase(st);render();}
['a0','a1','a2','s'].forEach(function(id){changed(id);$('dn-'+id).addEventListener('click',function(){rods[id]=stepRod(rods[id],-1);changed(id);});$('up-'+id).addEventListener('click',function(){rods[id]=stepRod(rods[id],1);changed(id);});});
$('wait').addEventListener('click',function(){humanAct(st,['wait']);next();});
$('send').addEventListener('click',function(){humanAct(st,['send',+$('to').value,+$('pos').value,valOf(rods.s)]);next();});
$('answer').addEventListener('click',function(){if(!preview())return;var a=triple();humanAct(st,['answer',a[0],a[1],a[2]]);next();});
$('giveup').addEventListener('click',function(){gaveUp=true;render();});
$('again').addEventListener('click',start);
['seed','lv0','lv1','lv2','lv3','lv4'].forEach(function(id){$(id).addEventListener('change',start);});
start();})();"""


def sim_block():
    return pp.js().split("/*sess-begin*/")[1].split("/*sess-end*/")[0]


def js():
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    ui = JS_UI.replace("@@NAMES@@", j(ss.NAMES5)).replace("@@SUITS@@", j(g.SUITS)).replace("@@RANKS@@", j(g.RANKS)).replace("@@LABELS@@", j(LABELS))
    return "(function(){\n/*sess-begin*/" + sim_block() + "/*sess-end*/" + ui


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def build_html():
    script = js()
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(script))
    lvopts = lambda cur: "".join('<option value="%d"%s>%d %s</option>' % (k, " selected" if k == cur else "", k, v) for k, v in g.NAMES.items())
    chars = "".join('<div><label for="lv%d">%s</label><br><select id="lv%d">%s</select></div>' % (i, c, i, lvopts(d)) for i, (c, d) in enumerate(zip(ss.NAMES5, [2, 1, 3, 2, 2])))
    seeds = "".join('<option value="%d">%d</option>' % (i, i) for i in range(20))
    names4 = "".join('<option value="%d">%s</option>' % (i, c) for i, c in enumerate(g.CHARS))
    poss = "".join('<option value="%d">%d番目</option>' % (i, i + 1) for i in range(3))
    rodrow = lambda i, nm: ('<div class="rodrow"><span class="name">%s</span><button type="button" class="step ghost" id="dn-%s" aria-label="%sを1へらす">−</button><div class="host" id="rod-%s"></div><button type="button" class="step ghost" id="up-%s" aria-label="%sを1ふやす">＋</button><strong id="val-%s"></strong></div>' % (nm, i, LABELS[i], i, i, LABELS[i], i))
    ans = "".join(rodrow(i, n) for i, n in (("a0", "1番目"), ("a1", "2番目"), ("a2", "3番目")))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>台座の一枚 — そろばんの操作盤(デモ)</title>\n<style>%s</style></head>\n<body><main>'
            '<header class="bar"><div class="top"><span class="brand">Sonnet Browser</span><span class="slot">(操作盤):(そろばん)</span></div></header>'
            '<div class="body"><h2>台座の一枚 — そろばんの操作盤</h2><p><span class="demo">模擬</span> カードの番号(0〜15)を、そろばんの軸で決めます。軸の1本が、16通りのカード1枚です。球は、クリックでも、キーボード(Enter か Space)でも動かせます。ネットには出ません。賭けも、お金も、ありません。</p>'
            '<div class="panel"><strong>難易度</strong>(あなたの段階は、最初のヒントの数と、通信の質を変えます)<div class="chars">%s</div><label for="seed">場面の番号</label> <select id="seed">%s</select></div>'
            '<div id="stage"></div><p>いま: <strong id="tick"></strong></p>'
            '<div class="panel"><h3>あなたのノート</h3><p id="notes"></p><strong>あなたに届いたメッセージ</strong><ul id="got"></ul></div>'
            '<div class="panel"><h3>あなたの番</h3><div class="row"><button id="wait" type="button">なにもしない</button></div>'
            '<p>メッセージを送る(正直でも、そうでなくても、かまいません)</p><div class="row"><select id="to" aria-label="相手">%s</select><select id="pos" aria-label="台座の位置">%s</select></div>%s<button id="send" type="button">送る</button>'
            '<p>台座の3枚を答える(1回だけ)</p>%s<p id="preview"></p><button id="answer" type="button">答える</button></div>'
            '<button id="giveup" type="button" class="ghost">ここまでにする(休む)</button><button id="again" type="button" class="ghost">はじめから</button>'
            '<div class="panel"><strong>みんなのやりとり</strong><ol id="log" aria-live="polite"></ol></div><div id="sum" class="panel"></div>'
            '<p class="rest">あなたには、あなた宛てのメッセージだけが見えます。休んでもかまいません。</p></div></main>\n<script>%s</script></body></html>\n') % (csp, CSS, chars, seeds, names4, poss, rodrow("s", "カード"), ans, script)


def build_spec():
    canon = {d: rod_of(d) for d in range(16)}
    states = [(u, l) for u in range(3) for l in range(6)]
    return {"format": "pedestal-soroban/1", "isProvisional": True,
            "note": "A FICTIONAL, provisional controller design, simulated only. The game is the pedestal-card game with the player as the fifth participant (no real network, no money, no stake, no gambling; the points are not money); only the controls are replaced by soroban rods. Not tested with players (not a tested release). No pressure.",
            "controller": {"rod": "two upper beads (5 each) and five lower beads (1 each), drawn sideways; a rod is one card number 0..15", "states": len(states), "values": 16, "duplicate_values": sorted({5 * u + l for u, l in states if sum(1 for u2, l2 in states if 5 * u2 + l2 == 5 * u + l) > 1}),
                           "canonical": {str(d): [canon[d]["u"], canon[d]["l"]] for d in range(16)}, "click": "a bead moved in goes back out with those beyond it; a bead that is out comes in with those between it and the beam", "keyboard": "Enter or Space on a focused bead", "steps": "each rod has minus and plus buttons (0 to 15, stopping at the ends)",
                           "rods_used": {"answer": 3, "message": 1}, "accessible_names": LABELS},
            "game_logic_unchanged": {"session_block_identical_to": "play/pedestal_play.html", "reference": "deck/pedestal_session.py"},
            "statuses": {"simulated_only": True, "real_network": False, "money": False, "gambling": False, "tested_with_players": False}, "preview": "play/pedestal_soroban.html"}


def check(s, html):
    if s.get("format") != "pedestal-soroban/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional pedestal-soroban/1")
    for needle in ("FICTIONAL", "simulated only", "no real network", "no stake", "no gambling", "not money", "not a tested release", "No pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s != build_spec():
        raise ValueError("the spec must be recomputed")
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
    if jsx.split("/*sess-begin*/")[1].split("/*sess-end*/")[0] != pp.js().split("/*sess-begin*/")[1].split("/*sess-end*/")[0]:
        raise ValueError("the game logic must be identical to the pedestal play page")
    for i in ("a0", "a1", "a2", "s"):
        for pre in ("rod-", "dn-", "up-", "val-"):
            if 'id="%s%s"' % (pre, i) not in html:
                raise ValueError("missing control " + pre + i)
    if "ネットには出ません" not in html or "賭けも、お金も、ありません" not in html or "休んでもかまいません" not in html or "ここまでにする(休む)" not in html or "Enter か Space" not in html or len(re.findall(r'<select id="lv[0-4]"', html)) != 5:
        raise ValueError("simulation, no money, rest, keyboard and five difficulty selects")
    return True


if __name__ == "__main__":
    spec, html = build_spec(), build_html()
    check(spec, html)
    (HERE / "play/pedestal_soroban.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "play/pedestal_soroban.html").write_text(html, encoding="utf-8")
    print("wrote play/pedestal_soroban.json and .html")
