#!/usr/bin/env python3
"""HOLDER-SIDE signing tool: sign a file with your OWN Ed25519 key, or verify such a signature. It runs on the holder's machine; the private key is read from a file the holder names, never printed, never written anywhere and never sent. Claude never signs and never sees a key.
The signature document (<file>.sig.json) holds the file's SHA-256, the signature and the public key. The signed message is b"signed-file/1\\0" + the 32 SHA-256 bytes, so a signature cannot be reused for another purpose. To verify, take the holder's PUBLIC key from another channel (--public-key), not from the signature document.
Needs the `cryptography` package. Offline: no network. A passphrase-protected key asks for the passphrase on the terminal (never on the command line).

  python deck/sign_measured_file.py sign   --key ~/.ssh/id_ed25519 --file play/qcard12/qcard12_14.measured.json
  python deck/sign_measured_file.py verify --file play/qcard12/qcard12_14.measured.json --sig play/qcard12/qcard12_14.measured.json.sig.json --public-key <base64 of the holder's public key>
  python deck/sign_measured_file.py pubkey --key ~/.ssh/id_ed25519      # prints the public key (base64) to share
"""
import argparse
import base64
import datetime
import getpass
import hashlib
import json
import pathlib
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

FORMAT = "signed-file/1"
PREFIX = b"signed-file/1\x00"


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.digest()


def load_private_key(path, passphrase=None):
    data = pathlib.Path(path).read_bytes()
    pw = passphrase.encode("utf-8") if passphrase else None
    last = None
    for loader in (serialization.load_ssh_private_key, serialization.load_pem_private_key):
        try:
            key = loader(data, password=pw)
        except TypeError as e:                                      # the key is encrypted and no passphrase was given
            raise ValueError("the key is passphrase-protected") from e
        except ValueError as e:
            last = e
            continue
        if not isinstance(key, ed25519.Ed25519PrivateKey):
            raise ValueError("the key is not an Ed25519 key")
        return key
    raise ValueError("the key file could not be read as an OpenSSH or PEM private key") from last


def public_b64(key):
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode("ascii")


def sign_file(path, key, now=None):
    digest = file_sha256(path)
    sig = key.sign(PREFIX + digest)
    return {"format": FORMAT, "scheme": "Ed25519", "file": pathlib.Path(path).name, "sha256": digest.hex(), "signature_b64": base64.b64encode(sig).decode("ascii"), "public_key_b64": public_b64(key),
            "signed_at": (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"), "signed_by_claude": False}


def verify_file(path, doc, public_key_b64=None):
    """(ok, reason). With public_key_b64 (the holder's key from another channel) the document's own key is ignored; without it the result says so."""
    try:
        if doc.get("format") != FORMAT or doc.get("scheme") != "Ed25519":
            return False, "not a signed-file/1 Ed25519 document"
        digest = file_sha256(path)
        if digest.hex() != doc["sha256"]:
            return False, "the file does not match the signed SHA-256 (it was changed)"
        pub = base64.b64decode(public_key_b64 if public_key_b64 else doc["public_key_b64"], validate=True)
        ed25519.Ed25519PublicKey.from_public_bytes(pub).verify(base64.b64decode(doc["signature_b64"], validate=True), PREFIX + digest)
    except InvalidSignature:
        return False, "the signature does not match"
    except (KeyError, ValueError, TypeError):
        return False, "malformed input"
    return True, "valid" if public_key_b64 else "valid for the key inside the document only: check that key against the holder's public key from another channel"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sign")
    s.add_argument("--key", required=True)
    s.add_argument("--file", required=True)
    s.add_argument("--out")
    v = sub.add_parser("verify")
    v.add_argument("--file", required=True)
    v.add_argument("--sig", required=True)
    v.add_argument("--public-key")
    k = sub.add_parser("pubkey")
    k.add_argument("--key", required=True)
    a = ap.parse_args(argv)
    if a.cmd in ("sign", "pubkey"):
        try:
            key = load_private_key(a.key)
        except ValueError as e:
            if "passphrase" not in str(e):
                print("error:", e, file=sys.stderr)
                return 2
            try:
                key = load_private_key(a.key, getpass.getpass("key passphrase: "))
            except ValueError as e2:
                print("error:", e2, file=sys.stderr)
                return 2
        if a.cmd == "pubkey":
            print(public_b64(key))
            return 0
        doc = sign_file(a.file, key)
        out = pathlib.Path(a.out) if a.out else pathlib.Path(a.file + ".sig.json")
        out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
        print("signed", a.file, "->", out, "(sha256 %s)" % doc["sha256"])
        return 0
    doc = json.loads(pathlib.Path(a.sig).read_text(encoding="utf-8"))
    ok, why = verify_file(a.file, doc, a.public_key)
    print(("OK: " if ok else "FAILED: ") + why)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
