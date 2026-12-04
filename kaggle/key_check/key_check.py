"""Kaggle key check: Gemini quota + IBM Quantum snapshot, keys stay in Kaggle Secrets.

Runs as a private Kaggle script with internet on. Reads, if attached
(Add-ons → Secrets):
    GEMINI_API_KEY         Google AI Studio key (generativelanguage.googleapis.com)
    IBM_QUANTUM_TOKEN      IBM Cloud API key
    IBM_QUANTUM_INSTANCE   instance (CRN)
Writes to /kaggle/working:
    key_check.json   per service: ok / skipped / error, HTTP status, model list,
                     token usage of a one-line test call. Never a key or the CRN.
    qpu.json         qpusnapshot/1 (backend name, qubits, operational, queue),
                     the same format as `cure ibm-setup --verify --snapshot`.
Then locally:  ppc qpu-check qpu.json --input ppc_sdk/data/inputs/sample_input.json
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

OUT = "/kaggle/working" if os.path.isdir("/kaggle/working") else "."
GEMINI = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_MODEL = os.environ.get("CHECK_GEMINI_MODEL", "gemini-3.8-flash")


def secret(name: str) -> str | None:
    try:
        from kaggle_secrets import UserSecretsClient
        return UserSecretsClient().get_secret(name) or None
    except Exception:
        return os.environ.get(name) or None


def scrub(text: str, *secrets: str | None) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "<redacted>")
    return text[:300]


def gemini_call(key: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    req = urllib.request.Request(f"{GEMINI}/{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"x-goog-api-key": key, "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def check_gemini(key: str | None) -> dict:
    if not key:
        return {"status": "skipped", "why": "secret GEMINI_API_KEY not attached"}
    code, doc = gemini_call(key, "GET", "models?pageSize=200")
    if code != 200:
        return {"status": "error", "step": "list models", "http": code,
                "message": scrub(str(doc.get("error", {}).get("message", "")), key)}
    names = sorted(m["name"].removeprefix("models/") for m in doc.get("models", [])
                   if "generateContent" in m.get("supportedGenerationMethods", []))
    res = {"status": "ok", "models": names, "model": GEMINI_MODEL, "listed": GEMINI_MODEL in names, "attempts": []}
    body = {"contents": [{"parts": [{"text": "Reply with the single word OK."}]}],
            "generationConfig": {"maxOutputTokens": 16}}
    for wait in (0, 10, 30):
        time.sleep(wait)
        code, doc = gemini_call(key, "POST", f"models/{GEMINI_MODEL}:generateContent", body)
        res["attempts"].append(code)
        if code == 200:
            res["usage"] = doc.get("usageMetadata", {})
            return res
        res["message"] = scrub(str(doc.get("error", {}).get("message", "")), key)
        if code not in (429, 500, 503):
            break
    res["status"] = "error"
    res["http"] = code
    return res


def check_ibm(token: str | None, instance: str | None, taken_at: str) -> tuple[dict, dict | None]:
    if not (token and instance):
        return {"status": "skipped", "why": "secrets IBM_QUANTUM_TOKEN and IBM_QUANTUM_INSTANCE not both attached"}, None
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "qiskit-ibm-runtime"], check=True)
        from qiskit_ibm_runtime import QiskitRuntimeService
        channel = "ibm_quantum_platform" if instance.startswith("crn:") else "ibm_quantum"
        service = QiskitRuntimeService(channel=channel, token=token, instance=instance)
        rows = []
        for b in service.backends():
            if getattr(b, "simulator", False):
                continue
            q, op = None, None
            try:
                st = b.status()
                q, op = st.pending_jobs, bool(st.operational)
            except Exception:
                pass
            n = getattr(b, "num_qubits", None)
            rows.append({"name": str(b.name), "qubits": n if isinstance(n, int) else None,
                         "operational": op, "queue": q})
    except Exception as e:
        return {"status": "error", "error": type(e).__name__, "message": scrub(str(e), token, instance)}, None
    snap = {"format": "qpusnapshot/1", "taken_at": taken_at, "channel": channel,
            "qpu_backends": sorted(rows, key=lambda r: r["name"])}
    return {"status": "ok", "backends": len(rows)}, snap


def main() -> None:
    taken_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    token, instance = secret("IBM_QUANTUM_TOKEN"), secret("IBM_QUANTUM_INSTANCE")
    ibm, snap = check_ibm(token, instance, taken_at)
    report = {"taken_at": taken_at, "gemini": check_gemini(secret("GEMINI_API_KEY")), "ibm": ibm}
    text = json.dumps(report, indent=2, ensure_ascii=False)
    for s in (token, instance):  # last guard: nothing secret leaves the notebook
        assert not s or s not in text
    with open(f"{OUT}/key_check.json", "w") as fh:
        fh.write(text + "\n")
    if snap:
        with open(f"{OUT}/qpu.json", "w") as fh:
            json.dump(snap, fh, indent=2)
    print(text)


if __name__ == "__main__":
    main()
