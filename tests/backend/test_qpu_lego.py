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
