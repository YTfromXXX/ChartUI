"""What the two Gemini keys are: candy1 tokens, the Google link, and the design simulation."""

import pytest

pytest.importorskip("cryptography")

from ppc_sdk import candy, keysim as K, sigma2

NOW = 1_800_000_000
KID = "ef64d5f723289d1c"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("CURE_API_TOKENS", raising=False)


@pytest.fixture(scope="module")
def server():
    return sigma2.generate()


def test_token_roundtrip_and_claims(server):
    t = K.mint(server, KID, NOW, quota=25, gh=K.link_hash("subject-1", b"s" * 16))
    assert t.startswith("candy1.") and "." not in t[7:].replace(".", "", 1) or t.count(".") == 2
    c = K.check(t, server.public, NOW + 60, KID)
    assert c["kid"] == KID and c["quota"] == 25 and c["lane"] == "candy-flash" and c["exp"] == NOW + K.DEFAULT_TTL
    assert "subject-1" not in t and "subject-1" not in str(c)                     # the Google subject is never in a token
    assert candy.classify(t) == "token" and candy.hint(t) == f"candy1.…{t[-4:]}" == K.hint(t)
    assert t not in candy.hint(t)
    assert candy.lane({candy.CANDY_ENV: t})["candy_mode"] == "token"
    assert candy.classify("AIza" + "Q" * 35) == "gemini"                            # a Google key is still a Google key


def test_token_refuses_tampering_expiry_and_wrong_owner(server):
    other = sigma2.generate()
    t = K.mint(server, KID, NOW)
    head, body, sig = t.split(".")
    forged = ".".join([head, body[:-2] + ("AA" if body[-2:] != "AA" else "BB"), sig])
    for bad, why in ((forged, "signature"), (t, "expired"), ("candy1.x.y", "well formed"), ("Placeholder", "candy1"),
                     (".".join([head, body, sig[:-2] + "AA"]), "signature")):
        with pytest.raises(K.TokenError):
            K.check(bad, server.public, NOW + (K.DEFAULT_TTL + 5 if why == "expired" else 5))
    with pytest.raises(K.TokenError, match="signature"):
        K.check(t, other.public, NOW + 5)                                           # not Sonnet-Score's key
    with pytest.raises(K.TokenError, match="another key"):
        K.check(t, server.public, NOW + 5, "0" * 16)
    with pytest.raises(K.TokenError, match="not yet valid|expired"):
        K.check(t, server.public, NOW - 5)
    with pytest.raises(K.TokenError):
        K.mint(server, "short", NOW)
    with pytest.raises(K.TokenError):
        K.mint(server, KID, NOW, quota=0)


def test_a_player_key_cannot_mint_for_sonnet_score(server):
    mine = sigma2.generate()                                    # a player's own σ2 key
    t = K.mint(mine, KID, NOW)
    with pytest.raises(K.TokenError):
        K.check(t, server.public, NOW + 5)


def test_google_link_one_person_one_key_per_round():
    salt = b"x" * 16
    a, b = K.link_hash("sub-A", salt), K.link_hash("sub-B", salt)
    assert a != b and len(a) == 32 and a == K.link_hash("sub-A", salt) and a != K.link_hash("sub-A", b"y" * 16)
    with pytest.raises(ValueError):
        K.link_hash("sub-A", b"short")
    L = K.Linker()
    assert L.bind(a, KID, 1) == "linked" and L.bind(a, KID, 1) == "unchanged"
    assert L.bind(a, "1" * 16, 1).startswith("conflict")                            # same person, second key
    assert L.bind(b, KID, 1).startswith("conflict")                                 # same key, second person
    assert L.bind(a, "1" * 16, 2) == "linked"                                       # a new round starts clean


def test_simulation_is_deterministic_and_ranks_the_designs():
    r = K.simulate()
    assert r == K.simulate() and r != K.simulate(seed=1)
    A, B, C = (r["results"][k] for k in "ABC")
    assert A["availability_mean"] < 0.7 < B["availability_mean"] and B["availability_p05"] >= 0.99
    assert A["abuse_calls_mean"] > 20 * B["abuse_calls_mean"] > 0
    assert (A["real_key_reaches_players"], B["real_key_reaches_players"], C["real_key_reaches_players"]) == (True, False, False)
    assert [B["attributable"], B["revocable_per_player"], B["offline_check"]] == [True] * 3
    assert not any((A["attributable"], C["attributable"], A["offline_check"], C["offline_check"]))
    # one shared key can only hold if nobody ever leaks it
    calm = K.simulate(assumptions={"leak_per_player_day": 0.0})["results"]["A"]
    assert calm["availability_mean"] == 1.0 and calm["abuse_calls_mean"] == 0
    assert "実測ではありません" in r["note"]
