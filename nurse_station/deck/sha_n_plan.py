#!/usr/bin/env python3
"""SHA-(n): a function written for ANY digest length n (SHAKE256 truncated, with the length as a domain separator; NOT a NIST standard, a name used only in this project), the 3n-1-qubit reversible circuit that checks a digest against a stored one, its exact classical simulation, the integrity use on the sixteen qcard12 files, a birthday-collision demonstration, the signature-method notes for SHA-72/73/74, and an AWS estimate for the one-shot test of the two named machines as 62 and 63 independent 12-qubit tasks.
Writes play/sha_n_plan.json and play/sha_circuits/check_n{72,73,74}.qasm. Standard library only. Plan and simulation only: nothing is run on AWS, signed or published.

  python deck/sha_n_plan.py"""
import hashlib
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
RATES = {"per_task_usd": 0.30, "per_shot_usd_reported": {"IQM Garnet (20 qubits)": 0.00145, "IQM Emerald (54 qubits)": 0.0016, "IonQ Forte": 0.08}}
MIN_SHOTS_REPORTED = 10
JPY_PER_USD_ASSUMED = 150


def sha_n(data, n):
    """An n-bit digest of data, for any 1 <= n <= 512. SHAKE256 of (b'SHA-<n>' + 0x00 + data), truncated to n bits. The length is part of the input, so the digests for different n are unrelated."""
    if not 1 <= n <= 512:
        raise ValueError("n must be 1..512")
    nbytes = (n + 7) // 8
    raw = hashlib.shake_256(b"SHA-%d\x00" % n + data).digest(nbytes)
    return int.from_bytes(raw, "big") >> (8 * nbytes - n)


def qubits_for(n):
    return 3 * n - 1


def check_circuit(n):
    """Qubits: a = 0..n-1 (the incoming digest, bit i at qubit i), b = n..2n-1 (the stored digest), ancillas 2n..3n-3 (clean), flag = 3n-2. The flag ends as 1 exactly when a == b; a, b and the ancillas are restored. Gates: ('x', q), ('cx', c, t), ('ccx', c1, c2, t)."""
    if n < 2:
        raise ValueError("n >= 2")
    a = lambda i: i
    b = lambda i: n + i
    anc = lambda j: 2 * n + j
    flag = 3 * n - 2
    gates = [("cx", a(i), b(i)) for i in range(n)] + [("x", b(i)) for i in range(n)]
    if n == 2:
        gates.append(("ccx", b(0), b(1), flag))
    else:
        gates.append(("ccx", b(0), b(1), anc(0)))
        gates += [("ccx", anc(j - 1), b(j + 1), anc(j)) for j in range(1, n - 2)]
        gates.append(("ccx", anc(n - 3), b(n - 1), flag))
        gates += [("ccx", anc(j - 1), b(j + 1), anc(j)) for j in range(n - 3, 0, -1)]
        gates.append(("ccx", b(0), b(1), anc(0)))
    gates += [("x", b(i)) for i in range(n)] + [("cx", a(i), b(i)) for i in range(n)]
    return gates


def run_gates(gates, state):
    """Exact simulation of a reversible classical circuit on one basis state (a Python int, bit q = qubit q)."""
    for g in gates:
        if g[0] == "x":
            state ^= 1 << g[1]
        elif g[0] == "cx":
            if state >> g[1] & 1:
                state ^= 1 << g[2]
        else:
            if state >> g[1] & 1 and state >> g[2] & 1:
                state ^= 1 << g[3]
    return state


def check_digests(n, incoming, stored, gates=None):
    gates = check_circuit(n) if gates is None else gates
    out = run_gates(gates, incoming | (stored << n))
    flag = out >> (3 * n - 2) & 1
    clean = (out & ((1 << n) - 1)) == incoming and (out >> n & ((1 << n) - 1)) == stored and (out >> (2 * n) & ((1 << (n - 2)) - 1 if n > 2 else 0)) == 0
    return flag, clean


def resources(n):
    g = check_circuit(n)
    return {"n": n, "qubits": qubits_for(n), "x": sum(1 for x in g if x[0] == "x"), "cx": sum(1 for x in g if x[0] == "cx"), "ccx": sum(1 for x in g if x[0] == "ccx"), "at_least_201_qubits": qubits_for(n) >= 201}


def to_qasm(n):
    lines = ["OPENQASM 2.0;", 'include "qelib1.inc";', "qreg q[%d];" % qubits_for(n), "// reversible check of an %d-bit digest; the flag qubit %d ends as 1 exactly when the two digests are equal" % (n, 3 * n - 2)]
    for g in check_circuit(n):
        lines.append({"x": "x q[%d];", "cx": "cx q[%d],q[%d];", "ccx": "ccx q[%d],q[%d],q[%d];"}[g[0]] % g[1:])
    return "\n".join(lines) + "\n"


def parse_qasm(text):
    import re
    gates = []
    for ln in text.splitlines():
        m = re.match(r"(x|cx|ccx) (q\[\d+\](?:,q\[\d+\])*);", ln)
        if m:
            gates.append((m.group(1),) + tuple(int(v) for v in re.findall(r"q\[(\d+)\]", m.group(2))))
    return gates


def collision(bits):
    """The first birthday collision of sha_n on the inputs 0, 1, 2, ... (deterministic)."""
    seen = {}
    i = 0
    while True:
        d = sha_n(i.to_bytes(8, "big"), bits)
        if d in seen:
            return {"bits": bits, "input_a": seen[d], "input_b": i, "digest": d, "trials": i + 1}
        seen[d] = i
        i += 1


def expected_trials(n):
    return math.sqrt(math.pi / 2) * 2 ** (n / 2)


def card_integrity():
    out = []
    for c in range(16):
        raw = (HERE / ("play/qcard12/qcard12_%02d.json" % c)).read_bytes()
        bad = bytearray(raw)
        bad[len(bad) // 2] ^= 1
        row = {"card": c}
        for n in (72, 73, 74):
            stored = sha_n(raw, n)
            ok = check_digests(n, sha_n(raw, n), stored)
            tam = check_digests(n, sha_n(bytes(bad), n), stored)
            row["n%d" % n] = {"intact_flag": ok[0], "tampered_flag": tam[0], "clean": ok[1] and tam[1]}
        out.append(row)
    return out


def quote():
    rows = []
    for dev, rate in RATES["per_shot_usd_reported"].items():
        for machine, tasks in (("lenia_os", 62), ("tleibniz_OS", 63)):
            for shots in (1, MIN_SHOTS_REPORTED):
                usd = round(tasks * (RATES["per_task_usd"] + shots * rate), 2)
                rows.append({"device": dev, "machine_as_tiling": machine, "tasks": tasks, "shots_per_task": shots, "usd": usd, "jpy_assumed": round(usd * JPY_PER_USD_ASSUMED), "one_shot_allowed_on_qpu": False if shots == 1 else None})
    both = {dev: round(125 * (RATES["per_task_usd"] + MIN_SHOTS_REPORTED * rate), 2) for dev, rate in RATES["per_shot_usd_reported"].items()}
    return {"interpretations": {"shot_duration_0_03_s": "not settable: shots are a count; the elapsed time of each task is recorded instead", "budget_0_03_usd": "below the per-task fee of 0.30 USD, so not even one task fits"}, "plan": "each machine as independent 12-qubit card tasks at the minimum number of shots a device allows (reported as 10; a single shot may be refused)", "rows": rows,
            "both_machines_125_tasks_at_min_shots_usd": both, "jpy_per_usd_assumed": JPY_PER_USD_ASSUMED, "rates_source": "reported (search summaries of the AWS pricing page, unopened); verify on the current page; a spending limit must be set first",
            "sha_circuits_sent_to_aws": False, "why": "the 215-, 218- and 221-qubit circuits exceed every listed gate device (reported 20, 54, 84, perhaps 108); they are simulated exactly on a classical machine instead"}


def build():
    n_rows = []
    for n in (72, 73, 74):
        n_rows.append({"name": "SHA-%d" % n, "bits": n, "standard": False, "found_in_search": False, "collision_security_bits": n / 2, "preimage_security_bits": n, "meets_112_bit_signature_hash_floor": n / 2 >= 112,
                       "expected_birthday_trials": round(expected_trials(n)), "hours_at_1e6_per_s": round(expected_trials(n) / 1e6 / 3600, 1), "seconds_at_1e9_per_s_assumed": round(expected_trials(n) / 1e9, 1)})
    return {"format": "sha-n-plan/1", "isProvisional": True,
            "note": "Plan and exact classical simulation only. SHA-72, SHA-73 and SHA-74 were not found as published standards; sha_n is a function written for any length n from SHAKE256 and is a name used only in this project, not a NIST standard. Nothing is run on AWS, signed or published, and Claude has no AWS access and no keys. A quantum circuit cannot keep another circuit secret; the circuit here only detects tampering. The AWS rates are reported, not verified. No key, token or address is stored. No pressure.",
            "games_note": "each game's design and controller will be done separately once the Cure-API .com front-end page exists (the owner's plan)",
            "search": {"sha_72_73_74": "no source found; perhaps a typo, an internal label or a hypothesis", "standard_families_reported": {"FIPS 180-4": ["SHA-1", "SHA-224", "SHA-256", "SHA-384", "SHA-512", "SHA-512/224", "SHA-512/256"], "FIPS 202": ["SHA3-224", "SHA3-256", "SHA3-384", "SHA3-512", "SHAKE128", "SHAKE256"]}, "signature_hash_floor_reported": "NIST disallowed digital-signature creation with a hash security below 112 bits after 2013",
                       "signature_standards_general_knowledge_unverified": {"FIPS 186-5": "DSA, RSA, ECDSA (EdDSA) with SHA-2 or SHA-3", "FIPS 204 (ML-DSA)": "uses SHAKE internally", "FIPS 205 (SLH-DSA)": "SHAKE or SHA-2 variants"}},
            "sha_n": {"definition": "SHAKE256(b'SHA-<n>' + 0x00 + data) truncated to n bits", "any_n": [1, 512], "rows": n_rows,
                      "signature_method": {"hash_then_sign": "sig = Sign(holder key, H(message)); the weakest link sets the strength", "with_72_to_74_bits": "unsafe: a collision costs about 2^36 hashes, so an attacker can make two documents with one digest; these lengths are acceptable for a checksum against accidents only, not for a signature", "recommended": "a 256-bit digest (SHA-256 or SHA3-256) signed with the holder's own key (Ed25519, as planned); a post-quantum scheme (ML-DSA or SLH-DSA) is still undecided", "signed_by_claude": False}},
            "check_circuit": {"qubits_formula": "3n - 1", "min_n_for_201_qubits": 68, "resources": [resources(n) for n in (72, 73, 74)], "layout": "a = 0..n-1, b = n..2n-1, ancillas 2n..3n-3, flag = 3n-2", "simulated_exactly": True, "run_on_hardware": False,
                              "what_it_protects": "it detects tampering (the flag is 1 only if the digests match); it does not hide or encrypt anything", "qasm_files": ["play/sha_circuits/check_n72.qasm", "play/sha_circuits/check_n73.qasm", "play/sha_circuits/check_n74.qasm"]},
            "qcard12_integrity": card_integrity(),
            "birthday_demo": {"rows": [collision(b) for b in (24, 32)], "note": "a collision of a short truncation is found in about 2^(n/2) tries; the same method scales to 72 to 74 bits, which is why they are unsafe for signing"},
            "aws_quote": quote(), "statuses": {"run_on_aws": False, "signed": False, "published": False}}


def check(d):
    if d["format"] != "sha-n-plan/1":
        raise ValueError("format")
    if any(not r["at_least_201_qubits"] for r in d["check_circuit"]["resources"]) or [r["qubits"] for r in d["check_circuit"]["resources"]] != [215, 218, 221]:
        raise ValueError("215, 218 and 221 qubits")
    return True


if __name__ == "__main__":
    d = build()
    check(d)
    (HERE / "play/sha_n_plan.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for n in (72, 73, 74):
        (HERE / ("play/sha_circuits/check_n%d.qasm" % n)).write_text(to_qasm(n), encoding="utf-8")
    print("wrote play/sha_n_plan.json and 3 qasm files")
