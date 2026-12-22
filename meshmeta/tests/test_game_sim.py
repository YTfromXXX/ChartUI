import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "game"))
import sim

def test_optimal_stop_beats_neighbours():
    W, r = 60.0, 0.06
    t = sim.optimal_stop(W, r)
    assert W < t < W + sim.BUFFER_S
    assert sim.ev_clock(t, W, r) > sim.ev_clock(t - 3, W, r)
    assert sim.ev_clock(t, W, r) > sim.ev_clock(t + 3, W, r)

def test_monte_carlo_matches_analytic():
    W, r = 60.0, 0.06; t = W + 15
    assert math.isclose(sim.mc_clock(t, W, r), sim.ev_clock(t, W, r), rel_tol=0.02)

def test_slow_growth_means_no_risk():
    assert sim.optimal_stop(60, 0.02) == 60

def test_burst_is_zero_past_buffer():
    assert sim.ev_clock(60 + sim.BUFFER_S + 1, 60, 0.06) == 0

def test_kelly():
    assert math.isclose(sim.kelly(0.5, 1.0), 0.0)
    assert sim.kelly(0.1, 1.0) == 0.0
    assert math.isclose(sim.kelly(0.6, 1.0), 0.2)

def test_prospect_theory_makes_reverse_attractive():
    rep = sim.flip_report()
    # designed so a risk-neutral player stays safe, but a prospect-theory player is drawn to the flip
    assert rep["ev_reverse"] < rep["ev_safe"]
    assert rep["pt_reverse"] > rep["pt_safe"]

def test_streak_capped_and_monotone():
    assert sim.streak_base(0) == 1.0
    assert sim.streak_base(7) < sim.streak_base(30) <= 3.0
    assert sim.streak_base(10**6) == 3.0

def test_current_reverse_setting_is_in_tuned_set():
    cands = sim.tune_reverse()
    assert any(c["p"] == sim.REVERSE["p"] and c["gain"] == sim.REVERSE["gain"] and c["loss"] == sim.REVERSE["loss"] for c in cands)
    best = cands[0]
    assert 0.6 <= best["rtp"] <= 0.95 and 0.03 <= best["kelly"] <= 0.10
