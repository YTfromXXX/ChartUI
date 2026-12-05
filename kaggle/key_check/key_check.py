"""Kaggle key check: Gemini quota + IBM Quantum snapshot, keys stay in Kaggle Secrets.

Runs as a private Kaggle script with internet on. Reads, if attached
(Add-ons → Secrets):
    GEMINI_API_KEY         Google AI Studio key, or a Google Cloud API key with the
                           Vertex AI API enabled (tried second, express mode).
                           Not the ADC file: that holds a personal refresh token.
    IBM_QUANTUM_TOKEN      IBM Cloud API key
    IBM_QUANTUM_INSTANCE   instance (CRN)
    MAPBOX_ACCESS_TOKEN    Mapbox access token (public "pk." is enough; never the
                           account password)
    GEMINI_CANDY_FLASH__API_KEY
                           the key Sonnet-Score maintains for the Candy Flash lane.
                           For now its value is the literal "Placeholder": the lane
                           runs on synthetic data and no call is made with it.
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
VERTEX = "https://aiplatform.googleapis.com/v1"     # Vertex AI API key (Google Cloud console), express mode
GEMINI_MODEL = os.environ.get("CHECK_GEMINI_MODEL", "gemini-3.8-flash")
MAPBOX = "https://api.mapbox.com"
# one fixed baseline route for the car-nav timing log: Tokyo Station -> Koenji Station (lon,lat)
MAPBOX_ROUTE = "139.7671,35.6812;139.6496,35.7056"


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


def gemini_call(key: str, method: str, path: str, body: dict | None = None, base: str = GEMINI) -> tuple[int, dict]:
    req = urllib.request.Request(f"{base}/{path}", method=method,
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
        studio = {"http": code, "message": scrub(str(doc.get("error", {}).get("message", "")), key)}
        return check_vertex(key, studio)
    names = sorted(m["name"].removeprefix("models/") for m in doc.get("models", [])
                   if "generateContent" in m.get("supportedGenerationMethods", []))
    res = {"status": "ok", "endpoint": "ai_studio", "models": names, "model": GEMINI_MODEL, "listed": GEMINI_MODEL in names, "attempts": []}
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


def mapbox_get(path: str, token: str) -> tuple[int, dict, float]:
    sep = "&" if "?" in path else "?"
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(f"{MAPBOX}/{path}{sep}access_token={token}", timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}"), time.perf_counter() - t0
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), time.perf_counter() - t0
        except ValueError:
            return e.code, {}, time.perf_counter() - t0
    except (urllib.error.URLError, TimeoutError) as e:     # network off / DNS: report, never the URL (it holds the token)
        return 0, {"code": type(e).__name__}, time.perf_counter() - t0


def check_mapbox(token: str | None) -> dict:
    if not token:
        return {"status": "skipped", "why": "secret MAPBOX_ACCESS_TOKEN not attached"}
    code, doc, _ = mapbox_get("tokens/v2", token)
    kind = doc.get("token", {}).get("usage")          # "pk" public / "sk" secret / "tk" temporary
    res = {"status": "ok" if doc.get("code") == "TokenValid" else "error", "http": code,
           "token_check": doc.get("code"), "kind": kind,
           "scopes": sorted(doc.get("token", {}).get("scopes", []))}
    if kind == "sk":
        res["warning"] = "secret (sk) token: a public pk token is enough for routing; keep sk for uploads only"
    if res["status"] != "ok":
        return res
    code, doc, secs = mapbox_get(f"directions/v5/mapbox/driving/{MAPBOX_ROUTE}?overview=false", token)
    route = (doc.get("routes") or [{}])[0]
    res["route"] = {"http": code, "code": doc.get("code"), "profile": "driving", "points": MAPBOX_ROUTE,
                    "distance_m": route.get("distance"), "duration_s": route.get("duration"),
                    "request_s": round(secs, 3)}
    return res


def check_vertex(key: str, studio: dict) -> dict:
    """The key was refused by AI Studio: try it as a Google Cloud (Vertex AI) API key."""
    body = {"contents": [{"role": "user", "parts": [{"text": "Reply with the single word OK."}]}],
            "generationConfig": {"maxOutputTokens": 16}}
    code, doc = gemini_call(key, "POST", f"publishers/google/models/{GEMINI_MODEL}:generateContent", body, VERTEX)
    res = {"endpoint": "vertex_express", "model": GEMINI_MODEL, "http": code, "ai_studio": studio}
    if code == 200:
        return {"status": "ok", **res, "usage": doc.get("usageMetadata", {})}
    return {"status": "error", **res, "message": scrub(str(doc.get("error", {}).get("message", "")), key)}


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


def check_candy(value: str | None) -> dict:
    """Mode only (same rule as ppc_sdk/candy.py); the Placeholder lane makes no call."""
    if not value or not value.strip():
        return {"status": "skipped", "why": "secret GEMINI_CANDY_FLASH__API_KEY not attached", "mode": "synthetic"}
    v = value.strip()
    if v == "Placeholder":
        return {"status": "ok", "key": "placeholder", "mode": "synthetic"}
    if v.startswith("candy1.") and v.count(".") == 2:
        return {"status": "ok", "key": "token", "mode": "token", "note": "Sonnet-Score credential; checked offline, not sent anywhere"}
    if v.startswith("AIza") and len(v) == 39:
        return {"status": "ok", "key": "gemini", "mode": "live", "note": "live lane not wired yet; not called"}
    return {"status": "error", "key": "invalid", "mode": "synthetic"}


def main() -> None:
    taken_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    token, instance = secret("IBM_QUANTUM_TOKEN"), secret("IBM_QUANTUM_INSTANCE")
    ibm, snap = check_ibm(token, instance, taken_at)
    gemini_key, mapbox_token = secret("GEMINI_API_KEY"), secret("MAPBOX_ACCESS_TOKEN")
    candy_key = secret("GEMINI_CANDY_FLASH__API_KEY")
    report = {"taken_at": taken_at, "gemini": check_gemini(gemini_key), "ibm": ibm,
              "mapbox": check_mapbox(mapbox_token), "candy_flash": check_candy(candy_key)}
    text = json.dumps(report, indent=2, ensure_ascii=False)
    for s in (token, instance, gemini_key, mapbox_token, candy_key if candy_key != "Placeholder" else None):  # last guard: nothing secret leaves the notebook
        assert not s or s not in text
    with open(f"{OUT}/key_check.json", "w") as fh:
        fh.write(text + "\n")
    if snap:
        with open(f"{OUT}/qpu.json", "w") as fh:
            json.dump(snap, fh, indent=2)
    print(text)


if __name__ == "__main__":
    main()
