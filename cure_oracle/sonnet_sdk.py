"""cure_oracle/sonnet_sdk.py — Sonnet-Score client SDK.

Wraps the HTTP endpoints and provides MIDI event mapping for the
background-music remix extension (Cure-BMI × Aviator game integration).

MIDI channel assignment (箏三音域 → MIDI)
  ch 0  大甲音 (S4)  — highest octave (harp harmonics)
  ch 1  甲音  (S1)  — middle octave  (koto melody)
  ch 2  呂音  (S3)  — lower octave   (string bass)
  ch 3  呂音-bass (S2) — sub-bass     (cello/contrabass)

Motif → note pattern (at root note of key)
  block_chord    → [0, 4, 7]           (triad, duration=1 beat)
  arpeggio       → [0, 4, 7, 12]       (rising arpeggio, 0.25 each)
  tremolo        → [0, 0, 0, 0]        (repeated note, 0.125 each)
  scale_run      → [0,2,4,5,7,9,11,12] (diatonic scale, 0.125 each)
  staccato_burst → [0,7,12,7,0]        (staccato jumps, 0.1 each)

Key → MIDI root note (C4 = 60)
  C=60, C#=61, D=62, G=67, E=64

PPQN = 480 (standard SMF resolution)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

# ── constants ─────────────────────────────────────────────────────────────────

PPQN = 480  # pulses per quarter note

_REGISTER_CHANNEL = {
    "大甲音":    0,
    "甲音":      1,
    "呂音":      2,
    "呂音-bass": 3,
}

_KEY_ROOT = {
    "C":  60, "C#": 61, "D": 62, "E": 64,
    "G":  67, "F":  65, "A": 69, "B": 71,
}

_MOTIF_PATTERN: dict[str, list[tuple[int, float]]] = {
    # (interval_semitones, duration_beats)
    "block_chord":    [(0,1.0),(4,1.0),(7,1.0)],
    "arpeggio":       [(0,0.25),(4,0.25),(7,0.25),(12,0.25)],
    "tremolo":        [(0,0.125)]*8,
    "scale_run":      [(i,0.125) for i in [0,2,4,5,7,9,11,12]],
    "staccato_burst": [(0,0.1),(7,0.1),(12,0.1),(7,0.1),(0,0.1)],
}

_EMBELLISHMENT_VELOCITY_MOD = {
    "chord_split":  +20,
    "grace_notes":  -10,
    "key_change":   +10,
}

# ── data classes ──────────────────────────────────────────────────────────────

@dataclass
class MidiEvent:
    """One MIDI note-on event."""
    tick:           int     # absolute tick position (PPQN-based)
    channel:        int     # MIDI channel 0–3
    note:           int     # MIDI note number 0–127
    velocity:       int     # 0–127
    duration_ticks: int     # note length in ticks


# ── MIDI conversion ───────────────────────────────────────────────────────────

def to_midi_events(
    score: Any,       # SonnetScoreResult (typed loosely to avoid circular import)
    bpm:   Optional[int] = None,
) -> list[MidiEvent]:
    """Convert a SonnetScoreResult into a flat list of MidiEvent objects.

    Parameters
    ----------
    score:
        A SonnetScoreResult (or any object with .events, .key, .bpm).
    bpm:
        Override BPM.  Defaults to score.bpm.

    Returns
    -------
    list[MidiEvent]
        Events sorted by tick, ready for SMF serialization.
    """
    effective_bpm = bpm or getattr(score, "bpm", 120)
    ticks_per_beat = PPQN

    root = _KEY_ROOT.get(getattr(score, "key", "D"), 62)
    events: list[MidiEvent] = []

    for ev in getattr(score, "events", []):
        channel = _REGISTER_CHANNEL.get(ev.register, 1)
        motif_name = ev.motif if hasattr(ev, "motif") else "scale_run"
        pattern = _MOTIF_PATTERN.get(motif_name, _MOTIF_PATTERN["scale_run"])

        base_tick = int((ev.beat - 1.0) * ticks_per_beat)
        base_vel  = max(1, min(127, int(ev.intensity * 100) + 27))
        emb_mod   = _EMBELLISHMENT_VELOCITY_MOD.get(
            getattr(ev, "embellishment", None) or "", 0
        )
        velocity = max(1, min(127, base_vel + emb_mod))

        note_tick = base_tick
        for semitone, dur_beats in pattern:
            note = min(127, max(0, root + semitone))
            dur_ticks = max(1, int(dur_beats * ticks_per_beat))
            events.append(MidiEvent(
                tick=note_tick,
                channel=channel,
                note=note,
                velocity=velocity,
                duration_ticks=dur_ticks,
            ))
            note_tick += dur_ticks

    events.sort(key=lambda e: (e.tick, e.channel))
    return events


# ── SonnetScoreClient ─────────────────────────────────────────────────────────

class SonnetScoreClient:
    """HTTP client for the Sonnet-Score-API.

    Parameters
    ----------
    base_url:
        Root URL of the Cure-API server, e.g. "http://localhost:8000".
    token:
        OPERATOR-role Bearer token for CURE_API_TOKENS.
    timeout:
        Request timeout in seconds.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        token: str = "",
        timeout: float = 30.0,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._token = token
        self._timeout = timeout

    def _headers(self) -> dict:
        h: dict[str, str] = {"Content-Type": "application/json"}
        if self._token:
            h["Authorization"] = f"Bearer {self._token}"
        return h

    def _post(self, path: str, body: dict) -> dict:
        import httpx
        resp = httpx.post(
            f"{self._base}{path}",
            json=body,
            headers=self._headers(),
            timeout=self._timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def compute(
        self,
        shapes: list[str],
        shots:     Optional[int] = None,
        mode:      str = "local",
        round_num: int = 1,
        bars:      int = 4,
    ) -> dict:
        """POST /api/v1/qpu/candy/sonnet — offline Sonnet-Score."""
        body: dict = {
            "shapes": shapes, "mode": mode,
            "round_num": round_num, "bars": bars,
        }
        if shots is not None:
            body["shots"] = shots
        return self._post("/api/v1/qpu/candy/sonnet", body)

    def remix(
        self,
        shapes: list[str],
        bmi_state: Optional[dict] = None,
        remix_style: str = "orchestral",
        shots:     Optional[int] = None,
        mode:      str = "local",
        round_num: int = 1,
        bars:      int = 4,
    ) -> dict:
        """POST /api/v1/qpu/candy/sonnet/remix — BMI-enhanced remix."""
        body: dict = {
            "shapes": shapes, "mode": mode,
            "round_num": round_num, "bars": bars,
            "remix_style": remix_style,
        }
        if shots is not None:
            body["shots"] = shots
        if bmi_state is not None:
            body["bmi_state"] = bmi_state
        return self._post("/api/v1/qpu/candy/sonnet/remix", body)

    def stream(
        self,
        shapes: list[str],
        callback,                    # callable(event_dict) → None
        rounds: int = 10,
        mode:   str = "local",
    ) -> None:
        """GET /api/v1/qpu/candy/sonnet/stream — SSE real-time stream.

        Parameters
        ----------
        shapes:
            Candy group shapes.
        callback:
            Called with each parsed SSE event dict as it arrives.
        rounds:
            Maximum rounds to consume before stopping.
        mode:
            Execution mode.
        """
        import httpx, json as _json

        params = {
            "shapes": ",".join(shapes),
            "mode":   mode,
            "rounds": rounds,
            "token":  self._token,
        }
        with httpx.stream(
            "GET",
            f"{self._base}/api/v1/qpu/candy/sonnet/stream",
            params=params,
            headers={"Accept": "text/event-stream"},
            timeout=self._timeout,
        ) as resp:
            resp.raise_for_status()
            buf = ""
            for line in resp.iter_lines():
                if line.startswith("data:"):
                    buf = line[5:].strip()
                elif line == "" and buf:
                    try:
                        callback(_json.loads(buf))
                    except Exception:
                        pass
                    buf = ""
