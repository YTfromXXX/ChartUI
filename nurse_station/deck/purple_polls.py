#!/usr/bin/env python3
"""gemPurple's soft-store polls (a FICTIONAL demo): favourite games (pick up to 3), favourite music (pick up to 3) and a favourite instrument persona (pick 1), by self-declared ADULT age band. Choices come from closed lists, the tally lives only in the open page and is never stored or sent.
Builds play/purple_polls.html (one file, strict CSP, no network, no storage, no text input) and checks play/purple_polls.json. Deterministic; standard library only.

  python deck/purple_polls.py"""
import base64
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
AGE_BANDS = ["20代", "30代", "40代", "50代", "60代以上", "答えたくない"]
GAMES = ["パズル", "ロールプレイング", "リズム", "アクション", "育成・箱庭", "ボードゲーム・カード", "レース", "謎解き・推理", "スポーツ", "シミュレーション"]
MUSIC = ["ロック(ギター)", "ヒップホップ(マイク)", "劇の音楽(二胡)", "アニメ・ファンタジー(オカリナ)", "ジャズ(ピアノ)", "クラシック", "ポップス", "歌謡曲", "電子音楽", "民謡・わらべうた"]
INSTRUMENTS = ["ギター", "マイク", "二胡", "オカリナ", "ピアノ"]
POLLS = [("games", "好きなゲームの種類(3つまで)", GAMES, 3), ("music", "好きな音楽(3つまで)", MUSIC, 3), ("instrument", "好きな楽器のペルソナ(1つ)", INSTRUMENTS, 1)]


def _h(t):
    return "sha256-" + base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode()


CSS = """
:root{color-scheme:light}
body{margin:0;background:#ece6f8;color:#2b2350;font-family:system-ui,sans-serif;padding:14px;display:flex;flex-direction:column;align-items:center}
h1{font-size:19px;margin:4px 0}h2{font-size:15px;margin:0 0 4px}
.demo{font-size:13px;background:#fff6d9;border:1px solid #d9b96a;border-radius:8px;padding:6px 10px;margin:4px 0;max-width:560px}
fieldset{border:1px solid #8b78c8;border-radius:10px;margin:8px 0;padding:8px 12px;width:100%;max-width:560px;box-sizing:border-box;background:#f7f3ff}
legend{font-size:14px}
label{display:inline-block;font-size:14px;margin:2px 10px 2px 0;white-space:nowrap}
button{background:#2a2350;color:#eee8ff;border:1px solid #8b78c8;border-radius:999px;padding:8px 16px;font-size:14px;cursor:pointer;margin:4px 6px 4px 0}
button:focus-visible,input:focus-visible{outline:2px solid #c0392b}
#msg{font-size:14px;min-height:1.4em}
table{border-collapse:collapse;font-size:13px;margin:6px 0;width:100%;max-width:560px;background:#fff}
th,td{border:1px solid #b9acdf;padding:3px 6px;text-align:left}
.rest{font-size:13px}
"""

JS_TEMPLATE = """(function(){
/*tally-begin*/
var AGE=@@AGE@@,POLLS=@@POLLS@@;
function newTally(){var t={n:0};POLLS.forEach(function(p){t[p.id]={};p.options.forEach(function(o){t[p.id][o]={};AGE.forEach(function(a){t[p.id][o][a]=0;});});});return t;}
function addVote(t,age,picks){if(AGE.indexOf(age)<0)throw new Error('age');POLLS.forEach(function(p){var ch=picks[p.id]||[];if(ch.length>p.max)throw new Error('max');var seen={};ch.forEach(function(o){if(p.options.indexOf(o)<0||seen[o])throw new Error('option');seen[o]=1;});});
POLLS.forEach(function(p){(picks[p.id]||[]).forEach(function(o){t[p.id][o][age]+=1;});});t.n+=1;return t;}
function total(t,pid,o){var s=0;AGE.forEach(function(a){s+=t[pid][o][a];});return s;}
/*tally-end*/
var tally=newTally(),$=function(i){return document.getElementById(i);},msg=$('msg'),out=$('out');
function limit(p){var boxes=document.querySelectorAll('input[name='+p.id+']'),n=0;boxes.forEach(function(b){if(b.checked)n+=1;});boxes.forEach(function(b){b.disabled=!b.checked&&n>=p.max;});}
POLLS.forEach(function(p){if(p.max>1)document.querySelectorAll('input[name='+p.id+']').forEach(function(b){b.addEventListener('change',function(){limit(p);});});});
function picks(){var r={};POLLS.forEach(function(p){r[p.id]=[];document.querySelectorAll('input[name='+p.id+']:checked').forEach(function(b){r[p.id].push(b.value);});});return r;}
function render(){while(out.firstChild)out.removeChild(out.firstChild);var h=document.createElement('p');h.textContent='この画面の中だけの集計(デモ): '+tally.n+' 票。閉じると消えます。';out.appendChild(h);
POLLS.forEach(function(p){var t=document.createElement('table'),tr=document.createElement('tr');['「'+p.title+'」','合計'].concat(AGE).forEach(function(x){var th=document.createElement('th');th.textContent=x;tr.appendChild(th);});t.appendChild(tr);
p.options.forEach(function(o){var r=document.createElement('tr'),c=document.createElement('td');c.textContent=o;r.appendChild(c);var s=document.createElement('td');s.textContent=String(total(tally,p.id,o));r.appendChild(s);AGE.forEach(function(a){var d=document.createElement('td');d.textContent=String(tally[p.id][o][a]);r.appendChild(d);});t.appendChild(r);});out.appendChild(t);});}
$('vote').addEventListener('click',function(){var a=document.querySelector('input[name=age]:checked');if(!a){msg.textContent='年代を選んでください(「答えたくない」も選べます)。';return;}
try{addVote(tally,a.value,picks());msg.textContent='集計に入れました(デモ)。この画面の中だけです。';render();}catch(e){msg.textContent='選び方を確かめてください。';}});
$('reset').addEventListener('click',function(){tally=newTally();msg.textContent='集計を空にしました。';render();});
render();})();"""


def _js():
    polls = [{"id": i, "title": t, "options": o, "max": m} for i, t, o, m in POLLS]
    return JS_TEMPLATE.replace("@@AGE@@", json.dumps(AGE_BANDS, ensure_ascii=False, separators=(",", ":"))).replace("@@POLLS@@", json.dumps(polls, ensure_ascii=False, separators=(",", ":")))


JS = _js()


def build_html():
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    body = ['<fieldset><legend>あなたの年代(自己申告・成人のみ)</legend>' + "".join('<label><input type="radio" name="age" value="%s">%s</label>' % (a, a) for a in AGE_BANDS) + "</fieldset>"]
    for pid, title, opts, mx in POLLS:
        kind = "checkbox" if mx > 1 else "radio"
        body.append('<fieldset><legend>%s</legend>%s</fieldset>' % (title, "".join('<label><input type="%s" name="%s" value="%s">%s</label>' % (kind, pid, o, o) for o in opts)))
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="%s">\n<title>紫のソフトストア 投票(デモ)</title>\n<style>%s</style></head>\n'
            '<body><h1>紫のソフトストア 投票</h1><p class="demo">これはデモです。選ぶだけで、文字は入力しません。集計は、この画面の中だけで、保存も送信もしません。成人の自己申告の年代だけを使います。</p>\n%s\n'
            '<button id="vote" type="button">集計に入れる(デモ)</button><button id="reset" type="button">集計を空にする</button><p id="msg" role="status"></p><div id="out"></div><p class="rest">休んでもかまいません。</p>\n<script>%s</script></body></html>\n') % (csp, CSS, "\n".join(body), JS)


def check(s, html):
    if s.get("format") != "purple-polls/1" or s.get("isProvisional") is not True:
        raise ValueError("not a provisional purple-polls/1")
    for needle in ("FICTIONAL", "FICTIONAL demo", "closed lists", "ADULT", "never stored or sent", "no text input", "no real store", "no pressure"):
        if needle not in s["note"]:
            raise ValueError("note must state: " + needle)
    if s["keeper"] != "gemPurple" or s["fictional"] is not True or s["adult_only"] is not True:
        raise ValueError("kept by gemPurple, fiction, adults only")
    if s["age_bands"] != AGE_BANDS or any(("10代" in a or "未成年" in a) for a in s["age_bands"]) or "答えたくない" not in s["age_bands"]:
        raise ValueError("adult age bands and an option not to say")
    if [p["id"] for p in s["polls"]] != ["games", "music", "instrument"] or [p["max"] for p in s["polls"]] != [3, 3, 1] or [p["options"] for p in s["polls"]] != [GAMES, MUSIC, INSTRUMENTS]:
        raise ValueError("three closed-list polls: games up to 3, music up to 3, instrument 1")
    if [p["format"] for p in s["polls"]] != ["pick_up_to_3", "pick_up_to_3", "pick_one"]:
        raise ValueError("poll formats")
    if [f["id"] for f in s["formats_pluggable"]] != ["pick_up_to_3", "pick_one", "rank_3"] or s["formats_pluggable"][2]["implemented"] is not False:
        raise ValueError("pluggable formats: two implemented, ranking planned")
    d = s["data"]
    if d["stored"] is not False or d["sent"] is not False or d["free_text"] is not False or d["personal_fields"] != ["age band (self-declared, adult)"]:
        raise ValueError("nothing is stored or sent, no free text, no personal field but the age band")
    if s["store_theme"]["real_brand"] is not False or len(s["guards"]) != 7:
        raise ValueError("a generic store theme and seven guards")
    blob = json.dumps({k: v for k, v in s.items() if k not in ("note", "guards")}, ensure_ascii=False)
    for w in ("ヴィレッジヴァンガード", "今すぐ", "限定", "みんな", "住所", "メール", "電話", "名前を入力", "10代", "未成年"):
        if w in blob:
            raise ValueError("banned wording: " + w)
    css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    csp = re.search(r'content="(default-src[^"]*)"', html).group(1)
    if "style-src '%s'" % _h(css) not in csp or "script-src '%s'" % _h(js) not in csp or not csp.startswith("default-src 'none'"):
        raise ValueError("the policy pins the style and the script by hash")
    if re.search(r'<input[^>]*type="(text|email|tel|password|number|search|url|file)"', html) or "<textarea" in html or "<form" in html:
        raise ValueError("no text input")
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "new Function", "sendBeacon", "indexedDB", "setInterval", "setTimeout", "href="):
        if bad in html:
            raise ValueError("forbidden in the page: " + bad)
    if "これはデモです" not in html or "保存も送信もしません" not in html or "休んでもかまいません" not in html or "成人の自己申告" not in html:
        raise ValueError("the page says it is a demo, stores nothing, is for adults, and a rest is fine")
    return True


if __name__ == "__main__":
    (HERE / "play/purple_polls.html").write_text(build_html(), encoding="utf-8")
    print("wrote play/purple_polls.html")
