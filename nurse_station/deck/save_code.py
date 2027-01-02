#!/usr/bin/env python3
"""The shared save code of the fairy travel log pages (the travel start page and the dashboard). One text the player copies and hands to a friend or to the other page; nothing is sent or stored.
Version 1 holds: face type, playlist TITLES, two hotel names, music-room names, and five optional parts: the MR stage progress (three yes/no flags), an outfit (the outfit page), a wig choice (the dashboard), a bag of in-game goods with souvenir points (the market; the points are ONE wallet shared with the rumour sugoroku), and the rumour sugoroku progress (turns and checked squares). Old codes without a wig still read.
The checksum (FNV-1a over the text's UTF-16 units) only detects a broken paste; it is NOT a signature and proves nothing about who made the code."""
import base64
import json

ITEM_IDS = ["handkerchief", "tin", "soap", "bookmark", "glass", "notes", "poster", "pillow", "dice", "starmap", "songcard", "notebook"]      # the 12 goods of the game market
LIMITS = {"playlist": 20, "text": 40, "sections_min": 2, "sections_max": 4, "wigs": 8, "bag_max": 36, "bag_points_max": 999, "item_ids": ITEM_IDS, "rumour_turns_max": 400, "rumour_squares": 20, "outfit": {"coat": 6, "scarf": 4, "extra": 4}, "stage_keys": ["tried", "staged", "looked"]}
WIG_RANGES = {"hue": (0, 359), "size": (80, 120), "length": (60, 140)}
DEFAULT_STATE = {"v": 1, "face": None, "playlist": [], "h0": "", "h1": "", "rooms": {"d0": {"day": "", "sec": ["", ""]}, "d1": {"day": "", "sec": ["", ""]}}, "wig": None, "bag": None, "rumour": None, "outfit": None, "stage": None}


def fnv(s):
    h = 0x811C9DC5
    data = s.encode("utf-16-le")
    for i in range(0, len(data), 2):
        h ^= data[i] | (data[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return "%08x" % h


def encode(state):
    j = json.dumps(state, ensure_ascii=False, separators=(",", ":"))
    return base64.urlsafe_b64encode(j.encode("utf-8")).decode().rstrip("=") + "." + fnv(j)


def decode(code):
    b, _, ck = code.strip().rpartition(".")
    j = base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)).decode("utf-8")
    if fnv(j) != ck:
        raise ValueError("checksum")
    return validate(json.loads(j))


def _s(x):
    if not isinstance(x, str) or len(x) > LIMITS["text"]:
        raise ValueError("text")
    return x


def _i(x, lo, hi):
    if not isinstance(x, int) or isinstance(x, bool) or not lo <= x <= hi:
        raise ValueError("int")
    return x


def _wig(w):
    if w is None:
        return None
    fav = w["fav"]
    if not isinstance(fav, list) or len(fav) > LIMITS["wigs"] or len(set(fav)) != len(fav):
        raise ValueError("fav")
    out = {"id": _i(w["id"], 0, LIMITS["wigs"] - 1)}
    for k, (lo, hi) in WIG_RANGES.items():
        out[k] = _i(w[k], lo, hi)
    out["fav"] = [_i(x, 0, LIMITS["wigs"] - 1) for x in fav]
    return out


def _bag(b):
    if b is None:
        return None
    owned = b["owned"]
    if not isinstance(owned, list) or len(owned) > LIMITS["bag_max"] or any(x not in ITEM_IDS for x in owned):
        raise ValueError("bag")
    return {"points": _i(b["points"], 0, LIMITS["bag_points_max"]), "owned": list(owned)}


def _rumour(r):
    if r is None:
        return None
    done = r["done"]
    if not isinstance(done, list) or len(done) > LIMITS["rumour_squares"] or len(set(done)) != len(done):
        raise ValueError("done")
    return {"turns": _i(r["turns"], 0, LIMITS["rumour_turns_max"]), "done": sorted(_i(x, 0, LIMITS["rumour_squares"] - 1) for x in done)}


def _outfit(o):
    if o is None:
        return None
    out = {}
    for k, n in LIMITS["outfit"].items():
        out[k] = _i(o[k], 0, n - 1)
    out["hue1"] = _i(o["hue1"], 0, 359)
    out["hue2"] = _i(o["hue2"], 0, 359)
    return out


def _stage(s):
    if s is None:
        return None
    out = {}
    for k in LIMITS["stage_keys"]:
        if not isinstance(s[k], bool):
            raise ValueError("stage")
        out[k] = s[k]
    return out


def validate(o):
    if not isinstance(o, dict) or o.get("v") != 1:
        raise ValueError("version")
    face = o.get("face")
    if face is not None:
        _i(face, 0, 5)
    pl = o.get("playlist")
    if not isinstance(pl, list) or len(pl) > LIMITS["playlist"]:
        raise ValueError("playlist")
    rooms = {}
    for d in ("d0", "d1"):
        r = o["rooms"][d]
        sec = r["sec"]
        if not isinstance(sec, list) or not LIMITS["sections_min"] <= len(sec) <= LIMITS["sections_max"]:
            raise ValueError("sec")
        rooms[d] = {"day": _s(r["day"]), "sec": [_s(x) for x in sec]}
    return {"v": 1, "face": face, "playlist": [_s(x) for x in pl], "h0": _s(o["h0"]), "h1": _s(o["h1"]), "rooms": rooms, "wig": _wig(o.get("wig")), "bag": _bag(o.get("bag")), "rumour": _rumour(o.get("rumour")), "outfit": _outfit(o.get("outfit")), "stage": _stage(o.get("stage"))}


JS_CODE = r"""
var WR={hue:[0,359],size:[80,120],length:[60,140]};
function fresh(){return {v:1,face:null,playlist:[],h0:"",h1:"",rooms:{d0:{day:"",sec:["",""]},d1:{day:"",sec:["",""]}},wig:null,bag:null,rumour:null,outfit:null,stage:null}}
function fnv(s){var h=0x811c9dc5;for(var i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,0x01000193)>>>0}return ("00000000"+h.toString(16)).slice(-8)}
function enc(o){var j=JSON.stringify(o);return btoa(unescape(encodeURIComponent(j))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"")+"."+fnv(j)}
function str(x){if(typeof x!=="string"||x.length>L.text)throw new Error("text");return x}
function int(x,lo,hi){if(typeof x!=="number"||x%1!==0||x<lo||x>hi)throw new Error("int");return x}
function wigv(w){if(w===null||w===undefined)return null;if(!Array.isArray(w.fav)||w.fav.length>L.wigs)throw new Error("fav");var f=[];w.fav.forEach(function(i){int(i,0,L.wigs-1);if(f.indexOf(i)>=0)throw new Error("dup");f.push(i)});
  return {id:int(w.id,0,L.wigs-1),hue:int(w.hue,WR.hue[0],WR.hue[1]),size:int(w.size,WR.size[0],WR.size[1]),length:int(w.length,WR.length[0],WR.length[1]),fav:f}}
function bagv(b){if(b===null||b===undefined)return null;if(!Array.isArray(b.owned)||b.owned.length>L.bag_max)throw new Error("bag");b.owned.forEach(function(x){if(L.item_ids.indexOf(x)<0)throw new Error("item")});return {points:int(b.points,0,L.bag_points_max),owned:b.owned.slice()}}
function rumv(r){if(r===null||r===undefined)return null;if(!Array.isArray(r.done)||r.done.length>L.rumour_squares)throw new Error("done");var d=[];r.done.forEach(function(x){int(x,0,L.rumour_squares-1);if(d.indexOf(x)>=0)throw new Error("dup");d.push(x)});d.sort(function(a,b){return a-b});return {turns:int(r.turns,0,L.rumour_turns_max),done:d}}
function outv(o){if(o===null||o===undefined)return null;return {coat:int(o.coat,0,L.outfit.coat-1),scarf:int(o.scarf,0,L.outfit.scarf-1),extra:int(o.extra,0,L.outfit.extra-1),hue1:int(o.hue1,0,359),hue2:int(o.hue2,0,359)}}
function stagev(s){if(s===null||s===undefined)return null;var r={};L.stage_keys.forEach(function(k){if(typeof s[k]!=="boolean")throw new Error("stage");r[k]=s[k]});return r}
function validate(o){if(!o||typeof o!=="object"||o.v!==1)throw new Error("v");var f=o.face;if(f!==null&&f!==undefined)int(f,0,5);
  if(!Array.isArray(o.playlist)||o.playlist.length>L.playlist)throw new Error("pl");var r={};["d0","d1"].forEach(function(d){var q=o.rooms[d];if(!Array.isArray(q.sec)||q.sec.length<L.sections_min||q.sec.length>L.sections_max)throw new Error("sec");r[d]={day:str(q.day),sec:q.sec.map(str)}});
  return {v:1,face:(f===undefined?null:f),playlist:o.playlist.map(str),h0:str(o.h0),h1:str(o.h1),rooms:r,wig:wigv(o.wig),bag:bagv(o.bag),rumour:rumv(o.rumour),outfit:outv(o.outfit),stage:stagev(o.stage)}}
function hashCode(){var h=location.hash;if(h.indexOf("#code=")!==0)return "";try{return decodeURIComponent(h.slice(6))}catch(e){return ""}}
function dec(c){var i=c.trim().lastIndexOf(".");if(i<0)throw new Error("fmt");var b=c.trim().slice(0,i).replace(/-/g,"+").replace(/_/g,"/");while(b.length%4)b+="=";var j=decodeURIComponent(escape(atob(b)));if(fnv(j)!==c.trim().slice(i+1))throw new Error("ck");return validate(JSON.parse(j))}
""".strip()
