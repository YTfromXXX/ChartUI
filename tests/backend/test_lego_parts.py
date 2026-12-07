import importlib.util
from pathlib import Path

from ppc_sdk import sigma2

spec = importlib.util.spec_from_file_location("parts", Path(__file__).parents[2] / "kaggle/lego_circuit/parts.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)


def test_sign_verify_replay_expiry_tamper():
    k = sigma2.key_from_mnemonic(sigma2.new_mnemonic())
    s = P.sign_part(k, "plate_1x2", b"\x01\x02\x03\x04\x05\x06", "n1", 10)
    assert P.verify_part(s, 12, "n1") == "ok"
    assert P.verify_part(s, 12, "n2") == "replay"
    assert P.verify_part(s, 99, "n1") == "expired"
    s["rec"]["role"] = "wire"
    assert P.verify_part(s, 12, "n1") == "bad-signature"
