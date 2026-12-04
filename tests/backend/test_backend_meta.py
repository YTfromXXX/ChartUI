"""Published qubit counts and game-loop overrides for the backend bands."""

import pytest

import cure_initial as ci


@pytest.fixture(autouse=True)
def _tokens(monkeypatch):
    monkeypatch.setenv("CURE_API_TOKENS", "test-token")


class TestPublishedQubits:
    @pytest.mark.parametrize("backend,processor,qubits", [
        ("ibm_marrakesh", "Heron r2", 156),
        ("ibm_sherbrooke", "Eagle r3", 127),
        ("ibm_brisbane", "Eagle r3", 127),
        ("ibm_kyoto", "Eagle r3", 127),
    ])
    def test_table(self, backend, processor, qubits):
        meta = ci._BACKEND_META[backend]
        assert (meta["processor"], meta["qubits"]) == (processor, qubits)

    def test_kyoto_band_reports_127(self):
        out = ci._q_to_sig_parts(0.3)
        assert out["backend"] == "ibm_kyoto"
        assert (out["processor"], out["qubits"]) == ("Eagle r3", 127)


class TestQubitOverride:
    def test_game_value_kept_separately(self):
        r = ci._qubit_override("ibm_kyoto", 156)
        assert r == {"qubits": 127, "game_qubits": 156, "qubits_override": True}

    def test_matching_or_missing_value_is_no_override(self):
        assert ci._qubit_override("ibm_kyoto", 127)["qubits_override"] is False
        assert ci._qubit_override("ibm_kyoto", None)["game_qubits"] is None

    def test_rejects_non_positive(self):
        with pytest.raises(ValueError):
            ci._qubit_override("ibm_kyoto", 0)
