import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "game"))
import venetian as v, fight, bench

def test_deal_is_104_cards_and_layout():
    b = v.deal(7)
    allc = b.devils + [c for d in b.down for c in d] + [c for u in b.up for c in u] + b.stock
    assert sorted(allc) == list(range(104))
    assert len(b.devils) == 6 and [len(d) for d in b.down] == list(v.FACE_DOWN) and len(b.stock) == 58

def test_devils_cannot_go_to_tableau():
    b = v.deal(3)
    assert all(m[0] != "tt" or m[1] in range(10) for m in v.legal(b))
    b.devils = [12]                    # a lone Q of spades: not an Ace, so it cannot move at all
    assert ("dev",) not in v.legal(b)

def test_empty_column_takes_only_king_runs():
    b = v.deal(1); b.up[0], b.down[0] = [], []
    b.up[1], b.down[1] = [12], [5]            # a lone Q on column 1 (not a King)
    ks = [m for m in v.legal(b) if m[0] == "tt" and m[3] == 0]
    assert all(v.rank(b.up[m[1]][m[2]]) == 13 for m in ks)

def test_play_is_deterministic_and_accounted():
    a, b = v.play(42), v.play(42)
    assert a == b and a["on_foundation"] >= 0 and 0 <= a["devils_freed"] <= 6

def test_bench_digest_reproducible():
    r1 = bench.run(60, seed=5, max_deals=20); r2 = bench.run(60, seed=5, max_deals=20)
    assert r1["digest"] == r2["digest"] and r1["ledger_ok"] and r1["deals"] == 20

def test_fight_deterministic_and_bounded():
    r1, r2 = fight.bout(9), fight.bout(9)
    assert r1 == r2 and r1["winner"] in ("fairy", "ninja", "draw") and min(r1["hp"]) >= 0

def test_devils_give_ki():
    assert fight.with_devils(fight.Fighter("x"), 6).ki == 3

def test_polarity_flips_heaviest_exposed_card_on_odd_turn():
    b = v.deal(4); b.polarity = True
    top = max(((v.rank(u[-1]), -i, u[-1]) for i, u in enumerate(b.up)))[2]
    m = [m for m in v.legal(b) if m[0] == "deal"][0]
    v.apply(b, m)                                     # move 1 is odd
    assert len(b.inv) == 1 and v.eff_red(b, next(iter(b.inv))) != v.red(next(iter(b.inv)))

def test_polarity_off_by_default_and_story_deterministic():
    assert v.play(11)["inverted_left"] == 0
    a, b = v.play(11, polarity=True), v.play(11, polarity=True)
    assert a == b and "story" in a

def test_symbol_is_abstract_glyph():
    b = v.deal(1); g = v.symbol(b, 6)
    assert g[0] in "▲▼" and g[1:] == "VII"
