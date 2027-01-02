#!/usr/bin/env python3
"""gemRed's shop interior, the wig she wears, a wig simulator with the two base forms read from the owner's cards 1 and 3, the beauty curriculum built on them, and the 'persona-type' search rules (a FICTIONAL demo).
Builds play/red_shop_lab.html (one file, strict CSP, no network, no storage, one short text box) and checks play/red_shop_lab.json. The query parser here is the reference: the page's JS must agree with it. Deterministic; standard library only.

  python deck/red_shop_lab.py"""
import base64
import hashlib
import json
import pathlib
import re
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent.parent
MAX_QUERY = 60
COLORS = [("ピンク", 335), ("水色", 190), ("オレンジ", 25), ("紫", 270), ("赤", 355), ("青", 215), ("緑", 140), ("黄", 50), ("金", 45)]
UP = ["ツノ", "立ち上が", "高く", "上に"]
SIDE = ["流れ", "なびか", "横に", "スイープ", "片側"]
BUN_TWO = ["二つ", "2つ", "ふたつ", "ツイン", "左右", "両側", "ふたご"]
BUN_ONE = ["一つ", "1つ", "ひとつ", "ワン"]
POS_TOP = ["てっぺん", "高い位置", "ハイ", "頭の上", "上の方"]
POS_SIDE = ["サイド", "耳", "横", "両"]
POS_BACK = ["うなじ", "後ろ", "低い", "ロー"]
BIG = ["大きく", "大きめ", "ボリューム"]
SMALL = ["小さく", "小さめ", "控えめ"]
DEFAULT_WIG = {"shape": 1, "bun_count": 0, "bun_pos": "top", "hue1": 355, "hue3": 335, "size": 100}
PRESETS = {
    "r1": {"shape": 1, "bun_count": 0, "bun_pos": "top", "hue1": 150, "hue3": 170, "size": 100},
    "r2": {"shape": 1, "bun_count": 1, "bun_pos": "top", "hue1": 355, "hue3": 25, "size": 100},
    "r3": {"shape": 3, "bun_count": 0, "bun_pos": "top", "hue1": 215, "hue3": 190, "size": 100},
}


def _first(q, words):
    hits = [(q.index(w), w) for w in words if w in q]
    return min(hits)[0] if hits else None


def parse(query):
    """Read a persona-type search such as 「…」のようなお団子ヘアーに改造して. The persona name is only a LABEL: its look is never used; only attributes put in words change the wig."""
    q = unicodedata.normalize("NFKC", query).strip()
    if not q:
        return {"ok": False, "label": None, "changes": {}, "ask": ["ことばを入れてください"], "likeness_used": False}
    if len(q) > MAX_QUERY:
        return {"ok": False, "label": None, "changes": {}, "ask": ["%d字までにしてください" % MAX_QUERY], "likeness_used": False}
    label = None
    m = re.search(r"[「『](.{1,30}?)[」』]", q)
    if m:
        label = m.group(1).strip()
    else:
        m = re.match(r"(.{1,20}?)(のような|みたいな|風の)", q)
        if m:
            label = m.group(1).strip()
    body = re.sub(r"[「『].{1,30}?[」』]", "", q) if label and m and q[m.start()] in "「『" else q
    ch = {}
    iu, isd = _first(body, UP), _first(body, SIDE)
    if iu is not None or isd is not None:
        ch["shape"] = 1 if (isd is None or (iu is not None and iu < isd)) else 3
    if "団子" in body:
        two, one = _first(body, BUN_TWO), _first(body, BUN_ONE)
        ch["bun_count"] = 2 if (two is not None and (one is None or two < one)) else 1
        i = body.index("団子")
        rest = body[max(0, i - 10):i + 14].replace("お団子", "").replace("団子", "")                    # only the words near the bun decide its position
        pos = [(i, n) for i, n in ((_first(rest, POS_TOP), "top"), (_first(rest, POS_SIDE), "side"), (_first(rest, POS_BACK), "back")) if i is not None]
        ch["bun_pos"] = min(pos)[1] if pos else ("side" if ch["bun_count"] == 2 else "top")
    found = sorted((body.index(n), h) for n, h in COLORS if n in body)
    if found:
        ch["hue1"] = found[0][1]
        if len(found) > 1:
            ch["hue3"] = found[1][1]
    b, s = _first(body, BIG), _first(body, SMALL)
    if b is not None or s is not None:
        ch["size"] = 115 if (s is None or (b is not None and b < s)) else 85
    ask = [] if ch else ["お団子の数や位置、色、形(上へ/横へ)を、言葉で教えてください。名前の見た目は、使いません"]
    return {"ok": bool(ch), "label": label, "changes": ch, "ask": ask, "likeness_used": False}


def apply(state, changes):
    st = dict(state)
    st.update(changes)
    if "size" in changes:
        st["size"] = max(70, min(130, changes["size"]))
    return st


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


CSS = """
:root{color-scheme:light}
body{margin:0;background:#fbeeea;color:#2b2350;font-family:system-ui,sans-serif;padding:12px;display:flex;flex-direction:column;align-items:center}
h1{font-size:18px;margin:4px 0}h2{font-size:15px;margin:10px 0 4px}
.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;margin:4px 0;max-width:480px}
figure{margin:0}svg{max-width:96vw;height:auto;border-radius:12px}
fieldset{border:1px solid #d49a90;border-radius:8px;margin:6px 0;padding:6px 10px;max-width:460px;background:#fff8f6}
legend{font-size:13px}label{font-size:14px;margin-right:10px;white-space:nowrap}
input[type=range]{width:180px;vertical-align:middle}input[type=text]{font-size:15px;width:94%;max-width:420px;padding:6px 8px;border:1px solid #9c2f24;border-radius:8px}
button{background:#7b2118;color:#fff4f1;border:1px solid #c0392b;border-radius:999px;padding:8px 16px;font-size:14px;cursor:pointer;margin:4px 6px 4px 0}
button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #2b2350}
#say{font-size:14px;min-height:2.6em;max-width:460px}
ol{max-width:460px;font-size:14px;padding-left:22px}li{margin:3px 0}
.rest{font-size:13px}
"""

JS_TEMPLATE = """(function(){
/*parse-begin*/
var COLORS=@@COLORS@@,UP=@@UP@@,SIDE=@@SIDE@@,TWO=@@TWO@@,ONE=@@ONE@@,PT=@@PT@@,PS=@@PS@@,PB=@@PB@@,BIG=@@BIG@@,SMALL=@@SMALL@@,MAXQ=@@MAXQ@@;
function first(q,ws){var b=-1;ws.forEach(function(w){var i=q.indexOf(w);if(i>=0&&(b<0||i<b))b=i;});return b<0?null:b;}
function parse(query){var q=query.normalize('NFKC').trim();if(!q)return{ok:false,label:null,changes:{},ask:['ことばを入れてください'],likeness_used:false};
if(q.length>MAXQ)return{ok:false,label:null,changes:{},ask:[MAXQ+'字までにしてください'],likeness_used:false};
var label=null,m=q.match(/[「『](.{1,30}?)[」』]/),br=false;if(m){label=m[1].trim();br=true;}else{m=q.match(/^(.{1,20}?)(のような|みたいな|風の)/);if(m)label=m[1].trim();}
var body=(label&&br)?q.replace(/[「『].{1,30}?[」』]/,''):q,ch={};
var iu=first(body,UP),is=first(body,SIDE);if(iu!==null||is!==null)ch.shape=(is===null||(iu!==null&&iu<is))?1:3;
if(body.indexOf('団子')>=0){var two=first(body,TWO),one=first(body,ONE);ch.bun_count=(two!==null&&(one===null||two<one))?2:1;var bi=body.indexOf('団子'),rest=body.substring(Math.max(0,bi-10),bi+14).split('お団子').join('').split('団子').join('');
var pos=[[first(rest,PT),'top'],[first(rest,PS),'side'],[first(rest,PB),'back']].filter(function(x){return x[0]!==null;});
if(pos.length){pos.sort(function(a,b){return a[0]-b[0];});ch.bun_pos=pos[0][1];}else ch.bun_pos=ch.bun_count===2?'side':'top';}
var fd=[];COLORS.forEach(function(c){var i=body.indexOf(c[0]);if(i>=0)fd.push([i,c[1]]);});fd.sort(function(a,b){return a[0]-b[0];});
if(fd.length){ch.hue1=fd[0][1];if(fd.length>1)ch.hue3=fd[1][1];}
var b=first(body,BIG),s=first(body,SMALL);if(b!==null||s!==null)ch.size=(s===null||(b!==null&&b<s))?115:85;
var keys=Object.keys(ch);return{ok:keys.length>0,label:label,changes:ch,ask:keys.length?[]:['お団子の数や位置、色、形(上へ/横へ)を、言葉で教えてください。名前の見た目は、使いません'],likeness_used:false};}
function apply(state,ch){var st={};for(var k in state)st[k]=state[k];for(var j in ch)st[j]=ch[j];if('size' in ch)st.size=Math.max(70,Math.min(130,ch.size));return st;}
/*parse-end*/
var NS='http://www.w3.org/2000/svg',$=function(i){return document.getElementById(i);};
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function clear(g){while(g.firstChild)g.removeChild(g.firstChild);}
var PRESETS=@@PRESETS@@;
var state=@@DEFAULT@@,wig=$('wig'),say=$('say');
function defs(g){var d=el('defs',{},g),a=el('linearGradient',{id:'g1',x1:'0',y1:'0',x2:'0',y2:'1'},d);el('stop',{offset:'0','stop-color':'hsl('+state.hue1+',78%,64%)'},a);el('stop',{offset:'1','stop-color':'hsl('+state.hue1+',66%,28%)'},a);
var b=el('linearGradient',{id:'g3',x1:'0',y1:'0',x2:'1',y2:'0'},d);el('stop',{offset:'0','stop-color':'hsl('+state.hue3+',80%,58%)','stop-opacity':'0.85'},b);el('stop',{offset:'1','stop-color':'hsl('+state.hue3+',70%,32%)','stop-opacity':'0.1'},b);}
function coil(g,x,y,dx){var d='M'+x+' '+y+' C'+(x+dx*10)+' '+(y-26)+' '+(x-dx*12)+' '+(y-40)+' '+(x+dx*4)+' '+(y-58)+' S'+(x+dx*14)+' '+(y-86)+' '+(x-dx*2)+' '+(y-96);['url(#g1)','url(#g3)'].forEach(function(f,i){el('path',{d:d,fill:'none',stroke:f,'stroke-width':i?'6':'10','stroke-linecap':'round',opacity:i?'0.55':'1'},g);});}
function sweep(g,k){var y=-36+k*12,d='M34 '+y+' C8 '+(y-30)+' -40 '+(y-22)+' -78 '+(y+30+k*6);['url(#g1)','url(#g3)'].forEach(function(f,i){el('path',{d:d,fill:'none',stroke:f,'stroke-width':i?'5':'9','stroke-linecap':'round',opacity:i?'0.55':'1'},g);});}
function bun(g,x,y){el('circle',{cx:x,cy:y,r:'17',fill:'url(#g1)'},g);el('circle',{cx:x,cy:y,r:'17',fill:'url(#g3)',opacity:'0.45'},g);el('path',{d:'M'+(x-9)+' '+y+' a9 9 0 1 1 9 9',fill:'none',stroke:'rgba(255,255,255,0.5)','stroke-width':'2'},g);}
function draw(){clear(wig);var g=el('g',{transform:'translate(240 158) scale('+(state.size/100)+')','data-shape':String(state.shape),'data-buns':String(state.bun_count),'data-pos':state.bun_pos,'data-hue1':String(state.hue1),'data-hue3':String(state.hue3)},wig);defs(g);
el('ellipse',{cx:'0',cy:'-8',rx:'38',ry:'34',fill:'url(#g1)'},g);el('ellipse',{cx:'0',cy:'-8',rx:'38',ry:'34',fill:'url(#g3)',opacity:'0.45'},g);
if(state.shape===1){[-2,-1,0,1,2].forEach(function(k){coil(g,k*14,-34,k<0?-1:1);});}else{[0,1,2,3].forEach(function(k){sweep(g,k);});}
if(state.bun_count>0){var pts={top:state.bun_count===2?[[-22,-62],[22,-62]]:[[0,-66]],side:state.bun_count===2?[[-48,-22],[48,-22]]:[[48,-22]],back:state.bun_count===2?[[-16,34],[16,34]]:[[0,34]]}[state.bun_pos];pts.forEach(function(p){bun(g,p[0],p[1]);});}}
function sync(){$('hue1').value=state.hue1;$('hue3').value=state.hue3;$('size').value=state.size;document.querySelectorAll('input[name=shape]').forEach(function(r){r.checked=(+r.value===state.shape);});document.querySelectorAll('input[name=bun]').forEach(function(r){r.checked=(+r.value===state.bun_count);});$('pos').value=state.bun_pos;}
function fromControls(){state={shape:+document.querySelector('input[name=shape]:checked').value,bun_count:+document.querySelector('input[name=bun]:checked').value,bun_pos:$('pos').value,hue1:+$('hue1').value,hue3:+$('hue3').value,size:+$('size').value};draw();}
document.querySelectorAll('input[name=shape],input[name=bun],#hue1,#hue3,#size,#pos').forEach(function(c){c.addEventListener('input',fromControls);c.addEventListener('change',fromControls);});
$('go').addEventListener('click',function(){var r=parse($('q').value);if(!r.ok){say.textContent=r.ask[0];return;}state=apply(state,r.changes);sync();draw();say.textContent=(r.label?'「'+r.label+'」は、呼び名としてだけ使います。見た目は、言葉で決めました。':'言葉で決めました。')+' 変えたところ: '+Object.keys(r.changes).join('、');});
$('reset').addEventListener('click',function(){state=@@DEFAULT@@;sync();draw();say.textContent='紅のウィッグにもどしました。';$('q').value='';});
['r1','r2','r3'].forEach(function(id,i){$('p'+id).addEventListener('click',function(){state={};for(var k in PRESETS[id])state[k]=PRESETS[id][k];sync();draw();say.textContent='札'+(i+1)+'の形にしました。';});});
var hh=(location.hash||'').replace('#','');if(PRESETS[hh]){state={};for(var k in PRESETS[hh])state[k]=PRESETS[hh][k];}
sync();draw();})();"""


def _js():
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return (JS_TEMPLATE.replace("@@COLORS@@", j([[n, h] for n, h in COLORS])).replace("@@UP@@", j(UP)).replace("@@SIDE@@", j(SIDE)).replace("@@TWO@@", j(BUN_TWO)).replace("@@ONE@@", j(BUN_ONE))
            .replace("@@PT@@", j(POS_TOP)).replace("@@PS@@", j(POS_SIDE)).replace("@@PB@@", j(POS_BACK)).replace("@@BIG@@", j(BIG)).replace("@@SMALL@@", j(SMALL)).replace("@@MAXQ@@", str(MAX_QUERY)).replace("@@DEFAULT@@", j(DEFAULT_WIG)).replace("@@PRESETS@@", j(PRESETS)))


JS = _js()


def interior():
    """The shop, drawn in code: wall, floor, a shelf of empty wig stands, a mirror, a counter with a pendant lamp. No person and no photo."""
    o = ['<rect width="480" height="400" rx="14" fill="#fbe9e6"/>', '<rect x="0" y="300" width="480" height="100" fill="#c9a88a"/><line x1="0" y1="300" x2="480" y2="300" stroke="#8a6a4a" stroke-width="3"/>',
         '<rect x="0" y="0" width="480" height="26" fill="#c0392b"/>']
    o.append('<rect x="18" y="150" width="140" height="8" fill="#8a6a4a"/>')
    for i, h in enumerate((150, 355, 215)):
        x = 42 + i * 46
        o.append('<circle cx="%d" cy="124" r="13" fill="none" stroke="#8a7a6a" stroke-width="2"/><path d="M%d 122 Q%d 100 %d 122 Q%d 114 %d 122 Z" fill="hsl(%d,55%%,40%%)"/><line x1="%d" y1="137" x2="%d" y2="150" stroke="#8a7a6a" stroke-width="2"/>' % (x, x - 13, x, x + 13, x, x - 13, h, x, x))
    o.append('<rect x="18" y="210" width="140" height="8" fill="#8a6a4a"/>')
    for i in range(3):
        x = 32 + i * 46
        o.append('<rect x="%d" y="182" width="30" height="28" rx="3" fill="#ffffff" stroke="#d49a90"/><rect x="%d" y="196" width="30" height="14" fill="#d2481c"/>' % (x, x))
    o.append('<ellipse cx="392" cy="120" rx="44" ry="62" fill="#f3efe6" stroke="#b08a2a" stroke-width="6"/><path d="M372 92 Q392 70 412 92" fill="none" stroke="#e6ded2" stroke-width="5"/>')
    o.append('<rect x="330" y="262" width="140" height="44" rx="4" fill="#7a4a3a"/><rect x="326" y="254" width="148" height="10" rx="3" fill="#a9795a"/>')
    o.append('<line x1="312" y1="26" x2="312" y2="64" stroke="#5a4032" stroke-width="2"/><path d="M286 88 Q312 56 338 88 Z" fill="#f2c94c" stroke="#b08a2a" stroke-width="2"/>')
    o.append('<path d="M206 318 Q206 214 240 198 Q274 214 274 318 Z" fill="#c0392b"/><rect x="230" y="176" width="20" height="24" fill="#f0d8c4"/><circle cx="240" cy="150" r="30" fill="#f0d8c4"/>')
    return "".join(o)


LESSONS = [
    ("l1", "シルエットを見る", 2, "札1(立ち上がる巻き)と札3(片側へ流れる形)の輪郭を、三つのことばで言う", "形の切り替え"),
    ("l2", "量と方向", 3, "方向1=上へ、方向3=横へ。大きさを変えて、見え方の違いを見比べる", "形と大きさ"),
    ("l3", "巻きのつくり", 3, "立ち上がる巻きの、本数と向きを、ことばで説明する", "形1の巻き"),
    ("l4", "流れのつくり", 3, "片側へ流れる線の、向きと重なりを、ことばで説明する", "形3の流れ"),
    ("l5", "色の置き方", 3, "方向1(根もとから毛先へ)と方向3(左から右へ)に、色を重ねる。使う色は3色まで", "色合い1と色合い3"),
    ("l6", "お団子と結い", 2, "お団子の数と位置を、ことばで決める(ペルソナ型の検索の練習)", "検索の枠とお団子"),
    ("l7", "小物との調和", 2, "飾りを足すなら、形と色を髪に合わせる(足しすぎない)", "色と形の見比べ"),
    ("l8", "確かめと振り返り", 2, "確かめてから置く。今日のウィッグを、一行で振り返る。休む", "もどすボタン"),
]


def build_html(spec):
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    controls = ('<fieldset><legend>ウィッグの形(札の1と3から読んだ形)</legend><label><input type="radio" name="shape" value="1" checked>1: 高く立ち上がる巻き</label><label><input type="radio" name="shape" value="3">3: 片側へ流れる形</label></fieldset>'
                '<fieldset><legend>色(方向1は根もとから毛先へ、方向3は左から右へ)</legend><label>色合い1 <input id="hue1" type="range" min="0" max="360" value="355"></label><br><label>色合い3 <input id="hue3" type="range" min="0" max="360" value="335"></label><br><label>大きさ <input id="size" type="range" min="70" max="130" value="100"></label></fieldset>'
                '<fieldset><legend>お団子</legend><label><input type="radio" name="bun" value="0" checked>なし</label><label><input type="radio" name="bun" value="1">1つ</label><label><input type="radio" name="bun" value="2">2つ</label> <select id="pos"><option value="top">上</option><option value="side">横</option><option value="back">後ろ</option></select></fieldset>')
    les = "".join('<li><strong>%s(%d時間・仮)</strong>: %s</li>' % (t, h, g) for _, t, h, g, _ in LESSONS)
    gems = "".join("<li>%s</li>" % g for g in spec["search_rules"]["gem_roles"].values())
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>紅の店: ウィッグの実験室(デモ)</title>\n<style>%s</style></head>\n'
            '<body><h1>紅の店: ウィッグの実験室</h1><p class="demo">これはデモです。絵はすべてコードで描いた、顔のないシルエットです。写真や実在の作品は使っていません。入れた文字は、この画面の中だけで、保存も送信もしません。</p>\n'
            '<figure><svg id="scene" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 400" width="480" height="400" role="img" aria-label="gemRed shop interior with her wig (fiction)"><title>gemRed shop interior and the wig she wears (fiction, code-drawn)</title>%s<g id="wig"></g></svg></figure>\n'
            '%s\n<fieldset><legend>メニューの札(紅の店)</legend><button id="pr1" type="button">札1の形</button><button id="pr2" type="button">札2の形</button><button id="pr3" type="button">札3の形</button></fieldset>\n<fieldset><legend>ペルソナ型の検索(ことば)</legend><label for="q">例: 「呼び名」のようなお団子ヘアーに改造して</label><br><input id="q" type="text" maxlength="%d" autocomplete="off"><br><button id="go" type="button">検索して改造(デモ)</button><button id="reset" type="button">紅のウィッグにもどす</button></fieldset>\n'
            '<p id="say" role="status"></p><h2>検索の規則(gemたちへ)</h2><ol>%s</ol><h2>美容カリキュラム講座(20時間・仮・資格ではありません)</h2><ol>%s</ol><p class="rest">休んでもかまいません。</p>\n<script>%s</script></body></html>\n') % (csp, CSS, interior(), controls, MAX_QUERY, gems, les, JS)


def check(s, html):
    if s.get("format") != "red-shop-lab/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional red-shop-lab/1")
    for needle in ("FICTIONAL", "code-drawn", "not stored", "read in words", "third-party", "never used", "only a label", "not a qualification", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    wig = s["gemRed_wig"]
    if wig != {"shape": 1, "bun_count": 0, "bun_pos": "top", "hue1": 355, "hue3": 335, "size": 100, "drawn_by": "code", "note": wig["note"]}:
        raise ValueError("gemRed's wig is the default state, code-drawn")
    sh = s["shapes"]
    if [x["id"] for x in sh] != [1, 3] or any(x["source_picture_stored"] is not False or x["copied"] is not False or x["read_by"] != "Claude, in words" for x in sh) or sh[0]["direction"] != "上へ" or sh[1]["direction"] != "横へ":
        raise ValueError("two shapes read in words from cards 1 and 3, pictures neither stored nor copied")
    if s["menu_cards"] != {"r1": PRESETS["r1"], "r2": PRESETS["r2"], "r3": PRESETS["r3"]} or any(s["menu_cards_note"] is None for _ in [0]):
        raise ValueError("the three menu cards map to the three presets")
    cr = s["color_rules"]
    if cr["direction_1"] != "根もとから毛先へ" or cr["direction_3"] != "左から右へ" or cr["max_colours"] != 3 or cr["hue_range"] != [0, 360]:
        raise ValueError("colour directions 1 and 3, at most three colours")
    cur = s["curriculum"]
    if cur["hours_total"] != 20 or [x["hours"] for x in cur["lessons"]] != [l[2] for l in LESSONS] or sum(x["hours"] for x in cur["lessons"]) != 20 or cur["qualification"] is not False or cur["real_hair_chemistry"] is not False or cur["parent_course"] != "stylist_test_course":
        raise ValueError("eight lessons summing to 20 hours, a part of the stylist test course, no qualification, no real hair chemistry")
    if [x["id"] for x in cur["lessons"]] != [l[0] for l in LESSONS] or any(len(x["goal"]) > 60 or not x["practice"] for x in cur["lessons"]):
        raise ValueError("lessons as built with short goals and a practice")
    sr = s["search_rules"]
    if sr["persona_name_is"] != "a label only" or sr["likeness_used"] is not False or sr["character_assets_used"] is not False or sr["max_query_chars"] != MAX_QUERY or sr["stored"] is not False or sr["sent"] is not False:
        raise ValueError("persona names are labels only: no likeness, no assets, nothing stored or sent")
    if list(sr["gem_roles"]) != ["red", "blue", "green", "yellow", "purple"] or sr["unknown_term"] != "POP PASS は、意味を決めず、読み飛ばす":
        raise ValueError("five gem roles and the unknown term skipped")
    for q, want in s["examples"].items():
        if parse(q) != want:
            raise ValueError("examples match the reference parser: " + q)
    if len(s["guards"]) != 8:
        raise ValueError("eight guards")
    blob = json.dumps({k: v for k, v in s.items() if k not in ("note", "guards")}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "催促", "お会計", "Regina", "レジーナ", "IBM", "@", "性的"):
        if w in blob:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "script-src '%s'" % _h(js) not in csp or not csp.startswith("default-src 'none'"):
        raise ValueError("the policy pins the style and the script by hash")
    texts = re.findall(r'<input[^>]*type="(text|email|tel|password|number|search|url|file)"', html)
    if texts != ["text"] or 'maxlength="%d"' % MAX_QUERY not in html or "<textarea" in html or "<form" in html:
        raise ValueError("exactly one short text box and no form")
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "new Function", "sendBeacon", "indexedDB", "setInterval", "setTimeout", "href=", "<image", "<canvas", "https://"):
        if bad in html.replace("http://www.w3.org/2000/svg", ""):
            raise ValueError("forbidden in the page: " + bad)
    if "これはデモです" not in html or "保存も送信もしません" not in html or "休んでもかまいません" not in html or "20時間・仮・資格ではありません" not in html:
        raise ValueError("the page says it is a demo, stores nothing, the course is no qualification, and a rest is fine")
    return True


if __name__ == "__main__":
    spec = json.loads((HERE / "play/red_shop_lab.json").read_text(encoding="utf-8"))
    (HERE / "play/red_shop_lab.html").write_text(build_html(spec), encoding="utf-8")
    print("wrote play/red_shop_lab.html")
