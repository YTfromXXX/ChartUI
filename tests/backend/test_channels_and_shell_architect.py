import json
import pathlib
import pytest

graphql = pytest.importorskip("graphql")
from ppc_sdk import sigma2
from datasets.teaching_corpus import shell_architect as sa, unity_webgl_coords as uc, whitepaper as wp
from python_vm_api import graphql_runtime as rt, vm_bridge as vb

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = rt.make_schema()
DOC = graphql.parse(rt.SAMPLE_QUERIES)


def run(op, v=None):
    r = graphql.execute(SCHEMA, DOC, operation_name=op, variable_values=v or {})
    assert r.errors is None, r.errors
    return r.data


def test_nineteen_channels_match_the_film_skeleton_and_five_themes():
    d = json.load(open(ROOT / "datasets/teaching_corpus/channels.json", encoding="utf-8"))
    chs = d["channels"]
    assert [c["id"] for c in chs] == list(range(1, 20)) and [c["film_beat"] for c in chs] == list(range(1, 20))
    assert set(c["theme"] for c in chs) == set(d["themes"]) and len(d["themes"]) == 5
    assert {c["polyhedron"] for c in chs} == set(sa.POLYHEDRA) and d["polyhedra"] == sa.POLYHEDRA
    assert [c["id"] for c in chs if c["gate"]] == [17] and d["isProvisional"] is True
    assert sa.POLYHEDRA == {"tetrahedron": 4, "cube": 6, "octahedron": 8, "dodecahedron": 12, "icosahedron": 20}      # face counts are geometry


def test_door_states_today():
    dock = run("ChannelDock", {"offline": False})["channelDock"]
    states = {c["channelId"]: c["doorState"] for c in dock}
    assert len(dock) == 19 and states[2] == "AVAILABLE" and states[5] == states[9] == states[18] == "ZZZ" and states[17] == "NO_ENTRY"
    assert set(states.values()) <= {"AVAILABLE", "NO_ENTRY", "DO_NOT_DISTURB", "ZZZ"}


def test_zapping_hides_items_of_closed_or_sleeping_channels():
    z = run("ZapChannel", {"id": 2, "offline": False})["zapChannel"]
    assert z["doorState"] == "AVAILABLE" and [i["id"] for i in z["items"]] == ["paper:genesis-mesh-whitepaper-0.1"] and z["isProvisional"]
    for cid, door in ((17, "NO_ENTRY"), (5, "ZZZ")):
        z = run("ZapChannel", {"id": cid, "offline": False})["zapChannel"]
        assert z["doorState"] == door and z["items"] == [] and z["doorReason"]
    for bad in (0, 20):
        r = graphql.execute(SCHEMA, DOC, operation_name="ZapChannel", variable_values={"id": bad, "offline": False})
        assert r.errors and "1..19" in str(r.errors[0])


def test_gate_and_ceremony_follow_the_signature_status(monkeypatch, tmp_path):
    k1, k2 = sigma2.generate(), sigma2.generate()
    text = (ROOT / "docs/papers/2026-12_genesis_mesh_whitepaper_draft.md").read_text(encoding="utf-8")
    b = wp.make_bundle("t", text)

    def with_bundle(bundle):
        p = tmp_path / "b.json"
        p.write_text(json.dumps(bundle), encoding="utf-8")
        monkeypatch.setattr(vb, "BUNDLE", p)
        monkeypatch.setattr(vb, "book_rack", lambda *a, **k: [{"category": c, "signatureStatus": vb.signature_status(bundle), "id": "x"} if c == "WHITEPAPER" else None
                                                               for c in ["WHITEPAPER"]] + [{"category": "DRAMA_FILM", "signatureStatus": "NOT_APPLICABLE", "id": "d"}])
        return {c["channelId"]: c["doorState"] for c in vb.channel_dock(False)}, {c["channelId"]: c["doorState"] for c in vb.channel_dock(True)}
    online, offline = with_bundle(wp.sign(b, k1))                      # one signer
    assert online[2] == "DO_NOT_DISTURB" and offline[2] == "AVAILABLE" and online[17] == offline[17] == "NO_ENTRY"
    online, offline = with_bundle(wp.sign(wp.sign(b, k1), k2))         # two signers
    assert online[17] == "AVAILABLE" and online[2] == "AVAILABLE" and offline[17] == "AVAILABLE"


def test_offline_mode_only_reports_zzz_or_available_except_a_closed_gate():
    dock = vb.channel_dock(True)
    assert {c["doorState"] for c in dock} <= {"ZZZ", "AVAILABLE", "NO_ENTRY"}
    assert [c["channelId"] for c in dock if c["doorState"] == "NO_ENTRY"] == [17]


def test_shell_architect_flow_and_refusals():
    s = sa.new_state()
    with pytest.raises(sa.ActionRefused):
        sa.apply(s, "COMPILE")                                          # nothing connected
    s = sa.connect(s, 0, "icosahedron")
    s = sa.apply(s, "COMPILE")
    assert s["stage"] == "COMPILED"
    with pytest.raises(sa.ActionRefused):
        sa.apply(s, "SYNC", bpm=100)                                    # not deployed
    with pytest.raises(sa.ActionRefused):
        sa.apply(s, "DEPLOY", door_state="NO_ENTRY", channel=17)
    with pytest.raises(sa.ActionRefused):
        sa.apply(s, "DEPLOY", door_state="ZZZ", channel=5)
    s = sa.apply(s, "DEPLOY", door_state="AVAILABLE", channel=2)
    with pytest.raises(sa.ActionRefused):
        sa.apply(s, "SYNC", bpm=200)
    s = sa.apply(s, "SYNC", bpm=98)
    with pytest.raises(sa.ActionRefused):
        sa.apply(s, "EMERGE", door_state="DO_NOT_DISTURB")
    s = sa.apply(s, "EMERGE", door_state="AVAILABLE")
    assert s["stage"] == "EMERGED" and s["channel"] == 2 and s["bpm"] == 98


def test_morph_and_reconnect_force_a_new_compile():
    s = sa.apply(sa.connect(sa.new_state(), 1, "cube"), "COMPILE")
    s = sa.apply(s, "MORPH", socket=1, polyhedron="octahedron")
    assert s["stage"] == "IDLE" and s["sockets"][1] == "octahedron"
    with pytest.raises(sa.ActionRefused):
        sa.apply(s, "MORPH", socket=2, polyhedron="cube")               # empty socket
    with pytest.raises(sa.ActionRefused):
        sa.connect(s, 3, "cube")
    with pytest.raises(sa.ActionRefused):
        sa.connect(s, 0, "sphere")
    with pytest.raises(sa.ActionRefused):
        sa.apply(s, "TELEPORT")


def test_unity_json_carries_shell_dock_and_door_hangers():
    u = json.load(open(ROOT / "datasets/teaching_corpus/unity_webgl_coords.json", encoding="utf-8"))
    assert u == json.loads(json.dumps(uc.build(), ensure_ascii=False))
    assert list(u["shell_architect"]["actions"]) == ["COMPILE", "DEPLOY", "MORPH", "SYNC", "EMERGE"] and u["shell_architect"]["dorsal_sockets"] == 3
    assert len(u["channel_dock"]["channels"]) == 19 and u["channel_dock"]["slots"] == 20 and u["channel_dock"]["slot_20"]["states"] == ["ZZZ", "AVAILABLE"]
    assert set(u["door_hangers"]["states"]) == {"AVAILABLE", "NO_ENTRY", "DO_NOT_DISTURB", "ZZZ"}
    assert "icon ids only" in u["door_hangers"]["art"]
