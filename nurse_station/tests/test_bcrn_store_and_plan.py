import hashlib
import importlib.util
import json
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
PKG = NS / "ios/BcrnStore"
SW = (PKG / "Tests/BcrnStoreTests/BcrnStoreTests.swift").read_text(encoding="utf-8")
SOURCES = {p.name: p.read_text(encoding="utf-8") for p in (PKG / "Sources/BcrnStore").glob("*.swift")}
P = json.loads((NS / "play/gcp_signer_plan.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
SAMPLE = b"BCRN_File sample (game only)"


def _py_sha_n():
    sp = importlib.util.spec_from_file_location("sha_n_plan", NS / "deck/sha_n_plan.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m.sha_n


def _hx(v, n):
    return format(v, "0%dx" % (2 * ((n + 7) // 8)))


def test_the_swift_test_vectors_are_the_python_values():
    sha = _py_sha_n()
    assert hashlib.shake_256(b"").digest(64).hex() in SW and hashlib.shake_256(b"abc").digest(200).hex() in SW
    assert hashlib.shake_256(bytes(range(256)) * 2).digest(32).hex() in SW
    for data, n in ((b"", 72), (b"x", 4), (b"x", 1), (b"abc", 512), (SAMPLE, 350)):
        assert '"%s"' % _hx(sha(data, n), n) in SW
    fp = sha(SAMPLE, 350)
    tag = sha(b"SHA-356-tag\x00" + fp.to_bytes(44, "big"), 6)
    c = (fp << 6) | tag
    empty = sha(b"", 350)
    ce = (empty << 6) | sha(b"SHA-356-tag\x00" + empty.to_bytes(44, "big"), 6)
    assert format(c, "089x") in SW and format(ce, "089x") in SW and "Int(Sha356.unpack(bytes)!.tag), %d)" % tag in SW
    tag_of = lambda v: sha(b"SHA-356-tag\x00" + (v >> 6).to_bytes(44, "big"), 6)
    caught = sum(1 for i in range(356) if (c ^ (1 << i)) & 63 != tag_of(c ^ (1 << i)))
    assert "XCTAssertEqual(caught, %d)" % caught in SW and caught == 351


def test_the_container_in_the_spec_and_the_swift_vector_agree():
    g = json.loads((NS / "play/bcrn_game.json").read_text(encoding="utf-8"))
    assert g["fingerprint"]["container"]["container_hex"] in SW


def test_the_package_has_no_network_key_signing_or_third_party_code():
    allsrc = "\n".join(SOURCES.values())
    assert set(SOURCES) == {"Keccak.swift", "Sha356.swift", "ShotResults.swift", "SignedFile.swift", "ResultStore.swift"}
    assert not re.search(r"URLSession|URLRequest|NWConnection|socket|http://|https://|getenv|ProcessInfo|Keychain|SecKey|\.signature\(|privateKey|PrivateKey|\.sign\(", allsrc)
    assert "Curve25519.Signing.PublicKey" in allsrc and "isValidSignature" in allsrc                       # verify only
    pkg = (PKG / "Package.swift").read_text(encoding="utf-8")
    assert ".package(" not in pkg and "dependencies: []" not in pkg and "swift-tools-version:5.9" in pkg
    assert "completeFileProtection" in SOURCES["ResultStore.swift"] and ".atomic" in SOURCES["ResultStore.swift"]
    assert (PKG / ".gitignore").read_text().startswith(".build/") and not (PKG / ".build").exists()        # the build folder is never committed


def test_the_signed_message_format_matches_the_python_tool():
    py = (NS / "deck/sign_measured_file.py").read_text(encoding="utf-8")
    assert 'PREFIX = b"signed-file/1\\x00"' in py and 'Array("signed-file/1".utf8) + [0] + digest' in SOURCES["SignedFile.swift"]
    assert "signed-file/1" in SOURCES["SignedFile.swift"] and "signature_b64" in SOURCES["SignedFile.swift"] and "public_key_b64" in SOURCES["SignedFile.swift"]


def test_swift_and_python_check_messages_are_the_same_words():
    py = (NS / "deck/b_schedule.py").read_text(encoding="utf-8")
    for phrase in ("no counts", "counts must map 12-bit strings to non-negative integers", "elapsed_s must be a non-negative number", "index mismatch", "not a b-results/1 document", "counts add up to", "scheduled"):
        assert phrase in py and phrase in SOURCES["ShotResults.swift"]


def test_the_trial_figures_are_the_owners_and_the_arithmetic_is_right():
    t = P["gcp_trial_as_shown"]
    assert (t["credit_yen"], t["used_yen"], t["expires"], t["days_left_from_2_jan"], t["project_name"], t["project_id_written_here"]) == (47762, 0, "2027-03-06", 63, "sonnet-browser", False)
    assert t["yen_per_usd_implied_if_300_usd"] == 159.2 and "not an exchange-rate guarantee" in t["implied_rate_note"]
    e = P["as_budget_parameters"]["effect_on_other_plans"]
    assert (e["ionq_reading_b_yen_at_implied_rate"], e["ionq_reading_a_yen_at_implied_rate"], e["ionq_reading_a_within_30000_yen"]) == (2324, 29070, True) and "does not pay AWS" in e["note"]
    assert P["as_budget_parameters"]["alert_yen"] == [1500, 2700, 3000] and "no payment is taken by Claude" in " ".join(P["as_budget_parameters"]["rules"])
    assert "NOT verified" in P["note"] and "Claude has no access to any cloud account" in P["note"]


def test_the_plan_declines_hidden_signing_authority_and_crypto_update_and_invents_no_coordinates():
    w = P["what_was_not_built"]
    assert len(w) == 2 and "holders sign, Claude never signs and Luna-6 cannot sign" in w[0]["why_not"] and "OPEN signer registry" in w[0]["instead"] and "public keys only" in w[0]["instead"] and "AIs may draft, check and verify; they never hold a key" in w[0]["instead"]
    assert "in-game card" in w[1]["why_not"] and "not a token" in w[1]["why_not"]
    assert P["sigma_coordinate_space"]["status"] == "open" and "no coordinates were invented" in P["sigma_coordinate_space"]["not_done"]
    assert P["statuses"]["signer_registry"] == "not started" and P["statuses"]["signing"] == "holder only"
    assert "not compiled here" in json.dumps(P["swift_package"]).replace("_", " ") and "CryptoKit" in P["swift_package"]["not_compiled_here"]
    txt = json.dumps(P, ensure_ascii=False)
    for pat in ("AKIA", "@gmail", "@icloud", "BEGIN ", "sk-", "AIza", "-516816", "516816"):
        assert pat not in txt


def test_the_paper_records_the_swift_package_the_trial_and_what_was_declined():
    for need in ("gcp_signer_plan.json", "BcrnStore", "47,762 円", "2027 年 3 月 6 日", "隠し場所", "公開の署名者名簿", "シグマ座標"):
        assert need in PAPER
