import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("poster_plan", NS / "deck/poster_plan.py")
pp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pp)
S = json.loads((NS / "play/poster_plan.json").read_text(encoding="utf-8"))
HTML = (NS / "play/poster_plan.html").read_text(encoding="utf-8")


def test_valid_current_deterministic_and_original():
    assert pp.check(S, HTML) is True and HTML == pp.build_html(S) and "<script" not in HTML and "<image" not in HTML and "href=" not in HTML
    assert [e["id"] for e in S["example_sheets"]] == ["gemini_candy", "sonnet_browser"]


def test_no_real_person_no_third_party_mark_and_refusals_recorded():
    assert "Monroe" not in HTML and "植村" not in HTML and "蜷川" not in HTML and len(S["refused"]) == 3 and all(not e["real_person_used"] for e in S["example_sheets"])
    assert S["poster"]["third_party_marks"] is False and len(S["marketing_rules"]) == 7 and "Monroe" not in json.dumps({k: v for k, v in S.items() if k != "refused"}, ensure_ascii=False)


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["example_sheets"][0].update(real_person_used=True), "two invented"), (lambda s: s["example_sheets"][1]["scores"].update({"形の読み取り": 100}), "two invented"),
    (lambda s: s["poster"].update(photos_used=True), "original poster"), (lambda s: s["poster"].update(licence_statement=True), "original poster"), (lambda s: s["refused"].pop(), "three refused"),
    (lambda s: s["marketing_rules"].append("x"), "seven"), (lambda s: s["poster"].update(name="今すぐ買う"), "banned"), (lambda s: s.update(note="poster"), "must state"),
])
def test_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pp.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [(lambda h: h.replace("</body>", "<script>1</script></body>"), "no script"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pinned"), (lambda h: h.replace("</body>", '<a href="https://x">x</a></body>'), "no script")])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pp.check(S, mut(HTML))
