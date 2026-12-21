import argparse, getpass, json, sys
from . import auth, authenticate_and_sign, signing, AuthError

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sig2")
    sp = ap.add_subparsers(dest="cmd", required=True)
    for n in ("register", "login"):
        p = sp.add_parser(n); p.add_argument("email")
    sp.choices["login"].add_argument("--out", help="write signed package JSON here")
    v = sp.add_parser("verify"); v.add_argument("file"); v.add_argument("--max-age", type=float)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "register":
            pw = getpass.getpass("password (your own text, >=12 chars): ")
            if pw != getpass.getpass("again: "): print("mismatch", file=sys.stderr); return 1
            print("account created. SUB-TEXT (shown once, required with the password):\n  ", auth.register(a.email, pw))
        elif a.cmd == "login":
            pkg, rec = authenticate_and_sign(a.email, getpass.getpass("password: "), getpass.getpass("sub-text: "))
            print(rec)
            if a.out: open(a.out, "w").write(json.dumps(pkg, indent=2)); print("package ->", a.out)
        else:
            ok = signing.verify(json.load(open(a.file)), auth.signing_key(), a.max_age)
            print("VALID" if ok else "INVALID"); return 0 if ok else 2
    except (AuthError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr); return 1
    return 0

if __name__ == "__main__": raise SystemExit(main())
