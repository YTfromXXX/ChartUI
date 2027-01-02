"""bcrn rack subgraph: the in-game card BCRN_File as read-only GraphQL queries, bound to bcrn_file (standard library and graphql-core only).

Pure functions: nothing is stored, sent, signed or sold; there is no file writing, no network and no key. BCRN_File exists only inside the game and its points are not money.
Follows letter_rack: a stand-alone SDL (schema/bcrn_rack.graphql) that merges into the main schema with the prefix "Bcrn" (types) and "bcrn" (Query fields),
and `bind(query_fields)` attaches the resolvers in graphql_runtime.make_schema(). `make_schema()` here builds the stand-alone schema for tests.
"""
import pathlib

from graphql import GraphQLError, build_schema

from python_vm_api import bcrn_file as bf

ROOT = pathlib.Path(__file__).resolve().parents[1]
SDL = (ROOT / "schema/bcrn_rack.graphql").read_text(encoding="utf-8")
MAX_PAYLOAD = 1000
NOTE = "a typo check, not a security feature: the 6-bit tag misses about 1 in 64 random changes; SHA-350 and SHA-356 are project-only names, not standards"
RULE = "one hundredth of the points spent in a day leaves the game (rounded down); a public fixed in-game rule"


def bcrn_file(number, name, owner, density, points, payload):
    if len(payload) > MAX_PAYLOAD:
        raise GraphQLError("payload is longer than %d characters" % MAX_PAYLOAD)
    try:
        return bf.make_file(number, name, owner, density, points, payload.encode("utf-8"))
    except ValueError as e:                                   # our own validation text: no key or failure detail from elsewhere can be in it
        raise GraphQLError(str(e))


def bcrn_validate(card):
    problems = bf.validate_file(dict(card))
    return {"valid": not problems, "problems": problems, "isProvisional": True, "label": bf.LABEL}


def bcrn_verify_fingerprint(fingerprint356):
    n = len(fingerprint356)
    try:
        value = bf.from_hex_356(fingerprint356)
    except ValueError:
        return {"wellFormed": False, "tagMatches": False, "hexDigits": n, "fingerprint350Hex": None, "isSecurityFeature": False, "note": NOTE}
    return {"wellFormed": True, "tagMatches": bf.verify_356(value), "hexDigits": n, "fingerprint350Hex": format(value >> bf.TAG_BITS, "088x"), "isSecurityFeature": False, "note": NOTE}


def bcrn_burn(spent):
    try:
        burned = bf.burn_points(spent)
    except ValueError as e:
        raise GraphQLError(str(e))
    return {"spent": spent, "burned": burned, "rule": RULE, "operatedToHoldAPrice": False, "label": bf.LABEL}


def bind(q):
    """Attach the resolvers to the Query fields of a schema that contains this subgraph (merged or stand-alone)."""
    q["bcrnFile"].resolve = lambda root, info, number, name, owner, density, points, payload: bcrn_file(number, name, owner, density, points, payload)
    q["bcrnValidate"].resolve = lambda root, info, card: bcrn_validate(card)
    q["bcrnVerifyFingerprint"].resolve = lambda root, info, fingerprint356: bcrn_verify_fingerprint(fingerprint356)
    q["bcrnBurn"].resolve = lambda root, info, spent: bcrn_burn(spent)


def make_schema():
    schema = build_schema(SDL)
    bind(schema.query_type.fields)
    return schema
