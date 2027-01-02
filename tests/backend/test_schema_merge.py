import json
import pathlib
import pytest

graphql = pytest.importorskip("graphql")
from python_vm_api import graphql_runtime as rt, schema_merge as sm

ROOT = pathlib.Path(__file__).resolve().parents[2]
BASE = rt.BASE_SDL
LETTER = rt.LETTER_SDL
S = rt.make_schema()
BASE_ONLY = graphql.build_schema(BASE)
LETTER_ONLY = graphql.build_schema(LETTER)
BCRN_ONLY = graphql.build_schema(rt.BCRN_SDL)          # P3: the third subgraph (see tests/backend/test_bcrn_rack.py)


def test_merged_schema_has_every_query_of_the_base_and_both_subgraphs_and_nothing_else():
    assert set(S.query_type.fields) == set(BASE_ONLY.query_type.fields) | set(LETTER_ONLY.query_type.fields) | set(BCRN_ONLY.query_type.fields)
    assert {"luna6", "candy", "zapChannel", "channelDock", "matrixProjection", "letterBenchmark", "letterBenchmarkAll"} <= set(S.query_type.fields)
    assert S.subscription_type is not None and "streamFikuBeat" in S.subscription_type.fields


def test_shared_types_are_the_canonical_base_definitions_and_the_letter_names_are_prefixed():
    for name in ("BookCategory", "ChannelDoorState", "SignatureVerification", "FikuNodeCoord", "CandyMode", "Luna6Answer"):
        assert name in S.type_map and name not in LETTER_ONLY.type_map                  # defined once, in the base
        assert graphql.print_type(S.type_map[name]) == graphql.print_type(BASE_ONLY.type_map[name])
    letter_types = [n for n in LETTER_ONLY.type_map if not n.startswith("__") and n not in ("Query", "String", "Int", "Float", "Boolean", "ID")]
    assert letter_types and all(n.startswith("Letter") for n in letter_types)
    assert all(f.startswith("letter") for f in LETTER_ONLY.query_type.fields)
    assert all(n in S.type_map for n in letter_types)


def test_all_sample_operations_still_parse_validate_and_run_on_the_merged_schema():
    doc = graphql.parse(rt.SAMPLE_QUERIES)
    assert graphql.validate(S, doc) == []
    ops = [d.name.value for d in doc.definitions if d.kind == "operation_definition"]
    assert len(ops) == 10
    variables = {"PackageOverview": {}, "TitleCallBeat": {"i": 5}, "SignatureBadges": {}, "RingDemo": {}, "Luna6Ask": {"q": "第7拍 山"}, "ChannelDock": {"offline": False},
                 "ZapChannel": {"id": 2, "offline": False}, "Candy": {"q": "第7拍 山"}}
    ran = 0
    for op in ops:
        if op in ("StreamBeats", "RingOptIn"):
            continue
        r = graphql.execute(S, doc, operation_name=op, variable_values=variables.get(op, {}))
        assert r.errors is None, (op, r.errors)
        ran += 1
    assert ran >= 7


def test_new_letter_queries_and_matrix_projection_run_through_the_merged_schema():
    r = graphql.graphql_sync(S, '{ letterBenchmarkAll(query:"第7拍 山"){ colorLetter isProvisional luna6{mode} } matrixProjection(channelId:2, cell:"L_3_2"){ color isProvisional } }')
    assert r.errors is None, r.errors
    assert [x["colorLetter"] for x in r.data["letterBenchmarkAll"]] == ["S", "R", "B", "P"] and r.data["matrixProjection"]["isProvisional"] is True
    bad = graphql.graphql_sync(S, '{ letterBenchmark(query:"x", colorLetter:"Z"){ colorLetter } }')
    assert bad.errors and "S, R, B, P" in str(bad.errors[0])


def test_redefining_a_base_type_or_query_field_is_refused():
    with pytest.raises(sm.MergeError, match="already defined"):
        sm.merge_sdl(BASE, "enum ChannelDoorState { AVAILABLE }\ntype Query { letterX: Int }", "Letter")
    with pytest.raises(sm.MergeError, match="must start with Letter"):
        sm.merge_sdl(BASE, "type Gadget { a: Int }", "Letter")
    with pytest.raises(sm.MergeError, match="must start with letter"):
        sm.merge_sdl(BASE, "type Query { gadget: Int }", "Letter")
    with pytest.raises(sm.MergeError, match="already exists"):
        sm.merge_sdl(BASE + "\nextend type Query { letterOne: Int }" if False else BASE.replace("type Query {", "type Query {\n  letterBenchmark: Int", 1), LETTER, "Letter")


def test_the_standalone_letter_file_still_builds_by_itself():
    assert set(LETTER_ONLY.query_type.fields) == {"letterBenchmark", "letterBenchmarkAll"}
