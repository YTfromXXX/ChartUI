import json
import pathlib
import socket
import pytest
from datasets.teaching_corpus import copilot_chair as ch, luna6_offline_engine as l6, whitepaper as wp
from ppc_sdk import sigma2

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def luna():
    return l6.Luna6()


@pytest.fixture
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def test_luna6_answers_with_no_network_and_ends_with_the_footer(luna, no_network):
    r = luna.answer("第7拍 山 のタイトルコール")
    assert r["text"].splitlines()[-1] == l6.FOOTER == "[mode: luna-6 / offline-deterministic / no-api-quota-used]"
    b = r["facts"]["beat"]
    assert b["beat"] == 7 and b["shape"] == "MOUNTAIN" and b["bpm"] == 140 and b["luna"] == "L_3_2" and b["lenia"] == "G_6_4" and b["seats"] == 20
    assert r["network"] is False and r["ring"]["label"] == "DEMO"
    assert "RingDemo" in r["operations"] and "TitleCallBeat" in r["operations"]


def test_luna6_is_deterministic_and_sourced(luna):
    a, b = luna.answer("失敗は数式で書く"), luna.answer("失敗は数式で書く")
    assert a == b and a["facts"]["line"]["evidence"] == "ledger"
    assert a["facts"]["line"]["text"] in a["text"] and "仮" in a["text"] and a["facts"]["scene"]["key"] in a["text"]


def test_luna6_says_nothing_without_a_source(luna):
    r = luna.answer("zzzz qqqq")
    assert r["facts"]["line"] is None and r["facts"]["beat"] is None and "出典なし" in r["text"] and r["text"].endswith(l6.FOOTER)


def test_luna6_reads_the_second_play_too(luna):
    r = luna.answer("引き継ぎ声明に署名")
    assert r["facts"]["line"]["play"] == "second"


def test_luna6_uses_no_network_or_model_modules():
    src = (ROOT / "datasets/teaching_corpus/luna6_offline_engine.py").read_text(encoding="utf-8")
    for w in ("import requests", "import urllib", "import socket", "import http", "openai", "anthropic", "os.environ", "getenv"):
        assert w not in src


def test_chair_falls_back_when_quota_is_exhausted_and_stops_calling_paid(luna):
    calls = []

    def paid(q, facts):
        calls.append(q)
        raise ch.QuotaExhausted("monthly limit")
    c = ch.Chair(paid, luna)
    r1, r2 = c.ask("第3拍"), c.ask("第4拍")
    assert r1["mode"] == r2["mode"] == "luna-6" and r1["fallback_reason"] == "quota_exhausted" == r2["fallback_reason"]
    assert len(calls) == 1 and c.quota_exhausted and r1["text"].endswith(l6.FOOTER)


def test_chair_recognises_quota_signals_and_other_errors(luna):
    class E(Exception):
        def __init__(self, code):
            self.status_code = code
    assert ch.is_quota_error(E(429)) and ch.is_quota_error(E(402)) and ch.is_quota_error(RuntimeError("insufficient_quota"))
    assert not ch.is_quota_error(E(500)) and not ch.is_quota_error(ValueError("bad input"))

    def flaky(q, f):
        raise E(500)
    c = ch.Chair(flaky, luna)
    r = c.ask("円")
    assert r["mode"] == "luna-6" and r["fallback_reason"] == "provider_error" and not c.quota_exhausted      # may retry later


def test_chair_paid_path_gets_offline_facts_first(luna):
    seen = {}

    def paid(q, facts):
        seen["facts"] = facts
        return "paid answer"
    r = ch.Chair(paid, luna).ask("第2拍")
    assert r["mode"] == "paid-chair" and r["text"] == "paid answer" and seen["facts"]["beat"]["shape"] == "CIRCLE"
    assert ch.Chair(None, luna).ask("第2拍")["fallback_reason"] == "no_paid_provider"


def test_badge_is_forced_provisional_until_two_signers():
    assert ch.badge_for("UNSIGNED") == ch.badge_for("PROVISIONAL") == "PROVISIONAL / DEMO" and ch.badge_for("DUAL_SIGNED") == "DUAL_SIGNED"
    b = wp.make_bundle("t", "x")
    assert ch.key_pair_state(b) == {"Key_A": None, "Key_B": None, "complete": False, "signer_count": 0}
    b = wp.sign(wp.sign(b, sigma2.generate()), sigma2.generate())
    st = ch.key_pair_state(b)
    assert st["complete"] and st["Key_A"] and st["Key_B"] and st["Key_A"] != st["Key_B"]


def test_chair_never_signs_or_reads_keys():
    src = (ROOT / "datasets/teaching_corpus/copilot_chair.py").read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("#", '"""')))
    for w in ("sigma2", ".sign(", "wp.sign", "os.environ", "getenv", "open(", "requests", "socket", "urllib"):
        assert w not in code


def test_cli_prints_the_footer_and_works_with_a_python_that_cannot_open_sockets(tmp_path):
    import subprocess, sys, textwrap
    guard = tmp_path / "guard.py"
    guard.write_text(textwrap.dedent("""
        import asyncio, runpy, socket, sys
        sys.path.insert(0, %r)
        import graphql                                   # heavy imports first; the guard goes on before anything runs
        from datasets.teaching_corpus import luna6_offline_engine
        def boom(*a, **k): raise SystemExit("network access attempted")
        socket.socket = boom; socket.create_connection = boom; socket.getaddrinfo = boom
        sys.argv = ["luna6.py", "第5拍 螺旋"]
        runpy.run_path(%r, run_name="__main__")
    """) % (str(ROOT), str(ROOT / "tools/luna6.py")))
    r = subprocess.run([sys.executable, str(guard)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    assert "SPIRAL" in r.stdout and r.stdout.strip().splitlines()[-1] == l6.FOOTER
