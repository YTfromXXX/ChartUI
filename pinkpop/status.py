"""FastAPI router: /api/v1/pinkpop/*

GET /api/v1/pinkpop/health
    Liveness probe for systemd / the panel widget.  No auth, no I/O.

GET /api/v1/pinkpop/status
    System indicators for the PinkPop OS panel widget and tray applet:
    MENTE progress toward its target, AMAGI bonus, today's IBM Quantum
    session usage against the daily limit, and the campaign summary.

Both endpoints are read-only and need only the VIEWER role, so desktop
widgets can poll them without holding a token.  The service binds to
loopback by default (see pinkpop.service).
"""

from __future__ import annotations

import datetime
import os
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from cure_oracle.amagi_bpm_scene import AMAGI_BONUS
from cure_oracle.ibm_qpu_connection_log import (
    DAILY_LIMIT_TOTAL_SECONDS,
    get_campaign_status,
    get_connection_history,
)
from cure_oracle.mente import MENTE_CONST
from cure_oracle.mente_amagi_dual_loop_engine import MENTE_TARGET_SCORE
from cure_oracle.security import Role, require_role
from pinkpop import OS_NAME, VERSION

router = APIRouter(prefix="/api/v1/pinkpop", tags=["pinkpop"])

JST = ZoneInfo("Asia/Tokyo")
HISTORY_DAYS = 7


def data_root() -> Path:
    """Directory that holds docs/qpu_campaign/ (the service's state dir)."""
    return Path(os.getenv("PINKPOP_DATA_ROOT", "."))


# ── response models ───────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    os_name: str
    version: str


class MenteIndicator(BaseModel):
    cumulative: float   # sum of mente_score_delta over all logged sessions
    target: float       # MENTE target score (φ×√2 → 1.5 operating target)
    progress: float     # cumulative / target, clipped to [0, 1]
    mente_const: float  # φ × √2


class IbmIndicator(BaseModel):
    available: bool                 # False when no session has been logged yet
    today_seconds: int              # QPU connection time used today (JST)
    daily_limit_seconds: int
    last_session_date: Optional[str] = None
    last_backend: Optional[str] = None
    last_success: Optional[bool] = None
    sessions_last_7: int = 0


class CampaignIndicator(BaseModel):
    remaining_days: int
    tasks_completed: int
    tasks_total: int
    next_executive: str
    campaign_complete: bool


class PinkPopStatus(BaseModel):
    os_name: str
    version: str
    generated_at: str   # ISO-8601, JST
    amagi_bonus: float
    mente: MenteIndicator
    ibm: IbmIndicator
    campaign: CampaignIndicator


# ── builders ──────────────────────────────────────────────────────────────────

def _mente_indicator(cumulative: float) -> MenteIndicator:
    progress = cumulative / MENTE_TARGET_SCORE if MENTE_TARGET_SCORE else 0.0
    return MenteIndicator(
        cumulative=round(cumulative, 4),
        target=MENTE_TARGET_SCORE,
        progress=round(min(max(progress, 0.0), 1.0), 4),
        mente_const=round(MENTE_CONST, 6),
    )


def _ibm_indicator(history: list[dict], today: str) -> IbmIndicator:
    if not history:
        return IbmIndicator(
            available=False,
            today_seconds=0,
            daily_limit_seconds=DAILY_LIMIT_TOTAL_SECONDS,
        )
    last = history[-1]
    today_seconds = sum(
        int(e.get("total_seconds", 0)) for e in history if e.get("date") == today
    )
    return IbmIndicator(
        available=True,
        today_seconds=today_seconds,
        daily_limit_seconds=DAILY_LIMIT_TOTAL_SECONDS,
        last_session_date=last.get("date"),
        last_backend=last.get("qpu_backend"),
        last_success=last.get("success_metric_met"),
        sessions_last_7=len(history),
    )


def build_status(root: Path, now: Optional[datetime.datetime] = None) -> PinkPopStatus:
    """Assemble the indicator payload from the campaign files under *root*."""
    now = now or datetime.datetime.now(JST)
    campaign = get_campaign_status(str(root))
    history = get_connection_history(str(root), last_n=HISTORY_DAYS)
    return PinkPopStatus(
        os_name=OS_NAME,
        version=VERSION,
        generated_at=now.isoformat(timespec="seconds"),
        amagi_bonus=AMAGI_BONUS,
        mente=_mente_indicator(campaign.cumulative_mente_delta),
        ibm=_ibm_indicator(history, now.date().isoformat()),
        campaign=CampaignIndicator(
            remaining_days=campaign.remaining_days,
            tasks_completed=campaign.tasks_completed,
            tasks_total=campaign.tasks_total,
            next_executive=campaign.next_executive,
            campaign_complete=campaign.campaign_complete,
        ),
    )


# ── endpoints ─────────────────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse)
def pinkpop_health() -> HealthResponse:
    return HealthResponse(status="ok", os_name=OS_NAME, version=VERSION)


@router.get("/status", response_model=PinkPopStatus)
def pinkpop_status(
    _role: Role = Depends(require_role(Role.VIEWER)),
) -> PinkPopStatus:
    return build_status(data_root())
