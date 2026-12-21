import json, pytest
import sig2
from sig2 import auth, signing

@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch): monkeypatch.setenv("SIG2_HOME", str(tmp_path))

PW = "correct horse battery"

def test_roundtrip_and_receipt():
    sub = sig2.register("A@Example.com", PW)
    pkg, rec = sig2.authenticate_and_sign("a@example.com", PW, sub.lower().replace("-", " "))
    assert signing.verify(pkg, auth.signing_key()) and "SKULL-SEAL" in rec
    assert pkg["sig72"] in rec.replace("|", "").replace(" ", "").replace("\n", "")
    assert PW not in rec and sub not in rec
    assert set(sig2.sensors.AXES) <= set(pkg["sensors"])

def test_both_factors_required():
    sub = sig2.register("a@example.com", PW)
    for pw, sb in ((PW, "AAAA-AAAA-AAAA"), ("wrong password!!", sub)):
        with pytest.raises(sig2.AuthError): sig2.login("a@example.com", pw, sb)
    with pytest.raises(sig2.AuthError): sig2.login("nobody@example.com", PW, sub)

def test_tamper_and_age():
    sub = sig2.register("a@example.com", PW)
    pkg, _ = sig2.authenticate_and_sign("a@example.com", PW, sub)
    k = auth.signing_key(); assert signing.verify(pkg, k, max_age_s=5)
    bad = json.loads(json.dumps(pkg)); bad["sensors"]["GYRO"]["x"] = 9.0
    assert not signing.verify(bad, k)
    pkg["issued_at_ns"] -= 10 * 10**9
    assert not signing.verify(pkg, k)           # body changed -> sig mismatch too

def test_lockout_after_failures():
    sub = sig2.register("a@example.com", PW)
    for _ in range(auth.MAX_FAILS):
        with pytest.raises(sig2.AuthError): sig2.login("a@example.com", "x" * 14, sub)
    with pytest.raises(sig2.AuthError): sig2.login("a@example.com", PW, sub)   # locked even with right creds

def test_weak_password_and_store_mode(tmp_path):
    with pytest.raises(ValueError): sig2.register("a@example.com", "short")
    sig2.register("a@example.com", PW)
    assert oct((tmp_path / "store.json").stat().st_mode & 0o777) == "0o600"
    assert PW not in (tmp_path / "store.json").read_text()
