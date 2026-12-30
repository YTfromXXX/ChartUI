#!/usr/bin/env python3
"""Persona alias generator for the nurse station: addresses of the form  <prefix>g-snurse_<persona>@<your domain>.

  python nurse_station/persona_mail.py --personas personas.json --prefixes a,b --out DIR [--tlds online,com]      (prefix mode)
  python nurse_station/persona_mail.py --registry departments.json --out DIR                                    (department mode)
Department mode builds the address from area-department-function, e.g. cloud-flare-nurse-station or cloud-hot_info-access, and keeps the persona record
(engine, memory, understanding, traits you observed) next to it in persona_directory.json.

An address here is an ALIAS that Cloudflare Email Routing hands to the content-blind mail Worker; no mailbox exists and nobody reads the mail.
The domain is never free text: ".online" and ".com" stand for the two domains you own (sig2.online and cure-api.com); "mail.com" or any other
third-party domain is refused, because an address there would be somebody else's service. Personas are pseudonyms: lowercase letters and digits, never a real
person's name and never an e-mail address. Output goes to a git-ignored folder by default: do not commit generated address lists to a public repository
(published addresses collect spam and phishing).
"""
import argparse
import hashlib
import hmac
import json
import os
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
        by_domain.setdefault(e["domain"], []).append({"name": "nurse %s" % e["local"], "enabled": True, "priority": 10,
                                                      "matchers": [{"type": "literal", "field": "to", "value": e["address"]}],
                                                      "actions": [{"type": "worker", "value": [WORKER_NAME]}]})
    return by_domain


AREA = re.compile(r"^[a-z0-9]{1,10}$")
DEPARTMENT = re.compile(r"^[a-z0-9_]{1,16}$")
FUNCTION = re.compile(r"^[a-z0-9]{1,12}(?:-[a-z0-9]{1,12}){0,2}$")
ENGINES = ("luna-6", "candy", "external")
MEMORY = ("none", "session-only", "local-hash-chain")
LABEL = re.compile(r"^[A-Za-z0-9 ._-]{1,40}$")
TAG = re.compile(r"^[a-z0-9_ -]{1,40}$")


GEMS = ("gemRed", "gemBlue", "gemGreen", "gemYellow", "gemPurple", "gemPink")
# nurse roles and the HIGHEST level a nurse character can ever hold: L0 notify, L1 propose. L2 (approve) and L3 (break-glass) belong to humans only (command_layer.py).
NURSE_ROLES = {"watcher": "L0", "scribe": "L0", "greeter": "L0", "dispatcher": "L1"}


def check_nurses(nurses):
    if not (isinstance(nurses, list) and len(nurses) <= 6):
        raise PersonaError("nurses must be a list of at most 6")
    seen, out = set(), []
    for n in nurses:
        if not isinstance(n, dict) or not (isinstance(n.get("id"), str) and PERSONA.match(n["id"])) or n["id"] in seen:
            raise PersonaError("each nurse needs a unique id of 1-24 lowercase letters or digits (a pseudonym)")
        seen.add(n["id"])
        if n.get("role") not in NURSE_ROLES:
            raise PersonaError("nurse role must be one of %s" % ", ".join(sorted(NURSE_ROLES)))
        level = n.get("level", NURSE_ROLES[n["role"]])
        if level != NURSE_ROLES[n["role"]]:
            raise PersonaError("a %s nurse holds exactly level %s: approval levels are human-only" % (n["role"], NURSE_ROLES[n["role"]]))
        gem = n.get("gem", "gemBlue")
        if gem not in GEMS:
            raise PersonaError("gem must be one of %s" % ", ".join(GEMS))
        out.append({"id": n["id"], "role": n["role"], "level": level, "gem": gem, "canExecute": False})
    return out


def department_local(area, department, function):
    """cloud + flare + nurse-station -> cloud-flare-nurse-station ;  cloud + hot_info + access -> cloud-hot_info-access"""
    if not (isinstance(area, str) and AREA.match(area)):
        raise PersonaError("area must be 1-10 lowercase letters or digits")
    if not (isinstance(department, str) and DEPARTMENT.match(department)):
        raise PersonaError("department must be 1-16 lowercase letters, digits or underscores")
    if not (isinstance(function, str) and FUNCTION.match(function)):
        raise PersonaError("function must be 1-3 hyphen-separated words of lowercase letters or digits")
    local = "%s-%s-%s" % (area, department, function)
    if len(local) > 64:
        raise PersonaError("local part longer than 64 characters")
    for token in (area, department, *function.split("-")):
        if token in ROLE_NAMES:
            raise PersonaError("reserved role name used as a part")
    return local


def check_persona(p):
    """The persona record of a department: which engine answers, what it remembers and understands, and traits YOU observed. No claim about a vendor model is made here."""
    if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not PERSONA.match(p["id"].replace("_", "")):
        raise PersonaError("persona.id must be lowercase letters, digits or underscores")
    if p.get("engine") not in ENGINES:
        raise PersonaError("persona.engine must be one of %s" % ", ".join(ENGINES))
    if p["engine"] == "external" and not (isinstance(p.get("llm"), str) and LABEL.match(p["llm"])):
        raise PersonaError("an external engine needs a short plain label in persona.llm")
    mem = p.get("memory", {})
    if not isinstance(mem, dict) or mem.get("scope", "none") not in MEMORY or not isinstance(mem.get("stores_text", False), bool):
        raise PersonaError("persona.memory.scope must be one of %s" % ", ".join(MEMORY))
    for key in ("understanding", "traits"):
        v = p.get(key, [])
        if not (isinstance(v, list) and len(v) <= 8 and all(isinstance(t, str) and TAG.match(t) for t in v)):
            raise PersonaError("persona.%s must be at most 8 short plain tags" % key)
    return {"id": p["id"], "engine": p["engine"], "llm": p.get("llm"), "memory": {"scope": mem.get("scope", "none"), "stores_text": bool(mem.get("stores_text", False))},
            "understanding": list(p.get("understanding", [])), "traits": list(p.get("traits", [])), "traitsVerified": False}


def from_registry(reg):
    """Departments -> alias entries (each with its persona record). The address is built from the parts, never typed freehand."""
    if not isinstance(reg, dict) or reg.get("format") != "nurse-departments/1" or not isinstance(reg.get("departments"), list):
        raise PersonaError("registry must be a nurse-departments/1 document")
    areas = reg.get("areas", [])
    out, seen = [], set()
    for d in reg["departments"]:
        local = department_local(d.get("area"), d.get("department"), d.get("function"))
        if d["area"] not in areas:
            raise PersonaError("area %r is not declared in `areas`" % d["area"])
        if d.get("local", local) != local:
            raise PersonaError("`local` does not equal area-department-function")
        persona = check_persona(d.get("persona"))
        nurses = check_nurses(d.get("nurses", []))
        charge = d.get("charge", [])
        if not (isinstance(charge, list) and len(charge) <= 6 and all(isinstance(t, str) and TAG.match(t) for t in charge)):
            raise PersonaError("charge must be at most 6 short plain tags (what the department is responsible for)")
        for t in d.get("domains", ["online", "com"]):
            dom = domain_for(t)
            addr = "%s@%s" % (local, dom)
            if addr in seen:
                raise PersonaError("duplicate address in the registry")
            seen.add(addr)
            out.append({"address": addr, "local": local, "domain": dom, "area": d["area"], "department": d["department"], "function": d["function"], "charge": list(charge), "nurses": nurses, "persona": persona})
            if len(out) > MAX_ADDRESSES:
                raise PersonaError("more than %d addresses requested" % MAX_ADDRESSES)
    return out


def dept_tag(key, address):
    """First 16 hex of HMAC-SHA256(key, 'dept-tag/1\\n' + lower-case address): the same tag the mail Worker computes. `key` is bytes, at least 32."""
    if not isinstance(key, (bytes, bytearray)) or len(key) < 32 or not isinstance(address, str) or address.count("@") != 1:
        raise PersonaError("tag key must be at least 32 bytes and address must be one address")
    return hmac.new(bytes(key), b"dept-tag/1\n" + address.lower().encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def tag_directory(entries, key):
    """{tag: {department, domain}} for the server. Contains local parts, so it is private like the directory; the key itself is never written."""
    out = {}
    for e in entries:
        t = dept_tag(key, e["address"])
        if t in out:
            raise PersonaError("two addresses share a tag (change the key)")
        out[t] = {"department": e["local"], "domain": e["domain"]}
    return out


def manifest(entries):
    return {"format": "nurse-aliases/1", "isProvisional": True, "aliasesOnly": True, "note": "aliases that route to the content-blind mail Worker; no mailbox exists; mail is never read by a person",
            "count": len(entries), "addresses": entries}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--personas", help="JSON list of persona pseudonyms (prefix mode)")
    ap.add_argument("--registry", help="nurse-departments/1 JSON (department mode)")
    ap.add_argument("--prefixes", default="a", help="comma-separated prefixes (the free string before g-s)")
    ap.add_argument("--tlds", default="online,com")
    ap.add_argument("--out", default=str(ROOT / "chartui_local/nurse"))
    ap.add_argument("--tag-key-env", default="NURSE_TAG_KEY", help="name of the environment variable holding the tag key (>= 32 characters)")
    a = ap.parse_args(argv)
    try:
        if bool(a.personas) == bool(a.registry):
            raise PersonaError("give exactly one of --personas or --registry")
        if a.registry:
            entries = from_registry(json.loads(pathlib.Path(a.registry).read_text(encoding="utf-8")))
        else:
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
    if a.registry:
        (out / "persona_directory.json").write_text(json.dumps({"format": "nurse-directory/1", "isProvisional": True, "entries": entries}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    key = os.environ.get(a.tag_key_env, "").encode("utf-8")
    if a.registry and key:
        try:
            (out / "dept_tags.json").write_text(json.dumps({"format": "nurse-dept-tags/1", "isProvisional": True, "tags": tag_directory(entries, key)}, indent=1) + "\n", encoding="utf-8")
        except PersonaError as e:
            print("persona_mail: %s" % e, file=sys.stderr)
            return 2
    for d, rs in rules(entries).items():
        (out / ("cloudflare_rules_%s.json" % d)).write_text(json.dumps(rs, indent=1) + "\n", encoding="utf-8")
    print("[nurse] addresses=%d domains=%s out=%s" % (len(entries), ",".join(sorted({e["domain"] for e in entries})), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
