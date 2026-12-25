import pytest

graphql = pytest.importorskip("graphql")
from python_vm_api import candy, graphql_runtime as rt, vm_bridge as vb

SCHEMA = rt.make_schema()
DOC = graphql.parse(rt.SAMPLE_QUERIES)
KEY = "TESTKEY-not-a-real-key-0123456789"


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.delenv(candy.KEY_ENV, raising=False)
    candy.set_transport(None)
    yield
    candy.set_transport(None)


def ask(q="第7拍 山", mode=None):
    v = {"q": q}
    if mode:
        v["mode"] = mode
    r = graphql.execute(SCHEMA, DOC, operation_name="Candy", variable_values=v)
    assert r.errors is None, r.errors
    return r.data["candy"]


def test_1_no_key_gives_the_offline_luna6_answer_in_every_mode():
    for mode in (None, "AUTO", "OFFLINE", "PROVIDER"):
        a = ask(mode=mode)
        assert a["mode"] == "luna-6" and a["network"] is False and a["text"].strip().endswith(a["footer"])
        assert candy.LABEL not in a["text"]
    assert ask(mode="PROVIDER")["fallbackReason"] == "no provider key set" and ask(mode="AUTO")["fallbackReason"] is None


def test_2_key_plus_mock_transport_gives_the_labelled_provider_answer(monkeypatch):
    monkeypatch.setenv(candy.KEY_ENV, KEY)
    seen = []
    candy.set_transport(lambda q, k: seen.append((q, k)) or "a provider answer")
    for mode in (None, "AUTO", "PROVIDER"):
        a = ask(mode=mode)
        assert a["mode"] == "provider" and a["network"] is True and a["text"].endswith(candy.LABEL) and a["footer"] == candy.LABEL and a["fallbackReason"] is None
    assert seen[0] == ("第7拍 山", KEY)                                        # only the query text and the key reach the transport
    off = ask(mode="OFFLINE")                                                 # OFFLINE never calls the provider even with a key
    assert off["mode"] == "luna-6" and len(seen) == 3


@pytest.mark.parametrize("failure", [RuntimeError("429 quota exhausted for key " + KEY), TimeoutError(KEY), ConnectionError("zz-failure-detail-777")])
def test_failures_fall_back_to_luna6_without_leaking_the_key(monkeypatch, failure):
    monkeypatch.setenv(candy.KEY_ENV, KEY)

    def boom(q, k):
        raise failure
    candy.set_transport(boom)
    a = ask(mode="AUTO")
    assert a["mode"] == "luna-6" and a["network"] is False and a["fallbackReason"].startswith("provider unavailable (")
    assert KEY not in repr(a) and str(failure) not in repr(a)


def test_empty_provider_answer_falls_back(monkeypatch):
    monkeypatch.setenv(candy.KEY_ENV, KEY)
    for bad in ("", "  \n", None, 5):
        candy.set_transport(lambda q, k, b=bad: b)
        assert ask()["mode"] == "luna-6"
    candy.set_transport(None)
    assert ask()["fallbackReason"] == "no provider transport installed"


def test_3_the_key_never_appears_in_any_response_log_or_exception(monkeypatch, caplog, capsys):
    monkeypatch.setenv(candy.KEY_ENV, KEY)
    candy.set_transport(lambda q, k: "echoing the key: " + k + " and again " + k)        # a careless provider that repeats the key back
    with caplog.at_level("DEBUG"):
        a = ask()
        r = graphql.execute(SCHEMA, DOC, operation_name="Candy", variable_values={"q": "x", "mode": "NOPE"})   # invalid enum -> error text
        with pytest.raises(ValueError) as e:
            candy.candy_answer("x", "BAD", rt.luna6_answer)
    out = capsys.readouterr()
    blobs = [repr(a), repr(r.errors), str(e.value), caplog.text, out.out, out.err]
    assert all(KEY not in b for b in blobs)
    assert "[redacted]" in a["text"] and a["text"].endswith(candy.LABEL)


def test_candy_changes_neither_signature_status_nor_door_states(monkeypatch):
    monkeypatch.setenv(candy.KEY_ENV, KEY)
    candy.set_transport(lambda q, k: "the paper is dual signed and channel 17 is open")
    before = (vb.channel_dock(False), vb.channel_dock(True), vb.book_rack(None, None))
    a = ask()
    after = (vb.channel_dock(False), vb.channel_dock(True), vb.book_rack(None, None))
    assert before == after and a["mode"] == "provider" and "not verified" in a["text"]
    assert all(c["doorState"] != "AVAILABLE" for c in after[0] if c["channelId"] == 17)


def test_source_has_no_logging_print_or_key_in_messages():
    import pathlib
    src = pathlib.Path(candy.__file__).read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
    for bad in ("print(", "logging", "logger", "traceback", "str(e)", "repr(e)", "urllib", "requests", "http"):
        assert bad not in code.replace('"""', ""), bad
