/**
 * SystemStatus — SYSTEM STATUS panel
 *
 * Usage:
 *   <SystemStatus items={[
 *     { label: "Field Engine",  status: "online" },
 *     { label: "HDNA Browser", status: "online" },
 *     { label: "QPU Backend",  status: "operational" },
 *     { label: "MENTE API",    status: "active" },
 *   ]} />
 */
import React from "react";

export type StatusLevel = "online" | "operational" | "active" | "connected" | "offline" | "degraded";

export interface StatusItem {
  label: string;
  status: StatusLevel;
  icon?: React.ReactNode;
}

export interface SystemStatusProps {
  items: StatusItem[];
  title?: string;
  className?: string;
}

const STATUS_COLOR: Record<StatusLevel, string> = {
  online:      "#39ff14",
  operational: "#00bfff",
  active:      "#fb923c",
  connected:   "#fbbf24",
  offline:     "#ef4444",
  degraded:    "#f97316",
};

export function SystemStatus({ items, title = "SYSTEM STATUS", className = "" }: SystemStatusProps) {
  return (
    <div
      className={className}
      style={{
        fontFamily: "monospace",
        background: "#0f172a",
        border: "1px solid #1e293b",
        borderRadius: 8,
        padding: "12px 16px",
        minWidth: 220,
      }}
    >
      <div
        style={{
          fontSize: 10,
          letterSpacing: 2,
          color: "#64748b",
          marginBottom: 10,
          textTransform: "uppercase",
        }}
      >
        {title}
      </div>

      {items.map((item, i) => (
        <div
          key={i}
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "5px 0",
            borderBottom: i < items.length - 1 ? "1px solid #1e293b" : "none",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12, color: "#94a3b8" }}>
            {item.icon && <span>{item.icon}</span>}
            {item.label}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <div
              style={{
                width: 7,
                height: 7,
                borderRadius: "50%",
                background: STATUS_COLOR[item.status] ?? "#64748b",
                boxShadow: `0 0 4px ${STATUS_COLOR[item.status] ?? "#64748b"}`,
              }}
            />
            <span style={{ fontSize: 10, color: STATUS_COLOR[item.status] ?? "#64748b" }}>
              {item.status}
            </span>
          </div>
        </div>
      ))}
    </div>
  );
}
