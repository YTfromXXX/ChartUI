"""Tests for the PPC SDK: items, Action-Replay-style codes, runtime, adapters,
signed story packs, the distribution API and the launcher CLI."""

from __future__ import annotations

import io
import json
import shutil
import stat
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ppc_sdk.adapters import AdapterInfo, AdapterRegistry, Integration, PPCNativeAdapter, default_registry
from ppc_sdk.cli import _check_server_url, main as cli_main
from ppc_sdk.codes import CodeError, CodeLine, Op, Phase, encode, parse, set_param_value
from ppc_sdk.items import ActionSpec, AssetSpec, ItemCatalog, ItemCategory, ItemSpec, builtin_catalog
from ppc_sdk.runtime import ActionRecorder, CommandWheel, apply_codes, verify_replay
from ppc_sdk.storypack import (
    PackError, build_pack, canonical_manifest, generate_private_key, load_pack,
    private_key_pem, public_key_hex,
)

REPO = Path(__file__).resolve().parents[2]
SAMPLE = REPO / "ppc_sdk" / "samples" / "amagi-prologue"


@pytest.fixture(autouse=True)
def _tokens(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", json.dumps({"t" * 40: "viewer"}))
    monkeypatch.delenv("PPC_TRUSTED_KEYS", raising=False)


@pytest.fixture(scope="module")
def key():
    return generate_private_key()


@pytest.fixture
def pack_bytes(key, tmp_path) -> bytes:
    return build_pack(SAMPLE, key, tmp_path / "amagi.ppcpack").read_bytes()


def _rezip(data: bytes, edit) -> bytes:
    """Rewrite a pack's members through edit(dict name->bytes)."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members = {n: z.read(n) for n in z.namelist()}
    edit(members)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, body in members.items():
            z.writestr(name, body)
    return out.getvalue()


GIVE_IGNITE = [
    CodeLine(Op.GIVE_ITEM, 0x0001, 0, 0),
    CodeLine(Op.BIND_ACTION, 0x0001, 1, 0),
    CodeLine(Op.SET_PARAM, 0x0001, 1, set_param_value(0, 7)),
]


# ── items ─────────────────────────────────────────────────────────────────────

class TestItems:
    def test_builtin_items(self):
        cat = builtin_catalog()
        assert [i.item_id for i in cat] == ["oil_lighter", "laptop", "tarot_card",
                                                "toy_airplane", "energy_blade"]
        assert cat.get("oil_lighter").asset.texture_px == 4096
        assert cat.by_index(3).name_ja == "タロットカード"

    def test_no_brand_names(self):
        names = " ".join(i.name_ja + i.item_id for i in builtin_catalog()).lower()
        assert "zippo" not in names

    def test_duplicate_index_rejected(self):
        cat = builtin_catalog()
        dup = ItemSpec("other", 0x0001, "x", ItemCategory.CARD,
                       AssetSpec("x.glb", 512, 10), (ActionSpec("use", "使う"),))
        with pytest.raises(ValueError):
            cat.register(dup)

    @pytest.mark.parametrize("model", ["../x.glb", "a/x.glb", "x.fbx"])
    def test_asset_paths_checked(self, model):
        with pytest.raises(ValueError):
            AssetSpec(model, 1024, 10)

    def test_item_needs_actions(self):
        with pytest.raises(ValueError):
            ItemSpec("bare", 9, "x", ItemCategory.CARD, AssetSpec("x.glb", 512, 10), ())


# ── codes ─────────────────────────────────────────────────────────────────────

class TestCodes:
    def test_round_trip(self):
        text = encode(GIVE_IGNITE)
        assert text.splitlines()[0] == "01000100 00000000"
        assert text.splitlines()[-1].startswith("FF000000 ")
        assert parse(text) == GIVE_IGNITE

    def test_lowercase_and_blank_lines_ok(self):
        assert parse("\n" + encode(GIVE_IGNITE).lower() + "\n\n") == GIVE_IGNITE

    def test_typo_caught_by_checksum(self):
        text = encode(GIVE_IGNITE)
        bad = text.replace("00000007", "00000008")
        with pytest.raises(CodeError, match="checksum"):
            parse(bad)

    def test_missing_end(self):
        with pytest.raises(CodeError, match="END"):
            parse("\n".join(encode(GIVE_IGNITE).splitlines()[:-1]))

    def test_unknown_opcode(self):
        with pytest.raises(CodeError, match="opcode"):
            parse("7F000000 00000000\nFF000000 00000000")

    @pytest.mark.parametrize("line", ["0100010000000000", "01000100 0000000", "ZZ000100 00000000"])
    def test_bad_format(self, line):
        with pytest.raises(CodeError):
            parse(line)

    def test_too_many_lines(self):
        with pytest.raises(CodeError):
            encode([CodeLine(Op.STORY_EVENT, value=i) for i in range(64)])

    def test_if_phase_cannot_be_last(self):
        with pytest.raises(CodeError, match="IF_PHASE"):
            parse(encode([CodeLine(Op.STORY_EVENT, value=1), CodeLine(Op.IF_PHASE, value=1)]))

    def test_end_only_added_by_encode(self):
        with pytest.raises(CodeError):
            encode([CodeLine(Op.END)])


# ── runtime ───────────────────────────────────────────────────────────────────

class TestRuntime:
    def test_apply(self):
        r = apply_codes(GIVE_IGNITE, builtin_catalog(), Phase.ACTION_PHASE)
        slot = r.wheel.slots[0]
        assert (slot.item_id, slot.action_id, slot.params) == ("oil_lighter", "ignite", {"flame_height": 7})

    def test_if_phase(self):
        lines = GIVE_IGNITE[:2] + [CodeLine(Op.IF_PHASE, value=Phase.MEETING_PHASE), GIVE_IGNITE[2]]
        action = apply_codes(lines, builtin_catalog(), Phase.ACTION_PHASE)
        meeting = apply_codes(lines, builtin_catalog(), Phase.MEETING_PHASE)
        assert action.wheel.slots[0].params == {"flame_height": 3}   # default
        assert action.skipped_lines == [4]
        assert meeting.wheel.slots[0].params == {"flame_height": 7}

    @pytest.mark.parametrize("bad, msg", [
        (CodeLine(Op.GIVE_ITEM, 0x0099, 0, 0), "no item"),
        (CodeLine(Op.GIVE_ITEM, 0x0001, 0, 8), "slot"),
        (CodeLine(Op.BIND_ACTION, 0x0001, 9, 0), "no action"),
        (CodeLine(Op.BIND_ACTION, 0x0002, 0, 0), "does not hold"),
        (CodeLine(Op.SET_PARAM, 0x0001, 1, set_param_value(0, 11)), "outside"),
        (CodeLine(Op.SET_PARAM, 0x0001, 1, set_param_value(1, 1)), "no param"),
        (CodeLine(Op.SET_PARAM, 0x0003, 0, set_param_value(0, 1)), "no slot"),
        (CodeLine(Op.IF_PHASE, value=9), "unknown phase"),
    ])
    def test_rejects(self, bad, msg):
        lines = GIVE_IGNITE[:2] + [bad, CodeLine(Op.STORY_EVENT, value=1)]
        with pytest.raises(CodeError, match=msg):
            apply_codes(lines, builtin_catalog(), Phase.ACTION_PHASE)

    def test_all_or_nothing(self):
        wheel = CommandWheel()
        with pytest.raises(CodeError):
            apply_codes(GIVE_IGNITE + [CodeLine(Op.GIVE_ITEM, 0x0099, 0, 1)],
                        builtin_catalog(), Phase.ACTION_PHASE, wheel)
        assert wheel.slots[0].item_id is None

    def test_replay_chain(self):
        wheel = apply_codes(GIVE_IGNITE, builtin_catalog(), Phase.ACTION_PHASE).wheel
        rec = ActionRecorder()
        rec.record(1, wheel, 0)
        rec.record(5, wheel, 0)
        exported = rec.export()
        assert len(verify_replay(exported)) == 2
        exported[0]["params"]["flame_height"] = 10
        with pytest.raises(ValueError, match="chain"):
            verify_replay(exported)

    def test_recorder_guards(self):
        wheel = apply_codes(GIVE_IGNITE, builtin_catalog(), Phase.ACTION_PHASE).wheel
        rec = ActionRecorder()
        with pytest.raises(ValueError):
            rec.record(0, wheel, 1)          # empty slot
        rec.record(5, wheel, 0)
        with pytest.raises(ValueError):
            rec.record(4, wheel, 0)          # time going backwards


# ── adapters ──────────────────────────────────────────────────────────────────

class _ModAdapter:
    def __init__(self, info):
        self.info = info

    def deliver(self, wheel, events):
        return {}


class TestAdapters:
    def test_native_online(self):
        reg = default_registry()
        adapter = reg.for_session("ppc-native", online=True)
        wheel = apply_codes(GIVE_IGNITE, builtin_catalog(), Phase.ACTION_PHASE).wheel
        payload = adapter.deliver(wheel, [3])
        assert payload["commands"] == [{"slot": 0, "item": "oil_lighter", "action": "ignite",
                                        "params": {"flame_height": 7}}]
        assert payload["story_events"] == [3]

    def test_mod_api_offline_by_default(self):
        reg = AdapterRegistry()
        reg.register(_ModAdapter(AdapterInfo("some-game", Integration.OFFICIAL_MOD_API)))
        assert reg.for_session("some-game", online=False)
        with pytest.raises(PermissionError):
            reg.for_session("some-game", online=True)

    def test_mod_api_online_needs_policy(self):
        with pytest.raises(ValueError):
            AdapterInfo("some-game", Integration.OFFICIAL_MOD_API, online_allowed=True)
        assert AdapterInfo("some-game", Integration.OFFICIAL_MOD_API, online_allowed=True,
                           policy_url="https://publisher.example/mod-policy")

    def test_only_known_integrations(self):
        assert {i.value for i in Integration} == {"native", "official_mod_api"}
        with pytest.raises(ValueError):
            AdapterInfo("x", "memory_patch")  # type: ignore[arg-type]

    def test_registry_needs_info(self):
        with pytest.raises(ValueError):
            AdapterRegistry().register(object())  # type: ignore[arg-type]
        reg = default_registry()
        with pytest.raises(ValueError):
            reg.register(PPCNativeAdapter())


# ── story packs ───────────────────────────────────────────────────────────────

class TestStoryPack:
    def test_load(self, key, pack_bytes):
        pack = load_pack(pack_bytes, {public_key_hex(key)})
        assert pack.pack_id == "amagi-prologue"
        assert [c.chapter_id for c in pack.chapters] == ["ch01-ignition", "ch02-scout"]
        assert "assets/story/README.md" in pack.assets

    def test_no_trusted_keys(self, pack_bytes):
        with pytest.raises(PackError, match="no trusted"):
            load_pack(pack_bytes, set())

    def test_untrusted_signer(self, pack_bytes):
        with pytest.raises(PackError, match="untrusted"):
            load_pack(pack_bytes, {public_key_hex(generate_private_key())})

    def test_tampered_manifest(self, key, pack_bytes):
        def edit(m):
            manifest = json.loads(m["manifest.json"])
            manifest["title"] = "改ざん"
            m["manifest.json"] = canonical_manifest(manifest)
        with pytest.raises(PackError, match="signature"):
            load_pack(_rezip(pack_bytes, edit), {public_key_hex(key)})

    def test_tampered_asset(self, key, pack_bytes):
        def edit(m):
            m["assets/story/README.md"] = b"changed"
        with pytest.raises(PackError, match="hash"):
            load_pack(_rezip(pack_bytes, edit), {public_key_hex(key)})

    def test_unlisted_file(self, key, pack_bytes):
        def edit(m):
            m["assets/extra.bin"] = b"x"
        with pytest.raises(PackError, match="asset list"):
            load_pack(_rezip(pack_bytes, edit), {public_key_hex(key)})

    @pytest.mark.parametrize("name", ["../evil", "/etc/passwd", "assets/../x", "other/x", "assets\\x"])
    def test_unsafe_paths(self, key, pack_bytes, name):
        def edit(m):
            m[name] = b"x"
        with pytest.raises(PackError, match="unsafe"):
            load_pack(_rezip(pack_bytes, edit), {public_key_hex(key)})

    def test_symlink_rejected(self, key, pack_bytes):
        out = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(pack_bytes)) as src, zipfile.ZipFile(out, "w") as dst:
            for n in src.namelist():
                dst.writestr(n, src.read(n))
            info = zipfile.ZipInfo("assets/link")
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            dst.writestr(info, "/etc/passwd")
        with pytest.raises(PackError, match="symlink"):
            load_pack(out.getvalue(), {public_key_hex(key)})

    def test_not_a_zip(self, key):
        with pytest.raises(PackError, match="zip"):
            load_pack(b"garbage", {public_key_hex(key)})

    def test_bad_code_rejected_at_build(self, key, tmp_path):
        src = tmp_path / "src"
        shutil.copytree(SAMPLE, src)
        manifest = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
        manifest["chapters"][0]["codes"] = manifest["chapters"][0]["codes"].replace("00000007", "00000063")
        (src / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with pytest.raises(CodeError):
            build_pack(src, key, tmp_path / "x.ppcpack")

    def test_param_out_of_range_rejected_at_build(self, key, tmp_path):
        src = tmp_path / "src"
        shutil.copytree(SAMPLE, src)
        manifest = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
        manifest["chapters"][0]["codes"] = encode(
            GIVE_IGNITE[:2] + [CodeLine(Op.SET_PARAM, 0x0001, 1, set_param_value(0, 99))])
        (src / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with pytest.raises(CodeError, match="outside"):
            build_pack(src, key, tmp_path / "x.ppcpack")

    def test_sample_codes_in_repo_are_valid(self):
        manifest = json.loads((SAMPLE / "manifest.json").read_text(encoding="utf-8"))
        for chapter in manifest["chapters"]:
            for phase in Phase:
                apply_codes(parse(chapter["codes"]), builtin_catalog(), phase)


# ── distribution API ──────────────────────────────────────────────────────────

class TestStoreApi:
    @pytest.fixture
    def client(self, key, pack_bytes, tmp_path, monkeypatch):
        packs = tmp_path / "data" / "ppc_packs"
        packs.mkdir(parents=True)
        (packs / "amagi.ppcpack").write_bytes(pack_bytes)
        (packs / "broken.ppcpack").write_bytes(b"garbage")
        monkeypatch.setenv("PINKPOP_DATA_ROOT", str(tmp_path / "data"))
        monkeypatch.setenv("PPC_TRUSTED_KEYS", public_key_hex(key))
        from pinkpop.service import create_app
        return TestClient(create_app())

    def test_items(self, client):
        items = client.get("/api/v1/ppc/items").json()["items"]
        assert [i["item_id"] for i in items][0] == "oil_lighter"

    def test_lists_only_verified_packs(self, client):
        packs = client.get("/api/v1/ppc/packs").json()["packs"]
        assert [p["pack_id"] for p in packs] == ["amagi-prologue"]

    def test_download_verifies_client_side(self, client, key):
        r = client.get("/api/v1/ppc/packs/amagi-prologue/download")
        assert r.status_code == 200
        pack = load_pack(r.content, {public_key_hex(key)})
        assert r.headers["x-ppc-pack-sha256"] == pack.sha256

    @pytest.mark.parametrize("pid", ["nope", "..%2F..%2Fetc%2Fpasswd", "broken"])
    def test_unknown_pack_404(self, client, pid):
        assert client.get(f"/api/v1/ppc/packs/{pid}/download").status_code == 404

    def test_no_trusted_keys_lists_nothing(self, client, monkeypatch):
        monkeypatch.delenv("PPC_TRUSTED_KEYS")
        assert client.get("/api/v1/ppc/packs").json()["packs"] == []


# ── CLI ───────────────────────────────────────────────────────────────────────

class TestCli:
    def test_keygen(self, tmp_path, capsys):
        assert cli_main(["keygen", "--out", str(tmp_path)]) == 0
        pem = tmp_path / "ppc-signing-key.pem"
        assert stat.S_IMODE(pem.stat().st_mode) == 0o600
        assert cli_main(["keygen", "--out", str(tmp_path)]) == 1   # never overwrite

    def test_build_and_play_json(self, key, tmp_path, capsys):
        pem = tmp_path / "k.pem"
        pem.write_bytes(private_key_pem(key))
        out = tmp_path / "p.ppcpack"
        assert cli_main(["build", str(SAMPLE), "--key", str(pem), "--out", str(out)]) == 0
        capsys.readouterr()
        assert cli_main(["play", str(out), "--trust", public_key_hex(key),
                         "--chapter", "ch02-scout", "--phase", "meeting", "--json"]) == 0
        view = json.loads(capsys.readouterr().out)
        assert view["commands"][-1] == {"slot": 3, "item": "toy_airplane", "action": "scout",
                                        "params": {"range": 8}}

    def test_play_untrusted_fails(self, pack_bytes, tmp_path):
        path = tmp_path / "p.ppcpack"
        path.write_bytes(pack_bytes)
        assert cli_main(["play", str(path), "--trust", "ab" * 32]) == 2

    @pytest.mark.parametrize("url, ok", [
        ("https://packs.example.com", True),
        ("http://127.0.0.1:8739", True),
        ("http://localhost:8739", True),
        ("http://example.com", False),
        ("file:///etc/passwd", False),
        ("ftp://127.0.0.1", False),
    ])
    def test_server_url_policy(self, url, ok):
        if ok:
            assert _check_server_url(url)
        else:
            with pytest.raises(PackError):
                _check_server_url(url)


# ── role loadouts ─────────────────────────────────────────────────────────────

class TestLoadouts:
    def test_ceo_loadout_action_phase(self):
        from ppc_sdk.loadouts import get_loadout
        loadout = get_loadout("ceo")
        assert loadout.role == "C.E.O"
        result = loadout.apply()
        assert result.skipped_lines == [12]       # meeting-only line skipped
        slots = result.wheel.slots
        assert slots[0].item_id == "energy_blade" and slots[0].action_id == "ignite"
        assert slots[0].params == {"colour": 2, "blade_length": 10}
        assert slots[3].params == {"range": 3}

    def test_ceo_loadout_meeting_range(self):
        from ppc_sdk.loadouts import get_loadout
        result = get_loadout("ceo").apply(Phase.MEETING_PHASE)
        assert result.wheel.slots[3].params == {"range": 8}

    def test_unknown_loadout(self):
        from ppc_sdk.loadouts import get_loadout
        with pytest.raises(KeyError):
            get_loadout("nope")

    def test_cli_loadout_json(self, capsys):
        from ppc_sdk.cli import main
        assert main(["loadout", "ceo", "--json"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["role"] == "C.E.O"
        assert out["commands"][0]["item"] == "energy_blade"


# ── four-form fields ──────────────────────────────────────────────────────────

class TestFields:
    def test_four_forms_in_bounds(self):
        from ppc_sdk.fields import all_fields
        fields = all_fields()
        assert [f.form for f in fields] == ["★", "A", "A+", "B", "C", "D"]
        for f in fields:
            assert f.bounds_ok(), f.field_id
            assert any(p.tag for p in f.prims)

    def test_unknown_style_rejected(self):
        from ppc_sdk.fields import Prim
        with pytest.raises(ValueError):
            Prim("box", "red")

    def test_data_js_in_sync(self):
        from ppc_sdk.fields import fields_data_js
        shipped = Path(__file__).resolve().parents[2] / "desktop/ppc/fields.data.js"
        assert shipped.read_text(encoding="utf-8") == fields_data_js(), \
            "regenerate: python -m ppc_sdk fields --js > desktop/ppc/fields.data.js"

    def test_cli_fields_json(self, capsys):
        assert cli_main(["fields"]) == 0
        data = json.loads(capsys.readouterr().out)
        assert data["format"] == "ppcfield/1" and len(data["fields"]) == 6

    def test_field_a_building_services(self):
        from ppc_sdk.fields import A_FLOORS, clashes, structural
        f = structural()
        tags = [p.tag for p in f.prims]
        assert A_FLOORS >= 7
        windows = [t for t in tags if t.startswith("window")]
        assert len(windows) == 104
        for w in windows:                       # every window has its FCU and both branches
            suffix = w[len("window"):]
            assert "fcu" + suffix in tags
            assert "chw_branch_s" + suffix in tags and "chw_branch_r" + suffix in tags
        assert clashes(f) == []

    def test_clash_check_detects_duct_through_beam(self):
        import dataclasses
        from ppc_sdk.fields import A_STOREY, Prim, clashes, structural
        f = structural()
        bad = Prim("box", "gold", 1.8, 5.6, A_STOREY - 0.4, 3.0, 0.8, 0.45, tag="duct_bad")
        f = dataclasses.replace(f, prims=f.prims + (bad,))
        assert ("duct_bad", "beam") in clashes(f)

    def test_field_b_ppc_mansion_and_ceo_carpet(self):
        from ppc_sdk.fields import A_BAY, A_NY, civil, clashes, fields_listing
        f = civil()
        assert f.name == "PPCマンション C.E.O アプローチ"
        tags = [p.tag for p in f.prims]
        assert sum(t.startswith("window") for t in tags) == 104
        assert clashes(f) == []
        carpet = next(p for p in f.prims if p.tag == "ceo_carpet")
        xs = [q[0] for q in carpet.points]
        ys = [q[1] for q in carpet.points]
        facade_y = 6.0 + A_NY * A_BAY                      # mansion south façade
        assert abs(min(ys) - facade_y) < 0.5 and max(ys) > f.size[1] - 1   # entrance -> gate
        annex = next(p for p in f.prims if p.tag == "annex")
        assert annex.x + annex.w < min(xs)                 # carpet clear of the annex
        labels = {p.text for p in f.prims if p.kind == "label"}
        assert {"C.E.O", "PPC MANSION"} <= labels
        assert "(B) PPCマンション C.E.O アプローチ" in fields_listing()


# ── field C: LV cable sizing, game loop, QPU, field D coupling ───────────────

@pytest.fixture(scope="module")
def design():
    from ppc_sdk.lvsizing import size_design
    return size_design()


class TestFieldC:
    def test_inputs_and_counts(self, design):
        assert len(design.input_files) == 30
        assert len(design.feeders) == 32
        assert [f.index for f in design.feeders] == list(range(32))
        fcu = [b for f in design.feeders if f.feeder_id.endswith("-FCU") for b in f.branches]
        assert len(fcu) == 104                     # one branch per field-A window FCU
        assert design.ok

    def test_voltage_drop_limits(self, design):
        lim = design.system["vd_limits_pct"]
        for f in design.feeders:
            assert f.vd_pct <= lim["feeder"] + 1e-9
            assert f.iz_a >= f.in_a >= f.ib_a
            for b in f.branches:
                assert b.total_vd_pct <= lim["total"][b.category] + 1e-9

    def test_long_route_forces_bigger_cable(self, design, tmp_path):
        import shutil as _sh
        from ppc_sdk.lvsizing import DATA_DIR, size_design
        _sh.copytree(DATA_DIR, tmp_path / "c")
        routes = json.loads((tmp_path / "c/03_routes.json").read_text())
        routes["routes"]["plant"]["base_m"] = 160
        (tmp_path / "c/03_routes.json").write_text(json.dumps(routes))
        longer = size_design(tmp_path / "c")
        assert longer.feeder("D-chiller_1").mm2 > design.feeder("D-chiller_1").mm2
        assert longer.feeder("D-chiller_1").vd_pct <= 2.5

    def test_switchboard_mismatch_rejected(self, tmp_path):
        import shutil as _sh
        from ppc_sdk.lvsizing import DATA_DIR, DesignError, size_design
        _sh.copytree(DATA_DIR, tmp_path / "c")
        (tmp_path / "c/35_b_common_light.json").unlink()
        with pytest.raises(DesignError):
            size_design(tmp_path / "c")

    def test_field_d_links(self, design):
        d = design.interfaces["field_d"]
        linked = {f.link["tag"]: f.link["role"] for f in design.feeders if f.link}
        assert set(linked) == set(d["cooling_equipment"]) | set(d["heat_sources"])

    def test_game_loop_cooling_and_heat(self, design):
        from ppc_sdk.lvsizing import FeederNetwork
        net = FeederNetwork(design)
        base = net.tick(0.1)
        net.set_cooling_demand(0.5)
        half = net.tick(0.1)
        assert half["load_kw"] < base["load_kw"]
        assert base["heat_to_field_d_kw"] == pytest.approx(38.0)   # 4 racks
        net.set_demand("D-game_rack_a", 0.0)
        assert net.tick(0.1)["heat_to_field_d_kw"] == pytest.approx(28.0)

    def test_overload_trips_and_qasm(self, design):
        from ppc_sdk.lvsizing import FeederNetwork
        net = FeederNetwork(design)
        assert "x feeder" not in net.to_qasm()
        net.overload("B-lift_1", 2.0)
        for _ in range(200):
            state = net.tick(0.1)
        row = next(r for r in state["feeders"] if r["id"] == "B-lift_1")
        assert row["tripped"] and row["current_a"] == 0
        qasm = net.to_qasm()
        assert "qubit[32] feeder;" in qasm and "x feeder[28];" in qasm
        net.reset("B-lift_1")
        assert "B-lift_1" not in net.tripped

    def test_field_c_and_cli(self, capsys):
        from ppc_sdk.fields import electrical
        f = electrical()
        assert f.notes and "フィーダー 32" in f.notes[0]
        assert any(p.tag == "port_field_d" for p in f.prims)
        assert sum(p.tag.startswith("msb_") and p.tag != "msb_incomer" for p in f.prims) == 32
        assert cli_main(["lvsize"]) == 0
        assert "判定 OK" in capsys.readouterr().out
        assert cli_main(["lvsize", "--qasm"]) == 0
        assert capsys.readouterr().out.startswith("OPENQASM 3.0;")


# ── shared campus + IFC ───────────────────────────────────────────────────────

class TestCampus:
    def test_six_inputs_and_rules(self):
        from ppc_sdk.campus import DATA_DIR, INPUT_FILES, buffer_crossings, load_campus, validate
        assert len(INPUT_FILES) == 6 and sorted(p.name for p in DATA_DIR.glob("*.json")) == list(INPUT_FILES)
        c = load_campus()
        assert validate(c) == [] and buffer_crossings(c) == []
        assert len(c.members) == 16 and {m["home_field"] for m in c.members} == {"A", "B", "C", "D"}

    def test_spawn_in_buffer_is_flagged(self, tmp_path):
        import shutil as _sh
        from ppc_sdk.campus import DATA_DIR, load_campus, validate
        _sh.copytree(DATA_DIR, tmp_path / "c")
        doc = json.loads((tmp_path / "c/4_members.json").read_text(encoding="utf-8"))
        doc["members"][0]["spawn"] = [6, 20]          # inside the 3 m buffer, outside the wetland
        (tmp_path / "c/4_members.json").write_text(json.dumps(doc), encoding="utf-8")
        assert any("wetland buffer" in p for p in validate(load_campus(tmp_path / "c")))

    def test_field_b_uses_campus_wetland(self):
        from ppc_sdk.campus import load_campus
        from ppc_sdk.fields import civil
        wet = next(p for p in civil().prims if p.tag == "wetland")
        assert [tuple(q) for q in wet.points] == load_campus().wetland

    def test_ifc_export(self):
        from ppc_sdk.campus import export_ifc, ifc_guid, ifc_str, load_campus
        text = export_ifc(load_campus())
        assert text.startswith("ISO-10303-21;") and "FILE_SCHEMA(('IFC4'));" in text
        assert text.count("IFCBUILDING(") == 4 and text.count("'MENTE_MEMBER_SPAWN'") == 16
        assert text.count("IFCGEOGRAPHICELEMENT(") == 2
        assert ifc_str("湿地") == "'\\X2\\6E7F5730\\X0\\'"
        g = ifc_guid("ns", "a")
        assert len(g) == 22 and g == ifc_guid("ns", "a") != ifc_guid("ns", "b")
        shipped = Path(__file__).resolve().parents[2] / "desktop/ppc/campus.ifc"
        assert shipped.read_text(encoding="utf-8") == text, \
            "regenerate: python -m ppc_sdk campus --ifc desktop/ppc/campus.ifc"

    def test_ifc_schema_valid(self, tmp_path):
        ifcopenshell = pytest.importorskip("ifcopenshell")
        import ifcopenshell.validate
        from ppc_sdk.campus import export_ifc, load_campus
        path = tmp_path / "campus.ifc"
        path.write_text(export_ifc(load_campus()), encoding="utf-8")
        log = ifcopenshell.validate.json_logger()
        ifcopenshell.validate.validate(ifcopenshell.open(str(path)), log)
        assert log.statements == []


# ── field D: keyboard-layout coolers in the game loop ────────────────────────

class TestKeyCoolers:
    def test_equal_byte_frames(self):
        from ppc_sdk.keycooler import KeyCooler
        q, a = KeyCooler("qwerty"), KeyCooler("azerty")
        for c in (q, a):
            assert len(c.keymap.normal_map) == len(c.keymap.shift_map) == len(c.keymap.reverse_map) == 256
            assert c.keymap.nbytes + c.ring.nbytes == 896
            assert c.face_area_u2 == pytest.approx(75.0) and c.width_u == 15
        assert len(q.keys) == 61 and len(a.keys) == 62

    def test_layout_semantics(self):
        from ppc_sdk.keycooler import KeyCooler
        q, a = KeyCooler("qwerty"), KeyCooler("azerty")
        assert q.keymap.reverse_map[ord("q")] == 0x10 and a.keymap.reverse_map[ord("a")] == 0x10
        assert q.keymap.reverse_map[ord("1")] == 0x02                    # unshifted
        assert a.keymap.reverse_map[ord("1")] == 0x02 | 0x80             # needs Shift
        assert a.keymap.normal_map[0x03] == ord("é".encode("latin-1"))

    def test_space_ratio_changes_size_not_bytes(self):
        from ppc_sdk.keycooler import bench_row
        small, nominal, big = (bench_row("azerty", s) for s in (4.0, 6.25, 7.0))
        assert small["keymap_bytes"] == nominal["keymap_bytes"] == big["keymap_bytes"]
        assert small["capacity_kw"] < nominal["capacity_kw"] < big["capacity_kw"]
        assert big["board_m"][0] > nominal["board_m"][0]
        q, a = bench_row("qwerty", 6.25), bench_row("azerty", 6.25)
        assert (q["events_full_on"], a["events_full_on"]) == (37, 57)
        assert a["ticks_full_on"] > q["ticks_full_on"]

    def test_ring_overflow_counts_drops(self):
        from ppc_sdk.keycooler import SpscRing
        r = SpscRing(4)
        assert all(r.push(i) for i in range(4)) and not r.push(9) and r.dropped == 1
        assert [r.pop() for _ in range(5)] == [0, 1, 2, 3, None]
        with pytest.raises(ValueError):
            SpscRing(6)

    def test_press_release_cycle(self):
        from ppc_sdk.keycooler import KeyCooler
        c = KeyCooler("azerty")
        c.press("1")
        c.top_half()
        c.bottom_half(16)
        assert c.active == {0x02} and not c.shift_down and c.capacity_kw > 0
        c.release("1")
        c.top_half()
        c.bottom_half(16)
        assert c.active == set() and c.capacity_kw == 0


class TestCoolingLoop:
    def test_loop_settles_and_feeds_back_to_c(self):
        from ppc_sdk.coolingloop import CoolingPlant
        p = CoolingPlant()
        rows = p.run(120)
        assert rows[-1]["temp_c"] < rows[0]["temp_c"]
        assert abs(rows[-1]["temp_c"] - p.loop["t_set_c"]) < 1.0
        assert rows[-1]["rack_heat_kw"] == pytest.approx(38.0)
        demand = rows[-1]["cooling_demand"]
        assert p.network.demand["D-chiller_1"] == pytest.approx(demand, abs=1e-3)

    def test_heat_follows_members_and_racks(self):
        from ppc_sdk.coolingloop import CoolingPlant
        p = CoolingPlant()
        full = p.tick(0.1)["heat_kw"]
        p.set_members_present(0)
        empty = p.tick(0.1)["heat_kw"]
        p.network.overload("D-game_rack_a", 1.5)
        hot = p.tick(0.1)["heat_kw"]
        assert empty < full and hot == pytest.approx(empty + 5.0)

    def test_field_d_has_every_c_link(self, design):
        from ppc_sdk.fields import mechanical
        tags = {p.tag for p in mechanical().prims}
        linked = {f.link["tag"] for f in design.feeders if f.link}
        assert linked <= tags and "port_field_c" in tags

    def test_cli(self, capsys):
        assert cli_main(["cooling", "--bench"]) == 0
        assert "768+128" in capsys.readouterr().out
        assert cli_main(["cooling", "--run", "2", "--json"]) == 0
        assert "temp_c" in json.loads(capsys.readouterr().out)
        assert cli_main(["campus"]) == 0


# ── field A roof deck (21 + 10 inputs) ───────────────────────────────────────

@pytest.fixture(scope="module")
def roof():
    from ppc_sdk.roofdeck import design_roof
    return design_roof()


class TestRoofDeck:
    def test_inputs_and_result(self, roof):
        assert len(roof.files) == 21 and len(roof.snow_files) == 10
        assert roof.ok
        assert len(roof.joists) == 19 and len(roof.girders) == 8
        assert all(m.utilisation <= 1.0 for m in roof.joists + roof.girders)

    def test_drift_next_to_tower_and_parapet(self, roof):
        sf = roof.snow_fn
        assert sf(9, 6) == pytest.approx(0.8 * 1.2)                 # mu1 sk away from projections
        assert sf(13.9, 2.0) > sf(0.2, 6) > sf(9, 6)                 # tower drift > parapet drift > roof
        assert sf(15, 2) == 0.0                                       # under the tower itself

    def test_members_fit_frame_and_tower_bay_is_heavier(self, roof):
        from ppc_sdk.fields import A_BEAM_DEPTH
        assert max(g.depth_mm for g in roof.girders) <= A_BEAM_DEPTH * 1000
        tower = [j for j in roof.joists if j.member_id.startswith("J-B31")]
        other = [j for j in roof.joists if j.member_id.startswith("J-B11")]
        assert max(j.m_ed_knm for j in tower) > max(j.m_ed_knm for j in other)

    def test_generator_energy_is_physics(self, roof):
        jan = next(m for m in roof.generator["monthly"] if m["month"] == 1)
        area = 18 * 12 - 3.2 * 3.0
        expected = 0.45 * area * 150 * 9.81 * 32 * 0.6 / 3.6e6
        assert jan["kwh"] == pytest.approx(expected, abs=1e-3)

    def test_more_snow_needs_more_steel(self, roof, tmp_path):
        import shutil as _sh
        from ppc_sdk.roofdeck import DATA_DIR, RoofError, design_roof
        _sh.copytree(DATA_DIR, tmp_path / "r")
        site = tmp_path / "r/snow/s00_site.json"
        doc = json.loads(site.read_text(encoding="utf-8"))
        doc["sk_kpa"] = 2.0
        site.write_text(json.dumps(doc), encoding="utf-8")
        heavy = design_roof(tmp_path / "r")
        mass = lambda r: sum(int(m.section[3:]) for m in r.joists)  # noqa: E731
        assert mass(heavy) > mass(roof)
        (tmp_path / "r/snow/s09_month_05.json").unlink()
        with pytest.raises(RoofError):
            design_roof(tmp_path / "r")

    def test_roof_drawn_on_field_a_without_clashes(self):
        from ppc_sdk.fields import clashes, roof_field, structural
        a = structural()
        tags = {p.tag for p in a.prims}
        assert {"roof_joist", "steel_deck", "load_flow_girder", "snow_surface", "diaphragm_chord",
                "roof_generator"} <= tags
        assert clashes(a) == []
        assert roof_field().notes and cli_main(["roofdeck"]) == 0


# ── field D cooling-tower LCC (50 inputs) ────────────────────────────────────

class TestTowerLcc:
    @pytest.fixture(scope="class")
    def lcc(self):
        from ppc_sdk.towerlcc import evaluate
        return evaluate(peak_kw=409.2, c_fan_kw=30.0)

    def test_fifty_inputs_three_options(self, lcc):
        assert lcc["files"] == 50 and lcc["period_years"] == 25
        assert {o.option_id for o in lcc["options"]} == {"open_circuit", "closed_circuit", "hybrid"}
        assert [o.npv_jpy for o in lcc["options"]] == sorted(o.npv_jpy for o in lcc["options"])

    def test_physics_shows_in_results(self, lcc):
        by = {o.option_id: o for o in lcc["options"]}
        assert by["hybrid"].annual["makeup_m3"] < by["open_circuit"].annual["makeup_m3"]   # dry mode in winter
        assert by["closed_circuit"].annual["chiller_kwh"] > by["open_circuit"].annual["chiller_kwh"]  # approach
        assert by["open_circuit"].c_feeder_ok and not by["closed_circuit"].c_feeder_ok

    def test_tariff_change_moves_npv(self, lcc, tmp_path):
        import shutil as _sh
        from ppc_sdk.towerlcc import DATA_DIR, LccError, evaluate
        _sh.copytree(DATA_DIR, tmp_path / "l")
        p = tmp_path / "l/02_tariff_water.json"
        p.write_text(json.dumps({"jpy_per_m3": 2000.0}), encoding="utf-8")
        dear = evaluate(tmp_path / "l", peak_kw=409.2, c_fan_kw=30.0)
        assert dear["recommended"] == "hybrid"                       # expensive water favours dry mode
        (tmp_path / "l/64_year_25.json").unlink()
        with pytest.raises(LccError):
            evaluate(tmp_path / "l", peak_kw=409.2, c_fan_kw=30.0)

    def test_cli(self, capsys):
        assert cli_main(["towerlcc"]) == 0
        assert "推奨" in capsys.readouterr().out


# ── hybrid tower selected → field C ct_fan feeders upgraded ──────────────────

class TestHybridFeederUpgrade:
    def test_c_feeders_upgraded_and_resized(self):
        from ppc_sdk.lvsizing import size_design
        d = size_design()
        ups = [f for f in d.feeders if f.upgraded_from]
        assert [f.feeder_id for f in ups] == ["D-ct_fan_1", "D-ct_fan_2"]
        for f in ups:
            assert f.kw > f.upgraded_from["kw"] and f.mm2 >= f.upgraded_from["mm2"]
            assert f.upgraded_from["for_option"] == "hybrid" and f.ok
        assert len(d.feeders) == 32 and len(d.input_files) == 30 and d.ok

    def test_hybrid_selected_and_fits_c(self):
        from ppc_sdk.towerlcc import evaluate
        r = evaluate(peak_kw=409.2)
        by = {o.option_id: o for o in r["options"]}
        assert r["selected"] == "hybrid" and r["recommended"] == "open_circuit"
        assert r["c_fan_feeder_kw"] == pytest.approx(37.0)
        assert by["hybrid"].fan_kw_total == pytest.approx(37.0)          # fans + spray pump
        assert by["hybrid"].c_feeder_ok and not by["closed_circuit"].c_feeder_ok
        assert r["selected_premium_jpy"] == by["hybrid"].npv_jpy - by["open_circuit"].npv_jpy > 0

    def test_upgrade_must_increase_load(self, tmp_path):
        import shutil as _sh
        from ppc_sdk.lvsizing import DATA_DIR, DesignError, size_design
        _sh.copytree(DATA_DIR, tmp_path / "c")
        p = tmp_path / "c/22_d_ct_fan_1.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["feeders"][0]["upgrade"]["from_kw"] = 20
        p.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(DesignError):
            size_design(tmp_path / "c")

    def test_drawn_on_fields_c_and_d(self):
        from ppc_sdk.fields import electrical, mechanical
        c_tags = {p.tag for p in electrical().prims}
        assert {"upgrade_d_ct_fan_1", "upgrade_d_ct_fan_2"} <= c_tags
        d = mechanical()
        assert {"spray_pump_1", "spray_pump_2"} <= {p.tag for p in d.prims}
        assert any("増強済" in n and "適合" in n for n in d.notes)


class TestFeederUpgradeCost:
    def test_upgrade_cost_in_hybrid_initial_cost(self):
        from ppc_sdk.towerlcc import evaluate
        lengths = {"D-ct_fan_1": 57.0, "D-ct_fan_2": 60.0}
        r = evaluate(peak_kw=409.2, feeder_lengths=lengths)
        by = {o.option_id: o for o in r["options"]}
        expected = 117 * (2400 + 1800 + 500) + 2 * 30000
        assert by["hybrid"].breakdown["c_upgrade"] == expected
        assert by["hybrid"].breakdown["capex+install"] == 22_000_000 + 3_000_000 + expected
        assert by["open_circuit"].breakdown["c_upgrade"] == 0

    def test_longer_route_costs_more_and_unknown_feeder_fails(self):
        from ppc_sdk.towerlcc import LccError, evaluate
        short = evaluate(peak_kw=409.2, feeder_lengths={"D-ct_fan_1": 57.0, "D-ct_fan_2": 60.0})
        long_ = evaluate(peak_kw=409.2, feeder_lengths={"D-ct_fan_1": 157.0, "D-ct_fan_2": 160.0})
        h = lambda r: next(o for o in r["options"] if o.option_id == "hybrid")  # noqa: E731
        assert h(long_).npv_jpy - h(short).npv_jpy == 200 * 4700
        with pytest.raises(LccError):
            evaluate(peak_kw=409.2, feeder_lengths={"D-ct_fan_1": 57.0})

    def test_lengths_default_to_field_c(self):
        from ppc_sdk.towerlcc import c_feeder_lengths
        L = c_feeder_lengths()
        assert L["D-ct_fan_1"] == 57 and L["D-ct_fan_2"] == 60


# ── IQ Par: crew pay rules and ad budget ─────────────────────────────────────

class TestIqPar:
    @pytest.fixture(scope="class")
    def sim(self):
        from ppc_sdk.iqpar import simulate
        return simulate()

    def test_pasted_team_table_reproduced_and_flagged(self, sim):
        team = next(c for c in sim["crews"] if c["id"] == "team4")
        given = team["pay"]["given"]
        assert [r["pay_jpy"] for r in given["rows"]] == [3300, 3450, 3150, 2100]
        assert given["total_jpy"] == 12000 and not given["within_budget"] and not given["min_wage_ok"]
        assert [r["label"] for r in given["rows"]] == ["Eagle", "Par", "Par-", "Par+"]

    def test_revised_crew_fits_budget_and_min_wage(self, sim):
        rev = next(c for c in sim["crews"] if c["id"] == "team4_2h")
        for rid in ("fixed", "hybrid"):
            t = rev["pay"][rid]
            assert t["within_budget"] and t["min_wage_ok"]
        assert all(r["pay_jpy"] >= 1121 * 2 - 1 for r in rev["pay"]["hybrid"]["rows"])

    def test_feasibility_is_crew_hours_times_min_wage(self, sim):
        f = {(x["members"], x["hours"]): x for x in sim["feasibility"]}
        assert f[(4, 3.0)]["min_cost_jpy"] == 13452 and not f[(4, 3.0)]["fits"]
        assert f[(4, 2.0)]["fits"] and f[(3, 2.5)]["fits"]

    def test_ads_respect_budget_min_share_and_par(self, sim):
        a = sim["ads"]
        assert sum(t["spend_jpy"] for t in a["tiers"]) == a["budget_jpy"]
        assert all(t["share"] >= 0.2 - 1e-9 for t in a["tiers"])
        prem = next(t for t in a["tiers"] if t["id"] == "premium")
        assert prem["par_cpa_jpy"] == 9000 / 1.5

    def test_signup_objective_moves_budget_to_entry(self, sim, tmp_path):
        import shutil as _sh
        from ppc_sdk.iqpar import DATA_DIR, IqParError, simulate
        _sh.copytree(DATA_DIR, tmp_path / "q")
        p = tmp_path / "q/20_ads.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["objective"] = "signups"
        p.write_text(json.dumps(doc), encoding="utf-8")
        r = simulate(tmp_path / "q")
        e = lambda x: next(t for t in x["ads"]["tiers"] if t["id"] == "entry")["spend_jpy"]  # noqa: E731
        assert e(r) > e(sim) and r["ads"]["signups"] > sim["ads"]["signups"]
        doc["min_share"] = {"premium": 0.7, "entry": 0.7}
        p.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(IqParError):
            simulate(tmp_path / "q")

    def test_cli(self, capsys):
        assert cli_main(["iqpar"]) == 0
        assert "最低賃金" in capsys.readouterr().out


class TestInputSchema:
    """ppcinput/1: one input document for IQ Par and QPU Pop Pass."""

    @staticmethod
    def _doc():
        from ppc_sdk.inputs import DATA
        return json.loads((DATA / "inputs" / "sample_input.json").read_text(encoding="utf-8"))

    def test_sample_matches_the_ads(self):
        from ppc_sdk.inputs import validate
        r = validate(self._doc())
        assert r["iqpar"]["total"] == {"par": 18, "strokes": 16, "diff": -2}
        assert [h["label"] for h in r["iqpar"]["scorecard"]] == ["Birdie", "Par", "Eagle", "Bogey"]
        seats = {s["seat"]: s for s in r["qpu_pass"]["seats"]}
        assert (seats["A"]["processor"], seats["A"]["qubits"]) == ("Heron r2", 156)
        assert seats["D"]["qubits"] == 127 and seats["D"]["game_qubits"] == 156 and seats["D"]["qubits_override"]

    def test_game_value_equal_to_published_is_not_an_override(self):
        from ppc_sdk.inputs import validate
        d = self._doc()
        d["qpu_pass"]["seats"][3]["game_qubits"] = 127
        s = validate(d)["qpu_pass"]["seats"][3]
        assert s["game_qubits"] is None and not s["qubits_override"]

    def test_retired_backend_gets_a_memorial_pass(self):
        from ppc_sdk.inputs import validate
        d = self._doc()
        d["qpu_pass"]["seats"][3]["status"] = "retired"
        assert validate(d)["qpu_pass"]["seats"][3]["pass_kind"] == "memorial"

    def test_ad_view_never_carries_game_qubits(self):
        from ppc_sdk.inputs import ad_view, validate
        view = ad_view(validate(self._doc()))
        assert "game_qubits" not in json.dumps(view) and "qubits_override" not in json.dumps(view)
        assert view["qpu_pass"]["seats"][3]["qubits"] == 127

    def test_every_error_reported_with_its_path(self):
        from ppc_sdk.inputs import InputError, validate
        d = self._doc()
        d["source"]["device"] = "joystick"
        d["iqpar"]["scorecard"][1]["hole"] = 1
        d["iqpar"]["scorecard"][2]["par"] = 9
        d["qpu_pass"]["seats"][0]["backend"] = "ibm_nowhere"
        d["qpu_pass"]["seats"][1]["seat"] = "A"
        d["qpu_pass"]["seats"][2]["game_qubits"] = 0
        d["extra"] = 1
        with pytest.raises(InputError) as e:
            validate(d)
        paths = {p for p, _ in e.value.errors}
        assert paths == {"/source/device", "/iqpar/scorecard/1/hole", "/iqpar/scorecard/2/par",
                         "/qpu_pass/seats/0/backend", "/qpu_pass/seats/1/seat",
                         "/qpu_pass/seats/2/game_qubits", "/extra"}

    def test_needs_a_game_block_and_known_pattern(self):
        from ppc_sdk.inputs import InputError, validate
        with pytest.raises(InputError):
            validate({"schema": "ppcinput/1", "source": {"device": "cli"}})
        d = self._doc()
        d["iqpar"]["pattern"] = "nobody"
        with pytest.raises(InputError, match="unknown pattern"):
            validate(d)

    def test_registry_matches_cure_initial(self):
        pytest.importorskip("fastapi")
        import cure_initial
        from ppc_sdk.inputs import published_backends
        for name, pub in published_backends().items():
            meta = cure_initial._BACKEND_META[name]
            assert (meta["processor"], meta["qubits"]) == (pub["processor"], pub["qubits"])

    def test_cli(self, tmp_path, capsys):
        assert cli_main(["input"]) == 0
        assert "ゲーム設定 156q" in capsys.readouterr().out
        assert cli_main(["input", "--ad"]) == 0
        assert "game_qubits" not in capsys.readouterr().out
        bad = tmp_path / "bad.json"
        bad.write_text("{", encoding="utf-8")
        assert cli_main(["input", str(bad)]) == 1


class TestInputRoulette:
    """Four-table roulette: every input device produces discards."""

    def test_turn_order_and_deal(self):
        from ppc_sdk.inputdevice import Discard, Roulette
        r = Roulette.for_game("iqpar")
        assert r.current == "structure" and r.wind("mechanical") == "北"
        # out of turn: West discards first, the turn stays with East
        assert r.discard(Discard("electrical", {"task_ja": "電圧降下", "par": 4, "strokes": 2})) == []
        assert r.current == "structure"
        for t, s in (("structure", 3), ("civil", 5), ("mechanical", 6)):
            assert r.discard(Discard(t, {"task_ja": t, "par": 4, "strokes": s})) == []
        doc = r.deal("form")
        assert doc["source"]["device"] == "form"
        assert [h["hole"] for h in doc["iqpar"]["scorecard"]] == [1, 2, 3, 4]

    def test_caddie_names_the_problem_and_keeps_nothing(self):
        from ppc_sdk.inputdevice import Discard, Roulette
        r = Roulette.for_game("iqpar")
        msgs = r.discard(Discard("structure", {"task_ja": "", "par": 9, "strokes": 3}))
        assert any(m.startswith("par") for m in msgs) and any(m.startswith("task_ja") for m in msgs)
        assert "structure" not in r.collected
        assert r.discard(Discard("east", {})) == ["unknown table 'east'"]

    def test_caddie_catches_two_seats_on_one_qpu(self):
        from ppc_sdk.inputdevice import Discard, Roulette
        r = Roulette.for_game("qpu_pass")
        assert r.discard(Discard("A", {"backend": "ibm_kyoto"})) == []
        assert r.discard(Discard("B", {"backend": "ibm_kyoto"}))
        # a table may replace its own tile
        assert r.discard(Discard("A", {"backend": "ibm_kyoto", "game_qubits": 156})) == []

    def test_deal_before_full_is_refused(self):
        from ppc_sdk.inputdevice import Roulette
        from ppc_sdk.inputs import InputError
        with pytest.raises(InputError, match="still to discard"):
            Roulette.for_game("qpu_pass").deal("cli")

    def test_cli_card_reasks_until_the_caddie_passes(self, monkeypatch, capsys, tmp_path):
        answers = iter(["断面", "4", "3", "湿地", "7", "5", "湿地", "5", "5",
                        "電圧降下", "", "2", "冷却塔", "5", "6"])
        monkeypatch.setattr("builtins.input", lambda _p="": next(answers))
        out = tmp_path / "card.json"
        assert cli_main(["iqpar", "--card", "--pattern", "team4_2h", "--out", str(out)]) == 0
        assert "キャディ: par" in capsys.readouterr().out
        assert cli_main(["input", str(out)]) == 0

    def test_cli_qpu_pass_seats(self, capsys):
        args = ["qpu-pass", "--seat", "A=ibm_marrakesh", "--seat", "B=ibm_sherbrooke",
                "--seat", "C=ibm_brisbane", "--seat", "D=ibm_kyoto:156"]
        assert cli_main(args) == 0
        out = capsys.readouterr().out
        assert '"qubits": 127' in out and "game_qubits" not in out
        assert cli_main(["qpu-pass", "--seat", "A=ibm_kyoto", "--seat", "B=ibm_kyoto"]) == 1


class TestOutputFields:
    """Outputs from a validated ppcinput/1 document."""

    @staticmethod
    def _doc(**seat_d):
        from ppc_sdk.inputs import DATA, validate
        d = json.loads((DATA / "inputs" / "sample_input.json").read_text(encoding="utf-8"))
        d["qpu_pass"]["seats"][3].update(seat_d)
        return validate(d)

    def test_public_list_has_no_game_columns(self):
        from ppc_sdk.outputs import qpu_rows, to_csv
        doc = self._doc()
        pub = to_csv(qpu_rows(doc))
        assert "game_qubits" not in pub and "156,True" not in pub
        assert pub.startswith("﻿seat,backend,processor,qubits")
        assert "D,ibm_kyoto,Eagle r3,127,verify,admit," in pub
        internal = qpu_rows(doc, public=False)[3]
        assert internal["game_qubits"] == 156 and internal["qubits"] == 127

    def test_scorecard_csv(self):
        from ppc_sdk.outputs import scorecard_rows, to_csv
        lines = to_csv(scorecard_rows(self._doc())).splitlines()
        assert lines[3] == "3,electrical,幹線の電圧降下,4,2,-2,Eagle"

    def test_board_prints_published_values_and_memorials(self):
        from ppc_sdk.outputs import pass_board
        html = pass_board(self._doc(status="retired", price_jpy=800))
        assert "量子ビット：127" in html and "156</span>" not in html.split("SEAT D")[1]
        assert "MEMORIAL" in html and "退役：記念パス" in html and "¥800" in html
        assert "記念パス 1" in html and 'height: 1350px' in html

    def test_board_escapes_and_needs_seats(self):
        from ppc_sdk.inputs import validate
        from ppc_sdk.outputs import pass_board
        with pytest.raises(ValueError):
            pass_board(validate({"schema": "ppcinput/1", "source": {"device": "cli"},
                                 "iqpar": {"scorecard": [{"hole": 1, "field": "civil", "task_ja": "<b>", "par": 4, "strokes": 4}]}}))

    def test_field_notes_reach_all_four_drawings(self):
        from ppc_sdk.outputs import fields_with_scorecard
        notes = {f.field_id: f.notes[-1] for f in fields_with_scorecard(self._doc())}
        assert notes["structural"].startswith("IQ Par HOLE 1") and "Birdie −1" in notes["structural"]
        assert notes["mechanical"].endswith("Bogey +1")
        assert not notes["campus"].startswith("IQ Par")

    def test_cli(self, tmp_path, capsys):
        out = tmp_path / "board.dc.html"
        assert cli_main(["output", "--format", "board", "--out", str(out)]) == 0
        assert "PASS LIST" in out.read_text(encoding="utf-8")
        assert cli_main(["output", "--format", "qpu-csv"]) == 0
        assert "game_qubits" not in capsys.readouterr().out
        assert cli_main(["output", "--format", "board", "--internal"]) == 2


class TestLiveCheck:
    """Reconcile Pop Pass seats with a qpusnapshot/1 backend list."""

    SNAP = {"format": "qpusnapshot/1", "taken_at": "2026-12-04T00:00:00+00:00", "qpu_backends": [
        {"name": "ibm_marrakesh", "qubits": 156, "operational": True, "queue": 4},
        {"name": "ibm_brisbane", "qubits": 127, "operational": False, "queue": 0},
        {"name": "ibm_sherbrooke", "qubits": 133, "operational": True, "queue": 1},
        {"name": "ibm_newcomer", "qubits": 156, "operational": True, "queue": 0}]}

    @staticmethod
    def _raw():
        from ppc_sdk.inputs import DATA
        return json.loads((DATA / "inputs" / "sample_input.json").read_text(encoding="utf-8"))

    def test_findings_and_statuses(self):
        from ppc_sdk.inputs import validate
        from ppc_sdk.livecheck import reconcile
        r = reconcile(self._raw(), self.SNAP)
        by = {x["backend"]: x for x in r["seats"]}
        assert (by["ibm_marrakesh"]["finding"], by["ibm_marrakesh"]["after"]) == ("operational", "active")
        assert (by["ibm_brisbane"]["finding"], by["ibm_brisbane"]["after"]) == ("maintenance", "verify")
        assert (by["ibm_kyoto"]["finding"], by["ibm_kyoto"]["after"]) == ("not_listed", "verify")
        assert by["ibm_sherbrooke"].get("registry_mismatch") and "registry_mismatch" not in by["ibm_marrakesh"]
        assert r["round_02_candidates"] == ["ibm_newcomer"] and r["unregistered"] == ["ibm_newcomer"]
        seats = {s["backend"]: s for s in validate(r["updated"])["qpu_pass"]["seats"]}
        assert seats["ibm_kyoto"]["game_qubits"] == 156  # the game value survives the check

    def test_retire_missing_makes_memorial_passes(self):
        from ppc_sdk.inputs import validate
        from ppc_sdk.livecheck import reconcile
        r = reconcile(self._raw(), self.SNAP, retire_missing=True)
        seats = {s["backend"]: s for s in validate(r["updated"])["qpu_pass"]["seats"]}
        assert seats["ibm_kyoto"]["pass_kind"] == "memorial"

    def test_input_is_not_mutated(self):
        from ppc_sdk.livecheck import reconcile
        raw = self._raw()
        reconcile(raw, self.SNAP)
        assert all(s["status"] == "verify" for s in raw["qpu_pass"]["seats"])

    def test_snapshot_refuses_instance_or_wrong_format(self):
        from ppc_sdk.livecheck import SnapshotError, check_snapshot
        with pytest.raises(SnapshotError, match="instance"):
            check_snapshot({**self.SNAP, "instance": "crn:v1:example"})
        with pytest.raises(SnapshotError):
            check_snapshot({"qpu_backends": []})

    def test_cure_snapshot_drops_instance_and_token(self):
        from cure_oracle.ibm_setup import snapshot
        info = {"channel": "ibm_quantum_platform", "instance": "crn:v1:example", "qpu_backends": [
            {"name": "ibm_kyoto", "qubits": 127, "queue": None, "operational": True},
            {"name": "ibm_odd", "qubits": "?", "queue": 2}]}
        snap = snapshot(info, "2026-12-04T00:00:00+00:00")
        assert "crn" not in json.dumps(snap)
        assert snap["qpu_backends"][1]["qubits"] is None
        from ppc_sdk.livecheck import check_snapshot
        check_snapshot(snap)

    def test_cli_apply_then_board(self, tmp_path, capsys):
        snap, out = tmp_path / "snap.json", tmp_path / "applied.json"
        snap.write_text(json.dumps(self.SNAP), encoding="utf-8")
        assert cli_main(["qpu-check", str(snap), "--apply", str(out), "--retire-missing"]) == 0
        text = capsys.readouterr().out
        assert "不一致" in text and "ibm_newcomer" in text
        assert cli_main(["output", str(out), "--format", "board"]) == 0
        assert "MEMORIAL" in capsys.readouterr().out
        bad = tmp_path / "bad.json"
        bad.write_text(json.dumps({**self.SNAP, "token": "x"}), encoding="utf-8")
        assert cli_main(["qpu-check", str(bad)]) == 1
