"""Pop Pass login: tickets, entry URLs and the many-URL simulation."""

import json
import time
from pathlib import Path

import pytest

from ppc_sdk import cli, inputs
from ppc_sdk import passlogin as P

SAMPLE = Path(inputs.__file__).parent / "data" / "inputs" / "sample_input.json"
NOW = 1_800_000_000
SECRET = b"x" * 32


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("CURE_API_TOKENS", raising=False)
    monkeypatch.delenv(P.SECRET_ENV, raising=False)
    monkeypatch.delenv(P.HOSTS_ENV, raising=False)


@pytest.fixture
def doc():
    return inputs.load(SAMPLE)


class TestTickets:
    def test_issue_one_per_seat_public_values_only(self, doc):
        out = P.issue(doc, "iqpar", SECRET, NOW)
        assert [t["seat"] for t in out] == ["A", "B", "C", "D"]
        for t in out:
            payload = P.decode(t["ticket"], SECRET)
            assert set(payload) == {"v", "round", "seat", "backend", "kind", "ch", "iat", "exp", "nonce"}
        assert "156" not in json.dumps([P.decode(t["ticket"], SECRET) for t in out])  # kyoto's game value

    def test_wrong_secret_and_tamper_fail(self, doc):
        t = P.issue(doc, "iqpar", SECRET, NOW)[0]["ticket"]
        with pytest.raises(P.TicketError, match="bad signature"):
            P.decode(t, b"y" * 32)
        with pytest.raises(P.TicketError, match="bad signature"):
            P.decode(P._retamper(t, backend="ibm_kyoto"), SECRET)
        with pytest.raises(P.TicketError, match="malformed"):
            P.decode("no-dot", SECRET)

    def test_unknown_channel_refused(self, doc):
        with pytest.raises(P.TicketError):
            P.issue(doc, "billboard", SECRET, NOW)


class TestAdmit:
    def url(self, doc, **kw):
        t = P.issue(doc, "poppass", SECRET, NOW)[0]["ticket"]
        return P.entry_url(t, kw.pop("src", "poppass"), **kw)

    def test_first_entry_then_replay(self, doc):
        spent, u = set(), self.url(doc)
        a = P.admit(u, SECRET, NOW, spent)
        assert (a.ok, a.seat, a.table, a.mode, a.start) == (True, "A", "東", "play", "seat_board")
        assert P.admit(u, SECRET, NOW, spent).reason == "already used"

    @pytest.mark.parametrize("nxt", ["https://evil.example/", "//evil.example", "javascript:x", "/\\evil", "evil", "/a\nb"])
    def test_next_never_leaves_the_game(self, doc, nxt):
        a = P.admit(self.url(doc, next_path=nxt), SECRET, NOW, set())
        assert a.ok and a.next == "/" and "next reset to /" in a.flags

    def test_hosts(self, doc, monkeypatch):
        assert not P.admit(self.url(doc, host="evil.example"), SECRET, NOW, set()).ok
        assert P.admit(self.url(doc, host="localhost").replace("https", "http"), SECRET, NOW, set()).ok
        monkeypatch.setenv(P.HOSTS_ENV, "game.example.org")
        assert P.admit(self.url(doc, host="game.example.org"), SECRET, NOW, set()).ok
        assert not P.admit(self.url(doc), SECRET, NOW, set()).ok

    def test_referrer_is_a_hint_not_proof(self, doc):
        a = P.admit(self.url(doc, src="kaggle"), SECRET, NOW, set(), referrer="https://www.kaggle.com/code/other/x")
        assert a.ok and a.start == "notebook_replay" and "foreign referrer" in a.flags

    def test_time_window(self, doc):
        u = self.url(doc)
        assert P.admit(u, SECRET, NOW + P.TTL, set()).reason == "expired"
        assert P.admit(u, SECRET, NOW - 3600, set()).reason == "not yet valid"

    def test_long_url(self, doc):
        assert P.admit(self.url(doc) + "&utm_x=" + "a" * 3000, SECRET, NOW, set()).reason == "url too long"


class TestSimulation:
    def test_expected_outcomes(self, doc):
        rows = {r["case"]: r for r in P.simulate(doc, NOW)}
        assert len(rows) == 19
        ok = {k for k, r in rows.items() if r["ok"]}
        assert ok == {"IQ Par ad QR", "Pop Pass ticket board", "Campaign page (artifact)", "Kaggle notebook output",
                      "Open redirect via next", "Protocol-relative next", "Safe in-game next",
                      "src says campaign, came from Kaggle", "Another account's notebook",
                      "Extra game_qubits param", "Memorial (retired) seat"}
        assert all(r["next"] == "/" or r["next"].startswith("/round") for r in rows.values())
        assert rows["Memorial (retired) seat"]["mode"] == "view"
        assert [rows[k]["table"] for k in ("IQ Par ad QR", "Pop Pass ticket board",
                                           "Campaign page (artifact)", "Kaggle notebook output")] == list("東南西北")

    def test_cli(self, capsys, monkeypatch):
        assert cli.main(["pass-login", "simulate", "--json"]) == 0
        assert len(json.loads(capsys.readouterr().out)) == 19
        assert cli.main(["pass-login", "issue"]) == 2  # no secret set
        monkeypatch.setenv(P.SECRET_ENV, "s" * 40)
        assert cli.main(["pass-login", "issue", "--channel", "kaggle"]) == 0
        out = capsys.readouterr().out
        assert out.count("https://play.example.test/play?t=") == 4 and "src=kaggle" in out
