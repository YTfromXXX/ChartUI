"""P3: the in-game card BCRN_File as read-only GraphQL queries (schema/bcrn_rack.graphql + python_vm_api/bcrn_rack.py), merged into the executable schema like the letter rack."""
import ast
import pathlib
import re

import graphql
import pytest

from python_vm_api import bcrn_file as bf, bcrn_rack as br, graphql_runtime as rt, schema_merge as sm

ROOT = pathlib.Path(__file__).resolve().parents[2]
S = rt.make_schema()
ALONE = br.make_schema()
NEW_FIELDS = {"bcrnFile", "bcrnValidate", "bcrnVerifyFingerprint", "bcrnBurn"}
NEW_TYPES = {"BcrnFile", "BcrnFileInput", "BcrnValidation", "BcrnFingerprintCheck", "BcrnBurn"}
Q_FILE = 'query($p:String!){ bcrnFile(number:3, name:"魔術師の札", owner:"藍", density:100, points:140, payload:$p){ format number name density owner points fingerprint356 isProvisional label } }'


def run(schema, query, **variables):
    return graphql.graphql_sync(schema, query, variable_values=variables or None)


def test_the_subgraph_merges_under_the_prefix_rules_and_every_earlier_field_is_still_there():
    assert NEW_FIELDS <= set(S.query_type.fields) and NEW_TYPES <= set(S.type_map)
    assert {"luna6", "candy", "zapChannel", "channelDock", "matrixProjection", "letterBenchmark", "letterBenchmarkAll", "bookRack", "fikuBeat", "bmiPresentation", "overlayRing"} <= set(S.query_type.fields)
    assert set(ALONE.query_type.fields) == NEW_FIELDS and all(t.startswith("Bcrn") for t in NEW_TYPES)
    assert sm.merge_sdl(rt.merge_sdl(rt.BASE_SDL, rt.LETTER_SDL, "Letter"), rt.BCRN_SDL, "Bcrn") == rt.SDL
    with pytest.raises(sm.MergeError):
        sm.merge_sdl(rt.BASE_SDL, rt.BCRN_SDL, "Letter")                                                               # the prefix rule still guards the merge
    with pytest.raises(sm.MergeError):
        sm.merge_sdl(rt.BASE_SDL, "type Gadget { a: Int }\ntype Query { bcrnX: Int }", "Bcrn")


def test_the_base_schema_the_sample_queries_and_the_generated_front_end_types_are_untouched():
    base = (ROOT / "schema/apollo_book_rack.graphql").read_text(encoding="utf-8")
    ops = (ROOT / "python_vm_api/sample_queries.graphql").read_text(encoding="utf-8")
    gen = "".join((ROOT / "frontend_next_spec/src/generated" / n).read_text(encoding="utf-8") for n in ("schema-types.ts", "operations.ts"))
    for text in (base, ops, gen):
        assert "bcrn" not in text.lower()                                                                              # the type generator reads only the base: nothing to regenerate


def test_bcrn_file_returns_the_card_of_the_python_module():
    r = run(S, Q_FILE, p="payload")
    assert r.errors is None
    card = r.data["bcrnFile"]
    assert card == bf.make_file(3, "魔術師の札", "藍", 100, 140, b"payload") and bf.validate_file(card) == [] and card["label"] == bf.LABEL and card["isProvisional"] is True and len(card["fingerprint356"]) == 89
    assert run(ALONE, Q_FILE, p="payload").data == r.data and run(S, Q_FILE, p="payloaD").data["bcrnFile"]["fingerprint356"] != card["fingerprint356"]


@pytest.mark.parametrize("args,needle", [
    ('number:0, name:"札", owner:"藍", density:100, points:1, payload:"x"', "number"), ('number:3, name:"札", owner:"誰か", density:100, points:1, payload:"x"', "owner"),
    ('number:3, name:"札", owner:"藍", density:101, points:1, payload:"x"', "density"), ('number:3, name:"札", owner:"藍", density:100, points:-1, payload:"x"', "points"),
    ('number:3, name:"", owner:"藍", density:100, points:1, payload:"x"', "name"),
])
def test_a_bad_card_is_an_error_with_our_own_text(args, needle):
    r = run(S, "{ bcrnFile(%s){ number } }" % args)
    assert r.data is None and r.errors and needle in r.errors[0].message


def test_a_payload_of_more_than_1000_characters_is_refused():
    ok = run(S, Q_FILE, p="a" * 1000)
    assert ok.errors is None
    r = run(S, Q_FILE, p="a" * 1001)
    assert r.data is None and "longer than 1000" in r.errors[0].message


V_OK = '{ bcrnValidate(card:{format:"bcrn-file/1", number:3, name:"札", density:100, owner:"藍", points:140, fingerprint356:"%s", isProvisional:true, label:"%s"}){ valid problems isProvisional label } }'


def test_validate_reports_problems_and_never_accepts_an_extra_field():
    card = bf.make_file(3, "札", "藍", 100, 140, b"p")
    ok = run(S, V_OK % (card["fingerprint356"], bf.LABEL))
    assert ok.errors is None and ok.data["bcrnValidate"] == {"valid": True, "problems": [], "isProvisional": True, "label": bf.LABEL}
    flipped = bf.to_hex_356(bf.from_hex_356(card["fingerprint356"]) ^ 1)
    bad_tag = run(S, V_OK % (flipped, bf.LABEL))
    assert bad_tag.data["bcrnValidate"] == {"valid": False, "problems": ["fingerprint tag does not match"], "isProvisional": True, "label": bf.LABEL}
    short = run(S, V_OK % ("abc", bf.LABEL))
    assert short.data["bcrnValidate"]["valid"] is False and "89 lower-case" in short.data["bcrnValidate"]["problems"][0]
    for extra in ("price", "priceYen", "usd", "wallet", "address", "contract"):
        q = '{ bcrnValidate(card:{format:"bcrn-file/1", number:3, name:"札", density:100, owner:"藍", points:140, fingerprint356:"%s", isProvisional:true, label:"%s", %s:1}){ valid } }' % (card["fingerprint356"], bf.LABEL, extra)
        r = run(S, q)
        assert r.data is None and r.errors and "BcrnFileInput" in r.errors[0].message                              # GraphQL refuses a field the schema does not have
    missing = run(S, '{ bcrnValidate(card:{format:"bcrn-file/1"}){ valid } }')
    assert missing.data is None and missing.errors


def test_verify_fingerprint_checks_the_tag_and_says_it_is_not_a_security_feature():
    card = bf.make_file(3, "札", "藍", 100, 140, b"p")
    q = 'query($f:String!){ bcrnVerifyFingerprint(fingerprint356:$f){ wellFormed tagMatches hexDigits fingerprint350Hex isSecurityFeature note } }'
    good = run(S, q, f=card["fingerprint356"]).data["bcrnVerifyFingerprint"]
    assert good["wellFormed"] and good["tagMatches"] and good["hexDigits"] == 89 and good["isSecurityFeature"] is False and "typo check" in good["note"]
    assert good["fingerprint350Hex"] == format(bf.fingerprint_350(b"p"), "088x")
    flipped = bf.to_hex_356(bf.from_hex_356(card["fingerprint356"]) ^ 1)
    bad = run(S, q, f=flipped).data["bcrnVerifyFingerprint"]
    assert bad["wellFormed"] and not bad["tagMatches"]
    for junk in ("", "abc", "G" * 89, "A" * 89, "0" * 90):
        r = run(S, q, f=junk).data["bcrnVerifyFingerprint"]
        assert r == {"wellFormed": False, "tagMatches": False, "hexDigits": len(junk), "fingerprint350Hex": None, "isSecurityFeature": False, "note": r["note"]}


def test_burn_is_the_fixed_public_rule_and_not_a_price_tool():
    q = "query($s:Int!){ bcrnBurn(spent:$s){ spent burned rule operatedToHoldAPrice label } }"
    for spent, burned in ((0, 0), (99, 0), (100, 1), (120, 1), (200, 2), (1999, 19)):
        r = run(S, q, s=spent).data["bcrnBurn"]
        assert r["burned"] == burned and r["spent"] == spent and r["operatedToHoldAPrice"] is False and r["label"] == bf.LABEL and "public fixed in-game rule" in r["rule"]
    neg = run(S, q, s=-5)
    assert neg.data is None and "non-negative" in neg.errors[0].message


def test_no_name_in_the_subgraph_could_carry_money_a_wallet_or_a_market():
    doc = graphql.parse(br.SDL)
    names = set()
    for d in doc.definitions:
        names.add(d.name.value)
        for f in getattr(d, "fields", None) or []:
            names.add(f.name.value)
    assert "operatedToHoldAPrice" in names and re.search(r"operatedToHoldAPrice: Boolean!\s+# always false", br.SDL)             # the one field that names a price, and only to declare that none is held
    names.discard("operatedToHoldAPrice")                                                                              # (checked as constant false in test_burn_is_the_fixed_public_rule_and_not_a_price_tool)
    words = set()
    for n in names:
        words |= {w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[0-9]+|[A-Z]+(?![a-z])", n)}
    banned = {"price", "usd", "jpy", "yen", "amount", "wallet", "address", "contract", "token", "coin", "market", "exchange", "withdraw", "cash", "buy", "sell", "payment", "balance", "supply"}
    assert not (words & banned), words & banned


def test_the_resolvers_are_pure_offline_and_keyless():
    src = (ROOT / "python_vm_api/bcrn_rack.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports = {n.name.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.Import) for n in x.names} | {x.module.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.ImportFrom) and x.module}
    assert imports == {"pathlib", "graphql", "python_vm_api"}
    assert not re.search(r"\bopen\(|\.write|urlopen|requests|environ|getenv|api[_-]?key|secret", src, re.I)
    assert re.fullmatch(r"[a-z][a-z0-9_]*\.py", "bcrn_rack.py") and (ROOT / "schema/bcrn_rack.graphql").exists()
