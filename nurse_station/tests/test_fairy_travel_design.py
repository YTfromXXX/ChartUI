import json
import pathlib
import re
import subprocess
import sys

NS = pathlib.Path(__file__).resolve().parents[1]
J = json.loads((NS / "play/fairy_travel_design.json").read_text(encoding="utf-8"))
MD = (NS / "docs/fairy_travel_design.md").read_text(encoding="utf-8")


def test_reproducible_and_a_design_only():
    before = ((NS / "play/fairy_travel_design.json").read_bytes(), (NS / "docs/fairy_travel_design.md").read_bytes())
    subprocess.run([sys.executable, str(NS / "deck/fairy_travel_design.py")], check=True, capture_output=True)
    assert before == ((NS / "play/fairy_travel_design.json").read_bytes(), (NS / "docs/fairy_travel_design.md").read_bytes())
    assert "design only" in J["status"] and "設計だけ" in MD and J["pictures"]["stored"] is False


def test_honeycomb_has_six_unranked_types_and_a_centre():
    h = J["honeycomb"]
    assert len(h["cells"]) == 6 and len(set(h["cells"])) == 6 and h["centre"].startswith("あなた") and "seven hexagons" in h["idea"]
    assert any("no type is ranked" in r for r in h["rules"]) and any("never from a real face" in r for r in h["rules"])
    assert "not built" in J["diagnosis_flow"]["real_camera"] and "nothing stored or sent" in J["diagnosis_flow"]["real_camera"]


def test_the_driver_never_sees_the_game_and_no_real_navigation_is_claimed():
    c = J["travel_log"]["car_navigation"]
    assert "not possible from here" in c["integration"] and "never shown to a driver" in c["safety_rule"] and "passenger or the car is stopped" in c["safety_rule"]
    assert J["travel_log"]["slots"] == ["誰が", "誰と", "いつ", "どこへ", "何を買うか"] and "no payment" in J["travel_log"]["buying"]
    assert "運転する人には、ゲームの画面を出さない" in MD


def test_news_humour_invents_no_facts_and_names_no_real_people():
    n = J["news_humour"]
    assert "invented DEMO" in n["rule"] and "no real person is named" in n["rule"] and len(n["samples"]) == 3 and all("(デモ)" in s for s in n["samples"])
    blob = json.dumps(J, ensure_ascii=False)
    for bad in ("トランプ", "Trump", "グリーンランド", "スピルバーグ", "ピクサー", "Pixar", "Spielberg"):
        assert bad not in blob and bad not in MD, bad                                            # no real person, studio or real event is named
    assert "styles only" in J["look"]["note"]


def test_fairies_are_fully_dressed_and_the_pictures_are_handled_safely():
    fd = J["fairy_dressing"]
    assert "fully and plainly dressed" in fd["clothes"] and any("nudity" in x for x in fd["never"]) and any("real person" in x for x in fd["never"])
    recs = J["pictures"]["records"]
    assert [r["n"] for r in recs] == [1, 2, 3, 4, 5, 6] and recs[1]["use"] == "none" and "sexualised figures and real people" in J["pictures"]["not_used_why"]
    assert not re.search(r"https?://|@|\.(png|jpe?g|webp)\b", json.dumps(J, ensure_ascii=False))


def test_paper_records_the_design():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("fairy_travel_design", "ハニカムラブ", "運転する人", "同乗者"))
