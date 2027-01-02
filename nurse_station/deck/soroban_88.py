#!/usr/bin/env python3
"""The soroban and 88: a design sketch that turns the owner's metaphor into checkable arithmetic. A soroban rod with TWO upper beads (5 each) and five lower beads (1 each) shows 0..15, one hexadecimal digit, four bits A B C D (A = 8, B = 4, C = 2, D = 1); two rods show 0..255, as the eight spins (snake ABCD and tree ABCD) of the earlier design. The rods are drawn turned sideways. For a number n of 0..100 the page shows the seven-bit binary form, the two rods, knots drawn nine to a row (72 = 8 x 9, 81 = 9 x 9, 88 = 81 + 7), and, in the 'B cell', the piano key n (88 keys, key 1 = A0, key 88 = C8) as a note on a staff (a rest for 0 and for 89..100). No physics law, noise coefficient or learning effect is claimed: those parts of the text stay metaphor.
Builds play/soroban_88.html (one file, strict CSP, no network, no storage, no sound, no timers, no text box; one range slider) and play/soroban_88.json. The JS arithmetic must agree with the reference below, which the tests check with node for 0..100.

  python deck/soroban_88.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
NOTES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
LETTER = [0, 0, 1, 1, 2, 3, 3, 4, 4, 5, 5, 6]
MAX_N = 100


def rod(d):
    """A digit 0..15 on a rod with two upper beads (5 each) and five lower beads (1 each): (upper beads moved, lower beads moved)."""
    u = min(2, d // 5)
    return [u, d - 5 * u]


def info(n):
    if not 0 <= n <= MAX_N:
        raise ValueError("n must be 0..100")
    hi, lo = n >> 4, n & 15
    out = {"n": n, "hex": [hi, lo], "rods": [rod(hi), rod(lo)], "bits7": format(n, "07b"), "top4_of_7": n >> 3, "rows9": [n // 9, n % 9]}
    if 1 <= n <= 88:
        midi = n + 20
        d = 7 * (midi // 12 - 1) + LETTER[midi % 12]
        treble = midi >= 60
        out.update({"key": n, "midi": midi, "name": NOTES[midi % 12] + str(midi // 12 - 1), "sharp": "♯" in NOTES[midi % 12], "clef": "treble" if treble else "bass", "steps": d - (30 if treble else 18)})
    else:
        out.update({"key": None, "midi": None, "name": None, "sharp": False, "clef": None, "steps": None})
    return out


CSS = """
*{box-sizing:border-box}body{margin:0;background:#00195E;color:#00195E;font-family:system-ui,-apple-system,"Hiragino Sans","Yu Gothic",sans-serif;line-height:1.6}
main{max-width:520px;margin:0 auto;background:#DCEBFF}
.bar{background:#00195E;color:#fff;padding:14px 16px}.top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
.brand{font-size:22px;font-weight:800}.slot{font-size:15px}
.body{padding:14px 16px 28px}h2{font-size:19px;margin:0 0 6px}h3{font-size:16px;margin:0 0 4px}p,li,label{font-size:15px}
.demo{display:inline-block;font-size:12px;font-weight:700;border:1px solid #00195E;border-radius:4px;padding:0 6px;background:#fff}
.panel{background:#fff;border-radius:10px;padding:10px 12px;margin:10px 0}
input[type=range]{width:100%}
svg{width:100%;height:auto;display:block}
#facts{font-size:14px;margin:4px 0;padding-left:20px}
.rest{font-size:14px}
input:focus-visible{outline:3px solid #F58242;outline-offset:2px}
"""
JS_TEMPLATE = """(function(){
/*sor-begin*/
var NOTES=@@NOTES@@,LETTER=@@LETTER@@,MAXN=100;
function rod(d){var u=Math.min(2,Math.floor(d/5));return [u,d-5*u];}
function info(n){if(!(n>=0&&n<=MAXN))throw new Error('n');var hi=n>>4,lo=n&15,o={n:n,hex:[hi,lo],rods:[rod(hi),rod(lo)],bits7:('0000000'+n.toString(2)).slice(-7),top4_of_7:n>>3,rows9:[Math.floor(n/9),n%9]};
if(n>=1&&n<=88){var midi=n+20,d=7*(Math.floor(midi/12)-1)+LETTER[midi%12],tr=midi>=60;o.key=n;o.midi=midi;o.name=NOTES[midi%12]+String(Math.floor(midi/12)-1);o.sharp=NOTES[midi%12].indexOf('♯')>=0;o.clef=tr?'treble':'bass';o.steps=d-(tr?30:18);}
else{o.key=null;o.midi=null;o.name=null;o.sharp=false;o.clef=null;o.steps=null;}return o;}
/*sor-end*/
var NS='http://www.w3.org/2000/svg',$=function(i){return document.getElementById(i);};
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function clear(n){while(n.firstChild)n.removeChild(n.firstChild);}
function txt(p,x,y,s,size,anchor,fill){var t=el('text',{x:x,y:y,'font-size':size,'text-anchor':anchor||'start',fill:fill||'#00195E'},p);t.textContent=s;return t;}
function drawRods(o){var s=$('soroban');clear(s);var v=el('svg',{viewBox:'0 0 300 190',role:'img','aria-label':'そろばんを横にした絵。上2つ、下5つの球の軸が2本。'},s);var t0=el('title',{},v);t0.textContent='soroban turned sideways, two rods';
 el('rect',{x:'0',y:'0',width:'300',height:'190',rx:'10',fill:'#FFFFFF'},v);
 el('rect',{x:'98',y:'8',width:'8',height:'130',fill:'#00195E'},v);
 for(var r=0;r<2;r++){var y=40+r*62,u=o.rods[r][0],l=o.rods[r][1];el('line',{x1:'10',y1:y,x2:'290',y2:y,stroke:'#00195E','stroke-width':'3'},v);
  for(var j=0;j<2;j++){var x=j<u?(88-22*j):(44-22*j+22);el('circle',{cx:x,cy:y,r:'10',fill:j<u?'#F58242':'#DCEBFF',stroke:'#00195E','stroke-width':'2'},v);}
  for(var i=0;i<5;i++){var x2=i<l?(124+22*i):(290-12-22*(4-i));el('circle',{cx:x2,cy:y,r:'10',fill:i<l?'#7BBDFF':'#DCEBFF',stroke:'#00195E','stroke-width':'2'},v);}
  txt(v,10,y-16,(r===0?'上の軸 ':'下の軸 ')+o.hex[r].toString(16).toUpperCase()+'(='+o.hex[r]+')',13);}
 txt(v,98,158,'天(5)',12,'end');txt(v,112,158,'地(1)',12,'start');
 var lab=['A','B','C','D'],w=[8,4,2,1];for(var k=0;k<4;k++){var bit=(o.hex[0]>>(3-k))&1;el('rect',{x:10+k*28,y:'162',width:'24',height:'22',rx:'4',fill:bit?'#00195E':'#FFFFFF',stroke:'#00195E','stroke-width':'2'},v);txt(v,22+k*28,178,lab[k],13,'middle',bit?'#FFFFFF':'#00195E');}
 for(var k2=0;k2<4;k2++){var bit2=(o.hex[1]>>(3-k2))&1;el('rect',{x:160+k2*28,y:'162',width:'24',height:'22',rx:'4',fill:bit2?'#00195E':'#FFFFFF',stroke:'#00195E','stroke-width':'2'},v);txt(v,172+k2*28,178,lab[k2],13,'middle',bit2?'#FFFFFF':'#00195E');}}
function drawStaff(o){var s=$('staff');clear(s);var v=el('svg',{viewBox:'0 0 300 230',role:'img','aria-label':o.key===null?'楽譜の絵。休符。':'楽譜の絵。'+o.name+'の音符。'},s);var t0=el('title',{},v);t0.textContent='B cell: the piano key on a staff';
 el('rect',{x:'0',y:'0',width:'300',height:'230',rx:'10',fill:'#FFFFFF'},v);
 var base=150;for(var i=0;i<5;i++)el('line',{x1:'40',y1:base-i*10,x2:'260',y2:base-i*10,stroke:'#00195E','stroke-width':'1.5'},v);
 txt(v,14,base-12,'B',16,'start','#F58242');
 if(o.key===null){txt(v,150,base-14,'休符',22,'middle');txt(v,150,214,o.n===0?'0 は、休み':'鍵盤の外(89〜100)は、休み',14,'middle');return;}
 var st=o.steps,y=base-st*5;
 for(var q=-2;q>=st;q-=2)el('line',{x1:'138',y1:base-q*5,x2:'172',y2:base-q*5,stroke:'#00195E','stroke-width':'1.5'},v);
 for(var q2=10;q2<=st;q2+=2)el('line',{x1:'138',y1:base-q2*5,x2:'172',y2:base-q2*5,stroke:'#00195E','stroke-width':'1.5'},v);
 el('ellipse',{cx:'155',cy:y,rx:'9',ry:'6.5',fill:'#00195E',transform:'rotate(-20 155 '+y+')'},v);
 if(o.sharp)txt(v,128,y+6,'♯',20,'middle');
 txt(v,150,214,(o.clef==='treble'?'高い音の段  ':'低い音の段  ')+o.name+'(鍵 '+o.key+')',14,'middle');}
function drawKnots(o){var s=$('knots');clear(s);var v=el('svg',{viewBox:'0 0 300 260',role:'img','aria-label':'結び目を9個ずつ並べた絵。'+o.n+'個が塗られています。'},s);var t0=el('title',{},v);t0.textContent='knots nine to a row';
 el('rect',{x:'0',y:'0',width:'300',height:'260',rx:'10',fill:'#FFFFFF'},v);
 for(var i=0;i<100;i++){var c=i%9,r=Math.floor(i/9),x=24+c*31,y=20+r*21,on=i<o.n,mark=(i>=72&&i<=74);el('circle',{cx:x,cy:y,r:'7',fill:on?'#00195E':'#FFFFFF',stroke:mark?'#F58242':'#00195E','stroke-width':mark?'3':'1.5'},v);}
 txt(v,296,252,'橙の縁は 72・73・74',12,'end');}
function render(){var o=info(+$('n').value);$('nv').textContent=String(o.n);
 $('bin').textContent=o.bits7+'(16進 0x'+o.hex[0].toString(16).toUpperCase()+o.hex[1].toString(16).toUpperCase()+')';
 $('top').textContent='下の3ビットを除いた上位4ビット: '+('0000'+o.top4_of_7.toString(2)).slice(-4)+' = '+o.top4_of_7+(o.top4_of_7===11?'(16進の B)':'');
 $('rows').textContent='9個ずつの行: '+o.rows9[0]+' 行と、あまり '+o.rows9[1]+' 個';
 $('key').textContent=o.key===null?'ピアノの鍵: なし(休符)':'ピアノの鍵 '+o.key+' 番: '+o.name;
 drawRods(o);drawStaff(o);drawKnots(o);}
$('n').addEventListener('input',render);
render();})();"""


def js():
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return JS_TEMPLATE.replace("@@NOTES@@", j(NOTES)).replace("@@LETTER@@", j(LETTER))


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def build_html():
    script = js()
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(script))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>そろばんと88(デモ)</title>\n<style>%s</style></head>\n<body><main>'
            '<header class="bar"><div class="top"><span class="brand">Sonnet Browser</span><span class="slot">(そろばん):(88)</span></div></header>'
            '<div class="body"><h2>そろばんと88</h2><p><span class="demo">デモ</span> 数を 0 から 100 まで動かします。上2つ・下5つの球の軸は、0〜15 の16通り(16進の1桁、A B C D の4ビット)です。軸が2本なら 256 通りで、以前の蛇と木の8スピンと同じ形です。音は出ません。</p>'
            '<div class="panel"><label for="n">数: <strong id="nv"></strong></label><input id="n" type="range" min="0" max="100" value="88"><p id="bin"></p><ul id="facts"><li id="top"></li><li id="rows"></li><li id="key"></li></ul></div>'
            '<div class="panel"><h3>そろばん(横にした形)</h3><div id="soroban"></div></div>'
            '<div class="panel"><h3>B のマスの楽譜</h3><div id="staff"></div></div>'
            '<div class="panel"><h3>結び目(9個ずつ)</h3><div id="knots"></div></div>'
            '<p class="rest">物理の法則の適用、ノイズの係数、学習の作用は、ここでは式にしていません(比喩のままです)。休んでもかまいません。</p></div></main>\n<script>%s</script></body></html>\n') % (csp, CSS, script)


def build_spec():
    table = [info(n) for n in range(MAX_N + 1)]
    return {"format": "soroban-88/1", "isProvisional": True,
            "note": "A FICTIONAL, provisional design sketch. It turns the owner's metaphor into arithmetic that can be checked; the parts about applying physics laws, a perfect noise coefficient and a learning effect are not derived or claimed and stay metaphor. The page has no sound, no network and no storage. No pressure.",
            "facts_verified_by_computation": {"88": {"binary": "1011000", "hex": "0x58", "shifted_right_3": 11, "shifted_right_3_is_hex_B": True}, "72_73_74": {"binary": ["1001000", "1001001", "1001010"], "shared_top_four_bits_of_72_to_79": "1001", "value": 9},
                                              "nine_to_a_row": {"72": "8 x 9", "81": "9 x 9", "88": "9 x 9 + 7"}, "100": {"binary": "1100100", "hex": "0x64", "rods": [6, 4]},
                                              "rod_with_two_upper_and_five_lower_beads": {"values": 16, "range": [0, 15], "is": "one hexadecimal digit, four bits A B C D (A = 8, B = 4, C = 2, D = 1)"}, "two_rods": {"values": 256, "equals": "2^8, the eight spins (snake ABCD and tree ABCD) of the earlier design"},
                                              "piano": {"keys": 88, "split": "3 + 7 x 12 + 1", "key_1": "A0 (MIDI 21)", "key_88": "C8 (MIDI 108)", "key_40": "C4 (MIDI 60, middle C)", "key_49": "A4 (MIDI 69)"}},
            "reading_of_the_text": {"knots_with_the_symbol_9": "knots drawn nine to a row", "soroban_turned_vertically": "the soroban drawn sideways", "B_cell": "the second bit (weight 4) of a rod; the page labels the staff 'B'", "extra_decorative_upper_bead": "a second upper bead, which makes a rod a hexadecimal digit", "plane_pedestal": "the flat stage on which the drawings sit (as in the pedestal game)",
                                     "not_derived": ["applying physics laws to the score geometry", "symbols beyond that becoming a perfect noise coefficient", "symmetry turning into an asymmetry-producing calculation device", "measurement along vertical layers in even geometry", "a learning effect of the classical device"]},
            "table_0_to_100": table, "statuses": {"sound": False, "network": False, "physics_claimed": False, "learning_effect_claimed": False}, "preview": "play/soroban_88.html"}


def check(s, html):
    if s.get("format") != "soroban-88/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional soroban-88/1")
    for needle in ("FICTIONAL", "checked", "not derived or claimed", "metaphor", "no sound", "No pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s["table_0_to_100"] != [info(n) for n in range(MAX_N + 1)] or s["statuses"] != {"sound": False, "network": False, "physics_claimed": False, "learning_effect_claimed": False}:
        raise ValueError("the table must be recomputed and nothing beyond the arithmetic is claimed")
    blob = json.dumps({k: v for k, v in s.items() if k not in ("note", "table_0_to_100")}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "残りわずか", "催促", "お会計", "IBM", "https://"):
        if w in blob or w in html:
            raise ValueError("banned wording: " + w)
    if re.search(r"[\w.+-]+@[\w-]+\.", blob + html):
        raise ValueError("an address-like text")
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    jsx = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "script-src '%s'" % _h(jsx) not in csp or not csp.startswith("default-src 'none'"):
        raise ValueError("style and script are pinned by hash")
    if re.findall(r'<input[^>]*type="([a-z]+)"', html) != ["range"] or "<textarea" in html or "<form" in html or 'style="' in html or "<img" in html or "<image" in html or "href=" in html:
        raise ValueError("exactly one range slider, no text box, form, style attribute, picture or link")
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "new Function", "sendBeacon", "indexedDB", "setInterval", "setTimeout", "AudioContext", "https://"):
        if bad in html:
            raise ValueError("forbidden: " + bad)
    if "音は出ません" not in html or "比喩のままです" not in html or "休んでもかまいません" not in html:
        raise ValueError("no sound, metaphor and rest lines")
    return True


if __name__ == "__main__":
    spec, html = build_spec(), build_html()
    check(spec, html)
    (HERE / "play/soroban_88.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "play/soroban_88.html").write_text(html, encoding="utf-8")
    print("wrote play/soroban_88.json and .html")
