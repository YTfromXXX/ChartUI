#!/usr/bin/env python3
"""Music-genre persona types and costumes for the five gems (a FICTIONAL, code-drawn demo): an instrument, a persona type, a costume and a playful pairing with one of the five LLM entrances (no key, no connection, no claim about any model).
Builds play/music_personas.html (one file, strict CSP, no network, no storage, no text input) and checks play/music_personas.json. Deterministic; standard library only.

  python deck/music_personas.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
GEMS = [("red", "紅(gemRed)", "#c0392b"), ("blue", "碧(gemBlue)", "#3b6bd6"), ("green", "翠(gemGreen)", "#2e9b6a"), ("yellow", "黄(gemYellow)", "#d9a400"), ("purple", "紫(gemPurple)", "#6a4cb4")]
LLMS = [("openai", "OpenAI API"), ("anthropic", "Anthropic Claude API"), ("gemini", "Google Gemini API"), ("mistral", "Mistral API"), ("hf", "Hugging Face Inference Providers")]
PERSONAS = [
    {"id": "guitar", "instrument": "ギター", "genre": "ロック", "type": "ロックの相棒", "tone": "まっすぐで、少し熱い", "costume": "星のピンのジャケット", "line": "一音ずつ、ゆっくり合わせていこう。", "llm": "openai"},
    {"id": "mic", "instrument": "マイク", "genre": "ヒップホップ", "type": "ヒップホップの語り手", "tone": "軽やかで、言葉あそびが好き", "costume": "キャップと小さな鎖", "line": "韻を踏んで、気持ちを名前で呼ぼう。", "llm": "anthropic"},
    {"id": "erhu", "instrument": "二胡", "genre": "劇の音楽", "type": "戯曲の語り部", "tone": "静かで、余韻がある", "costume": "帯と小さな帽子", "line": "幕が下りても、音はそっと残ります。", "llm": "gemini"},
    {"id": "ocarina", "instrument": "オカリナ", "genre": "アニメ・ファンタジー", "type": "妖精アニメの案内役", "tone": "やわらかく、ふしぎ", "costume": "花の冠と長いリボン", "line": "小さな笛で、森の道をひらこう。", "llm": "mistral"},
    {"id": "piano", "instrument": "ピアノ", "genre": "ジャズ", "type": "ジャズの夜の相棒", "tone": "ゆったりして、大人びている", "costume": "蝶ネクタイと鍵盤の前掛け", "line": "間(ま)も、音楽のうちですよ。", "llm": "hf"},
]


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


CSS = """
:root{color-scheme:light}
body{margin:0;background:#f1edf8;color:#2b2350;font-family:system-ui,sans-serif;padding:12px;display:flex;flex-direction:column;align-items:center}
h1{font-size:18px;margin:4px 0}
.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;margin:4px 0;max-width:420px}
figure{margin:0}svg{max-width:94vw;height:auto;border-radius:12px}
fieldset{border:1px solid #b9acdf;border-radius:8px;margin:6px 0;padding:6px 10px;max-width:400px}
legend{font-size:13px}label{font-size:14px;margin-right:10px;white-space:nowrap}
select{font-size:14px}
#card{font-size:14px;max-width:400px;line-height:1.6}
.rest{font-size:13px}
"""

JS_TEMPLATE = """(function(){
var NS='http://www.w3.org/2000/svg',$=function(i){return document.getElementById(i);};
var GEMS=@@GEMS@@,P=@@P@@,LLM=@@LLM@@;
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function clear(g){while(g.firstChild)g.removeChild(g.firstChild);}
var fig=$('fig'),gemcol={};GEMS.forEach(function(g){gemcol[g.id]=g.color;});
function body(g,c){el('circle',{cx:'140',cy:'96',r:'30',fill:'#f0d8c4'},g);el('path',{d:'M96 340 Q96 172 140 158 Q184 172 184 340 Z',fill:c},g);el('line',{x1:'100',y1:'196',x2:'66',y2:'262',stroke:c,'stroke-width':'12','stroke-linecap':'round'},g);el('line',{x1:'180',y1:'196',x2:'214',y2:'262',stroke:c,'stroke-width':'12','stroke-linecap':'round'},g);}
var DRAW={
guitar:function(g,c){el('polygon',{points:'118,164 140,200 162,164',fill:'#1f1a3a'},g);el('polygon',{points:'140,226 144,236 154,237 146,244 149,254 140,248 131,254 134,244 126,237 136,236',fill:'#f2c94c'},g);
el('ellipse',{cx:'222',cy:'292',rx:'26',ry:'34',fill:'#a0522d',stroke:'#5a3218','stroke-width':'2'},g);el('circle',{cx:'222',cy:'292',r:'7',fill:'#2a1a10'},g);el('line',{x1:'222',y1:'258',x2:'238',y2:'180',stroke:'#5a3218','stroke-width':'7'},g);},
mic:function(g,c){el('path',{d:'M108 80 Q140 52 172 80 Z',fill:'#1f1a3a'},g);el('rect',{x:'104',y:'78',width:'56',height:'6',rx:'3',fill:'#1f1a3a'},g);el('circle',{cx:'140',cy:'190',r:'9',fill:'none',stroke:'#f2c94c','stroke-width':'3'},g);
el('line',{x1:'214',y1:'262',x2:'214',y2:'226',stroke:'#333','stroke-width':'6'},g);el('circle',{cx:'214',cy:'216',r:'12',fill:'#888',stroke:'#333','stroke-width':'2'},g);},
erhu:function(g,c){el('rect',{x:'98',y:'250',width:'84',height:'14',fill:'#f2c94c'},g);el('path',{d:'M112 70 Q140 46 168 70 L164 80 L116 80 Z',fill:'#1f1a3a'},g);
el('line',{x1:'222',y1:'180',x2:'222',y2:'330',stroke:'#5a3218','stroke-width':'5'},g);el('rect',{x:'210',y:'318',width:'24',height:'22',rx:'3',fill:'#a0522d',stroke:'#5a3218','stroke-width':'2'},g);el('line',{x1:'196',y1:'230',x2:'248',y2:'290',stroke:'#888','stroke-width':'2'},g);},
ocarina:function(g,c){for(var i=0;i<6;i++)el('circle',{cx:String(112+i*15),cy:String(70-Math.abs(i-2.5)*3),r:'6',fill:i%2?'#f2a0b8':'#ffffff'},g);
el('path',{d:'M184 190 Q230 220 208 330',fill:'none',stroke:'#f2a0b8','stroke-width':'8','stroke-linecap':'round'},g);el('path',{d:'M96 190 Q50 220 72 330',fill:'none',stroke:'#f2a0b8','stroke-width':'8','stroke-linecap':'round'},g);
el('ellipse',{cx:'214',cy:'240',rx:'22',ry:'13',fill:'#e9d8a6',stroke:'#8a6a4a','stroke-width':'2'},g);for(var j=0;j<4;j++)el('circle',{cx:String(204+j*7),cy:'240',r:'2',fill:'#8a6a4a'},g);},
piano:function(g,c){el('polygon',{points:'120,166 140,178 120,190',fill:'#1f1a3a'},g);el('polygon',{points:'160,166 140,178 160,190',fill:'#1f1a3a'},g);
el('rect',{x:'40',y:'312',width:'200',height:'40',fill:'#ffffff',stroke:'#333','stroke-width':'2'},g);for(var k=1;k<8;k++)el('line',{x1:String(40+k*25),y1:'312',x2:String(40+k*25),y2:'352',stroke:'#333','stroke-width':'1'},g);for(var m=0;m<7;m++)if(m!==2&&m!==6)el('rect',{x:String(40+m*25+17),y:'312',width:'16',height:'24',fill:'#1f1a3a'},g);}};
function sel(n){return document.querySelector('input[name='+n+']:checked').value;}
function draw(){var gem=sel('gem'),pid=sel('persona'),p=P.filter(function(x){return x.id===pid;})[0],c=gemcol[gem];clear(fig);el('rect',{x:'0',y:'0',width:'280',height:'380',rx:'14',fill:'#ece6f8'},fig);var g=el('g',{'data-gem':gem,'data-persona':pid},fig);body(g,c);DRAW[pid](g,c);
var l=$('llm');if(l.getAttribute('data-for')!==pid){l.value=p.llm;l.setAttribute('data-for',pid);}
var name=LLM.filter(function(x){return x.id===l.value;})[0].name;
$('card').textContent=p.type+'('+p.genre+' / '+p.instrument+')。声の調子: '+p.tone+'。衣装: '+p.costume+'。ひとこと: 「'+p.line.replace(/。$/,'')+'」。LLM の入口(遊びの割り当て): '+name+'。鍵は利用者が持ち、ここでは接続しません。';}
document.querySelectorAll('input[name=gem],input[name=persona]').forEach(function(i){i.addEventListener('change',draw);});$('llm').addEventListener('change',draw);draw();})();"""


def _js():
    gems = [{"id": i, "name": n, "color": c} for i, n, c in GEMS]
    llm = [{"id": i, "name": n} for i, n in LLMS]
    pers = [{k: v for k, v in p.items()} for p in PERSONAS]
    return JS_TEMPLATE.replace("@@GEMS@@", json.dumps(gems, ensure_ascii=False, separators=(",", ":"))).replace("@@P@@", json.dumps(pers, ensure_ascii=False, separators=(",", ":"))).replace("@@LLM@@", json.dumps(llm, ensure_ascii=False, separators=(",", ":")))


JS = _js()


def build_html():
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    gem = "".join('<label><input type="radio" name="gem" value="%s"%s>%s</label>' % (i, " checked" if i == "red" else "", n) for i, n, _ in GEMS)
    per = "".join('<label><input type="radio" name="persona" value="%s"%s>%s</label>' % (p["id"], " checked" if p["id"] == "guitar" else "", p["instrument"]) for p in PERSONAS)
    llm = "".join('<option value="%s">%s</option>' % (i, n) for i, n in LLMS)
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>音楽ペルソナと衣装(デモ)</title>\n<style>%s</style></head>\n'
            '<body><h1>音楽ペルソナと衣装</h1><p class="demo">これはデモです。遊びの割り当てで、実際のモデルの性質を示すものではありません。鍵は入力せず、どこにも接続しません。</p>\n'
            '<figure><svg id="fig" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 280 380" width="280" height="380" role="img" aria-label="persona costume preview (fiction)"><title>Persona costume preview (fiction, code-drawn)</title></svg></figure>\n'
            '<fieldset><legend>着る gem</legend>%s</fieldset><fieldset><legend>楽器(ジャンル)</legend>%s</fieldset><fieldset><legend>LLM の入口(遊びの割り当て)</legend><select id="llm">%s</select></fieldset>\n'
            '<p id="card" role="status"></p><p class="rest">休んでもかまいません。</p>\n<script>%s</script></body></html>\n') % (csp, CSS, gem, per, llm, JS)


def check(s, html):
    if s.get("format") != "music-personas/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional music-personas/1")
    for needle in ("FICTIONAL", "code-drawn", "playful pairing", "no claim about any model", "no key", "not connected", "offered to all five gems", "no text input"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if [g["id"] for g in s["gems"]] != [g[0] for g in GEMS] or s["offered_to"] != "all five gems" or s["default_wearer"] != "red":
        raise ValueError("offered to all five gems, gemRed first")
    if [l["id"] for l in s["llm_entrances"]] != [l[0] for l in LLMS] or any(l["auth"] != "user-held (not connected, no key here)" for l in s["llm_entrances"]) or s["llm_entrances"][0]["source"] != "play/ch7_api_plan.json":
        raise ValueError("the five LLM entrances of the chapter 7 plan, keys user-held, not connected")
    ps = s["personas"]
    if [p["id"] for p in ps] != [p["id"] for p in PERSONAS] or [p["instrument"] for p in ps][:4] != ["ギター", "マイク", "二胡", "オカリナ"] or [p["genre"] for p in ps][:4] != ["ロック", "ヒップホップ", "劇の音楽", "アニメ・ファンタジー"]:
        raise ValueError("guitar, microphone, erhu and ocarina first, as asked, then the piano")
    if sorted(p["llm_pair"] for p in ps) != sorted(l[0] for l in LLMS) or s["pairing"]["arbitrary"] is not True or s["pairing"]["claims_about_models"] is not False or s["pairing"]["owner_can_reassign"] is not True:
        raise ValueError("each LLM entrance is paired once, arbitrarily, and the owner can reassign it")
    for p, q in zip(ps, PERSONAS):
        if (p["type"], p["tone"], p["costume"], p["sample_line"], p["llm_pair"]) != (q["type"], q["tone"], q["costume"], q["line"], q["llm"]) or not 1 <= len(p["sample_line"]) <= 60 or p["drawn_by"] != "code":
            raise ValueError("the spec matches the page and every line is short")
    if len(s["guards"]) != 7:
        raise ValueError("seven guards")
    blob = json.dumps({k: v for k, v in s.items() if k not in ("note", "guards")}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "必ず", "最強", "一番優れ", "より賢い", "より高性能", "住所", "メール", "@", "sk-"):
        if w in blob:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "script-src '%s'" % _h(js) not in csp or not csp.startswith("default-src 'none'"):
        raise ValueError("the policy pins the style and the script by hash")
    if re.search(r'<input[^>]*type="(text|email|tel|password|number|search|url|file)"', html) or "<textarea" in html or "<form" in html:
        raise ValueError("no text input")
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "new Function", "sendBeacon", "indexedDB", "setInterval", "setTimeout", "href=", "<image", "<canvas"):
        if bad in html.replace("http://www.w3.org/2000/svg", ""):
            raise ValueError("forbidden in the page: " + bad)
    if "これはデモです" not in html or "鍵は入力せず、どこにも接続しません" not in html or "休んでもかまいません" not in html:
        raise ValueError("the page says it is a demo, takes no key, connects nowhere, and a rest is fine")
    return True


if __name__ == "__main__":
    (HERE / "play/music_personas.html").write_text(build_html(), encoding="utf-8")
    print("wrote play/music_personas.html")
