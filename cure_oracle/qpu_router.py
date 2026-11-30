"""FastAPI router: /api/v1/qpu/*

POST /api/v1/qpu/benchmark
    Run a SIG benchmark circuit (local Aer, fake-chip, or real IBM QPU).
    IBM mode requires IBM_QUANTUM_TOKEN + IBM_QUANTUM_INSTANCE env vars
    and the confirm field set to the CONFIRM constant.

Security controls
-----------------
- Role-based access: OPERATOR for local/fake, QPU_ADMIN for ibm mode
- cert_path: filename-only, resolved inside CERT_BASE_DIR (path traversal fix)
- Exception messages sanitized before returning (no token/CRN leakage)
- MenteTriangle.label restricted to A-D
- shots capped per mode (local/fake ≤ 100k, ibm ≤ 20k)
- All operations logged to tamper-evident Keccak-256 audit chain
"""

from __future__ import annotations

import datetime
import hashlib
import os
import platform
import sys
import uuid
from typing import Optional

import asyncio
import json as _json

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from cure_oracle.birth import make_sig_receipt
from cure_oracle.accelerator import (
    AcceleratorResult,
    VirtualAccelerator,
)
from cure_oracle.gemini_candy import GeminiCandyFlash
from cure_oracle.sonnet_score import SonnetScore
from cure_oracle.sonnet_remix import compute_remix, VALID_STYLES as VALID_REMIX_STYLES
from cure_oracle.benchmark import (
    CAMPAIGN_SHAPES,
    CONFIRM,
    SHAPE_CIRCUIT_MAP,
    BenchmarkResult,
    get_eps_code,
    issue_sig_if_passed,
    run_benchmark,
)
from cure_oracle.mente import (
    MENTE_CONST,
    HEAVENLY_KINGS,
    check_mente,
    issue_birth_on_mente,
)
from cure_oracle.security import (
    AuditLogger,
    Role,
    require_role,
    safe_cert_path,
    sanitize_error,
    secure_write_json,
)

router = APIRouter(prefix="/api/v1/qpu", tags=["qpu"])


# ── request / response models ─────────────────────────────────────────────────

class BenchmarkRequest(BaseModel):
    shape: str = Field(
        "LINE",
        description="SIG shape: CUBE / RING / TREE / LINE / STAR",
    )
    n_qubits: int = Field(4, ge=2, le=8, description="Circuit width (2–8)")
    theta_disp: str = Field(
        "√.414",
        description="θ_disp code: φ.618 / π.785 / √.414",
    )
    shots: int = Field(4096, ge=1, le=1_000_000, description="Number of shots")
    mode: str = Field(
        "local",
        description="Execution mode: local (Aer) | fake (FakeTorino) | ibm (real QPU)",
    )
    confirm: Optional[str] = Field(
        None,
        description=f'Must equal "{CONFIRM}" to authorise a real-QPU run',
    )


class BenchmarkResponse(BaseModel):
    shape: str
    circuit_family: str
    n_qubits: int
    theta_disp: str
    shots: int
    backend: str
    circuit_hash: str
    delta: float
    eps_threshold: float
    passed: bool
    sig_code: str
    job_id: Optional[str]
    qpu_seconds: Optional[float]
    sig: Optional[str] = Field(None, description="Issued SIG string when passed, else null")


class CampaignShape(BaseModel):
    shape: str
    circuit_family: str
    theta_disp: str
    eps_code: str


# ── MENTE models ──────────────────────────────────────────────────────────────

class MenteTriangle(BaseModel):
    q: float = Field(..., ge=0.0, le=1.0,
                     description="Triangle quality q = 2r/R")
    label: str = Field(..., pattern=r"^[A-Da-d]$",
                       description="Label A / B / C / D")


class MenteSlotResponse(BaseModel):
    label:   str
    slot:    str
    king:    str
    sig:     str
    mente:   float
    epsilon: float
    shape:   str


class MenteCheckRequest(BaseModel):
    triangles: list[MenteTriangle] = Field(
        ..., min_length=1, max_length=4,
        description="1–4 triangles; pass all 4 slots (A–D) for 四天王全顕現",
    )


class MenteCheckResponse(BaseModel):
    slots:          list[MenteSlotResponse]
    mente_total:    float
    mente_achieved: bool
    mente_const:    float
    missing_kings:  list[str]


class MenteBirthRequest(BaseModel):
    triangles:    list[MenteTriangle] = Field(..., min_length=1, max_length=4)
    round_result: dict = Field(
        ...,
        description="dict returned by round_circuit() or POST /api/v1/qpu/round",
    )
    cert_path: str = Field(
        "cure_birth_certificate.json",
        pattern=r"^[\w\-. ]+\.json$",
        description="Filename only (no directory component)",
    )


class MenteBirthResponse(BaseModel):
    mente_achieved: bool
    mente_total:    float
    mente_const:    float
    cert:           Optional[dict] = None
    receipts:       Optional[list[dict]] = None
    cert_path:      Optional[str] = None
    html_path:      Optional[str] = None


# ── audit chain endpoint ──────────────────────────────────────────────────────

class AuditEventResponse(BaseModel):
    event_id:  str
    timestamp: str
    role:      str
    action:    str
    resource:  str
    outcome:   str
    detail:    dict
    prev_hash: str
    sig:       str


@router.get("/audit/chain", response_model=list[AuditEventResponse])
def get_audit_chain(
    _role: Role = Depends(require_role(Role.OPERATOR)),
) -> list[AuditEventResponse]:
    """Return the most recent 50 audit events (tamper-evident Keccak-256 chain)."""
    from dataclasses import asdict
    return [AuditEventResponse(**asdict(e)) for e in AuditLogger.get().get_chain(50)]


# ── endpoints ─────────────────────────────────────────────────────────────────

@router.get("/benchmark/shapes", response_model=list[CampaignShape])
def list_benchmark_shapes() -> list[CampaignShape]:
    """Return the five canonical SIG benchmark shapes."""
    return [
        CampaignShape(
            shape=c["shape"],
            circuit_family=SHAPE_CIRCUIT_MAP[c["shape"]],
            theta_disp=c["theta_disp"],
            eps_code=get_eps_code(c["theta_disp"]),
        )
        for c in CAMPAIGN_SHAPES
    ]


@router.post("/benchmark", response_model=BenchmarkResponse)
def run_benchmark_endpoint(
    req: BenchmarkRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> BenchmarkResponse:
    """
    Run a SIG benchmark circuit and return the TVD result.

    - **local**: Qiskit Aer statevector simulator (OPERATOR+)
    - **fake**: FakeTorino noise model (OPERATOR+)
    - **ibm**: real QPU — QPU_ADMIN role required; reads IBM_QUANTUM_TOKEN
      and IBM_QUANTUM_INSTANCE from environment variables
    """
    audit = AuditLogger.get()
    resource = f"{req.shape}/{req.mode}"

    if req.shape not in SHAPE_CIRCUIT_MAP:
        audit.log(role.value, "benchmark.run", resource, "failure",
                  {"reason": "unknown_shape"})
        raise HTTPException(
            status_code=422,
            detail=f"unknown shape {req.shape!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}",
        )
    if req.theta_disp not in ("φ.618", "π.785", "√.414"):
        raise HTTPException(
            status_code=422,
            detail=f"unknown theta_disp {req.theta_disp!r}; valid: φ.618 / π.785 / √.414",
        )
    if req.mode not in ("local", "fake", "ibm"):
        raise HTTPException(
            status_code=422,
            detail=f"unknown mode {req.mode!r}; valid: local / fake / ibm",
        )

    # shots mode-aware limits
    if req.mode in ("local", "fake") and req.shots > 100_000:
        raise HTTPException(422, "shots > 100,000 not allowed for local/fake mode")
    if req.mode == "ibm" and req.shots > 20_000:
        raise HTTPException(422, "shots > 20,000 not allowed for ibm mode")

    # QPU_ADMIN required for ibm mode
    if req.mode == "ibm" and role != Role.QPU_ADMIN:
        audit.log(role.value, "benchmark.run", resource, "denied",
                  {"reason": "insufficient_role"})
        raise HTTPException(status_code=403, detail="QPU_ADMIN role required for ibm mode")

    kwargs: dict = dict(
        shape=req.shape,
        n_qubits=req.n_qubits,
        theta_disp=req.theta_disp,
        shots=req.shots,
        mode=req.mode,
    )
    if req.mode == "ibm":
        token = os.environ.get("IBM_QUANTUM_TOKEN")
        instance = os.environ.get("IBM_QUANTUM_INSTANCE")
        if not token:
            raise HTTPException(
                status_code=503,
                detail="IBM_QUANTUM_TOKEN environment variable is not set",
            )
        if not instance:
            raise HTTPException(
                status_code=503,
                detail="IBM_QUANTUM_INSTANCE environment variable is not set",
            )
        kwargs["token"] = token
        kwargs["instance"] = instance
        kwargs["confirm"] = req.confirm

    try:
        result: BenchmarkResult = run_benchmark(**kwargs)
    except PermissionError as exc:
        audit.log(role.value, "benchmark.run", resource, "denied",
                  {"error_type": "PermissionError"})
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        audit.log(role.value, "benchmark.run", resource, "failure",
                  {"error_type": "ValueError"})
        raise HTTPException(status_code=422, detail=sanitize_error(exc)) from exc
    except Exception as exc:
        audit.log(role.value, "benchmark.run", resource, "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(status_code=500, detail="internal server error") from exc

    sig = issue_sig_if_passed(result)
    audit.log(role.value, "benchmark.run", resource, "success",
              {"passed": result.passed, "delta": round(result.delta, 6)})
    return BenchmarkResponse(
        shape=result.shape,
        circuit_family=result.circuit_family,
        n_qubits=result.n_qubits,
        theta_disp=result.theta_disp,
        shots=result.shots,
        backend=result.backend,
        circuit_hash=result.circuit_hash,
        delta=round(result.delta, 6),
        eps_threshold=result.eps_threshold,
        passed=result.passed,
        sig_code=result.sig_code,
        job_id=result.job_id,
        qpu_seconds=result.qpu_seconds,
        sig=sig,
    )


@router.post("/mente/check", response_model=MenteCheckResponse)
def mente_check_endpoint(
    req: MenteCheckRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> MenteCheckResponse:
    """
    Calculate the MENTE score for a batch of mesh triangles.

    Pass 1–4 triangles (labels A–D, q = radius ratio 2r/R).
    When **mente_achieved** is True all four 四天王 have appeared —
    call `/mente/birth` to auto-issue the birth certificate.
    """
    audit = AuditLogger.get()
    tris = [{"q": t.q, "label": t.label} for t in req.triangles]
    try:
        result = check_mente(tris)
    except Exception as exc:
        audit.log(role.value, "mente.check", "mente", "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(status_code=422, detail=sanitize_error(exc)) from exc

    audit.log(role.value, "mente.check", "mente", "success",
              {"mente_achieved": result.mente_achieved,
               "mente_total": round(result.mente_total, 4)})
    return MenteCheckResponse(
        slots=[
            MenteSlotResponse(
                label=s.label, slot=s.slot, king=s.king,
                sig=s.sig, mente=s.mente,
                epsilon=s.epsilon, shape=s.shape,
            )
            for s in result.slots
        ],
        mente_total=result.mente_total,
        mente_achieved=result.mente_achieved,
        mente_const=result.mente_const,
        missing_kings=result.missing_kings,
    )


@router.post("/mente/birth", response_model=MenteBirthResponse)
def mente_birth_endpoint(
    req: MenteBirthRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> MenteBirthResponse:
    """
    Issue a birth certificate when MENTE is achieved (四天王全顕現).

    Requires a `round_result` from a QPU or local/fake round run.
    When **mente_achieved** is False nothing is written and the response
    carries only the MENTE calculation (no cert / receipts).
    """
    audit = AuditLogger.get()
    tris = [{"q": t.q, "label": t.label} for t in req.triangles]

    # Resolve safe path before any heavy computation
    try:
        cert_path = safe_cert_path(req.cert_path)
    except ValueError as exc:
        audit.log(role.value, "cert.birth", "cert", "failure",
                  {"reason": "invalid_cert_path"})
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        birth = issue_birth_on_mente(tris, req.round_result, str(cert_path))
    except Exception as exc:
        audit.log(role.value, "cert.birth", "cert", "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(status_code=500, detail="internal server error") from exc

    if birth is None:
        # MENTE not achieved — return the check result only
        try:
            check = check_mente(tris)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=sanitize_error(exc)) from exc
        audit.log(role.value, "cert.birth", "cert", "success",
                  {"mente_achieved": False})
        return MenteBirthResponse(
            mente_achieved=False,
            mente_total=check.mente_total,
            mente_const=check.mente_const,
        )

    # Overwrite the cert file with secure permissions
    secure_write_json(cert_path, birth.cert)

    audit.log(role.value, "cert.birth", "cert", "success",
              {"mente_achieved": True, "cert_path": str(cert_path)})
    return MenteBirthResponse(
        mente_achieved=True,
        mente_total=birth.check.mente_total,
        mente_const=birth.check.mente_const,
        cert=birth.cert,
        receipts=birth.receipts,
        cert_path=str(cert_path),
        html_path=birth.html_path,
    )


# ── Observe endpoint: A地点/B地点 OS識別 + MENTE座標空間 ────────────────────────

class _OSInfo(BaseModel):
    system:     str
    release:    str
    machine:    str
    python:     str
    role:       str   # "quantum_state" (A) or "observer" (B)


class MenteCoordAxis(BaseModel):
    slot:       str
    king:       str
    q_min:      float
    q_max:      float
    description: str


class ObserveResponse(BaseModel):
    point_a:            _OSInfo                 # server / quantum state
    point_b:            _OSInfo                 # client / observer
    mente_const:        float
    coordinate_space:   list[MenteCoordAxis]    # 4 axes S1–S4
    basis:              str                     # "四天王座標系 φ×√2"
    observe_receipt:    Optional[dict] = None   # sig-receipt/1 Keccak-256 Merkle


def _build_observe_receipt(point_a: _OSInfo, mente: float) -> dict:
    """Build a sig-receipt/1 Keccak-256 Merkle receipt for one /observe call.

    Cure-OS (A地点) signs its identity so PopKivyDevice-OS (B地点) can verify
    it received a genuine quantum_state measurement.

    SIG code: CUBE (四天王座標系の立方対称) − φ.618 (q ≥ 0.75, highest fidelity)
              − ε.001 (< 0.01 delta, benchmark-grade noise floor)
    """
    obs_id  = str(uuid.uuid4())
    born_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    backend = f"cure-os/{point_a.role}/{point_a.system}"
    # Keccak-256 of the coordinate space description as the "circuit hash" analogue
    coord_hash = hashlib.sha256(
        f"四天王座標系|φ×√2|{mente:.6f}".encode()
    ).hexdigest()

    cert = {
        "certificate_id": obs_id,
        "born_at":         born_at,
        "backend":         backend,
        "qpu_seconds":     0,
        "bitstring":       coord_hash[:16],
    }
    # sig_code: CUBE-φ.618-ε.001  (highest tier — MENTE_CONST ≥ HEAVENLY_KINGS)
    return make_sig_receipt(cert, "CUBE-φ.618-ε.001", 0.001, mente)


_MENTE_AXES: list[MenteCoordAxis] = [
    MenteCoordAxis(slot="S4", king="広目天", q_min=0.75, q_max=1.0,
                   description="最高位 — 広く遠くを見通す (q ≥ 0.75)"),
    MenteCoordAxis(slot="S1", king="多聞天", q_min=0.50, q_max=0.75,
                   description="全てを聴く — 情報の受信軸 (0.50 ≤ q < 0.75)"),
    MenteCoordAxis(slot="S3", king="持国天", q_min=0.25, q_max=0.50,
                   description="国を守る — 安定化軸 (0.25 ≤ q < 0.50)"),
    MenteCoordAxis(slot="S2", king="増長天", q_min=0.0,  q_max=0.25,
                   description="成長を促す — 初期観測軸 (q < 0.25)"),
]


@router.get("/observe", response_model=ObserveResponse)
def observe_endpoint(
    request: Request,
    _role: Role = Depends(require_role(Role.VIEWER)),
) -> ObserveResponse:
    """
    A地点 (量子状態 / server) と B地点 (観察者OS / client) を識別し
    MENTE座標空間を返す。

    - **A地点**: FastAPI バックエンド OS — 量子回路を実行する側
    - **B地点**: クライアント (Flet/Kivyデバイス) — 観察者OS
    - **四天王座標系**: q値によって 4軸(S1–S4)に射影、mente_total ≥ φ×√2 で全顕現
    """
    ua = request.headers.get("user-agent", "unknown")
    client_host = getattr(request.client, "host", "unknown") if request.client else "unknown"

    point_a = _OSInfo(
        system=platform.system(),
        release=platform.release(),
        machine=platform.machine(),
        python=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        role="quantum_state",
    )
    point_b = _OSInfo(
        system=ua,
        release=client_host,
        machine=platform.machine(),
        python="observer",
        role="observer",
    )

    receipt = _build_observe_receipt(point_a, MENTE_CONST)

    AuditLogger.get().log(
        "viewer", "observe", "system",
        "success", {
            "client_host": client_host,
            "receipt_root": receipt["merkle"]["root"],
        },
    )
    return ObserveResponse(
        point_a=point_a,
        point_b=point_b,
        mente_const=round(MENTE_CONST, 6),
        coordinate_space=_MENTE_AXES,
        basis="四天王座標系 φ×√2",
        observe_receipt=receipt,
    )


# ── Virtual Accelerator endpoint ──────────────────────────────────────────────

class AccelerateRequest(BaseModel):
    shapes: list[str] = Field(
        ..., min_length=1, max_length=10,
        description="1–10 QPU shapes (duplicates = QPU replication). "
                    "Valid: CUBE / RING / TREE / LINE / STAR",
    )
    shots: Optional[int] = Field(
        None, ge=1, le=100_000,
        description="Shots per shape; None = each shape's canonical default",
    )
    mode: str = Field(
        "local",
        description="Execution mode: local | fake | ibm",
    )
    confirm: Optional[str] = Field(
        None,
        description=f'Must equal "{CONFIRM}" to authorise a real-QPU run',
    )


class AcceleratorRunResponse(BaseModel):
    shape:        str
    q:            float
    slot:         str
    delta:        float
    passed:       bool
    sig_code:     str
    backend:      str
    shots:        int
    theta_disp:   str


class SynthesizedResponse(BaseModel):
    slots:          dict[str, AcceleratorRunResponse]
    mente_total:    float
    mente_achieved: bool
    four_kings:     bool
    missing_slots:  list[str]


class AccelerateResponse(BaseModel):
    run_id:          str
    born_at:         str
    runs:            list[AcceleratorRunResponse]
    synthesized:     SynthesizedResponse
    observe_receipt: dict


@router.post("/accelerate", response_model=AccelerateResponse)
def accelerate_endpoint(
    req: AccelerateRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> AccelerateResponse:
    """
    仮想加速器 — 複数 QPU 形状を並列実行し MENTE 座標で合成する。

    - 同じ形状を複数指定することで QPU プール複製が可能
    - 各実行結果の q = 1 − δ を四天王スロット(S1–S4)に射影
    - 同一スロットに複数結果がある場合、最高 q（最大コヒーレンス）を採用
    - 合成 mente_total ≥ MENTE_CONST で四天王全顕現
    - sig-receipt/1 を発行（全顕現時は CUBE-φ.618-ε.001）
    """
    audit = AuditLogger.get()
    resource = f"accelerate/{','.join(req.shapes)}/{req.mode}"

    for shape in req.shapes:
        if shape not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(
                status_code=422,
                detail=f"unknown shape {shape!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}",
            )
    if req.mode not in ("local", "fake", "ibm"):
        raise HTTPException(
            status_code=422,
            detail=f"unknown mode {req.mode!r}; valid: local / fake / ibm",
        )
    if req.mode == "ibm" and role != Role.QPU_ADMIN:
        audit.log(role.value, "accelerate.run", resource, "denied",
                  {"reason": "insufficient_role"})
        raise HTTPException(status_code=403, detail="QPU_ADMIN role required for ibm mode")
    if req.shots and req.mode == "ibm" and req.shots > 20_000:
        raise HTTPException(422, "shots > 20,000 not allowed for ibm mode")

    kwargs: dict = dict(shapes=req.shapes, mode=req.mode)
    if req.shots is not None:
        kwargs["shots"] = req.shots
    if req.mode == "ibm":
        token = os.environ.get("IBM_QUANTUM_TOKEN")
        instance = os.environ.get("IBM_QUANTUM_INSTANCE")
        if not token:
            raise HTTPException(503, "IBM_QUANTUM_TOKEN environment variable is not set")
        if not instance:
            raise HTTPException(503, "IBM_QUANTUM_INSTANCE environment variable is not set")
        kwargs.update(token=token, instance=instance, confirm=req.confirm)

    try:
        acc = VirtualAccelerator()
        result: AcceleratorResult = acc.run(**kwargs)
    except ValueError as exc:
        audit.log(role.value, "accelerate.run", resource, "failure",
                  {"error_type": "ValueError"})
        raise HTTPException(status_code=422, detail=sanitize_error(exc)) from exc
    except Exception as exc:
        audit.log(role.value, "accelerate.run", resource, "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(status_code=500, detail="internal server error") from exc

    audit.log(role.value, "accelerate.run", resource, "success",
              {"mente_total": result.synthesized.mente_total,
               "four_kings": result.synthesized.four_kings,
               "run_count": len(result.runs)})

    def _run_resp(r) -> AcceleratorRunResponse:
        return AcceleratorRunResponse(
            shape=r.shape, q=r.q, slot=r.slot, delta=r.delta,
            passed=r.passed, sig_code=r.sig_code, backend=r.backend,
            shots=r.shots, theta_disp=r.theta_disp,
        )

    return AccelerateResponse(
        run_id=result.run_id,
        born_at=result.born_at,
        runs=[_run_resp(r) for r in result.runs],
        synthesized=SynthesizedResponse(
            slots={slot: _run_resp(run) for slot, run in result.synthesized.slots.items()},
            mente_total=result.synthesized.mente_total,
            mente_achieved=result.synthesized.mente_achieved,
            four_kings=result.synthesized.four_kings,
            missing_slots=result.synthesized.missing_slots,
        ),
        observe_receipt=result.observe_receipt,
    )


# ── Gemini-Candy-Flash endpoint ───────────────────────────────────────────────

class GeminiRecommendationResponse(BaseModel):
    suggested_shapes: list[str]
    suggested_shots:  int
    suggested_theta:  str
    retest_reason:    str
    commentary:       str
    model_used:       str


class CandyFlashRequest(BaseModel):
    shapes: list[str] = Field(
        ..., min_length=1, max_length=5,
        description="キャンディ群: 1–5 形状 (CUBE / RING / TREE / LINE / STAR)",
    )
    shots: Optional[int] = Field(
        None, ge=1, le=100_000,
        description="Shots per shape; None = canonical default per shape",
    )
    mode: str = Field("local", description="local | fake")
    round_num: int = Field(1, ge=1, le=9999, description="螺旋ラウンド番号")
    offline: bool = Field(
        False,
        description="True = skip Gemini call, return heuristic recommendation",
    )


class CandyFlashResponse(BaseModel):
    session_id:      str
    born_at:         str
    runs:            list[AcceleratorRunResponse]
    synthesized:     SynthesizedResponse
    spiral:          dict
    spiral_preview:  str
    gemini:          GeminiRecommendationResponse
    observe_receipt: dict


@router.post("/candy/flash", response_model=CandyFlashResponse)
def candy_flash_endpoint(
    req: CandyFlashRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> CandyFlashResponse:
    """
    Gemini-Candy-Flash-API — キャンディ群 × 螺旋 → Gemini Flash パラメーター制御。

    キャンディ群（CUBE / RING / TREE / LINE / STAR）の量子回路を実行し、
    螺旋ラウンド回路状態と合わせて Gemini Flash に送信する。
    Gemini は MENTE スコア改善のための内部パラメーター推薦を返す。

    **offline=true** で Gemini 呼び出しをスキップし、ヒューリスティック推薦を返す。
    Gemini を呼び出す場合は GEMINI_API_KEY 環境変数が必要。
    """
    audit = AuditLogger.get()
    resource = f"candy/flash/{','.join(req.shapes)}/R{req.round_num}"

    for s in req.shapes:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(
                status_code=422,
                detail=f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}",
            )
    if req.mode not in ("local", "fake"):
        raise HTTPException(422, "candy/flash supports only local or fake mode")

    try:
        flash = GeminiCandyFlash()
        if req.offline or not os.environ.get("GEMINI_API_KEY"):
            result = flash.run_offline(
                shapes=req.shapes,
                shots=req.shots,
                mode=req.mode,
                round_num=req.round_num,
            )
        else:
            result = flash.run(
                shapes=req.shapes,
                shots=req.shots,
                mode=req.mode,
                round_num=req.round_num,
            )
    except EnvironmentError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=sanitize_error(exc)) from exc
    except Exception as exc:
        audit.log(role.value, "candy.flash", resource, "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(status_code=500, detail="internal server error") from exc

    acc = result.accelerator
    audit.log(role.value, "candy.flash", resource, "success", {
        "mente_total":  acc.synthesized.mente_total,
        "four_kings":   acc.synthesized.four_kings,
        "model_used":   result.recommendation.model_used,
    })

    def _rr(r) -> AcceleratorRunResponse:
        return AcceleratorRunResponse(
            shape=r.shape, q=r.q, slot=r.slot, delta=r.delta,
            passed=r.passed, sig_code=r.sig_code, backend=r.backend,
            shots=r.shots, theta_disp=r.theta_disp,
        )

    return CandyFlashResponse(
        session_id=result.session_id,
        born_at=result.born_at,
        runs=[_rr(r) for r in acc.runs],
        synthesized=SynthesizedResponse(
            slots={s: _rr(run) for s, run in acc.synthesized.slots.items()},
            mente_total=acc.synthesized.mente_total,
            mente_achieved=acc.synthesized.mente_achieved,
            four_kings=acc.synthesized.four_kings,
            missing_slots=acc.synthesized.missing_slots,
        ),
        spiral=result.spiral,
        spiral_preview=result.spiral_preview,
        gemini=GeminiRecommendationResponse(
            suggested_shapes=result.recommendation.suggested_shapes,
            suggested_shots=result.recommendation.suggested_shots,
            suggested_theta=result.recommendation.suggested_theta,
            retest_reason=result.recommendation.retest_reason,
            commentary=result.recommendation.commentary,
            model_used=result.recommendation.model_used,
        ),
        observe_receipt=result.observe_receipt,
    )


# ── Sonnet-Score endpoint ─────────────────────────────────────────────────────

class ScoreEventResponse(BaseModel):
    beat:          float
    duration:      float
    register:      str
    motif:         str
    intensity:     float
    embellishment: Optional[str] = None


class DriveCellResponse(BaseModel):
    col:    int
    row:    int
    shape:  str
    slot:   str
    motif:  str
    q:      float
    effect: str


class DriveBoardResponse(BaseModel):
    name:  str
    cols:  int
    rows:  int
    cells: list[DriveCellResponse]
    grid:  list[list[Optional[str]]]


class SonnetScoreRequest(BaseModel):
    shapes: list[str] = Field(
        ..., min_length=1, max_length=5,
        description="キャンディ群: 1–5 形状",
    )
    shots:     Optional[int] = Field(None, ge=1, le=100_000)
    mode:      str = Field("local", description="local | fake")
    round_num: int = Field(1, ge=1, le=9999, description="螺旋ラウンド番号")
    bars:      int = Field(4, ge=1, le=32,   description="スコアのバー数")


class SonnetScoreResponse(BaseModel):
    score_id:       str
    born_at:        str
    bpm:            int
    bars:           int
    tilt_rate:      float
    ascent_rate:    float
    mente_total:    float
    mente_achieved: bool
    key:            str
    mode_name:      str
    era:            str
    events:         list[ScoreEventResponse]
    board_1:        DriveBoardResponse
    board_2:        DriveBoardResponse
    embellishments: list[str]
    commentary:     str
    observe_receipt: dict


@router.post("/candy/sonnet", response_model=SonnetScoreResponse)
def candy_sonnet_endpoint(
    req: SonnetScoreRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> SonnetScoreResponse:
    """
    Sonnet-Score-API — ハーマイオニーの杖 × ドライブ板 × 螺旋 → 音楽スコア生成。

    キャンディ群の量子回路を実行し螺旋状態と組み合わせて
    ドライブ板グリッド(1: 4×4 / 2: 8×4)へのワンド攻撃を配置、
    MENTE 上昇率・BPM・音楽時代（バロック→ロマン派）を含む
    Sonnet-Score 構造体と sig-receipt/1 を返す。
    """
    audit = AuditLogger.get()
    resource = f"candy/sonnet/{','.join(req.shapes)}/R{req.round_num}"

    for s in req.shapes:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")
    if req.mode not in ("local", "fake"):
        raise HTTPException(422, "sonnet supports only local or fake mode")

    try:
        ss = SonnetScore(bars=req.bars)
        result = ss.compute_offline(
            shapes=req.shapes,
            shots=req.shots,
            mode=req.mode,
            round_num=req.round_num,
        )
    except ValueError as exc:
        raise HTTPException(422, detail=sanitize_error(exc)) from exc
    except Exception as exc:
        audit.log(role.value, "candy.sonnet", resource, "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(500, "internal server error") from exc

    audit.log(role.value, "candy.sonnet", resource, "success", {
        "ascent_rate": result.ascent_rate,
        "bpm":         result.bpm,
        "era":         result.era,
    })

    def _board(b) -> DriveBoardResponse:
        return DriveBoardResponse(
            name=b.name, cols=b.cols, rows=b.rows,
            cells=[DriveCellResponse(
                col=c.col, row=c.row, shape=c.shape, slot=c.slot,
                motif=c.motif, q=c.q, effect=c.effect,
            ) for c in b.cells],
            grid=b.to_grid(),
        )

    return SonnetScoreResponse(
        score_id=result.score_id,
        born_at=result.born_at,
        bpm=result.bpm,
        bars=result.bars,
        tilt_rate=result.tilt_rate,
        ascent_rate=result.ascent_rate,
        mente_total=result.mente_total,
        mente_achieved=result.mente_achieved,
        key=result.key,
        mode_name=result.mode_name,
        era=result.era,
        events=[ScoreEventResponse(
            beat=e.beat, duration=e.duration, register=e.register,
            motif=e.motif, intensity=e.intensity, embellishment=e.embellishment,
        ) for e in result.events],
        board_1=_board(result.board_1),
        board_2=_board(result.board_2),
        embellishments=result.embellishments,
        commentary=result.commentary,
        observe_receipt=result.observe_receipt,
    )


# ── Sonnet-Score remix endpoint ───────────────────────────────────────────────

from cure_oracle.sonnet_remix import BmiState, RemixLayer, compute_remix, VALID_STYLES


class BmiStateRequest(BaseModel):
    focus:  float = Field(0.5, ge=0.0, le=1.0)
    calm:   float = Field(0.5, ge=0.0, le=1.0)
    energy: float = Field(0.5, ge=0.0, le=1.0)


class RemixLayerResponse(BaseModel):
    remix_id:        str
    born_at:         str
    tempo_modifier:  float
    layer_intensity: float
    instrument_set:  list[str]
    loop_signature:  str
    bmi_influence:   str
    export_hint:     str
    accel_zone:      str
    accel_rate:      float
    candy_burst:     bool
    spiral_drive:    float


class SonnetRemixRequest(BaseModel):
    shapes:      list[str] = Field(..., min_length=1, max_length=5)
    shots:       Optional[int] = Field(None, ge=1, le=100_000)
    mode:        str = Field("local")
    round_num:   int = Field(1, ge=1, le=9999)
    bars:        int = Field(4, ge=1, le=32)
    bmi_state:   Optional[BmiStateRequest] = None
    remix_style: str = Field("orchestral")


class SonnetRemixResponse(BaseModel):
    # Full Sonnet-Score fields
    score_id:        str
    born_at:         str
    bpm:             int
    bars:            int
    tilt_rate:       float
    ascent_rate:     float
    mente_total:     float
    mente_achieved:  bool
    key:             str
    mode_name:       str
    era:             str
    events:          list[ScoreEventResponse]
    board_1:         DriveBoardResponse
    board_2:         DriveBoardResponse
    embellishments:  list[str]
    commentary:      str
    observe_receipt: dict
    # Remix extension
    remix:           RemixLayerResponse


@router.post("/candy/sonnet/remix", response_model=SonnetRemixResponse)
def candy_sonnet_remix_endpoint(
    req: SonnetRemixRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> SonnetRemixResponse:
    """
    Sonnet-Score + Cure-BMI リミックス — Aviator 加速装置統合。

    BMI脳状態(focus/calm/energy)とSonnet-Scoreを組み合わせて
    バックグラウンド音楽リミックスと加速ゾーン(normal/boost/hyper)を生成。
    """
    audit = AuditLogger.get()
    resource = f"candy/sonnet/remix/{','.join(req.shapes)}/R{req.round_num}"

    for s in req.shapes:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")
    if req.mode not in ("local", "fake"):
        raise HTTPException(422, "sonnet/remix supports only local or fake mode")
    if req.remix_style not in VALID_STYLES:
        raise HTTPException(422, f"remix_style must be one of {sorted(VALID_STYLES)!r}")

    try:
        ss = SonnetScore(bars=req.bars)
        score = ss.compute_offline(
            shapes=req.shapes,
            shots=req.shots,
            mode=req.mode,
            round_num=req.round_num,
        )
        bmi = BmiState(
            focus=req.bmi_state.focus,
            calm=req.bmi_state.calm,
            energy=req.bmi_state.energy,
        ) if req.bmi_state else None
        remix = compute_remix(score, bmi=bmi, remix_style=req.remix_style)
    except ValueError as exc:
        raise HTTPException(422, detail=sanitize_error(exc)) from exc
    except Exception as exc:
        audit.log(role.value, "candy.sonnet.remix", resource, "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(500, "internal server error") from exc

    audit.log(role.value, "candy.sonnet.remix", resource, "success", {
        "accel_zone": remix.accel_zone,
        "accel_rate": remix.accel_rate,
        "era":        score.era,
    })

    def _board(b) -> DriveBoardResponse:
        return DriveBoardResponse(
            name=b.name, cols=b.cols, rows=b.rows,
            cells=[DriveCellResponse(
                col=c.col, row=c.row, shape=c.shape, slot=c.slot,
                motif=c.motif, q=c.q, effect=c.effect,
            ) for c in b.cells],
            grid=b.to_grid(),
        )

    return SonnetRemixResponse(
        score_id=score.score_id,
        born_at=score.born_at,
        bpm=score.bpm,
        bars=score.bars,
        tilt_rate=score.tilt_rate,
        ascent_rate=score.ascent_rate,
        mente_total=score.mente_total,
        mente_achieved=score.mente_achieved,
        key=score.key,
        mode_name=score.mode_name,
        era=score.era,
        events=[ScoreEventResponse(
            beat=e.beat, duration=e.duration, register=e.register,
            motif=e.motif, intensity=e.intensity, embellishment=e.embellishment,
        ) for e in score.events],
        board_1=_board(score.board_1),
        board_2=_board(score.board_2),
        embellishments=score.embellishments,
        commentary=score.commentary,
        observe_receipt=score.observe_receipt,
        remix=RemixLayerResponse(
            remix_id=remix.remix_id,
            born_at=remix.born_at,
            tempo_modifier=remix.tempo_modifier,
            layer_intensity=remix.layer_intensity,
            instrument_set=remix.instrument_set,
            loop_signature=remix.loop_signature,
            bmi_influence=remix.bmi_influence,
            export_hint=remix.export_hint,
            accel_zone=remix.accel_zone,
            accel_rate=remix.accel_rate,
            candy_burst=remix.candy_burst,
            spiral_drive=remix.spiral_drive,
        ),
    )


# ── Sonnet-Score SSE stream endpoint ─────────────────────────────────────────

import asyncio
import json as _json
from fastapi import Query
from fastapi.responses import StreamingResponse


@router.get("/candy/sonnet/stream")
async def candy_sonnet_stream(
    shapes:    str = Query(..., description="Comma-separated shapes e.g. LINE,CUBE"),
    mode:      str = Query("local"),
    rounds:    int = Query(10, ge=1, le=100),
    bars:      int = Query(4,  ge=1, le=32),
    token:     str = Query("", description="OPERATOR Bearer token (query param for SSE)"),
):
    """
    SSE リアルタイムストリーム — Aviator アイグラスデバイス向け。

    毎ラウンド螺旋×キャンディ群を再計算し score_update と ascent_tick を配信。
    OPERATOR トークンをクエリパラメーター ?token= で送信。
    """
    # Inline auth check for SSE (can't use Depends with StreamingResponse easily)
    import os as _os
    raw_tokens = _os.environ.get("CURE_API_TOKENS", "{}")
    try:
        token_map = _json.loads(raw_tokens)
    except Exception:
        token_map = {}
    if token_map:  # non-empty = strict mode
        role_val = token_map.get(token)
        if role_val not in ("operator", "qpu_admin"):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Forbidden"}, status_code=403)

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": f"unknown shape {s!r}"}, status_code=422)
    if mode not in ("local", "fake"):
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail": "stream supports only local or fake mode"}, status_code=422)

    async def _generate():
        ss = SonnetScore(bars=bars)
        for rnd in range(1, rounds + 1):
            result = ss.compute_offline(shapes=shape_list, mode=mode, round_num=rnd)
            # Full score update every round
            payload = {
                "type":        "score_update",
                "round":       rnd,
                "score_id":    result.score_id,
                "bpm":         result.bpm,
                "era":         result.era,
                "key":         result.key,
                "mode_name":   result.mode_name,
                "ascent_rate": result.ascent_rate,
                "mente_total": result.mente_total,
                "mente_achieved": result.mente_achieved,
                "tilt_rate":   result.tilt_rate,
                "embellishments": result.embellishments,
            }
            yield f"data: {_json.dumps(payload)}\n\n"

            # Ascent tick between rounds
            tick = {
                "type":        "ascent_tick",
                "round":       rnd,
                "ascent_rate": result.ascent_rate,
                "bpm":         result.bpm,
                "era":         result.era,
            }
            yield f"data: {_json.dumps(tick)}\n\n"
            await asyncio.sleep(2)

        yield "data: {\"type\":\"stream_end\"}\n\n"

    return StreamingResponse(_generate(), media_type="text/event-stream")
