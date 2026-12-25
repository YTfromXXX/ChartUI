import json
import os
import pathlib
import socket
import stat
import subprocess
import sys
import pytest
from datasets.teaching_corpus import luna6_memory as lm, luna6_offline_engine as l6

ROOT = pathlib.Path(__file__).resolve().parents[2]
CLOCK = lambda: "2026-12-25T00:00:00Z"


def mem(tmp_path, **kw):
    return lm.Luna6Memory(tmp_path / "local_memory" / "h.jsonl", clock=CLOCK, **kw)


def fill(m, n=3):
    for i in range(n):
        m.append("q%d" % i, "a%d" % i)


def test_chain_links_each_line_to_the_previous(tmp_path):
    m = mem(tmp_path)
    fill(m, 3)
    es = m.entries()
    assert [e["seq"] for e in es] == [0, 1, 2] and es[0]["prev"] == lm.GENESIS
    assert es[1]["prev"] == es[0]["hash"] and es[2]["prev"] == es[1]["hash"]
    assert all(e["hash"] == lm.line_hash(e) for e in es)
    v = m.verify()
    assert v["ok"] and v["count"] == 3 and v["head"] == es[2]["hash"] == m.head_claim()["hash"]


def test_empty_history_is_valid(tmp_path):
    v = mem(tmp_path).verify()
    assert v["ok"] and v["count"] == 0 and mem(tmp_path).head_claim() == {"seq": -1, "hash": lm.GENESIS}


def rewrite(m, f):
    lines = m.path.read_text(encoding="utf-8").split("\n")[:-1]
    out = f(lines)
    m.path.write_text("\n".join(out) + ("\n" if out else ""), encoding="utf-8")


def test_edit_delete_reorder_truncate_and_forged_lines_are_detected(tmp_path):
    for name, f, idx in (
        ("edit", lambda L: [L[0], L[1].replace("q1", "qX"), L[2]], 1),
        ("delete", lambda L: [L[0], L[2]], 1),
        ("reorder", lambda L: [L[1], L[0], L[2]], 0),
        ("forged", lambda L: L + [json.dumps({"seq": 3, "x": 1})], 3),
    ):
        m = mem(tmp_path / name)
        fill(m)
        rewrite(m, f)
        v = m.verify()
        assert not v["ok"] and v["bad_index"] == idx, (name, v)
        with pytest.raises(ValueError):
            m.append("new", "new")                                   # no appending onto a broken chain
    m = mem(tmp_path / "trunc")
    fill(m)
    m.path.write_bytes(m.path.read_bytes()[:-20])
    assert not m.verify()["ok"]


def test_rehashing_the_whole_file_is_not_caught_but_a_recorded_head_is(tmp_path):
    m = mem(tmp_path)
    fill(m)
    recorded = m.head_claim()
    es = m.entries()
    es[1]["query"] = "rewritten"
    es[1]["query_sha256"] = lm._sha("rewritten")
    prev = lm.GENESIS
    for e in es:                                                     # an attacker who recomputes every hash
        e["prev"] = prev
        e["hash"] = lm.line_hash(e)
        prev = e["hash"]
    m.path.write_text("\n".join(lm._canon(e) for e in es) + "\n", encoding="utf-8")
    assert m.verify()["ok"] and m.head_claim() != recorded           # the file alone cannot show it; the recorded head does


def test_hash_only_mode_stores_no_text(tmp_path):
    m = mem(tmp_path, store_text=False)
    m.append("secret question", "secret answer")
    e = m.entries()[0]
    assert e["query"] is None and e["answer"] is None and e["query_sha256"] == lm._sha("secret question")
    assert "secret" not in m.path.read_text(encoding="utf-8") and m.verify()["ok"]


def test_file_permissions_and_gitignore(tmp_path):
    m = mem(tmp_path)
    fill(m, 1)
    assert stat.S_IMODE(os.stat(m.path).st_mode) == 0o600 and stat.S_IMODE(os.stat(m.path.parent).st_mode) == 0o700
    assert "local_memory/" in (ROOT / ".gitignore").read_text().split("\n")
    assert subprocess.run(["git", "ls-files", "local_memory"], cwd=ROOT, capture_output=True, text=True).stdout.strip() == ""


def test_ask_remembers_the_engine_answer_with_no_network(tmp_path, monkeypatch):
    engine = l6.Luna6()
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    m = mem(tmp_path)
    r = m.ask(engine, "第7拍 山")
    e = m.entries()[0]
    assert e["answer"] == r["text"] and r["text"].endswith(l6.FOOTER) and r["memory"] == e["hash"] and m.verify()["ok"]


def test_source_has_no_network_or_key_access():
    src = (ROOT / "datasets/teaching_corpus/luna6_memory.py").read_text(encoding="utf-8")
    for w in ("socket", "requests", "urllib", "os.environ", "getenv", "http"):
        assert w not in src.replace("(http", "")


def test_cli_remember_and_verify(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    shutil_home = ROOT / "local_memory"
    existed = shutil_home.exists()
    try:
        r = subprocess.run([sys.executable, str(ROOT / "tools/luna6.py"), "--remember", "第3拍"], capture_output=True, text=True, cwd=ROOT, env=env)
        assert r.returncode == 0 and r.stdout.strip().splitlines()[-1] == l6.FOOTER
        v = subprocess.run([sys.executable, str(ROOT / "tools/luna6.py"), "--verify-history"], capture_output=True, text=True, cwd=ROOT, env=env)
        assert v.returncode == 0 and json.loads(v.stdout)["ok"] is True
    finally:
        if not existed:
            import shutil
            shutil.rmtree(shutil_home, ignore_errors=True)
