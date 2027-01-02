import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_venetian_solitaire_ledger_balances_and_claims_nothing_verified():
    spec = importlib.util.spec_from_file_location("research_ledger", ROOT / "tools/research_ledger.py")
    rl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rl)
    led = json.loads((ROOT / "nurse_station/docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
    r = rl.check(led)
    assert r == {"claims": 101, "sources": 178, "verified": 0, "gaps": 15, "opened": 0}
