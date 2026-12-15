import sys, pathlib, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "game"))
import pytest, sim, ledger
from loop import Game
from territory import Territory, flower, neighbors, W0, K
from bankroll import daily_topup, clock_kelly, max_stake

KEY = b"test-key"

def game(seed=1):
    g = Game(KEY, random.Random(seed)); g.login("a", 0); g.login("b", 0); return g

def test_flower_has_seven_distinct_cells():
    assert len(set(flower((3, -2)))) == 7

def test_window_grows_with_defense_and_decays():
    t = Territory(); t.claim("a", (0, 0), 0)
    assert t.window((0, 0), 0) == W0 + K
    t.reinforce("a", (0, 0), 0, 2.0)
    assert t.window((0, 0), 0) == W0 + 3 * K
    assert t.window((0, 0), 100) == W0          # fully decayed, never negative

def test_capture_needs_adjacency_and_enemy():
    t = Territory(); t.claim("a", (0, 0), 0); t.claim("b", (1, 0), 0); t.claim("b", (5, 5), 0)
    assert t.can_capture("a", (1, 0))
    assert not t.can_capture("a", (5, 5))       # not adjacent
    assert not t.can_capture("a", (0, 0))       # own cell
    assert t.capture("a", (1, 0), 1) and t.get((1, 0)).owner == "a"

def test_cashout_before_burst_pays_multiplier():
    g = game(); g.terr.claim("a", (0, 0), 0)
    rd = g.open("a", (0, 0), 100, now=0, day=0)
    g.cashout(rd, now=rd.window - 1)
    assert rd.state == "CASHOUT"
    assert rd.payout == pytest.approx(100 * sim.mult(rd.window - 1, rd.rate))

def test_cashout_after_buffer_always_bursts():
    g = game(); g.terr.claim("a", (0, 0), 0)
    rd = g.open("a", (0, 0), 100, now=0, day=0)
    g.cashout(rd, now=rd.window + sim.BUFFER_S + 0.1)
    assert rd.state == "BURST" and rd.payout == 0 and g.bank["a"] == 900

def test_stake_cap_enforced():
    g = game(); g.terr.claim("a", (0, 0), 0)
    with pytest.raises(ValueError): g.open("a", (0, 0), 900, now=0, day=0)

def test_commit_reveal_verifies_and_detects_tamper():
    g = game(); g.terr.claim("a", (0, 0), 0)
    rd = g.open("a", (0, 0), 50, now=0, day=0); g.cashout(rd, now=1)
    rev = g.settle(rd)
    assert ledger.verify_reveal(rd.commitment, rev["burst_at"], rev["nonce"])
    assert not ledger.verify_reveal(rd.commitment, rev["burst_at"] + 1, rev["nonce"])

def test_ledger_chain_detects_edit():
    g = game(); g.terr.claim("a", (0, 0), 0)
    for _ in range(3):
        rd = g.open("a", (0, 0), 10, now=0, day=0); g.cashout(rd, now=1); g.settle(rd)
    assert g.ledger.verify()
    g.ledger.records[1]["body"]["payout"] = 9999
    assert not g.ledger.verify()

def test_burst_point_is_uniform_over_buffer():
    g = game(7); g.terr.claim("a", (0, 0), 0)
    W = g.terr.window((0, 0), 0); n = 4000; hits = 0
    for _ in range(n):
        rd = g.open("a", (0, 0), 1, now=0, day=0); g.bank["a"] = 1000
        assert W <= rd.burst_at <= W + sim.BUFFER_S
        hits += rd.burst_at < W + sim.BUFFER_S / 2
    assert abs(hits / n - 0.5) < 0.03

def test_daily_topup_once_per_day_and_never_lowers():
    assert daily_topup(5) == 100 and daily_topup(500) == 500
    g = game(); g.bank["a"] = 0
    assert g.login("a", 0) == 0                  # same day: no second top-up
    assert g.login("a", 1) == 100

def test_flip_probabilities_and_ev_invariant():
    rep = sim.flip_report(); assert rep["ev_reverse"] <= rep["ev_safe"]
    g = game(); g.terr.claim("a", (0, 0), 0); g.terr.claim("b", (1, 0), 0)
    assert not g.flip("a", "-ABCD", (1, 0), 0, rolled=0.5)
    assert g.flip("a", "-ABCD", (1, 0), 0, rolled=0.05)
    assert g.flip("a", "+ABCD", (0, 0), 0, rolled=0.5)

def test_clock_kelly_nonneg_and_zero_when_safe_odds_absent():
    assert clock_kelly(0, 60, 0.06, 30) == 0.0   # m(0)-1 = 0
    assert 0 <= clock_kelly(70, 60, 0.06, 30) < 1

def test_long_run_bankroll_never_negative_and_loop_survives():
    g = game(3); g.terr.claim("a", (0, 0), 0)
    for day in range(200):
        g.login("a", day)
        for _ in range(5):
            stake = max_stake(g.bank["a"], 0.05)
            if stake <= 0: break
            rd = g.open("a", (0, 0), stake, now=0, day=day)
            g.cashout(rd, now=rd.window + 10); g.settle(rd)
            assert g.bank["a"] >= 0
    assert g.ledger.verify()

def test_cards_numerals_and_doors():
    import cards
    assert [cards.roman(n) for n in (0, 4, 9, 14, 19, 21)] == ["N", "IV", "IX", "XIV", "XIX", "XXI"]
    assert cards.cuneiform(0) == "" and cards.cuneiform(21) == cards.TEN * 2 + cards.UNIT
    assert len(cards.MAJOR) == 22 and [c.n for c in cards.MAJOR] == list(range(22))
    d = cards.by_door()
    assert set(d) == set(cards.DOORS) and all(d.values()) and sum(map(len, d.values())) == 22
    assert cards.minor("Pentacles", 7)["roman"] == "VII"
    for f in cards.ANIMATIONS.values():
        assert f[0][0] == 0.0 and f[-1][0] == 1.0
