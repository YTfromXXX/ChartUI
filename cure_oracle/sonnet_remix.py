"""cure_oracle/sonnet_remix.py — Sonnet-Score remix layer.

Bridges Cure-BMI brain-sensing state with Sonnet-Score to produce a
background-music remix extension for the Aviator ascent game.

BMI mapping
-----------
  focus  → melody clarity  (high=simpler line, low=ornamental)
  calm   → tempo_modifier  (1.0=calm, 1.3=excited)
  energy → layer_intensity (0.0–1.0)

Instrument sets (era × remix_style)
------------------------------------
  baroque      orchestral: harpsichord,violin,cello
               electronic: synth_arp,bass_pulse
               ambient:    pad,reverb_harp
  classical    orchestral: harp,strings,flute
               electronic: lead_synth,arpegg
               ambient:    slow_pad,bell
  beethoven    orchestral: piano,orchestra
               electronic: epic_synth,drums
               ambient:    tension_drone
  romantic     orchestral: grand_piano,orchestra
               electronic: cinematic_synth
               ambient:    warm_pad,cello
  inner_world  orchestral: koto,harp,choir
               electronic: glitch,sub_bass
               ambient:    infinite_drone
"""

from __future__ import annotations

import datetime
import uuid
from dataclasses import dataclass, field
from typing import Optional

from cure_oracle.sonnet_score import SonnetScoreResult

# ── instrument sets ───────────────────────────────────────────────────────────

_INSTRUMENT_MAP: dict[str, dict[str, list[str]]] = {
    "baroque": {
        "orchestral": ["harpsichord", "violin", "cello"],
        "electronic": ["synth_arp", "bass_pulse"],
        "ambient":    ["pad", "reverb_harp"],
    },
    "classical": {
        "orchestral": ["harp", "strings", "flute"],
        "electronic": ["lead_synth", "arpegg"],
        "ambient":    ["slow_pad", "bell"],
    },
    "beethoven": {
        "orchestral": ["piano", "orchestra"],
        "electronic": ["epic_synth", "drums"],
        "ambient":    ["tension_drone"],
    },
    "romantic": {
        "orchestral": ["grand_piano", "orchestra"],
        "electronic": ["cinematic_synth"],
        "ambient":    ["warm_pad", "cello"],
    },
    "inner_world": {
        "orchestral": ["koto", "harp", "choir"],
        "electronic": ["glitch", "sub_bass"],
        "ambient":    ["infinite_drone"],
    },
}

VALID_STYLES = {"orchestral", "electronic", "ambient"}

# Loop signatures by era (time signature for the game loop)
_LOOP_SIG: dict[str, str] = {
    "baroque":     "4/4",
    "classical":   "4/4",
    "beethoven":   "3/4",
    "romantic":    "4/4",
    "inner_world": "5/4",
}

# ── data classes ──────────────────────────────────────────────────────────────

@dataclass
class BmiState:
    """Normalised brain-state snapshot from Cure-BMI."""
    focus:  float = 0.5   # 0.0–1.0
    calm:   float = 0.5   # 0.0–1.0
    energy: float = 0.5   # 0.0–1.0

    def __post_init__(self) -> None:
        for attr in ("focus", "calm", "energy"):
            val = getattr(self, attr)
            if not (0.0 <= val <= 1.0):
                raise ValueError(f"BmiState.{attr} must be in [0,1]; got {val}")

    @classmethod
    def default(cls) -> "BmiState":
        return cls(focus=0.5, calm=0.5, energy=0.5)


@dataclass
class RemixLayer:
    """Output of one BMI × Sonnet remix computation."""
    remix_id:        str   = field(default_factory=lambda: str(uuid.uuid4()))
    born_at:         str   = field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
    )
    tempo_modifier:  float = 1.0        # BPM × this factor
    layer_intensity: float = 0.5        # 0.0–1.0
    instrument_set:  list[str] = field(default_factory=list)
    loop_signature:  str   = "4/4"
    bmi_influence:   str   = ""
    export_hint:     str   = "MIDI-compatible event stream at 480 PPQN"
    # Aviator-specific acceleration fields
    accel_zone:      str   = "normal"   # "normal"|"boost"|"hyper"
    accel_rate:      float = 1.0        # ascent multiplier for the Aviator game
    candy_burst:     bool  = False      # true when MENTE achieved
    spiral_drive:    float = 0.0        # 0.0–1.0, spiral energy level


# ── helpers ───────────────────────────────────────────────────────────────────

def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, val))


def _tempo_modifier(calm: float) -> float:
    """calm=1.0 → ×1.0, calm=0.0 → ×1.3 (excited)."""
    return round(1.0 + (1.0 - calm) * 0.3, 3)


def _bmi_influence_text(bmi: BmiState) -> str:
    parts = []
    if bmi.focus >= 0.7:
        parts.append("focus↑ → melody clarity")
    elif bmi.focus <= 0.3:
        parts.append("focus↓ → ornamental phrases")
    if bmi.calm >= 0.7:
        parts.append("calm↑ → relaxed tempo")
    elif bmi.calm <= 0.3:
        parts.append("calm↓ → rhythmic drive")
    if bmi.energy >= 0.7:
        parts.append("energy↑ → full orchestration")
    elif bmi.energy <= 0.3:
        parts.append("energy↓ → sparse texture")
    return "; ".join(parts) if parts else "balanced BMI state"


def _accel_zone(ascent: float, mente_achieved: bool) -> tuple[str, float]:
    """Return (zone_name, accel_rate) for the Aviator game."""
    if mente_achieved:
        return "hyper", 3.14
    if ascent >= 75:
        return "boost", 2.0
    if ascent >= 40:
        return "normal", 1.5
    return "normal", 1.0


def _spiral_drive(tilt_rate: float, bmi: BmiState) -> float:
    """Spiral energy level for the acceleration device."""
    return round(_clamp((tilt_rate / 100) * 0.6 + bmi.energy * 0.4), 4)


# ── main API ──────────────────────────────────────────────────────────────────

def compute_remix(
    score: SonnetScoreResult,
    bmi: Optional[BmiState] = None,
    remix_style: str = "orchestral",
) -> RemixLayer:
    """Compute a remix layer from a Sonnet-Score result + BMI state.

    Parameters
    ----------
    score:
        Output of SonnetScore.compute() or compute_offline().
    bmi:
        Brain-state snapshot.  None → BmiState.default().
    remix_style:
        "orchestral" | "electronic" | "ambient".
    """
    if remix_style not in VALID_STYLES:
        raise ValueError(f"remix_style must be one of {sorted(VALID_STYLES)!r}; got {remix_style!r}")
    if bmi is None:
        bmi = BmiState.default()

    era = score.era
    instruments = _INSTRUMENT_MAP.get(era, _INSTRUMENT_MAP["classical"]).get(
        remix_style, []
    )

    tempo_mod = _tempo_modifier(bmi.calm)
    layer_int = round(_clamp(bmi.energy), 4)
    loop_sig  = _LOOP_SIG.get(era, "4/4")
    bmi_txt   = _bmi_influence_text(bmi)
    zone, rate = _accel_zone(score.ascent_rate, score.mente_achieved)
    s_drive = _spiral_drive(score.tilt_rate, bmi)
    candy_burst = score.mente_achieved

    return RemixLayer(
        tempo_modifier=tempo_mod,
        layer_intensity=layer_int,
        instrument_set=instruments,
        loop_signature=loop_sig,
        bmi_influence=bmi_txt,
        export_hint="MIDI-compatible event stream at 480 PPQN",
        accel_zone=zone,
        accel_rate=rate,
        candy_burst=candy_burst,
        spiral_drive=s_drive,
    )
