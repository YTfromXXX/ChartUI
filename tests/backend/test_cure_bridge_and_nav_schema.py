import json
import pathlib
import re
import pytest

graphql = pytest.importorskip("graphql")
from mobile.nav_core import nav_core as nc
from python_vm_api import cure_bridge as cb, graphql_runtime as rt

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = graphql.build_schema((ROOT / "schema/apollo_book_rack.graphql").read_text(encoding="utf-8"))


def fields(type_name):
    return set(SCHEMA.type_map[type_name].fields)


# ---- nav_core field names are the schema's -------------------------------------------------------------------------------
def test_nav_frame_entry_and_receipt_keys_equal_the_schema_types():
    frames = nc.simulate(15, 12)
    assert set(frames[0]) == fields("NavFrame") == set(nc.FRAME_KEYS)
    r = nc.make_receipt(frames)
    assert set(r) == fields("NavReceipt")
    assert set(r["entries"][0]) == fields("NavEntry")
    assert fields("NavFrame") <= fields("NavEntry")
    assert set(SCHEMA.type_map["NavState"].values) == set(nc.STATES)
    assert {"doorState"} <= fields("NavEntry") and SCHEMA.type_map["NavEntry"].fields["doorState"].type.of_type.name == "ChannelDoorState"


def test_receipt_and_entry_claims_follow_the_schema_comments():
    r = nc.make_receipt(nc.simulate(15, 12))
    assert (r["realGps"], r["realCanBus"], r["carplayCertified"], r["signatureStatus"], r["isProvisional"]) == (False, False, False, "UNSIGNED", True)
    assert all(e["isProvisional"] is True and e["doorState"] in ("DO_NOT_DISTURB", "AVAILABLE") for e in r["entries"])
    assert all(e["doorState"] == "DO_NOT_DISTURB" for e in r["entries"] if e["state"] == "DRIVING")
    allowed = set(SCHEMA.type_map["ChannelDoorState"].values)
    assert {e["doorState"] for e in r["entries"]} <= allowed
    f = nc.simulate()[0]
    assert re.match(r"^[GL]_[0-7]_[0-5]$", f["cell"]) and f["cell"] == nc.LUNA_ANCHOR and f["color"] in "SRBP" and 1 <= f["channelId"] <= 19


def test_snake_case_names_are_gone():
    r = json.dumps(nc.make_receipt(nc.simulate(15, 12)))
    for old in ("real_gps", "t_ms", "x_mm", "speed_mmps", "signature_status", "rate_hz", "duration_ms", "\"lock\""):
        assert old not in r, old


# ---- resolve_matrix_projection -----------------------------------------------------------------------------------------
def test_projection_for_both_anchors():
    luna = cb.resolve_matrix_projection(2, "L_3_2")
    assert luna["game"] == "FAIRY_LIFE_GAME" and luna["color"] == "S" and luna["matrix"][2][3] == "S" and luna["isProvisional"] is True
    assert len(luna["matrix"]) == 6 and all(len(r) == 8 for r in luna["matrix"]) and luna["strHash"].startswith("sha256:")
    lenia = cb.resolve_matrix_projection(19, "G_6_4", {"S": "#00E5FF"})
    assert lenia["game"] == "SPIRAL_FAIRY" and lenia["matrix"][4][6] == "#00E5FF" and lenia["channelId"] == 19
    assert luna["doorState"] == "AVAILABLE" and cb.resolve_matrix_projection(17, "L_3_2")["doorState"] == "NO_ENTRY"


def test_projection_follows_nav_frames():
    for f in nc.simulate(1, 0)[:2]:
        p = cb.resolve_matrix_projection(f["channelId"], f["cell"])
        assert p["cell"] == f["cell"] and p["channelId"] == f["channelId"]


def test_raw_labels_and_hex_values_of_the_private_file_never_leave():
    out = json.dumps(cb.resolve_matrix_projection(2, "L_3_2"), ensure_ascii=False)
    for secret in ("RAW-LABEL", "SWEET", "SOUR", "BITTER", "SPICY", "#2E3192", "#C1272D", "perfume", "guardrail"):
        assert secret not in out
    assert set(cb.resolve_matrix_projection(2, "L_3_2")) == fields("MatrixProjection")


@pytest.mark.parametrize("args", [(0, "L_3_2"), (20, "L_3_2"), (True, "L_3_2"), (2.0, "L_3_2"), (2, "X_3_2"), (2, "L_8_2"), (2, "L_3_6"), (2, 5), (2, "L_0_0")])
def test_bad_inputs_are_refused(args):
    with pytest.raises(cb.BridgeError):
        cb.resolve_matrix_projection(*args)                                    # L_0_0 is a valid cell the cassette does not declare


@pytest.mark.parametrize("cmap", [{"X": "a"}, {"S": ""}, {"S": "x" * 30}, {"S": "a b"}, {"S": "<script>"}, {"S": 5}])
def test_bad_color_maps_are_refused(cmap):
    with pytest.raises(cb.BridgeError):
        cb.resolve_matrix_projection(2, "L_3_2", cmap)


def test_matrix_path_must_stay_inside_the_private_directory(monkeypatch, tmp_path):
    outside = tmp_path / "evil" / "luna.json"
    outside.parent.mkdir()
    outside.write_text(json.dumps({"game_id": "FAIRY_LIFE_GAME", "quiz_grid_nodes": []}))
    monkeypatch.setenv("MATRIX_PATH_LUNA", str(outside))
    monkeypatch.setenv("CASSETTE_PRIVATE_DIR", str(tmp_path / "private"))
    with pytest.raises(cb.BridgeError) as e:
        cb.resolve_matrix_projection(2, "L_3_2")
    assert str(tmp_path) not in str(e.value) and str(e.value) == "matrix path is outside the private directory"
    monkeypatch.setenv("MATRIX_PATH_LUNA", str(tmp_path / "private" / "../evil/luna.json"))
    (tmp_path / "private").mkdir()
    with pytest.raises(cb.BridgeError):
        cb.resolve_matrix_projection(2, "L_3_2")                                  # '..' does not escape
    monkeypatch.setenv("MATRIX_PATH_LUNA", str(tmp_path / "missing.json"))
    with pytest.raises(cb.BridgeError) as e:
        cb.resolve_matrix_projection(2, "L_3_2")
    assert str(tmp_path) not in str(e.value)


def test_a_private_matrix_inside_the_private_dir_is_used_and_validated(monkeypatch, tmp_path):
    d = tmp_path / "private"
    d.mkdir()
    good = {"game_id": "FAIRY_LIFE_GAME", "guardrail": {"allowed_color_letters": ["S", "R", "B", "P"]}, "quiz_grid_nodes": [
        {"cell_id": "L_3_2", "axis_x": 3, "axis_y": 2, "color_letter": "p", "str_hash": "sha256:abc"}]}
    (d / "m.json").write_text(json.dumps(good))
    monkeypatch.setenv("CASSETTE_PRIVATE_DIR", str(d))
    monkeypatch.setenv("MATRIX_PATH_LUNA", str(d / "m.json"))
    assert cb.resolve_matrix_projection(2, "L_3_2")["color"] == "P"
    for bad_node in ({"cell_id": "L_3_2", "axis_x": 3, "axis_y": 2, "color_letter": "Z", "str_hash": "x"},
                     {"cell_id": "L_3_2", "axis_x": 4, "axis_y": 2, "color_letter": "S", "str_hash": "x"},
                     {"cell_id": "G_3_2", "axis_x": 3, "axis_y": 2, "color_letter": "S", "str_hash": "x"}):
        (d / "m.json").write_text(json.dumps(dict(good, quiz_grid_nodes=[bad_node])))
        with pytest.raises(cb.BridgeError):
            cb.resolve_matrix_projection(2, "L_3_2")
    (d / "m.json").write_text("{not json")
    with pytest.raises(cb.BridgeError):
        cb.resolve_matrix_projection(2, "L_3_2")


def test_graphql_wiring():
    s = rt.make_schema()
    r = graphql.graphql_sync(s, 'query($m:[ColorMapEntryInput!]){ matrixProjection(channelId: 2, cell: "G_6_4", colorMap: $m) { channelId doorState game cell color strHash matrix isProvisional note } }',
                             variable_values={"m": [{"letter": "S", "token": "teal"}]})
    assert r.errors is None, r.errors
    p = r.data["matrixProjection"]
    assert p["game"] == "SPIRAL_FAIRY" and p["matrix"][4][6] == "teal" and p["isProvisional"] is True
    bad = graphql.graphql_sync(s, '{ matrixProjection(channelId: 99, cell: "G_6_4") { cell } }')
    assert bad.errors and "1..19" in str(bad.errors[0])


def test_bridge_is_offline():
    import ast
    tree = ast.parse(pathlib.Path(cb.__file__).read_text(encoding="utf-8"))
    mods = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)} | {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert mods <= {"datetime", "hashlib", "hmac", "json", "math", "os", "pathlib", "re", "python_vm_api"}, mods
