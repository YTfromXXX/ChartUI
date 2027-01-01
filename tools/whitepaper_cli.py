#!/usr/bin/env python3
"""Local CLI: Ed25519 (σ2) two-signer check for the white paper and the key hand-over statement.

Runs on the signer's own machine. A private key lives only in a file you create with `keygen`
(mode 0600, never printed, never overwritten). Nothing here uses the network.

  keygen  --out my.sigkey                   make a key; prints the PUBLIC key and its id
  pubkey  --key my.sigkey                   show the public key and id
  bundle  --md paper.md --out paper.bundle.json     bundle with an EMPTY signature list
  sign    --bundle paper.bundle.json --key my.sigkey [--label NAME]   add this key's signature; the label is a
          self-asserted note stored next to the key id (not signed, proves nothing about who holds the key)
  verify  --bundle paper.bundle.json [--min 2]       exit 0 only if >= min distinct valid signers
  handover-make   --role R --old-pub B64 --new-pub B64 [--note N] --out st.json
                  (a base64url key can start with '-': write --old-pub=B64 and --new-pub=B64 with an equals sign)
  handover-sign   --statement st.json --key my.sigkey     signs as the old or the new holder (by matching key)
  handover-verify --statement st.json                     exit 0 only if BOTH holders signed this exact statement
"""
import argparse
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ppc_sdk import sigma2  # noqa: E402
from datasets.teaching_corpus import whitepaper as wp  # noqa: E402


def load_key(path):
    seed = bytes.fromhex(pathlib.Path(path).read_text().strip())
    if len(seed) != 32:
        raise SystemExit("key file must hold a 32-byte seed in hex")
    return sigma2.key_from_private(seed)


def pub_b64(key):
    return sigma2._b64(key.public)


def cmd_keygen(a):
    key = sigma2.generate()
    fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # refuses to overwrite
    with os.fdopen(fd, "w") as f:
        f.write(key.private.hex() + "\n")
    print("public key :", pub_b64(key))
    print("key id     :", key.id)
    print("private key written to %s (mode 0600). Keep it; never commit or send it." % a.out)


def cmd_pubkey(a):
    k = load_key(a.key)
    print("public key :", pub_b64(k))
    print("key id     :", k.id)


def cmd_bundle(a):
    text = pathlib.Path(a.md).read_text(encoding="utf-8")
    title = next((l.lstrip("# ").strip() for l in text.splitlines() if l.startswith("#")), "untitled")
    json.dump(wp.make_bundle(title, text), open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("bundle written with 0 signatures:", a.out)


def cmd_sign(a):
    b = json.load(open(a.bundle, encoding="utf-8"))
    k = load_key(a.key)
    if k.id in wp.status(b)["signers"]:
        raise SystemExit("this key has already signed this text")
    b = wp.sign(b, k)
    if a.label:
        b.setdefault("signer_labels", {})[k.id] = a.label
    json.dump(b, open(a.out or a.bundle, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("signed as key id", k.id, "->", json.dumps(wp.status(b), ensure_ascii=False))


def cmd_verify(a):
    b = json.load(open(a.bundle, encoding="utf-8"))
    st = wp.status(b, a.min)
    st["labels_self_asserted"] = {k: v for k, v in b.get("signer_labels", {}).items() if k in st["signers"]}
    print(json.dumps(st, ensure_ascii=False, indent=1))
    return 0 if st["status"] == wp.STATUS_DUAL else 1


def _msg(st):
    return wp.handover_message(st["role"], st["from"], st["to"], st.get("note", ""))


def cmd_hmake(a):
    st = {"role": a.role, "from": a.old_pub, "to": a.new_pub, "note": a.note, "sig_old": None, "sig_new": None}
    json.dump(st, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("statement written:", a.out)


def cmd_hsign(a):
    st = json.load(open(a.statement, encoding="utf-8"))
    k = load_key(a.key)
    side = "sig_old" if pub_b64(k) == st["from"] else "sig_new" if pub_b64(k) == st["to"] else None
    if side is None:
        raise SystemExit("this key is neither the outgoing nor the incoming holder of the statement")
    st[side] = wp.sign_handover(_msg(st), k)
    json.dump(st, open(a.statement, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("signed as", "outgoing" if side == "sig_old" else "incoming", "holder, key id", k.id)


def cmd_hverify(a):
    st = json.load(open(a.statement, encoding="utf-8"))
    ok = bool(st.get("sig_old") and st.get("sig_new")) and wp.verify_handover(_msg(st), st["sig_old"], st["sig_new"], st["from"], st["to"])
    print("hand-over valid (both holders signed this exact statement):", ok)
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    def add(name, fn, *args):
        sp = sub.add_parser(name)
        for flag, kw in args:
            sp.add_argument(flag, **kw)
        sp.set_defaults(fn=fn)
    add("keygen", cmd_keygen, ("--out", dict(required=True)))
    add("pubkey", cmd_pubkey, ("--key", dict(required=True)))
    add("bundle", cmd_bundle, ("--md", dict(required=True)), ("--out", dict(required=True)))
    add("sign", cmd_sign, ("--bundle", dict(required=True)), ("--key", dict(required=True)), ("--out", dict(default=None)), ("--label", dict(default="")))
    add("verify", cmd_verify, ("--bundle", dict(required=True)), ("--min", dict(type=int, default=2)))
    add("handover-make", cmd_hmake, ("--role", dict(required=True)), ("--old-pub", dict(required=True)),
        ("--new-pub", dict(required=True)), ("--note", dict(default="")), ("--out", dict(required=True)))
    add("handover-sign", cmd_hsign, ("--statement", dict(required=True)), ("--key", dict(required=True)))
    add("handover-verify", cmd_hverify, ("--statement", dict(required=True)))
    a = p.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
