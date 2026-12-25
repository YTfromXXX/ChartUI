import ast
import json
import pathlib
import threading
import pytest

graphql = pytest.importorskip("graphql")
from python_vm_api import candy, letter_rack as lr

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = lr.make_schema()
KEY = "TESTKEY-letter-rack-0123456789"
Q = """query($q:String!,$c:String!){ letterBenchmark(query:$q, colorLetter:$c){ query colorLetter isProvisional note
  luna6{route mode fallbackReason text chars elapsedMs hasSourceHash sourceHash} candy{route mode fallbackReason text chars elapsedMs hasSourceHash sourceHash}
  simulationPlan{step command executed} } }"""


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.delenv(candy.KEY_ENV, raising=False)
    candy.set_transport(None)
    yield
    candy.set_transport(None)


def bench(q="第7拍 山", c="S"):
    r = graphql.graphql_sync(SCHEMA, Q, variable_values={"q": q, "c": c})
    assert r.errors is None, r.errors
    return r.data["letterBenchmark"]


def test_without_a_key_both_routes_are_luna6_and_everything_is_provisional():
    b = bench()
    assert b["isProvisional"] is True and "仮" in b["note"] and "no winner" in b["note"] and b["colorLetter"] == "S"
    assert b["luna6"]["route"] == "LUNA6" and b["candy"]["route"] == "CANDY"
    assert b["luna6"]["mode"] == b["candy"]["mode"] == "luna-6" and b["luna6"]["text"] == b["candy"]["text"]
    assert b["luna6"]["chars"] == len(b["luna6"]["text"]) > 0 and b["luna6"]["elapsedMs"] >= 0 and b["candy"]["elapsedMs"] >= 0
    assert b["luna6"]["hasSourceHash"] is True and len(b["luna6"]["sourceHash"]) == 64
    assert b["simulationPlan"] == []


def test_a_question_without_a_project_source_has_no_source_hash():
    b = bench("zzzz qqqq")
    assert b["luna6"]["hasSourceHash"] is False and b["luna6"]["sourceHash"] is None


def test_with_a_key_and_a_transport_candy_is_the_provider_and_is_labelled(monkeypatch):
    monkeypatch.setenv(candy.KEY_ENV, KEY)
    candy.set_transport(lambda q, k: "provider says hello")
    b = bench()
    assert b["luna6"]["mode"] == "luna-6" and b["candy"]["mode"] == "provider" and b["candy"]["text"].endswith(candy.LABEL)
    assert b["candy"]["hasSourceHash"] is False and b["candy"]["sourceHash"] is None                 # a provider answer has no project source
    assert KEY not in json.dumps(b)


def test_a_failing_provider_shows_the_fallback_reason_without_the_key(monkeypatch):
    monkeypatch.setenv(candy.KEY_ENV, KEY)

    def boom(q, k):
        raise RuntimeError("quota exceeded for " + k)
    candy.set_transport(boom)
    b = bench()
    assert b["candy"]["mode"] == "luna-6" and b["candy"]["fallbackReason"].startswith("provider unavailable (") and KEY not in json.dumps(b)


def test_the_two_routes_really_run_side_by_side(monkeypatch):
    monkeypatch.setenv(candy.KEY_ENV, KEY)
    barrier = threading.Barrier(2, timeout=10)                       # both routes must be inside their work at the same moment
    real = lr.luna6_answer

    def luna(q):
        if q != "warm-up":
            barrier.wait()
        return real(q)
    monkeypatch.setattr(lr, "luna6_answer", luna)
    candy.set_transport(lambda q, k: barrier.wait() and "ok" or "ok")
    b = bench()
    assert b["luna6"]["mode"] == "luna-6" and b["candy"]["mode"] == "provider"


def test_plan_lines_become_unexecuted_proposals_and_nothing_else(monkeypatch):
    monkeypatch.setenv(candy.KEY_ENV, KEY)
    text = "\n".join(["Some prose", "PLAN: zap 2", "plan: COMPILE socket0", "PLAN: rm -rf /", "PLAN: deploy 2; rm x", "PLAN: curl http://evil", "PLAN: sync 98",
                      "PLAN: zap $(whoami)", "PLAN: emerge", "PLAN: morph a b c d", "  PLAN: zap 3  "] + ["PLAN: zap %d" % i for i in range(20)])
    candy.set_transport(lambda q, k: text)
    plan = bench()["simulationPlan"]
    cmds = [p["command"] for p in plan]
    assert cmds[:5] == ["zap 2", "compile socket0", "sync 98", "emerge", "zap 3"] and len(plan) <= lr.MAX_PLAN
    assert all(p["executed"] is False and p["step"] == i + 1 for i, p in enumerate(plan))
    assert not any(any(ch in c for ch in ";$(|&/") for c in cmds) and not any("rm" in c.split() or "curl" in c for c in cmds)


def test_luna6_only_answer_never_yields_a_plan():
    assert lr.plan_from({"mode": "luna-6", "text": "PLAN: zap 2"}) == []


def test_letters_are_validated_and_all_four_run():
    for bad in ("", "s", "X", "SR", "SWEET", " S"):
        r = graphql.graphql_sync(SCHEMA, Q, variable_values={"q": "x", "c": bad})
        assert r.errors and "S, R, B, P" in str(r.errors[0])
    r = graphql.graphql_sync(SCHEMA, '{ letterBenchmarkAll(query:"第7拍 山"){ colorLetter isProvisional } }')
    assert [x["colorLetter"] for x in r.data["letterBenchmarkAll"]] == ["S", "R", "B", "P"] and all(x["isProvisional"] for x in r.data["letterBenchmarkAll"])


def test_no_score_no_winner_fields_and_no_os_access_in_the_source():
    sdl = (ROOT / "schema/letter_rack.graphql").read_text(encoding="utf-8")
    names = set(SCHEMA.type_map["LetterBenchmarkResult"].fields) | set(SCHEMA.type_map["LetterRoute"].fields)
    assert not names & {"score", "winner", "better", "quality", "rank", "best"}
    assert "isProvisional: Boolean!" in sdl
    tree = ast.parse((ROOT / "python_vm_api/letter_rack.py").read_text(encoding="utf-8"))
    mods = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)} | {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not mods & {"os", "subprocess", "socket", "urllib", "requests", "http", "shutil", "ctypes"}, mods
