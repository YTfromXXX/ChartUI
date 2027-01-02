#!/usr/bin/env python3
"""Front-end design sheets for the Sonnet Browser: four screens in one page (play/front_end_sheets.html) and their spec (play/front_end_sheets.json).
 * search: the navy header with a '(item):(value)' slot and an orange body, after the owner's header sheet (only its COLOURS and slot structure are used; the sheet is not stored or copied).
 * news: what the nurse chooses to show, as NEWS feedback and weather news, all invented DEMO items (nothing is fetched).
 * tarot: a loose-leaf sheet (pale blue, a pink margin line, binder holes) on which three of the sixteen 12-qubit cards are chosen for three positions.
 * castle: a loose-leaf sheet with a castle of empty card slots (the rules are the owner's to give).
The loose-leaf look is redrawn in code from FEATURES READ IN WORDS from the owner's third-party building photo; that photo is not stored or copied. Strict CSP (style and script pinned by hash), no network, no storage, no innerHTML, exactly one text box. Deterministic. Standard library only.

  python deck/front_end_sheets.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
PALETTE = {"navy": "#00195E", "orange": "#F58242", "sky": "#7BBDFF", "paper": "#DCEBFF", "margin_pink": "#F0A6C4", "white": "#FFFFFF"}


def lum(hexcol):
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return round((la + 0.05) / (lb + 0.05), 2)


PAIRS = [("white", "navy", "header text"), ("navy", "orange", "search body text"), ("navy", "paper", "loose-leaf text"), ("navy", "white", "cards and panels"), ("navy", "sky", "card face")]


def cards():
    out = []
    for i in range(16):
        d = json.loads((HERE / ("play/qcard12/qcard12_%02d.json" % i)).read_text(encoding="utf-8"))
        p = d["simulated"]["spin_distribution_256"]
        k = max(range(256), key=lambda j: (p[j], -j))
        out.append(["".join(str(k >> b & 1) for b in range(8)), round(p[k], 4)])
    return out


CSS = """
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:#00195E;color:#00195E;font-family:system-ui,-apple-system,"Hiragino Sans","Yu Gothic",sans-serif;line-height:1.6}
main{max-width:480px;margin:0 auto}
main>section{display:none}main>section:target{display:block}main:not(:has(:target))>#search{display:block}
.bar{background:#00195E;color:#fff;padding:14px 16px 6px}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
.brand{font-size:24px;font-weight:800;letter-spacing:.02em}
.slot{font-size:15px;letter-spacing:.04em}
nav{display:flex;gap:6px;flex-wrap:wrap;padding:8px 0 10px}
nav a{color:#fff;text-decoration:none;border:1px solid #fff;border-radius:999px;padding:6px 12px;font-size:14px}
nav a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #F58242;outline-offset:2px}
nav a.here{background:#fff;color:#00195E}
.body{padding:18px 16px 28px;min-height:70vh}
.orange{background:#F58242}
.sheet{background-color:#DCEBFF;background-image:radial-gradient(circle at 16px 70px,#fff 8px,#00195E 9px,transparent 10px),radial-gradient(circle at 16px 210px,#fff 8px,#00195E 9px,transparent 10px),radial-gradient(circle at 16px 350px,#fff 8px,#00195E 9px,transparent 10px),linear-gradient(to right,transparent 52px,#F0A6C4 52px,#F0A6C4 54px,transparent 54px),repeating-linear-gradient(to bottom,transparent 0,transparent 27px,#B9D3F7 27px,#B9D3F7 28px);padding-left:66px}
h2{font-size:20px;margin:0 0 6px}p,li{font-size:15px}
.demo{display:inline-block;font-size:12px;font-weight:700;border:1px solid #00195E;border-radius:4px;padding:0 6px;margin-right:6px;background:#fff}
.panel{background:#fff;border-radius:10px;padding:12px 14px;margin:10px 0}
.panel ul{margin:6px 0 0;padding-left:18px}
input[type=text]{width:100%;font-size:17px;padding:10px 12px;border:2px solid #00195E;border-radius:8px;background:#fff;color:#00195E}
button{font-size:15px;color:#fff;background:#00195E;border:2px solid #00195E;border-radius:999px;padding:9px 18px;margin:8px 8px 0 0;cursor:pointer}
button.ghost{background:#fff;color:#00195E}
#msg{min-height:3em;font-weight:600}
#grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:12px 0}
.card{background:#fff;color:#00195E;border:2px solid #00195E;border-radius:8px;padding:4px;margin:0;display:flex;flex-direction:column;align-items:center;font-size:13px}
.card[aria-pressed=true]{background:#00195E;color:#fff}
.card svg{display:block;max-width:100%;height:auto}
#spread div{background:#fff;border-radius:8px;padding:8px 12px;margin:6px 0;font-size:15px}
svg.castle{width:100%;height:auto;display:block;margin:8px 0}
.rest{font-size:14px}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

JS_TEMPLATE = """(function(){
var CARDS=@@CARDS@@,POS=['きっかけ','いま','つぎ'],NS='http://www.w3.org/2000/svg',sel=[];
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function pad(i){return (i<10?'0':'')+i;}
function back(){var s=el('svg',{viewBox:'0 0 60 90',width:'54',height:'81','aria-hidden':'true'});el('rect',{x:'2',y:'2',width:'56',height:'86',rx:'6',fill:'#DCEBFF',stroke:'#00195E','stroke-width':'2'},s);el('path',{d:'M14 72 V42 a16 16 0 0 1 32 0 V72 Z',fill:'#7BBDFF',stroke:'#00195E','stroke-width':'1.5'},s);for(var i=0;i<8;i++){var a=i*Math.PI/4;el('line',{x1:30+Math.cos(a)*5,y1:24+Math.sin(a)*5,x2:30+Math.cos(a)*11,y2:24+Math.sin(a)*11,stroke:'#00195E','stroke-width':'1'},s);}return s;}
var grid=document.getElementById('grid'),out=document.getElementById('spread'),btns=[];
function render(){btns.forEach(function(b,i){b.setAttribute('aria-pressed',sel.indexOf(i)>=0?'true':'false');});
while(out.firstChild)out.removeChild(out.firstChild);
POS.forEach(function(p,k){var d=document.createElement('div');d.textContent=sel[k]===undefined?p+': (まだ選んでいません)':p+': カード '+pad(sel[k])+' ― いちばん出やすい並び '+CARDS[sel[k]][0]+'(確率 '+CARDS[sel[k]][1]+')';out.appendChild(d);});}
CARDS.forEach(function(c,i){var b=document.createElement('button');b.type='button';b.className='card';b.setAttribute('aria-label','カード '+pad(i));b.appendChild(back());var t=document.createElement('span');t.textContent=pad(i);b.appendChild(t);
b.addEventListener('click',function(){var at=sel.indexOf(i);if(at>=0)sel.splice(at,1);else if(sel.length<3)sel.push(i);render();});grid.appendChild(b);btns.push(b);});
document.getElementById('reset').addEventListener('click',function(){sel=[];render();});
document.getElementById('go').addEventListener('click',function(){var q=document.getElementById('q').value.trim();document.getElementById('msg').textContent=q?'「'+q+'」は、この画面の中だけで使います。検索エンジンは、まだ決まっていません(デモ)。':'ことばを入れてください。';});
render();})();"""


def js():
    return JS_TEMPLATE.replace("@@CARDS@@", json.dumps(cards(), separators=(",", ":")))


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


def castle_svg():
    o = ['<svg class="castle" viewBox="0 0 400 260" role="img" aria-label="城の形の、空の札の置き場。札は12か所と、4つの土台の置き場。"><title>castle of empty card slots</title><rect x="0" y="0" width="400" height="260" fill="#FFFFFF"/>']
    for t in range(4):
        x = 16 + t * 94
        o.append('<rect x="%d" y="40" width="80" height="170" fill="#DCEBFF" stroke="#00195E" stroke-width="2"/>' % x)
        for m in range(4):
            o.append('<rect x="%d" y="28" width="14" height="14" fill="#DCEBFF" stroke="#00195E" stroke-width="2"/>' % (x + m * 22 - (0 if m < 3 else 4)))
        for s in range(3):
            o.append('<rect x="%d" y="%d" width="56" height="40" rx="6" fill="#FFFFFF" stroke="#00195E" stroke-width="2" stroke-dasharray="5 4"/>' % (x + 12, 52 + s * 50))
    o.append('<rect x="8" y="212" width="384" height="8" fill="#00195E"/>')
    for f in range(4):
        o.append('<rect x="%d" y="226" width="60" height="28" rx="5" fill="#FFFFFF" stroke="#F58242" stroke-width="2.5"/>' % (40 + f * 80))
    o.append('<text x="200" y="18" text-anchor="middle" font-size="13" fill="#00195E">札の置き場(ルールは、あなたが決めます)</text></svg>')
    return "".join(o)


def weather_svg():
    return ('<svg viewBox="0 0 120 70" width="120" height="70" role="img" aria-label="デモの天気の絵: 雲と、のぞく太陽"><title>demo weather: cloud and sun</title><circle cx="80" cy="26" r="16" fill="#F58242"/><ellipse cx="50" cy="44" rx="30" ry="16" fill="#FFFFFF" stroke="#00195E" stroke-width="2"/><ellipse cx="36" cy="38" rx="16" ry="12" fill="#FFFFFF" stroke="#00195E" stroke-width="2"/><ellipse cx="62" cy="36" rx="18" ry="13" fill="#FFFFFF" stroke="#00195E" stroke-width="2"/><ellipse cx="50" cy="46" rx="28" ry="12" fill="#FFFFFF"/></svg>')


def nav(here):
    items = [("search", "検索"), ("news", "ナースの出力"), ("tarot", "タロット"), ("castle", "ソリティアキャッスル")]
    return "<nav aria-label=\"画面\">" + "".join('<a href="#%s"%s>%s</a>' % (i, ' class="here" aria-current="page"' if i == here else "", n) for i, n in items) + "</nav>"


def head(here, slot):
    return '<header class="bar"><div class="top"><span class="brand">Sonnet Browser</span><span class="slot">%s</span></div>%s</header>' % (slot, nav(here))


def build_html(spec):
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(js()))
    news = "".join('<li><span class="demo">DEMO</span><span class="demo">想像</span>%s</li>' % t for t in spec["demo_items"]["news"])
    body = (
        '<main>'
        '<section id="search" aria-labelledby="h-search">' + head("search", "(モード):(検索)") +
        '<div class="body orange"><h2 id="h-search">ことばで探す</h2><p>探したいことを、短いことばで入れてください。</p>'
        '<label for="q">検索のことば(60字まで)</label><input id="q" type="text" maxlength="60" autocomplete="off"><button id="go" type="button">探す(デモ)</button>'
        '<p id="msg" role="status"></p><div class="panel"><strong>検索エンジン</strong><ul><li>候補 A(未決)</li><li>候補 B(未決)</li><li>候補 C(未決)</li></ul></div><p class="rest">休んでもかまいません。</p></div></section>'
        '<section id="news" aria-labelledby="h-news">' + head("news", "(ナース):(選ぶ)") +
        '<div class="body sheet"><h2 id="h-news">ナースが選ぶ出力</h2><p>どれも、創作のデモです。ネットからは、取っていません。</p>'
        '<div class="panel"><strong>NEWS フィードバック</strong><ul>' + news + '</ul></div>'
        '<div class="panel"><strong>weather news</strong><p><span class="demo">DEMO</span>' + spec["demo_items"]["weather"] + '</p>' + weather_svg() + '</div>'
        '<div class="panel"><strong>ナースのひとこと</strong><p><span class="demo">DEMO</span>' + spec["demo_items"]["nurse_line"] + '</p></div><p class="rest">休んでもかまいません。</p></div></section>'
        '<section id="tarot" aria-labelledby="h-tarot">' + head("tarot", "(タロット):(3枚)") +
        '<div class="body sheet"><h2 id="h-tarot">3枚を選ぶ</h2><p>16枚の12量子ビットのカードから、3枚を選びます(きっかけ・いま・つぎ)。娯楽で、助言ではありません。</p>'
        '<div id="grid"></div><div id="spread" aria-live="polite"></div><button id="reset" type="button" class="ghost">選びなおす</button><p class="rest">並びの読み方: 蛇ABCD、木ABCD の順。休んでもかまいません。</p></div></section>'
        '<section id="castle" aria-labelledby="h-castle">' + head("castle", "(城):(空)") +
        '<div class="body sheet"><h2 id="h-castle">ソリティアキャッスル</h2><p>城の形の、空の札の置き場です。遊び方は、まだありません。</p>' + castle_svg() + '<p class="rest">休んでもかまいません。</p></div></section>'
        '</main>')
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>Sonnet Browser のデザインシート(デモ)</title>\n<style>%s</style></head>\n<body>%s\n<script>%s</script></body></html>\n') % (csp, CSS, body, js())


def build_spec():
    return {"format": "front-end-sheets/1", "isProvisional": True,
            "note": "A FICTIONAL front-end design demo. The owner's header sheet is not stored or copied: only its colours and its '(item):(value)' slot structure are used. The loose-leaf look is redrawn in code from features read in words from a third-party building photo, which is not stored or copied. The news and weather are invented DEMO items and nothing is fetched. The tarot is entertainment, not advice, and the castle has empty slots only. Nothing is typed into storage or sent. No pressure.",
            "palette": PALETTE, "palette_source": "colours read from the owner's header sheet (navy, orange) and loose-leaf sheet (sky blue); the pink margin line and the paper tint are our own choices",
            "owner_sheets": {"header_sheet": {"stored": False, "copied": False, "used": ["colours", "the '(item):(value)' slot"], "logo_image_used": False, "logo_text_typed_ourselves": "Sonnet Browser"},
                             "loose_leaf_sheet": {"stored": False, "copied": False, "third_party_photo": True, "redrawn_in_code": True, "features_read_in_words": ["淡い青みの、白い装飾的な建物", "アーチの窓", "放射状の飾り", "レースのような曲線", "縦の桃色の線(ルーズリーフの余白線)"]}},
            "screens": [{"id": "search", "look": "navy header + orange body", "text_boxes": 1}, {"id": "news", "look": "loose-leaf", "content": "NEWS feedback and weather news, DEMO only"}, {"id": "tarot", "look": "loose-leaf", "content": "pick 3 of 16 cards for 3 positions"}, {"id": "castle", "look": "loose-leaf", "content": "castle of empty slots; rules undecided"}],
            "demo_items": {"news": ["静かな検索が、今日の話題になりました(創作)", "棚の空の札が、ひとつ埋まりました(創作)", "紅が、新しい髪型の練習を始めました(創作)"], "weather": "曇りのち晴れ。最高 18 度、最低 9 度(創作)", "nurse_line": "曇りは、拭けば晴れます。見えないものは、拭けません(創作)"},
            "contrast": [{"fg": a, "bg": b, "use": u, "ratio": contrast(PALETTE[a], PALETTE[b])} for a, b, u in PAIRS],
            "tarot": {"deck": "the 16 qcard12 cards", "positions": ["きっかけ", "いま", "つぎ"], "max_selected": 3, "entertainment_only": True, "advice": False, "cards": cards()},
            "castle": {"towers": 4, "slots_per_tower": 3, "foundations": 4, "rules": "undecided, the owner's to give"},
            "preview": "play/front_end_sheets.html"}


def check(s, html):
    if s.get("format") != "front-end-sheets/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional front-end-sheets/1")
    for needle in ("FICTIONAL", "not stored or copied", "colours", "third-party", "invented DEMO", "entertainment, not advice", "No pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    o = s["owner_sheets"]
    if o["header_sheet"]["stored"] is not False or o["header_sheet"]["copied"] is not False or o["header_sheet"]["logo_image_used"] is not False or o["loose_leaf_sheet"]["stored"] is not False or o["loose_leaf_sheet"]["copied"] is not False or o["loose_leaf_sheet"]["redrawn_in_code"] is not True:
        raise ValueError("the owner's sheets are neither stored nor copied")
    if any(c["ratio"] < 4.5 for c in s["contrast"]) or [c["ratio"] for c in s["contrast"]] != [contrast(PALETTE[c["fg"]], PALETTE[c["bg"]]) for c in s["contrast"]]:
        raise ValueError("every text and background pair must reach a contrast of 4.5")
    t = s["tarot"]
    if t["cards"] != cards() or t["max_selected"] != 3 or t["entertainment_only"] is not True or t["advice"] is not False or len(t["positions"]) != 3:
        raise ValueError("tarot: sixteen cards recomputed, three positions, entertainment only")
    if s["castle"]["rules"] != "undecided, the owner's to give":
        raise ValueError("the castle has empty slots only")
    blob = json.dumps({k: v for k, v in s.items() if k != "note"}, ensure_ascii=False)
    for w in ("今すぐ", "限定", "残りわずか", "催促", "お会計", "IBM", "治る", "診断", "https://"):
        if w in blob or w in html:
            raise ValueError("banned wording: " + w)
    if re.search(r"[\w.+-]+@[\w-]+\.", blob + html):
        raise ValueError("an address-like text")
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    jsx = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "script-src '%s'" % _h(jsx) not in csp or not csp.startswith("default-src 'none'"):
        raise ValueError("style and script are pinned by hash")
    if re.findall(r'<input[^>]*type="([a-z]+)"', html) != ["text"] or 'maxlength="60"' in html is False or "<textarea" in html or "<form" in html or 'style="' in html or "<img" in html or "<image" in html:
        raise ValueError("exactly one text box, no form, no style attribute, no picture")
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "new Function", "sendBeacon", "indexedDB", "setInterval", "setTimeout", "http://", "https://"):
        if bad in html.replace("http://www.w3.org/2000/svg", ""):
            raise ValueError("forbidden: " + bad)
    hrefs = re.findall(r'href="([^"]*)"', html)
    if not hrefs or any(not h.startswith("#") for h in hrefs):
        raise ValueError("only in-page links")
    for sid in ("search", "news", "tarot", "castle"):
        if 'id="%s"' % sid not in html:
            raise ValueError("missing screen " + sid)
    if html.count("休んでもかまいません") < 4 or html.count("DEMO") < 5 or "娯楽で、助言ではありません" not in html:
        raise ValueError("rest lines on every screen, DEMO labels, and the tarot is entertainment")
    return True


if __name__ == "__main__":
    spec = build_spec()
    html = build_html(spec)
    check(spec, html)
    (HERE / "play/front_end_sheets.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "play/front_end_sheets.html").write_text(html, encoding="utf-8")
    print("wrote play/front_end_sheets.json and .html")
