"""cure_oracle/punch_card_os_engine.py — PunchCard OS Engine (HDNA format).

cure-S1-r56 — Phase BL
  Music punch-card (.hdna) encoding → minimal OS opcodes.
  12-note chromatic scale → 12 PunchCardOpcode values.
  Octave (0–6) → memory page (7 pages, 820 bytes total = AMAGI altitude).
  Duration (ms) → operand value.

  SanctuaryCircuit: one FIKU-shaped circuit per station (12 total).
  VirtualFileSystem: .hdna cards saved as VirtualFile objects.
  OSBuild: succeeds when all sanctuary circuits fit in 820-byte limit
           AND r55 qpu_circuit_prep_ready condition is met.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 56
SPEC_REV: str = "cure-S1-r56"
S1_MILESTONE: str = "S1"

HDNA_BPM_AMAGI: int = 820                   # BPM derived from AMAGI altitude 820m
HDNA_MEMORY_LIMIT_BYTES: int = 820          # total OS memory budget (bytes)
HDNA_NOTES_PER_CARD: int = 12              # chromatic scale = 12 notes/opcodes
HDNA_OCTAVES: int = 7                      # memory pages (octave 0–6)
HDNA_MAX_CARDS: int = 50                   # mirrors TOTAL_DUAL_LOOP_TABS from r55
HDNA_BYTES_PER_INSTRUCTION: int = 3        # note_code(1) + octave(1) + duration_nibble(1)
HDNA_BYTES_PER_PAGE: int = HDNA_MEMORY_LIMIT_BYTES // HDNA_OCTAVES   # 117 bytes/page

SANCTUARY_COUNT: int = 12                  # stations (ステーション数)
FIKU_CIRCUIT_SHAPES: int = 7               # LINE/CIRCLE/CROSS/TRIANGLE/SPIRAL/KNOT/MOUNTAIN
QPU_CIRCUIT_GATE_REV: int = 55             # r55 must have activated qpu_circuit_prep_ready

# circuit topology: nodes and edges per FIKU shape
_FIKU_TOPOLOGY: dict[str, tuple[int, int]] = {
    "LINE":     (2, 1),
    "CIRCLE":   (4, 4),
    "CROSS":    (5, 4),
    "TRIANGLE": (3, 3),
    "SPIRAL":   (6, 5),
    "KNOT":     (8, 10),
    "MOUNTAIN": (5, 6),
}

# bytes each circuit topology consumes in OS memory
_FIKU_BYTES: dict[str, int] = {
    shape: (nodes + edges) * HDNA_BYTES_PER_INSTRUCTION
    for shape, (nodes, edges) in _FIKU_TOPOLOGY.items()
}

# sanctuary definitions: (name, region, fiku_shape, is_amagi)
_SANCTUARY_DEFS: tuple[tuple[str, str, str, bool], ...] = (
    ("函館",   "HOKKAIDO",    "LINE",     False),
    ("仙台",   "TOHOKU",      "CIRCLE",   False),
    ("東京",   "KANTO_HUB",   "CROSS",    False),
    ("名古屋", "TOKAI",       "TRIANGLE", False),
    ("京都",   "KINKI",       "SPIRAL",   False),
    ("大阪",   "KINKI_HUB",   "CROSS",    False),
    ("広島",   "CHUGOKU",     "LINE",     False),
    ("博多",   "KYUSHU",      "TRIANGLE", False),
    ("鹿児島", "KYUSHU_SOUTH","CIRCLE",   False),
    ("渋谷",   "KANTO",       "SPIRAL",   False),
    ("金沢",   "HOKURIKU",    "KNOT",     False),
    ("天城",   "AMAGI",       "MOUNTAIN", True),
)

# total circuit bytes across all 12 sanctuaries
TOTAL_CIRCUIT_BYTES: int = sum(
    _FIKU_BYTES[fiku] for _, _, fiku, _ in _SANCTUARY_DEFS
)
# bytes remaining after loading all circuits
OS_FREE_BYTES_AFTER_LOAD: int = HDNA_MEMORY_LIMIT_BYTES - TOTAL_CIRCUIT_BYTES

OS_BUILD_EVENT: str = "PUNCH_CARD_OS_BUILD_r56"
VFS_SAVE_EVENT: str = "VFS_HDNA_SAVE_r56"

# chromatic note names (C=0 … B=11)
NOTE_NAMES: tuple[str, ...] = (
    "C", "C#", "D", "D#", "E", "F",
    "F#", "G", "G#", "A", "A#", "B",
)


# ── enums ─────────────────────────────────────────────────────────────────────

class PunchCardOpcode(str, Enum):
    """12-note chromatic → 12 OS opcodes."""
    LOAD    = "LOAD"      # C  — load page into register
    STORE   = "STORE"     # C# — write register to page
    EXEC    = "EXEC"      # D  — execute instruction at address
    BRANCH  = "BRANCH"    # D# — conditional branch
    HALT    = "HALT"      # E  — stop execution
    SYNC    = "SYNC"      # F  — sync dual loop (AMAGI↔MENTE)
    ROUTE   = "ROUTE"     # F# — activate galaxy route
    FIKU    = "FIKU"      # G  — apply FIKU circuit shape
    QPU     = "QPU"       # G# — invoke QPU circuit gate
    INT     = "INT"       # A  — hardware interrupt
    NOOP    = "NOOP"      # A# — no operation
    PRESYNC = "PRESYNC"   # B  — pre-synchronization handshake


_NOTE_TO_OPCODE: dict[str, PunchCardOpcode] = {
    note: list(PunchCardOpcode)[i] for i, note in enumerate(NOTE_NAMES)
}


class MemoryPageState(str, Enum):
    FREE      = "FREE"
    ALLOCATED = "ALLOCATED"
    LOCKED    = "LOCKED"
    VIRTUAL   = "VIRTUAL"    # spilled to VFS


class OSBuildState(str, Enum):
    INIT          = "INIT"
    LOADING       = "LOADING"
    RUNNING       = "RUNNING"
    HALTED        = "HALTED"
    VIRTUAL_SAVED = "VIRTUAL_SAVED"


class FikuCircuitType(str, Enum):
    LINE     = "LINE"
    CIRCLE   = "CIRCLE"
    CROSS    = "CROSS"
    TRIANGLE = "TRIANGLE"
    SPIRAL   = "SPIRAL"
    KNOT     = "KNOT"
    MOUNTAIN = "MOUNTAIN"


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class PunchCardInstruction:
    note: str                       # e.g. "C", "F#"
    octave: int                     # 0–6 → memory page
    duration_ms: int                # operand encoded as duration
    opcode: PunchCardOpcode
    operand: int                    # derived: duration_ms // 10 clamped to [0, 127]

    @classmethod
    def from_note(cls, note: str, octave: int, duration_ms: int) -> "PunchCardInstruction":
        opcode = _NOTE_TO_OPCODE.get(note, PunchCardOpcode.NOOP)
        operand = min(127, duration_ms // 10)
        return cls(
            note=note, octave=max(0, min(6, octave)),
            duration_ms=duration_ms, opcode=opcode, operand=operand,
        )

    def byte_size(self) -> int:
        return HDNA_BYTES_PER_INSTRUCTION

    def to_dict(self) -> dict[str, Any]:
        return {
            "note": self.note, "octave": self.octave,
            "duration_ms": self.duration_ms,
            "opcode": self.opcode.value, "operand": self.operand,
            "byte_size": self.byte_size(),
        }


@dataclass
class HdnaCard:
    card_id: str
    bpm: int
    fiku_shape: FikuCircuitType
    memory_page: int                # target page (0–6)
    instructions: list[PunchCardInstruction] = field(default_factory=list)

    def total_bytes(self) -> int:
        return sum(i.byte_size() for i in self.instructions)

    def to_dict(self) -> dict[str, Any]:
        return {
            "card_id": self.card_id, "bpm": self.bpm,
            "fiku_shape": self.fiku_shape.value,
            "memory_page": self.memory_page,
            "instruction_count": len(self.instructions),
            "total_bytes": self.total_bytes(),
            "instructions": [i.to_dict() for i in self.instructions],
        }


@dataclass
class VirtualFile:
    file_id: str
    path: str                       # e.g. "/vfs/sanctuary/amagi.hdna"
    card_ids: list[str]
    size_bytes: int
    checksum: str                   # SHA-1 of path + card_ids joined

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_id": self.file_id, "path": self.path,
            "card_count": len(self.card_ids),
            "size_bytes": self.size_bytes,
            "checksum": self.checksum,
        }


@dataclass
class MemoryPage:
    page_id: int                    # 0–6
    state: MemoryPageState
    allocated_bytes: int
    max_bytes: int = HDNA_BYTES_PER_PAGE

    @property
    def free_bytes(self) -> int:
        return max(0, self.max_bytes - self.allocated_bytes)

    @property
    def utilization(self) -> float:
        return self.allocated_bytes / self.max_bytes if self.max_bytes > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "page_id": self.page_id, "state": self.state.value,
            "allocated_bytes": self.allocated_bytes,
            "max_bytes": self.max_bytes,
            "free_bytes": self.free_bytes,
            "utilization_pct": round(self.utilization * 100, 1),
        }


@dataclass
class SanctuaryCircuit:
    station_id: int
    station_name: str
    region: str
    fiku_type: FikuCircuitType
    circuit_nodes: int
    circuit_edges: int
    circuit_bytes: int
    is_amagi: bool
    loaded: bool = False
    memory_page_assigned: int = -1

    def to_dict(self) -> dict[str, Any]:
        return {
            "station_id": self.station_id,
            "station_name": self.station_name,
            "region": self.region,
            "fiku_type": self.fiku_type.value,
            "circuit_nodes": self.circuit_nodes,
            "circuit_edges": self.circuit_edges,
            "circuit_bytes": self.circuit_bytes,
            "is_amagi": self.is_amagi,
            "loaded": self.loaded,
            "memory_page_assigned": self.memory_page_assigned,
        }


@dataclass
class OSBuildResult:
    spec_rev: str
    rev: int
    s1_milestone: str
    session_id: str
    tick: str
    build_state: str
    total_memory_bytes: int
    used_memory_bytes: int
    free_memory_bytes: int
    memory_utilization_pct: float
    sanctuaries_loaded: int
    sanctuaries_total: int
    hdna_cards_total: int
    vfs_files_total: int
    vfs_total_bytes: int
    os_build_success: bool
    qpu_circuit_gate_passed: bool
    build_event_id: str
    vfs_save_event_id: str
    hdna_bpm: int
    amagi_seed: int


# ── session class ─────────────────────────────────────────────────────────────

class PunchCardOSSession:
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.created_at = datetime.datetime.now(datetime.timezone.utc)
        self.hdna_cards: list[HdnaCard] = []
        self.virtual_files: list[VirtualFile] = []
        self.memory_pages: list[MemoryPage] = [
            MemoryPage(page_id=i, state=MemoryPageState.FREE, allocated_bytes=0)
            for i in range(HDNA_OCTAVES)
        ]
        self.sanctuary_circuits: list[SanctuaryCircuit] = []
        self.build_state: OSBuildState = OSBuildState.INIT
        self.session_log: list[str] = []

    # ── mutation ──────────────────────────────────────────────────────────────

    def add_hdna_card(self, card: HdnaCard) -> None:
        self.hdna_cards.append(card)
        self.session_log.append(
            f"[HDNA] card {card.card_id}: {len(card.instructions)} instr "
            f"({card.total_bytes()}B) → page{card.memory_page}"
        )

    def add_sanctuary_circuit(self, circuit: SanctuaryCircuit) -> None:
        self.sanctuary_circuits.append(circuit)
        self.session_log.append(
            f"[CIRCUIT] {circuit.station_name}/{circuit.fiku_type.value}: "
            f"{circuit.circuit_bytes}B"
        )

    def allocate_memory(self, page_id: int, bytes_needed: int) -> bool:
        if page_id < 0 or page_id >= HDNA_OCTAVES:
            return False
        page = self.memory_pages[page_id]
        if page.free_bytes < bytes_needed:
            page.state = MemoryPageState.VIRTUAL
            return False
        page.allocated_bytes += bytes_needed
        page.state = MemoryPageState.ALLOCATED
        return True

    def save_virtual_file(self, file_id: str, path: str, card_ids: list[str]) -> VirtualFile:
        cards = [c for c in self.hdna_cards if c.card_id in card_ids]
        size = sum(c.total_bytes() for c in cards)
        raw = path + "|".join(sorted(card_ids))
        checksum = hashlib.sha1(raw.encode()).hexdigest()[:12]
        vf = VirtualFile(file_id=file_id, path=path, card_ids=card_ids,
                         size_bytes=size, checksum=checksum)
        self.virtual_files.append(vf)
        self.session_log.append(f"[VFS] saved {path} ({size}B, {len(card_ids)} cards)")
        return vf

    # ── build OS ──────────────────────────────────────────────────────────────

    def build_os(self, qpu_circuit_prep_ready: bool = True) -> OSBuildState:
        """Load all sanctuary circuits into memory pages; update build_state."""
        self.build_state = OSBuildState.LOADING
        for circuit in self.sanctuary_circuits:
            page_id = circuit.station_id % HDNA_OCTAVES
            ok = self.allocate_memory(page_id, circuit.circuit_bytes)
            circuit.loaded = ok
            circuit.memory_page_assigned = page_id if ok else -1

        all_loaded = all(c.loaded for c in self.sanctuary_circuits)
        if all_loaded and qpu_circuit_prep_ready:
            self.build_state = OSBuildState.RUNNING
        elif all_loaded:
            self.build_state = OSBuildState.HALTED
        else:
            self.build_state = OSBuildState.VIRTUAL_SAVED
        self.session_log.append(f"[OS] build_state → {self.build_state.value}")
        return self.build_state

    # ── compute ───────────────────────────────────────────────────────────────

    def compute_result(self) -> OSBuildResult:
        used = sum(p.allocated_bytes for p in self.memory_pages)
        free = HDNA_MEMORY_LIMIT_BYTES - used
        util = used / HDNA_MEMORY_LIMIT_BYTES if HDNA_MEMORY_LIMIT_BYTES > 0 else 0.0
        loaded = sum(1 for c in self.sanctuary_circuits if c.loaded)
        vfs_bytes = sum(f.size_bytes for f in self.virtual_files)
        build_ok = (self.build_state == OSBuildState.RUNNING)
        qpu_gate = build_ok
        return OSBuildResult(
            spec_rev=SPEC_REV,
            rev=CURRENT_REV,
            s1_milestone=S1_MILESTONE,
            session_id=self.session_id,
            tick=self.created_at.isoformat(),
            build_state=self.build_state.value,
            total_memory_bytes=HDNA_MEMORY_LIMIT_BYTES,
            used_memory_bytes=used,
            free_memory_bytes=free,
            memory_utilization_pct=round(util * 100, 1),
            sanctuaries_loaded=loaded,
            sanctuaries_total=len(self.sanctuary_circuits),
            hdna_cards_total=len(self.hdna_cards),
            vfs_files_total=len(self.virtual_files),
            vfs_total_bytes=vfs_bytes,
            os_build_success=build_ok,
            qpu_circuit_gate_passed=qpu_gate,
            build_event_id=OS_BUILD_EVENT,
            vfs_save_event_id=VFS_SAVE_EVENT,
            hdna_bpm=HDNA_BPM_AMAGI,
            amagi_seed=1968,
        )

    def to_dict(self) -> dict[str, Any]:
        result = self.compute_result()
        return {
            "spec_rev": result.spec_rev,
            "rev": result.rev,
            "s1_milestone": result.s1_milestone,
            "session_id": result.session_id,
            "tick": result.tick,
            "session_summary": {
                "build_state": result.build_state,
                "total_memory_bytes": result.total_memory_bytes,
                "used_memory_bytes": result.used_memory_bytes,
                "free_memory_bytes": result.free_memory_bytes,
                "memory_utilization_pct": result.memory_utilization_pct,
                "sanctuaries_loaded": result.sanctuaries_loaded,
                "sanctuaries_total": result.sanctuaries_total,
                "hdna_cards_total": result.hdna_cards_total,
                "vfs_files_total": result.vfs_files_total,
                "vfs_total_bytes": result.vfs_total_bytes,
                "os_build_success": result.os_build_success,
                "qpu_circuit_gate_passed": result.qpu_circuit_gate_passed,
                "hdna_bpm": result.hdna_bpm,
                "amagi_seed": result.amagi_seed,
            },
            "hdna_cards": [c.to_dict() for c in self.hdna_cards],
            "sanctuary_circuits": [c.to_dict() for c in self.sanctuary_circuits],
            "memory_pages": [p.to_dict() for p in self.memory_pages],
            "virtual_files": [f.to_dict() for f in self.virtual_files],
            "results": {
                "build_state": result.build_state,
                "os_build_success": result.os_build_success,
                "qpu_circuit_gate_passed": result.qpu_circuit_gate_passed,
                "build_event_id": result.build_event_id,
                "vfs_save_event_id": result.vfs_save_event_id,
                "total_circuit_bytes": TOTAL_CIRCUIT_BYTES,
                "os_free_bytes_after_load": OS_FREE_BYTES_AFTER_LOAD,
            },
            "session_log": self.session_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_punch_card_os_session(
    session_id: str,
    qpu_circuit_prep_ready: bool = True,
) -> PunchCardOSSession:
    """Build the standard r56 session: 12 sanctuary circuits + 50 HDNA cards + VFS."""
    sess = PunchCardOSSession(session_id)

    # 1. load sanctuary circuits
    for idx, (name, region, fiku, is_am) in enumerate(_SANCTUARY_DEFS):
        nodes, edges = _FIKU_TOPOLOGY[fiku]
        circuit = SanctuaryCircuit(
            station_id=idx,
            station_name=name,
            region=region,
            fiku_type=FikuCircuitType(fiku),
            circuit_nodes=nodes,
            circuit_edges=edges,
            circuit_bytes=_FIKU_BYTES[fiku],
            is_amagi=is_am,
        )
        sess.add_sanctuary_circuit(circuit)

    # 2. generate 50 HDNA cards (25 AMAGI @0° + 25 MENTE @135°)
    _fiku_list = list(FikuCircuitType)
    for i in range(50):
        is_mente = i >= 25
        note = NOTE_NAMES[i % HDNA_NOTES_PER_CARD]
        octave = i % HDNA_OCTAVES
        fiku_shape = _fiku_list[i % FIKU_CIRCUIT_SHAPES]
        bpm = HDNA_BPM_AMAGI
        card = HdnaCard(
            card_id=f"card-{'mente' if is_mente else 'amagi'}-{i:02d}",
            bpm=bpm,
            fiku_shape=fiku_shape,
            memory_page=octave,
        )
        # 3 instructions per card: LOAD→FIKU→SYNC (or LOAD→QPU→PRESYNC for MENTE)
        instr_notes = [note, NOTE_NAMES[(i + 6) % 12], NOTE_NAMES[(i + 11) % 12]]
        for n in instr_notes:
            duration_ms = (i + 1) * 10 + (60000 // bpm)
            card.instructions.append(
                PunchCardInstruction.from_note(n, octave, duration_ms)
            )
        sess.add_hdna_card(card)

    # 3. build OS (allocate memory, set build_state)
    sess.build_os(qpu_circuit_prep_ready=qpu_circuit_prep_ready)

    # 4. save VFS: one .hdna file per 10 cards (5 files total)
    for chunk in range(5):
        ids = [f"card-{'amagi' if chunk < 3 else 'mente'}-{(chunk * 10 + j):02d}"
               for j in range(10)]
        label = "amagi" if chunk < 3 else "mente"
        sess.save_virtual_file(
            file_id=f"vfs-{label}-{chunk:02d}",
            path=f"/vfs/hdna/{label}/chunk_{chunk:02d}.hdna",
            card_ids=ids,
        )

    return sess
