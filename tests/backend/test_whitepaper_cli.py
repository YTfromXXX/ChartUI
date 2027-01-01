import json
import os
import pathlib
import stat
import subprocess
import sys

CLI = str(pathlib.Path(__file__).resolve().parents[2] / "tools/whitepaper_cli.py")


def run(*a, ok=None):
    r = subprocess.run([sys.executable, "-I", CLI, *a], capture_output=True, text=True)
    if ok is not None:
        assert (r.returncode == 0) == ok, r.stdout + r.stderr
    return r


def pub(r):
    return next(l for l in r.stdout.splitlines() if l.startswith("public key")).split(":", 1)[1].strip()


def test_full_flow(tmp_path):
    k1, k2, k3 = (str(tmp_path / n) for n in ("a.sigkey", "b.sigkey", "c.sigkey"))
    pa, pb = pub(run("keygen", "--out", k1, ok=True)), pub(run("keygen", "--out", k2, ok=True))
    run("keygen", "--out", k3, ok=True)
    assert stat.S_IMODE(os.stat(k1).st_mode) == 0o600
    assert run("keygen", "--out", k1, ok=False)                      # never overwrites
    r = run("keygen", "--out", str(tmp_path / "d.sigkey"))
    assert pathlib.Path(k1).read_text().strip() not in r.stdout      # private half never printed

    md = tmp_path / "p.md"
    md.write_text("# T\nbody\n", encoding="utf-8")
    b = str(tmp_path / "p.json")
    run("bundle", "--md", str(md), "--out", b, ok=True)
    run("verify", "--bundle", b, ok=False)                           # empty: draft
    run("sign", "--bundle", b, "--key", k1, ok=True)
    run("sign", "--bundle", b, "--key", k1, ok=False)                # same key twice refused
    run("verify", "--bundle", b, ok=False)                           # one signer
    run("sign", "--bundle", b, "--key", k2, "--label", "second-holder", ok=True)
    r = run("verify", "--bundle", b, ok=True)                        # two distinct signers
    assert "second-holder" in r.stdout and "labels_self_asserted" in r.stdout
    d = json.load(open(b))
    d["text"] += "x"
    json.dump(d, open(b, "w"))
    run("verify", "--bundle", b, ok=False)                           # edit breaks it

    st = str(tmp_path / "st.json")
    run("handover-make", "--role", "frame", "--old-pub=" + pa, "--new-pub=" + pb, "--note", "n", "--out", st, ok=True)      # the equals form: a base64url key may start with "-"
    run("handover-verify", "--statement", st, ok=False)
    run("handover-sign", "--statement", st, "--key", k1, ok=True)
    run("handover-verify", "--statement", st, ok=False)              # only the outgoing holder
    run("handover-sign", "--statement", st, "--key", k3, ok=False)   # a stranger cannot sign
    run("handover-sign", "--statement", st, "--key", k2, ok=True)
    run("handover-verify", "--statement", st, ok=True)
    s = json.load(open(st))
    s["note"] = "changed"
    json.dump(s, open(st, "w"))
    run("handover-verify", "--statement", st, ok=False)


def test_a_public_key_starting_with_a_dash_works_in_the_equals_form(tmp_path):
    st = str(tmp_path / "st.json")
    run("handover-make", "--role", "frame", "--old-pub=-AAAA", "--new-pub=-BBBB", "--note", "n", "--out", st, ok=True)
    assert json.load(open(st))["from"] == "-AAAA"
    assert run("handover-make", "--role", "frame", "--old-pub", "-AAAA", "--new-pub", "-BBBB", "--out", str(tmp_path / "x.json"), ok=False)     # the spaced form is ambiguous and is refused
