#!/usr/bin/env python3
"""The botanical shop window run by gemPurple and gemRed (fiction, a DEMO): a flower arrangement in a vase styled after five countries, in front of a maple, a ginkgo or a pine bonsai whose colour and size the visitor adjusts.
Builds play/botanical_shop.html (one file, strict CSP, no network, no storage, no text input, no real payment) and checks play/botanical_shop.json. Deterministic; standard library only.

  python deck/botanical_shop.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
TREES = ["maple", "ginkgo", "pine"]
VASES = ["japan", "china", "italy", "turkey", "egypt"]
FEES = {"japan": 40, "china": 50, "italy": 45, "turkey": 55, "egypt": 35}
BASE, PER_STEM, PER_SIZE = 50, 10, 0.2
SIZE_RANGE = (60, 140)
STEMS_RANGE = (1, 7)
HUE_DEFAULT = {"maple": 8, "ginkgo": 48, "pine": 140}


def price(size_pct, stems, vase):
    """Provisional in-game points (仮, not money, cannot be withdrawn)."""
    if not (SIZE_RANGE[0] <= size_pct <= SIZE_RANGE[1]) or not (STEMS_RANGE[0] <= stems <= STEMS_RANGE[1]) or vase not in FEES:
        raise ValueError("size 60-140, stems 1-7, a known vase")
    return BASE + int(round(size_pct * PER_SIZE)) + stems * PER_STEM + FEES[vase]


CSS = """
:root{color-scheme:light}
body{margin:0;background:#efe9f7;color:#2b2350;font-family:system-ui,sans-serif;display:flex;flex-direction:column;align-items:center;padding:12px}
h1{font-size:18px;margin:4px 0}
.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;margin:4px 0;max-width:420px}
figure{margin:0}
svg{max-width:94vw;height:auto;border-radius:12px}
fieldset{border:1px solid #b9acdf;border-radius:8px;margin:6px 0;padding:6px 10px;max-width:400px}
legend{font-size:13px}
label{font-size:14px;margin-right:10px;white-space:nowrap}
input[type=range]{width:200px;vertical-align:middle}
button{background:#2a2350;color:#eee8ff;border:1px solid #8b78c8;border-radius:999px;padding:8px 16px;font-size:14px;cursor:pointer}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid #c0392b}
#say,#memo{font-size:14px;min-height:1.4em;max-width:400px}
"""

JS_TEMPLATE = """(function(){
/*price-begin*/
var BASE=@@BASE@@,PER_STEM=@@PS@@,PER_SIZE=@@PZ@@,FEES=@@FEES@@;
function price(size,stems,vase){if(!(size>=@@S0@@&&size<=@@S1@@)||!(stems>=@@T0@@&&stems<=@@T1@@)||!(vase in FEES))throw new Error('range');return BASE+Math.round(size*PER_SIZE)+stems*PER_STEM+FEES[vase];}
/*price-end*/
var NS='http://www.w3.org/2000/svg',$=function(i){return document.getElementById(i);};
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function clear(g){while(g.firstChild)g.removeChild(g.firstChild);}
function rng(s){var x=s;return function(){x=(x*1103515245+12345)%2147483648;return x/2147483648;};}
var HUE=@@HUE@@,vasePalette={japan:['#c9b79c','#3b5a9a'],china:['#eef2f7','#3b5a9a'],italy:['#b5653a','#8a4a2a'],turkey:['#2a6f8f','#f3efe6'],egypt:['#d9b96a','#2b2350']};
var tree=$('tree'),vase=$('vase'),flowers=$('flowers'),say=$('say'),memo=$('memo');
function drawTree(kind,hue,size){clear(tree);tree.setAttribute('data-tree',kind);tree.setAttribute('transform','translate(200 330) scale('+(size/100)+') translate(-200 -330)');var r=rng(kind.length*97+7);
var trunk=el('path',{fill:'none',stroke:'#5a4032','stroke-width':'7','stroke-linecap':'round'},tree);
if(kind==='pine'){trunk.setAttribute('d','M200 330 Q170 290 205 260 Q240 235 190 205');trunk.setAttribute('stroke-width','6');
for(var i=0;i<4;i++){var cx=[170,235,195,150][i],cy=[215,240,190,245][i];el('ellipse',{cx:cx,cy:cy,rx:'34',ry:'13',fill:'hsl('+hue+',45%,28%)'},tree);for(var j=0;j<9;j++){var a=(j/8)*Math.PI;el('line',{x1:cx,y1:cy,x2:(cx+Math.cos(a)*38).toFixed(1),y2:(cy-Math.sin(a)*16).toFixed(1),stroke:'hsl('+hue+',45%,20%)','stroke-width':'1.2'},tree);}}
el('rect',{x:'170',y:'322',width:'60',height:'12',rx:'3',fill:'#8a6a4a'},tree);return;}
trunk.setAttribute('d','M200 335 L200 250 M200 290 Q160 270 150 225 M200 275 Q245 255 255 215 M200 250 Q190 215 200 170');
var tips=[[150,225],[255,215],[200,170],[175,245],[230,235],[120,250],[285,250],[200,205]];
for(var t=0;t<tips.length;t++){for(var n=0;n<5;n++){var x=tips[t][0]+(r()-0.5)*70,y=tips[t][1]+(r()-0.5)*50,l=42+Math.round(r()*14);
if(kind==='maple'){var pts=[];for(var k=0;k<10;k++){var rad=(k%2?4.5:10),ang=k*Math.PI/5;pts.push((x+Math.cos(ang)*rad).toFixed(1)+','+(y+Math.sin(ang)*rad).toFixed(1));}el('polygon',{points:pts.join(' '),fill:'hsl('+hue+',72%,'+l+'%)'},tree);}
else{var rot=Math.round(r()*360);el('path',{d:'M0 0 L-8 -11 Q0 -17 8 -11 Z',fill:'hsl('+hue+',82%,'+(l+8)+'%)',transform:'translate('+x.toFixed(1)+' '+y.toFixed(1)+') rotate('+rot+')'},tree);}}}}
function flower(x,y,col){var g=el('g',{},flowers);for(var i=0;i<5;i++){el('ellipse',{cx:x,cy:(y-9).toFixed(1),rx:'5',ry:'9',fill:col,transform:'rotate('+(i*72)+' '+x+' '+y+')'},g);}el('circle',{cx:x,cy:y,r:'4',fill:'#f0c040'},g);}
function drawVase(kind){clear(vase);var p=vasePalette[kind],c=p[0],d=p[1];vase.setAttribute('data-vase',kind);
var body={japan:'M168 422 Q148 382 168 352 Q180 340 192 338 L208 338 Q220 340 232 352 Q252 382 232 422 Z',china:'M176 422 L172 372 Q168 352 190 342 L192 318 L208 318 L210 342 Q232 352 228 372 L224 422 Z',italy:'M160 422 Q150 372 178 350 L182 338 L218 338 L222 350 Q250 372 240 422 Z',turkey:'M188 422 Q150 400 168 362 Q176 344 192 340 L208 340 Q224 344 232 362 Q250 400 212 422 Z',egypt:'M182 422 L178 352 Q176 338 190 334 L210 334 Q224 338 222 352 L218 422 Z'}[kind];
el('path',{d:body,fill:c,stroke:d,'stroke-width':'2'},vase);
if(kind==='italy'){el('path',{d:'M180 352 Q150 350 156 376',fill:'none',stroke:d,'stroke-width':'3'},vase);el('path',{d:'M220 352 Q250 350 244 376',fill:'none',stroke:d,'stroke-width':'3'},vase);}
if(kind==='china'){for(var i=0;i<3;i++)el('ellipse',{cx:'200',cy:String(372+i*16),rx:'14',ry:'5',fill:'none',stroke:d,'stroke-width':'1.6'},vase);}
if(kind==='turkey'){for(var j=0;j<5;j++)el('circle',{cx:String(176+j*12),cy:'392',r:'3',fill:d},vase);}
if(kind==='egypt'){for(var k=0;k<3;k++)el('line',{x1:'180',y1:String(360+k*20),x2:'220',y2:String(360+k*20),stroke:d,'stroke-width':'3'},vase);}
if(kind==='japan'){el('path',{d:'M158 392 Q200 404 242 392',fill:'none',stroke:d,'stroke-width':'3'},vase);}}
function drawFlowers(n,col){clear(flowers);var top=340;for(var i=0;i<n;i++){var off=i-(n-1)/2,x=200+off*22,y=262-Math.abs(off)*9;el('path',{d:'M200 '+top+' Q'+((200+x)/2).toFixed(1)+' '+((top+y)/2).toFixed(1)+' '+x.toFixed(1)+' '+y.toFixed(1),fill:'none',stroke:'#3f7a3a','stroke-width':'2'},flowers);}
for(var j=0;j<n;j++){var o=j-(n-1)/2;flower(200+o*22,262-Math.abs(o)*9,col);}}
var LINES={purple:['ゆっくり見ていってください。急かしません。','色は、名前を呼んで選んでみてください。','大きさは、あとで変えても構いません。'],red:['赤でも青でも、あなたの色でいい。','花瓶の形は、どれも想像の形です。','休みたくなったら、休んでね。']};
var li=0;
function val(n){return document.querySelector('input[name='+n+']:checked').value;}
function redraw(who){var kind=val('tree'),hue=+$('hue').value,size=+$('size').value;drawTree(kind,hue,size);drawVase($('vasesel').value);drawFlowers(+$('stems').value,val('fcol'));if(who){say.textContent=(who==='purple'?'紫: ':'紅: ')+LINES[who][li%3];li++;}}
var trees=document.querySelectorAll('input[name=tree]');
for(var i=0;i<trees.length;i++)trees[i].addEventListener('change',function(e){$('hue').value=HUE[e.target.value];redraw('purple');});
['hue','size','vasesel','stems'].forEach(function(id){$(id).addEventListener('input',function(){redraw(id==='vasesel'?'red':'purple');});});
var fc=document.querySelectorAll('input[name=fcol]');for(var j=0;j<fc.length;j++)fc[j].addEventListener('change',function(){redraw('red');});
$('order').addEventListener('click',function(){var names={maple:'もみじ',ginkgo:'イチョウ',pine:'松の盆栽'},vn={japan:'日本風',china:'中国風',italy:'イタリア風',turkey:'トルコ風',egypt:'エジプト風'};
var s=+$('size').value,n=+$('stems').value,v=$('vasesel').value;memo.textContent='注文メモ(デモ): 背景 '+names[val('tree')]+'、色相 '+$('hue').value+'、大きさ '+s+'%、'+vn[v]+'の花器、花 '+n+'本。合計 '+price(s,n,v)+' ポイント(仮・遊びの中だけ・出金不可)。実際の購入や支払いはありません。';});
$('hue').value=HUE.maple;redraw('purple');})();"""


def _js():
    return (JS_TEMPLATE.replace("@@BASE@@", str(BASE)).replace("@@PS@@", str(PER_STEM)).replace("@@PZ@@", str(PER_SIZE)).replace("@@FEES@@", json.dumps(FEES, separators=(",", ":")))
            .replace("@@S0@@", str(SIZE_RANGE[0])).replace("@@S1@@", str(SIZE_RANGE[1])).replace("@@T0@@", str(STEMS_RANGE[0])).replace("@@T1@@", str(STEMS_RANGE[1])).replace("@@HUE@@", json.dumps(HUE_DEFAULT, separators=(",", ":"))))


JS = _js()


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def build_svg():
    awning = "".join('<rect x="%d" y="0" width="50" height="34" fill="%s"/>' % (i * 50, "#7b5cc4" if i % 2 == 0 else "#c0392b") for i in range(8))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 480" width="400" height="480" role="img" aria-label="botanical shop window (fiction, demo)">'
            "<title>Botanical shop window run by gemPurple and gemRed: a flower arrangement in front of a maple, a ginkgo or a pine bonsai (fiction, a demo)</title>"
            '<rect x="0" y="0" width="400" height="480" rx="14" fill="#f3efe6"/>' + awning +
            '<path d="M0 34 Q25 52 50 34 Q75 52 100 34 Q125 52 150 34 Q175 52 200 34 Q225 52 250 34 Q275 52 300 34 Q325 52 350 34 Q375 52 400 34" fill="none" stroke="#2b2350" stroke-width="2"/>'
            '<rect x="0" y="424" width="400" height="56" fill="#a98b6a"/><line x1="0" y1="424" x2="400" y2="424" stroke="#6b523a" stroke-width="3"/>'
            '<g id="tree" data-tree="maple"></g><g id="flowers"></g><g id="vase" data-vase="japan"></g>'
            '<g aria-hidden="true"><circle cx="46" cy="398" r="9" fill="#5b3fa0"/><path d="M30 440 Q46 404 62 440 Z" fill="#5b3fa0"/><circle cx="354" cy="398" r="9" fill="#c0392b"/><path d="M338 440 Q354 404 370 440 Z" fill="#c0392b"/></g>'
            "</svg>")


def build_html():
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    controls = (
        '<fieldset><legend>背景の木</legend><label><input type="radio" name="tree" value="maple" checked>もみじ</label><label><input type="radio" name="tree" value="ginkgo">イチョウ</label><label><input type="radio" name="tree" value="pine">松の盆栽</label><br>'
        '<label>色合い <input id="hue" type="range" min="0" max="360" value="8"></label><br><label>大きさ <input id="size" type="range" min="%d" max="%d" value="100"></label></fieldset>'
        '<fieldset><legend>花瓶(各国の想像の形)</legend><select id="vasesel"><option value="japan">日本風</option><option value="china">中国風</option><option value="italy">イタリア風</option><option value="turkey">トルコ風</option><option value="egypt">エジプト風</option></select></fieldset>'
        '<fieldset><legend>花</legend><label>本数 <input id="stems" type="range" min="%d" max="%d" value="3"></label><br>'
        '<label><input type="radio" name="fcol" value="#ffffff" checked>白</label><label><input type="radio" name="fcol" value="#f2c94c">黄</label><label><input type="radio" name="fcol" value="#f2a0b8">桃</label><label><input type="radio" name="fcol" value="#9b7fe0">藤</label></fieldset>'
        % (SIZE_RANGE[0], SIZE_RANGE[1], STEMS_RANGE[0], STEMS_RANGE[1]))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>ボタニカルショップ 紫と紅(デモ)</title>\n<style>%s</style></head>\n'
            '<body><h1>ボタニカルショップ 紫と紅</h1><p class="demo">これはデモです。実際の購入も支払いもありません。ポイントは、遊びの中だけの印(仮・出金不可)。</p>\n<figure>\n%s\n</figure>\n<p id="say" role="status"></p>\n%s\n'
            '<button id="order" type="button">注文メモを作る(デモ)</button><p id="memo" role="status"></p><p class="demo">休んでもかまいません。</p>\n<script>%s</script></body></html>\n') % (csp, CSS, build_svg(), controls, JS)


def check_spec(s, html):
    if s.get("format") != "botanical-shop/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional botanical-shop/1")
    for needle in ("FICTIONAL", "a DEMO", "no real purchase or payment", "in-game points", "cannot be withdrawn", "provisional (仮)", "imagined forms", "not authentic", "no pressure", "code-drawn"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s["keepers"] != {"gemPurple": "紫", "gemRed": "紅"} or s["fictional"] is not True:
        raise ValueError("kept by gemPurple and gemRed, fiction")
    if [t["id"] for t in s["trees"]] != TREES or [v["id"] for v in s["vases"]] != VASES or [v["country"] for v in s["vases"]] != ["日本", "中国", "イタリア", "トルコ", "エジプト"]:
        raise ValueError("three trees and five vases in order")
    if any("風" not in v["label"] or "想像の形" not in v["note"] for v in s["vases"]):
        raise ValueError("every vase is a 'style of' imagined form")
    a = s["adjust"]
    if a["hue"] != [0, 360] or a["size_percent"] != list(SIZE_RANGE) or a["stems"] != list(STEMS_RANGE) or a["flower_colours"] != ["白", "黄", "桃", "藤"]:
        raise ValueError("free colour, size and stems ranges")
    p = s["points"]
    if p["base"] != BASE or p["per_stem"] != PER_STEM or p["per_size_percent"] != PER_SIZE or p["vase_fee"] != FEES or p["withdrawable"] is not False or p["money"] is not False or p["provisional"] is not True:
        raise ValueError("points match the reference and are not money")
    for i, (size, stems, vase) in enumerate(((100, 3, "japan"), (60, 1, "egypt"), (140, 7, "turkey"))):
        if s["examples"][i]["points"] != price(size, stems, vase):
            raise ValueError("examples match the price function")
    g = s["guards"]
    if len(g) != 8:
        raise ValueError("eight guards")
    blob = json.dumps({k: v for k, v in s.items() if k not in ("note", "guards")}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "残りわずか", "先着", "在庫", "期間限定", "後悔", "みんな買", "クレジットカード", "カード番号", "住所", "電話", "メール", "出金可", "現金"):
        if w in blob:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "script-src '%s'" % _h(js) not in csp or not csp.startswith("default-src 'none'"):
        raise ValueError("the policy pins the style and the script by hash")
    if re.search(r'<input[^>]*type="(text|email|tel|password|number|search|url|file)"', html) or "<textarea" in html or "<form" in html:
        raise ValueError("no input that takes personal or payment data")
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "new Function", "sendBeacon", "indexedDB", "setInterval", "setTimeout", "<image", "href=", "<canvas"):
        if bad in html.replace("http://www.w3.org/2000/svg", ""):
            raise ValueError("forbidden in the page: " + bad)
    if "これはデモです。実際の購入も支払いもありません" not in html or "出金不可" not in html or "休んでもかまいません" not in html:
        raise ValueError("the page says it is a demo, points cannot be withdrawn, and a rest is fine")
    return True


if __name__ == "__main__":
    (HERE / "play/botanical_shop.html").write_text(build_html(), encoding="utf-8")
    print("wrote play/botanical_shop.html")
