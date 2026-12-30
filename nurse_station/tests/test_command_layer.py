import base64
import copy
import importlib.util
import json
import pathlib
import time
import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

NS = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, NS / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cl, pm = load("command_layer"), load("persona_mail")
REG = json.loads((NS / "departments.example.json").read_text())
NOW = 1_800_000_000


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class Human:
    def __init__(self):
        self.k = Ed25519PrivateKey.generate()
        self.pub = b64(self.k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw))

    def sign(self, env):
        return {"pub": self.pub, "sig": b64(self.k.sign(cl.signing_bytes(env)))}


class Store:
    ttl = 400

    def __init__(self):
        self.seen = set()

    def check_and_record(self, n, now=None):
        if n in self.seen:
            return False
        self.seen.add(n)
        return True


def env(level="L2", verb="status", dept="cloud-vultr-server-ops", args=(), nonce="n" * 20, **kw):
    e = {"format": "nurse-command/1", "dept": dept, "verb": verb, "args": list(args), "level": level, "nonce": nonce, "issued_at": NOW, "reason": "disk is filling up"}
    e.update(kw)
    return e


A, B, C = Human(), Human(), Human()
TRUST = {A.pub, B.pub}


def run(e, sigs, store=None, trusted=TRUST, now=NOW):
    return cl.evaluate(e, sigs, trusted, store or Store(), now=now)


def test_l2_needs_one_trusted_signature_and_l3_needs_two_distinct_ones():
    e2 = env("L2")
    r = run(e2, [A.sign(e2)])
    assert r["decision"] == "REVIEW" and r["executed"] is False and r["needs"] == 1 and r["isProvisional"] is True
    e3 = env("L3", "snapshot", args=["web1"], nonce="m" * 20)
    assert run(e3, [A.sign(e3)])["reasons"] == ["not_enough_trusted_signatures"]
    assert run(e3, [A.sign(e3), A.sign(e3)])["reasons"] == ["not_enough_trusted_signatures"]            # the same person twice is one signer
    assert run(e3, [A.sign(e3), B.sign(e3)])["decision"] == "REVIEW"


def test_untrusted_wrong_or_forged_signatures_do_not_count():
    e = env("L2")
    assert run(e, [C.sign(e)])["reasons"] == ["not_enough_trusted_signatures"]                           # a valid key nobody trusts
    other = env("L2", nonce="x" * 20)
    assert run(e, [A.sign(other)])["reasons"] == ["not_enough_trusted_signatures"]                       # a signature over a different envelope
    bad = A.sign(e)
    bad["sig"] = b64(b"\x00" * 64)
    assert run(e, [bad])["decision"] == "REJECT"
    for junk in ([], None, "x", [{}], [{"pub": A.pub}], [{"pub": A.pub, "sig": 5}], [None]):
        assert run(e, junk)["decision"] == "REJECT"


def test_l0_and_l1_are_never_eligible_and_nurses_hold_nothing_above_l1():
    for lv in ("L0", "L1"):
        e = env(lv)
        assert run(e, [A.sign(e), B.sign(e)])["reasons"] == ["level_not_eligible_for_commands"]
    assert run(env("L9"), [])["reasons"][0] == "unknown_level"
    for e in pm.from_registry(REG):
        for n in e["nurses"]:
            assert n["level"] in ("L0", "L1") and n["canExecute"] is False
    for role, level in pm.NURSE_ROLES.items():
        assert level in ("L0", "L1")
    r = copy.deepcopy(REG)
    r["departments"][3]["nurses"][0]["level"] = "L2"
    with pytest.raises(pm.PersonaError, match="human-only"):
        pm.from_registry(r)


@pytest.mark.parametrize("kw", [dict(verb="rm"), dict(verb="shutdown"), dict(verb="reload-schema"), dict(dept="cloud-flare-nurse-station"), dict(dept="nope"), dict(args=["a;b"]), dict(args=["$(id)"]),
                                dict(args=["a", "b", "c", "d"]), dict(args=["x" * 33]), dict(args="web1"), dict(reason="rm -rf /; echo"), dict(reason=""), dict(nonce="short"), dict(issued_at=NOW - 301),
                                dict(issued_at=NOW + 31), dict(issued_at="now"), dict(issued_at=True)])
def test_bad_envelopes_are_refused_even_with_valid_signatures(kw):
    e = env("L2", **kw)
    r = run(e, [A.sign(e), B.sign(e)])
    assert r["decision"] == "REJECT" and r["executed"] is False and r["reasons"]


def test_each_department_has_its_own_verb_list():
    e = env("L2", "reload-schema", dept="cloud-apollo-graph-server")
    assert run(e, [A.sign(e)])["decision"] == "REVIEW"
    e = env("L2", "snapshot", dept="cloud-apollo-graph-server", nonce="q" * 20)
    assert run(e, [A.sign(e)])["decision"] == "REJECT"


def test_malformed_envelopes():
    for e in (None, [], "x", {}, {"format": "nurse-command/1"}, dict(env(), extra=1), dict(env(), format="v2")):
        assert run(e, [])["reasons"] == ["malformed_envelope"]


def test_replay_is_refused_and_a_refused_request_does_not_burn_the_nonce():
    st = Store()
    e = env("L2")
    assert run(e, [C.sign(e)], st)["decision"] == "REJECT" and st.seen == set()                         # refused for signatures: nonce intact
    assert run(e, [A.sign(e)], st)["decision"] == "REVIEW"
    assert run(e, [A.sign(e)], st)["reasons"] == ["nonce_replay"]


def test_store_ttl_must_outlive_the_window():
    class Short(Store):
        ttl = 300
    e = env("L2")
    with pytest.raises(ValueError, match="TTL"):
        cl.evaluate(e, [A.sign(e)], TRUST, Short(), now=NOW)


def test_the_layer_never_executes_and_uses_no_os_or_network_modules():
    import ast
    tree = ast.parse((NS / "command_layer.py").read_text())
    mods = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)} | {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert mods <= {"base64", "json", "re", "time", "cryptography"}, mods
    src = (NS / "command_layer.py").read_text()
    assert '"executed": False' in src and "executed\": True" not in src and "e-mail is only a way to tell a human" in " ".join(src.split()).replace("E-mail", "e-mail")
