"""Layout and placement rules for SOLITAIRE CODE 200: 200 question cards in 8 canals x 25, laid only through the provenance gate. Offline; no model, no network."""
import importlib.util
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("provenance_record", HERE.parent / "provenance_record.py")
pr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr)


class SpecError(ValueError):
    pass


def load(path=None):
    return json.loads(pathlib.Path(path or HERE / "spec.json").read_text(encoding="utf-8"))


def check(spec):
    if spec.get("format") != "solitaire-200/1" or spec.get("isProvisional") is not True:
        raise SpecError("not a provisional solitaire-200/1 spec")
    canals = spec["layout"]["canals"]
    if len(canals) != 8 or any(c["cards"] != 25 for c in canals) or spec["layout"]["total"] != 200:
        raise SpecError("layout must be 8 canals x 25 = 200")
    ids = [s["id"] for s in spec["slots"]]
    if ids != ["Q%03d" % i for i in range(1, 201)]:
        raise SpecError("slots must be Q001..Q200 in order")
    names = {c["id"] for c in canals}
    for s in spec["slots"]:
        if s["canal"] not in names or not (1 <= s["row"] <= 25):
            raise SpecError("%s: bad canal or row" % s["id"])
        if s["status"] not in ("empty", "laid"):
            raise SpecError("%s: bad status" % s["id"])
        if s["status"] == "empty" and s["prompt"] is not None:
            raise SpecError("%s: an empty card has no prompt" % s["id"])
        if s["status"] == "laid" and not (isinstance(s["prompt"], str) and 1 <= len(s["prompt"]) <= 120 and not any(ch in s["prompt"] for ch in "<>@\n")):
            raise SpecError("%s: a laid card needs a short plain prompt" % s["id"])
    for needle in ("not bundled or reproduced", "nothing here is a diagnostic", "provenance record is USE"):
        if needle not in spec["note"]:
            raise SpecError("note must state: " + needle)
    if spec["placement"]["requires"] != "USE":
        raise SpecError("only USE records may be laid")
    return True


def lay(spec, slot_id, prompt, record):
    """Lay a card if its provenance record is USE. Returns a new spec; refuses (with the gate's reasons) otherwise. The spec passed in is not modified."""
    d = pr.decide(record)
    if d["decision"] != "USE":
        raise SpecError("not laid: %s %s" % (d["decision"], ",".join(d["reasons"])))
    new = json.loads(json.dumps(spec))
    slot = next((s for s in new["slots"] if s["id"] == slot_id), None)
    if slot is None:
        raise SpecError("unknown slot")
    if slot["status"] != "empty":
        raise SpecError("slot already laid")
    slot["prompt"], slot["status"], slot["record"] = prompt, "laid", record["id"]
    check({**new, "slots": [{k: v for k, v in s.items() if k != "record"} for s in new["slots"]]})
    return new


def progress(spec):
    laid = sum(1 for s in spec["slots"] if s["status"] == "laid")
    return {"laid": laid, "empty": 200 - laid, "per_canal": {c["id"]: sum(1 for s in spec["slots"] if s["canal"] == c["id"] and s["status"] == "laid") for c in spec["layout"]["canals"]}}
