import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("ch7_plan", NS / "deck/ch7_plan.py")
cp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(cp)
P = cp.load()
L = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
DECK = json.loads((NS / "deck/deck_plan.json").read_text(encoding="utf-8"))
BRANCH = json.loads((NS / "play/gem_branches.json").read_text(encoding="utf-8"))


def test_plan_is_valid_and_shares_25_apis_luna_five_and_each_fairy_four():
    assert cp.check(P, L) is True
    from collections import Counter
    assert Counter(c["speaker"] for c in P["clicks"]) == {"luna6": 5, "red": 4, "blue": 4, "green": 4, "yellow": 4, "purple": 4}
    assert [c["n"] for c in P["clicks"]] == list(range(151, 176)) and len(P["apis"]) == 25 and len({a["url"] for a in P["apis"].values()}) == 25
    assert [c["speaker"] for c in P["clicks"]][:7] == ["luna6", "red", "blue", "green", "yellow", "purple", "luna6"]


def test_luna_holds_only_llm_entrances_with_user_held_keys_and_fairies_hold_data_apis():
    for c in P["clicks"]:
        a = P["apis"][c["api"]]
        assert (c["speaker"] == "luna6") == (a["kind"] == "llm")
        if a["kind"] == "llm":
            assert "user-held" in a["auth"] and "鍵は、ここに入れません" in a["text"]
    assert {a["name"] for a in P["apis"].values() if a["kind"] == "llm"} == {"OpenAI API", "Anthropic Claude API", "Google Gemini API", "Mistral API", "Hugging Face Inference Providers"}
    assert any("Luna-6 cannot sign" in g for g in P["guards"]) and any("canExecute is false" in g for g in P["guards"])


def test_every_api_names_its_product_search_catalog_address_and_honest_address_status():
    for i, a in P["apis"].items():
        assert a["product"] and a["search_query"] and a["catalog"] and a["url"].startswith("https://") and a["status"] == "想定"
        assert a["url_status"] in ("search-confirmed", "memory-unconfirmed")
    conf = [i for i, a in P["apis"].items() if a["url_status"] == "search-confirmed"]
    mem = [i for i, a in P["apis"].items() if a["url_status"] == "memory-unconfirmed"]
    assert len(conf) + len(mem) == 25 and {"luna_openai", "luna_anthropic", "luna_gemini", "luna_mistral", "luna_hf", "red_color", "blue_wayback", "green_frankfurter", "green_coingecko", "purple_nager", "purple_geonames"} <= set(mem)
    assert {"red_met", "red_aic", "green_estat", "yellow_radar", "purple_countries", "blue_crossref", "blue_openalex", "yellow_rawg", "red_marine"} <= set(conf)
    cl = {c["id"]: c for c in L["claims"]}
    assert cl["C93"]["status"] == "search-gap" and cl["C91"]["status"] == "reported" and cl["C92"]["status"] == "reported"


def test_no_key_price_address_pressure_or_trade_wording_and_rest_offers_are_present():
    blob = json.dumps(P, ensure_ascii=False)
    assert "@" not in blob and "sk-" not in blob
    for n in (160, 170, 175):
        assert "休んでもかまいません" in [c for c in P["clicks"] if c["n"] == n][0]["rest_offer"]
    assert sum("rest_offer" in c for c in P["clicks"]) == 3 and P["clicks"][0]["title_card"] == "いたわり: 赤い港の姿"
    assert all("読むだけ" in P["apis"][i]["text"] for i in ("green_frankfurter", "green_coingecko"))
    assert P["apis"]["green_coingecko"]["text"].count("財布もありません") == 1


def test_chapter_7_outline_points_at_the_plan_and_the_gem_branches_still_cover_the_same_five_gems():
    s7 = DECK["sections"][6]
    assert s7["planned"]["api_plan"].startswith("play/ch7_api_plan.json") and s7["detail"] == "detailed"
    assert set(P["speakers"]) - {"luna6"} == {"red", "blue", "green", "yellow", "purple"} and {g.replace("gem", "").lower() for g in BRANCH["branches"]} == set(P["speakers"]) - {"luna6"}


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["clicks"].pop(), "25 clicks"), (lambda p: p["clicks"][1].update(speaker="luna6"), "Luna-6 holds"), (lambda p: p["clicks"][0].update(speaker="red"), "Luna-6 holds"),
    (lambda p: p["clicks"][1].update(text="違う文"), "matches its API"), (lambda p: p["clicks"][1].update(text="あ" * 61), "short plain"),
    (lambda p: p["apis"]["luna_openai"].update(auth="key"), "user"), (lambda p: p["apis"]["red_met"].update(auth="secret token"), "user-held or unconfirmed"),
    (lambda p: p["apis"]["red_met"].update(url="http://x"), "https"), (lambda p: p["apis"]["red_met"].update(url_status="ok"), "https address"), (lambda p: p["apis"]["red_met"].update(status="接続済み"), "https address"),
    (lambda p: p["apis"]["red_met"].update(product=""), "required"), (lambda p: p["apis"]["red_met"].update(terms_note="月額10ドル"), "price"),
    (lambda p: p["apis"]["red_met"].update(terms_note="今すぐ使える"), "banned"), (lambda p: p["apis"]["green_coingecko"].update(terms_note="投資に使える"), "banned"),
    (lambda p: p.update(guards=p["guards"][:4]), "five guards"), (lambda p: p["clicks"][9].pop("rest_offer", None), "rest offer"), (lambda p: p["clicks"][0].pop("title_card"), "title card"),
    (lambda p: p["catalogs"].pop(), "four catalogs"), (lambda p: p["speakers"].pop("purple"), "six speakers"), (lambda p: p.update(claims=["C999"]), "claims exist"),
    (lambda p: p.update(note="plan"), "must state"), (lambda p: p["apis"]["red_met"].update(terms_note="sk-" + "a" * 30), "key-like"),
    (lambda p: p["apis"]["red_met"].update(terms_note="a" + chr(64) + "b.example"), "key-like|address"),
])
def test_the_checker_rejects_unsafe_plans(edit, needle):
    p = copy.deepcopy(P)
    edit(p)
    with pytest.raises(cp.Ch7Error, match=needle):
        cp.check(p, L)
