"""MAP NAV — QPU circuit node graph.

Node types
----------
SC  Superconducting qubit node  (SC-0 … SC-N)
GR  Ground reference node       (GR-A, GR-B …)
KI  Key interface node          (KI-1 … KI-M)

The graph is used by the HDNA Browser (chartui) to render MAP NAV · QPU Circuits.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

NodeKind = Literal["SC", "GR", "KI"]


@dataclass
class QPUNode:
    id: str
    kind: NodeKind
    angle: float          # radians (position on orbital ring, 0 = top)
    active: bool = True
    mente: float = 0.0    # Mente score contribution


@dataclass
class QPUEdge:
    frm: str
    to: str
    weight: float = 1.0


class MapNav:
    """QPU circuit node graph with routing and AMAGI scoring."""

    def __init__(self, sc_count: int = 12, gr_count: int = 2, ki_count: int = 7) -> None:
        self.sc_count = sc_count
        self.gr_count = gr_count
        self.ki_count = ki_count
        self._nodes: dict[str, QPUNode] = {}
        self._edges: list[QPUEdge] = []
        self._build()

    # ── construction ──────────────────────────────────────────────────────────

    def _build(self) -> None:
        total = self.sc_count + self.gr_count
        step = 2 * math.pi / total

        for i in range(self.sc_count):
            nid = f"SC-{i}"
            self._nodes[nid] = QPUNode(
                id=nid, kind="SC",
                angle=step * i,
                active=(i % 3 == 0),
            )

        for i in range(self.gr_count):
            nid = f"GR-{chr(65 + i)}"
            self._nodes[nid] = QPUNode(
                id=nid, kind="GR",
                angle=step * (self.sc_count + i),
                active=True,
            )

        # ring edges (SC-i ↔ SC-i+1)
        for i in range(self.sc_count):
            self._edges.append(QPUEdge(f"SC-{i}", f"SC-{(i+1) % self.sc_count}"))

        # GR spokes to nearest SC nodes
        for g in range(self.gr_count):
            spoke_target = int(self.sc_count * g / max(self.gr_count, 1))
            self._edges.append(QPUEdge(f"GR-{chr(65+g)}", f"SC-{spoke_target}"))

    # ── public API ────────────────────────────────────────────────────────────

    @property
    def nodes(self) -> list[QPUNode]:
        return list(self._nodes.values())

    @property
    def edges(self) -> list[QPUEdge]:
        return list(self._edges)

    def node(self, node_id: str) -> QPUNode | None:
        return self._nodes.get(node_id)

    def activate(self, node_id: str, mente: float = 0.0) -> None:
        n = self._nodes.get(node_id)
        if n:
            n.active = True
            n.mente = mente

    def deactivate(self, node_id: str) -> None:
        n = self._nodes.get(node_id)
        if n:
            n.active = False

    def amagi_score(self) -> float:
        """AMAGI = active_SC / total_SC (normalised, 0–1)."""
        from .amagi import amagi_score as _amagi
        active = sum(1 for n in self._nodes.values() if n.kind == "SC" and n.active)
        return _amagi(active, self.sc_count)

    def to_chartui_props(self) -> dict:
        """Return a dict ready to pass as HDNABrowser props (via JSON)."""
        return {
            "nodes": [
                {
                    "id": n.id,
                    "kind": n.kind,
                    "angle": round(n.angle, 5),
                    "active": n.active,
                }
                for n in self._nodes.values()
            ],
            "edges": [{"from": e.frm, "to": e.to} for e in self._edges],
            "amagiScore": round(self.amagi_score(), 3),
            "kiCount": self.ki_count,
            "scCount": self.sc_count,
        }
