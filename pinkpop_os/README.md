# 🍭 PinkPop-OS — HexaBubble v0.1-CandyPop

> *"6 fairies walk into a parallel universe. None of them remember which tab they opened first."*

## What is PinkPop-OS?

PinkPop-OS is a **multi-instance AI assistant operating system** designed to run 6 parallel FIKU instances simultaneously, each inhabiting a different layer of the Inception-style meta-game stack.

It is not an operating system in the traditional sense. It is more of a **vibe with a process scheduler**.

---

## Instance Map (HexaBubble Architecture)

| Instance | Layer | Role | Civ Color |
|----------|-------|------|-----------|
| FIKU-0 | Reality / Lion Browser | Main UI fairy | 🟢 Green |
| FIKU-1 | GTA Online (FiveM) | Street hustler fairy | 🔴 Red |
| FIKU-2 | Genshin Impact | Resin guardian fairy | 🔵 Blue |
| FIKU-3 | Spiral Fairy Board | Riemann weaver fairy | 🟣 Purple |
| FIKU-4 | Conway Life Field | Cell automaton fairy | 🟡 Gold |
| FIKU-5 | Meta Layer (Observer) | The one watching all others with mild concern | ⬛ Dark |

---

## MENTE Score Formula

```
MENTE = φ × √2 × gta_modifier × genshin_modifier
      = 1.6180339887 × 1.41421356 × [0.5 ~ 1.1] × [0.9 ~ 1.2]
      ≈ 2.288 baseline
```

Each civilization applies a modifier:
- 🔴 Red (Fire)   × 1.03
- 🔵 Blue (Water) × 0.98
- 🟢 Green (Nature) × 1.00
- 🟡 Gold (Light) × 0.96
- 🟣 Purple (Dark) × 1.06

---

## CPUP — Cross-Parallel-Universe Processor

The CPUP routes queries across Claude Haiku / Sonnet / Opus tiers based on MENTE score:

| MENTE range | Model tier | Nickname |
|-------------|-----------|----------|
| < 2.0 | Haiku | Sprout |
| 2.0 ~ 2.5 | Sonnet | Blossom |
| > 2.5 | Opus | Bloom |

---

## FairyLife_OS Roadmap

This OS is the foundation layer for **FairyLife_OS**, the unified launcher that merges:
- 🦁 LION Browser (this UI shell)
- 🌀 Spiral Fairy Riemann Board (global game)
- 🧬 Conway FAIRY LIFE Board (local game)
- 💎 FIKU Character System (player avatar AI)
- 📊 MENTE HUD (real-time score overlay)

---

## Version History

| Version | Codename | Notes |
|---------|----------|-------|
| v0.1-CandyPop | HexaBubble | Initial 6-instance architecture (this release) |
| v0.0-Alpha | GlitterCrash | Pre-history. Nothing worked but it looked great. |

---

## Technical Stack

```
Lion Browser (HTML/JS/CSS)
  └── GameBridge
        ├── GTA Bridge    (Node.js WS → FiveM Lua)  :7331
        └── Genshin Proxy (Node.js Express → HoYoLAB) :7332
```

---

*PinkPop-OS: Because running one AI at a time is for people who don't believe in fairies.*

**HexaBubble v0.1-CandyPop** · Built with φ×√2 of love
