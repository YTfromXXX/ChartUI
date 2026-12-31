import copy
import importlib.util
import json
import pathlib
import subprocess
import sys
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, NS / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pm, asx = load("persona_mail"), load("assessment")
REG = json.loads((NS / "departments.example.json").read_text())
BANK = json.loads((NS / "items.demo.json").read_text())


# ---- departments -----------------------------------------------------------------------------------------------------------
def test_the_two_example_addresses_are_built_from_their_parts():
    assert pm.department_local("cloud", "flare", "nurse-station") == "cloud-flare-nurse-station"
    assert pm.department_local("cloud", "hot_info", "access") == "cloud-hot_info-access"
    e = pm.from_registry(REG)
    addrs = {x["address"] for x in e}
    assert {"cloud-flare-nurse-station@sig2.online", "cloud-flare-nurse-station@cure-api.com", "cloud-hot_info-access@sig2.online", "cloud-hot_info-access@cure-api.com", "study-labs-forms@sig2.online"} <= addrs
    assert {"cloud-vultr-server-ops@sig2.online", "cloud-vultr-server-ops@cure-api.com", "cloud-apollo-graph-server@sig2.online", "cloud-apollo-graph-server@cure-api.com"} <= addrs
    assert {"care-derma-guide@sig2.online", "care-derma-guide@cure-api.com", "care-psych-guide@sig2.online", "care-psych-guide@cure-api.com"} <= addrs
    assert len(addrs) == 13
    assert all(x["address"].count("@") == 1 and len(x["local"]) <= 64 for x in e)


@pytest.mark.parametrize("area,dep,fn", [("", "a", "b"), ("Cloud", "a", "b"), ("cloud", "Hot", "b"), ("cloud", "a-b", "x"), ("cloud", "a", "x_y"), ("cloud", "a", "a-b-c-d"), ("cloud", "a" * 17, "b"),
                                         ("a@b", "x", "y"), ("cloud", "a", "x@y"), ("postmaster", "a", "b"), ("cloud", "admin", "b"), ("cloud", "a", "root"), ("cloud", "a", "nurse-abuse"), (None, "a", "b"), ("c" * 11, "a", "b")])
def test_bad_parts_are_refused(area, dep, fn):
    with pytest.raises(pm.PersonaError):
        pm.department_local(area, dep, fn)


def reg_with(**edit):
    r = copy.deepcopy(REG)
    r["departments"][0]["persona"].update(edit)
    return r


@pytest.mark.parametrize("edit", [{"engine": "gpt"}, {"engine": "external"}, {"engine": "external", "llm": "bad<label>"}, {"memory": {"scope": "forever"}}, {"memory": {"scope": "none", "stores_text": "yes"}},
                                  {"traits": ["x" * 41]}, {"traits": ["ok"] * 9}, {"traits": [5]}, {"understanding": ["a@b.c"]}, {"id": "Has Space"}, {"id": 5}])
def test_bad_persona_records_are_refused(edit):
    with pytest.raises(pm.PersonaError):
        pm.from_registry(reg_with(**edit))


def test_registry_rules():
    r = copy.deepcopy(REG)
    r["departments"][0]["area"] = "unknown"
    with pytest.raises(pm.PersonaError):
        pm.from_registry(r)
    r = copy.deepcopy(REG)
    r["departments"][0]["local"] = "something-else-entirely"
    with pytest.raises(pm.PersonaError, match="does not equal"):
        pm.from_registry(r)
    r = copy.deepcopy(REG)
    r["departments"].append(copy.deepcopy(r["departments"][0]))
    with pytest.raises(pm.PersonaError, match="duplicate"):
        pm.from_registry(r)
    r = copy.deepcopy(REG)
    r["departments"][0]["domains"] = ["mail.com"]
    with pytest.raises(pm.PersonaError):
        pm.from_registry(r)
    with pytest.raises(pm.PersonaError):
        pm.from_registry({"format": "other"})


def test_traits_stay_unverified_and_no_vendor_claims_are_made():
    for e in pm.from_registry(REG):
        assert e["persona"]["traitsVerified"] is False
    assert "nothing here states what any vendor model can or cannot do" in REG["note"]


def test_cli_department_mode(tmp_path):
    r = subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--registry", str(NS / "departments.example.json"), "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0 and "[nurse] addresses=13" in r.stdout
    d = json.loads((tmp_path / "persona_directory.json").read_text())
    assert d["isProvisional"] is True and len(d["entries"]) == 13
    rules = json.loads((tmp_path / "cloudflare_rules_sig2.online.json").read_text())
    assert all(x["actions"] == [{"type": "worker", "value": ["mail-pairing"]}] for x in rules)
    both = subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--registry", str(NS / "departments.example.json"), "--personas", "x.json", "--out", str(tmp_path / "o2")], capture_output=True)
    none = subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--out", str(tmp_path / "o3")], capture_output=True)
    assert both.returncode == 2 and none.returncode == 2


# ---- assessment ------------------------------------------------------------------------------------------------------------
def answers(likert=4, keyed_ok=True):
    out = {}
    for it in BANK["items"]:
        out[it["id"]] = likert if it["type"] == "likert" else (it["key"] if keyed_ok else next(o for o in it["options"] if o != it["key"]))
    return out


def test_demo_bank_is_valid_original_and_labelled():
    asx.check_bank(BANK)
    assert "DEMO" in BANK["instrument"] and "not a published instrument" in BANK["instrument"] and len(BANK["items"]) == 18
    assert {it["scale"] for it in BANK["items"]} == set(BANK["scales"]) and BANK["scales"]["knowledge"]["label"].endswith("(not IQ)")


def test_scoring_ratios_and_reverse_keys():
    s = asx.score(BANK, answers(likert=5))["scales"]
    assert s["knowledge"]["ratio"] == 1.0 and s["openness"]["ratio"] == round((1 + 1 + 0) / 3, 4)             # q03 is reverse-keyed: a 5 counts as 0
    s = asx.score(BANK, answers(likert=1, keyed_ok=False))["scales"]
    assert s["knowledge"]["ratio"] == 0.0 and s["openness"]["ratio"] == round((0 + 0 + 1) / 3, 4)
    assert asx.score(BANK, answers(likert=3))["scales"]["order"]["ratio"] == 0.5


def test_missing_answers_lower_coverage_not_the_ratio_and_pairs_are_checked():
    a = answers(likert=4)
    del a["q01"], a["q02"], a["q03"]
    r = asx.score(BANK, a)
    assert r["scales"]["openness"] == {"ratio": None, "answered": 0, "total": 3, "coverage": 0.0}
    assert r["scales"]["order"]["coverage"] == 1.0
    full = asx.score(BANK, answers(likert=4))
    assert full["pairConsistency"] == 1.0 and full["pairsChecked"] == 4
    a = answers(likert=4)
    a["q02"] = 1                                                                                                      # a twin answered very differently
    assert asx.score(BANK, a)["pairConsistency"] == 0.75


@pytest.mark.parametrize("bad", [0, 6, 3.5, "4", True, None])
def test_invalid_likert_answers_are_refused(bad):
    a = answers()
    a["q01"] = bad
    with pytest.raises(asx.AssessError):
        asx.score(BANK, a)


def test_invalid_keyed_answers_and_unknown_items_are_refused():
    a = answers()
    a["q13"] = "not an option"
    with pytest.raises(asx.AssessError):
        asx.score(BANK, a)
    with pytest.raises(asx.AssessError):
        asx.score(BANK, {"zz99": 3})
    with pytest.raises(asx.AssessError):
        asx.score(BANK, [1, 2])


def bank_with(edit):
    b = copy.deepcopy(BANK)
    edit(b)
    return b


@pytest.mark.parametrize("edit", [lambda b: b.update(format="x"), lambda b: b["items"].append(dict(b["items"][0])), lambda b: b["items"][0].update(scale="nope"), lambda b: b["items"][0].update(type="essay"),
                                  lambda b: b["items"][12].update(key="zzz"), lambda b: b["items"][0].update(text=""), lambda b: b["items"][0].update(text="x" * 401), lambda b: b["items"][0].update(pair="q05"),
                                  lambda b: b["items"][0].update(id="Bad Id"), lambda b: b.update(items=[]), lambda b: b["items"][0].update(reverse="yes")])
def test_bad_banks_are_refused(edit):
    with pytest.raises(asx.AssessError):
        asx.check_bank(bank_with(edit))


def test_compare_gives_spread_and_never_a_winner():
    rep = asx.compare(BANK, {"cloud-flare-nurse-station": answers(5), "cloud-hot_info-access": answers(2, keyed_ok=False), "study-labs-forms": answers(3)})
    assert rep["isProvisional"] is True and "no ranking" in rep["note"] and "not IQ" in rep["note"] and "仮" in rep["note"]
    ks = rep["scales"]["knowledge"]
    assert ks["ratios"]["cloud-flare-nurse-station"] == 1.0 and ks["ratios"]["cloud-hot_info-access"] == 0.0 and ks["spread"] == 1.0
    banned = {"winner", "best", "rank", "ranking", "score", "iq", "better", "top"}
    def keys(o):
        if isinstance(o, dict):
            for k, v in o.items():
                yield k.lower(); yield from keys(v)
        elif isinstance(o, list):
            for v in o:
                yield from keys(v)
    assert not set(keys(rep)) & banned
    single = asx.compare(BANK, {"only": answers()})
    assert single["scales"]["openness"]["spread"] is None
    with pytest.raises(asx.AssessError):
        asx.compare(BANK, {})


def test_cli_compare_and_validation(tmp_path):
    for name, a in (("a", answers(5)), ("b", answers(1))):
        (tmp_path / (name + ".json")).write_text(json.dumps({"persona": "persona-" + name, "responses": a}))
    out = tmp_path / "r.json"
    r = subprocess.run([sys.executable, str(NS / "assessment.py"), "compare", "--bank", str(NS / "items.demo.json"), "--responses", str(tmp_path), "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0 and "[assessment] personas=2 scales=5 provisional=true" in r.stdout and json.loads(out.read_text())["format"] == "persona-comparison/1"
    (tmp_path / "c.json").write_text(json.dumps({"persona": "persona-a", "responses": {}}))
    r = subprocess.run([sys.executable, str(NS / "assessment.py"), "compare", "--bank", str(NS / "items.demo.json"), "--responses", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 2 and "twice" in r.stderr
    assert subprocess.run([sys.executable, str(NS / "assessment.py"), "check", "--bank", str(NS / "items.demo.json")], capture_output=True, text=True).returncode == 0


def test_the_module_is_offline_and_says_what_it_is_not():
    src = " ".join((NS / "assessment.py").read_text().split())
    for bad in ("import socket", "import urllib", "import requests", "subprocess", "environ"):
        assert bad not in src, bad
    for needed in ("not a diagnosis", "not an IQ", "not reproduced", "git-ignored"):
        assert needed in src, needed


# ---- vultr / apollo departments and the pseudonymous tag -----------------------------------------------------------------
TAGV = json.loads((NS / "worker/test/dept_tag_vector.json").read_text())


def test_vultr_and_apollo_departments_exist_with_their_charge():
    by = {(e["department"], e["domain"]): e for e in pm.from_registry(REG)}
    v, a = by[("vultr", "sig2.online")], by[("apollo", "cure-api.com")]
    assert v["local"] == "cloud-vultr-server-ops" and "vultr servers" in v["charge"] and "firewall" in v["charge"]
    assert a["local"] == "cloud-apollo-graph-server" and "apollo server" in a["charge"]
    assert v["persona"]["engine"] == a["persona"]["engine"] == "luna-6" and v["persona"]["traitsVerified"] is False
    for name in ("vultr", "apollo"):
        t = (NS / "departments" / (name + ".md")).read_text()
        assert "nothing is provisioned" in t or "No Apollo Server" in t


@pytest.mark.parametrize("charge", ["x", ["x"] * 7, [5], ["bad@tag"], ["Upper"]])
def test_bad_charge_is_refused(charge):
    r = copy.deepcopy(REG)
    r["departments"][0]["charge"] = charge
    with pytest.raises(pm.PersonaError):
        pm.from_registry(r)


def test_tag_matches_the_shared_vector_and_is_keyed():
    key = TAGV["key_utf8"].encode()
    assert pm.dept_tag(key, TAGV["address"]) == TAGV["tag"] == pm.dept_tag(key, TAGV["address"].upper())
    assert pm.dept_tag(b"x" * 40, TAGV["address"]) != TAGV["tag"]
    for bad in ((b"short", "a@b.c"), (key, "noat"), (key, "a@b@c"), ("str", "a@b.c")):
        with pytest.raises(pm.PersonaError):
            pm.dept_tag(*bad)


def test_tag_directory_is_unique_and_hides_the_key(tmp_path):
    key = b"k" * 40
    d = pm.tag_directory(pm.from_registry(REG), key)
    assert len(d) == 13 and all(len(t) == 16 for t in d)
    assert {v["department"] for v in d.values()} >= {"cloud-vultr-server-ops", "cloud-apollo-graph-server"}
    env = {"PATH": "/usr/bin:/bin", "NURSE_TAG_KEY": key.decode()}
    r = subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--registry", str(NS / "departments.example.json"), "--out", str(tmp_path)], capture_output=True, text=True, env=env)
    assert r.returncode == 0
    text = "".join(f.read_text() for f in tmp_path.iterdir()) + r.stdout + r.stderr
    assert "k" * 40 not in text and json.loads((tmp_path / "dept_tags.json").read_text())["tags"] == d
    r = subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--registry", str(NS / "departments.example.json"), "--out", str(tmp_path / "nokey")], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
    assert r.returncode == 0 and not (tmp_path / "nokey/dept_tags.json").exists()
    r = subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--registry", str(NS / "departments.example.json"), "--out", str(tmp_path / "short")], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "NURSE_TAG_KEY": "short"})
    assert r.returncode == 2 and "at least 32" in r.stderr and not (tmp_path / "short/dept_tags.json").exists()            # a too-short key is refused loudly, never used
