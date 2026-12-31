"""Validator and classifier for llm_taxonomy.json: what KIND of model is this, what may leave the machine, and what must be true before it is used.

`classify(profile)` maps a profile of dimension values to a class id, or to None (unclassified: quarantined like unknown provenance). `luna_view(class_id)` is the ONLY thing luna-6
is given about a class: its id, label and rules. Nothing here calls a model or the network.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent


class TaxonomyError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or HERE / "llm_taxonomy.json").read_text(encoding="utf-8"))


def check(t):
    dims = t["dimensions"]
    for cid, c in t["classes"].items():
        if not cid.startswith("E"):
            raise TaxonomyError("class ids start with E")
        for d in ("access", "modality", "determinism", "memory", "keyPolicy", "dataLeaves", "tier"):
            if c[d] not in dims[d]:
                raise TaxonomyError("%s: %s=%r is not in the dimension" % (cid, d, c[d]))
        if not c["rules"] or not all(isinstance(r, str) and r for r in c["rules"]):
            raise TaxonomyError("%s needs rules" % cid)
        if c["tier"] == "T0" and (c["dataLeaves"] != "none" or c["keyPolicy"] != "no-key"):
            raise TaxonomyError("%s: T0 means nothing leaves and no key is used" % cid)
        if c["dataLeaves"] != "none" and c["keyPolicy"] == "no-key":
            raise TaxonomyError("%s: anything that leaves the machine needs a key policy" % cid)
        if c["dataLeaves"] == "user-media" and not (c["consentRequired"] and c["tier"] == "T2" and c["keyPolicy"] == "server-secret"):
            raise TaxonomyError("%s: media of the person needs consent, tier T2 and a server-side key" % cid)
        if c["tier"] == "T3" and not c["planOnly"]:
            raise TaxonomyError("%s: agentic use must be plan-only" % cid)
        if c["planOnly"] and c["tier"] != "T3":
            raise TaxonomyError("%s: planOnly belongs to tier T3" % cid)
        if c["keyPolicy"] == "byo-key-memory-only" and not any("never in storage" in r or "page memory" in r for r in c["rules"]):
            raise TaxonomyError("%s: a bring-your-own key needs the 'never in storage' rule" % cid)
        if c["dataLeaves"] != "none" and not any("verified" in r or "AI-made" in r or "consent" in r or "recording" in r or "key" in r for r in c["rules"]):
            raise TaxonomyError("%s: external calls need a labelling or consent rule" % cid)
    for u in t["userNamed"]:
        if u["class"] not in t["classes"] or u["verified"] is not False or "not checked" not in u["note"]:
            raise TaxonomyError("user-named entry %r must sit in a class and stay unverified" % u["name"])
    if set(t["lunaSees"]) != {"classId", "label", "rules"}:
        raise TaxonomyError("luna-6 may see only classId, label and rules")
    return True


def classify(t, profile):
    """Exact match on access, modality, determinism, memory, keyPolicy, dataLeaves; None if no class fits."""
    keys = ("access", "modality", "determinism", "memory", "keyPolicy", "dataLeaves")
    if not isinstance(profile, dict) or set(profile) != set(keys):
        raise TaxonomyError("profile must give exactly: %s" % ", ".join(keys))
    for cid, c in t["classes"].items():
        if all(c[k] == profile[k] for k in keys):
            return cid
    return None


def luna_view(t, class_id):
    c = t["classes"][class_id]
    return {"classId": class_id, "label": c["label"], "rules": list(c["rules"])}


def allowed_in(t, class_id, department):
    deps = t["classes"][class_id]["departments"]
    return "*" in deps or department in deps
