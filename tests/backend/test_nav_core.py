import copy
import json
import pytest

from mobile.nav_core import nav_core as nc


def test_driving_locks_long_text_and_wardrobe_but_allows_short_cues():
    s = nc.Safety()
    assert s.present("long_text", "a long page") == "a long page"          # parked: everything is allowed
    s.step({"speed_mmps": 1, "state": "PARKED"})
    assert s.lock == "DO_NOT_DISTURB"
    for kind in ("long_text", "wardrobe", "video", "free_text", "provider_answer", "anything_else"):
        with pytest.raises(nc.Refused):
            s.present(kind, "x")
    assert s.present("voice_cue", "BEAT 1 LINE " + "x" * 80) == ("BEAT 1 LINE " + "x" * 80)[:nc.MAX_CUE_CHARS]
    assert s.present("beat", "BEAT 2") == "BEAT 2"


def test_driving_state_alone_locks_even_at_speed_zero_and_unlock_is_slow():
    s = nc.Safety()
    s.step({"speed_mmps": 0, "state": "DRIVING"})
    assert s.lock == "DO_NOT_DISTURB"                                       # e.g. a stop at a light is still DRIVING
    for _ in range(nc.UNLOCK_FRAMES - 1):
        assert s.step({"speed_mmps": 0, "state": "PARKED"}) == "DO_NOT_DISTURB"
    assert s.step({"speed_mmps": 0, "state": "PARKED"}) == "AVAILABLE"
    assert s.step({"speed_mmps": 5, "state": "PARKED"}) == "DO_NOT_DISTURB"   # locks at once on any movement


def test_cue_sheet_gives_only_short_beat_cues():
    cues = nc.load_cues()
    assert len(cues) >= 7 and all(len(t) <= nc.MAX_CUE_CHARS for _, t in cues) and cues[0][0] == 0 and cues[0][1].startswith("BEAT 1")
    entries = nc.build_entries(nc.simulate(15, 12), cues)
    spoken = [(e["t_ms"], e["cue"]) for e in entries if e["cue"]]
    assert spoken and all(len(c) <= nc.MAX_CUE_CHARS for _, c in spoken)


def test_receipt_roundtrip_20hz_15s(tmp_path):
    frames = nc.simulate(15, 12)
    assert len(frames) == 300
    head = nc.write_receipt(frames, tmp_path / "drive.receipt")
    r = json.loads((tmp_path / "drive.receipt").read_text(encoding="utf-8"))
    assert nc.verify_receipt(r) == (True, "") and r["head"] == head
    assert r["real_gps"] is False and r["real_can_bus"] is False and r["carplay_certified"] is False and r["signature_status"] == "UNSIGNED / SIMULATED"
    assert r["source"] == "simulated_20hz_json" and "DUAL_SIGNED" not in json.dumps(r)
    assert any(e["lock"] == "DO_NOT_DISTURB" for e in r["entries"]) and r["entries"][-1]["lock"] == "AVAILABLE"
    assert nc.make_receipt(frames) == nc.make_receipt(frames)                  # deterministic
    with pytest.raises(ValueError):
        nc.write_receipt(frames, tmp_path / "drive.json")


def test_receipt_refused_while_moving_or_just_stopped():
    with pytest.raises(nc.Refused):
        nc.make_receipt(nc.simulate(10, 10))                                   # still moving at the end
    with pytest.raises(nc.Refused):
        nc.make_receipt(nc.simulate(13, 12.5))                                 # stopped for less than 1 s


@pytest.mark.parametrize("mutate", [
    lambda r: r["entries"][100].update(x_mm=r["entries"][100]["x_mm"] + 1),    # edited coordinate
    lambda r: r["entries"].pop(50),                                            # deleted frame
    lambda r: r["entries"].reverse(),
    lambda r: r.update(head="0" * 64),
    lambda r: r.update(real_gps=True),
    lambda r: r.update(carplay_certified=True),
    lambda r: r.update(signature_status="DUAL_SIGNED"),
    lambda r: r.update(source="gps"),
    lambda r: r["entries"][60].update(lock="AVAILABLE"),                       # a driving frame claiming to be unlocked
    lambda r: r["entries"][10].update(cue="x" * 99),
    lambda r: r.pop("entries"),
])
def test_tampered_receipts_fail(mutate):
    r = copy.deepcopy(nc.make_receipt(nc.simulate(15, 12)))
    mutate(r)
    ok, why = nc.verify_receipt(r)
    assert not ok and why


@pytest.mark.parametrize("bad", [
    lambda f: f.append(dict(f[-1], t_ms=f[-1]["t_ms"] + 50)),                  # 301 frames
    lambda f: f[3].update(t_ms=f[3]["t_ms"] + 1),                              # off the 50 ms grid
    lambda f: f[3].update(x_mm=1.5),                                           # float
    lambda f: f[3].update(speed_mmps=-1),
    lambda f: f[3].update(state="FLYING"),
    lambda f: f[3].update(extra=1),
])
def test_bad_replays_are_rejected(bad):
    f = copy.deepcopy(nc.simulate(15, 12))
    bad(f)
    with pytest.raises(ValueError):
        nc.build_entries(f)


def test_module_is_offline_and_says_what_it_is_not():
    import pathlib
    src = pathlib.Path(nc.__file__).read_text(encoding="utf-8")
    for bad in ("socket", "urllib", "requests", "subprocess", "os.environ", "import os"):
        assert bad not in src, bad
    assert "SIMULATED" in src and "There is no GPS" in src
