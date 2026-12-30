#!/usr/bin/env python3
"""Persona alias generator for the nurse station: addresses of the form  <prefix>g-snurse_<persona>@<your domain>.

  python nurse_station/persona_mail.py --personas personas.json --prefixes a,b --out DIR [--tlds online,com]

An address here is an ALIAS that Cloudflare Email Routing hands to the content-blind mail Worker; no mailbox exists and nobody reads the mail.
The domain is never free text: ".online" and ".com" stand for the two domains you own (sig2.online and cure-api.com); "mail.com" or any other
third-party domain is refused, because an address there would be somebody else's service. Personas are pseudonyms: lowercase letters and digits, never a real
person's name and never an e-mail address. Output goes to a git-ignored folder by default: do not commit generated address lists to a public repository
(published addresses collect spam and phishing).
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MARK = "g-s"                      # the ("G")-("s") of the pattern, lower-case: mail systems treat local parts case-insensitively in practice
NURSE = "nurse_"
OWNED = {"online": "sig2.online", "com": "cure-api.com"}
PREFIX = re.compile(r"^[a-z0-9]{1,16}$")
PERSONA = re.compile(r"^[a-z0-9]{1,24}$")
ROLE_NAMES = {"postmaster", "abuse", "hostmaster", "webmaster", "admin", "administrator", "root", "security", "noreply", "no-reply", "mailer-daemon", "info", "support", "billing", "www", "ftp"}
MAX_ADDRESSES = 500
WORKER_NAME = "mail-pairing"


class PersonaError(ValueError):
    pass


def local_part(prefix, persona="station"):
    if not isinstance(prefix, str) or not PREFIX.match(prefix):
        raise PersonaError("prefix must be 1-16 lowercase letters or digits")
    if not isinstance(persona, str) or not PERSONA.match(persona):
        raise PersonaError("persona must be 1-24 lowercase letters or digits (a pseudonym, never an address or a real name)")
    if persona in ROLE_NAMES:
        raise PersonaError("persona must not be a reserved role name")
    lp = "%s%s%s%s" % (prefix, MARK, NURSE, persona)
    if len(lp) > 64:
        raise PersonaError("local part longer than 64 characters")
    return lp


def domain_for(tld_or_domain):
    d = OWNED.get(tld_or_domain, tld_or_domain)
    if d not in OWNED.values():
        raise PersonaError("domain %r is not one of your owned domains %s" % (tld_or_domain, sorted(OWNED.values())))
    return d


def generate(personas, prefixes, tlds=("online", "com")):
    out, seen = [], set()
    for d in [domain_for(t) for t in tlds]:
        for pre in prefixes:
            for persona in personas:
                addr = "%s@%s" % (local_part(pre, persona), d)
                if addr in seen:
                    continue
                seen.add(addr)
                out.append({"address": addr, "local": local_part(pre, persona), "persona": persona, "prefix": pre, "domain": d})
                if len(out) > MAX_ADDRESSES:
                    raise PersonaError("more than %d addresses requested" % MAX_ADDRESSES)
    return out


def rules(entries):
    """Cloudflare Email Routing rule bodies: one literal match on the recipient, action = the mail Worker. Applying them is the owner's step."""
    by_domain = {}
    for e in entries:
        by_domain.setdefault(e["domain"], []).append({"name": "nurse persona %s" % e["local"], "enabled": True, "priority": 10,
                                                      "matchers": [{"type": "literal", "field": "to", "value": e["address"]}],
                                                      "actions": [{"type": "worker", "value": [WORKER_NAME]}]})
    return by_domain


def manifest(entries):
    return {"format": "nurse-aliases/1", "isProvisional": True, "aliasesOnly": True, "note": "aliases that route to the content-blind mail Worker; no mailbox exists; mail is never read by a person",
            "count": len(entries), "addresses": entries}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--personas", required=True, help="JSON list of persona pseudonyms")
    ap.add_argument("--prefixes", default="a", help="comma-separated prefixes (the free string before g-s)")
    ap.add_argument("--tlds", default="online,com")
    ap.add_argument("--out", default=str(ROOT / "chartui_local/nurse"))
    a = ap.parse_args(argv)
    try:
        personas = json.loads(pathlib.Path(a.personas).read_text(encoding="utf-8"))
        if not isinstance(personas, list):
            raise PersonaError("personas file must hold a JSON list")
        entries = generate(personas, [p for p in a.prefixes.split(",") if p], [t for t in a.tlds.split(",") if t])
    except (PersonaError, OSError, ValueError) as e:
        print("persona_mail: %s" % e, file=sys.stderr)
        return 2
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "nurse_aliases.json").write_text(json.dumps(manifest(entries), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for d, rs in rules(entries).items():
        (out / ("cloudflare_rules_%s.json" % d)).write_text(json.dumps(rs, indent=1) + "\n", encoding="utf-8")
    print("[nurse] addresses=%d domains=%s out=%s" % (len(entries), ",".join(sorted({e["domain"] for e in entries})), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
