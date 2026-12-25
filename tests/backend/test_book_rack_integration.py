import asyncio
import hashlib
import inspect
import json
import pathlib
import pytest

graphql = pytest.importorskip("graphql")
from graphql import execute, parse, subscribe
from python_vm_api import graphql_runtime as rt

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = rt.make_schema()
DOC = parse(rt.SAMPLE_QUERIES)


def run(op, variables=None):
    r = execute(SCHEMA, DOC, operation_name=op, variable_values=variables or {})
    assert r.errors is None, r.errors
    return r.data


def test_sample_document_validates_against_the_schema():
    assert graphql.validate(SCHEMA, DOC) == []


def test_package_links_decks_audio_and_unity_json_with_real_hashes():
    items = run("PackageOverview")["bookRack"]
    pkg = next(i for i in items if i["id"] == "film:package")
    assets = {a["path"]: a for a in pkg["assets"]}
    decks = [a for a in pkg["assets"] if a["kind"] == "DECK_PPTX"]
    assert sorted(int(a["detail"].split("=")[1]) for a in decks) == [8, 12, 12] and sum(int(a["detail"].split("=")[1]) for a in decks) == 32
    std = assets["docs/title_call/audio/title_call_luna.mid"]
    assert std["kind"] == "MIDI_STANDARD" and "seat notes=35" in std["detail"] and "3.5 cells" in std["detail"]
    kinds = {a["kind"] for a in pkg["assets"]}
    assert {"DECK_PPTX", "MIDI_STANDARD", "MIDI_OPTION", "MIDI_ALL", "UNITY_JSON", "COORDS_JSON"} <= kinds
    for a in pkg["assets"]:
        data = (ROOT / a["path"]).read_bytes()
        assert a["sha256"] == hashlib.sha256(data).hexdigest() and a["bytes"] == len(data)
    assert all(i["isProvisional"] for i in items)


def test_title_call_beat_carries_coordinates_and_unity_data():
    f = run("TitleCallBeat", {"i": 7})["fikuBeat"]
    assert f["shape"] == "MOUNTAIN" and f["bpm"] == 140 and f["titleChar"] == "差" and f["subtitle"] == "The Second Table"
    assert f["kelvinA"] == 9000 and f["kelvinB"] == 2800 and len(f["seats"]) == 20 and len(f["unitySeats"]) == 20
    unity = json.load(open(ROOT / "datasets/teaching_corpus/unity_webgl_coords.json", encoding="utf-8"))["beats"][6]
    by = {s["seat"]: s for s in unity["seats"]}
    for s in f["unitySeats"]:
        assert (s["x"], s["z"]) == (by[s["seat"]]["position"]["x"], by[s["seat"]]["position"]["z"])
        assert s["motionKind"] == ("float_sine" if s["side"] == "A" else "beat_pulse")
    cells = {s["seat"]: s["cell"] for s in f["seats"]}
    assert cells["ルナ"] == "L_3_2" and cells["レニア・フェアリー"] == "G_6_4"


def test_signature_badge_query_matches_the_committed_bundle():
    badges = run("SignatureBadges")["bookRack"]
    assert [b["signatureStatus"] for b in badges] == ["UNSIGNED"]


def test_ring_is_demo_without_opt_in_and_gaze_only_with_it():
    assert run("RingDemo")["overlayRing"]["label"] == "DEMO"
    d = run("RingOptIn", {"in": {"consent": True, "gazeDwellPanelMs": 3000, "gazeDwellTextMs": 1000, "hrvRmssdMs": 55}})
    assert d["overlayRing"]["value"] == 0.75 and "gaze" in d["overlayRing"]["label"]
    assert d["bmiPresentation"]["storedRaw"] is False and 90 <= d["bmiPresentation"]["bpm"] <= 140
    r = execute(SCHEMA, DOC, operation_name="RingOptIn", variable_values={"in": {"consent": False}})
    assert r.errors and "consent" in str(r.errors[0])                          # refused without consent


def test_subscription_streams_the_remaining_beats_in_order():
    async def go():
        sub = subscribe(SCHEMA, DOC, operation_name="StreamBeats", variable_values={"i": 5})
        if inspect.isawaitable(sub):                        # graphql-core 3.2 returns an awaitable, 3.3 an async iterator
            sub = await sub
        return [r.data["streamFikuBeat"]["beatIndex"] async for r in sub]
    assert asyncio.run(go()) == [5, 6, 7]


def test_unity_overlay_block_states_demo_and_no_third_party_logos():
    u = json.load(open(ROOT / "datasets/teaching_corpus/unity_webgl_coords.json", encoding="utf-8"))["overlay"]
    assert u["multi_exposure"]["blend_ratio"]["label"] == "DEMO" and u["heart_waveform"]["is_demo"] is True
    assert u["braces"]["left"]["glyph"] == "{" and u["braces"]["right"]["glyph"] == "}"
    assert u["key_pair_slot"]["third_party_logos"] is False and u["key_pair_slot"]["key_ids"] == [None, None]
    assert u["sig2_badge"]["states"] == ["UNSIGNED", "PROVISIONAL", "DUAL_SIGNED"]
