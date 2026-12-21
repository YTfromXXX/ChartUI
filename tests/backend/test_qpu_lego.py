"""QPU layouts as LEGO cells: v1 (136), v2 (256), flowering (+6), sonnet exercise (420). Offline; needs numpy."""
import math

import pytest

np = pytest.importorskip("numpy")

from cure_oracle.qpu_lego import flowering_engine_from_qpu as fl
from cure_oracle.qpu_lego import qpu, sim
from cure_oracle.qpu_lego import sonnet_exercise_engine_from_qpu as sx


def test_simulator_is_exact_on_known_states():
    one = qpu.run_cell(1, 1.0, 50, np.random.default_rng(0)); assert one.all()                      # a one-qubit cell with mente 1 is always 1
    assert not qpu.run_cell(1, 0.0, 50, np.random.default_rng(0)).any()
    s = sim.State(2); s.h(0); s.cx(0, 1)                         # Bell state
    p = s.probs(); assert np.allclose(p, [0.5, 0, 0, 0.5])
    g = sim.State(3); g.h(0); g.cx(0, 1); g.cx(1, 2)             # GHZ
    assert np.allclose(g.probs()[[0, 7]], 0.5) and np.isclose(g.probs().sum(), 1)
    r = sim.State(1); r.ry(0, math.pi / 2); assert np.allclose(r.probs(), [0.5, 0.5])
    z = sim.State(2); z.h(0); z.h(1); z.cz(0, 1); z.h(1); assert np.allclose(z.probs(), [0.5, 0, 0, 0.5])   # H.CZ.H on the target = CX
    bits = g.sample(200, np.random.default_rng(1)); assert set(map(tuple, bits)) <= {(0, 0, 0), (1, 1, 1)}
    with pytest.raises(ValueError):
        sim.State(17)


def test_layouts_and_notation():
    assert (qpu.V1.qubits, qpu.V1.cells) == (136, 17) and (qpu.V2.qubits, qpu.V2.cells) == (256, 32)
    assert qpu.notation(qpu.V1) == "GHOST 17 // SHELL 136 :: TOTAL 136 || CELL 8x17"
    assert qpu.parse_notation(qpu.notation(qpu.V2)) == qpu.V2.cell_sizes
    f1 = fl.flower(qpu.V1)
    assert f1.qubits == 142 and qpu.parse_notation(qpu.notation(f1)) == f1.cell_sizes and qpu.notation(f1).endswith("8x17,1x6")
    assert sx.SPEC.qubits == 420 and sx.SPEC.cells == 28 and sx.SPEC.qubits == sx.LINES * sx.SYLLABLES * sx.BITS
    for bad in ("GHOST 16 // SHELL 136 :: TOTAL 136 || CELL 8x17", "GHOST 17 // SHELL 135 :: TOTAL 136 || CELL 8x17", "nonsense",
                "GHOST 1 // SHELL 17 :: TOTAL 17 || CELL 17x1"):
        with pytest.raises(ValueError):
            qpu.parse_notation(bad)
    with pytest.raises(ValueError):
        qpu.uniform("x", 1, 100, 8)
    ids = {qpu.layout_id(s) for s in (qpu.V1, qpu.V2, f1, sx.SPEC)}
    assert len(ids) == 4 and qpu.layout_id(qpu.V1) == qpu.layout_id(qpu.uniform("qpu-v1", 1, 136, 8))


def test_addresses_hologram_and_ledger():
    for spec in (qpu.V1, qpu.V2, sx.SPEC):
        pts = [qpu.hologram(spec, q) for q in range(spec.qubits)]
        assert len(set(pts)) == spec.qubits and pts == [qpu.hologram(spec, q) for q in range(spec.qubits)]        # every qubit has its own, repeatable place
        assert all(qpu.locate(spec, q)[0] < spec.cells for q in range(spec.qubits))
    assert qpu.locate(qpu.V1, 0) == (0, 0) and qpu.locate(qpu.V1, 135) == (16, 7)
    with pytest.raises(IndexError):
        qpu.locate(qpu.V1, 136)
    L = qpu.ledger(qpu.V1)
    assert L["qubits"] == 136 and L["bricks_free"] == 136 * 1024 and L["bricks_optional"] == 136 * 2024 and L["mente_coefficients"] == 17
    assert L["can_simulate_whole"] is False and L["largest_cell_state_bytes"] == 16 * 2 ** 8 and L["shots_total"] == 17 * 4096
    assert qpu.ledger(sx.SPEC)["bricks_free"] == 430_080 and len(qpu.mente_slots(qpu.V2)) == 32


def test_job_packing_fits_a_156_qubit_device():
    for spec, jobs in ((qpu.V1, 1), (qpu.V2, 2), (sx.SPEC, 3), (fl.flower(qpu.V2), 2)):
        plan = qpu.plan_jobs(spec, 156)
        assert len(plan) == jobs and all(j["qubits"] <= 156 for j in plan)
        assert sorted(c for j in plan for c in j["cells"]) == list(range(spec.cells))                              # every cell exactly once
    assert qpu.plan_jobs(qpu.V1, 8)[0]["qubits"] == 8 and len(qpu.plan_jobs(qpu.V1, 8)) == 17
    with pytest.raises(ValueError):
        qpu.plan_jobs(qpu.V1, 7)


def test_sampling_is_repeatable_and_cells_are_independent():
    a = qpu.sample(qpu.V1, shots=2000, seed=7)
    assert a.shape == (2000, 136) and (a == qpu.sample(qpu.V1, shots=2000, seed=7)).all() and not (a == qpu.sample(qpu.V1, shots=2000, seed=8)).all()
    r = qpu.analyze(a, qpu.V1)
    assert r["cells_independent"] and r["mean_abs_corr_inside_cells"] > 5 * r["noise_level"]                       # ring graph state: neighbours are correlated, cells are not
    # a faked run that copies one cell into another must be caught
    bad = a.copy(); bad[:, 8:16] = bad[:, 0:8]
    assert qpu.analyze(bad, qpu.V1)["cells_independent"] is False
    # MENTE tilts the bits: P(1) = 0.25 + 0.5 * mente in an 8-qubit cell
    lo, mid, hi = (qpu.sample(qpu.V1, [m] * 17, 3000, 1).mean() for m in (0.0, 0.5, 1.0))
    assert abs(lo - 0.25) < 0.02 and abs(mid - 0.5) < 0.02 and abs(hi - 0.75) < 0.02
    assert abs(r["mean_abs_corr_inside_cells"] - 0.25) < 0.03
    with pytest.raises(ValueError):
        qpu.sample(qpu.V1, [0.5] * 3)
    with pytest.raises(ValueError):
        qpu.run_cell(8, 1.5, 10, np.random.default_rng(0))


def test_flowering_petals_follow_chamber_readings():
    f = fl.flower(qpu.V1); mid = {p: 0.0 for p in fl.PETALS}
    assert fl.petal_mente({p: -1.0 for p in fl.PETALS}) == [0.0] * 6 and fl.petal_mente({p: 5 for p in fl.PETALS}) == [1.0] * 6 and fl.petal_mente(mid) == [0.5] * 6
    bits = fl.sample(f, [0.0] * 17, dict(mid, ma_cross=1.0, obv_side=-1.0), shots=4000, seed=3)
    assert bits.shape == (4000, 142) and bits[:, 136].mean() > 0.9 and bits[:, 141].mean() < 0.01 and abs(bits[:, 138].mean() - 0.5) < 0.05
    assert len({fl.petal_hologram(f, k) for k in range(6)}) == 6
    with pytest.raises(ValueError):
        fl.petal_mente({"ma_cross": 0.0})


def test_sonnet_exercise_sheet():
    a, b = sx.sheet(seed=4), sx.sheet(seed=4)
    assert a == b and a != sx.sheet(seed=5) and len(a["lines"]) == 14
    for line in a["lines"]:
        assert len(line["stress"]) == 10 and set(line["stress"]) <= {"x", "/"} and len(line["steps"]) == 10 and set(line["steps"]) <= {0, 1, 2, 3}
        want = sum(("/" if i % 2 else "x") != c for i, c in enumerate(line["stress"]))
        assert line["iambic_distance"] == want
    mean = np.mean([sx.sheet(seed=s)["mean_iambic_distance"] for s in range(30)])
    assert 3.5 < mean < 6.5                                         # random stress is about 5 away from iambic


def _slots():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("slots_t", Path(__file__).parents[2] / "kaggle/lego_circuit/slots.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def test_one_mente_coefficient_per_cell():
    for spec, n in ((qpu.V1, 17), (qpu.V2, 32), (fl.flower(qpu.V1), 23), (fl.flower(qpu.V2), 38), (sx.SPEC, 28)):
        assert len(qpu.mente_slots(spec)) == n == spec.cells == qpu.ledger(spec)["mente_coefficients"]
        assert len(set(qpu.mente_slots(spec))) == n                                      # every cell has its own slot name
        assert len(qpu.validate_mente(spec, [0.5] * n)) == n
        for bad in ([0.5] * (n - 1), [0.5] * (n + 1), [0.5] * (n - 1) + [1.5], [0.5] * (n - 1) + [float("nan")], [0.5] * (n - 1) + [True], [0.5] * (n - 1) + ["x"]):
            with pytest.raises(ValueError):
                qpu.validate_mente(spec, bad)
    with pytest.raises(ValueError):
        qpu.sample(qpu.V1, [0.5] * 136)                                                  # per-qubit lists are refused: the unit is the cell
    with pytest.raises(ValueError):
        qpu.sample(qpu.V1, [0.5] * 16 + [float("nan")])


def test_mente_vector_fingerprint_and_rolling_code():
    sl = _slots(); v = [i / 16 for i in range(17)]
    c = qpu.mente_commit(qpu.V1, v)
    assert c.startswith("mv1:") and len(c) == 20 and c == qpu.mente_commit(qpu.V1, list(v))
    for i in range(17):                                                                   # changing any single cell changes the fingerprint
        w = list(v); w[i] = min(1.0, w[i] + 0.01) if w[i] < 0.99 else w[i] - 0.01
        assert qpu.mente_commit(qpu.V1, w) != c
    assert qpu.mente_commit(qpu.V1, v[::-1]) != c                                        # order matters
    assert qpu.mente_commit(qpu.V1, [0.5] * 17) != qpu.mente_commit(fl.flower(qpu.V1), [0.5] * 23)     # layout matters
    assert qpu.mente_commit(qpu.V1, [0.5] * 17) == qpu.mente_commit(qpu.V1, [0.5004] * 17)             # below 3 decimals is not told apart (documented)
    secret = "phrase one two|1800000000|kh1-AAAA-BBBB-CCCC-DDDD"
    code = sl.rolling_code(secret, 7, c)
    assert code == sl.rolling_code(secret, 7, c) and code != sl.rolling_code(secret, 7, qpu.mente_commit(qpu.V1, [0.5] * 17))
    assert code != sl.rolling_code(secret, 7, 0.5) and sl.rolling_code(secret, 7) == sl.rolling_code(secret, 7, None)   # single value and vector stay different
    now = 1_800_000_000
    assert sl.check_code(secret, sl.rolling_code(secret, now // 30, c), now, mente=c) is True
    assert sl.check_code(secret, sl.rolling_code(secret, now // 30, c), now, mente=qpu.mente_commit(qpu.V1, [0.5] * 17)) is False
    for bad in ("mv1:xyz", "mv2:" + "0" * 16, "mv1:" + "G" * 16, "mv1:" + "0" * 15):
        with pytest.raises(sl.SlotError):
            sl.rolling_code(secret, 7, bad)


# ---- sonnetexercise/1 signed claim ---------------------------------------------------------------------------------
from cure_oracle.qpu_lego import exercise_claim as xc
from cure_oracle.qpu_lego import layout as lay


def _claim(seed=4, mente=None, iat=1_800_000_000, score_digest=None):
    m = mente if mente is not None else [i / 27 for i in range(28)]
    return xc.make(sx.sheet(seed=seed, mente=[round(x, 3) for x in m]), m, iat, score_digest), m


def test_claim_roundtrip_signature_and_refusals():
    cryptography = pytest.importorskip("cryptography")
    from ppc_sdk import sigma2
    key, other = sigma2.generate(), sigma2.generate()
    c, m = _claim(score_digest="ab" * 32)
    assert c["format"] == "sonnetexercise/1" and len(c["mente"]) == 28 and all(isinstance(p, int) for p in c["mente"])
    assert c["mente_commit"] == qpu.mente_commit(sx.SPEC, [p / 1000 for p in c["mente"]])
    signed = xc.sign(c, key)
    assert xc.verify(signed) == key.id and xc.verify(signed, {key.id}) == key.id
    assert xc.sign(c, key) == signed                                              # Ed25519 is deterministic: same claim, same signature
    with pytest.raises(xc.ClaimError):
        xc.verify(signed, {other.id})                                             # signer not registered
    with pytest.raises(xc.ClaimError):
        xc.verify(c)                                                              # unsigned
    import copy
    def tampered(fn):
        t = copy.deepcopy(signed); fn(t); return t
    for label, fn in (("seed", lambda t: t.update(seed=t["seed"] + 1)),
                      ("mente", lambda t: t["mente"].__setitem__(3, (t["mente"][3] + 1) % 1000)),
                      ("stress", lambda t: t["sheet"][0].update(stress="x" * 10)),
                      ("steps", lambda t: t["sheet"][0]["steps"].__setitem__(0, (t["sheet"][0]["steps"][0] + 1) % 4)),
                      ("iat", lambda t: t.update(iat=t["iat"] + 1)),
                      ("extra key", lambda t: t.update(note="hi")),
                      ("score_digest", lambda t: t.update(score_digest=None))):
        with pytest.raises(xc.ClaimError):
            xc.verify(tampered(fn))
    # swapping in another signer's signature over the same claim is just another valid signature, bound to that key
    assert xc.verify(xc.sign(c, other)) == other.id != key.id
    with pytest.raises(xc.ClaimError):
        xc.verify({**signed, "sigma": "s2:bad"})


def test_claim_validation_is_strict_and_recomputed():
    c, _ = _claim()
    import copy
    def bad(fn):
        t = copy.deepcopy(c); fn(t); return t
    cases = {
        "layout": lambda t: t.update(layout="sonnet-exercise:000000000000"),
        "format": lambda t: t.update(format="sonnetexercise/2"),
        "seed neg": lambda t: t.update(seed=-1), "seed big": lambda t: t.update(seed=2**32), "seed bool": lambda t: t.update(seed=True),
        "mente count": lambda t: t.update(mente=t["mente"][:-1]),
        "mente range": lambda t: t["mente"].__setitem__(0, 1001),
        "mente float": lambda t: t["mente"].__setitem__(0, 0.5),
        "commit": lambda t: t.update(mente_commit="mv1:" + "0" * 16),
        "lines": lambda t: t.update(sheet=t["sheet"][:-1]),
        "stress chars": lambda t: t["sheet"][0].update(stress="y" * 10),
        "stress len": lambda t: t["sheet"][0].update(stress="x/"),
        "steps range": lambda t: t["sheet"][0]["steps"].__setitem__(0, 4),
        "iambic": lambda t: t["sheet"][0].update(iambic_distance=t["sheet"][0]["iambic_distance"] + 1),
        "digest": lambda t: t.update(sheet_digest="0" * 64),
        "score digest": lambda t: t.update(score_digest="ABC"),
        "missing key": lambda t: t.pop("iat"),
    }
    for label, fn in cases.items():
        with pytest.raises(xc.ClaimError):
            xc.validate(bad(fn)), label
    assert xc.validate(c) is c
    with pytest.raises(ValueError):
        xc.make(sx.sheet(seed=1), [0.5] * 27, 0)                                  # 27 coefficients: not one per cell
    # the claim module works without numpy; regeneration (which needs it) agrees on this machine
    assert xc.regenerates(c) is True
    c2 = dict(c, seed=c["seed"] + 1)
    assert xc.regenerates(c2) is False                                           # digest no longer matches that seed's sheet


def test_claim_module_needs_no_numpy():
    import subprocess, sys
    code = ("import sys; sys.modules['numpy']=None\n"
            "from cure_oracle.qpu_lego import exercise_claim as x, layout as l\n"
            "assert l.SONNET.qubits == 420 and x.FORMAT == 'sonnetexercise/1'\n"
            "print('ok')")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=str(__import__("pathlib").Path(__file__).parents[2]))
    assert r.returncode == 0 and r.stdout.strip() == "ok", r.stderr


def test_gridnode_commitment_claim():
    pytest.importorskip("cryptography")
    from cure_oracle.qpu_lego import grid_claim as GC
    from ppc_sdk import sigma2
    k, other = sigma2.generate(), sigma2.generate()
    now = 1_800_000_000
    cm, r = GC.commit("FRUITY")
    c = GC.sign(GC.make("SPIRAL_FAIRY", "G_0_4", "S", cm, "ab" * 32, now), k)
    assert GC.verify(c, {k.id}) == k.id and "FRUITY" not in str(c)
    assert GC.open_commit(c, "FRUITY", r) and not GC.open_commit(c, "CITRUS", r) and not GC.open_commit(c, "FLOWERY", b"z" * 16)
    assert GC.verify(GC.sign(GC.make("SPIRAL_FAIRY", "G_0_5", "S", cm, "ab" * 32, now), k), {k.id}) == k.id        # the sixth row (y = 5) is on the grid
    for bad in (dict(c, commit="sha256:" + "0" * 64), dict(c, commit="c1:" + "0" * 63), dict(c, cell="L_0_4"), dict(c, cell="G_8_0"), dict(c, cell="G_0_6"),
                dict(c, color="X"), dict(c, nonce="zz"), dict(c, extra=1)):
        with pytest.raises(GC.ClaimError):
            GC.verify(bad)
    with pytest.raises(GC.ClaimError):
        GC.verify(dict(c, color="R"))                        # tampering after signing
    with pytest.raises(GC.ClaimError):
        GC.verify(c, {other.id})
    with pytest.raises(GC.ClaimError):
        GC.commit("FRUITY", b"short")
    led = GC.Ledger(lambda: now + 10)
    assert led.accept(c, {k.id}) == k.id
    with pytest.raises(GC.ClaimError, match="nonce"):
        led.accept(c, {k.id})
    old = GC.sign(GC.make("FAIRY_LIFE_GAME", "L_1_0", "R", cm, "cd" * 32, now - 5000), k)
    with pytest.raises(GC.ClaimError, match="window"):
        led.accept(old, {k.id})
    # the same construction as the study module: a commitment made there opens here
    import importlib.util, pathlib
    sp = importlib.util.spec_from_file_location("hc", pathlib.Path(__file__).resolve().parents[2] / "kaggle/lego_circuit/hash_conceal.py")
    hc = importlib.util.module_from_spec(sp); sp.loader.exec_module(hc)
    assert "c1:" + hc.commit("CITRUS", b"q" * 16)[0] == GC.commit("CITRUS", b"q" * 16)[0]


def test_silhouette_tracker_points_and_hints():
    from cure_oracle.qpu_lego import silhouette as S
    tr = S.Tracker()
    ids = []
    for t in range(9):
        r = tr.step(S.scene(t), "penguin")
        assert len(r) == 2 and all(abs(len(m) - 168) <= 2 for m in r.values())          # two penguins stay two tracks, also while touching (t=4,5)
        ids.append(sorted(r))
    assert all(i == [0, 1] for i in ids)
    assert tr.step({"t": 9, "labels": {}}, "penguin") == {}                              # nothing detected
    m = S.Mask(S.penguin(20, 24)); p = S.points(m)
    assert len(p["skeleton"]) == 19 and len(p["epidermis"]) == 3 and p == S.points(m)   # 22 points, deterministic
    assert all(0 <= v <= 255 for q in p["skeleton"] + p["epidermis"] for v in q)
    bar = S.Mask({(x, y) for x in range(2, 60) for y in range(10, 14)})
    tri = S.Mask({(x, y) for y in range(4, 36) for x in range(32 - (y - 4), 33 + (y - 4))})
    disc = S.Mask(S._disc(32, 20, 9))
    assert [S.fiku_hint(S.points(z)) for z in (bar, tri, disc, S.Mask(S.ocarina(24, 20)))] == ["LINE", "MOUNTAIN", "CIRCLE", "OTHER"]
    with pytest.raises(S.ClaimError):
        S.points(S.Mask({(0, 0), (0, 1)}))


def test_silhouette_claim_cosign_levels():
    pytest.importorskip("cryptography")
    from cure_oracle.qpu_lego import silhouette as S
    from ppc_sdk import sigma2
    keys = [sigma2.generate() for _ in range(9)]
    trusted = {k.id for k in keys[:8]}                       # keys[8] is not registered
    m = S.Mask(S.penguin(20, 24)); r = b"r" * 16
    c = S.sign(S.make("penguin", r, 3, 1, m, 1_800_000_000), keys[0])
    assert "penguin" not in str(c) and c["mask_digest"] == S.mask_digest(m)
    kid, co = S.verify(c, trusted)
    assert kid == keys[0].id and co == [] and S.effect(1 + len(co))["colors"] == [S.PALETTE[0]]
    for k in keys[1:4]:
        c = S.cosign(c, k)
    assert S.verify(c, trusted)[1] == [k.id for k in keys[1:4]] and S.effect(4)["colors"] == list(S.PALETTE[:4])
    junk = S.cosign(S.cosign(S.cosign(c, keys[0]), keys[1]), keys[8])      # the signer again, a repeat, an unregistered key: none of them count
    assert len(S.verify(junk, trusted)[1]) == 3
    full = S.sign(S.make("penguin", r, 3, 1, m, 1_800_000_000), keys[0])
    for k in keys[1:7]:
        full = S.cosign(full, k)
    assert len(S.verify(full, trusted)[1]) == 6 and S.effect(7) == {"level": 7, "colors": list(S.PALETTE), "blades": 10, "spin_rpm": 42, "puppet": True}
    with pytest.raises(S.ClaimError):
        S.validate(S.cosign(full, keys[7]))                                     # a 7th co-signature is more than the claim allows
    c = full
    # a co-signature made for different content is ignored, tampering breaks the primary
    other = S.sign(S.make("penguin", r, 4, 1, m, 1_800_000_000), keys[2])
    forged = dict(c, cosigs=[other["sigma"]])
    assert S.verify(forged, trusted)[1] == []
    with pytest.raises(S.ClaimError):
        S.verify(dict(c, frame=9), trusted)
    with pytest.raises(S.ClaimError):
        S.verify(S.sign(S.make("penguin", r, 3, 1, m, 1), keys[8]), trusted)
    with pytest.raises(S.ClaimError):
        S.validate(dict(c, fiku="LINE"))
    assert S.effect(0)["colors"] == [] and S.effect(99)["level"] == 7
