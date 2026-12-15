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
from cure_oracle.sonnet_remix import compute_remix, VALID_REMIX_STYLES
from cure_oracle.mesh_score import (
    strokes_to_score, era_from_mente, GridConfig as MeshGridConfig,
    CURRENT_REV, ERA_MENTE_LOWER,
)
from cure_oracle.quantum_sim import run_quantum_sim, CURRENT_REV as QS_REV
from cure_oracle.midi_viz import build_midi_viz_frame
from cure_oracle.resonance_score import build_resonance_frame as build_resonance_frame_
from cure_oracle.midi_export import frame_to_midi as _frame_to_midi
from cure_oracle.score_replay import build_score_replay_frame as _build_score_replay_frame
from cure_oracle.punchcard import build_punchcard_frame as _build_punchcard_frame
from cure_oracle.knot_score import build_knot_score_frame as _build_knot_score_frame
from cure_oracle.cure_bmi import build_cure_bmi_frame as _build_cure_bmi_frame
from cure_oracle.hdna import build_hdna_card as _build_hdna_card, encode as _hdna_encode, encode_b64 as _hdna_encode_b64
from cure_oracle.famidancer import build_famidancer_frame as _build_famidancer_frame
from cure_oracle.hdna_sim import simulate as _hdna_simulate
from cure_oracle.ppc_chess import (
    canonical_board as _ppc_canonical_board,
    parse_role_list  as _ppc_parse_roles,
    simulate_board   as _ppc_simulate_board,
)
from cure_oracle.ppc_benchmark import (
    run_benchmark      as _ppc_run_benchmark,
    GEMINI_CANDY_FLASH as _GEMINI_CANDY_FLASH,
    SONNET_SCORE_API   as _SONNET_SCORE_API,
)
from cure_oracle.amagi_field import (
    default_amagi_session  as _amagi_default_session,
    get_visual_effect_params as _amagi_glsl_params,
    AmagiArea              as _AmagiArea,
    VisualEffectMode       as _VisualEffectMode,
)
from cure_oracle.amagi_executive import (
    default_executive_session as _amagi_exec_session,
)
from cure_oracle.famidance_kit import (
    default_famidance_session as _famidance_session,
    AnimScene                 as _AnimScene,
)
from cure_oracle.zkp_network import (
    default_zkp_session as _zkp_session,
    ChannelState        as _ChannelState,
)
from cure_oracle.meeting_protocol import (
    default_meeting_session as _meeting_session,
    MeetingSession          as _MeetingSession,
    SUPER_METAL_USES        as _SUPER_METAL_USES,
)
from cure_oracle.mente_engine import (
    default_mente_session as _mente_session,
    MENTE_CONST           as _MENTE_CONST,
)
from cure_oracle.amagi_seminar import (
    default_seminar_session as _seminar_session,
    SeminarPhase            as _SeminarPhase,
)
from cure_oracle.ppc_formation import (
    default_formation_session as _formation_session,
    FikuShape                 as _FikuShape,
    TeamSide                  as _TeamSide,
)
from cure_oracle.third_party_engine import (
    default_third_party_session as _third_party_session,
    MelloLoveContract           as _MelloLoveContract,
)
from cure_oracle.amagi_bpm_scene import (
    default_bpm_scene_session as _bpm_scene_session,
    BoardPhase                as _BoardPhase,
)
from cure_oracle.amagi_executive_mode import (
    default_executive_mode_session as _exec_mode_session,
)
from cure_oracle.identity_card_engine import (
    default_identity_card_session as _id_card_session,
)
from cure_oracle.investigation_engine import (
    default_investigation_session as _investigation_session,
)
from cure_oracle.transceiver_engine import (
    default_transceiver_session as _transceiver_session,
)
from cure_oracle.tension_gauge_engine import (
    default_tension_gauge_session as _tension_gauge_session,
)
from cure_oracle.zkp_role_engine import (
    default_zkp_session as _zkp_session,
)
from cure_oracle.hdna_card_engine import (
    default_hdna_session as _hdna_session,
)
from cure_oracle.amagi_field_journey_engine import (
    default_amagi_field_journey_session as _amagi_journey_session,
)
from cure_oracle.meeting_vote_engine import (
    default_meeting_vote_session as _meeting_vote_session,
)
from cure_oracle.note_system_engine import (
    default_note_session as _note_session,
)
from cure_oracle.fiku_mountain_engine import (
    default_fiku_mountain_session as _fiku_mountain_session,
)
from cure_oracle.amagi_qpu_node_engine import (
    default_amagi_qpu_node_session as _amagi_qpu_node_session,
)
from cure_oracle.spk_surveillance_engine import (
    default_surveillance_session as _surveillance_session,
)
from cure_oracle.phantom_spy_engine import (
    default_phantom_spy_session as _phantom_spy_session,
)
from cure_oracle.honey_bunny_task_engine import (
    default_honey_bunny_task_session as _honey_bunny_task_session,
)
from cure_oracle.activist_card_engine import (
    default_activist_card_session as _activist_card_session,
)
from cure_oracle.amagi_subgrid_engine import (
    default_amagi_subgrid_session as _amagi_subgrid_session,
)
from cure_oracle.amagi_scene_director_engine import (
    default_amagi_scene_director_session as _amagi_scene_session,
)
from cure_oracle.global_ad_council_engine import (
    default_global_ad_council_session as _global_ad_council_session,
)
from cure_oracle.mente_dual_ppt_engine import (
    default_mente_dual_ppt_session as _mente_dual_ppt_session,
)
from cure_oracle.feedback_system_engine import (
    default_feedback_system_session as _feedback_system_session,
)
from cure_oracle.sonnet_score_public_engine import (
    default_sonnet_score_public_session as _sonnet_score_public_session,
)
from cure_oracle.score_ledger_engine import (
    default_score_ledger_session as _score_ledger_session,
)
from cure_oracle.ibm_executive_council_engine import (
    default_ibm_executive_council_session as _ibm_exec_council_session,
)
from cure_oracle.campaign_pipeline_engine import (
    default_campaign_pipeline_session as _campaign_pipeline_session,
)
from cure_oracle.furusato_popup_sugoroku_engine import (
    default_furusato_popup_sugoroku_session as _furusato_popup_sugoroku_session,
)
from cure_oracle.transport_network_expansion_engine import (
    default_transport_network_expansion_session as _transport_network_expansion_session,
)
from cure_oracle.mente_amagi_dual_loop_engine import (
    default_mente_amagi_dual_loop_session as _mente_amagi_dual_loop_session,
)
from cure_oracle.punch_card_os_engine import (
    default_punch_card_os_session as _punch_card_os_session,
)
from cure_oracle.open_silicon_qpu_topology_engine import (
    default_open_silicon_qpu_topology_session as _open_silicon_qpu_topology_session,
)
from cure_oracle.test_drive_tab_engine import (
    default_test_drive_tab_session as _test_drive_tab_session,
)
from cure_oracle.city_walk_simulation_engine import (
    default_city_walk_simulation_session as _city_walk_session,
)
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


# ── request / response models ───────────────────────────────────────────────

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


# ── audit chain endpoint ────────────────────────────────────────────────────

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


# ── Observe endpoint: A地点/B地点 OS識別 + MENTE座標空間 ──────────────────────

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
    round_num: int = Field(1, ge=1, le=9999, description="蔓旋ラウンド番号")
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
    Gemini-Candy-Flash-API — キャンディ群 × 蔓旋 → Gemini Flash パラメーター制御。

    キャンディ群（CUBE / RING / TREE / LINE / STAR）の量子回路を実行し、
    蔓旋ラウンド回路状態と合わせて Gemini Flash に送信する。
    Gemini は MENTE スコア改善のための内部パラメーター推袖を返す。

    **offline=true** で Gemini 呼び出しをスキップし、ヒューリスティック推袖を返す。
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


# ── Sonnet-Score endpoint ────────────────────────────────────────────────────────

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
    round_num: int = Field(1, ge=1, le=9999, description="蔓旋ラウンド番号")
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
    Sonnet-Score-API — ハーマイオニーの杖 × ドライブ板 × 蔓旋 → 音楽スコア生成。

    キャンディ群の量子回路を実行し蔓旋状態と組み合わせて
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


# ── Sonnet-Score Remix endpoint ───────────────────────────────────────────────

class BmiStateModel(BaseModel):
    focus:  float = Field(0.5, ge=0.0, le=1.0, description="Melody clarity driver")
    calm:   float = Field(0.5, ge=0.0, le=1.0, description="Tempo modifier driver")
    energy: float = Field(0.5, ge=0.0, le=1.0, description="Layer intensity driver")


class RemixLayerResponse(BaseModel):
    tempo_modifier:  float
    layer_intensity: float
    instrument_set:  list[str]
    loop_signature:  str
    bmi_influence:   str
    export_hint:     str


class SonnetRemixRequest(BaseModel):
    shapes: list[str] = Field(
        ..., min_length=1, max_length=5,
        description="キャンディ群: 1–5 形状",
    )
    shots:        Optional[int]           = Field(None, ge=1, le=100_000)
    mode:         str                     = Field("local", description="local | fake")
    round_num:    int                     = Field(1, ge=1, le=9999)
    bars:         int                     = Field(4, ge=1, le=32)
    bmi_state:    Optional[BmiStateModel] = Field(
        None,
        description="Cure-BMI state; null → defaults (focus=0.5, calm=0.5, energy=0.5)",
    )
    remix_style:  str = Field(
        "orchestral",
        description="orchestral | electronic | ambient",
    )


class SonnetRemixResponse(SonnetScoreResponse):
    remix: RemixLayerResponse


@router.post("/candy/sonnet/remix", response_model=SonnetRemixResponse)
def candy_sonnet_remix_endpoint(
    req: SonnetRemixRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> SonnetRemixResponse:
    """
    Sonnet-Score Remix — キャンディ群 × Cure-BMI → バックグラウンド音楽リミック層。

    SonnetScoreResponse の全フィールドに加え、BMI 脳波状態（focus / calm / energy）を
    音楽パラメーター（テンポ倍率・楽器セット・ループ拍子）へマッピングした
    `remix` オブジェクトを返す。

    **bmi_state=null** の場合は デフォルト値 (focus=0.5, calm=0.5, energy=0.5) を使用。
    """
    audit = AuditLogger.get()
    resource = f"candy/sonnet/remix/{','.join(req.shapes)}/R{req.round_num}"

    for s in req.shapes:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")
    if req.mode not in ("local", "fake"):
        raise HTTPException(422, "sonnet/remix supports only local or fake mode")
    if req.remix_style not in VALID_REMIX_STYLES:
        raise HTTPException(422, f"remix_style must be one of {VALID_REMIX_STYLES}")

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
        audit.log(role.value, "candy.sonnet.remix", resource, "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(500, "internal server error") from exc

    bmi_dict = req.bmi_state.model_dump() if req.bmi_state else None
    remix = compute_remix(
        era=result.era,
        bmi_state=bmi_dict,
        remix_style=req.remix_style,
    )

    audit.log(role.value, "candy.sonnet.remix", resource, "success", {
        "ascent_rate":   result.ascent_rate,
        "bpm":           result.bpm,
        "era":           result.era,
        "tempo_modifier": remix.tempo_modifier,
        "remix_style":   req.remix_style,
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
        remix=RemixLayerResponse(**remix.to_dict()),
    )


# ── Sonnet-Score SSE stream endpoint ─────────────────────────────────────────

@router.get("/candy/sonnet/stream")
async def candy_sonnet_stream_endpoint(
    shapes: str = Query(..., description="Comma-separated shapes e.g. LINE,CUBE"),
    round:  int = Query(1,   ge=1, le=9999, description="Starting round number"),
    token:  str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> StreamingResponse:
    """
    Server-Sent Events stream — Sonnet-Score リアルタイム更新 (ayglass device 向け)。

    2 秒ごとに新しい `compute_offline()` を実行し、スコア更新イベントを push する。
    score_update イベントと ascent_tick イベントを交互に送信する。

    - `?shapes=LINE,CUBE` — キャンディ群（カンマ区切り）
    - `?round=N`          — 開始ラウンド番号（インクリメントされる）
    - `?token=...`        — OPERATOR 権限のベアラートークン（SSE はヘッダー設定が困難なため）

    10 回のスコア更新後にストリームを終了する (20 秒)。
    """
    # Validate token inline (SSE cannot use header-based Depends easily)
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    async def event_generator():
        ss = SonnetScore(bars=4)
        for i in range(10):
            current_round = round + i
            try:
                result = ss.compute_offline(
                    shapes=shape_list,
                    shots=512,
                    mode="local",
                    round_num=current_round,
                )
            except Exception:
                break

            # Full score_update event
            score_data = {
                "score_id":      result.score_id,
                "born_at":       result.born_at,
                "bpm":           result.bpm,
                "bars":          result.bars,
                "tilt_rate":     result.tilt_rate,
                "ascent_rate":   result.ascent_rate,
                "mente_total":   result.mente_total,
                "mente_achieved": result.mente_achieved,
                "key":           result.key,
                "mode_name":     result.mode_name,
                "era":           result.era,
                "embellishments": result.embellishments,
                "commentary":    result.commentary,
            }
            yield f"event: score_update\ndata: {_json.dumps({'type': 'score_update', 'data': score_data})}\n\n"

            await asyncio.sleep(1.0)

            # Lightweight ascent_tick between full updates
            tick_data = {
                "type":        "ascent_tick",
                "ascent_rate": result.ascent_rate,
                "bpm":         result.bpm,
                "era":         result.era,
            }
            yield f"event: ascent_tick\ndata: {_json.dumps(tick_data)}\n\n"

            await asyncio.sleep(1.0)

        yield "event: stream_end\ndata: {\"type\": \"stream_end\"}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )

# ── Phase J: mesh-score models ──────────────────────────────────────────────

class RawPointModel(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0, description="Normalized x ∈ [0,1] (time)")
    y: float = Field(..., ge=0.0, le=1.0, description="Normalized y ∈ [0,1] (pitch, top=high)")
    t: float = Field(0.0, description="Timestamp in ms (optional)")


class GridConfigModel(BaseModel):
    cols: int = Field(16, ge=4, le=64)
    rows: int = Field(12, ge=4, le=24)
    bpm: int = Field(120, ge=40, le=240)
    bars: int = Field(4, ge=1, le=16)
    beats_per_bar: int = Field(4, ge=2, le=7)


class MeshScoreRequest(BaseModel):
    strokes: list[list[RawPointModel]] = Field(
        ..., description="List of strokes; each stroke is a list of RawPoints"
    )
    era: str = Field("baroque", description="Musical era for instrument context")
    grid: GridConfigModel = Field(default_factory=GridConfigModel)


class MeshScoreResponse(BaseModel):
    era: str
    version: str
    bpm: int
    bars: int
    events: list[dict]
    stroke_count: int
    export_hint: str


# ── Phase J endpoints ─────────────────────────────────────────────────────────────

@router.post(
    "/candy/sonnet/mesh-score",
    response_model=MeshScoreResponse,
    summary="Phase J — free-curve mesh → musical notes",
    tags=["sonnet"],
)
def candy_sonnet_mesh_score(
    req: MeshScoreRequest,
    _: Role = Depends(require_role(Role.OPERATOR)),
):
    """Convert freehand strokes drawn on a grid mesh into Sonnet-Score NoteEvents.

    Each stroke's geometry (curvature, oscillation, length, Y-position) is
    analysed and mapped to: register (大甲音/甲音/吕音/吕音-bass), motif type,
    beat offset, duration, and intensity.  The resulting events are
    MIDI-compatible at 480 PPQN via to_midi_events().
    """
    cfg = MeshGridConfig(
        cols=req.grid.cols,
        rows=req.grid.rows,
        bpm=req.grid.bpm,
        bars=req.grid.bars,
        beats_per_bar=req.grid.beats_per_bar,
    )
    raw_strokes = [
        [{"x": p.x, "y": p.y, "t": p.t} for p in stroke]
        for stroke in req.strokes
    ]
    try:
        result = strokes_to_score(raw_strokes, era=req.era, grid_cfg=cfg)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return result


@router.get(
    "/candy/sonnet/version",
    summary="Phase J — era-aware version negotiation",
    tags=["sonnet"],
)
def candy_sonnet_version(
    mente_total: float = Query(0.0, ge=0.0, description="Current MENTE score"),
):
    """Return the active Sonnet-Score API version for a given MENTE score.

    The ``{era}`` segment is computed from *mente_total* using the same
    thresholds as SonnetScore.compute_offline().  The ``{rev}`` is the
    Phase J revision constant (r2).
    """
    era = era_from_mente(mente_total)
    return {
        "version":        f"cure-{era}-r{CURRENT_REV}",
        "era":            era,
        "rev":            CURRENT_REV,
        "mente_total":    mente_total,
        "era_thresholds": ERA_MENTE_LOWER,
        "endpoint_map": {
            "compute":      "/api/v1/qpu/candy/sonnet",
            "remix":        "/api/v1/qpu/candy/sonnet/remix",
            "stream":       "/api/v1/qpu/candy/sonnet/stream",
            "mesh_score":   "/api/v1/qpu/candy/sonnet/mesh-score",
            "version":      "/api/v1/qpu/candy/sonnet/version",
            "quantum_sim":        "/api/v1/qpu/candy/quantum-sim",
            "quantum_sim_stream": "/api/v1/qpu/candy/quantum-sim/stream",
            "resonance_stream":   "/api/v1/qpu/candy/resonance/stream",
            "export_midi":        "/api/v1/qpu/candy/export/midi",
            "score_replay":       "/api/v1/qpu/candy/score-replay/frames",
            "punchcard":          "/api/v1/qpu/candy/punchcard/frame",
            "knot_score":         "/api/v1/qpu/candy/knot-score/frame",
            "cure_bmi":           "/api/v1/qpu/candy/cure-bmi/session",
            "hdna":               "/api/v1/qpu/candy/hdna/pack",
            "famidancer":         "/api/v1/qpu/candy/famidancer/session",
            "hdna_sim":           "/api/v1/qpu/candy/hdna/sim",
            "ppc_chess":          "/api/v1/qpu/candy/ppc/chess/board",
            "ppc_benchmark":      "/api/v1/qpu/candy/ppc/benchmark",
            "amagi_field":        "/api/v1/qpu/candy/amagi/field",
            "amagi_executive":    "/api/v1/qpu/candy/amagi/executive",
            "famidance_kit":      "/api/v1/qpu/candy/famidance/kit",
            "zkp_network":        "/api/v1/qpu/candy/zkp/network",
            "meeting_protocol":   "/api/v1/qpu/candy/meeting/protocol",
            "mente_engine":       "/api/v1/qpu/candy/mente/engine",
            "amagi_seminar":      "/api/v1/qpu/candy/amagi/seminar",
            "ppc_formation":      "/api/v1/qpu/candy/ppc/formation",
            "third_party":        "/api/v1/qpu/candy/third/party",
            "amagi_bpm_scene":    "/api/v1/qpu/candy/amagi/bpm-scene",
            "amagi_executive_mode": "/api/v1/qpu/candy/amagi/executive-mode",
            "identity_cards":       "/api/v1/qpu/candy/identity/cards",
            "investigation":        "/api/v1/qpu/candy/investigation/progress",
            "transceiver":          "/api/v1/qpu/candy/transceiver/network",
            "tension":              "/api/v1/qpu/candy/tension/gauge",
            "zkp":                  "/api/v1/qpu/candy/zkp/proof",
            "hdna":                 "/api/v1/qpu/candy/hdna/cards",
            "amagi_journey":        "/api/v1/qpu/candy/amagi/journey",
            "meeting_vote":         "/api/v1/qpu/candy/meeting/vote",
            "note_system":          "/api/v1/qpu/candy/note/system",
            "fiku_mountain":        "/api/v1/qpu/candy/fiku/mountain",
            "amagi_qpu_node":       "/api/v1/qpu/candy/amagi/qpu/node",
            "spk_surveillance":     "/api/v1/qpu/candy/spk/surveillance",
            "phantom_spy":          "/api/v1/qpu/candy/phantom/spy",
            "honey_bunny_task":     "/api/v1/qpu/candy/honey/bunny/task",
            "activist_card":        "/api/v1/qpu/candy/activist/card",
            "amagi_subgrid":        "/api/v1/qpu/candy/amagi/subgrid",
            "amagi_scene":          "/api/v1/qpu/candy/amagi/scene",
            "global_ad_council":    "/api/v1/qpu/candy/global/ad/council",
            "mente_dual_ppt":       "/api/v1/qpu/candy/mente/dual/ppt",
            "feedback_system":      "/api/v1/qpu/candy/feedback/system",
            "sonnet_score_public":  "/api/v1/qpu/candy/sonnet/score/public",
            "score_ledger":         "/api/v1/qpu/candy/sonnet/score/ledger",
            "ibm_executive_council": "/api/v1/qpu/candy/ibm/executive/council",
            "campaign_pipeline":    "/api/v1/qpu/candy/campaign/pipeline",
            "transport_network_expansion": "/api/v1/qpu/candy/transport/network/expansion",
            "mente_amagi_dual_loop": "/api/v1/qpu/candy/mente/amagi/dual/loop",
            "punch_card_os":         "/api/v1/qpu/candy/punch/card/os",
            "open_silicon_qpu_topology": "/api/v1/qpu/candy/open/silicon/qpu/topology",
            "furusato_popup_sugoroku": "/api/v1/qpu/candy/furusato/popup/sugoroku",
            "test_drive_tabs":      "/api/v1/qpu/candy/test/drive/tabs",
            "city_walk":            "/api/v1/qpu/candy/city/walk/simulation",
        },
    }


# ── Phase K: quantum-sim models ──────────────────────────────────────────────

class QuantumSimRequest(BaseModel):
    shapes: list[str] = Field(
        ..., min_length=1, max_length=5,
        description="入力キャンディ群 (1–5 shapes: CUBE/RING/TREE/LINE/STAR)",
    )
    shots:     Optional[int]       = Field(None, ge=1, le=100_000)
    mode:      str                 = Field("local", description="local | fake")
    round_num: int                 = Field(1, ge=1, le=9999, description="蔓旋ラウンド番号")
    bars:      int                 = Field(4, ge=1, le=32, description="Sonnet-Score バー数")
    offline:   bool                = Field(
        True,
        description="True = offline Gemini stub; False = live Gemini Flash (needs GEMINI_API_KEY)",
    )
    bmi_state: Optional[BmiStateModel] = Field(
        None,
        description="Cure-BMI state forwarded to Sonnet-Score layer",
    )


class QuantumSimGeminiResponse(BaseModel):
    suggested_shapes: list[str]
    suggested_shots:  int
    suggested_theta:  str
    retest_reason:    str
    commentary:       str
    model_used:       str


class QuantumSimScoreResponse(BaseModel):
    score_id:       str
    born_at:        str
    bpm:            int
    bars:           int
    era:            str
    mente_total:    float
    mente_achieved: bool
    events:         list[ScoreEventResponse]
    embellishments: list[str]
    commentary:     str


class QuantumSimResponse(BaseModel):
    sim_id:          str
    born_at:         str
    era:             str
    version:         str
    input_shapes:    list[str]
    fused_shapes:    list[str]
    mente_total:     float
    mente_achieved:  bool
    fusion_note:     str
    gemini:          QuantumSimGeminiResponse
    score:           QuantumSimScoreResponse
    observe_receipt: dict


@router.post(
    "/candy/quantum-sim",
    response_model=QuantumSimResponse,
    summary="Phase K — Gemini-Candy ⟷ Sonnet-Score auto-fusion loop",
    tags=["quantum-sim"],
)
def candy_quantum_sim(
    req: QuantumSimRequest,
    role: Role = Depends(require_role(Role.OPERATOR)),
) -> QuantumSimResponse:
    """Unified quantum simulation: Gemini-Candy observation × Sonnet-Score music.

    Stage 1 — Gemini-Candy-Flash: run VirtualAccelerator on *shapes*, obtain
    AI-driven parameter recommendation (or heuristic stub when offline=True).

    Stage 2 — Sonnet-Score: re-run on Gemini's *suggested_shapes*, producing a
    MENTE-era-aware musical score fused with the observation result.

    Returns a combined QuantumSimResponse with both layers and a sig-receipt/1.
    """
    audit = AuditLogger.get()
    resource = f"candy/quantum-sim/{','.join(req.shapes)}/R{req.round_num}"

    for s in req.shapes:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")
    if req.mode not in ("local", "fake"):
        raise HTTPException(422, "quantum-sim supports only local or fake mode")

    bmi_dict = req.bmi_state.model_dump() if req.bmi_state else None

    try:
        result = run_quantum_sim(
            shapes=req.shapes,
            bmi_state=bmi_dict,
            shots=req.shots,
            mode=req.mode,
            round_num=req.round_num,
            bars=req.bars,
            offline=req.offline,
        )
    except EnvironmentError as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, detail=sanitize_error(exc)) from exc
    except Exception as exc:
        audit.log(role.value, "candy.quantum_sim", resource, "failure",
                  {"error_type": type(exc).__name__})
        raise HTTPException(500, "internal server error") from exc

    audit.log(role.value, "candy.quantum_sim", resource, "success", {
        "era":            result.era,
        "mente_total":    result.mente_total,
        "mente_achieved": result.mente_achieved,
        "fused_shapes":   result.fused_shapes,
    })

    g = result.gemini
    sc = result.score
    return QuantumSimResponse(
        sim_id=result.sim_id,
        born_at=result.born_at,
        era=result.era,
        version=result.version,
        input_shapes=result.input_shapes,
        fused_shapes=result.fused_shapes,
        mente_total=result.mente_total,
        mente_achieved=result.mente_achieved,
        fusion_note=result.fusion_note,
        gemini=QuantumSimGeminiResponse(
            suggested_shapes=g.recommendation.suggested_shapes,
            suggested_shots=g.recommendation.suggested_shots,
            suggested_theta=g.recommendation.suggested_theta,
            retest_reason=g.recommendation.retest_reason,
            commentary=g.recommendation.commentary,
            model_used=g.recommendation.model_used,
        ),
        score=QuantumSimScoreResponse(
            score_id=sc.score_id,
            born_at=sc.born_at,
            bpm=sc.bpm,
            bars=sc.bars,
            era=sc.era,
            mente_total=sc.mente_total,
            mente_achieved=sc.mente_achieved,
            events=[ScoreEventResponse(
                beat=e.beat, duration=e.duration, register=e.register,
                motif=e.motif, intensity=e.intensity, embellishment=e.embellishment,
            ) for e in sc.events],
            embellishments=sc.embellishments,
            commentary=sc.commentary,
        ),
        observe_receipt=g.observe_receipt,
    )


# ── Phase L: quantum-sim SSE stream endpoint ──────────────────────────────────

@router.get(
    "/candy/quantum-sim/stream",
    summary="Phase L — quantum-sim MIDI visualizer SSE stream (cure-{era}-r4)",
    tags=["quantum-sim"],
)
async def candy_quantum_sim_stream(
    shapes: str = Query(..., description="カンマ区切りキャンディ群 e.g. LINE,CUBE"),
    round:  int = Query(1,   ge=1, le=9999, description="開始ラウンド番号"),
    token:  str = Query(..., description="Bearer token (OPERATOR role required)"),
    frames: int = Query(10,  ge=1, le=10,   description="フレーム数 (1–10, default 10)"),
) -> StreamingResponse:
    """Server-Sent Events stream — quantum-sim MIDI visualizer (B地点第七画面).

    Runs run_quantum_sim() *frames* times and emits sim_update / sim_tick events.
    Used by the MIDI_VIZ Flet screen (Phase L, cure-{era}-r4).

    - ``?shapes=LINE,CUBE`` — キャンディ群（カンマ区切り）
    - ``?round=N``          — 開始ラウンド番号
    - ``?token=...``        — OPERATOR 権限のベアラートークン
    - ``?frames=N``         — フレーム数 (1–10)
    """
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    async def event_generator():
        for i in range(frames):
            current_round = round + i
            try:
                result = await asyncio.to_thread(
                    run_quantum_sim,
                    shapes=shape_list,
                    round_num=current_round,
                    bars=4,
                    offline=True,
                )
                frame = build_midi_viz_frame(result)
            except Exception:
                break

            sim_data = {
                "frame_id":       frame.frame_id,
                "born_at":        frame.born_at,
                "era":            frame.era,
                "version":        frame.version,
                "bpm":            frame.bpm,
                "bars":           frame.bars,
                "mente_total":    frame.mente_total,
                "mente_achieved": frame.mente_achieved,
                "fusion_note":    frame.fusion_note,
                "fused_shapes":   frame.fused_shapes,
                "note_count":     len(frame.notes),
                "ppqn":           frame.ppqn,
                "channels": [
                    {
                        "index":        c.index,
                        "name":         c.name,
                        "note_count":   c.note_count,
                        "avg_velocity": c.avg_velocity,
                        "active":       c.active,
                    }
                    for c in frame.channels
                ],
            }
            yield (
                f"event: sim_update\n"
                f"data: {_json.dumps({'type': 'sim_update', 'data': sim_data})}\n\n"
            )

            await asyncio.sleep(2.0)

            tick_data = {
                "type":           "sim_tick",
                "frame_index":    i,
                "era":            frame.era,
                "bpm":            frame.bpm,
                "mente_total":    frame.mente_total,
                "mente_achieved": frame.mente_achieved,
            }
            yield f"event: sim_tick\ndata: {_json.dumps(tick_data)}\n\n"

            await asyncio.sleep(2.0)

        yield "event: stream_end\ndata: {\"type\": \"stream_end\"}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ── Phase M: resonance SSE stream endpoint ────────────────────────────────────

@router.get(
    "/candy/resonance/stream",
    summary="Phase M — Resonance Max-Cut × MIDI fusion SSE stream (cure-{era}-r5)",
    tags=["quantum-sim"],
)
async def candy_resonance_stream(
    shapes: str = Query(..., description="カンマ区切りキャンディ群 e.g. LINE,CUBE"),
    round:  int = Query(1,   ge=1, le=9999, description="開始ラウンド番号"),
    token:  str = Query(..., description="Bearer token (OPERATOR role required)"),
    frames: int = Query(10,  ge=1, le=10,   description="フレーム数 (1–10, default 10)"),
) -> StreamingResponse:
    """Server-Sent Events stream — Resonance Max-Cut × MIDI fusion (B地点第八画面).

    Runs run_quantum_sim() + build_resonance_frame() *frames* times and emits
    resonance_update / resonance_tick / stream_end events.
    Used by the RESONANCE_VIZ Flet screen (Phase M, cure-{era}-r5).

    - ``?shapes=LINE,CUBE`` — キャンディ群（カンマ区切り）
    - ``?round=N``          — 開始ラウンド番号
    - ``?token=...``        — OPERATOR 権限のベアラートークン
    - ``?frames=N``         — フレーム数 (1–10)
    """
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    async def event_generator():
        for i in range(frames):
            current_round = round + i
            try:
                result = await asyncio.to_thread(
                    run_quantum_sim,
                    shapes=shape_list,
                    round_num=current_round,
                    bars=4,
                    offline=True,
                )
                frame = build_resonance_frame_(result)
            except Exception:
                break

            resonance_data = {
                "frame_id":       frame.frame_id,
                "born_at":        frame.born_at,
                "era":            frame.era,
                "version":        frame.version,
                "bpm":            frame.bpm,
                "bars":           frame.bars,
                "mente_total":    frame.mente_total,
                "mente_achieved": frame.mente_achieved,
                "fusion_note":    frame.fusion_note,
                "fused_shapes":   frame.fused_shapes,
                "cut_value":      frame.cut_value,
                "partition_0":    frame.partition_0,
                "partition_1":    frame.partition_1,
                "note_count":     len(frame.notes),
                "ppqn":           frame.ppqn,
                "channels": [
                    {
                        "index":        c.index,
                        "name":         c.name,
                        "coin_labels":  c.coin_labels,
                        "note_count":   c.note_count,
                        "avg_velocity": c.avg_velocity,
                        "cut_weight":   c.cut_weight,
                        "active":       c.active,
                    }
                    for c in frame.channels
                ],
            }
            yield (
                f"event: resonance_update\n"
                f"data: {_json.dumps({'type': 'resonance_update', 'data': resonance_data})}\n\n"
            )

            await asyncio.sleep(2.0)

            tick_data = {
                "type":           "resonance_tick",
                "frame_index":    i,
                "era":            frame.era,
                "bpm":            frame.bpm,
                "mente_total":    frame.mente_total,
                "cut_value":      frame.cut_value,
                "mente_achieved": frame.mente_achieved,
            }
            yield f"event: resonance_tick\ndata: {_json.dumps(tick_data)}\n\n"

            await asyncio.sleep(2.0)

        yield "event: stream_end\ndata: {\"type\": \"stream_end\"}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ── Phase N: MIDI Export endpoint ─────────────────────────────────────────────

class MidiExportRequest(BaseModel):
    shapes:    list[str] = Field(
        ..., min_length=1, max_length=5,
        description="入力キャンディ群 (1–5 shapes: CUBE/RING/TREE/LINE/STAR)",
    )
    round_num: int  = Field(1, ge=1, le=9999, description="蔓旋ラウンド番号")
    bars:      int  = Field(4, ge=1, le=32,   description="Sonnet-Score バー数")
    source:    str  = Field(
        "midi_viz",
        description="フレームソース: midi_viz (r4) または resonance (r5)",
    )


@router.post(
    "/candy/export/midi",
    summary="Phase N — MIDI Format 0 export (cure-{era}-r6)",
    tags=["quantum-sim"],
)
async def candy_export_midi(
    request: MidiExportRequest,
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
):
    """Export quantum-sim fusion result as a MIDI Format 0 (.mid) binary.

    Runs run_quantum_sim() + frame builder + MIDI writer and returns
    the raw .mid bytes with Content-Type audio/midi (B地点第九画面).

    source="midi_viz"  → build_midi_viz_frame()  → frame_to_midi()
    source="resonance" → build_resonance_frame() → frame_to_midi(source="resonance")
    """
    from fastapi.responses import Response as _Response
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    for s in request.shapes:
        s_up = s.strip().upper()
        if s_up not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    shape_list = [s.strip().upper() for s in request.shapes]

    try:
        result = await asyncio.to_thread(
            run_quantum_sim,
            shapes=shape_list,
            round_num=request.round_num,
            bars=request.bars,
            offline=True,
        )
        if request.source == "resonance":
            frame  = build_resonance_frame_(result)
            export = _frame_to_midi(frame, source="resonance")
        else:
            frame  = build_midi_viz_frame(result)
            export = _frame_to_midi(frame, source="midi_viz")
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    filename = f"cure-{export.era}-r6-{export.export_id[:8]}.mid"
    return _Response(
        content=export.midi_bytes,
        media_type="audio/midi",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Export-Id":         export.export_id,
            "X-Era":               export.era,
            "X-Version":           export.version,
            "X-Event-Count":       str(export.event_count),
            "X-Duration-Seconds":  str(export.duration_seconds),
        },
    )


# ── Phase O: Score Replay endpoint ────────────────────────────────────────────

@router.get(
    "/candy/score-replay/frames",
    summary="Phase O — Score Replay & Piano-Roll frame (cure-{era}-r7)",
    tags=["quantum-sim"],
)
async def candy_score_replay_frames(
    shapes:    str = Query(..., description="カンマ区切りキャンディ群 e.g. LINE,CUBE"),
    round:     int = Query(1,          ge=1, le=9999, description="蔓旋ラウンド番号"),
    bars:      int = Query(4,          ge=1, le=32,   description="バー数"),
    source:    str = Query("midi_viz", description="midi_viz | resonance"),
    token:     str = Query(...,                        description="Bearer token (OPERATOR)"),
) -> dict:
    """Run export pipeline and return a ScoreReplayFrame as JSON (B地点第十画面).

    GET /candy/score-replay/frames?shapes=LINE&round=1&token=…

    Returns ScoreReplayFrame with piano_roll grid and note list.
    No binary bytes in response — use /candy/export/midi for the .mid file.
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    try:
        result = await asyncio.to_thread(
            run_quantum_sim,
            shapes=shape_list,
            round_num=round,
            bars=bars,
            offline=True,
        )
        if source == "resonance":
            frame  = build_resonance_frame_(result)
            export = _frame_to_midi(frame, source="resonance")
        else:
            frame  = build_midi_viz_frame(result)
            export = _frame_to_midi(frame, source="midi_viz")

        replay = _build_score_replay_frame(export, history_index=0)
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return {
        "frame_id":         replay.frame_id,
        "born_at":          replay.born_at,
        "era":              replay.era,
        "version":          replay.version,
        "bpm":              replay.bpm,
        "ppqn":             replay.ppqn,
        "bars":             replay.bars,
        "source":           replay.source,
        "event_count":      replay.event_count,
        "duration_ticks":   replay.duration_ticks,
        "duration_seconds": replay.duration_seconds,
        "history_index":    replay.history_index,
        "notes": [
            {
                "tick":           n.tick,
                "channel":        n.channel,
                "note":           n.note,
                "velocity":       n.velocity,
                "duration_ticks": n.duration_ticks,
                "label":          n.label,
            }
            for n in replay.notes
        ],
        "piano_roll": [
            {
                "bar":         c.bar,
                "pitch_class": c.pitch_class,
                "octave":      c.octave,
                "channel":     c.channel,
                "velocity":    c.velocity,
            }
            for c in replay.piano_roll
        ],
    }


# ── Phase P: Punchcard Engine endpoint ───────────────────────────────────────

@router.get(
    "/candy/punchcard/frame",
    summary="Phase P — 串刺し螺旋サイコロ × Punchcard Engine frame (cure-{era}-r8)",
    tags=["quantum-sim"],
)
async def candy_punchcard_frame(
    shapes:  str   = Query(..., description="カンマ区切りキャンディ群 e.g. LINE,CUBE"),
    round:   int   = Query(1,     ge=1,  le=9999, description="蔓旋ラウンド番号"),
    bars:    int   = Query(4,     ge=1,  le=32,   description="バー数"),
    epsilon: float = Query(0.019, ge=0.0, le=1.0, description="ε_disp noise perturbation"),
    token:   str   = Query(...,                   description="Bearer token (OPERATOR)"),
) -> dict:
    """Run quantum-sim and return a PunchcardFrame as JSON (B地点第十一画面).

    GET /candy/punchcard/frame?shapes=LINE&round=1&token=…

    Returns 4 punchcard grids: Dynamic A/B (8×16, quaternion-driven) and
    Static A/B (50-byte claim record + selective disclosure mask).
    No binary bytes in response — all grids are integer bit-arrays.
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    try:
        result = await asyncio.to_thread(
            run_quantum_sim,
            shapes=shape_list,
            round_num=round,
            bars=bars,
            offline=True,
        )
        pf = _build_punchcard_frame(result, epsilon=epsilon, t_steps=16)
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    def _grid(g) -> dict:
        return {"tracks": g.tracks, "steps": g.steps, "bits": g.bits,
                "track_labels": g.track_labels, "pattern": g.pattern}

    def _static(s) -> dict:
        return {
            "pattern":          s.pattern,
            "claim_record":     s.claim_record,
            "claim_record_hex": s.claim_record_hex,
            "bits":             s.bits,
            "track_labels":     s.track_labels,
            "disclosure_mask":  s.disclosure_mask,
            "merkle_root":      s.merkle_root,
        }

    return {
        "frame_id":             pf.frame_id,
        "born_at":              pf.born_at,
        "era":                  pf.era,
        "version":              pf.version,
        "shape":                pf.shape,
        "theta_q":              pf.theta_q,
        "theta_disp":           pf.theta_disp,
        "theta_disp_mode":      pf.theta_disp_mode,
        "epsilon_perturbation": pf.epsilon_perturbation,
        "mente_total":          pf.mente_total,
        "helix_radius":         pf.helix_radius,
        "t_steps":              pf.t_steps,
        "dynamic_a":            _grid(pf.dynamic_a),
        "dynamic_b":            _grid(pf.dynamic_b),
        "static_a":             _static(pf.static_a),
        "static_b":             _static(pf.static_b),
    }


# ── Phase Q: Knot Score Engine endpoint ──────────────────────────────────────

@router.get(
    "/candy/knot-score/frame",
    summary="Phase Q — _Sonnet-Score-API × Knot Score Engine frame (cure-{era}-r9)",
    tags=["quantum-sim"],
)
async def candy_knot_score_frame(
    shapes:      str   = Query(...,    description="カンマ区切りキャンディ群 e.g. LINE,CUBE"),
    round:       int   = Query(1,      ge=1, le=9999, description="蔓旋ラウンド番号"),
    bars:        int   = Query(4,      ge=1, le=32,   description="バー数"),
    knot:        str   = Query("もやい結び", description="結び目名 (knots3d.com 246種)"),
    bow_pos:     float = Query(1.0,    ge=0.0, le=1.0, description="弓位置 0=normale 1=hinterm Steg(水中)"),
    epsilon:     float = Query(0.019,  ge=0.0, le=1.0, description="ε_disp noise perturbation"),
    token:       str   = Query(...,            description="Bearer token (OPERATOR)"),
) -> dict:
    """Run quantum-sim and return a KnotScoreFrame as JSON (B地点第十二画面).

    GET /candy/knot-score/frame?shapes=LINE&knot=もやい結び&bow_pos=1.0&token=…

    Returns 4 vertical strip voices (fig 13), Magic Circle ring 12×16 (fig 9/14),
    and GarageBand 2×8 loop grid (fig 14).
    bow_pos=1.0 → fully underwater (hinterm Steg, LPF 200 Hz).
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    try:
        result = await asyncio.to_thread(
            run_quantum_sim,
            shapes=shape_list,
            round_num=round,
            bars=bars,
            offline=True,
        )
        kf = _build_knot_score_frame(result, knot_name=knot, bow_position=bow_pos, epsilon=epsilon)
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    def _strip(s) -> dict:
        return {
            "voice_id":   s.voice_id,
            "midi_ch":    s.midi_ch,
            "technique":  s.technique,
            "bow_pos":    s.bow_pos,
            "filter_hz":  s.filter_hz,
            "base_note":  s.base_note,
            "velocity":   s.velocity,
            "note_count": len(s.notes),
            "gliss_arc":  s.gliss_arc,
        }

    return {
        "frame_id":       kf.frame_id,
        "born_at":        kf.born_at,
        "era":            kf.era,
        "version":        kf.version,
        "knot_name":      kf.knot_name,
        "knot_pitch":     kf.knot_pitch,
        "pitch_name":     kf.pitch_name,
        "knot_family":    kf.knot_family,
        "theta_q":        kf.theta_q,
        "bow_position":   kf.bow_position,
        "filter_hz":      kf.filter_hz,
        "technique":      kf.technique,
        "mente_total":    kf.mente_total,
        "duration_ticks": kf.duration_ticks,
        "strips":         [_strip(s) for s in kf.strips],
        "magic_circle": {
            "positions":   kf.magic_circle.positions,
            "t_steps":     kf.magic_circle.t_steps,
            "placements":  kf.magic_circle.placements,
            "pitch_names": kf.magic_circle.pitch_names,
            "throw_arc":   kf.magic_circle.throw_arc,
        },
        "gb_grid": {
            "rows":       kf.gb_grid.rows,
            "cols":       kf.gb_grid.cols,
            "cells":      kf.gb_grid.cells,
            "row_labels": kf.gb_grid.row_labels,
            "loop_a":     kf.gb_grid.loop_a,
            "loop_b":     kf.gb_grid.loop_b,
        },
    }

# ── Phase R: Cure-BMI × KnotScore endpoint ───────────────────────────────────

@router.get(
    "/candy/cure-bmi/session",
    summary="Cure-BMI × KnotScore Integration Session (cure-{era}-r10)",
    tags=["candy"],
)
async def candy_cure_bmi_session(
    shapes:         str   = Query("LINE", description="Comma-separated shape names"),
    round:          int   = Query(1,     ge=1, le=100),
    bars:           int   = Query(4,     ge=1, le=64),
    knot:           str   = Query("もやい結び", description="Knot name from knots3d.com"),
    dominant_hz:    float = Query(10.0,  ge=0.5, le=200.0),
    coherence_q:    float = Query(0.75,  ge=0.0, le=1.0),
    impedance_kohm: float = Query(4.0,   ge=0.0, le=100.0),
    focus:          float = Query(0.5,   ge=0.0, le=1.0),
    calm:           float = Query(0.5,   ge=0.0, le=1.0),
    energy:         float = Query(0.5,   ge=0.0, le=1.0),
    bow_pos:        float = Query(1.0,   ge=0.0, le=1.0),
    epsilon:        float = Query(1e-6,  ge=0.0),
    scene:          str   = Query("trading",
                                  description="trading|soccer|surfing|climbing|live"),
    immersion:      float = Query(1.0,   ge=0.0, le=1.0),
    token:          str   = Query(...,   description="API token"),
) -> dict:
    """Cure-BMI × KnotScore Integration — cure-{era}-r10.

    GET /candy/cure-bmi/session?shapes=LINE&knot=もやい結び
        &dominant_hz=10.0&coherence_q=0.75&impedance_kohm=4.0
        &focus=0.5&calm=0.5&energy=0.5&bow_pos=1.0
        &scene=trading&immersion=1.0&token=…

    Maps EEG/BMI state onto KnotScoreFrame parameters and returns a unified
    CureBmiFrame with FIKU/384candy RemixLayer for LIVE game/sports audio.
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    _VALID_SCENES = {"trading", "soccer", "surfing", "climbing", "live"}
    if scene not in _VALID_SCENES:
        raise HTTPException(422, f"unknown scene {scene!r}; valid: {sorted(_VALID_SCENES)}")

    try:
        result = await asyncio.to_thread(
            run_quantum_sim,
            shapes=shape_list,
            round_num=round,
            bars=bars,
            offline=True,
        )
        frame = _build_cure_bmi_frame(
            result,
            knot_name=knot,
            dominant_hz=dominant_hz,
            coherence_q=coherence_q,
            impedance_kohm=impedance_kohm,
            focus=focus,
            calm=calm,
            energy=energy,
            bow_position=bow_pos,
            epsilon=epsilon,
            scene=scene,
            immersion=immersion,
        )
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return frame.to_dict()

# ── HDNA: Harmonia DNA Format endpoint ───────────────────────────────────────

@router.get(
    "/candy/hdna/pack",
    summary="Pack a CureBmiFrame into a .hdna music DNA card (~2 KB)",
    tags=["candy"],
)
async def candy_hdna_pack(
    shapes:         str   = Query("LINE", description="Comma-separated shape names"),
    round:          int   = Query(1,     ge=1, le=100),
    bars:           int   = Query(4,     ge=1, le=64),
    knot:           str   = Query("もやい結び"),
    dominant_hz:    float = Query(10.0,  ge=0.5, le=200.0),
    coherence_q:    float = Query(0.75,  ge=0.0, le=1.0),
    impedance_kohm: float = Query(4.0,   ge=0.0, le=100.0),
    focus:          float = Query(0.5,   ge=0.0, le=1.0),
    calm:           float = Query(0.5,   ge=0.0, le=1.0),
    energy:         float = Query(0.5,   ge=0.0, le=1.0),
    bow_pos:        float = Query(1.0,   ge=0.0, le=1.0),
    scene:          str   = Query("trading"),
    region_code:    str   = Query("JP-00", max_length=12),
    two_ago:        Optional[str] = Query(None, description="frame_id 前々回"),
    previous:       Optional[str] = Query(None, description="frame_id 前回"),
    next_hint:      Optional[str] = Query(None, description="frame_id 次回ヒント"),
    token:          str   = Query(...),
) -> dict:
    """Build a CureBmiFrame and pack it into a .hdna binary card.

    Returns:
      hdna_b64:    base64-encoded .hdna binary (~2 KB)
      size_bytes:  raw byte length
      card:        human-readable card summary dict
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    try:
        result = await asyncio.to_thread(
            run_quantum_sim,
            shapes=shape_list,
            round_num=round,
            bars=bars,
            offline=True,
        )
        bmi_frame = _build_cure_bmi_frame(
            result,
            knot_name=knot,
            dominant_hz=dominant_hz,
            coherence_q=coherence_q,
            impedance_kohm=impedance_kohm,
            focus=focus,
            calm=calm,
            energy=energy,
            bow_position=bow_pos,
            scene=scene,
        )
        frame_dict = bmi_frame.to_dict()
        card = _build_hdna_card(
            frame_dict,
            region_code=region_code,
            two_ago=two_ago,
            previous=previous,
            next_hint=next_hint,
        )
        raw      = _hdna_encode(card)
        b64_str  = _hdna_encode_b64(card)
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return {
        "hdna_b64":   b64_str,
        "size_bytes": len(raw),
        "card":       card.to_dict(),
        "spec_rev":   "1.0",
    }


@router.get(
    "/candy/famidancer/session",
    summary="FAMIDANCER'S Kit: AnimHint → DanceMove session (cure-{era}-r12)",
    tags=["candy"],
)
async def candy_famidancer_session(
    shapes:         str   = Query("LINE", description="Comma-separated shape names"),
    round:          int   = Query(1,     ge=1, le=100),
    bars:           int   = Query(4,     ge=1, le=64),
    dominant_hz:    float = Query(10.0,  ge=0.5, le=200.0),
    coherence_q:    float = Query(0.75,  ge=0.0, le=1.0),
    impedance_kohm: float = Query(4.0,   ge=0.0, le=100.0),
    focus:          float = Query(0.5,   ge=0.0, le=1.0),
    calm:           float = Query(0.5,   ge=0.0, le=1.0),
    energy:         float = Query(0.5,   ge=0.0, le=1.0),
    bow_pos:        float = Query(1.0,   ge=0.0, le=1.0),
    scene:          str   = Query("trading"),
    immersion:      float = Query(1.0,   ge=0.0, le=1.0),
    token:          str   = Query(...),
) -> dict:
    """Build a FamidancerFrame: Phase R (BMI) → Phase S (AnimHint) → Phase T (DanceMove).

    Returns the full kinesthetic + audio control frame for FIKU / 384candy devices.
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    try:
        result = await asyncio.to_thread(
            run_quantum_sim,
            shapes=shape_list,
            round_num=round,
            bars=bars,
            offline=True,
        )
        fd_frame = _build_famidancer_frame(
            result,
            dominant_hz=dominant_hz,
            coherence_q=coherence_q,
            impedance_kohm=impedance_kohm,
            focus=focus,
            calm=calm,
            energy=energy,
            bow_position=bow_pos,
            scene=scene,
            immersion=immersion,
        )
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return fd_frame.to_dict()


# ── Phase U: .hdna Music Simulation endpoint ──────────────────────────────────

@router.get(
    "/candy/hdna/sim",
    summary=".hdna Music Simulation: HdnaCard → Tone.js + MIDI (cure-{era}-r13)",
    tags=["candy"],
)
async def candy_hdna_sim(
    shapes:         str   = Query("LINE", description="Comma-separated shape names"),
    round:          int   = Query(1,     ge=1, le=100),
    bars:           int   = Query(4,     ge=1, le=64),
    knot:           str   = Query("もやい結び"),
    dominant_hz:    float = Query(10.0,  ge=0.5, le=200.0),
    coherence_q:    float = Query(0.75,  ge=0.0, le=1.0),
    impedance_kohm: float = Query(4.0,   ge=0.0, le=100.0),
    focus:          float = Query(0.5,   ge=0.0, le=1.0),
    calm:           float = Query(0.5,   ge=0.0, le=1.0),
    energy:         float = Query(0.5,   ge=0.0, le=1.0),
    bow_pos:        float = Query(1.0,   ge=0.0, le=1.0),
    scene:          str   = Query("trading",
                                  description="trading|soccer|surfing|climbing|live"),
    region_code:    str   = Query("JP-00", max_length=12),
    token:          str   = Query(...,   description="API token"),
) -> dict:
    """Pack a CureBmiFrame into .hdna and simulate playback as Tone.js + MIDI.

    GET /candy/hdna/sim?shapes=LINE&scene=soccer&token=…

    Returns:
      spec_rev:         .hdna spec revision ("1.0")
      era:              musical era (baroque … inner_world)
      bpm:              beats per minute from MDNA chunk
      instrument:       era-mapped synthesizer type
      reverb:           scene-mapped reverb preset
      note_count:       number of note events in MDNA
      tone_js_sequence: Tone.js Part-compatible JSON sequence
      midi_b64:         base64-encoded Standard MIDI Type-0 file
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    shape_list = [s.strip().upper() for s in shapes.split(",") if s.strip()]
    if not shape_list:
        raise HTTPException(422, "shapes must not be empty")
    for s in shape_list:
        if s not in SHAPE_CIRCUIT_MAP:
            raise HTTPException(422, f"unknown shape {s!r}; valid: {sorted(SHAPE_CIRCUIT_MAP)}")

    _VALID_SCENES = {"trading", "soccer", "surfing", "climbing", "live"}
    if scene not in _VALID_SCENES:
        raise HTTPException(422, f"unknown scene {scene!r}; valid: {sorted(_VALID_SCENES)}")

    try:
        result = await asyncio.to_thread(
            run_quantum_sim,
            shapes=shape_list,
            round_num=round,
            bars=bars,
            offline=True,
        )
        bmi_frame = _build_cure_bmi_frame(
            result,
            knot_name=knot,
            dominant_hz=dominant_hz,
            coherence_q=coherence_q,
            impedance_kohm=impedance_kohm,
            focus=focus,
            calm=calm,
            energy=energy,
            bow_position=bow_pos,
            scene=scene,
        )
        frame_dict = bmi_frame.to_dict()
        card = _build_hdna_card(frame_dict, region_code=region_code)
        sim  = _hdna_simulate(card)
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return sim.to_dict()


# ── Phase V: PPC Chess × Famidance Kit ───────────────────────────────────────

@router.get(
    "/candy/ppc/chess/board",
    summary="PPC Chess × Famidance Kit: board simulation (cure-{era}-r14)",
    tags=["candy"],
)
async def candy_ppc_chess_board(
    turn:               int   = Query(0,    ge=0, le=200,
                                      description="Current turn count"),
    babyface_roles:     str   = Query("",
                                      description="Comma-separated babyface role IDs "
                                                  "(cameraman_jr,near,activist,super_metal,honey_bunny)"),
    night_safari_roles: str   = Query("",
                                      description="Comma-separated night-safari role IDs "
                                                  "(kirall,duplicate_kirall,super_ninja,phantom_spy)"),
    include_third:      bool  = Query(True,
                                      description="Include Mello & Love (third faction)"),
    token:              str   = Query(..., description="API token"),
) -> dict:
    """Simulate a PPC (Physical Prompt Chess) board with Famidance Kit.

    GET /candy/ppc/chess/board?turn=15&token=…

    Returns:
      fiku_shape:       predicted FIKU formation (LINE/CIRCLE/CROSS/TRIANGLE/SPIRAL/KNOT)
      fiku_description: Japanese description of the formation
      phase:            board phase (opening/midgame/chase/endgame)
      bpm:              phase-mapped BPM
      dance_moves:      Famidance DanceMove dict per active piece
      tug_of_war_pct:   Babyface vs Night Safari percentage gauge
      compact_hud:      ASCII HUD string
      hdna_params:      .hdna API parameter hints for this board state
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        from cure_oracle.ppc_chess import RoleId
        bf_roles = _ppc_parse_roles(babyface_roles)    if babyface_roles.strip()     else None
        ns_roles = _ppc_parse_roles(night_safari_roles) if night_safari_roles.strip() else None

        pieces = _ppc_canonical_board(
            babyface_roles=bf_roles,
            night_safari_roles=ns_roles,
            include_third=include_third,
        )
        result = _ppc_simulate_board(pieces, turn_count=turn)
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result.to_dict()


# ── Phase W: PPC Virtual Benchmark ────────────────────────────────────────────

@router.get(
    "/candy/ppc/benchmark",
    summary="PPC Virtual Benchmark: Gemini-Candy-Flash vs Sonnet-Score-API (cure-{era}-r15)",
    tags=["candy"],
)
async def candy_ppc_benchmark(
    rounds: int           = Query(10,  ge=1, le=50,
                                  description="Number of PPC game rounds to simulate (1–50)"),
    seed:   Optional[int] = Query(None,
                                  description="RNG seed for reproducibility; omit for random"),
    token:  str           = Query(..., description="API token"),
) -> dict:
    """Virtual benchmark: Gemini-Candy-Flash vs Sonnet-Score-API on the PPC game engine.

    GET /candy/ppc/benchmark?rounds=10&seed=42&token=…

    Simulates *rounds* PPC game rounds on the authority-server state engine
    (ppc_game_state.py) with two AI strategy profiles head-to-head:

    - **Gemini-Candy-Flash** (preferred role: MELLO)
      Flash-speed decisions, high creativity, bold high-risk moves.

    - **Sonnet-Score-API** (preferred role: N)
      Methodical analysis, high accuracy, deep strategic lookahead.

    Returns per-round outcomes, aggregate win rates, average scores, and a
    compact ASCII HUD comparing both profiles.
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        result = _ppc_run_benchmark(
            rounds=rounds,
            seed=seed,
            gemini=_GEMINI_CANDY_FLASH,
            sonnet=_SONNET_SCORE_API,
        )
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result.to_dict()


# ── Phase X: Amagi Homestead Field ────────────────────────────────────────────

@router.get(
    "/candy/amagi/field",
    summary="Amagi Homestead Field (cure-{era}-r16) — Quest B→A→C",
    tags=["candy"],
)
def candy_amagi_field(
    token:            str = Query(..., description="Bearer token (OPERATOR role required)"),
    visual_effect:    int = Query(0,   ge=0, le=2, description="GLSL effect: 0=NONE 1=DOLLAR_BILL 2=SURVEILLANCE"),
    simulate_packets: int = Query(0,   ge=0, le=20, description="Number of test packets to inject (0 = none)"),
    escalate_xkira:   bool = Query(False, description="Simulate X-Kira privilege escalation (Quest A demo)"),
) -> dict:
    """Amagi Homestead Field simulation (B地点第十九画面, Phase X).

    GET /candy/amagi/field?visual_effect=1&simulate_packets=5&token=…

    Integrates the three quest arenas:
      B — 80-Pod Kubernetes クラスター設計・Blue-Green デプロイ
      A — X-Kira ゼロトラスト権限昇格検証
      C — パケットキャプチャ改ざん解析 (反チート最終決戦)

    Returns:
      - cluster_status       (Quest B) — Pod群のデプロイ状態マップ
      - zero_trust_results   (Quest A) — 全プレイヤーのロール検証結果
      - packet_analysis      (Quest C) — パケット改ざん率・判定
      - visual_effect_params         — GLSL シェーダーパラメーター
      - quest_log                    — 天城フィールドクエストログ

    Field constants (IBM 天城ホームステッド):
      標高 820m → altitude_bonus 0.820 / BPM 820 / 80室 → 80 Pod
    """
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _amagi_default_session("amagi-api-00")

        # Quest B: Blue-Green deploy cycle (advance to GREEN as demo)
        session.trigger_blue_green_switch()
        session.advance_to_area(_AmagiArea.LOBBY_OBSERVATORY)

        # Quest A: optional X-Kira escalation demo
        if escalate_xkira:
            xkira_pod = next(
                (p for p in session.pods.values() if p.role == "X_KIRA"), None
            )
            if xkira_pod:
                session.escalate_privilege(xkira_pod.pod_id)

        zero_trust_results = [
            session.verify_role_zero_trust(p.player_id).to_dict()
            for p in session.pods.values()
        ]

        # Quest C: optional packet simulation
        if simulate_packets > 0:
            import random as _random
            rng = _random.Random(1968)
            players = list(session.pods.values())
            ptypes = ["POSITION", "ACTION", "HEARTBEAT", "CHAT"]
            tamper_sigs = ["REPLAY_ATTACK", "POSITION_INJECTION", "TIMING_HACK"]
            for i in range(simulate_packets):
                src = rng.choice(players).player_id
                dst = rng.choice(players).player_id
                ptype = rng.choice(ptypes)
                tampered = rng.random() < 0.25   # 25% tamper rate
                sig = rng.choice(tamper_sigs) if tampered else ""
                session.inject_packet(src, dst, ptype, tampered, sig)

        # GLSL visual effect params
        effect_mode = _VisualEffectMode(visual_effect)
        session.activate_visual_effect(effect_mode)
        glsl_params = _amagi_glsl_params(effect_mode).to_dict()

        result = session.to_dict()
        result["zero_trust_results"] = zero_trust_results
        result["visual_effect_params"] = glsl_params

    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase Y: Amagi Executive Mode + FIKU MOUNTAIN ─────────────────────────────

@router.get(
    "/candy/amagi/executive",
    summary="Amagi Executive Mode + FIKU MOUNTAIN (cure-{era}-r17) — B地点第二十画面",
    tags=["candy"],
)
def candy_amagi_executive(
    token:           str  = Query(..., description="Bearer token (OPERATOR role required)"),
    activate_tenchi: bool = Query(False, description="Activate 天裁コマンド (TENCHI_RANGE.FULL_ROW demo)"),
) -> dict:
    """Amagi Executive Mode: FIKU MOUNTAIN formation, IBM Quantum Node AMA-820, BPM 820."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _amagi_exec_session("amagi-exec-api")
        result = session.to_dict()
        if activate_tenchi:
            tenchi_result = session.activate_tenchi("KIRAL")
            result["tenchi_result"] = tenchi_result
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase Z: Famidance Kit — AnimHint + DanceMove + 5v5 HUD ──────────────────

@router.get(
    "/candy/famidance/kit",
    summary="Famidance Kit: AnimHint + DanceMove + 5v5 HUD (cure-{era}-r18) — B地点第二十一画面",
    tags=["candy"],
)
def candy_famidance_kit(
    token:         str  = Query(..., description="Bearer token (OPERATOR role required)"),
    advance_phase: bool = Query(False, description="Advance HUD phase OPENING→MIDGAME→FINALE"),
) -> dict:
    """Famidance Kit: 6 dance styles × FIKU shapes, BPM 90→115→140, 5v5 HUD."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _famidance_session("famidance-api")
        if advance_phase:
            session.hud.advance_phase()
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AA: ZKP Role Concealment + Transceiver Network ─────────────────────

@router.get(
    "/candy/zkp/network",
    summary="ZKP Role Concealment + Transceiver Network (cure-{era}-r19) — B地点第二十二画面",
    tags=["candy"],
)
def candy_zkp_network(
    token:       str  = Query(..., description="Bearer token (OPERATOR role required)"),
    jam_channel: bool = Query(False, description="Jam first open channel (SUPER_NINJA demo)"),
) -> dict:
    """ZKP commitments, transceiver channels, identity card theft, N special abilities."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _zkp_session("zkp-api")
        if jam_channel:
            open_channels = [
                cid for cid, ch in session.channels.items()
                if ch.state == _ChannelState.OPEN
            ]
            if open_channels:
                session.jam_channel(open_channels[0], "Player_SuperNinja")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AB: 緊急会議 + Death Note Transfer Protocol ─────────────────────────

@router.get(
    "/candy/meeting/protocol",
    summary="緊急会議 + Death Note Transfer Protocol (cure-{era}-r20) — B地点第二十三画面",
    tags=["candy"],
)
def candy_meeting_protocol(
    token:       str  = Query(..., description="Bearer token (OPERATOR role required)"),
    new_meeting: bool = Query(False, description="Spawn a fresh MeetingSession (ignores uses_remaining check)"),
) -> dict:
    """Emergency meeting (スーパーメタル), Death Note (キラール), Clone Kiral conversion."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _meeting_session("meeting-api")
        if new_meeting:
            # Reset uses_remaining for demo purposes
            session.super_metal_uses_remaining = _SUPER_METAL_USES
            session.call_emergency_meeting("Player_SuperMetal")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AC: MENTE Score Engine + Four Kings ─────────────────────────────────

@router.get(
    "/candy/mente/engine",
    summary="MENTE Score Engine + Four Kings (cure-{era}-r21) — B地点第二十四画面",
    tags=["candy"],
)
def candy_mente_engine(
    token:   str  = Query(..., description="Bearer token (OPERATOR role required)"),
    new_run: bool = Query(False, description="Append a fresh partial run to the session"),
) -> dict:
    """MENTE: PHI×√2 threshold, S1–S4 slots, four kings, era progression."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _mente_session("mente-api")
        if new_run:
            session.start_run("run-extra")
            session.record_slot("Player_Mello", "MELLO", 0.820)
            session.finalize_run()
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AD: Amagi Seminar Phase Engine + Investigation Progress ──────────────

@router.get(
    "/candy/amagi/seminar",
    summary="Amagi Seminar Phase Engine + Investigation Progress (cure-{era}-r22) — B地点第二十五画面",
    tags=["candy"],
)
def candy_amagi_seminar(
    token:        str  = Query(..., description="Bearer token (OPERATOR role required)"),
    new_seminar:  bool = Query(False, description="Restart with a fresh AmagiSeminarSession"),
) -> dict:
    """ACTION_PHASE → MEETING_PHASE → UPDATE_CLIENT_ROLE_STATE, 天城高地ボーナス×0.820."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _seminar_session("seminar-api")
        if new_seminar:
            session = _seminar_session("seminar-api-new")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AE: PPC Board Formation Engine ──────────────────────────────────────

@router.get(
    "/candy/ppc/formation",
    summary="PPC Board Formation Engine — FIKU shapes × 21×21 grid (cure-{era}-r23) — B地点第二十六画面",
    tags=["candy"],
)
def candy_ppc_formation(
    token:        str           = Query(..., description="Bearer token (OPERATOR role required)"),
    shape_filter: Optional[str] = Query(None, description="Filter formations by FikuShape (e.g. MOUNTAIN)"),
) -> dict:
    """FIKU formation simulation: LINE/CIRCLE/CROSS/TRIANGLE/SPIRAL/KNOT/MOUNTAIN × 21×21 grid."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    if shape_filter is not None:
        try:
            _FikuShape(shape_filter.upper())
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail=f"unknown shape {shape_filter!r}; valid: {[s.value for s in _FikuShape]}",
            )

    try:
        session = _formation_session("formation-api")
        result = session.to_dict()
        if shape_filter is not None:
            sf = shape_filter.upper()
            result["formations"] = [
                f for f in result["formations"] if f["shape"] == sf
            ]
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AF: Third Party Intrusion Engine ────────────────────────────────────

@router.get(
    "/candy/third/party",
    summary="Third Party Intrusion Engine — メロ & ラブ 第三陣営 (cure-{era}-r24) — B地点第二十七画面",
    tags=["candy"],
)
def candy_third_party(
    token:    str = Query(..., description="Bearer token (OPERATOR role required)"),
    contract: str = Query("MELLO", description="初回コマンド契約: MELLO or LOVE"),
) -> dict:
    """メロ & ラブ — 第三陣営/第四陣営: 銃による襲撃、会議の誘導、KNOT陣営交差点、独自勝利条件."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    contract_upper = contract.upper()
    try:
        _MelloLoveContract(contract_upper)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail=f"unknown contract {contract!r}; valid: MELLO, LOVE",
        )

    try:
        session = _third_party_session("third-party-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AG: Amagi BPM Scene Engine ─────────────────────────────────────────

@router.get(
    "/candy/amagi/bpm-scene",
    summary="Amagi BPM Scene Engine — AnimHint×DanceStyle×BPM 820×SubGrid 20×32 (cure-{era}-r25) — B地点第二十八画面",
    tags=["candy"],
)
def candy_amagi_bpm_scene(
    token:        str           = Query(..., description="Bearer token (OPERATOR role required)"),
    phase_filter: Optional[str] = Query(None, description="Filter dance moves by BoardPhase (e.g. AMAGI)"),
) -> dict:
    """AnimHint.scene×DanceMove.style×BPM scale 90→115→140→820 (天城フィールド専用 .hdna BPM) × SubGrid 20×32."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    if phase_filter is not None:
        try:
            _BoardPhase(phase_filter.upper())
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail=f"unknown phase {phase_filter!r}; valid: {[p.value for p in _BoardPhase]}",
            )

    try:
        session = _bpm_scene_session("bpm-scene-api")
        result = session.to_dict()
        if phase_filter is not None:
            pf = phase_filter.upper()
            result["dance_moves"] = [
                m for m in result["dance_moves"] if m["phase"] == pf
            ]
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AH: Amagi Executive Mode ───────────────────────────────────────────

@router.get(
    "/candy/amagi/executive-mode",
    summary="Amagi Executive Mode — 10+6 players, PPC→Business roles, IBM QPU AMA-820 (cure-{era}-r26) — B地点第二十九画面",
    tags=["candy"],
)
def candy_amagi_executive_mode(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """天城エグゼクティブ・モード: 10+6 プレイヤー、PPC役職→ビジネス役職マッピング、IBM QPU Node AMA-820."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _exec_mode_session("exec-mode-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AI: Identity Card Engine ────────────────────────────────────────────

@router.get(
    "/candy/identity/cards",
    summary="Identity Card Engine — 身分証/ノート/裁き/寝返り/SPK/緊急会議 (cure-{era}-r27) — B地点第三十画面",
    tags=["candy"],
)
def candy_identity_cards(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """PPC 身分証システム: キラール裁き、スーパーニンジャ窃取、N SPKの尾行、スーパーメタル緊急会議（1試合1回）."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _id_card_session("id-card-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AJ: Investigation Progress Engine ───────────────────────────────────

@router.get(
    "/candy/investigation/progress",
    summary="Investigation Progress Engine — 天城フィールド効果/捜査進捗/MOUNTAIN天裁 (cure-{era}-r28) — B地点第三十一画面",
    tags=["candy"],
)
def candy_investigation_progress(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """天城フィールド効果(+0.820/tick)、ハニーバニー証拠収集、キラール天裁 MOUNTAIN→全列射程."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _investigation_session("investigation-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AK: Transceiver Network Engine ──────────────────────────────────────

@router.get(
    "/candy/transceiver/network",
    summary="Transceiver Network Engine — トランシーバー通信/SPK傍受/怪盗スパイ攪乱 (cure-{era}-r29) — B地点第三十二画面",
    tags=["candy"],
)
def candy_transceiver_network(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """カメラマンJr.↔activist SECURE通信、スーパーニンジャ↔キラール ENCRYPTED連携、N SPK傍受、怪盗スパイ攪乱."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _transceiver_session("transceiver-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AL: Tension Gauge Engine ────────────────────────────────────────────

@router.get(
    "/candy/tension/gauge",
    summary="Tension Gauge Engine — 5v5ベビーフェイス vs ナイトサファリ タグオブウォーゲージ (cure-{era}-r30) — B地点第三十三画面",
    tags=["candy"],
)
def candy_tension_gauge(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """天城フィールド効果(AMAGI_PUSH_BONUS=0.820)付き5v5ゲージ: 証拠/転向/傍受/裁き イベント駆動."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _tension_gauge_session("tension-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AM: ZKP Role Concealment Engine ─────────────────────────────────────

@router.get(
    "/candy/zkp/proof",
    summary="ZKP Role Concealment Engine — Amagi Principle ロール隠蔽/零知識証明 (cure-{era}-r31) — B地点第三十四画面",
    tags=["candy"],
)
def candy_zkp_proof(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """ZKPコミットメント/チャレンジ/検証: AMAGI_ZKP_SEED=1968, 「日常とは異なる視点」Amagi Principle."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _zkp_session("zkp-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AN: .hdna Card Engine ───────────────────────────────────────────────

@router.get(
    "/candy/hdna/cards",
    summary=".hdna Card Engine — Famidance Kit BPM/AnimHint/BoardPhase カード発行 (cure-{era}-r32) — B地点第三十五画面",
    tags=["candy"],
)
def candy_hdna_cards(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """開幕90→中盤115→終盤140 BPMスケール, AnimScene(trading/soccer/live), DanceStyle陣営マッピング, BPM_AMAGI=820."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _hdna_session("hdna-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BM / S1: Open Silicon QPU Topology Engine ──────────────────────────
@router.get(
    "/candy/open/silicon/qpu/topology",
    summary="Open Silicon QPU Topology — 12-node sanctuary graph × 7 KernelInstance × OCLP×7 × ChainOfTrust (cure-S1-r57)",
    tags=["candy"],
)
def candy_open_silicon_qpu_topology(token: str = Query(...)):
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")
    try:
        session = _open_silicon_qpu_topology_session("open-silicon-qpu-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))
    return result


# ── Phase BL / S1: PunchCard OS Engine (HDNA format) ─────────────────────────
@router.get("/candy/punch/card/os", summary="PunchCard OS — HDNA .hdna VFS build", tags=["candy"])
def candy_punch_card_os(token: str = Query(...)):
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")
    try:
        session = _punch_card_os_session("punch-card-os-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))
    return result


# ── Phase BK / S1: MENTE-AMAGI Dual Loop Synchronization Engine ──────────────

@router.get(
    "/candy/mente/amagi/dual/loop",
    summary="MENTE-AMAGI Dual Loop Sync — LOOP-A(AMAGI×0.820)×LOOP-B(MENTE×135°)×Galaxy航路(ANIMATION×3+WHITE_PAPER×3)×QPUサーキット合成準備 (cure-S1-r55)",
    tags=["candy"],
)
def candy_mente_amagi_dual_loop(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
):
    """MENTE-AMAGI デュアルループ同期エンジン。

    LOOP-A: AMAGI軸(回転0°、ボーナス×0.820)。
    LOOP-B: MENTE軸(回転135°、ターゲット1.5、同期ファクター×0.3075)。
    Galaxy航路: ANIMATION×3(東京→金沢/東京→博多/広島→松山) + WHITE_PAPER×3(函館→東京/大阪→鹿児島/仙台→天城)。
    DUAL_SYNC_MULTIPLIER=1.820、bingo_count=5(50÷10)。
    sync_ratio≥0.820でQPU_CIRCUIT_SYNTHESIS_PREP_r55発動。
    """
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")
    try:
        session = _mente_amagi_dual_loop_session("mente-amagi-dual-loop-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))
    return result


# ── Phase BJ / S1: Transport Network Expansion Engine ────────────────────────

@router.get(
    "/candy/transport/network/expansion",
    summary="Transport Network Expansion — ふるさと交通網拡張×新幹線(東海道/山陽/東北/九州/北陸)×船旅(青函/太平洋/瀬戸内)×12ステーション (cure-S1-r54)",
    tags=["candy"],
)
def candy_transport_network_expansion(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
):
    """ふるさと交通網拡張エンジン×新幹線5路線×船旅3航路×12ふるさとステーション。

    函館→仙台→東京→名古屋→京都→大阪→広島→博多→鹿児島→渋谷→金沢→天城(AMAGI×0.820最終到達)。
    新幹線: のぞみ(東海道/山陽)/はやぶさ(東北)/みずほ(九州)/かがやき(北陸)。
    船旅: 青函フェリー(函館↔青森)/太平洋フェリー(大阪↔鹿児島)/瀬戸内海航路(広島↔松山)。
    総収益: 1,638,040¥、bingo_count=4(12÷3)。
    """
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _transport_network_expansion_session("transport-network-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BI / S1: Furusato Popup Sugoroku Engine ────────────────────────────

@router.get(
    "/candy/furusato/popup/sugoroku",
    summary="Furusato Popup Sugoroku — ふるさとフルスクラッチ双六×魔法軸×全世界広告会議event×5ステーション×推薦プロダクト (cure-S1-r53) — B地点第五十六画面",
    tags=["candy"],
)
def candy_furusato_popup_sugoroku(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
):
    """全世界広告会議event×ふるさとフルスクラッチポップアップ双六ゲームループ。

    cure-S1-r53。5ふるさとステーション(函館→仙台→渋谷→京都→天城)を巡る双六:
    - 各ステーション: 20都市+5バナー=25タブ全スクラッチ → 魔法軸解除
    - 魔法軸が解けたら次のふるさとへ進む(ADVANCING → AT_PARKING → SCRATCHING)
    - +[任意の推薦プロダクト]3品: FOOD/EXPERIENCE/STAY×JACKPOT(天城ホームステッド)
    - 全5ステーション完了 → WORLD_CONFERENCE発動・全世界広告会議開幕
    - 総収益1,859,000¥(天城AMAGI×0.820ボーナス込み)
    - SUGOROKU_BINGO_MULTIPLIER=1.820、AMAGI_FURUSATO_BONUS=0.820
    """
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _furusato_popup_sugoroku_session("furusato-popup-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BH / S1: Test Drive Tab Engine ─────────────────────────────────────

@router.get(
    "/candy/test/drive/tabs",
    summary="Test Drive Tabs — カーナビ×25タブゲーム×魔法陣×全世界広告会議(20都市+5バナー) (cure-S1-r52) — B地点第五十五画面",
    tags=["candy"],
)
def candy_test_drive_tabs(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
):
    """カーナビ版テストドライブ×25タブゲーム×魔法陣×全世界広告会議。

    cure-S1-r52。20都市ゾーン(FIKU全7形状)+5バナースロット=25タブ:
    - 全25タブ起動 → 魔法陣WORLD_CONFERENCE発動
    - 5バナー(Apple Music/Trip.com/LocalRetail/IBM Quantum/Multi-Ad)全起動で広告会議開幕
    - カーナビ7経由地点テストドライブルート(bingo_count=2)
    - DRIVE_BINGO_MULTIPLIER=1.820、AMAGI_DRIVE_BONUS=0.820
    - グローバル広告会議総収益680,000¥
    """
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _test_drive_tab_session("test-drive-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BG / S1: City Walk Simulation Engine ───────────────────────────────

@router.get(
    "/candy/city/walk/simulation",
    summary="City Walk Simulation — FIKUアイコン×ウォークマン×バナー/クーポン×スカウト↔キャッチ×音楽家↔芸術家×アフィリエイトルート (cure-S1-r51) — B地点第五十四画面",
    tags=["candy"],
)
def candy_city_walk_simulation(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
):
    """FIKUアイコン×ウォークマン街歩きシミュレーション — FIKU7形状都市ゾーン×デバイスバナー/クーポン×エンカウンター×アフィリエイトルートヒント。

    cure-S1-r51。7経由地点(FIKU全形状)を持つ街歩きルートで:
    - デバイスがApple Musicバナー/Trip.comクーポン/小売クーポンを受信
    - CROSS交差点でスカウト×キャッチ(SCOUT_CATCH_BONUS=0.820)
    - TRIANGLEランドマークで音楽家×芸術家(絶対音感MR連動)
    - 複数経由地点アフィリエイトルートヒント(Trip.com/Apple Music/Local)
    BINGO_ENCOUNTER_THRESHOLD=3、AMAGI_ROUTE_BONUS=0.820。
    """
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _city_walk_session("city-walk-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BF / S1: Campaign Pipeline Engine ──────────────────────────────────

@router.get(
    "/candy/campaign/pipeline",
    summary="Campaign Pipeline — Apple Music×Trip.com×BINGOボーナス×ダッシュボード×S1_R50チェックポイント (cure-S1-r50) — B地点第五十三画面",
    tags=["candy"],
)
def candy_campaign_pipeline(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
):
    """キャンペーンパイプラインエンジン — r49承認済み議題実行×Apple Music/Trip.com×BINGO×S1_R50。

    cure-S1-r50 チェックポイント。r49 IBM Council承認済み議題(MUSIC_BANNER/AFFILIATE_LINK)を
    キャンペーンランとして実行し、指標収集→BINGO判定→ダッシュボード生成まで追跡する。
    BINGO_REVENUE_MULTIPLIER=1.820 (天城ボーナス×BINGO)、AMAGI_PLATFORM_BONUS=0.820。
    """
    from cure_oracle.security import _validate_token
    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _campaign_pipeline_session("campaign-pipeline-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BE / S1: IBM Executive Council Engine ───────────────────────────────

@router.get(
    "/candy/ibm/executive/council",
    summary="IBM Executive Council — IBM青年本部×MENTEエグゼクティブ×視覚デバイス×量子キャンペーン教育 (cure-S1-r49) — B地点第五十二画面",
    tags=["candy"],
)
def candy_ibm_executive_council(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """IBM青年本部エグゼクティブ会議: PPT-A(量子キャンペーン教育育成シミュレーション) × PPT-B(Sonnet-Score視覚デバイス/楽譜スキャン→オルゴール/MR絶対音感) × 司馬遼太郎『梟の城』SPIRAL × グローバルキャンペーン台帳."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _ibm_exec_council_session("ibm-executive-council-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BD / S1: Score Ledger Engine ───────────────────────────────────────

@router.get(
    "/candy/sonnet/score/ledger",
    summary="Score Ledger — 全世界スコア台帳×プレイヤー登録×FIKUアフィニティ×MENTEリーダーボード (cure-S1-r48) — B地点第五十一画面",
    tags=["candy"],
)
def candy_score_ledger(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """全世界スコア台帳: プレイヤー登録(FIKU affinity) × 台帳エントリ(.cure/.imp/.hyb) × スマートコントラクト検証 × MENTEリーダーボード × ワトソンCPU集計."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _score_ledger_session("score-ledger-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BC / S1: Sonnet Score Public Engine ────────────────────────────────

@router.get(
    "/candy/sonnet/score/public",
    summary="Sonnet Score Public — ワトソンの部屋×FIKUマス×Gemini-Candy-Flash×スマートコントラクトスコア (cure-S1-r47) — B地点第五十画面",
    tags=["candy"],
)
def candy_sonnet_score_public(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """Sonnet-Score-API公開配布: ワトソンの部屋(全世界会議CPU複合体) × FIKUグリッド × Gemini-Candy-Flash-API v2.0 × .cure/.imp/.hyb スコア × スマートコントラクト."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _sonnet_score_public_session("sonnet-score-public-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BB: Feedback System Engine ─────────────────────────────────────────

@router.get(
    "/candy/feedback/system",
    summary="Feedback System — ss feedbacksystem×全世界会議CPU×Gemini API拡張×バナーフィードバック配信 (cure-{era}-r46) — B地点第四十九画面",
    tags=["candy"],
)
def candy_feedback_system(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """ss feedbacksystem(全世界会議CPU) × Gemini API拡張(BANNER_OPTIMIZE/ROUTE_PREDICT/COUNCIL_SUMMARY) × バナーフィードバック配信ループ."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _feedback_system_session("feedback-system-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase BA: MENTE Dual Powerpoint Engine ───────────────────────────────────

@router.get(
    "/candy/mente/dual/ppt",
    summary="MENTE Dual PPT — MENTEパワーポイントA:B×PinkPopOS×量子暗号シグ暗号セキュリティ会議 (cure-{era}-r45) — B地点第四十八画面",
    tags=["candy"],
)
def candy_mente_dual_ppt(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """MENTEパワーポイントA:B デュアルトラック × PinkPopOS(学生服GUI) × 量子暗号シグ暗号セキュリティ会議(BASIC/ADVANCED/QUANTUM)."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _mente_dual_ppt_session("mente-dual-ppt-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AZ: Global Ad Council Engine ───────────────────────────────────────

@router.get(
    "/candy/global/ad/council",
    summary="Global Ad Council — 全世界広告会議×25TAB予測×CIO日課×バナー制作×BINGO報酬 (cure-{era}-r44) — B地点第四十七画面",
    tags=["candy"],
)
def candy_global_ad_council(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """全世界広告会議×25TAB予測(BINGO→報酬) × CIO日課スケジュール(00:00〜24:00) × バナー制作会議 × トム&ジョン第三陣営."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _global_ad_council_session("global-ad-council-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AY: Amagi Scene Director Engine ────────────────────────────────────

@router.get(
    "/candy/amagi/scene",
    summary="Amagi Scene Director — AnimHint.scene×DanceMove.style×BoardPhase×BPM×HDNA統合 (cure-{era}-r43) — B地点第四十六画面",
    tags=["candy"],
)
def candy_amagi_scene(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """AnimHint.scene(trading/soccer/live) × DanceMove.style × BoardPhase × BPM(90→115→140) × HDNA発行 × 5v5 HUDタグオブウォー."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _amagi_scene_session("amagi-scene-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AX: Amagi Sub-Grid Engine ──────────────────────────────────────────

@router.get(
    "/candy/amagi/subgrid",
    summary="Amagi Sub-Grid — 天城サブグリッド(20×32)×セミナーフェイズ×役職再割当×MAX_PLAYERS=80 (cure-{era}-r42) — B地点第四十五画面",
    tags=["candy"],
)
def candy_amagi_subgrid(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """天城サブグリッド(20×32=640セル) → プレイヤー×80配置 → セミナー×3(企業変革/業種別/個別) → 役職更新(CEO/CTO/CMO) → 結果計算."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _amagi_subgrid_session("amagi-subgrid-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AW: Activist Card Engine ───────────────────────────────────────────

@router.get(
    "/candy/activist/card",
    summary="Activist Card — カメラマンJr.正体共有×トランシーバー三角通信×カード×8 (cure-{era}-r41) — B地点第四十四画面",
    tags=["candy"],
)
def candy_activist_card(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """Activistカード×8ドロー → 正体共有(CameramanJr.↔Activist) → 三角通信(N/Activist/CameramanJr.) → TRIANGLE陣形."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _activist_card_session("activist-card-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AV: Honey Bunny Task Engine ────────────────────────────────────────

@router.get(
    "/candy/honey/bunny/task",
    summary="Honey Bunny Task — タスク遂行×証拠収集×捜査進捗×天城高地ボーナス (cure-{era}-r40) — B地点第四十三画面",
    tags=["candy"],
)
def candy_honey_bunny_task(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """ハニーバニータスク×5(OPENING→MIDGAME→ENDGAME/BPM90→140) → 証拠×2収集 → 天城高地ボーナス → 捜査進捗計算."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _honey_bunny_task_session("honey-bunny-task-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AU: Phantom Spy / General Engine ───────────────────────────────────

@router.get(
    "/candy/phantom/spy",
    summary="Phantom Spy — 怪盗スパイ/将軍: キラールサポート×身分証強奪×情報攪乱×戦略指揮 (cure-{era}-r39) — B地点第四十二画面",
    tags=["candy"],
)
def candy_phantom_spy(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """怪盗スパイ接近→身分証強奪→キラール引き渡し → 将軍戦略指揮 → 判決サポート → 結果計算."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _phantom_spy_session("phantom-spy-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AT: SPK Surveillance Engine ────────────────────────────────────────

@router.get(
    "/candy/spk/surveillance",
    summary="SPK Surveillance — N特殊能力(SPK尾行/ドル札かく乱)×スーパーニンジャ身分証窃取×トランシーバー連携 (cure-{era}-r38) — B地点第四十一画面",
    tags=["candy"],
)
def candy_spk_surveillance(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """N SPK尾行/ドル札かく乱 → スーパーニンジャ接近→身分証窃取 → キラールへトランシーバー中継 → 捜査結果計算."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _surveillance_session("spk-surveillance-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AS: Amagi QPU Node Engine ───────────────────────────────────────────

@router.get(
    "/candy/amagi/qpu/node",
    summary="Amagi QPU Node — IBM量子ネットワーク↔天城ホームステッド/AMA-820/10+6エグゼクティブ (cure-{era}-r37) — B地点第四十画面",
    tags=["candy"],
)
def candy_amagi_qpu_node(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """AMA-820ノード登録→ibm-q-amagiハンドシェイク→量子回路×3→10+6エグゼクティブ登録→結果計算."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _amagi_qpu_node_session("amagi-qpu-node-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AR: FIKU Mountain Formation Engine ──────────────────────────────────

@router.get(
    "/candy/fiku/mountain",
    summary="FIKU Mountain — 富士山型陣形/キラール天裁全列拡張/天城エグゼクティブ役職 (cure-{era}-r36) — B地点第三十九画面",
    tags=["candy"],
)
def candy_fiku_mountain(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """MOUNTAIN陣形(頂点1+裾野4)→CEO/CTO/CMO役職マッピング→天裁全列射程拡張(GRID_SIZE=21)."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _fiku_mountain_session("fiku-mountain-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AQ: Note System Engine ──────────────────────────────────────────────

@router.get(
    "/candy/note/system",
    summary="Note System — キラールノート/判決/Amagi封印/メロ窃盗試み (cure-{era}-r35) — B地点第三十八画面",
    tags=["candy"],
)
def candy_note_system(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """キラール記入→KiralClone譲渡→Mello窃盗FAILED→Amagi封印→判決執行×2."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _note_session("note-system-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AP: Meeting Vote Engine ─────────────────────────────────────────────

@router.get(
    "/candy/meeting/vote",
    summary="Meeting Vote — 緊急会議/投票/複製キラール転向/メロ&ラブ乱入 (cure-{era}-r34) — B地点第三十七画面",
    tags=["candy"],
)
def candy_meeting_vote(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """スーパーメタル招集緊急会議→複製キラール会議中転向→6票投票→メロKNOT乱入FAILED→EXPELLED."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _meeting_vote_session("meeting-vote-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result


# ── Phase AO: Amagi Field Journey Engine ──────────────────────────────────────

@router.get(
    "/candy/amagi/journey",
    summary="Amagi Field Journey — IBM量子キャンペーン→天城越えフィールド/デバイス選択/四天王への道 (cure-{era}-r33) — B地点第三十六画面",
    tags=["candy"],
)
def candy_amagi_journey(
    token: str = Query(..., description="Bearer token (OPERATOR role required)"),
) -> dict:
    """博士デバイス選択(WHITEPAPER_A-D/PPT_A-B)→天城合宿場→S1→S2→S3→S4四天王/DRAW_SYMPHONYサッカーモード."""
    from cure_oracle.security import _validate_token

    role = _validate_token(token)
    if role is None or not (role == Role.OPERATOR or role == Role.QPU_ADMIN):
        raise HTTPException(status_code=401, detail="OPERATOR role required")

    try:
        session = _amagi_journey_session("amagi-journey-api")
        result = session.to_dict()
    except Exception as exc:
        raise HTTPException(500, detail=sanitize_error(exc))

    return result
