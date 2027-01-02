import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
DOC = (NS / "docs/aws_next_steps.md").read_text(encoding="utf-8")
RUNNER = NS / "deck/braket_runner_template.py"
SRC = RUNNER.read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
PLAN = json.loads((NS / "play/aws_plan.json").read_text(encoding="utf-8"))
TWO = json.loads((NS / "play/two_shot_plan.json").read_text(encoding="utf-8"))


def cmds():
    return re.findall(r"^python deck/(\S+\.py) (.*)$", DOC, re.M)


def test_the_cost_in_the_guide_is_recomputed_from_the_recorded_rates():
    r = PLAN["rates_reported_usd"]
    one = r["per_task_usd"] + 100 * r["per_shot_usd_reported"]["IQM Emerald (54 qubits)"]
    assert round(one, 4) == 0.46 and round(2 * one, 2) == 0.92 and round(one * 159.2) == 73
    assert round(2 * one * 159.2) == 146 and round(2 * one * 150) == 138
    assert "2 依頼で約 0.92 ドル**" in DOC and "**約 146 円**(150 円なら約 138 円)" in DOC and "0.46 ドル(約 73 円)" in DOC and "0.30 ドル + 100 ショット × 0.0016 ドル" in DOC
    sc = [s for s in TWO["scenarios"] if s["device"].startswith("IQM Emerald") and s["shots_per_task"] == 100][0]
    assert sc["usd"] == 0.92 and sc["yen_at_assumed_rate"] == 138                                                          # the same 0.92 USD / 138 yen as in the earlier plan (at 150 yen per USD)


def test_every_command_in_the_guide_uses_only_flags_the_runner_really_has():
    help_text = subprocess.run([sys.executable, str(RUNNER), "--help"], capture_output=True, text=True).stdout
    flags = set(re.findall(r"--[a-z-]+", help_text))
    assert {"--card", "--shots", "--device-arn", "--per-shot-usd", "--max-usd", "--i-accept-cost", "--tag", "--out-dir"} <= flags
    used = [c for c in cmds() if c[0] == "braket_runner_template.py"]
    assert len(used) == 3
    for _, args in used:
        assert set(re.findall(r"--[a-z-]+", args)) <= flags
    sim, flower, snake = [a for _, a in used]
    assert "--device-arn" not in sim and "--tag sim" in sim
    for a, tag in ((flower, "flower"), (snake, "snake")):
        assert f"--tag {tag}" in a and "--card 1" in a and "--max-usd 1" in a and "--i-accept-cost" in a and "--per-shot-usd 0.0016" in a and "--shots 100" in a
    assert PLAN["rates_reported_usd"]["per_shot_usd_reported"]["IQM Emerald (54 qubits)"] == 0.0016
    sign = [a for s, a in cmds() if s == "sign_measured_file.py"]
    assert len(sign) == 1 and sign[0].startswith("sign --key") and "--file ~/bcrn_out/qcard12_01.flower.measured.json" in sign[0]


def test_the_guide_is_simple_honest_and_keeps_secrets_out():
    assert re.findall(r"^## (\d)\.", DOC, re.M) == [str(i) for i in range(1, 8)]
    for need in ("あなたの端末で、あなたが行う", "私は AWS に接続できず、何も実行していません", "未確認", "助言ではありません", "ルートユーザーに多要素認証", "予算の警告", "装置ごとの支出の上限", "鍵のファイルは作らない", "署名するのは、**あなた**です(私は署名しません)", "0.03 秒は設定できない", "そこで止めてよい。急がない"):
        assert need in DOC
    for pat in ("AKIA", "aws_secret", "@gmail", "@icloud", "BEGIN ", "arn:aws:braket:", "account-id", "sk-"):
        assert pat not in DOC
    assert "<Emerald の ARN>" in DOC                                                                                  # a placeholder, never a real ARN


def test_the_runner_checks_the_output_name_before_anything_can_be_sent_and_never_overwrites():
    assert SRC.index("already exists") < SRC.index("from braket.aws import AwsDevice") and SRC.index("out.exists()") < SRC.index("circ = build(a.card)")
    assert SRC.index("est > a.max_usd") < SRC.index("circ = build(a.card)") < SRC.index("from braket.aws import AwsDevice")      # the cost guards run before the circuit is even built
    assert "[A-Za-z0-9_-]{1,20}" in SRC and "written once" in SRC and "never overwritten" in SRC
    assert SRC.count("out.write_text(") == 1 and "while out.exists()" in SRC                                          # a late collision gets a new name; the result is never lost
    assert TWO["run_card_owner_side"][3].count("--tag") == 1 and "--i-accept-cost" in TWO["run_card_owner_side"][3] and "--device-arn <the ARN from the console>" in TWO["run_card_owner_side"][3]


def run(args):
    return subprocess.run([sys.executable, str(RUNNER)] + args, capture_output=True, text=True, timeout=120)


def test_bad_arguments_stop_before_doing_anything(tmp_path):
    r = run(["--card", "1", "--tag", "a b", "--out-dir", str(tmp_path)])
    assert r.returncode != 0 and "--tag must be 1 to 20" in (r.stderr + r.stdout)
    r = run(["--card", "1", "--tag", "x", "--out-dir", str(tmp_path / "missing")])
    assert r.returncode != 0 and "does not exist; nothing was run" in (r.stderr + r.stdout)
    r = run(["--card", "99"])
    assert r.returncode != 0 and "card must be 0..15" in (r.stderr + r.stdout)
    (tmp_path / "qcard12_01.taken.measured.json").write_text("{}")
    r = run(["--card", "1", "--tag", "taken", "--out-dir", str(tmp_path)])
    assert r.returncode != 0 and "already exists" in (r.stderr + r.stdout) and "nothing was run" in (r.stderr + r.stdout)
    assert (tmp_path / "qcard12_01.taken.measured.json").read_text() == "{}"                                           # untouched
    r = run(["--card", "1", "--device-arn", "arn-placeholder", "--tag", "t", "--out-dir", str(tmp_path)])
    assert r.returncode != 0 and "pass --per-shot-usd, --max-usd and --i-accept-cost" in (r.stderr + r.stdout)        # an AWS run without the cost guards is refused
    r = run(["--card", "1", "--device-arn", "arn-placeholder", "--tag", "t", "--out-dir", str(tmp_path), "--per-shot-usd", "0.0016", "--max-usd", "0.4", "--i-accept-cost"])
    assert r.returncode != 0 and "above --max-usd" in (r.stderr + r.stdout) and "nothing was sent" in (r.stderr + r.stdout)
    assert not list(tmp_path.glob("*.t.measured.json"))


@pytest.mark.skipif(importlib.util.find_spec("braket") is None, reason="the Braket SDK is not installed")
def test_two_tasks_on_one_card_keep_two_results_on_the_local_simulator(tmp_path):
    a = run(["--card", "1", "--tag", "flower", "--out-dir", str(tmp_path)])
    b = run(["--card", "1", "--tag", "snake", "--out-dir", str(tmp_path)])
    assert a.returncode == 0 and b.returncode == 0
    again = run(["--card", "1", "--tag", "flower", "--out-dir", str(tmp_path)])
    assert again.returncode != 0 and "already exists" in (again.stderr + again.stdout)
    names = sorted(p.name for p in tmp_path.glob("*.json"))
    assert names == ["qcard12_01.flower.measured.json", "qcard12_01.snake.measured.json"]
    for n in names:
        d = json.loads((tmp_path / n).read_text(encoding="utf-8"))
        assert d["measured"]["device"] == "local-simulator" and d["measured"]["shots"] == 100 and sum(d["measured"]["counts"].values()) == 100 and d["signature"] == {"ed25519_holder": None, "signed_by_claude": False}
        assert all(re.fullmatch(r"[01]{12}", k) for k in d["measured"]["counts"])
    assert not list((NS / "play/qcard12").glob("*.measured.json"))                                                    # the repository's card files are untouched


def test_paper_records_the_guide_and_the_overwrite_fix():
    for need in ("aws_next_steps", "上書き", "--tag", "かんたん"):
        assert need in PAPER
