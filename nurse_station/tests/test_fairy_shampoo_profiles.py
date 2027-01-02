import importlib.util
import json
import pathlib
import re
import subprocess
import sys

NS = pathlib.Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("fsp", NS / "deck/fairy_shampoo_profiles.py")
fsp = importlib.util.module_from_spec(sp)
sp.loader.exec_module(fsp)
J = json.loads((NS / "play/fairy_shampoo_profiles.json").read_text(encoding="utf-8"))
MD = (NS / "docs/fairy_shampoo_profiles.md").read_text(encoding="utf-8")


def test_reproducible_and_each_fairy_has_one_product_and_three_lines():
    before = ((NS / "play/fairy_shampoo_profiles.json").read_bytes(), (NS / "docs/fairy_shampoo_profiles.md").read_bytes())
    subprocess.run([sys.executable, str(NS / "deck/fairy_shampoo_profiles.py")], check=True, capture_output=True)
    assert before == ((NS / "play/fairy_shampoo_profiles.json").read_bytes(), (NS / "docs/fairy_shampoo_profiles.md").read_bytes())
    names = [p["fairy"] for p in J["profiles"]]
    assert names == ["ヤロウ", "ソレル", "カラ", "モル", "紫(ゆかり)"] and len({p["product"] for p in J["profiles"]}) == 5
    assert all(len(p["lines"]) == 3 and p["product"] in J["products"] for p in J["profiles"]) and [o["product"] for o in J["open_slots"]] == ["sunnys"]
    known = json.loads((NS / "play/fairy_play.json").read_text(encoding="utf-8"))["characters"]
    assert {c["name"] for c in known.values()} >= {"ヤロウ", "ソレル", "カラ", "モル"}                          # the fairies are the play's own characters


def test_no_claims_no_prices_no_superlatives_in_the_catch_phrases():
    lines = [l for p in J["profiles"] for l in p["lines"]]
    assert len(lines) == 15 and len(set(lines)) == 15
    bad = ["髪を", "肌", "治", "効く", "効果", "うるおい", "ダメージ", "成分", "配合", "円", "最高", "一番", "No.1", "NO.1", "おすすめ", "人気", "発毛", "頭皮", "健康", "医"]
    for l in lines:
        assert not [b for b in bad if b in l], l                                                               # how it looks and where it is used, never what it does
    assert all(len(l) <= 24 for l in lines)


def test_the_pictures_are_recorded_but_not_stored_and_the_second_maker_is_left_empty():
    ri = J["reference_images"]
    assert ri["stored"] is False and "public" in ri["why"] and len(ri["records"]) == 3
    assert all(re.fullmatch(r"[0-9a-f]{64}", r["sha256"]) for r in ri["records"]) and len({r["sha256"] for r in ri["records"]}) == 3
    repo_imgs = [p for p in NS.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg") and "mintvell" in p.name.lower()]
    assert not repo_imgs
    assert J["second_maker"]["profiles"] == [] and J["second_maker"]["status"] == "empty" and "guessed" in J["second_maker"]["why"]
    assert "メーカーの同意はまだない" in MD and "ボタニエンス シャンプー 50ml" in MD and "prices are deliberately not recorded" in J["maker"]
    assert set(J["shop_seen"]) >= {"Mintvell", "Botanience", "R-21"} and not re.search(r"￥|円", json.dumps(J, ensure_ascii=False)) and "リズム社" in MD
    assert any("permission of the maker" in r for r in J["rules"]) and any("not endorsed" in r or "endorsed by" in r for r in J["rules"])


def test_no_url_address_or_logo_and_paper_records_it():
    text = json.dumps(J, ensure_ascii=False)
    assert not re.search(r"https?://|@|\.(png|jpe?g|webp)\b", text)
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("fairy_shampoo_profiles", "公開", "保存しない", "リズム社"))
