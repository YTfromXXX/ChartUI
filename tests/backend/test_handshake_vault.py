import copy
import json
import pathlib
import re
import pytest

from python_vm_api import cure_bridge as cb, nonce_store as ns

ROOT = pathlib.Path(__file__).resolve().parents[2]
CONTRACT = json.loads((ROOT / "schema/JSON/handshake_mail_vault.json").read_text(encoding="utf-8"))
NOW = 1798261200.0                                         # 2026-12-26T05:00:00Z
KEY_SHAPED = "sk-" + "a" * 30


def payload(nonce="nonce-AAAAAAAAAAAAAAAA", **kw):
    p = cb.build_handshake(b"the sender's mail body", "cert_20261226_001", nonce, now=NOW)
    for k, v in kw.items():
        p[k] = v
    return p


@pytest.fixture
def store(tmp_path):
    return ns.SqliteNonceStore(tmp_path / "n.sqlite3", ttl_seconds=400)


def check(p, store, now=NOW):
    return cb.validate_handshake_vault(p, store, now=now)


def test_a_valid_handshake_is_accepted_and_stays_provisional(store):
    r = check(payload(), store)
    assert r == {"accepted": True, "decision": "ACCEPT", "route": "provisional", "reasons": [], "loopGuardTriggered": False, "isProvisional": True}
    assert payload()["timestamp_utc"] == "2026-12-26T05:00:00Z"


# ---- replay -----------------------------------------------------------------------------------------------------------
def test_the_same_nonce_is_refused_the_second_time_even_after_a_restart(tmp_path):
    p = tmp_path / "n.sqlite3"
    assert check(payload(), ns.SqliteNonceStore(p, 400))["accepted"] is True
    r = check(payload(), ns.SqliteNonceStore(p, 400))                                # a new store object on the same file = a restart
    assert r["accepted"] is False and r["reasons"] == ["nonce_replay"] and r["isProvisional"] is True


def test_a_rejected_request_does_not_burn_its_nonce(store):
    bad = payload()
    bad["guardrails"]["allow_raw_secrets"] = True
    assert check(bad, store)["accepted"] is False
    assert check(payload(), store)["accepted"] is True                              # the honest request with the same nonce still works once


def test_a_receipt_style_replay_after_ttl_is_a_new_request_but_the_time_window_still_applies(store):
    assert check(payload(), store)["accepted"] is True
    assert check(payload(), store, now=NOW + 301)["reasons"] == ["timestamp_outside_window"]          # too old, whatever the store says
    assert check(payload(), store, now=NOW - 31)["reasons"] == ["timestamp_outside_window"]           # too far in the future


def test_store_ttl_must_outlive_the_time_window(tmp_path):
    with pytest.raises(ValueError, match="TTL"):
        check(payload(), ns.SqliteNonceStore(tmp_path / "short.sqlite3", ttl_seconds=300))
    assert check(payload(), ns.InMemoryNonceStore(330))["accepted"] is True


# ---- raw secrets and e-mail addresses --------------------------------------------------------------------------------------
SECRET_CASES = [
    ("routing_meta", "pairing_driver", KEY_SHAPED),
    ("routing_meta", "pairing_driver", "AIza" + "B" * 30),
    ("routing_meta", "pairing_driver", "env:GEMINI_FLASH_API_KEY=" + KEY_SHAPED),
    ("routing_meta", "pairing_driver", "me@example.com"),
    ("routing_meta", "pairing_driver", "env:lowercase_name"),
    ("routing_meta", "botanical_set", "x@y.z"),
    ("routing_meta", "code_namespace", "owner@gmail.com"),
    ("mail_digest", "raw_message_hash", "owner@gmail.com"),
    ("mail_digest", "raw_message_hash", "A" * 64),
    ("mail_digest", "raw_message_hash", "a" * 63),
    ("mail_digest", "raw_message_hash", "<hex-sha256-of-the-message-the-sender-holds>"),
]


@pytest.mark.parametrize("section,field,value", SECRET_CASES)
def test_secrets_and_mail_addresses_are_refused_and_never_echoed(store, section, field, value):
    p = payload()
    p[section][field] = value
    r = check(p, store)
    assert r["accepted"] is False and r["reasons"] and r["isProvisional"] is True
    assert value not in json.dumps(r) and "@" not in json.dumps(r)
    assert check(payload(), store)["accepted"] is True                             # nonce intact


def test_a_secret_or_address_hidden_in_any_other_field_is_refused(store):
    for place in ("cert_id", "timestamp_utc", "direction"):
        p = payload()
        p[place] = "x@example.com"
        assert "raw_secret_or_email_in_payload" in check(p, store)["reasons"]
    p = payload()
    p["rack_binding"]["allowed_color_letters"] = ["S", "R", "B", "P", KEY_SHAPED]
    assert "raw_secret_or_email_in_payload" in check(p, store)["reasons"]
    p = payload()
    p["extra"] = "a@b.c"
    assert check(p, store)["accepted"] is False                                    # unknown keys are refused anyway


@pytest.mark.parametrize("nonce", [KEY_SHAPED, "AIza" + "B" * 30, "hf_" + "c" * 30, "ghp_" + "d" * 30])
def test_a_key_shaped_nonce_is_refused(store, nonce):
    r = check(payload(nonce=nonce), store)
    assert r["accepted"] is False and "raw_secret_or_email_in_payload" in r["reasons"] and nonce not in json.dumps(r)


def test_guardrail_flags_are_enforced(store):
    for key, bad in (("allow_raw_secrets", True), ("allow_raw_secrets", "false"), ("allow_raw_secrets", 0), ("loop_guard", False), ("is_provisional", False), ("is_provisional", "true")):
        p = payload()
        p["guardrails"][key] = bad
        assert check(p, store)["accepted"] is False, (key, bad)


# ---- popkivy range -> loop guard -> offline route -----------------------------------------------------------------------
@pytest.mark.parametrize("rng", [[0.5, 1.0], [0.9, 1.5], [0.89, 1.07], [0.9, 1.0701], [1.07, 0.9], [0.9], [0.9, 1.0, 1.07], "0.9-1.07", [None, 1.0], [True, 1.0], [float("nan"), 1.0], [0.9, float("inf")]])
def test_out_of_range_popkivy_trips_the_loop_guard_and_routes_to_luna6(store, rng):
    p = payload()
    p["guardrails"]["popkivy_mod_range"] = rng
    r = check(p, store)
    assert r["accepted"] is False and r["loopGuardTriggered"] is True and r["route"] == "luna-6" and r["decision"] == "REJECT" and "popkivy_out_of_range" in r["reasons"]


@pytest.mark.parametrize("mod,ok", [(0.9, True), (1.0, True), (1.07, True), (0.8999, False), (1.0701, False), (2, False), (-1, False), ("1.0", False), (True, False)])
def test_the_optional_popkivy_value_must_also_lie_in_bounds(store, mod, ok):
    p = payload()
    p["guardrails"]["popkivy_mod"] = mod
    r = check(p, store)
    assert r["accepted"] is ok and (ok or (r["loopGuardTriggered"] is True and r["route"] == "luna-6"))


def test_a_narrower_range_inside_the_bounds_is_fine(store):
    p = payload()
    p["guardrails"]["popkivy_mod_range"] = [0.95, 1.0]
    assert check(p, store)["accepted"] is True


# ---- rack binding vs the GraphQL schema ------------------------------------------------------------------------------------
def test_allowed_color_letters_come_from_the_graphql_schema():
    sdl = (ROOT / "schema/apollo_book_rack.graphql").read_text(encoding="utf-8")
    assert re.search(r"color: String!\s*# S \| R \| B \| P", sdl)
    assert set(cb.schema_color_letters()) == set("SRBP") == set(cb.LETTERS)
    from mobile.nav_core import nav_core as nc
    assert set(nc.COLORS) == set(cb.schema_color_letters())


@pytest.mark.parametrize("letters", [["S", "R", "B"], ["S", "R", "B", "P", "X"], ["S", "S", "R", "B", "P"], ["s", "r", "b", "p"], "SRBP", [], [1, 2, 3, 4]])
def test_color_letters_must_equal_the_schema(store, letters):
    p = payload()
    p["rack_binding"]["allowed_color_letters"] = letters
    assert "color_letters_differ_from_FikuNodeCoord_color" in check(p, store)["reasons"]
    p["rack_binding"]["allowed_color_letters"] = ["P", "B", "R", "S"]
    assert check(p, store)["accepted"] is True                                      # order does not matter


@pytest.mark.parametrize("edit", [
    lambda p: p.update(schema="cure-handshake/v2"), lambda p: p.update(direction="vm_vault_to_oracle"), lambda p: p.update(cert_id="cert_1"),
    lambda p: p.update(nonce="short"), lambda p: p.update(nonce="<base64url-random-nonce-verified-by-NonceStore>"), lambda p: p.update(nonce="has space has space"),
    lambda p: p.update(timestamp_utc="2026-12-26 05:00:00"), lambda p: p.update(timestamp_utc=5),
    lambda p: p["routing_meta"].update(area="other"), lambda p: p["routing_meta"].update(botanical_set="Has Space"),
    lambda p: p["rack_binding"].update(subgraph="other"), lambda p: p["rack_binding"].update(default_channel_id=0), lambda p: p["rack_binding"].update(default_channel_id=20),
    lambda p: p["rack_binding"].update(default_channel_id=True), lambda p: p["rack_binding"].update(fallback_mode="provider"),
    lambda p: p["mail_digest"].update(algo="md5"), lambda p: p["mail_digest"].update(route_type="other"),
    lambda p: p.pop("guardrails"), lambda p: p["guardrails"].pop("loop_guard"), lambda p: p.update(routing_meta=[]),
])
def test_other_contract_violations_are_refused(store, edit):
    p = payload()
    edit(p)
    r = check(p, store)
    assert r["accepted"] is False and r["isProvisional"] is True and all(re.match(r"^[a-z0-9_A-Z]+$", c) for c in r["reasons"])


@pytest.mark.parametrize("junk", [None, 5, "x", [], [1], {}, {"schema": "cure-handshake/v1"}])
def test_garbage_input_is_refused_without_raising(store, junk):
    assert check(junk, store)["accepted"] is False


def test_random_mutations_never_raise_and_never_accept_an_unsafe_payload(store):
    import random
    rnd = random.Random(7)
    pool = [None, True, False, 0, -1, 1.5, "", "x@y.z", KEY_SHAPED, [], {}, [1, 2], "S", "a" * 70, float("nan")]

    def paths(o, pre=()):
        if isinstance(o, dict):
            for k, v in o.items():
                yield pre + (k,)
                yield from paths(v, pre + (k,))
    for i in range(400):
        p = payload(nonce="fuzz-nonce-%08d" % i)
        ps = list(paths(p))
        path = rnd.choice(ps)
        o = p
        for k in path[:-1]:
            o = o[k]
        o[path[-1]] = rnd.choice(pool)
        r = check(p, store)
        if r["accepted"]:
            assert p["guardrails"]["allow_raw_secrets"] is False and "@" not in json.dumps(p) and KEY_SHAPED not in json.dumps(p)


# ---- the contract file ----------------------------------------------------------------------------------------------------
def test_contract_template_and_rules_match_the_code(store):
    t = CONTRACT["template"]
    assert CONTRACT["schema"] == t["schema"] == "cure-handshake/v1"
    assert check(t, store)["accepted"] is False                                     # the placeholders are rejected on purpose
    filled = copy.deepcopy(t)
    filled["nonce"] = "filled-nonce-0123456789"
    filled["mail_digest"]["raw_message_hash"] = "0" * 64
    assert check(filled, store, now=NOW)["accepted"] is True                       # filled in, the template is valid
    r = CONTRACT["rules"]
    assert (r["max_age_seconds"], r["max_future_seconds"]) == (cb.MAX_AGE_S, cb.MAX_FUTURE_S) == (300, 30)
    assert r["popkivy_mod_bounds"] == [cb.POPKIVY_LO, cb.POPKIVY_HI] == [0.9, 1.07]
    assert r["nonce_ttl_must_be_at_least_seconds"] >= cb.MAX_AGE_S + cb.MAX_FUTURE_S
    assert t["rack_binding"]["allowed_color_letters"] == list(cb.schema_color_letters())
    assert r["required_guardrails"] == {"allow_raw_secrets": False, "loop_guard": True, "is_provisional": True}


def test_the_validator_never_reads_the_environment_or_the_network():
    import ast
    src = (ROOT / "python_vm_api/cure_bridge.py").read_text(encoding="utf-8")
    fn = src[src.index("def validate_handshake_vault"):src.index("def build_handshake")]
    assert "os.environ" not in fn and "getenv" not in fn and "open(" not in fn
    mods = {n.names[0].name.split(".")[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import)} | {n.module.split(".")[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
    assert mods <= {"datetime", "hashlib", "hmac", "json", "math", "os", "pathlib", "re", "python_vm_api"}, mods
