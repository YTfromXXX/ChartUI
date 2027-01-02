import importlib.util
import json
import pathlib
import subprocess
import sys
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(name, rel):
    sp = importlib.util.spec_from_file_location(name, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


tsp = _load("two_shot_plan", "deck/two_shot_plan.py")
D = json.loads((NS / "play/two_shot_plan.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_the_committed_plan_is_what_the_builder_produces():
    assert D == tsp.build()


def test_two_tasks_one_per_machine_with_the_cards_from_the_names_and_existing_card_files():
    sha = tsp._sha_n()
    assert [(m["name"], m["card"]) for m in D["machines"]] == [("tleibniz_OS", 14), ("lenia_OS", 1)]
    for m in D["machines"]:
        assert m["card"] == sha(m["name"].encode("utf-8"), 4) and (NS / m["card_file"]).exists()
    assert [(m["qubits_as_told"], m["tiling_tasks_of_12"]) for m in D["machines"]] == [(756, 63), (744, 62)] and 756 == 63 * 12 and 744 == 62 * 12
    assert all(s["tasks"] == 2 for s in D["scenarios"])


def test_the_cost_arithmetic_and_the_budget_flags():
    assert tsp.cost_usd(2, 100, 0.3, 0.00145) == 0.89 and tsp.cost_usd(2, 10, 0.3, 0.00145) == 0.629 and tsp.cost_usd(2, 100, 0.3, 0.08) == 16.6
    by = {(s["device"], s["shots_per_task"]): s for s in D["scenarios"]}
    g = by[("IQM Garnet (20 qubits)", 100)]
    assert g["usd"] == 0.89 and g["yen_at_assumed_rate"] == 134 and g["within_several_hundred_yen"] and g["within_30000_yen"]
    f = by[("IonQ Forte", 100)]
    assert f["usd"] == 16.6 and f["yen_at_assumed_rate"] == 2490 and not f["within_several_hundred_yen"] and f["within_30000_yen"]
    assert all(s["within_30000_yen"] for s in D["scenarios"])
    assert [x["tasks"] for x in D["full_tiling_on_garnet"]] == [63, 62] and [x["usd"] for x in D["full_tiling_on_garnet"]] == [28.035, 27.59] and all(x["yen_at_assumed_rate"] < 30000 for x in D["full_tiling_on_garnet"])


def test_the_plan_is_honest_about_aws_credits_and_the_duration():
    assert D["statuses"]["aws_run"].startswith("not started") and D["statuses"]["signing"].startswith("not started") and D["isProvisional"] is True
    assert "does not pay AWS" in D["credits"] and "Apollo" in D["credits"]
    assert "cannot be set" in D["reading"]["shot_duration"] and "not one connected circuit" in D["reading"]["machines_are_tilings"]
    assert "Claude has no AWS access" in D["note"]
    card = "\n".join(D["run_card_owner_side"])
    assert "--i-accept-cost" in card and "--max-usd" in card and "spending limit" in card and "chair does not sign" in card and "local simulator" in card
    assert "--device-arn <the ARN from the console>" in card                                   # no ARN, key, account number or address is written here


@pytest.mark.parametrize("pat", ["AKIA", "aws_secret", "@gmail", "@icloud", "BEGIN ", "arn:aws:braket", "account-id", "sk-"])
def test_no_key_account_or_address_is_in_the_plan_or_the_tool(pat):
    for t in (json.dumps(D), (NS / "deck/sign_measured_file.py").read_text(encoding="utf-8")):
        assert pat not in t


def test_the_paper_records_the_plan_the_credit_caveat_and_the_signing_tool():
    for need in ("two_shot_plan.json", "約 0.89 ドル", "約 2,490 円", "50 ドルのクレジットは、AWS の料金には使えない", "私は AWS に接続できず", "sign_measured_file.py", "公開鍵を別の経路"):
        assert need in PAPER


crypto = pytest.importorskip("cryptography")


@pytest.fixture()
def sig(tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    tool = _load("sign_measured_file", "deck/sign_measured_file.py")
    key = ed25519.Ed25519PrivateKey.generate()                                                  # a throwaway key created inside the test
    (tmp_path / "k").write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.OpenSSH, serialization.NoEncryption()))
    f = tmp_path / "measured.json"
    f.write_text('{"counts":{"000000000000":100}}\n')
    return tool, key, tmp_path, f


def _cli(*a):
    r = subprocess.run([sys.executable, str(NS / "deck/sign_measured_file.py"), *a], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_sign_and_verify_round_trip_tamper_wrong_key_and_the_key_is_never_printed(sig):
    tool, key, tmp, f = sig
    code, out = _cli("pubkey", "--key", str(tmp / "k"))
    pub = out.strip()
    assert code == 0 and pub == tool.public_b64(key)
    code, out = _cli("sign", "--key", str(tmp / "k"), "--file", str(f))
    assert code == 0 and "signed" in out and "PRIVATE" not in out
    doc = json.loads((tmp / "measured.json.sig.json").read_text())
    assert doc["signed_by_claude"] is False and doc["format"] == "signed-file/1"
    assert "PRIVATE" not in json.dumps(doc) and "OPENSSH" not in json.dumps(doc)
    assert _cli("verify", "--file", str(f), "--sig", str(tmp / "measured.json.sig.json"), "--public-key", pub) == (0, "OK: valid\n")
    code, out = _cli("verify", "--file", str(f), "--sig", str(tmp / "measured.json.sig.json"))
    assert code == 0 and "another channel" in out                                                # without the holder's key the result says it proves little
    g = tmp / "changed.json"
    g.write_text('{"counts":{"000000000001":100}}\n')
    assert _cli("verify", "--file", str(g), "--sig", str(tmp / "measured.json.sig.json"), "--public-key", pub)[0] == 1
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    import base64
    other = base64.b64encode(ed25519.Ed25519PrivateKey.generate().public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
    code, out = _cli("verify", "--file", str(f), "--sig", str(tmp / "measured.json.sig.json"), "--public-key", other)
    assert code == 1 and "does not match" in out
    bad = dict(doc, signature_b64="AAAA")
    assert tool.verify_file(str(f), bad, pub)[0] is False and tool.verify_file(str(f), {"format": "x"}, pub)[0] is False


def test_the_signed_message_is_bound_to_its_purpose(sig):
    tool, key, tmp, f = sig
    digest = tool.file_sha256(f)
    plain = key.sign(digest)                                                                     # a signature over the bare digest is not accepted
    import base64
    doc = dict(tool.sign_file(str(f), key), signature_b64=base64.b64encode(plain).decode())
    assert tool.verify_file(str(f), doc, tool.public_b64(key)) == (False, "the signature does not match")
    assert tool.verify_file(str(f), tool.sign_file(str(f), key), tool.public_b64(key))[0] is True


def test_a_missing_or_non_ed25519_key_is_a_plain_error_without_a_traceback(sig, tmp_path):
    tool, key, tmp, f = sig
    (tmp / "junk").write_text("not a key")
    code, out = _cli("sign", "--key", str(tmp / "junk"), "--file", str(f))
    assert code == 2 and "error:" in out and "Traceback" not in out
