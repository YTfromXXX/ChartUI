import json
import pathlib
import re
import pytest
from ppc_sdk import sigma2
from datasets.teaching_corpus import whitepaper as wp
from python_vm_api import vm_bridge as vb

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = (ROOT / "schema/apollo_book_rack.graphql").read_text(encoding="utf-8")


def test_schema_parses_and_resolver_names_match():
    graphql = pytest.importorskip("graphql")
    sch = graphql.build_schema(SCHEMA)
    assert {"bookRack", "fikuBeat", "bmiPresentation", "overlayRing", "luna6", "zapChannel", "channelDock", "candy", "matrixProjection"} == set(sch.query_type.fields)
    assert set(sch.subscription_type.fields) == {"streamFikuBeat"}
    assert set(sch.get_type("BookCategory").values) == {"GOSPEL", "APOCALYPSE", "WHITEPAPER", "DRAMA_FILM"}
    assert set(sch.get_type("SignatureVerification").values) == {"UNSIGNED", "PROVISIONAL", "DUAL_SIGNED", "NOT_APPLICABLE"}
    assert sch.get_type("BookRackItem").fields["isProvisional"].type.of_type.name == "Boolean"      # non-null


def test_schema_text_has_the_required_fields_even_without_graphql_core():
    for f in ("titlePersonaPair: String!", "isProvisional: Boolean!", "silhouetteRatio: SilhouetteRatio", "fikuGridCoords: [FikuNodeCoord!]!",
              "signatureStatus: SignatureVerification!", "streamFikuBeat(beatIndex: Int!): FikuBeatFrame!", "storedRaw: Boolean!"):
        assert f in SCHEMA


def test_signature_status_matches_the_cli_rule():
    b = wp.make_bundle("t", "body")
    assert vb.signature_status(b) == "UNSIGNED"
    b = wp.sign(b, sigma2.generate())
    assert vb.signature_status(b) == "PROVISIONAL"
    b = wp.sign(b, sigma2.generate())
    assert vb.signature_status(b) == "DUAL_SIGNED"
    b["text"] += "x"
    assert vb.signature_status(b) == "UNSIGNED"


def test_committed_whitepaper_bundle_is_current_and_unsigned():
    bundle = json.load(open(vb.BUNDLE, encoding="utf-8"))
    assert bundle["text"] == (ROOT / "docs/papers/2026-12_genesis_mesh_whitepaper_draft.md").read_text(encoding="utf-8")
    assert vb.signature_status(bundle) == "UNSIGNED" and bundle["signatures"] == []


def test_book_rack_contents_are_honest():
    items = vb.book_rack()
    assert all(i["isProvisional"] and "仮" in i["provisionalNote"] for i in items)
    assert vb.book_rack("GOSPEL") == [] and vb.book_rack("APOCALYPSE") == []
    paper = vb.book_rack("WHITEPAPER")[0]
    assert paper["signatureStatus"] == "UNSIGNED" and paper["bubbleMass"] is None
    dr = [i for i in vb.book_rack("DRAMA_FILM") if i["id"].startswith("drama:")]
    assert len(dr) == 9 and all(i["bubbleMass"] > 0 for i in dr)
    for i in dr:
        r = i["silhouetteRatio"]
        assert abs(r["a"] + r["b"] + r["unsidedShare"] - 1) < 0.01
        assert re.match(r"^\(.+\) : \(\d+\)$", i["titlePersonaPair"])
    hi = vb.book_rack(min_mass=4.0)
    assert hi and all(i["bubbleMass"] >= 4.0 for i in hi)


def test_fiku_frames_and_stream():
    f7 = vb.fiku_beat(7)
    assert f7["shape"] == "MOUNTAIN" and f7["bpm"] == 140 and f7["titleChar"] == "差" and f7["subtitle"] == "The Second Table"
    assert len(f7["seats"]) == 20 and all(re.match(r"^[GL]_[0-7]_[0-5]$", s["cell"]) for s in f7["seats"])
    cells = {s["seat"]: s["cell"] for s in f7["seats"]}
    assert cells["ルナ"] == "L_3_2" and cells["レニア・フェアリー"] == "G_6_4"
    assert [f["beatIndex"] for f in vb.stream_fiku_beat(5)] == [5, 6, 7]
    for bad in (0, 8):
        with pytest.raises(ValueError):
            vb.fiku_beat(bad)


def test_committed_coords_json_matches_code_and_has_no_signatures():
    committed = json.load(open(vb.COORDS_JSON, encoding="utf-8"))
    assert committed == json.loads(vb.canon(vb.coords_json())) or committed == json.loads(json.dumps(vb.coords_json()))
    assert committed["format"] == "fiku-7beats-coords/1" and len(committed["beats"]) == 7 and committed["isProvisional"] is True
    assert "sigma" not in json.dumps(committed)


def test_bmi_requires_consent_and_validates():
    with pytest.raises(vb.BmiConsentError):
        vb.bmi_presentation({"gazeDwellPanelMs": 1})
    with pytest.raises(vb.BmiConsentError):
        vb.bmi_presentation({"consent": "yes"})
    for bad in ({"consent": True, "alphaPower": -1}, {"consent": True, "hrvRmssdMs": float("nan")}, {"consent": True, "gazeDwellTextMs": True}):
        with pytest.raises(ValueError):
            vb.bmi_presentation(bad)


def test_bmi_output_is_bounded_provisional_and_not_stored():
    o = vb.bmi_presentation({"consent": True})
    assert o == {**o, "panelWeight": 0.5, "massThreshold": 0.15, "bpm": 90, "storedRaw": False, "isProvisional": True}
    ext = vb.bmi_presentation({"consent": True, "gazeDwellPanelMs": 10**9, "gazeDwellTextMs": 1, "alphaPower": 0, "betaPower": 1e9, "thetaPower": 0}, base_bpm=140)
    assert ext["panelWeight"] == 0.8 and ext["massThreshold"] == 0.18 and ext["bpm"] == 140          # clamped both ways
    low = vb.bmi_presentation({"consent": True, "alphaPower": 1e9, "betaPower": 0, "thetaPower": 0}, base_bpm=90)
    assert low["bpm"] == 90 and set(low) == {"panelWeight", "massThreshold", "bpm", "isProvisional", "provisionalNote", "storedRaw"}
    assert vb.bmi_presentation({"consent": True, "hrvRmssdMs": 10}) == vb.bmi_presentation({"consent": True, "hrvRmssdMs": 900})   # HRV ignored in v1


def test_runner_is_whitelisted_hashed_and_reproducible():
    r = vb.run("manga_mass_scenes", {"play": "second"})
    assert r["reproduced_in_process"] and r["network"] is False and len(r["input_sha256"]) == 64
    assert r == vb.run("manga_mass_scenes", {"play": "second"})
    assert len(r["result"]) == 5
    with pytest.raises(KeyError):
        vb.run("os.system", {})
    with pytest.raises(ValueError):
        vb.run("manga_mass_scenes", {"play": "../../etc/passwd"})
    with pytest.raises(ValueError):
        vb.run("freedom_level", {"x": object()})
    fl = vb.run("freedom_level", {"entries": [], "papers": []})["result"]
    assert fl["level"] == 0 and "仮" in fl["note"]


def test_module_runs_no_dynamic_code_or_network():
    src = (ROOT / "python_vm_api/vm_bridge.py").read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("#", '"""')))
    for word in ("eval(", "exec(", "subprocess", "socket", "requests", "urllib", "os.system"):
        assert word not in code.replace("No eval/exec", "")
