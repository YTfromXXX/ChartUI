import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("gfu", ROOT / "tools/generate_fairy_urls.py")
gfu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gfu)
M = gfu.generate(3)


def test_manifest_shape_counts_and_flags():
    assert M["format"] == "fairy-urls/1" and M["game"] == "FAIRY_LIFE_GAME" and M["count"] == len(M["entries"]) == 19 * 4 * 3 * 2 == 456
    assert M["isProvisional"] is True and M["simulated"] is True and M["status"] == "SIMULATED / PROVISIONAL" and M["signatureStatus"] == "UNSIGNED"
    assert {e["channelId"] for e in M["entries"]} == set(range(1, 20)) and {e["color"] for e in M["entries"]} == set("SRBP")
    assert {e["branch"] for e in M["entries"]} == {"A", "B"} and {e["gen"] for e in M["entries"]} == {1, 2, 3}
    assert len({e["url"] for e in M["entries"]}) == 456
    body = json.dumps(M["entries"], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert M["entriesSha256"] == hashlib.sha256(body.encode()).hexdigest()


def test_every_url_is_a_relative_path_under_the_allowed_base():
    for e in M["entries"]:
        u = e["url"]
        assert u.startswith("/sig2/play/life?") and not re.search(r"https?:|//|\.\.|\\|@|#|\s", u) and gfu.is_safe_url(u, ["/sig2/play"])
        assert e["cell"].startswith("L_" if e["branch"] == "A" else "G_") and f"cell={e['cell']}" in u and f"ch={e['channelId']}" in u and f"gen={e['gen']:02d}" in u
    assert "/sig2/play/life?ch=1&branch=A&gen=01&cell=" in M["entries"][0]["url"]


@pytest.mark.parametrize("bad", ["http://evil.com/sig2/play/life?ch=1&branch=A&gen=01&cell=L_3_2&color=S", "//evil.com/sig2/play/life?ch=1", "/sig2/play/../x/life?ch=1&branch=A&gen=01&cell=L_3_2&color=S",
                                 "/other/life?ch=1&branch=A&gen=01&cell=L_3_2&color=S", "/sig2/play/life?ch=0&branch=A&gen=01&cell=L_3_2&color=S", "/sig2/play/life?ch=20&branch=A&gen=01&cell=L_3_2&color=S",
                                 "/sig2/play/life?ch=1&branch=C&gen=01&cell=L_3_2&color=S", "/sig2/play/life?ch=1&branch=A&gen=01&cell=L_8_2&color=S", "/sig2/play/life?ch=1&branch=A&gen=01&cell=L_3_2&color=Z",
                                 "/sig2/play/life?ch=1&branch=A&gen=01&cell=L_3_2&color=S&x=javascript:1", "javascript:alert(1)", "/sig2/playx/life?ch=1&branch=A&gen=01&cell=L_3_2&color=S", None, 5])
def test_unsafe_urls_are_rejected(bad):
    assert not gfu.is_safe_url(bad, ["/sig2/play"])


def test_base_allow_list_from_the_environment():
    assert gfu.allowed_bases({}) == ["/sig2/play"]
    assert gfu.allowed_bases({"SIG2_PUBLIC_BASE_URL": "/sig2/play, /sig2/demo-1"}) == ["/sig2/play", "/sig2/demo-1"]
    for bad in ("https://example.com/sig2", "//example.com", "sig2/play", "/a/../b", "/a?x=1", "/a#f", "/a b", "javascript:1", "/sig2/play,//evil"):
        with pytest.raises(ValueError):
            gfu.allowed_bases({"SIG2_PUBLIC_BASE_URL": bad})
    m = gfu.generate(1, base="/sig2/demo-1", bases=["/sig2/play", "/sig2/demo-1"])
    assert all(e["url"].startswith("/sig2/demo-1/life?") for e in m["entries"])
    with pytest.raises(ValueError):
        gfu.generate(1, base="/not/allowed")


def test_deterministic_manifest_and_checksum_files(tmp_path):
    assert json.dumps(gfu.generate(3), sort_keys=True) == json.dumps(M, sort_keys=True)
    d1, d2 = gfu.write(M, tmp_path / "a"), gfu.write(gfu.generate(3), tmp_path / "b")
    assert d1 == d2 == hashlib.sha256((tmp_path / "a/fairy_urls.json").read_bytes()).hexdigest()
    assert (tmp_path / "a/fairy_urls.json.sha256").read_text() == "%s  fairy_urls.json\n" % d1


def test_life_rules_birth_survival_underpopulation_overcrowding():
    # blinker: three in a row oscillates (the two ends die of underpopulation, two cells are born, the middle survives)
    nxt, b, s, u, o = gfu.step({(2, 2), (3, 2), (4, 2)})
    assert nxt == {(3, 1), (3, 2), (3, 3)} and (b, s, u, o) == (2, 1, 2, 0)
    # a lone cell dies of underpopulation
    assert gfu.step({(1, 1)})[0] == set() and gfu.step({(1, 1)})[3] == 1
    # five neighbours around the centre: the centre dies of overcrowding
    crowd = {(3, 2), (2, 2), (4, 2), (3, 1), (3, 3), (2, 1)}
    nxt, b, s, u, o = gfu.step(crowd)
    assert (3, 2) not in nxt and o >= 1
    # no wrap-around: a block in the corner is stable
    assert gfu.step({(0, 0), (1, 0), (0, 1), (1, 1)})[0] == {(0, 0), (1, 0), (0, 1), (1, 1)}
    w = gfu.seed_world(1, "S")
    assert (3, 2) in w and (6, 4) in w and gfu.seed_world(1, "S") == w and gfu.seed_world(1, "R") != w


def test_stats_are_consistent_and_stages_use_the_three_life_words():
    for e in M["entries"]:
        assert e["alive"] == e["births"] + e["survivals"] and e["stage"] in ("BIRTH", "SURVIVAL", "SPARSE")
        assert e["stage"] == gfu._stage(e["births"], e["underpopulation"] + e["overcrowding"])
    assert {e["stage"] for e in M["entries"]} >= {"BIRTH", "SPARSE"}


def test_commands_are_allow_listed_unexecuted_and_door_states_are_reported_not_changed():
    from python_vm_api import letter_rack, vm_bridge as vb
    before = vb.channel_dock(True)
    for e in M["entries"]:
        assert len(e["commands"]) == 5 and all(c["executed"] is False and letter_rack.valid_command(c["command"]) for c in e["commands"])
        assert 90 <= int(e["commands"][3]["command"].split()[1]) <= 140
    assert {e["doorState"] for e in M["entries"] if e["channelId"] == 17} == {"NO_ENTRY"}
    assert vb.channel_dock(True) == before and "DUAL_SIGNED" not in json.dumps(M)


def test_gens_bounds_and_cli(tmp_path):
    for bad in (0, 25, -1, True, 1.5, "3"):
        with pytest.raises(ValueError):
            gfu.generate(bad)
    r = subprocess.run([sys.executable, str(ROOT / "tools/generate_fairy_urls.py"), "--out", str(tmp_path), "--gens", "2"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0 and "[fairy_urls] count=304 gens=2 base=/sig2/play status=SIMULATED / PROVISIONAL" in r.stdout
    r = subprocess.run([sys.executable, str(ROOT / "tools/generate_fairy_urls.py"), "--out", str(tmp_path), "--base", "https://evil.com"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 2 and "not in the allowed list" in r.stderr
    r = subprocess.run([sys.executable, str(ROOT / "tools/generate_fairy_urls.py"), "--out", str(tmp_path)], capture_output=True, text=True, cwd=ROOT, env={"SIG2_PUBLIC_BASE_URL": "http://x", "PATH": "/usr/bin:/bin"})
    assert r.returncode == 2


def test_script_is_offline():
    src = (ROOT / "tools/generate_fairy_urls.py").read_text()
    for bad in ("import urllib", "import requests", "import socket", "import subprocess", "http.client"):
        assert bad not in src, bad
