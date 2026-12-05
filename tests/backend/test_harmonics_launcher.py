"""W4: string-harmonic geometry (WP-02) and the launcher adapter."""

import json
import math
from pathlib import Path

import pytest

from ppc_sdk import cli
from ppc_sdk import harmonics as H
from ppc_sdk import launcher_adapter as LA
from ppc_sdk import notebook_item as N
from ppc_sdk import passlogin as P
from ppc_sdk.inputs import load
from ppc_sdk.ocarina import phrase

REPO = Path(__file__).resolve().parents[2]
WP = REPO / "docs" / "whitepapers" / "WP-02_harp_pinch_bb84"
NOW = 1_800_000_000


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("CURE_API_TOKENS", raising=False)
    monkeypatch.delenv(P.SECRET_ENV, raising=False)
    monkeypatch.delenv(P.HOSTS_ENV, raising=False)


class TestHarmonics:
    def test_pluck_at_node_silences_mode(self):
        a = H.pluck_amplitudes(600.0, 200.0)       # x = L/3
        assert abs(a[2]) < 1e-12 and abs(a[5]) < 1e-12 and abs(a[0]) > 0

    def test_fifth_fret_fifth_harmonic(self):
        r = H.pinch(3, 5, 97.1)
        assert r["fundamental"] == "C4" and r["n"] == 5 and r["note"] == "E6"
        assert r["audible"] and r["clarity"] > 0.6

    def test_bend_raises_pitch_not_nodes(self):
        plain, bent = H.fretted(3, 7), H.fretted(3, 7, "full")
        assert plain["L_mm"] == bent["L_mm"]
        assert math.isclose(bent["f1"] / plain["f1"], 2 ** (2 / 12), rel_tol=1e-9)

    def test_same_hand_after_fret_move_is_faint(self):
        r = H.pinch(3, 7, 97.1, "full")
        assert r["clarity"] == 1.0 and not r["audible"]      # clarity alone would miss it

    def test_quarter_point_restores(self):
        r = H.pinch(3, 7, 108.2, "full")
        assert r["n"] == 4 and r["note"] == "E6" and r["audible"]

    def test_harp_middle_is_octave(self):
        assert H.harp_harmonic(500.0)["n"] == 2
        s = H.harp_strings()
        assert s[0]["note"] == "C2" and s[0]["colour"] == "red"
        assert all(a["length_mm"] > b["length_mm"] for a, b in zip(s, s[1:]))
        assert {x["colour"] for x in s if x["note"].startswith("F")} == {"black"}

    def test_bb84(self):
        assert H.bb84(4000, 0.0)["qber"] == 0
        assert 0.22 < H.bb84(4000, 1.0)["qber"] < 0.28
        assert H.bb84(500, 0.5, seed=3) == H.bb84(500, 0.5, seed=3)

    def test_committed_numbers_and_figures_match_code(self):
        assert json.loads((WP / "numbers.json").read_text(encoding="utf-8")) == json.loads(json.dumps(H.numbers()))
        fig1 = H.figure_pinch([H.pinch(**c) for c in H.WP02_CASES])
        assert (WP / "figures" / "fig1_pinch.svg").read_text(encoding="utf-8") == fig1
        assert (WP / "figures" / "fig2_harp.svg").read_text(encoding="utf-8") == H.figure_harp(H.harp_strings())

    def test_paper_quotes_table_values(self):
        paper = (WP / "paper.md").read_text(encoding="utf-8")
        for c in H.numbers()["pinch"]:
            assert f"{c['level_db']:.1f}".replace("-", "−") in paper
            assert f"{c['clarity']:.3f}" in paper
        assert "https://www.rurichikaishi.com/" in paper


def _doc():
    return load(str(REPO / "ppc_sdk" / "data" / "inputs" / "sample_input.json"))


@pytest.fixture
def lau(tmp_path):
    secret = b"k" * 32
    return LA.LocalLauncher(tmp_path, secret, clock=lambda: NOW), secret


def _url(secret, i=0):
    t = P.issue(_doc(), "launcher", secret, NOW)[i]
    return P.entry_url(t["ticket"], "launcher", next_path="/carnav")


class TestLauncher:
    def test_full_session(self, lau):
        l, secret = lau
        s = l.launch(_url(secret))
        got = l.handoff(s, N.sample().to_doc(), phrase(40, 3.0, "L1"))
        assert got["entries"] == 6 and set(got["files"]) == {"notebook.json", "score.sntab"}
        m = l.close(s)
        assert m["format"] == LA.FORMAT and m["start"] == "chapter_select" and m["closed_at"] == NOW
        assert json.loads((Path(s.dir) / "manifest.json").read_text(encoding="utf-8"))["files"] == got["files"]

    def test_replay_and_foreign_secret_refused(self, lau):
        l, secret = lau
        url = _url(secret)
        l.launch(url)
        with pytest.raises(LA.LaunchRefused, match="already used"):
            l.launch(url)
        with pytest.raises(LA.LaunchRefused, match="bad signature"):
            l.launch(_url(b"x" * 32, 1))

    def test_broken_notebook_refused(self, lau):
        l, secret = lau
        s = l.launch(_url(secret))
        doc = N.sample().to_doc()
        doc["entries"][2]["event"]["actor"] += "x"
        with pytest.raises(N.NotebookError):
            l.handoff(s, doc, phrase(40, 3.0))
        assert not list(Path(s.dir).iterdir())

    def test_file_changed_after_handoff(self, lau):
        l, secret = lau
        s = l.launch(_url(secret))
        l.handoff(s, N.sample().to_doc(), phrase(40, 3.0))
        (Path(s.dir) / "score.sntab").write_text("SNTAB/1 q=90 4/4\n| q |\n")
        with pytest.raises(LA.LaunchError, match="changed after handoff"):
            l.close(s)

    def test_closed_session_takes_nothing(self, lau):
        l, secret = lau
        s = l.launch(_url(secret))
        l.close(s)
        with pytest.raises(LA.LaunchError, match="closed"):
            l.handoff(s, N.sample().to_doc(), phrase(40, 3.0))

    def test_third_party_refuses_everything(self):
        t = LA.get("some-launcher")
        assert not t.available() and not t.licensed
        for call in (lambda: t.launch("https://x/play"), lambda: t.handoff(None, {}, {}), lambda: t.close(None)):
            with pytest.raises(LA.NotLicensedError):
                call()
        assert list(LA.REGISTRY) == ["local"]

    def test_demo_and_cli(self, tmp_path, capsys):
        r = LA.demo(tmp_path, now=NOW)
        assert r["second_launch"] == "already used" and "third-party" in r["refused"]
        assert cli.main(["adapter", "list"]) == 0
        assert cli.main(["harmonics", "pinch", "--fret", "7", "--bend", "full"]) == 0
        assert "too faint" in capsys.readouterr().out
