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


def test_swift_core_is_offline_and_uses_no_extra_dependency():
    src = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "mobile/swift/Sources/Core").glob("*.swift"))
    for bad in ("URLSession", "Process(", "ProcessInfo", "NWConnection", "UserDefaults", "Keychain", "print("):
        assert bad not in src, bad
    pkg = (ROOT / "mobile/swift/Package.swift").read_text()
    assert pkg.count(".package(url:") == 1 and "swift-crypto" in pkg


@pytest.mark.skipif(shutil.which("swift") is None, reason="Swift is not installed here (CI's swift-core job runs this)")
def test_swift_core_passes_the_conformance_vectors():
    r = subprocess.run(["swift", "test"], cwd=ROOT / "mobile/swift", capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
