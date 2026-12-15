/**
 * HDNABrowser — quantum circuit map (MAP NAV · QPU Circuits)
 *
 * Renders SC / GR / KI nodes on an orbital SVG canvas.
 * Props mirror the pinkpop-os MapNav.nodes() payload.
 *
 * Usage:
 *   <HDNABrowser
 *     nodes={nodes}
 *     edges={edges}
 *     amagiScore={0.820}
 *     kiCount={7}
 *     scCount={12}
 *   />
 */
import React from "react";

export type NodeKind = "SC" | "GR" | "KI";

export interface QPUNode {
  id: string;        // e.g. "SC-0", "GR-A", "KI-1"
  kind: NodeKind;
  angle: number;     // radians, position on the orbital ring
  active?: boolean;
}

export interface QPUEdge {
  from: string;
  to: string;
}

export interface HDNABrowserProps {
  nodes: QPUNode[];
  edges?: QPUEdge[];
  amagiScore?: number;
  kiCount?: number;
  scCount?: number;
  size?: number;
  className?: string;
}

const NODE_COLOR: Record<NodeKind, string> = {
  SC: "#7ee8fa",
  GR: "#c084fc",
  KI: "#fb923c",
};

const RING_R = 0.72;  // fraction of half-size

export function HDNABrowser({
  nodes,
  edges = [],
  amagiScore,
  kiCount,
  scCount,
  size = 420,
  className = "",
}: HDNABrowserProps) {
  const cx = size / 2;
  const cy = size / 2;
  const r  = (size / 2) * RING_R;

  const xy = (n: QPUNode) => ({
    x: cx + r * Math.cos(n.angle - Math.PI / 2),
    y: cy + r * Math.sin(n.angle - Math.PI / 2),
  });

  const nodeMap = Object.fromEntries(nodes.map((n) => [n.id, n]));

  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      className={className}
      style={{ background: "transparent" }}
    >
      {/* orbital ring */}
      <circle cx={cx} cy={cy} r={r} fill="none" stroke="#334155" strokeWidth={1} />

      {/* edges */}
      {edges.map((e, i) => {
        const a = nodeMap[e.from];
        const b = nodeMap[e.to];
        if (!a || !b) return null;
        const pa = xy(a);
        const pb = xy(b);
        return (
          <line
            key={i}
            x1={pa.x} y1={pa.y}
            x2={pb.x} y2={pb.y}
            stroke="#475569"
            strokeWidth={1}
            opacity={0.6}
          />
        );
      })}

      {/* nodes */}
      {nodes.map((n) => {
        const { x, y } = xy(n);
        const color = NODE_COLOR[n.kind];
        return (
          <g key={n.id}>
            <circle
              cx={x} cy={y} r={n.active ? 7 : 5}
              fill={n.active ? color : "#0f172a"}
              stroke={color}
              strokeWidth={n.active ? 2 : 1.5}
            />
            <text
              x={x} y={y - 10}
              fontSize={9}
              fill={color}
              textAnchor="middle"
              fontFamily="monospace"
            >
              {n.id}
            </text>
          </g>
        );
      })}

      {/* center label */}
      {amagiScore !== undefined && (
        <>
          <text x={cx} y={cy - 8} fontSize={10} fill="#94a3b8" textAnchor="middle" fontFamily="monospace">
            AMAGI {amagiScore.toFixed(3)}
          </text>
          {(kiCount !== undefined || scCount !== undefined) && (
            <text x={cx} y={cy + 8} fontSize={9} fill="#64748b" textAnchor="middle" fontFamily="monospace">
              {kiCount !== undefined ? `KI×${kiCount}` : ""}
              {kiCount !== undefined && scCount !== undefined ? " / " : ""}
              {scCount !== undefined ? `SC×${scCount}` : ""}
            </text>
          )}
        </>
      )}
    </svg>
  );
}

/** Build evenly-spaced SC + GR nodes from counts */
export function buildDefaultNodes(scCount = 12, grCount = 2): QPUNode[] {
  const total = scCount + grCount;
  return [
    ...Array.from({ length: scCount }, (_, i) => ({
      id: `SC-${i}`,
      kind: "SC" as NodeKind,
      angle: (2 * Math.PI * i) / total,
      active: i % 3 === 0,
    })),
    ...Array.from({ length: grCount }, (_, i) => ({
      id: `GR-${String.fromCharCode(65 + i)}`,
      kind: "GR" as NodeKind,
      angle: (2 * Math.PI * (scCount + i)) / total,
      active: true,
    })),
  ];
}
