"""`.knot` envelope: a `.vdna`, `.meshmeta` (the signed STL-pointer format in mesh_meta.py / meshmeta_v2.py; sealed as opaque bytes) or `.tubespec` (tube drawing parameters, tubespec.py) payload, encrypted (AES-256-GCM) and signed (Ed25519, the sigma2 key type).

Layout: b"KNOT" | version u8=1 | kind u8 (1 vdna, 2 meshmeta, 3 tubespec) | signer key id (8 bytes) | nonce (12) | ct_len u32 | ciphertext+tag | signature (64).
The signature covers everything before it. The header is also the GCM associated data, so it cannot be swapped.
Encryption key = HKDF-SHA256 of a secret you hold (env var KNOT_SEAL_SECRET, or passed in) and the signer's key id. It is NOT the Gemini API key:
an API key belongs to a vendor account, can be rotated or revoked, and must never decide whether your files can be read.
Nothing here prints, logs or stores a secret. This is a prototype; get a security review before using it for anything that matters.
"""
import hashlib, os, struct

MAGIC, VERSION = b"KNOT", 1
KINDS = {"vdna": 1, "meshmeta": 2, "tubespec": 3}
HEAD = struct.Struct(">4sBB8s12sI")


class SealError(ValueError):
    pass


def _crypto():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ed25519
        from cryptography.exceptions import InvalidSignature, InvalidTag
    except ImportError as e:  # pragma: no cover
        raise SealError("needs the 'cryptography' package") from e
    return AESGCM, HKDF, hashes, ed25519, InvalidSignature, InvalidTag


def secret_from_env(name: str = "KNOT_SEAL_SECRET") -> bytes:
    v = os.environ.get(name, "")
    if len(v) < 16:
        raise SealError(f"set {name} (at least 16 characters); it is read from the environment and never stored")
    return v.encode()


def _kid(pub: bytes) -> bytes:
    return hashlib.sha256(b"knot-key-id" + pub).digest()[:8]


def _key(secret: bytes, kid: bytes) -> bytes:
    _, HKDF, hashes, *_ = _crypto()
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=kid, info=b"knotseal/1 aes-256-gcm").derive(secret)


def seal(payload: bytes, kind: str, signing_key, secret: bytes) -> bytes:
    """signing_key: a ppc_sdk.sigma2.Key with a private half."""
    AESGCM, _, _, ed25519, *_ = _crypto()
    if kind not in KINDS or not payload or len(payload) > 65536:
        raise SealError("bad kind or payload size")
    if len(secret) < 16 or not signing_key.private:
        raise SealError("need a 16+ byte secret and a private signing key")
    kid, nonce = _kid(signing_key.public), os.urandom(12)
    head = HEAD.pack(MAGIC, VERSION, KINDS[kind], kid, nonce, len(payload) + 16)
    ct = AESGCM(_key(secret, kid)).encrypt(nonce, payload, head)
    body = head + ct
    sig = ed25519.Ed25519PrivateKey.from_private_bytes(signing_key.private).sign(body)
    return body + sig


def open_(raw: bytes, public: bytes, secret: bytes) -> tuple[str, bytes]:
    """Verify the signature first, then decrypt. Returns (kind, payload)."""
    AESGCM, _, _, ed25519, InvalidSignature, InvalidTag = _crypto()
    if len(raw) < HEAD.size + 16 + 64:
        raise SealError("too short")
    magic, ver, kind, kid, nonce, ct_len = HEAD.unpack_from(raw)
    if magic != MAGIC or ver != VERSION or kind not in KINDS.values() or len(raw) != HEAD.size + ct_len + 64:
        raise SealError("bad header or length")
    if kid != _kid(public):
        raise SealError("signed by a different key")
    body, sig = raw[:-64], raw[-64:]
    try:
        ed25519.Ed25519PublicKey.from_public_bytes(public).verify(sig, body)
    except InvalidSignature as e:
        raise SealError("bad signature") from e
    try:
        data = AESGCM(_key(secret, kid)).decrypt(nonce, raw[HEAD.size:-64], raw[:HEAD.size])
    except InvalidTag as e:
        raise SealError("wrong secret or damaged data") from e
    return {v: k for k, v in KINDS.items()}[kind], data


def gemini_flash_status(env: dict | None = None) -> dict:
    """Placeholder for the Gemini-Candy-Flash-API link: reports only whether GEMINI_FLASH_API_KEY is set. Makes no call, returns no part of the key."""
    e = os.environ if env is None else env
    return {"configured": bool(e.get("GEMINI_FLASH_API_KEY")), "mode": "placeholder (no network call is made here)"}
