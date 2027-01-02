import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("poster_v2", NS / "deck/poster_v2.py")
pv = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pv)
S = json.loads((NS / "play/poster_v2.json").read_text(encoding="utf-8"))
HTML = (NS / "play/poster_v2.html").read_text(encoding="utf-8")
GAD = (NS / "play/eye_gadget.svg").read_text(encoding="utf-8")


def test_valid_current_deterministic_and_nothing_from_the_materials_is_stored():
    assert pv.check(S, HTML, GAD) is True and HTML == pv.build_html(S) and GAD == pv.gadget_svg()
    assert all(f["stored"] is False and f["copied"] is False for f in S["features_read_in_words"]) and not list((NS / "play").glob("poster_v2*.png")) and "<image" not in HTML and "data:image" not in HTML


def test_logo_is_a_text_only_knockout_and_the_gadget_is_a_separate_transparent_plain_svg():
    assert "<mask" in HTML and "Sonnet Browser" in HTML and S["logo"]["method"] == "text-only knockout by a mask" and S["logo"]["source_logo_file_seen"] is False
    assert "<rect" in GAD and "<text" not in GAD and 'fill="#f4efe6"' not in GAD and S["gadget"]["composited_on_owner_photos"] is False


def test_the_wheel_uses_our_own_attributes_only():
    assert S["wheel"]["sectors"] == ["形", "お団子", "色", "大きさ"] and S["wheel"]["names_from_material_2_used"] is False
    for w in ("Kush", "Haze", "Skunk", "Flavor", "™"):
        assert w not in HTML


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["features_read_in_words"][0].update(stored=True), "four materials"), (lambda s: s["features_read_in_words"].pop(), "four materials"), (lambda s: s["logo"].update(source_logo_file_seen=True), "logo"),
    (lambda s: s["gadget"].update(composited_on_owner_photos=True), "gadget"), (lambda s: s["gadget"].update(brand_marks=True), "gadget"), (lambda s: s["wheel"].update(names_from_material_2_used=True), "wheel"),
    (lambda s: s["wheel"].update(sectors=["a"]), "wheel"), (lambda s: s.update(note="x"), "must state"), (lambda s: s["gadget"].update(name="今すぐ"), "banned"),
])
def test_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pv.check(s, HTML, GAD)


@pytest.mark.parametrize("mut,needle", [(lambda h: h.replace("</body>", "<script>1</script></body>"), "pinned"), (lambda h: h.replace("<mask", "<g"), "knockout"), (lambda h: h.replace("</body>", '<a href="https://x">x</a></body>'), "pinned"), (lambda h: h.replace("<rect ", '<rect style="fill:red" ', 1), "pinned")])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pv.check(S, mut(HTML), GAD)
