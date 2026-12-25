import copy
import json
import pathlib
import pytest

from datasets.teaching_corpus import unity_wardrobe as uw, unity_webgl_coords as uc

ROOT = pathlib.Path(__file__).resolve().parents[2]
RIG = json.load(open(ROOT / "datasets/teaching_corpus/luna_rig_spec.json", encoding="utf-8"))
MAN = json.load(open(ROOT / "datasets/teaching_corpus/unity_wardrobe_manifest.json", encoding="utf-8"))


def test_default_manifest_binds_to_real_bones_and_passes_and_is_flagged():
    f = uw.bind(MAN)
    assert f["touchesSignatureStatus"] is False and f["overlayFlag"] == "CUSTOM_VISUAL / UNVERIFIED_ASSET" and f["customAssetsApplied"] is True
    groups, passes = RIG["bones"], {s["name"] for s in RIG["skin_passes"]}
    assert len(f["applied"]) == 6 and {a["model"] for a in f["applied"]} == {"luna", "lenia_fairy"}
    for a in f["applied"]:
        assert a["asset_kind"] == "placeholder"
        assert a["bone_group"] is None or set(a["bones"]) <= set(groups[a["bone_group"]])
        assert a["skin_pass"] is None or a["skin_pass"] in passes
    assert sum(len(v) for v in groups.values()) == 19 and len(passes) == 3                     # the 19 bones / 3 skin passes are the ones bound to


def test_empty_manifest_sends_no_flag():
    f = uw.bind({"format": "wardrobe/1", "models": {}})
    assert f["overlayFlag"] is None and f["applied"] == [] and f["customAssetsApplied"] is False


def test_local_asset_paths_accepted_only_when_safe():
    m = copy.deepcopy(MAN)
    m["models"]["luna"]["wig"]["asset"] = "Wigs/blue_long.png"
    m["models"]["luna"]["video"]["asset"] = "Video/loop.webm"
    f = uw.bind(m)
    assert {a["asset_kind"] for a in f["applied"] if a["model"] == "luna"} == {"local", "placeholder"} and f["overlayFlag"]
    for bad in ("/etc/passwd", "../secret.png", "a/../b.png", "http://example.com/x.png", "file:///x.png", "C:\\x.png", "~/x.png", "a\\b.png", "x.exe", "wigs/x.sh", "", "a b.png"):
        m["models"]["luna"]["wig"]["asset"] = bad
        with pytest.raises(uw.WardrobeError):
            uw.bind(m)
    m["models"]["luna"]["wig"]["asset"] = "Wigs/ok.png"
    m["models"]["luna"]["video"]["asset"] = "Video/loop.png"                                  # an image is not a video
    with pytest.raises(uw.WardrobeError):
        uw.bind(m)


def test_unknown_things_are_refused():
    for edit in (lambda m: m.update(format="x"),
                 lambda m: m["models"].update(ghost={}),
                 lambda m: m["models"]["luna"].update(cape={"id": "c", "asset": "placeholder://x/y", "bind": "wig"}),
                 lambda m: m["models"]["luna"]["wig"].update(bind="left_pinky"),
                 lambda m: m["models"]["luna"]["wig"].pop("asset")):
        m = copy.deepcopy(MAN)
        edit(m)
        with pytest.raises(uw.WardrobeError):
            uw.bind(m)
    rig = copy.deepcopy(RIG)
    rig["wardrobe_binding"]["bind_points"]["wig"]["bones"] = ["not_a_bone"]
    with pytest.raises(uw.WardrobeError):
        uw.bind(MAN, rig)
    rig = copy.deepcopy(RIG)
    rig["wardrobe_binding"]["bind_points"]["outfit"]["skin_pass"] = "no_such_pass"
    with pytest.raises(uw.WardrobeError):
        uw.bind(MAN, rig)


def test_manifest_comes_from_the_environment_variable(monkeypatch, tmp_path):
    m = {"format": "wardrobe/1", "models": {"luna": {"wig": {"id": "w", "asset": "placeholder://wig/mine", "bind": "wig"}}}}
    p = tmp_path / "mine.json"
    p.write_text(json.dumps(m), encoding="utf-8")
    monkeypatch.setenv(uw.ENV, str(p))
    f = uw.frame()
    assert [a["id"] for a in f["applied"]] == ["w"] and f["overlayFlag"] == uw.FLAG


def test_unity_json_carries_the_wardrobe_block_and_stays_in_sync():
    u = json.load(open(ROOT / "datasets/teaching_corpus/unity_webgl_coords.json", encoding="utf-8"))
    assert u == json.loads(json.dumps(uc.build(), ensure_ascii=False))
    w = u["wardrobe"]
    assert w["overlay_flag"] == "CUSTOM_VISUAL / UNVERIFIED_ASSET" and w["manifest_env"] == "UNITY_WARDROBE_MANIFEST" and w["slots"] == ["ornament", "outfit", "video", "wig"]
    assert "never replaces" in w["overlay_rule"] and "DUAL_SIGNED belongs to signed papers only" in w["overlay_rule"]
    rig = RIG["wardrobe_binding"]
    assert rig["unverified_flag"] == w["overlay_flag"] and "lenia_note" in rig


def test_manifest_holds_no_real_files_or_keys():
    text = json.dumps(MAN)
    assert "http" not in text and "KEY" not in text.upper().replace("KEYS", "") 
    assert all(it["asset"].startswith("placeholder://") for slots in MAN["models"].values() for it in slots.values())
