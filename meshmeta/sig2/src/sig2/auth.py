"""Two-part secret auth: user-chosen password + server-issued random sub-text. Both are required."""
from __future__ import annotations
import hashlib, hmac, json, os, re, secrets, time
from dataclasses import dataclass
from pathlib import Path

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O/1/I
MIN_PASSWORD = 12
MAX_FAILS, LOCK_S = 5, 60
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

class AuthError(Exception):
    """Deliberately generic so it does not reveal which factor or account was wrong."""

def home() -> Path:
    return Path(os.environ.get("SIG2_HOME", Path.home() / ".config" / "sig2"))

def _store_path() -> Path: return home() / "store.json"

def _load() -> dict:
    p = _store_path()
    if p.exists(): return json.loads(p.read_text())
    return {"signing_key": secrets.token_hex(32), "users": {}}

def _save(s: dict) -> None:
    h = home(); h.mkdir(parents=True, exist_ok=True); os.chmod(h, 0o700)
    p = _store_path(); tmp = p.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: json.dump(s, f)
    os.replace(tmp, p)

def _norm_sub(sub: str) -> str: return re.sub(r"[\s-]", "", sub).upper()

def _kdf(password: str, subtext: str, salt: bytes) -> bytes:
    return hashlib.scrypt(f"{password}\x00{_norm_sub(subtext)}".encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)

def new_subtext() -> str:
    raw = "".join(secrets.choice(ALPHABET) for _ in range(12))
    return "-".join(raw[i:i + 4] for i in range(0, 12, 4))

def register(email: str, password: str) -> str:
    """Create the account; returns the random sub-text, which is shown ONCE and never stored in clear."""
    email = email.strip().lower()
    if not _EMAIL.match(email): raise ValueError("invalid email")
    if len(password) < MIN_PASSWORD: raise ValueError(f"password must be at least {MIN_PASSWORD} characters")
    s = _load()
    if email in s["users"]: raise ValueError("account already exists")
    sub, salt = new_subtext(), secrets.token_bytes(16)
    s["users"][email] = {"salt": salt.hex(), "hash": _kdf(password, sub, salt).hex(), "fails": 0, "locked_until": 0}
    _save(s)
    return sub

@dataclass(frozen=True)
class Session:
    email: str
    signing_key: bytes
    authed_at: float

def login(email: str, password: str, subtext: str) -> Session:
    email = email.strip().lower(); s = _load(); u = s["users"].get(email)
    salt = bytes.fromhex(u["salt"]) if u else b"\0" * 16          # same work for unknown users
    now = time.time()
    if u and u["locked_until"] > now: raise AuthError("authentication failed")
    ok = hmac.compare_digest(_kdf(password, subtext, salt), bytes.fromhex(u["hash"]) if u else b"\0" * 32) and u is not None
    if u:
        u["fails"] = 0 if ok else u["fails"] + 1
        if not ok and u["fails"] >= MAX_FAILS: u["locked_until"], u["fails"] = now + LOCK_S, 0
        _save(s)
    if not ok: raise AuthError("authentication failed")
    return Session(email, bytes.fromhex(s["signing_key"]), now)

def signing_key() -> bytes: return bytes.fromhex(_load()["signing_key"])
