"""python_vm_api/bcrn_file.py: the in-game card, the SHA-356 container around the SHA-350 fingerprint, the strict schema and the small ledger. Offline; no key, no network."""
import ast
import importlib.util
import json
import pathlib
import re

import pytest

from python_vm_api import bcrn_file as b

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE = ROOT / "python_vm_api" / "bcrn_file.py"
SAMPLE = b"BCRN_File sample (game only)"
# the files that were in the folder before bcrn_file.py was added: none of them is changed or renamed by this work
EXISTING = {"__init__.py", "candy.py", "cure_bridge.py", "db_analytics.py", "fairy_spiral.py", "graphql_runtime.py", "handshake_server.py", "letter_rack.py", "local_graphql_server.py", "nonce_store.py", "sample_queries.graphql", "schema_merge.py", "vm_bridge.py"}


def _nurse_sha_n():
    sp = importlib.util.spec_from_file_location("sha_n_plan", ROOT / "nurse_station" / "deck" / "sha_n_plan.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m.sha_n


def test_sha_n_is_the_same_function_as_the_nurse_station_one_for_many_lengths_and_inputs():
    other = _nurse_sha_n()
    for n in (1, 2, 7, 8, 72, 73, 74, 350, 356, 512):
        for data in (b"", b"a", SAMPLE, bytes(range(256))):
            assert b.sha_n(data, n) == other(data, n) and 0 <= b.sha_n(data, n) < 2 ** n
    for bad in (0, -1, 513):
        with pytest.raises(ValueError):
            b.sha_n(b"x", bad)
    with pytest.raises(ValueError):
        b.sha_n("text", 72)


def test_the_container_holds_the_350_bit_fingerprint_in_89_hex_digits():
    assert (b.DIGEST_BITS, b.TAG_BITS, b.CONTAINER_BITS, b.HEX_DIGITS) == (350, 6, 356, 89) and 356 % 4 == 0 and 350 % 4 != 0
    fp = b.fingerprint_350(SAMPLE)
    v = b.pack_356(fp)
    assert b.unpack_356(v)[0] == fp and b.verify_356(v) and 0 <= v < 2 ** 356 and len(b.to_hex_356(v)) == 89 and b.from_hex_356(b.to_hex_356(v)) == v
    for bad_fp in (-1, 2 ** 350, "x", 1.5):
        with pytest.raises(ValueError):
            b.pack_356(bad_fp)
    for bad_hex in ("", "0" * 88, "0" * 90, "G" * 89, "A" * 89, None, 5):
        with pytest.raises(ValueError):
            b.from_hex_356(bad_hex)


def test_the_tag_catches_every_change_of_the_tag_bits_and_about_63_in_64_changes_elsewhere():
    v = b.pack_356(b.fingerprint_350(SAMPLE))
    assert all(not b.verify_356(v ^ (1 << i)) for i in range(6))                                                    # changing the tag itself is always caught
    caught = sum(1 for i in range(356) if not b.verify_356(v ^ (1 << i)))
    assert caught == 351 and 356 - caught == 5                                                                       # about 1 in 64 slips through: a typo check, not security
    misses = 0
    total = 0
    for k in range(200):
        fp = b.fingerprint_350(b"card %d" % k)
        w = b.pack_356(fp)
        for i in range(6, 40):
            total += 1
            misses += b.verify_356(w ^ (1 << i))
    assert 0 < misses / total < 0.05


def test_the_spec_in_the_nurse_station_agrees_with_this_module():
    d = json.loads((ROOT / "nurse_station" / "play" / "bcrn_game.json").read_text(encoding="utf-8"))
    c = d["fingerprint"]["container"]
    v = b.pack_356(b.fingerprint_350(SAMPLE))
    assert c["container_hex"] == b.to_hex_356(v) and c["tag"] == v & 63 and c["single_bit_flips_caught"] == sum(1 for i in range(356) if not b.verify_356(v ^ (1 << i))) and d["fingerprint"]["digest_hex"] == format(b.fingerprint_350(SAMPLE), "088x")
    assert d["holdings_in_game"] == {o: n for o, n in zip(b.OWNERS, (5, 7, 5, 3))} or set(d["holdings_in_game"]) == set(b.OWNERS)
    assert d["burn"]["burned_points"] == [b.burn_points(s) for s in d["burn"]["spent_points"]]
    assert d["implementation"]["existing_files_changed"] == ["python_vm_api/graphql_runtime.py (wiring only, for P3)"] and d["implementation"]["module"] == "python_vm_api/bcrn_file.py"


def _card(**over):
    c = b.make_file(3, "魔術師の札", "藍", 100, 140, b"payload")
    c.update(over)
    return c


def test_a_made_card_is_valid_matches_its_payload_and_detects_tampering():
    c = _card()
    assert b.validate_file(c) == [] and b.matches_payload(c, b"payload") and not b.matches_payload(c, b"payloaD") and c["label"] == b.LABEL and c["isProvisional"] is True and c["format"] == "bcrn-file/1"
    tampered = dict(c, fingerprint356=b.to_hex_356(b.pack_356(b.fingerprint_350(b"other"))))
    assert b.validate_file(tampered) == [] and not b.matches_payload(tampered, b"payload")                          # a different but well-formed fingerprint is a different card
    flipped = dict(c, fingerprint356=b.to_hex_356(b.from_hex_356(c["fingerprint356"]) ^ 1))
    assert b.validate_file(flipped) == ["fingerprint tag does not match"]


@pytest.mark.parametrize("field,value,needle", [
    ("number", 0, "number"), ("number", 10, "number"), ("number", True, "number"), ("name", "", "name"), ("name", "x" * 31, "name"), ("density", -1, "density"), ("density", 101, "density"), ("density", 50.5, "density"),
    ("owner", "誰か", "owner"), ("points", -1, "points"), ("points", 10 ** 6 + 1, "points"), ("points", True, "points"), ("isProvisional", False, "isProvisional"), ("label", "x", "label"), ("format", "bcrn-file/2", "format"),
    ("fingerprint356", "0" * 89 + "0", "89"), ("fingerprint356", "z" * 89, "89"),
])
def test_a_card_with_a_bad_field_is_refused(field, value, needle):
    problems = b.validate_file(_card(**{field: value}))
    assert problems and any(needle in p for p in problems)
    with pytest.raises(ValueError):
        b.make_file(*(3, "札", "藍", 100, 140, b"p")) if False else b.make_file(**{"number": 3, "name": "札", "owner": "藍", "density": 100, "points": 140, "payload": b"p", **({field: value} if field in ("number", "name", "owner", "density", "points") else {"number": 99})})


@pytest.mark.parametrize("extra", ["price", "price_yen", "usd", "amount", "wallet", "address", "contract", "withdraw", "exchange_rate", "market"])
def test_a_field_that_could_carry_money_or_a_market_is_refused_by_the_strict_schema(extra):
    problems = b.validate_file(dict(_card(), **{extra: 1}))
    assert problems and "unknown field" in problems[0]
    assert b.validate_file({k: v for k, v in _card().items() if k != "owner"})[0].startswith("missing field")
    assert b.validate_file("not a card") == ["not a dict"]


def test_the_burn_is_the_fixed_public_rule_and_the_ledger_keeps_its_invariants():
    assert [b.burn_points(s) for s in (120, 150, 90, 200, 180, 160, 140)] == [1, 1, 0, 2, 1, 1, 1] and b.burn_points(0) == 0 and b.burn_points(99) == 0 and b.burn_points(100) == 1
    for bad in (-1, 1.5, True, "5"):
        with pytest.raises(ValueError):
            b.burn_points(bad)
    L = b.Ledger({"紅": 5, "藍": 7, "灰": 5, "朱": 3})
    assert L.total() == 20
    L.transfer("藍", "紅", 2)
    assert L.holdings == {"紅": 7, "藍": 5, "灰": 5, "朱": 3} and L.total() == 20
    for args in (("藍", "藍", 1), ("藍", "紅", 6), ("藍", "紅", 0), ("誰", "紅", 1), ("藍", "誰", 1), ("藍", "紅", True)):
        with pytest.raises(ValueError):
            L.transfer(*args)
    assert L.holdings == {"紅": 7, "藍": 5, "灰": 5, "朱": 3}
    out = [L.end_of_day(s, d, m) for s, d, m in zip((120, 150, 90, 200, 180, 160, 140), (3, 4, 2, 5, 4, 3, 4), (9, 12, 7, 15, 11, 10, 13))]
    assert [o["burned"] for o in out] == [1, 1, 0, 2, 1, 1, 1] and L.burned_total == 7 and out[-1]["burned_total"] == 7 and all(o["label"] == b.LABEL for o in out)
    assert L.day_meter == [3, 4, 2, 5, 4, 3, 4] and L.section_meter == [9, 12, 7, 15, 11, 10, 13]
    for args in ((10, 5, 3), (10, -1, 3), (10, 1.5, 3)):
        with pytest.raises(ValueError):
            L.end_of_day(*args)
    assert L.burned_total == 7 and L.total() == 20                                                                   # the burn never touches the cards
    with pytest.raises(ValueError):
        b.Ledger({"紅": 1})
    with pytest.raises(ValueError):
        b.Ledger({"紅": 1, "藍": 1, "灰": 1, "朱": -1})


def test_nothing_in_the_ledger_turns_anything_into_money():
    banned = {"withdraw", "cash", "price", "sell", "buy", "pay", "payment", "wallet", "exchange", "convert", "list", "redeem", "mint", "token", "swap"}
    words = lambda name: set(name.lower().strip("_").split("_"))                                                   # whole words only: 'payload' is not 'pay'
    ledger = [n for n in dir(b.Ledger) if not n.startswith("_")]
    assert sorted(ledger) == ["end_of_day", "total", "transfer"]                                                      # the only public methods; the counters are instance attributes
    assert not [n for n in ledger if words(n) & banned]
    assert not [n for n in dir(b) if not n.startswith("_") and words(n) & banned]


def test_the_module_is_offline_keyless_writes_nothing_and_follows_the_folders_naming():
    src = MODULE.read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports = {n.name.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.Import) for n in x.names} | {x.module.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.ImportFrom) and x.module}
    assert imports == {"hashlib", "re"}                                                                              # standard library only; no socket, http, os, pathlib or subprocess
    assert not re.search(r"\bopen\(|\.write|urlopen|requests|environ|getenv|api[_-]?key|secret|token\s*=", src, re.I)
    assert re.fullmatch(r"[a-z][a-z0-9_]*\.py", MODULE.name) and MODULE.parent.name == "python_vm_api"
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            assert "candy" not in node.name.lower()                                                                  # candy.py here is CandyMode, a different thing
            if isinstance(node, ast.FunctionDef):
                assert re.fullmatch(r"_{0,2}[a-z][a-z0-9_]*", node.name)
    consts = [t.id for x in tree.body if isinstance(x, ast.Assign) for t in x.targets if isinstance(t, ast.Name) and not t.id.startswith("_")]
    assert all(re.fullmatch(r"[A-Z][A-Z0-9_]*", c) for c in consts)
    assert b.LABEL in src and "PROVISIONAL" in src and "day_meter" in src and "section_meter" in src


def test_the_folder_has_only_the_two_new_files_added_and_the_earlier_files_are_all_still_there():
    files = {p.name for p in (ROOT / "python_vm_api").iterdir() if p.is_file()}
    assert EXISTING <= files and files - EXISTING == {"bcrn_file.py", "bcrn_rack.py"}                                # bcrn_rack.py is the P3 GraphQL glue (see tests/backend/test_bcrn_rack.py)
    sample = (ROOT / "python_vm_api" / "sample_queries.graphql").read_text(encoding="utf-8")
    assert "bcrn" not in sample.lower()                                                                              # the generated-type checks read this file: it is untouched
