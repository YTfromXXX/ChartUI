import pathlib
import re
import pytest

duckdb = pytest.importorskip("duckdb")
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = (ROOT / "docs/plans/2026-12-26_gcp_and_unity_bridge.md").read_text(encoding="utf-8")
BLOCKS = re.findall(r"```sql duckdb\n(.*?)```", DOC, re.S)


def run(sql):
    con = duckdb.connect()
    import os
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        return con.execute(sql).fetchall()
    finally:
        os.chdir(cwd)


def test_three_duckdb_blocks_run_on_the_real_files():
    assert len(BLOCKS) == 3
    speakers, terms, chain = (run(b) for b in BLOCKS)
    assert speakers[0][0] == "ルナ" and sum(r[1] for r in speakers) == 15                       # all 15 evidence rows are counted
    assert len(terms) == 5 and terms == sorted(terms, key=lambda r: (-r[2], r[0]))
    assert [r[0] for r in chain] == [0, 1, 2] and all(r[1] == "luna-6" and len(r[2]) == 64 for r in chain)


def test_doc_keeps_the_project_id_out_and_states_what_was_not_run():
    assert "sonnet-browser-516816" not in DOC and "GCP_PROJECT" in DOC
    assert "not run here" in DOC and "Not verified" in DOC and "application/wasm" in DOC and "Content-Encoding" in DOC
    assert "http://localhost:3000" in DOC and "--cors-file" in DOC
