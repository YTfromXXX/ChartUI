"""Executable GraphQL schema for the BOOK rack (graphql-core), resolvers bound to vm_bridge.

This runs the schema in-process for tests and sample queries. It is not an Apollo server and opens no port.
"""
import pathlib

from graphql import build_schema

from python_vm_api import vm_bridge as vb

ROOT = pathlib.Path(__file__).resolve().parents[1]
SDL = (ROOT / "schema/apollo_book_rack.graphql").read_text(encoding="utf-8")
SAMPLE_QUERIES = (ROOT / "python_vm_api/sample_queries.graphql").read_text(encoding="utf-8")


def make_schema():
    schema = build_schema(SDL)
    q = schema.query_type.fields
    q["bookRack"].resolve = lambda root, info, category=None, minMass=None: vb.book_rack(category, minMass)
    q["fikuBeat"].resolve = lambda root, info, beatIndex: vb.fiku_beat(beatIndex)
    q["bmiPresentation"].resolve = lambda root, info, input, baseBpm=90: vb.bmi_presentation(input, baseBpm)
    q["overlayRing"].resolve = lambda root, info, input=None: vb.overlay_ring(input)

    async def stream(root, info, beatIndex):
        for frame in vb.stream_fiku_beat(beatIndex):
            yield frame

    sub = schema.subscription_type.fields["streamFikuBeat"]
    sub.subscribe = stream
    sub.resolve = lambda payload, info, **kw: payload
    return schema
