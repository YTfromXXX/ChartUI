import os
import pathlib
import re
import socket
import subprocess
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1].parent
AM = ROOT / "FOLD/src/am.sh"
KEYLIKE = re.compile(r"(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,}|hf_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|-----BEGIN)")


def run(env=None, *args):
    e = dict(os.environ)
    for k in ("FIKU", "AM_API_PORT", "AM_UI_PORT", "AM_ALLOW_BUSY_PORTS", "GEMINI_FLASH_API_KEY"):
        e.pop(k, None)
    e.update(env or {})
    return subprocess.run(["bash", str(AM), "--check-only", *args], capture_output=True, text=True, cwd=ROOT, env=e, timeout=60)


def test_syntax_and_defaults():
    assert subprocess.run(["bash", "-n", str(AM)]).returncode == 0
    r = run()
    assert r.returncode == 0 and "[am] state=101 FIKU=2 cells grid=8x6 beats=19 e-control=local api-port=8000 ui-port=3000" in r.stdout
    assert "nothing was run" in r.stdout and "not set" in r.stdout


def test_fiku_validation():
    assert run({"FIKU": "L_3_2,G_6_4,L_0_0,G_7_5"}).returncode == 0
    for bad in ("L_3_2", "G_6_4", "L_3_2,G_6_4,L_3_2", "L_3_2,G_6_4,L_8_0", "L_3_2,G_6_4,X_1_1", "L_3_2,G_6_4,L_1_6"):
        r = run({"FIKU": bad})
        assert r.returncode == 3 and "state=101" not in r.stdout, bad


def test_port_validation():
    for env in ({"AM_API_PORT": "80"}, {"AM_API_PORT": "abc"}, {"AM_UI_PORT": "70000"}, {"AM_API_PORT": "9100", "AM_UI_PORT": "9100"}):
        assert run(env).returncode == 4, env
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    busy = str(s.getsockname()[1])
    try:
        assert run({"AM_API_PORT": busy}).returncode == 5
        assert run({"AM_API_PORT": busy, "AM_ALLOW_BUSY_PORTS": "1"}).returncode == 0
    finally:
        s.close()


def test_key_presence_is_reported_but_the_value_never_shown():
    r = run({"GEMINI_FLASH_API_KEY": "SECRETVALUE123"})
    assert r.returncode == 0 and "set (value not shown)" in r.stdout
    assert "SECRETVALUE123" not in r.stdout + r.stderr


def test_script_sends_nothing_anywhere():
    code = "\n".join(l for l in AM.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
    for w in ("curl", "wget", "scp", "ssh", "rsync", "gcloud", " nc ", "git push", "git remote", "mail", "http://", "https://"):
        assert w not in code, w
    assert "chartui_local/am_setup.log" in code and "tail -n 8" in code and "set +x" in code and "test summary" in code
    assert "chartui_local/" in (ROOT / ".gitignore").read_text().split("\n")


def test_dockerfile_static_checks():
    d = (ROOT / "FOLD/src/am.dockerfile").read_text(encoding="utf-8")
    code = [l.strip() for l in d.splitlines() if l.strip() and not l.strip().startswith("#")]
    text = "\n".join(code)
    assert code[0] == "FROM python:3.12-slim-bookworm" and "node:22-bookworm-slim" in text and "sqlite3" in text and "requirements-ci.txt" in text
    assert "USER am" in text and 'ENTRYPOINT ["bash", "FOLD/src/am.sh"]' in text
    for bad in ("ARG ", "ENV GEMINI", "KEY=", "ADD http", "curl ", "wget ", "COPY . ", "COPY keys"):
        assert bad not in text, bad
    assert not KEYLIKE.search(d)


def test_readme_covers_101_keys_and_git():
    t = (ROOT / "FOLD/src/README_AM.md").read_text(encoding="utf-8")
    for needle in ("state=101", "FIKU[]", "your e-controll on DEVEROPMENT", "Secret Manager", "Codespaces Secrets", "keys/", "not readable from this session",
                   "chartui_local", "meshMeta", "collaborator", "GCP_PROJECT", "not built here"):
        assert needle in t, needle
    assert "sonnet-browser-516816" not in t and not KEYLIKE.search(t)


def test_transfer_archive_carries_the_fold_files(tmp_path):
    import tarfile
    tracked = subprocess.run(["git", "ls-files", "FOLD/src/am.sh"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not tracked:
        pytest.skip("FOLD/src is not tracked yet in this checkout")
    out = tmp_path / "t.tgz"
    assert subprocess.run(["bash", str(ROOT / "tools/make_transfer.sh"), str(out)], cwd=ROOT, capture_output=True).returncode == 0
    names = [n.removeprefix("./") for n in tarfile.open(out).getnames()]
    for f in ("FOLD/src/am.sh", "FOLD/src/am.dockerfile", "FOLD/src/README_AM.md", "docs/plans/2026-12-26_gcp_and_unity_bridge.md"):
        assert f in names, f
    assert "FOLD/src/am.txt" not in names                                    # the target's own file is never overwritten
