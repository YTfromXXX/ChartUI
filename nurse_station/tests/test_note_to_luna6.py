import json
import pathlib
import re
import subprocess
import sys

NS = pathlib.Path(__file__).resolve().parents[1]
J = json.loads((NS / "play/note_to_luna6.json").read_text(encoding="utf-8"))


def test_the_note_is_reproducible_and_leaves_every_slot_empty():
    before = {p: (NS / p).read_bytes() for p in ("play/note_to_luna6.json", "docs/note_to_luna6.md")}
    subprocess.run([sys.executable, str(NS / "deck/note_to_luna6.py")], check=True, capture_output=True)
    assert before == {p: (NS / p).read_bytes() for p in before}
    assert [s["rank"] for s in J["answer_slots"]] == [1, 2, 3]
    assert all(s["game"] is None and s["why_in_one_line"] is None for s in J["answer_slots"])          # nothing is chosen on her behalf
    assert "waiting" in J["status"] and J["request"]["count"] == 3


def test_the_note_is_honest_about_how_it_reaches_her_and_stores_nothing_foreign():
    assert "no inbox" in J["how_it_reaches_her"] and "does not run anything" in J["how_it_reaches_her"]
    text = json.dumps(J, ensure_ascii=False)
    assert "not stored" in text and "is not used in the app" in J["not_used"]
    assert not re.search(r"https?://|@|data:image|\.(png|jpe?g|webp)\b", text)                       # no link, address or image reference
    assert any("skip" in r for r in J["rules_for_the_answer"]) and any("no screenshots, logos" in r for r in J["rules_for_the_answer"])
    assert "確認待ち" in (NS / "docs/note_to_luna6.md").read_text(encoding="utf-8")


def test_paper_records_the_note():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("note_to_luna6", "受信箱", "空の欄"))
