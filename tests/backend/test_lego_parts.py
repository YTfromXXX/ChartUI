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


def test_frame_roundtrip_and_check():
    f = P.frame_pack("CRYPTO", "CUT_THROUGH", 4242, coord=7)
    assert len(f) == 6
    r = P.frame_unpack(f, coord=7)
    assert (r["lane"], r["phase"], r["intensity"], r["check_ok"]) == ("CRYPTO", "CUT_THROUGH", 4242, True)
    assert not P.frame_unpack(f, coord=8)["check_ok"]
    bad = bytes([f[0] ^ 1]) + f[1:]
    assert not P.frame_unpack(bad, coord=7)["check_ok"]


def test_document_authorship():
    k = sigma2.key_from_mnemonic(sigma2.new_mnemonic())
    s = P.sign_document(k, b"paper v1", "Draft")
    assert P.verify_document(s, b"paper v1")
    assert not P.verify_document(s, b"paper v2")


def test_hole_frames_are_valid_and_page_is_built():
    spec2 = importlib.util.spec_from_file_location("mh", Path(__file__).parents[2] / "kaggle/lego_circuit/make_hole.py")
    M = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(M)
    fr = M.frames()
    for i, f in enumerate(fr):
        r = P.frame_unpack(bytes.fromhex(f["hex"]), coord=i % 256)
        assert r["check_ok"] and r["phase"] == f["phase"] and r["lane"] == f["lane"]
    html = (Path(__file__).parents[2] / "kaggle/lego_circuit/frame_hole.html").read_text()
    assert "__FRAMES__" not in html and fr[0]["hex"] in html and "not chain data" in html
