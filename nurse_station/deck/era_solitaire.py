#!/usr/bin/env python3
"""ERA's solitaire: a small patience game where the cards are the 14 solfege notes of two octaves (ド..シ, then the same an octave higher) and ERA (the botanical tier 'ERA' = 時代, a fictional gentle narrator) talks through it.
Rules: 14 cards lie face up on 4 piles; only the top card of a pile can be clicked. If it is the NEXT note of the ladder it goes up to the ladder; otherwise it can be parked in the one spare place (if that is empty). A parked card can only go to the ladder when it is the next note. Win = the whole ladder is built.
Every deal shown was checked by a solver: it can be won with the one spare place and cannot be won without it. No timer, no score, no streak; undo and a rest are always there. The background-photo slot works on the device only.
The mark: five vertical lines crossed by a hand-drawn looping curve (redrawn here, with a continuation added); the points where the curve crosses a line are computed and shown as note dots.
  python deck/era_solitaire.py   # writes play/era_solitaire.json and play/era_solitaire.html"""
import base64
import hashlib
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
import importlib.util as _ilu
_dhs = _ilu.spec_from_file_location("door_hanger", pathlib.Path(__file__).resolve().parent / "door_hanger.py")
dh = _ilu.module_from_spec(_dhs)
_dhs.loader.exec_module(dh)
SOLFEGE = ["ド", "レ", "ミ", "ファ", "ソ", "ラ", "シ"]
LETTERS = "CDEFGAB"
PILES = (4, 4, 3, 3)
N = 14


def card_table():
    return [{"index": i, "solfege": SOLFEGE[i % 7], "high": i >= 7, "name": "%s%d" % (LETTERS[i % 7], 4 + i // 7), "label": SOLFEGE[i % 7] + ("(高)" if i >= 7 else "")} for i in range(N)]


# ---------- the solver (the page and the tests have their own copies of the rules) ----------
def solve(piles, cell_capacity):
    """(clicks, parks) for the shortest-in-parks win, or None. A click is 'p0'..'p3' (the top of a pile) or 'c' (the parked card)."""
    from functools import lru_cache
    start = tuple(tuple(p) for p in piles)

    @lru_cache(maxsize=None)
    def go(st, cell, nxt):
        if nxt == N:
            return (0, ())
        best = None
        for i, p in enumerate(st):
            if p and p[-1] == nxt:
                r = go(st[:i] + (p[:-1],) + st[i + 1:], cell, nxt + 1)
                if r is not None:
                    return (r[0], ("p%d" % i,) + r[1])                 # taking the next note is always safe: nothing is lost
        if cell is not None and cell == nxt:
            r = go(st, None, nxt + 1)
            return None if r is None else (r[0], ("c",) + r[1])
        if cell_capacity and cell is None:
            for i, p in enumerate(st):
                if p:
                    r = go(st[:i] + (p[:-1],) + st[i + 1:], p[-1], nxt)
                    if r is not None and (best is None or r[0] + 1 < best[0]):
                        best = (r[0] + 1, ("p%d" % i,) + r[1])
        return best
    r = go(start, None, 0)
    return None if r is None else (list(r[1]), r[0])


def make_deals(count=5):
    deals, seed = [], 0
    while len(deals) < count:
        seed += 1
        rnd = random.Random(seed)
        order = list(range(N))
        rnd.shuffle(order)
        piles, k = [], 0
        for size in PILES:
            piles.append(order[k:k + size])
            k += size
        with_cell, without = solve(piles, 1), solve(piles, 0)
        if with_cell is not None and without is None and 1 <= with_cell[1] <= 3:
            deals.append({"seed": seed, "piles": piles, "solution_clicks": with_cell[0], "parks_needed": with_cell[1]})
    return deals


# ---------- the mark ----------
LINES_X = [90, 145, 200, 255, 310]
SEGS = [((35, 72), (60, 60), (110, 70), (140, 95)), ((140, 95), (170, 118), (200, 120), (222, 104)), ((222, 104), (245, 88), (240, 60), (212, 60)), ((212, 60), (184, 60), (176, 96), (206, 110)),
        ((206, 110), (240, 126), (290, 88), (340, 88)), ((340, 88), (385, 88), (410, 110), (400, 136)), ((400, 136), (392, 152), (370, 146), (374, 134))]
CONTINUATION = [((374, 134), (372, 122), (392, 120), (396, 134)), ((396, 134), (402, 156), (370, 172), (338, 166)), ((338, 166), (306, 160), (292, 140), (308, 130))]   # the tail keeps curling inward


def bez(seg, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = seg
    u = 1 - t
    return (u ** 3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3, u ** 3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3)


def path_d(segs):
    d = "M %d %d" % segs[0][0]
    for s in segs:
        d += " C %d %d, %d %d, %d %d" % (s[1] + s[2] + s[3])
    return d


def crossings(segs, steps=2000):
    """For each vertical line, the first point (along the curve) where the curve crosses it, found by sampling and refining; None if it never does."""
    out = []
    for x in LINES_X:
        hit = None
        for si, s in enumerate(segs):
            prev = bez(s, 0)
            for i in range(1, steps + 1):
                cur = bez(s, i / steps)
                if (prev[0] - x) * (cur[0] - x) <= 0 and prev[0] != cur[0]:
                    f = (x - prev[0]) / (cur[0] - prev[0])
                    hit = (x, prev[1] + f * (cur[1] - prev[1]), si)
                    break
                prev = cur
            if hit:
                break
        out.append(None if hit is None else {"x": x, "y": round(hit[1], 2), "segment": hit[2]})
    return out


def mark():
    allsegs = SEGS + CONTINUATION
    cr = crossings(allsegs)
    return {"lines_x": LINES_X, "line_y": [10, 150], "original_path": path_d(SEGS), "continuation_path": path_d([CONTINUATION[0]] + CONTINUATION[1:]), "crossings": cr,
            "note_names": [SOLFEGE[i] for i in range(5)], "hearts": 2, "wordmark": "SonnetBrowser", "note": "redrawn from the owner's sketch by eye; the continuation is new"}


# ---------- ERA's words ----------
def era_lines():
    return {"start": "わたしは ERA。時代の かんじ。ドから ゆっくり のぼっていこう。",
            "steps": ["ド:はじまりの おと。", "レ:ちょっと のぼったね。", "ミ:あかるい おと。", "ファ:ひとやすみの おと。", "ソ:まんなかあたり。みはらしが いいよ。", "ラ:もうすこし。", "シ:ドの となり。つぎは ドへ もどるよ。",
                      "高いド:おなじ ドなのに、たかい!", "高いレ:そらに ちかづく。", "高いミ:かぜが きもちいい。", "高いファ:あと すこし。", "高いソ:いい ながれだよ。", "高いラ:ゆっくりで いいよ。", "高いシ:できた!いちばん うえ。"],
            "park": "ここに ちょっと おいておくね。あとで つかうよ。", "cell_full": "あきばしょは いま いっぱい。べつの カードを さきに つかおう。",
            "not_next": "まだ その おとじゃ ないみたい。つぎは「%s」。", "win": "できたね。ドから 高いシまで、ぜんぶ のぼったよ。おつかれさま。", "undo": "ひとつ もどしたよ。だいじょうぶ。", "rest": "やすんでいるよ。もどりたくなったら もどってね。", "photo": "しゃしんは、この たんまつの なかだけ。おくらないし、とっておかないよ。"}


def build():
    deals = make_deals()
    return {"format": "era-solitaire/1", "isProvisional": True,
            "note": "A fictional narrator (ERA, the botanical tier 時代) and a small patience game. No timer, no score, no streak; undo and a rest are always there. The photo slot works on the device only. Not medical, legal or financial advice.",
            "cards": card_table(), "piles": list(PILES), "deals": deals, "era": era_lines(), "mark": mark(),
            "photo_slot": {"how": "the owner picks an image file on the device; the page shows it as the background through a temporary address that exists only in the page", "sent": False, "stored": False, "in_repository": False, "in_app_build": "not without a content review (the App Store's user-content rules); the owner's own decision",
                           "max_bytes": 20000000},
            "image_handling": {"first_image": "the owner's hand-drawn mark: read in words and redrawn, not stored", "second_image": "an AI-made figure in a forest: read in words only; NOT stored, NOT embedded, NOT used (clothing and pose are sexualised); only the idea of glowing handwriting is used"},
            "rules": ["no timer, no score against anyone, no streak, no scarcity: undo and a rest are always there", "ERA is a character of the game; no real person speaks", "no sexualised image is embedded anywhere", "a separate prototype page; the app's adults-only rating does not unlock sexual content"]}


CSS = """
html,body{margin:0;color:#1c1917;font-family:"Hiragino Sans","Yu Gothic",sans-serif}
#bg{min-height:100vh;background-color:#ece6dc;background-size:cover;background-position:center}
main{max-width:780px;margin:0 auto;padding:16px}
.panel{background:rgba(243,238,230,.93);border-radius:14px;padding:12px 16px;margin:10px 0}
h1{font-size:22px;margin:0}
.small{font-size:13px;color:#57534e}
.wordmark{font-family:"Snell Roundhand","Apple Chancery","Brush Script MT",cursive;font-size:30px}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-start}
.pile{display:flex;flex-direction:column;gap:4px;min-width:84px}
.card{display:block;min-width:80px;padding:8px 6px;border:2px solid #1c1917;border-radius:10px;background:#fffaf1;font:inherit;text-align:center}
button.card{cursor:pointer}
button.card:focus-visible,button:focus-visible{outline:3px solid #b9736c;outline-offset:2px}
.card.buried{opacity:.55;border-style:dashed}
.card.done{background:#d9e8d4}
.slot{min-width:80px;min-height:40px;border:2px dotted #8b7f6e;border-radius:10px;text-align:center;padding:8px 6px;color:#8b7f6e}
button{font:inherit;padding:8px 12px;margin:3px;border:1px solid #1c1917;background:#f3eee6;color:#1c1917;border-radius:8px;cursor:pointer}
.bubble{border-left:5px solid #b9736c;padding-left:10px}
svg{display:block;max-width:100%;height:auto}
.rest{text-align:center;padding:26px}
.mini{min-width:44px;padding:4px 3px;font-size:13px;min-height:0}
""".strip()

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var E=D.era,C=D.cards;
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
var deal=0,piles,cell,next,hist,msg,resting=false,url=null;
function start(i){deal=i%D.deals.length;piles=D.deals[deal].piles.map(function(p){return p.slice()});cell=null;next=0;hist=[];msg=E.start}
function snap(){hist.push(JSON.stringify({p:piles,c:cell,n:next}))}
function up(why){next++;msg=(why||"")+(next>=C.length?E.win:E.steps[next-1])}
function clickPile(i){
  var p=piles[i];if(!p.length)return;var top=p[p.length-1];
  if(top===next){snap();p.pop();msg="";up();}
  else if(cell===null){snap();p.pop();cell=top;msg=E.park}
  else msg=E.cell_full+" "+E.not_next.replace("%s",C[next].label);
  render()}
function clickCell(){
  if(cell===null)return;
  if(cell===next){snap();cell=null;msg="";up()}else msg=E.not_next.replace("%s",C[next].label);
  render()}
function undo(){if(!hist.length)return;var s=JSON.parse(hist.pop());piles=s.p;cell=s.c;next=s.n;msg=E.undo;render()}
var root=document.getElementById("app");
function render(){
  while(root.firstChild)root.removeChild(root.firstChild);
  if(resting){var r=el("div",{"class":"panel rest"},E.rest);var b=el("button",{type:"button"},"戻る");b.addEventListener("click",function(){resting=false;render()});r.appendChild(el("br"));r.appendChild(b);root.appendChild(r);return}
  var bub=el("div",{"class":"panel bubble"});bub.appendChild(el("strong",null,"ERA"));bub.appendChild(el("p",{"aria-live":"polite"},msg));root.appendChild(bub);
  var lad=el("div",{"class":"panel"});lad.appendChild(el("div",{"class":"small"},next>=C.length?"はしごは できあがり":"つぎは「"+C[next].label+"」"));
  var lr=el("div",{"class":"row"});C.forEach(function(c){lr.appendChild(el("div",{"class":c.index<next?"card done mini":"slot mini"},c.index<next?c.label:String(c.index+1)))});lad.appendChild(lr);root.appendChild(lad);
  var play=el("div",{"class":"panel"});var row=el("div",{"class":"row"});
  piles.forEach(function(p,i){var col=el("div",{"class":"pile"});
    p.forEach(function(ci,k){var last=k===p.length-1;
      if(last){var b=el("button",{type:"button","class":"card","aria-label":"山"+(i+1)+"の いちばん上:"+C[ci].label+" "+C[ci].name},C[ci].label+" "+C[ci].name);b.addEventListener("click",function(){clickPile(i)});col.appendChild(b)}
      else col.appendChild(el("div",{"class":"card buried"},C[ci].label))});
    if(!p.length)col.appendChild(el("div",{"class":"slot"},"から"));
    row.appendChild(col)});
  var cp=el("div",{"class":"pile"});cp.appendChild(el("div",{"class":"small"},"あきばしょ"));
  if(cell===null)cp.appendChild(el("div",{"class":"slot"},"あき"));else{var cb=el("button",{type:"button","class":"card"},C[cell].label+" "+C[cell].name);cb.addEventListener("click",clickCell);cp.appendChild(cb)}
  row.appendChild(cp);play.appendChild(row);root.appendChild(play);
  var ctl=el("div",{"class":"panel"});
  var u=el("button",{type:"button"},"ひとつ もどす");u.addEventListener("click",undo);
  var n=el("button",{type:"button"},"べつの くばり");n.addEventListener("click",function(){start(deal+1);render()});
  var a=el("button",{type:"button"},"もういちど");a.addEventListener("click",function(){start(deal);render()});
  var z=el("button",{type:"button"},"休む");z.addEventListener("click",function(){resting=true;render()});
  [u,a,n,z].forEach(function(b){ctl.appendChild(b)});
  ctl.appendChild(el("p",{"class":"small"},"くばり "+(deal+1)+" / "+D.deals.length+"。どの くばりも、あきばしょを つかえば かてるよ。"));root.appendChild(ctl);
}
var pick=document.getElementById("pick"),clear=document.getElementById("clear"),bg=document.getElementById("bg"),pmsg=document.getElementById("pmsg");
function setBg(u){if(url)URL.revokeObjectURL(url);url=u;bg.style.backgroundImage=u?'url("'+u+'")':"none"}
pick.addEventListener("change",function(){
  var f=pick.files&&pick.files[0];if(!f)return;
  if(f.type.indexOf("image/")!==0){pmsg.textContent="がぞうの ファイルを えらんでね。";pick.value="";return}
  if(f.size>D.photo_slot.max_bytes){pmsg.textContent="ファイルが おおきすぎるよ。";pick.value="";return}
  setBg(URL.createObjectURL(f));pmsg.textContent=E.photo});
clear.addEventListener("click",function(){setBg(null);pick.value="";pmsg.textContent="はずしたよ。"});
start(0);render();
})();
""".strip()

CSS = CSS + "\n" + dh.CSS
JS = JS.replace("function render(){", dh.JS_FN + "function render(){", 1)
_REST = 'var r=el("div",{"class":"panel rest"},E.rest);'
assert _REST in JS
JS = JS.replace(_REST, _REST + "r.insertBefore(doorHanger(),r.firstChild);", 1)
assert "doorHanger()" in JS


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def mark_svg(m):
    lines = "".join('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="#1c1917" stroke-width="3"/>' % (x, x, m["line_y"][0], m["line_y"][1]) for x in m["lines_x"])
    dots = "".join('<circle cx="%d" cy="%s" r="6" fill="#b9736c"/>' % (c["x"], c["y"]) for c in m["crossings"] if c)
    heart = "M 0 -6 C -14 -20, -30 -4, 0 16 C 30 -4, 14 -20, 0 -6 Z"
    return ('<svg viewBox="0 0 480 200" role="img" aria-label="縦の5本線を、ループのある曲線が横切る印。曲線が線を横切る所に、音の点。">'
            + lines + '<path d="%s" fill="none" stroke="#1c1917" stroke-width="4" stroke-linecap="round"/>' % m["original_path"]
            + '<path d="%s" fill="none" stroke="#b9736c" stroke-width="4" stroke-linecap="round"/>' % m["continuation_path"]
            + dots + '<path d="%s" fill="#1c1917" transform="translate(448 40)"/><path d="%s" fill="#1c1917" transform="translate(32 178) scale(.8)"/>' % (heart, heart)
            + '<text x="190" y="190" class="wordmark" font-size="30" fill="#5a3b1f">%s</text></svg>' % m["wordmark"])


def html():
    data = build()
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src blob: data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    head = ('<div class="panel"><h1>ERA の ソルフェージュ・ソリティア</h1>' + mark_svg(data["mark"])
            + '<p class="small">ドレミの カードを、ドから じゅんばんに はしごへ のぼらせよう。ゲームの なかの おはなしです。</p></div>')
    photo = ('<div class="panel"><label for="pick">うしろに しゃしんを しく(この たんまつの なかだけ。おくらないし、とっておかないよ)</label><br>'
             '<input type="file" id="pick" accept="image/*"><button type="button" id="clear">はずす</button><p class="small" id="pmsg"></p></div>')
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>ERA のソルフェージュ・ソリティア</title><style>%s</style></head>"
            "<body>" + dh.DEFS_SVG + "<div id=\"bg\"><main>%s<div id=\"app\"></div>%s<p class=\"small panel\">ゲームの中のお話と遊びです。医療・法律・お金の助言ではありません。</p></main></div>"
            "<script type=\"application/json\" id=\"data\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, head, photo, blob, JS)


def main():
    (ROOT / "play/era_solitaire.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "play/era_solitaire.html").write_text(html(), encoding="utf-8")
    print("wrote play/era_solitaire.json and play/era_solitaire.html")


if __name__ == "__main__":
    sys.exit(main())
