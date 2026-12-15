/**
 * MetalSlotCard — Space-receipt/1 METAL_SLOT display card
 *
 * Usage:
 *   <MetalSlotCard
 *     metalSlot="URL:(ATOMIC) -φ.618-ε.001"
 *     calSig="ATOMIC-φ.618-ε.001"
 *     ticket={{ sha72: "...", rsi: "rsi-::(...)" }}
 *     issuedAt="2026-12-15T00:00:00Z"
 *   />
 */
import React from "react";

export interface TicketInfo {
  ticketId?: string;
  sha72?: string;
  sha256?: string;
  rsi?: string;
}

export interface MetalSlotCardProps {
  metalSlot: string;
  calSig?: string;
  ticket?: TicketInfo;
  issuedAt?: string;
  backend?: string;
  className?: string;
}

export function MetalSlotCard({
  metalSlot,
  calSig,
  ticket,
  issuedAt,
  backend,
  className = "",
}: MetalSlotCardProps) {
  return (
    <div
      className={className}
      style={{
        fontFamily: "monospace",
        background: "#0a1628",
        border: "1px solid #1e3a5f",
        borderRadius: 8,
        padding: "14px 16px",
        minWidth: 280,
      }}
    >
      {/* METAL_SLOT */}
      <div
        style={{
          background: "#0f2744",
          borderRadius: 5,
          padding: "8px 12px",
          marginBottom: 10,
          fontSize: 13,
          color: "#7ee8fa",
          letterSpacing: 0.5,
          wordBreak: "break-all",
        }}
      >
        {metalSlot}
      </div>

      {calSig && (
        <Row label="cal_sig" value={calSig} />
      )}
      {backend && (
        <Row label="backend" value={backend} color="#fb923c" />
      )}
      {ticket?.sha72 && (
        <Row label="sha72" value={ticket.sha72} />
      )}
      {ticket?.rsi && (
        <Row label="rsi" value={ticket.rsi} color="#a78bfa" />
      )}
      {issuedAt && (
        <Row label="issued_at" value={new Date(issuedAt).toLocaleString()} color="#64748b" />
      )}
    </div>
  );
}

function Row({ label, value, color = "#94a3b8" }: { label: string; value: string; color?: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", padding: "3px 0", fontSize: 11 }}>
      <span style={{ color: "#475569" }}>{label}</span>
      <span style={{ color, maxWidth: 180, textAlign: "right", wordBreak: "break-all" }}>{value}</span>
    </div>
  );
}
