import importlib.util
import json
import pathlib
import re

NS = pathlib.Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("se", NS / "deck/skincare_education.py")
se = importlib.util.module_from_spec(sp)
sp.loader.exec_module(se)
J = json.loads((NS / "play/skincare_education.json").read_text(encoding="utf-8"))


def test_one_unit_per_profile_fairy_with_closed_questions():
    prof = json.loads((NS / "play/fairy_shampoo_profiles.json").read_text(encoding="utf-8"))
    assert [u["fairy"] for u in J["units"]] == [p["fairy"] for p in prof["profiles"]]                  # the same five fairies
    for u in J["units"]:
        q = u["question"]
        assert len(u["points"]) == 3 and len(q["choices"]) == 3 and 0 <= q["answer"] < 3
        assert "かんけい ない" in q["choices"][q["answer"]] or q["choices"][q["answer"]] in ("多い 成分", "つかうのを やめる", "ぬめりが なくなる まで", "読んで たしかめる")
    assert json.loads(json.dumps(se.build(), sort_keys=True)) == J


def test_no_recommendation_no_effect_claim_as_fact_no_price():
    body = json.dumps([u["points"] + [u["question"]["q"]] for u in J["units"]], ensure_ascii=False)
    for bad in ("おすすめ", "最高", "一番", "効く", "治る", "治す", "円", "成分が", "うるおう", "発毛"):
        assert bad not in body, bad
    assert "皮膚科" in body and "診断" in body
    assert "メーカーの 公式ショップ" in (NS / "docs/skincare_education.md").read_text(encoding="utf-8") and "short quotes only" in J["practice"]["source"]
    assert "Botanience" in J["practice"]["brands_on_the_shop"] and "公式の ブランド" in J["practice"]["botanience_note"] and "まちがい" in J["practice"]["botanience_note"]
    assert all(len(s) < 60 for s in J["practice"]["sentences"])                                                  # short quotes, not the page
    assert any("quoted as 'it says'" in r for r in J["rules"]) and any("no diagnosis" in r for r in J["rules"])


def test_the_unread_site_is_recorded_as_pending_and_nothing_is_invented():
    assert "prices not recorded" in J["pending"]["status"] and len(J["pending"]["what_waits"]) == 2
    assert not re.search(r"https?://|@|￥|円", json.dumps(J, ensure_ascii=False))                                    # no address, no price


def test_paper_records_the_education():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("skincare_education", "ラベルの読み方", "パッチテスト", "公式のブランド", "価格は記録しない"))
