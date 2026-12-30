#!/usr/bin/env python3
"""Apply the generated routing rules to ONE Cloudflare zone. Dry run unless --apply. Run it on YOUR machine: the API token comes from your environment.

  python nurse_station/cloudflare_apply.py --rules chartui_local/nurse/cloudflare_rules_sig2.online.json --zone-id <zone id>            # dry run
  CLOUDFLARE_API_TOKEN=... python nurse_station/cloudflare_apply.py --rules ... --zone-id <zone id> --apply

The token needs only the permission to edit Email Routing rules for that one zone. It is sent only to api.cloudflare.com, never printed, never written to a file.
Existing rules with the same recipient are skipped, so re-running is safe. The endpoint shape follows Cloudflare's Email Routing rules API as I understand it;
check it against the current API docs before the first --apply.
"""
import argparse
import json
import os
import pathlib
import re
import sys
import urllib.request

API = "https://api.cloudflare.com/client/v4"
ZONE = re.compile(r"^[0-9a-f]{32}$")


class ApplyError(RuntimeError):
    pass


def _call(opener, method, url, token, body=None):
    req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with opener(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:                                         # never include the exception text: it may echo request details
        raise ApplyError("request failed (%s)" % type(e).__name__)


def apply_rules(rule_bodies, zone_id, token, opener=urllib.request.urlopen, apply=False):
    if not ZONE.match(zone_id or ""):
        raise ApplyError("zone id must be 32 lowercase hex characters")
    for r in rule_bodies:
        if r["actions"] != [{"type": "worker", "value": ["mail-pairing"]}] or r["matchers"][0]["type"] != "literal":
            raise ApplyError("refusing a rule that is not 'literal recipient -> mail-pairing worker'")
    url = "%s/zones/%s/email/routing/rules" % (API, zone_id)
    existing = set()
    if apply:
        if not token:
            raise ApplyError("CLOUDFLARE_API_TOKEN is not set")
        got = _call(opener, "GET", url + "?per_page=50", token)
        for r in got.get("result", []):
            for m in r.get("matchers", []):
                existing.add(m.get("value"))
    done = skipped = 0
    for r in rule_bodies:
        addr = r["matchers"][0]["value"]
        if addr in existing:
            skipped += 1
            continue
        if apply:
            res = _call(opener, "POST", url, token, r)
            if not res.get("success"):
                raise ApplyError("Cloudflare refused a rule")
        done += 1
    return {"planned": len(rule_bodies), "created": done if apply else 0, "skipped_existing": skipped, "dry_run": not apply}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", required=True)
    ap.add_argument("--zone-id", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    try:
        bodies = json.loads(pathlib.Path(a.rules).read_text(encoding="utf-8"))
        res = apply_rules(bodies, a.zone_id, os.environ.get("CLOUDFLARE_API_TOKEN", ""), apply=a.apply)
    except (ApplyError, OSError, ValueError, KeyError, IndexError, TypeError) as e:
        print("cloudflare_apply: %s" % (e if isinstance(e, ApplyError) else type(e).__name__), file=sys.stderr)
        return 2
    print("[cloudflare] %s" % json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
