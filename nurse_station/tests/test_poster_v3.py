import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("poster_v3", NS / "deck/poster_v3.py")
p3 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(p3)
S = json.loads((NS / "play/poster_v3.json").read_text(encoding="utf-8"))
HTML = (NS / "play/poster_v3.html").read_text(encoding="utf-8")


def test_valid_current_deterministic_and_code_drawn():
    assert p3.check(S, HTML) is True and HTML == p3.build_html(S) and "<image" not in HTML and "data:image" not in HTML and 'style="' not in HTML
    assert "<polygon" in HTML and "<mask" in HTML and sum(S["scoring"]["scores"].values()) == 77 and "音楽を研究する人と、舞台のために" in HTML


def test_personas_are_invented_adults_with_tastes_as_features_and_no_titles_or_real_people():
    a, b = S["personas"]
    assert {a["role"], b["role"]} == {"音楽研究者", "舞台の踊り手"} and all(p["invented"] and p["adult"] and not p["real_person_used"] and not p["film_titles_named"] for p in S["personas"])
    assert "『" not in json.dumps(S["personas"], ensure_ascii=False) and "「" not in json.dumps(S["personas"], ensure_ascii=False)


def test_the_exchange_is_between_invented_characters_respectful_and_stoppable_not_romantic_role_play_with_the_owner():
    assert S["interaction"]["claude_plays_a_romantic_partner"] is False and S["interaction"]["between_invented_characters_only"] is True and S["interaction"]["may_stop_any_time"] is True and S["interaction"]["sexual_content"] is False
    assert len(S["conversation"]) == 6 and "話したくなければ、やめてもかまいません" in HTML and "休んでもかまいません" in HTML


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["personas"].pop(), "two invented"), (lambda s: s["personas"][0].update(film_titles_named=True), "two invented"), (lambda s: s["personas"][1].update(adult=False), "two invented"), (lambda s: s["personas"][0].update(role="医師"), "a music researcher"),
    (lambda s: s["conversation"].pop(), "six short"), (lambda s: s["conversation"][0].update(who="誰か"), "six short"), (lambda s: s["interaction"].update(claude_plays_a_romantic_partner=True), "between invented"),
    (lambda s: s["interaction"].update(pressure=True), "between invented"), (lambda s: s["scoring"]["scores"].update({"色": 30}), "five items"), (lambda s: s.update(note="x"), "must state"), (lambda s: s["conversation"][2].update(line="セクシーですね"), "banned"),
])
def test_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        p3.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [(lambda h: h.replace("</body>", "<script>1</script></body>"), "pinned"), (lambda h: h.replace("<polygon", "<g"), "knockout"), (lambda h: h.replace("話したくなければ、やめてもかまいません", ""), "knockout"), (lambda h: h.replace("<rect ", '<rect style="fill:red" ', 1), "pinned")])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        p3.check(S, mut(HTML))
