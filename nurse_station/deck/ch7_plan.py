"""Checker for play/ch7_api_plan.json: chapter 7 as 25 API assumptions shared between five gem fairies and Luna-6. Nothing is called; no key is stored. Offline."""
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
PRESSURE = ("今すぐ", "至急", "限定", "後悔", "見逃", "急い", "必ず")
TRADE = ("買うべき", "売るべき", "投資", "儲か", "稼げ", "取引します", "購入します", "署名します")
PRICE = re.compile(r"[0-9０-９]+\s*(円|ドル|USD|\$|%|％)")
KEYISH = re.compile(r"(sk-[A-Za-z0-9]{10,}|AIza[0-9A-Za-z_-]{20,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{10,}|[A-Za-z0-9_\-+/=]{40,})")
ADDRESS = re.compile(r"\S+@\S+")
OWNERS = ["luna6", "red", "blue", "green", "yellow", "purple"]
URLST = {"search-confirmed", "memory-unconfirmed"}


class Ch7Error(ValueError):
    pass


def load(rel="play/ch7_api_plan.json"):
    return json.loads((NS / rel).read_text(encoding="utf-8"))


def check(p, ledger=None):
    if p.get("format") != "ch7-api-plan/1" or p.get("isProvisional") is not True:
        raise Ch7Error("not a provisional ch7-api-plan/1")
    for needle in ("API ASSUMPTION plan", "NOTHING is called", "no key, token or account is stored", "no price or limit is promised", "memory-unconfirmed", "NOT opened"):
        if needle not in p["note"]:
            raise Ch7Error("note must state: " + needle)
    if p["chapter"]["clicks"] != [151, 175] or p["chapter"]["title"] != "いたわり: 赤い港の姿":
        raise Ch7Error("chapter 7 is clicks 151-175 with its title")
    if set(p["speakers"]) != set(OWNERS):
        raise Ch7Error("six speakers")
    apis, clicks = p["apis"], p["clicks"]
    if len(apis) != 25 or [c["n"] for c in clicks] != list(range(151, 176)) or sorted(c["api"] for c in clicks) != sorted(apis):
        raise Ch7Error("25 clicks, one distinct API each")
    cat = {c["id"] for c in p["catalogs"]}
    if cat != {"public-apis", "APIs.guru", "postman", "rapidapi"} or any(c["url_status"] not in URLST or not c["url"].startswith("https://") for c in p["catalogs"]):
        raise Ch7Error("four catalogs with https addresses and a status")
    share = {o: 0 for o in OWNERS}
    for c in clicks:
        a = apis[c["api"]]
        share[c["speaker"]] += 1
        if c["speaker"] not in OWNERS or (c["speaker"] == "luna6") != (a["kind"] == "llm"):
            raise Ch7Error("Luna-6 holds the LLM entrances and the fairies hold the data APIs")
        if not 1 <= len(c["text"]) <= 60 or any(ch in c["text"] for ch in "<>@\n"):
            raise Ch7Error("click %d: a short plain line" % c["n"])
        if c["text"] != a["text"]:
            raise Ch7Error("click %d: the line matches its API" % c["n"])
        for f in ("name", "product", "search_query", "url", "url_status", "auth", "auth_status", "terms_note", "catalog"):
            if not a[f]:
                raise Ch7Error("%s: %s is required" % (c["api"], f))
        if not a["url"].startswith("https://") or a["url_status"] not in URLST or a["auth_status"] not in URLST or a["status"] != "想定":
            raise Ch7Error("%s: https address, known statuses, and only an assumption" % c["api"])
        if a["kind"] == "llm" and "user-held" not in a["auth"]:
            raise Ch7Error("%s: an LLM key stays with its user" % c["api"])
        if a["auth"] not in ("none", "none (non-commercial)") and not any(w in a["auth"] for w in ("user-held", "unconfirmed", "reported by third parties")):
            raise Ch7Error("%s: any key or token is user-held or unconfirmed" % c["api"])
    if share["luna6"] != 5 or any(share[o] != 4 for o in OWNERS[1:]):
        raise Ch7Error("Luna-6 five, each fairy four")
    text = "\n".join(c["text"] for c in clicks) + "\n" + json.dumps(apis, ensure_ascii=False) + json.dumps(p["catalogs"], ensure_ascii=False)
    for w in PRESSURE + TRADE:
        if w in text:
            raise Ch7Error("banned wording: " + w)
    if PRICE.search(text):
        raise Ch7Error("no price or limit is promised")
    scan = {k: v for k, v in p.items() if k not in ("apis", "catalogs")}
    scan["apis"] = {i: {k: v for k, v in a.items() if k != "url"} for i, a in apis.items()}       # addresses are long on purpose; every other field is scanned
    if KEYISH.search(json.dumps(scan, ensure_ascii=False)) or ADDRESS.search(json.dumps(p, ensure_ascii=False)):
        raise Ch7Error("no key-like string and no address")
    for c in clicks:
        if (c["n"] in (160, 170, 175)) != ("rest_offer" in c) or ("rest_offer" in c and "休んでもかまいません" not in c["rest_offer"]):
            raise Ch7Error("a rest offer at clicks 160, 170 and 175")
    if clicks[0].get("title_card") != p["chapter"]["title"]:
        raise Ch7Error("click 151 opens with the title card")
    g = [apis[c["api"]] for c in clicks if c["speaker"] == "green"]
    if not any("読むだけ" in a["text"] for a in g if a["id"] in ("green_frankfurter", "green_coingecko")):
        raise Ch7Error("market-price entries say read-only")
    if ledger is not None:
        status = {c["id"]: c["status"] for c in ledger["claims"]}
        if any(x not in status or status[x] == "verified" for x in p["claims"]):
            raise Ch7Error("claims exist and none is verified")
    if len(p["guards"]) != 5:
        raise Ch7Error("five guards")
    return True
