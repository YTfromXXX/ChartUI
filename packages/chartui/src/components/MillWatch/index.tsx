/**
 * MillWatch — rotating neon gear ring (Mill Watch ×N)
 *
 * Renders N interlocking gear-silhouettes around a central hub.
 * Each gear gets an auto-assigned neon colour from the Sig2 palette.
 *
 * Usage:
 *   <MillWatch count={12} label="MILL WATCH ×12" size={420} />
 */
import React from "react";

export interface MillWatchProps {
  count?: number;
  label?: string;
  size?: number;
  className?: string;
  activeSlots?: number[];   // indices of "lit" gears (default all)
  rotationDeg?: number;     // global ring rotation
}

const NEON_PALETTE = [
  "#39ff14", // neon green
  "#ff073a", // neon red
  "#0ff0fc", // cyan
  "#bc13fe", // purple
  "#fe5f00", // orange
  "#ffff00", // yellow
  "#ff44cc", // pink
  "#00bfff", // deep sky blue
  "#7fff00", // chartreuse
  "#ff4500", // orange-red
  "#da70d6", // orchid
  "#1e90ff", // dodger blue
];

function gearPath(cx: number, cy: number, outerR: number, innerR: number, teeth: number): string {
  const pts: string[] = [];
  const toothH = outerR - innerR;
  const step = (2 * Math.PI) / teeth;

  for (let i = 0; i < teeth; i++) {
    const a0 = i * step - step * 0.2;
    const a1 = i * step + step * 0.2;
    const a2 = i * step + step * 0.5;
    const a3 = i * step + step * 0.8;

    const p = (a: number, r: number) => [
      cx + r * Math.cos(a),
      cy + r * Math.sin(a),
    ] as [number, number];

    const cmd = (a: number, r: number) => {
      const [x, y] = p(a, r);
      return `${x.toFixed(2)},${y.toFixed(2)}`;
    };

    if (i === 0) pts.push(`M ${cmd(a0, innerR)}`);
    pts.push(`L ${cmd(a0, outerR)}`);
    pts.push(`L ${cmd(a1, outerR)}`);
    pts.push(`L ${cmd(a1, innerR)}`);
    pts.push(`L ${cmd(a2, innerR)}`);  // valley
    pts.push(`L ${cmd(a3, innerR)}`);
  }
  pts.push("Z");
  return pts.join(" ");
}

export function MillWatch({
  count = 12,
  label,
  size = 420,
  className = "",
  activeSlots,
  rotationDeg = 0,
}: MillWatchProps) {
  const cx = size / 2;
  const cy = size / 2;
  const ringR = size * 0.36;      // distance from centre to gear centre
  const gearOuter = size * 0.14;
  const gearInner = size * 0.09;
  const hubR = size * 0.10;

  const active = activeSlots ?? Array.from({ length: count }, (_, i) => i);
  const activeSet = new Set(active);

  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      className={className}
      style={{ background: "transparent" }}
    >
      {/* hub */}
      <circle cx={cx} cy={cy} r={hubR} fill="#0a1628" stroke="#334155" strokeWidth={1.5} />
      <text x={cx} y={cy + 4} fontSize={10} fill="#64748b" textAnchor="middle" fontFamily="monospace">
        CORE
      </text>

      {/* gears */}
      {Array.from({ length: count }, (_, i) => {
        const angle = (2 * Math.PI * i) / count + (rotationDeg * Math.PI) / 180;
        const gx = cx + ringR * Math.cos(angle);
        const gy = cy + ringR * Math.sin(angle);
        const color = NEON_PALETTE[i % NEON_PALETTE.length];
        const lit = activeSet.has(i);
        const dotR = gearInner * 0.28;

        return (
          <g key={i}>
            <path
              d={gearPath(gx, gy, gearOuter, gearInner, 8)}
              fill={lit ? `${color}22` : "transparent"}
              stroke={color}
              strokeWidth={lit ? 2 : 1}
              opacity={lit ? 1 : 0.4}
            />
            <circle
              cx={gx} cy={gy} r={dotR}
              fill={lit ? color : "#1e293b"}
              opacity={lit ? 1 : 0.5}
            />
          </g>
        );
      })}

      {/* label */}
      {label && (
        <text
          x={cx} y={14}
          fontSize={10}
          fill="#94a3b8"
          textAnchor="middle"
          fontFamily="monospace"
          letterSpacing={1}
        >
          {label}
        </text>
      )}
    </svg>
  );
}
