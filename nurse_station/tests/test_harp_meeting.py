import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("harp_meeting", NS / "deck/harp_meeting.py")
hm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(hm)
S = json.loads((NS / "play/harp_meeting.json").read_text(encoding="utf-8"))
HTML = (NS / "play/harp_meeting.html").read_text(encoding="utf-8")


def test_valid_current_deterministic_and_the_philosophy_is_stated_as_a_plan_not_built():
    assert hm.check(S, HTML) is True and HTML == hm.build_html(S)
    assert S["philosophy"] in HTML and S["status"] == "a plan, not built" and S["hologram_device_built"] is False and "まだ作っていません" in HTML


def test_two_scoring_frames_sum_and_are_a_provisional_view():
    assert [f["id"] for f in S["scoring_frames"]] == ["look", "philosophy_fit"]
    assert [sum(f["scores"].values()) for f in S["scoring_frames"]] == [76, 60]
    assert "合計(仮)" in HTML and "私の見立て" in HTML


def test_meetings_are_invented_the_chair_neither_votes_nor_signs_and_nothing_is_decided():
    assert len(S["meetings"]) == 3 and all(not m["chair_votes"] and not m["chair_signs"] and not m["decided"] and len(m["voices"]) == 5 for m in S["meetings"])
    assert "決めるのは、あなた" in HTML


def test_harp_pictures_are_code_drawn_and_the_photos_are_neither_stored_nor_copied():
    assert all(p["drawn_by"] == "code" and p["source_picture_stored"] is False and p["copied"] is False for p in S["harp_pictures"]) and HTML.count("<svg") == 2 and "<image" not in HTML and "data:image" not in HTML


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s.update(philosophy="x"), "philosophy as given"), (lambda s: s.update(hologram_device_built=True), "philosophy as given"), (lambda s: s["scoring_frames"].pop(), "two scoring frames"), (lambda s: s["scoring_frames"][0]["scores"].update({"構図": 25}), "two scoring frames"),
    (lambda s: s["meetings"].pop(), "three invented"), (lambda s: s["meetings"][0].update(chair_votes=True), "three invented"), (lambda s: s["meetings"][1].update(decided=True), "three invented"), (lambda s: s["harp_pictures"][0].update(copied=True), "two harp pictures"),
    (lambda s: s["harp_pictures"][1].update(source_picture_stored=True), "two harp pictures"), (lambda s: s.update(note="x"), "must state"), (lambda s: s["meetings"][0].update(proposal="今すぐ"), "banned"),
])
def test_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        hm.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [(lambda h: h.replace("</body>", "<script>1</script></body>"), "pinned"), (lambda h: h.replace("まだ作っていません", ""), "states the philosophy"), (lambda h: h.replace("</body>", '<a href="x">x</a></body>'), "pinned")])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        hm.check(S, mut(HTML))
