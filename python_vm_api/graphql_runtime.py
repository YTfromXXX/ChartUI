"""Executable GraphQL schema for the BOOK rack (graphql-core), resolvers bound to vm_bridge.

This runs the schema in-process for tests and sample queries. It is not an Apollo server and opens no port.
"""
import pathlib

from graphql import build_schema

from python_vm_api import bcrn_rack, vm_bridge as vb
from python_vm_api.candy import candy_answer
from python_vm_api.cure_bridge import resolve_matrix_projection

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE_SDL = (ROOT / "schema/apollo_book_rack.graphql").read_text(encoding="utf-8")
LETTER_SDL = (ROOT / "schema/letter_rack.graphql").read_text(encoding="utf-8")
BCRN_SDL = (ROOT / "schema/bcrn_rack.graphql").read_text(encoding="utf-8")
from python_vm_api.schema_merge import merge_sdl  # noqa: E402

SDL = merge_sdl(merge_sdl(BASE_SDL, LETTER_SDL, "Letter"), BCRN_SDL, "Bcrn")        # one executable schema: the base is canonical, the letter rack and the bcrn rack are merged in
SAMPLE_QUERIES = (ROOT / "python_vm_api/sample_queries.graphql").read_text(encoding="utf-8")


_LUNA = None


def luna6_answer(query):
    global _LUNA
    if _LUNA is None:
        from datasets.teaching_corpus.luna6_offline_engine import Luna6
        _LUNA = Luna6()
    r = _LUNA.answer(query)
    return {"text": r["text"], "footer": r["footer"], "mode": "luna-6", "network": False,
            "noSource": r["facts"]["line"] is None and r["facts"]["beat"] is None}


def make_schema():
    from python_vm_api import letter_rack                      # imported here: letter_rack itself uses luna6_answer from this module
    schema = build_schema(SDL)
    q = schema.query_type.fields
    q["bookRack"].resolve = lambda root, info, category=None, minMass=None: vb.book_rack(category, minMass)
    q["fikuBeat"].resolve = lambda root, info, beatIndex: vb.fiku_beat(beatIndex)
    q["bmiPresentation"].resolve = lambda root, info, input, baseBpm=90: vb.bmi_presentation(input, baseBpm)
    q["overlayRing"].resolve = lambda root, info, input=None: vb.overlay_ring(input)
    q["luna6"].resolve = lambda root, info, query: luna6_answer(query)
    q["candy"].resolve = lambda root, info, query, mode="AUTO": candy_answer(query, mode, luna6_answer)
    q["matrixProjection"].resolve = lambda root, info, channelId, cell, colorMap=None: resolve_matrix_projection(
        channelId, cell, {e["letter"]: e["token"] for e in colorMap} if colorMap else None)
    q["letterBenchmark"].resolve = lambda root, info, query, colorLetter: letter_rack.letter_benchmark(query, colorLetter)
    q["letterBenchmarkAll"].resolve = lambda root, info, query: [letter_rack.letter_benchmark(query, l) for l in letter_rack.LETTERS]
    q["zapChannel"].resolve = lambda root, info, channelId, offline=False: vb.zap_channel(channelId, offline)
    q["channelDock"].resolve = lambda root, info, offline=False: vb.channel_dock(offline)
    bcrn_rack.bind(q)

    async def stream(root, info, beatIndex):
        for frame in vb.stream_fiku_beat(beatIndex):
            yield frame

    sub = schema.subscription_type.fields["streamFikuBeat"]
    sub.subscribe = stream
    sub.resolve = lambda payload, info, **kw: payload
    return schema
