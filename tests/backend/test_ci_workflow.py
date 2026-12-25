import pathlib
import re
import pytest

yaml = pytest.importorskip("yaml")
ROOT = pathlib.Path(__file__).resolve().parents[2]
WF = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
TEXT = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_triggers_permissions_and_no_secrets():
    on = WF.get("on", WF.get(True))
    assert "push" in on and "pull_request" in on and "pull_request_target" not in TEXT
    assert WF["permissions"] == {"contents": "read"}
    assert "secrets." not in TEXT and "${{ env." not in TEXT.replace("${{ github.ref }}", "")


def test_jobs_and_steps():
    assert set(WF["jobs"]) == {"backend", "frontend", "go-core", "swift-core"}
    for job in WF["jobs"].values():
        assert job["runs-on"] == "ubuntu-latest"
        for step in job["steps"]:
            if "uses" in step:
                assert re.match(r"^actions/[a-z-]+@v\d+$", step["uses"]), step["uses"]     # first-party actions on a major version
    runs = "\n".join(s.get("run", "") for j in WF["jobs"].values() for s in j["steps"])
    assert "requirements-ci.txt" in runs and "requirements.txt" not in runs.replace("requirements-ci.txt", "")
    assert "go test" in runs and "swift test" in runs and "pytest" in runs and "tsc --noEmit" in runs and "npm ci" in runs and "gen_ts_types.py" in runs and "git diff --exit-code" in runs


def test_ci_test_list_points_at_existing_files():
    lines = [l.strip() for l in (ROOT / "tests/ci_tests.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
    assert lines and len(set(lines)) == len(lines)
    for l in lines:
        assert (ROOT / l).is_file(), l


def test_requirements_ci_has_no_platform_locked_packages():
    t = (ROOT / "requirements-ci.txt").read_text().lower()
    assert "metatrader5" not in t.replace("# requirements.txt is not used here: it lists metatrader5, which does not install on linux.", "")
    for need in ("pytest", "python-pptx", "graphql-core", "cryptography", "pyyaml"):
        assert need in t
    assert "requirements-ci.txt" in (ROOT / ".devcontainer/setup.sh").read_text()
