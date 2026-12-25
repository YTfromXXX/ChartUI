import pathlib
import subprocess
import tarfile
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
tracked = subprocess.run(["git", "ls-files", "tools/make_transfer.sh"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
pytestmark = pytest.mark.skipif(not tracked, reason="tools/make_transfer.sh is not tracked by git in this checkout")


def test_archive_holds_only_tracked_files_and_no_secrets(tmp_path):
    out = tmp_path / "t.tgz"
    r = subprocess.run(["bash", str(ROOT / "tools/make_transfer.sh"), str(out)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    names = [n.removeprefix("./") for n in tarfile.open(out).getnames()]
    assert "cure_oracle/__init__.py" in names and "kaggle/__init__.py" in names and ".devcontainer/setup.sh" in names and "docs/mobile/conformance_vectors.json" in names
    for bad in ("keys/", "local/", "node_modules/", "local_memory/", ".env"):
        assert not any(n.startswith(bad) or ("/" + bad) in n for n in names), bad
    assert not any(n.endswith((".sigkey", ".pem")) for n in names)
    with tarfile.open(out) as t:
        assert t.extractfile("./cure_oracle/__init__.py").read() == b""
