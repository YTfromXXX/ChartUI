/**
 * MenteBar — MENTE score display + 四天王 slot status
 *
 * Usage:
 *   <MenteBar value={23.07} achieved={true} slots={[...]} />
 */
import React from "react";

export interface MenteSlot {
  slot: string;    // S1 / S2 / S3 / S4
  king: string;    // 多聞天 / 増長天 / 持国天 / 広目天
  sig: string;
  mente: number;
  shape: string;
}

export interface MenteBarProps {
  value: number;
  achieved?: boolean;
  slots?: MenteSlot[];
  missingKings?: string[];
  menteConst?: number;
  className?: string;
}

const SLOT_COLOR: Record<string, string> = {
  S1: "#7ee8fa",
  S2: "#a78bfa",
  S3: "#34d399",
  S4: "#fb923c",
};

export function MenteBar({
  value,
  achieved = false,
  slots = [],
  missingKings = [],
  menteConst = 2.2882,
  className = "",
}: MenteBarProps) {
  const pct = Math.min(100, (value / menteConst) * 100);

  return (
    <div className={className} style={{ fontFamily: "monospace", color: "#cbd5e1" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
        <span style={{ fontSize: 11, letterSpacing: 1, color: "#64748b" }}>MENTE</span>
        <span
          style={{
            fontSize: 13,
            fontWeight: 700,
            color: achieved ? "#39ff14" : "#fb923c",
          }}
        >
          {value.toFixed(2)}
        </span>
      </div>

      {/* progress bar */}
      <div
        style={{
          height: 4,
          background: "#1e293b",
          borderRadius: 2,
          overflow: "hidden",
          marginBottom: 8,
        }}
      >
        <div
          style={{
            width: `${pct}%`,
            height: "100%",
            background: achieved ? "#39ff14" : "#fb923c",
            transition: "width 0.4s ease",
          }}
        />
      </div>

      {/* slot chips */}
      {slots.length > 0 && (
        <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
          {slots.map((s) => (
            <span
              key={s.slot}
              style={{
                fontSize: 9,
                padding: "2px 6px",
                borderRadius: 3,
                border: `1px solid ${SLOT_COLOR[s.slot] ?? "#475569"}`,
                color: SLOT_COLOR[s.slot] ?? "#cbd5e1",
                background: `${SLOT_COLOR[s.slot] ?? "#475569"}22`,
              }}
            >
              {s.slot} {s.king}
            </span>
          ))}
          {missingKings.map((k) => (
            <span
              key={k}
              style={{
                fontSize: 9,
                padding: "2px 6px",
                borderRadius: 3,
                border: "1px solid #334155",
                color: "#475569",
              }}
            >
              {k} —
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
