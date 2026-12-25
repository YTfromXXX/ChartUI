import pathlib
import shutil
import subprocess
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.mark.skipif(shutil.which("go") is None, reason="Go is not installed here (CI's go-core job runs this)")
def test_go_core_passes_the_conformance_vectors():
    r = subprocess.run(["go", "test", "-count=1", "./..."], cwd=ROOT / "mobile/go", capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr


def test_go_core_is_standard_library_only_and_offline():
    src = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "mobile/go/core").glob("*.go") if not p.name.endswith("_test.go"))
    assert "net/http" not in src and '"net"' not in src and "os/exec" not in src and "os.Getenv" not in src and "ioutil" not in src
    assert "require" not in (ROOT / "mobile/go/go.mod").read_text()
