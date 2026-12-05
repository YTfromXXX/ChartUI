"""Sonnet Drive: the simulator, the score, the Kaggle files, the metrics and the baselines."""

import csv
import importlib.util
import io
import math
from pathlib import Path

import pytest

from ppc_sdk import quiz as Q
from ppc_sdk import sonnetdrive as S

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("CURE_API_TOKENS", raising=False)


@pytest.fixture(scope="module")
def data():
    return S.generate(8017, 60, 12)


def test_score_function():
    assert S.calculate_sonnet_score(1, 1, 1, 1) == 1.0 and S.calculate_sonnet_score(0, 0, 0, 0) == 0.0
    assert S.calculate_sonnet_score(1, 0, 0, 0) == 0.25 and S.calculate_sonnet_score(0, 1, 0, 0) == 0.3
    assert S.calculate_sonnet_score(0, 0, 1, 0) == 0.3 and S.calculate_sonnet_score(0, 0, 0, 1) == 0.15
    assert math.isclose(sum(S.WEIGHTS.values()), 1.0)
    assert S.calculate_sonnet_score(0.333333, 0.5, 0.25, 0.9) == round(0.25 * 0.333333 + 0.15 + 0.075 + 0.135, 4)
    for bad in ((1.01, 0, 0, 0), (-0.1, 0, 0, 0), (float("nan"), 0, 0, 0), (True, 0, 0, 0), ("1", 0, 0, 0), (0, 0, 0, None)):
        with pytest.raises(ValueError):
            S.calculate_sonnet_score(*bad)
    assert S.octane_of(0) == 98.0 and S.octane_of(1) == 160.0


def test_physics_and_game_formulas():
    assert S.fracture_limit(100, 100, 98, 60, 1.5) == 100                     # capped at overburden
    assert math.isclose(S.fracture_limit(80, 104, 56, 36, 10), 3 * 56 - 104 - 36 + 10)
    assert math.isclose(S.soliton_hz(0), 55.0) and math.isclose(S.soliton_hz(96), 110.0) and math.isclose(S.soliton_hz(383), 55 * 2 ** (383 / 96))
    assert math.isclose(S.spiral_index(S.soliton_hz(200)), 200)
    assert S.fold(1300) == 100 and S.fold(-600) == 600 and S.fold(600) == 600
    f = 220.0
    for ratio in S.RATIOS:
        assert S.resonance(f * ratio, f, "HARP") == pytest.approx(1.0)
        assert S.resonance(f * ratio * 2, f, "OCARINA") == pytest.approx(1.0)       # octave-folded
    off = f * 2 ** (20 / 1200)
    assert S.resonance(off, f, "HARP") < S.resonance(off, f, "OCARINA") < 1.0      # the harp is stricter
    assert S.qd_wavelength(0.3, 0) == 460.0 and S.qd_wavelength(1.0, 0) == 530.0 and S.qd_wavelength(1.0, 1) == 590.0


def test_form_mode_trigger_has_hysteresis():
    assert S.form_mode(0.5, 0) == "OCARINA" and S.form_mode(0.95, 2) == "OCARINA" and S.form_mode(0.89, 5) == "OCARINA"
    assert S.form_mode(0.92, 3) == "HARP" and S.form_mode(0.85, 4, "HARP") == "HARP"          # stays in the harp band
    assert S.form_mode(0.79, 4, "HARP") == "OCARINA" and S.form_mode(0.95, 0, "HARP") == "OCARINA"


def test_driver_numbers_match_the_benchmark_profiles():
    from cure_oracle.ppc_benchmark import GEMINI_CANDY_FLASH as G, SONNET_SCORE_API as P
    for name, prof in (("gemini_candy_flash", G), ("sonnet_score_api", P)):
        assert S.DRIVERS[name] == dict(accuracy=prof.accuracy, creativity=prof.creativity, risk=prof.risk_tolerance)


def test_generation_is_deterministic_and_split_by_drive(data):
    assert data == S.generate(8017, 60, 12) and data["train"] != S.generate(1, 60, 12)["train"]
    tr, te = {r["drive_id"] for r in data["train"]}, {r["drive_id"] for r in data["test"]}
    assert not tr & te and len(te) == 15 and len(data["train"]) == 45 * 12 * 4 and len(data["test"]) == 15 * 12 * 4
    ids = [r["row_id"] for r in data["train"]] + [r["row_id"] for r in data["test"]]
    assert sorted(ids) == list(range(1, len(ids) + 1))
    assert {r["row_id"] for r in data["solution"]} == {r["row_id"] for r in data["test"]}
    assert {r["Usage"] for r in data["solution"]} == {"Public", "Private"}
    assert len({r["driver_model"] for r in data["train"]}) == 4 and {r["node_id"] for r in data["train"]} <= set(S.NODE_IDS)


def test_public_files_carry_no_hidden_values(data):
    public = set(data["train"][0]) | set(data["test"][0])
    for hidden in ("fracture_limit_mpa", "spiral_index", "impurity", "rupture", "resonance", "stability", "reach", "quiz_correct", "quiz_accuracy_rate"):
        assert hidden not in public
    assert "target_sonnet_score" in data["train"][0] and "target_sonnet_score" not in data["test"][0]
    assert set(data["train"][0]) - {"target_sonnet_score"} == set(data["test"][0])


def test_target_is_the_score_of_the_hidden_parts(data):
    hid = {h["row_id"]: h for h in data["hidden"]}
    for r in data["train"][:400]:
        h = hid[r["row_id"]]
        assert r["target_sonnet_score"] == S.calculate_sonnet_score(h["quiz_accuracy_rate"], h["resonance"], h["stability"], h["reach"])
    for h in data["hidden"]:
        assert (h["stability"] == 0.0) == bool(h["rupture"]) or h["rupture"] == 0
        assert 0 <= h["resonance"] <= 1 and 0 <= h["reach"] <= 1 and 0 <= h["quiz_accuracy_rate"] <= 1


def test_ranges_and_driver_character(data):
    t = [r["target_sonnet_score"] for r in data["train"]]
    assert 0.0 <= min(t) and max(t) <= 1.0 and 0.4 < sum(t) / len(t) < 0.7
    by = {}
    for r in data["train"]:
        by.setdefault(r["driver_model"], []).append(r["target_sonnet_score"])
    mean = {k: sum(v) / len(v) for k, v in by.items()}
    assert mean["sonnet_score_api"] > mean["gemini_candy_flash"] > 0 and mean["sonnet_score_api"] > mean["bold_baseline"]
    assert {r["instrument_mode"] for r in data["train"]} == {"OCARINA", "HARP"}
    for r in data["train"]:
        lo, hi = (55, 440) if r["instrument_mode"] == "OCARINA" else (110, 880)
        assert lo - 0.01 <= r["tune_hz"] <= hi + 0.01 and 440 <= r["qd_wavelength_nm"] <= 610


def test_rmse_metric(data):
    sol = data["solution"]
    perfect = [dict(row_id=r["row_id"], target_sonnet_score=r["target_sonnet_score"]) for r in sol]
    assert S.rmse(sol, perfect) == 0.0
    const = [dict(row_id=r["row_id"], target_sonnet_score=0.5) for r in sol]
    assert 0.1 < S.rmse(sol, const) < 0.4 and S.rmse(sol, const, "Public") != S.rmse(sol, const, "Private")
    with pytest.raises(ValueError, match="missing"):
        S.rmse(sol, perfect[1:])
    with pytest.raises(ValueError, match="duplicate"):
        S.rmse(sol, perfect + perfect[:1])
    for bad in (1.5, -0.1, float("nan"), True, "0.5"):
        with pytest.raises(ValueError):
            S.rmse(sol, [dict(perfect[0], target_sonnet_score=bad)] + perfect[1:])


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, REPO / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_baselines_and_kaggle_metric_agree_with_the_package(data):
    pd = pytest.importorskip("pandas")
    np = pytest.importorskip("numpy")
    B, M = _load("sd_baseline", "kaggle/sonnet_drive/baseline.py"), _load("sd_metric", "kaggle/sonnet_drive/metric.py")
    tr, te, sol = pd.DataFrame(data["train"]), pd.DataFrame(data["test"]), pd.DataFrame(data["solution"])
    scores = {}
    for m in ("group", "physics"):
        sub = pd.DataFrame({"row_id": te["row_id"], "target_sonnet_score": B.fit_predict(tr, te, m)})
        scores[m] = M.rmse_score(sol, sub, "row_id")
        assert scores[m] == pytest.approx(S.rmse(data["solution"], sub.to_dict("records")), abs=1e-9)
    const = pd.DataFrame({"row_id": te["row_id"], "target_sonnet_score": tr["target_sonnet_score"].mean()})
    scores["const"] = M.rmse_score(sol, const, "row_id")
    assert scores["physics"] < scores["group"] < scores["const"]
    assert scores["physics"] < 0.75 * scores["group"]                      # the formulas explain a real part of the score
    with pytest.raises(M.ParticipantVisibleError):
        M.rmse_score(sol, const.iloc[1:], "row_id")
    with pytest.raises(M.ParticipantVisibleError):
        M.rmse_score(sol, const.assign(target_sonnet_score=2.0), "row_id")
    try:
        import lightgbm  # noqa: F401
    except ImportError:
        return
    sub = pd.DataFrame({"row_id": te["row_id"], "target_sonnet_score": B.fit_predict(tr, te, "lightgbm")})
    assert M.rmse_score(sol, sub, "row_id") < scores["group"]


def test_quiz_contest_files_and_metrics():
    with pytest.raises(ValueError):
        Q.competition("short")
    c = Q.competition("contest-salt-1", 20)
    assert c == Q.competition("contest-salt-1", 20) and c != Q.competition("contest-salt-2", 20)
    assert len(c["questions"]) == len(c["solution"]) == len(c["sample_submission"]) == 100
    assert len({r["prompt"] for r in c["questions"]}) == 100
    assert "answer" not in c["questions"][0] and set(c["questions"][0]) == set(Q.CONTEST_COLUMNS)
    assert {"answer", "Usage", "kind", "difficulty", "tol"} <= set(c["solution"][0])
    sol = c["solution"]
    perfect = [dict(id=r["id"], answer=r["answer"]) for r in sol]
    assert Q.contest_score(sol, perfect) == 1.0 and Q.contest_score(sol, perfect, "Public") == 1.0
    half = [dict(id=r["id"], answer=r["answer"] if i % 2 else "") for i, r in enumerate(sol)]
    assert 0.2 < Q.contest_score(sol, half) < 0.5 and Q.contest_score(sol, c["sample_submission"]) < 0.05
    blank = [dict(id=r["id"], answer="") for r in sol]
    assert Q.contest_score(sol, blank) == 0.0
    with pytest.raises(ValueError):
        Q.contest_score(sol, perfect + [dict(id="X-00", answer=1)])
    with pytest.raises(ValueError):
        Q.contest_score(sol, perfect + perfect[:1])
    # a streak matters: the same number of right answers, spread out, scores less than a run of them
    run = [dict(id=r["id"], answer=r["answer"] if i < 50 else "") for i, r in enumerate(sol)]
    spread = [dict(id=r["id"], answer=r["answer"] if i % 2 == 0 else "") for i, r in enumerate(sol)]
    assert Q.contest_score(sol, run) > Q.contest_score(sol, spread)
    # the public practice bank is untouched by salts
    assert Q.bank() == Q.bank(24, "")
    # the Kaggle metric file gives the same numbers
    pd = pytest.importorskip("pandas")
    M = _load("sd_metric2", "kaggle/sonnet_drive/metric.py")
    s, sub = pd.DataFrame(sol), pd.DataFrame(half)
    assert M.quiz_score(s, sub, "id") == Q.contest_score(sol, half)
    assert M.quiz_score(s, pd.DataFrame(perfect), "id") == 1.0


def test_cli_writes_the_files(tmp_path):
    from ppc_sdk.cli import main
    assert main(["drive", "generate", "--out", str(tmp_path / "b"), "--drives", "8", "--steps", "4"]) == 0
    names = sorted(p.name for p in (tmp_path / "b").iterdir())
    assert names == ["sample_submission.csv", "solution.csv", "test.csv", "train.csv"]        # no hidden values by default
    rows = list(csv.DictReader(io.StringIO((tmp_path / "b" / "test.csv").read_text())))
    assert len(rows) == 2 * 4 * 4
    with pytest.raises(SystemExit):
        main(["drive", "quiz", "--out", str(tmp_path / "a")])                                  # a salt is required
    assert main(["drive", "quiz", "--out", str(tmp_path / "a"), "--salt", "contest-salt-1"]) == 0
    assert sorted(p.name for p in (tmp_path / "a").iterdir()) == ["questions.csv", "sample_submission.csv", "solution.csv"]


def test_neutral_driver_labels():
    rows = S.generate(8017, 8, 4, neutral=True)
    names = {r["driver_model"] for part in ("train", "test") for r in rows[part]}
    assert names == {"driver_a", "driver_b", "driver_c", "driver_d"}
