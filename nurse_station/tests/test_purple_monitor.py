import copy
import importlib.util
import json
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("purple_monitor", NS / "deck/purple_monitor.py")
pm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pm)
S = json.loads((NS / "play/purple_back_monitor.json").read_text(encoding="utf-8"))
HTML = (NS / "play/purple_back_monitor.html").read_text(encoding="utf-8")


def test_spec_and_drawing_are_valid_and_the_html_is_current_and_deterministic():
    assert pm.check_spec(S, HTML) is True
    assert HTML == pm.build_html() == pm.build_html()
    assert len(HTML) < 60000


def test_the_drawing_has_24_vertebrae_five_skull_like_arch_pairs_and_eight_motifs():
    svg = pm.build_svg()
    assert svg.count('rx="') >= 24 and len(re.findall(r'class="motif m\d"', svg)) == 8
    assert svg.count("<polygon") >= 10 + 9 * 2 * 0                       # five arches x two sides = ten skull-like polygons (plus tiger stripes)
    skulls = re.findall(r'<polygon points="[^"]+" fill="#2a2350"', svg)
    assert len(skulls) == 10
    assert [m for m in re.findall(r'data-motif="(\w+)"', svg)] == pm.MOTIFS == S["layers"][3]["names"]


def test_the_loop_is_slow_flash_free_endless_and_can_be_stopped_with_reduced_motion_respected():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    assert "animation:fade 80s linear infinite" in css and "@keyframes fade{0%{opacity:0}3%{opacity:1}10%{opacity:1}13%{opacity:0}100%{opacity:0}}" in css
    slot, ramp = pm.LOOP_S * 0.125, pm.LOOP_S * 0.03
    assert slot == pm.SLOT_S == S["loop"]["slot_seconds"] and ramp >= 2 and S["loop"]["flashes_per_second"] == 0 and S["loop"]["endless"]
    assert ".paused .motif{animation-play-state:paused}" in css and "prefers-reduced-motion:reduce" in css and ".m1{opacity:1}" in css
    delays = [int(x) for x in re.findall(r"\.m\d\{animation-delay:(\d+)s\}", css)]
    assert delays == [0, 10, 20, 30, 40, 50, 60, 70]


def test_the_page_is_self_contained_pinned_by_hashes_and_the_controls_do_only_what_they_say():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    assert "toggle('paused')" in js and "textContent" in js and "1200000" in js and "目を休めてもかまいません" in js
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "localStorage", "eval(", "document.cookie", "new Function"):
        assert bad not in js, bad
    assert "default-src 'none'" in HTML and "form-action 'none'" in HTML and "<image" not in HTML and "<canvas" not in HTML
    assert "blocking" in S["controls"] and S["controls"]["blocking"] is False and S["controls"]["soft_rest_minutes"] == 20


def test_fiction_no_gore_no_nudity_no_scan_no_reproduction_and_unity_is_design_only():
    assert "no real person's back" in S["note"] and "no scan" in S["note"] and "not a reproduction" in S["note"] and "no gore, no nudity" in S["note"]
    u = S["unity"]
    assert u["status"] == "設計のみ" and u["budget_provisional"] is True and not u["network"] and not u["camera"] and not u["stores_data"]
    i = S["inspiration"]
    assert i["reproduces"] is False and i["traces"] is False and i["images_used"] is False
    blob = json.dumps({k: v for k, v in S.items() if k not in ("note", "guards", "inspiration")}, ensure_ascii=False)
    for w in ("血", "裸", "露出", "殺", "解剖", "今すぐ", "限定", "必ず"):
        assert w not in blob, w
    prof = json.loads((NS / "play/gem_purple_profile.json").read_text(encoding="utf-8"))
    assert prof["fictional"] is True and "顔は描かない" in prof["look"]["note"]


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["layers"].pop(), "four layers"), (lambda s: s["layers"][1].update(count=12), "layer counts"), (lambda s: s["layers"][3]["names"].pop(), "layer counts"),
    (lambda s: s["loop"].update(flashes_per_second=3), "flash-free"), (lambda s: s["loop"].update(crossfade_seconds=0.2), "flash-free"), (lambda s: s["loop"].update(endless=False), "flash-free"),
    (lambda s: s["controls"].update(pause=False), "pause"), (lambda s: s["controls"].update(blocking=True), "pause"), (lambda s: s["controls"].update(soft_rest_minutes=0), "pause"),
    (lambda s: s["unity"].update(network=True), "unity"), (lambda s: s["unity"].update(camera=True), "unity"), (lambda s: s["unity"].update(status="完成"), "unity"), (lambda s: s["unity"].update(budget_provisional=False), "unity"),
    (lambda s: s["inspiration"].update(reproduces=True), "reproduces"), (lambda s: s["inspiration"].update(images_used=True), "reproduces"), (lambda s: s["guards"].pop(), "six guards"),
    (lambda s: s["layers"][0].update(what="血まみれの背中"), "banned"), (lambda s: s.update(note="monitor"), "must state"),
])
def test_spec_checker_rejects_unsafe_variants(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pm.check_spec(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("prefers-reduced-motion", "x"), "reduced-motion"), (lambda h: h.replace('id="pause"', 'id="p"'), "pause button"), (lambda h: h.replace("</script>", "fetch('x')</script>"), "pins|forbidden"),
    (lambda h: h.replace("<style>", "<style>/*x*/"), "pins"), (lambda h: h.replace('class="motif m8"', 'class="motif"'), "eight motifs"), (lambda h: h.replace("</figure>", '<image href="x"/></figure>'), "forbidden"),
])
def test_page_checker_rejects_unsafe_variants(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pm.check_spec(S, mut(HTML))
