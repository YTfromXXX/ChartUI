//+------------------------------------------------------------------+
//| NeoRussian6.mqh                                                  |
//| Shared constants for the Neo-Circuit CRN 6-slot indicator        |
//| ChartUI / YTfromXXX  — 2026                                      |
//+------------------------------------------------------------------+
#ifndef __NEO_RUSSIAN6_MQH__
#define __NEO_RUSSIAN6_MQH__

// ── Build info ──────────────────────────────────────────────────────
#define NEO_VERSION     "1.0.0"
#define NEO_BUILD_DATE  "2026-12-19"

// ── Slot count / MillWatch count ────────────────────────────────────
#define NEO_SLOTS       6
#define MILWATCH_COUNT  12

// ── CRN slot indices ─────────────────────────────────────────────────
#define CRN_SPROUT    0   // BOTANICAL:CRN:sprout
#define CRN_BLOSSOM   1   // BOTANICAL:CRN:blossom   ← benchmark default
#define CRN_BLOOM     2   // BOTANICAL:CRN:bloom
#define CRN_CURE256   3   // BOTANICAL:CRN:cure256   (QuEra Aquila, future)
#define CRN_IBM_Q     4   // Neo-Circuit:CRN:ibm_quantum
#define CRN_LOCAL_AER 5   // Neo-Circuit:CRN:local_aer

// ── MENTE constants (φ × √2) ─────────────────────────────────────────
#define PHI             1.6180339887
#define SQRT2           1.4142135623
#define MENTE_BASE      2.2882456112  // φ × √2  — oscillator reference
#define MENTE_MOD_AVG   0.928179      // benchmark mod_avg (2026-12-16)
#define MENTE_MOD_MIN   0.928020
#define MENTE_MOD_MAX   0.928483

// ── Bridge server ────────────────────────────────────────────────────
#define NEO_PORT        7618
#define PREFIX          "NeoR6_"

// ── Neon palette — C'R,G,B' — matches NEON_PALETTE in mill_watch.py ─
// Index maps to: 0=SPROUT 1=BLOSSOM 2=BLOOM 3=CURE256 4=IBM-Q 5=LOCAL-AER
color SLOT_COLORS[NEO_SLOTS] =
  {
   C'57,255,20',    // #39FF14  chartreuse-green  SPROUT
   C'255,7,58',     // #FF073A  neon-red          BLOSSOM
   C'15,240,252',   // #0FF0FC  cyan              BLOOM
   C'188,19,254',   // #BC13FE  purple            CURE256
   C'254,95,0',     // #FE5F00  deep-orange       IBM-Q
   C'255,255,0'     // #FFFF00  yellow            LOCAL-AER
  };

// ── Full MillWatch-12 neon ring (matches NEON_PALETTE[0..11]) ───────
color NEON_COLORS[MILWATCH_COUNT] =
  {
   C'57,255,20',    C'255,7,58',   C'15,240,252',  C'188,19,254',
   C'254,95,0',     C'255,255,0',  C'255,68,204',  C'0,191,255',
   C'127,255,0',    C'255,69,0',   C'218,112,214',  C'30,144,255'
  };

// ── CRN slot display labels ───────────────────────────────────────────
string SLOT_LABELS[NEO_SLOTS] = {"SPROUT", "BLOSSOM", "BLOOM", "CURE256", "IBM-Q", "LOCAL-AER"};

// ── PinkPop weapon icons per slot ────────────────────────────────────
// Unicode symbols — rendered if MT5 terminal font supports BMP
// Assign: SPROUT=★ BLOSSOM=◆ BLOOM=✦ CURE256=✚ IBM-Q=⬡ LOCAL-AER=○
string WEAPON_ICONS[NEO_SLOTS] = {"\u2605", "\u25C6", "\u2726", "\u271A", "\u2B21", "\u25CB"};
//  ★                               ◆          ✦         ✚         ⬡         ○

// ── HDNABrowser node kinds ────────────────────────────────────────────
#define HDNA_SC  0   // SC  — sprout-circuit, maps to SPROUT/BLOSSOM
#define HDNA_GR  1   // GR  — ground-reference, maps to BLOOM
#define HDNA_KI  2   // KI  — ki-node, maps to CURE256/IBM-Q

// ── MillWatch 四天王 gear positions (spread evenly around ring) ───────
// Matches MillWatchState.apply_mente_result() king_to_gear mapping
int MW_FOUR_KINGS[4] = {0, 3, 6, 9};  // S1 S2 S3 S4

#endif // __NEO_RUSSIAN6_MQH__
//+------------------------------------------------------------------+
