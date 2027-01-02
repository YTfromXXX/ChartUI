#!/usr/bin/env python3
"""A short play in a fixed, machine-checkable form ('play-script/1'): characters, scenes, beats (speaker, line, emotion, stage direction, optional cue) and two ballots (a manga TOP3 and a music-genre TOP3 per decade) that appear as banners at cues in the narration.
Everything is fiction. All characters are adults (or ageless fairies), the romance is gentle, and no real person speaks. The play names no film, novel or manga; the manga ballot ships NO titles (the voter writes their own) and the page knows no current ranking.
The ballot lives on the device only: nothing is sent or stored. The photo slot works on the device only. No timer: the reader presses 'next'.
  python deck/era_play.py   # writes play/era_play.json, play/era_play.html and docs/era_play_script.md"""
import base64
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
import importlib.util as _ilu
_dhs = _ilu.spec_from_file_location("door_hanger", pathlib.Path(__file__).resolve().parent / "door_hanger.py")
dh = _ilu.module_from_spec(_dhs)
_dhs.loader.exec_module(dh)

CHARACTERS = [
    {"id": "era", "name": "ERA", "role": "語り(時代)", "adult": True, "kind": "narrator", "about": "ゲームの 語り手。やさしい ことばで、ばめんを つなぐ。"},
    {"id": "haru", "name": "ハル", "role": "エンジニア", "adult": True, "kind": "human", "about": "病院の 画面を なおす 技術者。ことばは すくない。"},
    {"id": "mitsu", "name": "ミツ", "role": "看護師", "adult": True, "kind": "human", "about": "夜勤の ある 看護師。よく 笑う。休み時間に 漫画を 読む。"},
    {"id": "hai", "name": "灰", "role": "妖精", "adult": True, "kind": "fairy", "about": "鱗もようの 翅と、髪に 白い 花の 妖精。年れいの ない 存在。"},
    {"id": "shekire", "name": "シェキレ", "role": "灰の いとこ", "adult": True, "kind": "fairy", "about": "灰の いとこ。オカリナが すき。てれやさん。"}]

SCENES = [
    {"id": "lounge", "title": "夜明けの 休憩室", "set": "あたたかい グレージュの 部屋。ノートPCと 湯気の 立つ カップ。", "palette": "warm", "beats": [
        {"speaker": "era", "line": "これは ゲームの なかの おはなし。夜勤あけの 休憩室から はじまります。", "emotion": "calm", "stage": "朝の 光が さしこむ。"},
        {"speaker": "haru", "line": "ナースステーションの 画面が まだ ちらつくなら、もう一度 見ます。", "emotion": "shy", "stage": "ノートPCを ひらく。"},
        {"speaker": "mitsu", "line": "ありがとう。あなたが 来てくれると、画面も 気持ちも 落ち着く。", "emotion": "warm", "stage": "カップを 両手で 持つ。"},
        {"speaker": "haru", "line": "ぼくは 直しただけです。夜を 守っている あなたの ほうが、ずっと たいへんでしょう。", "emotion": "earnest", "stage": "目を そらして わらう。"},
        {"speaker": "mitsu", "line": "休み時間に 漫画を 一話だけ 読むのが、ささやかな たのしみなの。あなたは?", "emotion": "playful", "stage": "身を のりだす。"},
        {"speaker": "era", "line": "ふたりの 話に あわせて、あなたの すきな 漫画を 三つ、書いてみよう。(投票用紙が ひらきます)", "emotion": "gentle", "stage": "机の 上に 小さな 紙が うかぶ。", "cue": {"banner": "manga_top3"}},
        {"speaker": "haru", "line": "いい 話を ありがとう。ぼくの 三つは、まだ 内緒です。", "emotion": "shy", "stage": "耳が すこし 赤い。"}]},
    {"id": "lake", "title": "桜の 湖の 夜明け", "set": "うすい 青と ももいろの 空。水の 上に 花びらが ういている。", "palette": "pastel", "beats": [
        {"speaker": "era", "line": "桜の 花びらが 水に うく 朝。妖精の 灰と、いとこの シェキレが 出会います。", "emotion": "calm", "stage": "霧が 水面を ゆっくり ながれる。"},
        {"speaker": "hai", "line": "ひさしぶり、シェキレ。オカリナの 音、まだ 吹ける?", "emotion": "playful", "stage": "鱗もようの 翅が ひかる。"},
        {"speaker": "shekire", "line": "ド、レ、ミ…までは。ファで いつも 息が 続かないんだ。", "emotion": "shy", "stage": "手彩色の オカリナを ぎゅっと 持つ。"},
        {"speaker": "hai", "line": "ゆっくりで いいよ。音楽は、急がなくて いいの。", "emotion": "warm", "stage": "となりに すわる。"},
        {"speaker": "shekire", "line": "灰と 吹くと、どの 年代の 歌も 新しく 聞こえる。", "emotion": "earnest", "stage": "水面に 花びらが 輪を つくる。"},
        {"speaker": "era", "line": "ふたりの すきな 年代の 音楽を、ジャンルで 三つ、ならべてみよう。(投票用紙が ひらきます)", "emotion": "gentle", "stage": "花びらが 三つ、ならぶ。", "cue": {"banner": "music_top3"}},
        {"speaker": "hai", "line": "あなたの 三つも、いつか 聞かせてね。", "emotion": "warm", "stage": "わらって うなずく。"},
        {"speaker": "shekire", "line": "…また 来年の 桜も、いっしょに 見よう。", "emotion": "shy", "stage": "そっと 目を 伏せる。"}]},
    {"id": "lace", "title": "白い レースの 建物の 前", "set": "うすい 青に そまった 白い 建物。レースのような かざり。", "palette": "pale-blue", "beats": [
        {"speaker": "era", "line": "昼すぎ。白い レースのような かざりの 建物の 前で、四人が 出会います。", "emotion": "calm", "stage": "風が 花びらを はこんでくる。"},
        {"speaker": "haru", "line": "この 劇の せりふは、決まった 形で 書いてあるから、PCも AIも、同じように 読めるんだ。", "emotion": "earnest", "stage": "ノートPCの 画面を 見せる。"},
        {"speaker": "mitsu", "line": "でも、人の 気持ちは、形に ならない ところも 大切よ。", "emotion": "warm", "stage": "胸の前で 手を あわせる。"},
        {"speaker": "hai", "line": "だから わたしたちは、ここで いっしょに 演じるの。", "emotion": "playful", "stage": "くるりと まわる。"},
        {"speaker": "shekire", "line": "ハルさんと ミツさん、お似合いですよ。", "emotion": "playful", "stage": "小さな 声で。"},
        {"speaker": "mitsu", "line": "もう、からかわないで。", "emotion": "shy", "stage": "笑いながら 手を ふる。"},
        {"speaker": "era", "line": "おしまい。つづきは、あなたの 票と、あなたの ことばで。休みたいときは、いつでも 休んでね。", "emotion": "gentle", "stage": "幕が おりる。"}]}]

ART = {"art1": "play/art/owner_ipad_art_1.webp", "art2": "play/art/owner_ipad_art_2.webp"}
BACKGROUNDS = {"lounge": "art1", "lake": "art2", "lace": "art1"}                    # the owner's drawings are the backgrounds of the scenes (at the owner's request)
GENRES = ["ポップス", "ロック", "フォーク", "演歌・歌謡曲", "ジャズ", "クラシック", "R&B・ソウル", "ヒップホップ", "ダンス・エレクトロニカ", "アニメ・ゲームの音楽", "映画・舞台の音楽", "民謡・伝統音楽"]
DECADES = ["1960年代", "1970年代", "1980年代", "1990年代", "2000年代", "2010年代", "2020年代"]
MAX_CHARS = 30
BALLOTS = {
    "manga_top3": {"title": "すきな 漫画 TOP3(じぶんで 書く)", "slots": 3, "free_text": True, "max_chars": MAX_CHARS, "preset_titles": [], "note": "no title list and no ranking data is shipped; the page does not know any current ranking; entries stay on the device"},
    "music_top3": {"title": "年代ごとの 音楽ジャンル TOP3", "slots": 3, "decades": DECADES, "genres": GENRES, "note": "genres are general categories, not artists or songs; the choice stays on the device"}}
MESSAGES = {"manga_empty": "ひとつは 書いてね。", "manga_long": "ひとつは %d 文字までだよ。" % MAX_CHARS, "manga_dup": "おなじ 作品が ふたつ あるよ。", "music_decade": "年代を えらんでね。", "music_dup": "おなじ ジャンルが ふたつ あるよ。", "music_empty": "ジャンルを ひとつは えらんでね。", "ok": "バナーに 書いたよ。この 端末の なかだけ。"}
BANNED = ("キス", "抱き", "裸", "寝室", "胸を", "脚", "唇", "触れ")                 # the romance stays gentle
REAL = ("モンロー", "Monroe", "アスケル", "Askell", "アンディ")                   # no real person speaks or is named


def art_assets():
    """The owner's two drawings (read from play/art): id, file, sha256, bytes, width and height from the WebP header."""
    out = []
    for k, rel in ART.items():
        b = (ROOT / rel).read_bytes()
        assert b[:4] == b"RIFF" and b[8:12] == b"WEBP" and b[12:16] == b"VP8X"
        out.append({"id": k, "file": rel, "mime": "image/webp", "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "width": int.from_bytes(b[24:27], "little") + 1, "height": int.from_bytes(b[27:30], "little") + 1, "animated": bool(b[20] & 2)})
    return out


def provenance():
    return {"format": "art-provenance/1", "note": "Two drawings adopted as the play's scene backgrounds at the owner's request. The owner says they drew them on an iPad long ago; that cannot be checked from here and nobody else's rights were checked. If the owner asks, they are removed. They were not re-encoded: the bytes are the ones the owner sent.",
            "assets": art_assets(), "owner_statement": "drawn by the owner on an iPad, long ago (as told)", "used_for": "scene backgrounds of play/era_play.html", "backgrounds": BACKGROUNDS,
            "description_in_words": {"art1": "red vertical bands and brown horizontal bands crossing on white, with green looping vine strokes and yellow splatter", "art2": "a painterly Japanese temple roofline in red, blue and orange swirls, with coloured paint blobs in the sky"},
            "contains_people": False, "contains_text": False}


def check_manga(entries):
    """(ok, message key). Entries: up to 3 free-text strings; blanks are skipped."""
    es = [e.strip() for e in entries if isinstance(e, str) and e.strip()]
    if not es:
        return False, "manga_empty"
    if any(len(e) > MAX_CHARS for e in es):
        return False, "manga_long"
    if len({e.casefold() for e in es}) != len(es):
        return False, "manga_dup"
    return True, "ok"


def check_music(decade, genres):
    gs = [g for g in genres if g]
    if decade not in DECADES:
        return False, "music_decade"
    if not gs or any(g not in GENRES for g in gs):
        return False, "music_empty"
    if len(set(gs)) != len(gs):
        return False, "music_dup"
    return True, "ok"


def validate(data):
    """Problems in a play-script/1 document (empty when valid)."""
    out = []
    ids = [c["id"] for c in data["characters"]]
    if len(set(ids)) != len(ids):
        out.append("duplicate character id")
    if not all(c.get("adult") is True for c in data["characters"]):
        out.append("every character must be an adult (or an ageless fairy, marked adult)")
    bg = data.get("backgrounds", {})
    arts = {a["id"] for a in data.get("art", [])}
    if set(bg) != {s["id"] for s in data["scenes"]} or any(v not in arts for v in bg.values()):
        out.append("every scene needs a background that is one of the adopted drawings")
    seen = set()
    for s in data["scenes"]:
        if s["id"] in seen:
            out.append("duplicate scene id")
        seen.add(s["id"])
        for i, b in enumerate(s["beats"]):
            if b["speaker"] not in ids:
                out.append("%s beat %d: unknown speaker" % (s["id"], i))
            if not b.get("line") or not b.get("emotion") or not b.get("stage"):
                out.append("%s beat %d: line, emotion and stage are required" % (s["id"], i))
            cue = b.get("cue")
            if cue is not None and (set(cue) != {"banner"} or cue["banner"] not in data["ballots"]):
                out.append("%s beat %d: bad cue" % (s["id"], i))
            txt = b.get("line", "") + b.get("stage", "")
            if any(w in txt for w in BANNED + REAL):
                out.append("%s beat %d: banned word" % (s["id"], i))
    return out


def markdown(data):
    lines = ["# ERA の 劇(台本)", "", "ゲームの なかの おはなし。登場人物は、全員 架空の 大人(または 年れいの ない 妖精)です。実在の 人は 出ません。", ""]
    names = {c["id"]: c["name"] for c in data["characters"]}
    for s in data["scenes"]:
        lines += ["## %s" % s["title"], "", "*%s*" % s["set"], ""]
        for b in s["beats"]:
            lines.append("**%s**(%s)%s" % (names[b["speaker"]], b["emotion"], ":" + b["line"]))
            lines.append("  _%s_" % b["stage"])
            if b.get("cue"):
                lines.append("  ▶ 投票用紙バナー:%s" % data["ballots"][b["cue"]["banner"]]["title"])
            lines.append("")
    return "\n".join(lines) + "\n"


def build():
    data = {"format": "play-script/1", "isProvisional": True,
            "note": "Fiction. All characters are adults (or ageless fairies), the romance is gentle and no real person speaks. The play names no film, novel or manga. The manga ballot ships no titles and the page knows no current ranking. Everything the reader writes stays on the device.",
            "characters": CHARACTERS, "scenes": SCENES, "ballots": BALLOTS, "messages": MESSAGES, "backgrounds": BACKGROUNDS, "art": art_assets(),
            "palettes": {"warm": "warm greige", "pastel": "pale blue and pink", "pale-blue": "white lace on pale blue"},
            "props": {"ocarina": "a hand-painted ceramic ocarina (from the photo the owner showed: read in words, not stored)"},
            "image_handling": {"owner_ipad_art": "the owner's two drawings are ADOPTED as the scene backgrounds, as asked (play/art, with a provenance record); the owner states they drew them; not re-encoded; removed on request", "ocarinas_photo": "read in words: hand-painted ceramic ocarinas; used as a prop idea; not stored", "cherry_blossom_lake": "read in words: pale blue and pink dawn, petals on water; used as a scene palette; not stored",
                               "white_lace_building": "read in words: a white building with lace-like ornament in pale blue; used as a scene palette; not stored",
                               "fairy_with_scale_wings": "NOT stored, NOT embedded, NOT used (clothing and body are drawn in a sexualised way); only the words 'scale-patterned wings and a white flower in the hair' are used for the fairy's description",
                               "forest_figure": "NOT stored, NOT embedded, NOT used (sexualised)", "estate_caption_photo": "NOT stored, NOT embedded; its trademark and permission caption belongs to the original advertiser and is not reused"},
            "rules": ["all characters are adults or ageless fairies; the romance is gentle", "no real person speaks or is named", "no title of a film, novel or manga; no ranking data; no artist or song names", "no timer; the reader presses 'next'; a rest is always offered", "everything the reader writes stays on the device; nothing is sent or stored", "no sexualised image is embedded anywhere", "the backgrounds are the owner's own drawings (as told); a photo chosen on the device temporarily replaces them and never leaves the device"]}
    data["problems"] = validate(data)
    return data


CSS = """
html,body{margin:0;color:#1c1917;font-family:"Hiragino Sans","Yu Gothic",sans-serif}
#bg{min-height:100vh;background-color:#ece6dc;background-size:cover;background-position:center}
main{max-width:780px;margin:0 auto;padding:16px}
.panel{background:rgba(243,238,230,.93);border-radius:14px;padding:12px 16px;margin:10px 0}
#stage[data-scene="warm"]{background:rgba(243,238,230,.95)}
#stage[data-scene="pastel"]{background:rgba(226,236,250,.95)}
#stage[data-scene="pale-blue"]{background:rgba(236,242,255,.95)}
h1{font-size:22px;margin:0 0 6px}h2{font-size:17px;margin:0 0 6px}
.small{font-size:13px;color:#57534e}
.who{font-weight:bold}.say{font-size:18px;line-height:1.8}.dir{color:#57534e;font-style:italic}
.tag{display:inline-block;border:1px solid #1c1917;border-radius:10px;padding:0 8px;font-size:12px;margin-left:6px}
button,select,input[type=text]{font:inherit;padding:8px 10px;margin:3px;border:1px solid #1c1917;background:#fffaf1;color:#1c1917;border-radius:8px}
button{cursor:pointer}
button:focus-visible,select:focus-visible,input:focus-visible{outline:3px solid #b9736c;outline-offset:2px}
.rest{text-align:center;padding:26px}
.err{color:#8a4b45;font-weight:bold}.ok{color:#2f5d3a;font-weight:bold}
svg{display:block;max-width:100%;height:auto}
""".strip()

JS = r"""
(function(){
"use strict";
var D=JSON.parse(document.getElementById("data").textContent);
var M=D.messages;
function el(t,a,txt){var e=document.createElement(t);if(a)for(var k in a)e.setAttribute(k,a[k]);if(txt!==undefined)e.textContent=txt;return e}
function sv(t,a,txt){var e=document.createElementNS("http://www.w3.org/2000/svg",t);for(var k in a)e.setAttribute(k,String(a[k]));if(txt!==undefined)e.textContent=txt;return e}
var beats=[];D.scenes.forEach(function(s){s.beats.forEach(function(b,i){beats.push({scene:s,beat:b,first:i===0})})});
var names={};D.characters.forEach(function(c){names[c.id]=c});
var A=JSON.parse(document.getElementById("art").textContent),bg=document.getElementById("bg"),url=null,override=false;
function applyBg(){if(override)return;var k=D.backgrounds[beats[at].scene.id];bg.style.backgroundImage='url("'+A[k]+'")'}
var at=0,resting=false,bannerMsg="",bannerOut=null,form={manga:["","",""],decade:"",genres:["","",""]};
function resetForm(){form={manga:["","",""],decade:"",genres:["","",""]};bannerMsg="";bannerOut=null}
var stage=document.getElementById("stage");
function banner(id){
  var box=el("div",{"class":"panel"});var bl=D.ballots[id];box.appendChild(el("h2",null,bl.title));
  if(id==="manga_top3"){
    var ins=[];for(var i=0;i<bl.slots;i++){var inp=el("input",{type:"text",maxlength:"60","aria-label":(i+1)+"いの 漫画",placeholder:(i+1)+"い(じぶんで 書く)"});inp.value=form.manga[i];ins.push(inp);box.appendChild(inp)}
    box.appendChild(el("p",{"class":"small"},"作品名の 一覧は ありません。今の ランキングも しりません。あなたの すきな ものを 書いてね。"));
    var go=el("button",{type:"button"},"バナーに 書く");go.addEventListener("click",function(){
      form.manga=ins.map(function(x){return x.value});var es=ins.map(function(x){return x.value.trim()}).filter(function(x){return x.length>0});var key="ok";
      if(es.length===0)key="manga_empty";else if(es.some(function(x){return x.length>bl.max_chars}))key="manga_long";
      else{var seen={};es.forEach(function(x){var k=x.toLowerCase();if(seen[k])key="manga_dup";seen[k]=true})}
      bannerMsg=M[key];bannerOut=key==="ok"?{title:"すきな 漫画 TOP3",sub:"",items:es}:null;render()});
    box.appendChild(go);
  }else{
    var ds=el("select",{"aria-label":"年代"});ds.appendChild(el("option",{value:""},"年代を えらぶ"));bl.decades.forEach(function(d){ds.appendChild(el("option",{value:d},d))});ds.value=form.decade;box.appendChild(ds);
    var sels=[];for(var j=0;j<bl.slots;j++){var s=el("select",{"aria-label":(j+1)+"いの ジャンル"});s.appendChild(el("option",{value:""},(j+1)+"い:えらぶ"));bl.genres.forEach(function(g){s.appendChild(el("option",{value:g},g))});s.value=form.genres[j];sels.push(s);box.appendChild(s)}
    box.appendChild(el("p",{"class":"small"},"ジャンルは おおまかな くくりです。曲名や 歌手の 名前は ありません。"));
    var go2=el("button",{type:"button"},"バナーに 書く");go2.addEventListener("click",function(){
      form.decade=ds.value;form.genres=sels.map(function(x){return x.value});var gs=sels.map(function(x){return x.value}).filter(function(x){return x});var key="ok";
      if(ds.value==="")key="music_decade";else if(gs.length===0)key="music_empty";else if(new Set(gs).size!==gs.length)key="music_dup";
      bannerMsg=M[key];bannerOut=key==="ok"?{title:"おんがく TOP3",sub:ds.value,items:gs}:null;render()});
    box.appendChild(go2);
  }
  var clr=el("button",{type:"button"},"消す");clr.addEventListener("click",function(){resetForm();render()});box.appendChild(clr);
  box.appendChild(el("p",{"class":bannerOut?"ok":"err","aria-live":"polite"},bannerMsg));
  if(bannerOut){var s=sv("svg",{viewBox:"0 0 480 200",role:"img","aria-label":"投票用紙バナー"});
    s.appendChild(sv("rect",{x:2,y:2,width:476,height:196,rx:14,fill:"#fffaf1",stroke:"#1c1917","stroke-width":3}));
    s.appendChild(sv("text",{x:24,y:42,"font-size":24,"font-weight":"bold",fill:"#1c1917"},bannerOut.title));
    if(bannerOut.sub)s.appendChild(sv("text",{x:330,y:42,"font-size":20,fill:"#5a3b1f"},bannerOut.sub));
    bannerOut.items.forEach(function(t,k){s.appendChild(sv("text",{x:24,y:90+k*38,"font-size":22,fill:"#1c1917"},(k+1)+"い  "+t))});
    box.appendChild(s)}
  return box}
function render(){
  while(stage.firstChild)stage.removeChild(stage.firstChild);
  var cur=beats[at];stage.setAttribute("data-scene",cur.scene.palette);applyBg();
  if(resting){var r=el("div",{"class":"rest"},"やすんでいるよ。もどりたくなったら もどってね。");var b=el("button",{type:"button"},"戻る");b.addEventListener("click",function(){resting=false;render()});r.appendChild(el("br"));r.appendChild(b);stage.appendChild(r);return}
  if(cur.first){stage.appendChild(el("h1",null,cur.scene.title));stage.appendChild(el("p",{"class":"small"},cur.scene.set))}
  var c=names[cur.beat.speaker];
  var who=el("p",{"class":"who"},c.name);who.appendChild(el("span",{"class":"tag"},c.role));stage.appendChild(who);
  stage.appendChild(el("p",{"class":"say","aria-live":"polite"},cur.beat.line));
  stage.appendChild(el("p",{"class":"dir"},"("+cur.beat.stage+")"));
  var nav=el("div",null);
  var back=el("button",{type:"button"},"もどる");back.disabled=at===0;back.addEventListener("click",function(){at--;resetForm();render()});
  var next=el("button",{type:"button"},at===beats.length-1?"はじめから":"つぎへ");next.addEventListener("click",function(){at=at===beats.length-1?0:at+1;resetForm();render()});
  var rest=el("button",{type:"button"},"休む");rest.addEventListener("click",function(){resting=true;render()});
  nav.appendChild(back);nav.appendChild(next);nav.appendChild(rest);stage.appendChild(nav);
  stage.appendChild(el("p",{"class":"small"},(at+1)+" / "+beats.length));
  if(cur.beat.cue)stage.appendChild(banner(cur.beat.cue.banner));
}
var pick=document.getElementById("pick"),clear=document.getElementById("clear"),pmsg=document.getElementById("pmsg");
function setBg(u){if(url)URL.revokeObjectURL(url);url=u;override=!!u;if(u)bg.style.backgroundImage='url("'+u+'")';else applyBg()}
pick.addEventListener("change",function(){var f=pick.files&&pick.files[0];if(!f)return;
  if(f.type.indexOf("image/")!==0){pmsg.textContent="がぞうの ファイルを えらんでね。";pick.value="";return}
  if(f.size>20000000){pmsg.textContent="ファイルが おおきすぎるよ。";pick.value="";return}
  setBg(URL.createObjectURL(f));pmsg.textContent="しゃしんは、この たんまつの なかだけ。おくらないし、とっておかないよ。"});
clear.addEventListener("click",function(){setBg(null);pick.value="";pmsg.textContent="はずしたよ。"});
render();
})();
""".strip()

CSS = CSS + "\n" + dh.CSS
JS = JS.replace("function render(){", dh.JS_FN + "function render(){", 1)
_REST = 'var r=el("div",{"class":"rest"},"やすんでいるよ。もどりたくなったら もどってね。");'
assert _REST in JS
JS = JS.replace(_REST, _REST + "r.insertBefore(doorHanger(),r.firstChild);", 1)
assert "doorHanger()" in JS


def _h(s):
    return "sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii")


def html():
    data = build()
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    art = json.dumps({a["id"]: "data:%s;base64,%s" % (a["mime"], base64.b64encode((ROOT / a["file"]).read_bytes()).decode("ascii")) for a in data["art"]}, separators=(",", ":"))
    csp = "default-src 'none'; style-src '%s'; script-src '%s'; img-src blob: data:; base-uri 'none'; form-action 'none'" % (_h(CSS), _h(JS))
    photo = ('<div class="panel"><label for="pick">うしろに しゃしんを しく(この たんまつの なかだけ。おくらないし、とっておかないよ)</label><br>'
             '<input type="file" id="pick" accept="image/*"><button type="button" id="clear">はずす</button><p class="small" id="pmsg"></p></div>')
    return ("<!DOCTYPE html>\n<html lang=\"ja\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"%s\"><title>ERA の 劇</title><style>%s</style></head>"
            "<body>" + dh.DEFS_SVG + "<div id=\"bg\"><main><div class=\"panel\"><h1>ERA の 劇</h1><p class=\"small\">ゲームの なかの おはなしです。登場する 人は みんな 架空の 大人(または 年れいの ない 妖精)です。</p></div>"
            "<div id=\"stage\" class=\"panel\"></div>%s<p class=\"small panel\">背景の絵は、オーナーが以前 iPad で描いた作品です(オーナーの希望で採用)。ゲームの中のお話と遊びです。医療・法律・お金の助言ではありません。</p></main></div>"
            "<script type=\"application/json\" id=\"data\">%s</script><script type=\"application/json\" id=\"art\">%s</script><script>%s</script></body></html>\n") % (csp, CSS, photo, blob, art, JS)


def main():
    (ROOT / "play/era_play.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "play/era_play.html").write_text(html(), encoding="utf-8")
    (ROOT / "docs/era_play_script.md").write_text(markdown(build()), encoding="utf-8")
    (ROOT / "play/art/provenance.json").write_text(json.dumps(provenance(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/era_play.json, play/era_play.html and docs/era_play_script.md")


if __name__ == "__main__":
    sys.exit(main())
