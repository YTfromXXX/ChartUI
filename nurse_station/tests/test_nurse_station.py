import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]          # nurse_station/ (works in ChartUI and in the repository it is copied to)
ROOT = NS.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, NS / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pm, ca = load("persona_mail"), load("cloudflare_apply")


def test_pattern_and_domains():
    assert pm.local_part("a", "station") == "ag-snurse_station"
    assert pm.local_part("x1", "ward2") == "x1g-snurse_ward2"
    e = pm.generate(["station"], ["a"])
    assert {x["address"] for x in e} == {"ag-snurse_station@sig2.online", "ag-snurse_station@cure-api.com"}
    assert pm.domain_for("online") == "sig2.online" and pm.domain_for("com") == "cure-api.com" and pm.domain_for("sig2.online") == "sig2.online"


@pytest.mark.parametrize("bad", ["mail.com", "mail.online", "gmail.com", "evil.example", "sig2.online.evil.com", "", "org", None])
def test_only_owned_domains_are_accepted(bad):
    with pytest.raises(pm.PersonaError):
        pm.domain_for(bad)


@pytest.mark.parametrize("prefix", ["", "A", "a-b", "a b", "a@b", "x" * 17, "é", None, 5, "a.b"])
def test_bad_prefixes(prefix):
    with pytest.raises(pm.PersonaError):
        pm.local_part(prefix, "station")


@pytest.mark.parametrize("persona", ["", "Station", "st@tion", "a.b", "a_b", "a-b", "x" * 25, "postmaster", "abuse", "admin", "root", "noreply", "me@gmail.com", None, 7])
def test_bad_personas_and_reserved_role_names(persona):
    with pytest.raises(pm.PersonaError):
        pm.local_part("a", persona)


def test_unique_bounded_and_deterministic():
    a = pm.generate(["station", "ward1", "station"], ["a", "b"])
    assert len(a) == len({x["address"] for x in a}) == 8 and a == pm.generate(["station", "ward1", "station"], ["a", "b"])
    for x in a:
        assert len(x["local"]) <= 64 and len(x["address"]) <= 254 and x["address"].count("@") == 1
    with pytest.raises(pm.PersonaError):
        pm.generate(["p%d" % i for i in range(300)], ["a"])


def test_rules_route_only_to_the_mail_worker_and_the_manifest_says_aliases_only():
    e = pm.generate(["station"], ["a"])
    r = pm.rules(e)
    assert set(r) == {"sig2.online", "cure-api.com"}
    for body in (b for bs in r.values() for b in bs):
        assert body["actions"] == [{"type": "worker", "value": ["mail-pairing"]}] and body["matchers"][0]["type"] == "literal" and body["matchers"][0]["field"] == "to"
    m = pm.manifest(e)
    assert m["isProvisional"] is True and m["aliasesOnly"] is True and "no mailbox" in m["note"]


def test_cli_writes_files_and_refuses_bad_input(tmp_path):
    p = tmp_path / "p.json"
    p.write_text('["station", "ward1"]')
    r = subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--personas", str(p), "--prefixes", "a", "--out", str(tmp_path / "o")], capture_output=True, text=True)
    assert r.returncode == 0 and "[nurse] addresses=4" in r.stdout
    assert (tmp_path / "o/nurse_aliases.json").is_file() and (tmp_path / "o/cloudflare_rules_sig2.online.json").is_file()
    p.write_text('["me@gmail.com"]')
    assert subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--personas", str(p), "--out", str(tmp_path / "o2")], capture_output=True).returncode == 2
    assert subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--personas", str(p), "--tlds", "mail.com", "--out", str(tmp_path / "o3")], capture_output=True).returncode == 2
    assert not (tmp_path / "o2").exists() and not (tmp_path / "o3").exists()


def test_generated_output_goes_to_a_git_ignored_folder_by_default():
    ap_default = pm.ROOT / "chartui_local/nurse"
    r = subprocess.run([sys.executable, str(NS / "persona_mail.py"), "--personas", str(NS / "personas.example.json"), "--prefixes", "a"], capture_output=True, text=True, cwd=ROOT)
    try:
        assert r.returncode == 0 and str(ap_default) in r.stdout
    finally:
        shutil.rmtree(ap_default, ignore_errors=True)
    assert "do not commit generated address lists" in (NS / "persona_mail.py").read_text() and "chartui_local/" in (NS / "README.md").read_text()


# ---- applying to Cloudflare ----------------------------------------------------------------------------------------------
ZONE = "0123456789abcdef0123456789abcdef"
TOKEN = "SECRET-TOKEN-VALUE-0123456789"


class FakeResp:
    def __init__(self, d):
        self.d = d

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return json.dumps(self.d).encode()


def fake_opener(calls, existing=(), ok=True, boom=None):
    def op(req, timeout=0):
        calls.append((req.get_method(), req.full_url, dict(req.header_items()), req.data))
        if boom:
            raise boom
        if req.get_method() == "GET":
            return FakeResp({"result": [{"matchers": [{"value": v}]} for v in existing]})
        return FakeResp({"success": ok})
    return op


def bodies():
    return pm.rules(pm.generate(["station", "ward1"], ["a"], ["online"]))["sig2.online"]


def test_dry_run_makes_no_request():
    calls = []
    r = ca.apply_rules(bodies(), ZONE, "", opener=fake_opener(calls))
    assert r == {"planned": 2, "created": 0, "skipped_existing": 0, "dry_run": True} and calls == []


def test_apply_posts_only_to_cloudflare_skips_existing_and_never_leaks_the_token():
    calls = []
    r = ca.apply_rules(bodies(), ZONE, TOKEN, opener=fake_opener(calls, existing=["ag-snurse_station@sig2.online"]), apply=True)
    assert r == {"planned": 2, "created": 1, "skipped_existing": 1, "dry_run": False}
    assert [c[0] for c in calls] == ["GET", "POST"]
    assert all(c[1].startswith("https://api.cloudflare.com/client/v4/zones/%s/email/routing/rules" % ZONE) for c in calls)
    assert json.loads(calls[1][3])["matchers"][0]["value"] == "ag-snurse_ward1@sig2.online"
    assert calls[1][2]["Authorization"] == "Bearer " + TOKEN


def test_failures_have_fixed_messages_without_the_token_or_exception_text():
    for boom in (RuntimeError("echo " + TOKEN), TimeoutError(TOKEN)):
        with pytest.raises(ca.ApplyError) as e:
            ca.apply_rules(bodies(), ZONE, TOKEN, opener=fake_opener([], boom=boom), apply=True)
        assert TOKEN not in str(e.value) and "request failed" in str(e.value)
    with pytest.raises(ca.ApplyError, match="refused a rule"):
        ca.apply_rules(bodies(), ZONE, TOKEN, opener=fake_opener([], ok=False), apply=True)
    with pytest.raises(ca.ApplyError, match="not set"):
        ca.apply_rules(bodies(), ZONE, "", opener=fake_opener([]), apply=True)


@pytest.mark.parametrize("zone", ["", "short", "G" * 32, "0123456789abcdef0123456789abcde", None])
def test_zone_id_is_checked(zone):
    with pytest.raises(ca.ApplyError):
        ca.apply_rules(bodies(), zone, "t", opener=fake_opener([]))


def test_only_literal_to_worker_rules_are_applied():
    bad = bodies()
    bad[0]["actions"] = [{"type": "forward", "value": ["someone@example.com"]}]
    with pytest.raises(ca.ApplyError, match="refusing"):
        ca.apply_rules(bad, ZONE, "t", opener=fake_opener([]))
    bad = bodies()
    bad[0]["matchers"][0]["type"] = "all"
    with pytest.raises(ca.ApplyError, match="refusing"):
        ca.apply_rules(bad, ZONE, "t", opener=fake_opener([]))


def test_the_apply_script_talks_to_one_host_only_and_never_prints_the_token():
    src = (NS / "cloudflare_apply.py").read_text()
    assert src.count("https://") == 1 and 'API = "https://api.cloudflare.com/client/v4"' in src
    code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("#", '"""')))
    assert "print(token" not in code and "print(os.environ" not in code and "write_text(token" not in code


# ---- the Worker copy -----------------------------------------------------------------------------------------------------
@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_worker_copy_passes_its_node_tests_and_matches_the_hmac_vector():
    r = subprocess.run(["node", "--test", "test/worker.test.js"], cwd=NS / "worker", capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    v = ROOT / "schema/JSON/handshake_hmac_vector.json"
    assert not v.exists() or (NS / "worker/test/hmac_vector.json").read_text() == v.read_text()          # the copy matches ChartUI's vector where both exist
    toml = (NS / "worker/wrangler.toml").read_text()
    assert "account_id" not in toml and "secret put" in toml and 'name = "mail-pairing"' in toml


def test_no_real_addresses_or_secrets_in_the_package():
    import re
    for f in NS.rglob("*"):
        if f.is_file() and f.suffix in (".py", ".js", ".json", ".md", ".toml") and "tests" not in f.relative_to(NS).parts and f.name != "worker.test.js":
            t = f.read_text(encoding="utf-8")
            for m in re.findall(r"[A-Za-z0-9._-]+@[A-Za-z0-9.-]+", t):
                assert m.split("@")[1] in ("sig2.online", "cure-api.com", "example.com", "sender.example", "b.c", "y.z", "x.example", "gmail.com") or "g-snurse_" in m or "nurse" in m.lower(), (f, m)
            assert not re.search(r"(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,}|ghp_[A-Za-z0-9]{20,}|-----BEGIN)", t), f
