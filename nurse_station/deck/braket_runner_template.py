#!/usr/bin/env python3
"""TEMPLATE for the OWNER to run on the owner's own machine with the owner's own AWS credentials. Claude has not run it against AWS. By default it runs the 12-qubit card on Braket's LOCAL simulator and touches nothing in AWS. To use an AWS device, pass --device-arn and BOTH --i-accept-cost and --max-usd; it refuses if the estimated cost is above the limit. It never reads a key from a file: AWS credentials come from the owner's own AWS configuration (for example single sign-on), never from this repository.

  pip install amazon-braket-sdk
  python deck/braket_runner_template.py --card 5                                   # local simulator, no AWS
  python deck/braket_runner_template.py --card 1 --tag flower --out-dir ~/bcrn_out  # a named result in a folder you choose (two tasks on one card need two tags)
  python deck/braket_runner_template.py --card 5 --device-arn <ARN> --per-shot-usd <rate> --shots 100 --max-usd 5 --i-accept-cost

It fills the 'measured' slots of play/qcard12/qcard12_NN.json in a COPY (never the original), and prints the SHA-256 to be signed by the holder. A result file is WRITTEN ONCE: if it already exists the run stops BEFORE anything is sent (so no money is spent for a result that could not be saved); use another --tag."""
import argparse
import hashlib
import json
import math
import pathlib
import re
import sys
import time

PER_TASK_USD = 0.30                              # reported; check the current AWS pricing page


def build(card):
    from braket.circuits import Circuit
    c = Circuit()
    for q in range(12):
        c.i(q)                                   # make all 12 qubits part of the circuit
    for b in range(4):
        if card >> b & 1:
            c.x(8 + b)
    for q in range(8):
        c.h(q)
    for k in range(4):
        c.zz(k, 4 + k, (k + 1) * (card + 1) * math.pi / 32)
    for q in range(8):
        c.h(q)
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--card", type=int, required=True)
    ap.add_argument("--shots", type=int, default=100)
    ap.add_argument("--device-arn")
    ap.add_argument("--per-shot-usd", type=float)
    ap.add_argument("--max-usd", type=float)
    ap.add_argument("--i-accept-cost", action="store_true")
    ap.add_argument("--tag", help="1-20 letters, digits, - or _ : part of the result file name")
    ap.add_argument("--out-dir", help="where to write the result (default: next to the card file)")
    a = ap.parse_args()
    if not 0 <= a.card < 16:
        sys.exit("card must be 0..15")
    if a.tag is not None and not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", a.tag):
        sys.exit("--tag must be 1 to 20 letters, digits, - or _")
    src = pathlib.Path(__file__).resolve().parent.parent / ("play/qcard12/qcard12_%02d.json" % a.card)
    out = (pathlib.Path(a.out_dir).expanduser() if a.out_dir else src.parent) / (src.stem + ("." + a.tag if a.tag else "") + ".measured.json")
    if out.exists():
        sys.exit("%s already exists: a measured result is written once and never overwritten (use another --tag); nothing was run" % out)
    if not out.parent.is_dir():
        sys.exit("the output folder %s does not exist; nothing was run" % out.parent)
    if a.device_arn is not None:                                        # the cost guards come FIRST: before the circuit is built and before anything can be sent
        if not (a.i_accept_cost and a.max_usd is not None and a.per_shot_usd is not None):
            sys.exit("for an AWS device pass --per-shot-usd, --max-usd and --i-accept-cost")
        est = PER_TASK_USD + a.shots * a.per_shot_usd
        if est > a.max_usd:
            sys.exit("estimated cost %.2f USD is above --max-usd %.2f; nothing was sent" % (est, a.max_usd))
    circ = build(a.card)
    t0 = time.time()
    if a.device_arn is None:
        from braket.devices import LocalSimulator
        res = LocalSimulator().run(circ, shots=a.shots).result()
        device, task_id = "local-simulator", None
    else:
        from braket.aws import AwsDevice
        task = AwsDevice(a.device_arn).run(circ, shots=a.shots)
        res, device, task_id = task.result(), a.device_arn, task.id
    counts = {k: int(v) for k, v in res.measurement_counts.items()}
    doc = json.loads(src.read_text(encoding="utf-8"))
    doc["measured"] = {"device": device, "task_id": task_id, "shots": a.shots, "counts": counts, "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)), "duration_seconds": round(time.time() - t0, 3)}
    body = {k: v for k, v in doc.items() if k not in ("sha256", "signature")}
    doc["sha256"] = hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    n = 2
    while out.exists():                                                 # a file of that name appeared while the task ran: never overwrite it, and never lose the result either
        out = out.with_name(src.stem + ("." + a.tag if a.tag else "") + ".%d.measured.json" % n)
        n += 1
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", out, "sha256", doc["sha256"], "(the holder signs this hash; the original file was not changed)")


if __name__ == "__main__":
    main()
