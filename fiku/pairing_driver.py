"""
fiku/pairing_driver.py — FIKU Pairing Driver
Dataset sorting with elevator / escalator entrance metaphor.

Elevator (エレベーター) = Meeting protocol:
  - Deliberate, controlled approach
  - Door opens → candidate enters → doors close → destination selected
  - Can go UP or DOWN (bidirectional match)
  - Waits for confirmation before proceeding

Escalator (エスカレーター) = Parting protocol:
  - Continuous one-directional flow
  - Automatic stepping → smooth exit
  - No reversal; natural separation velocity
  - Used when FIKU datasets diverge beyond threshold

Usage:
  python fiku/pairing_driver.py --demo
  python fiku/pairing_driver.py --pair --lang ja --lang zh
  python fiku/pairing_driver.py --sort --input fiku/data/lang_registry.json
  python fiku/pairing_driver.py --diverge --lang ja --lang ar
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))

FIKU_DIR  = Path("fiku/data")
PAIR_DIR  = FIKU_DIR / "pairs"

# FIKU pairing threshold constants
ELEVATOR_THRESHOLD = 0.75   # min similarity to trigger elevator (meeting)
ESCALATOR_THRESHOLD = 0.40  # max similarity before escalator (parting)
PHI_STEP  = PHI - 1.0       # ≈ 0.618 — golden escalator step ratio


# ── Similarity metrics ────────────────────────────────────────────────────────

def script_distance(a: str, b: str) -> float:
    """
    Measure the script-system distance between two language datasets.
    Identical script → 0.0, orthogonal systems → 1.0.
    """
    SCRIPT_VECTORS = {
        "kanji":    [1.0, 0.0, 0.0, 0.0, 0.5],
        "arabic":   [0.0, 1.0, 0.0, 0.0, 0.3],
        "phonetic": [0.0, 0.0, 1.0, 0.0, 0.4],
        "alphabet": [0.0, 0.0, 0.0, 1.0, 0.6],
        "composite":[0.5, 0.3, 0.4, 0.5, 1.0],
    }
    va = SCRIPT_VECTORS.get(a, [0.2] * 5)
    vb = SCRIPT_VECTORS.get(b, [0.2] * 5)
    dot = sum(x * y for x, y in zip(va, vb))
    norm = (sum(x**2 for x in va)**0.5) * (sum(x**2 for x in vb)**0.5)
    if norm < 1e-9:
        return 1.0
    cosine = dot / norm
    return 1.0 - cosine


def bhattacharyya_similarity(counts_a: dict, counts_b: dict) -> float:
    all_keys = set(counts_a) | set(counts_b)
    total_a  = sum(counts_a.values()) or 1
    total_b  = sum(counts_b.values()) or 1
    bc = sum(
        math.sqrt((counts_a.get(k, 0) / total_a) * (counts_b.get(k, 0) / total_b))
        for k in all_keys
    )
    return max(0.0, min(1.0, bc))


def fiku_similarity(lang_a: dict, lang_b: dict) -> float:
    """
    Overall FIKU similarity score between two language capability entries.
    Components:
      - script closeness (inverted distance)
      - speaker proportion overlap
      - LLM score delta (inverted)
    """
    script_sim = 1.0 - script_distance(lang_a.get("script", ""),
                                        lang_b.get("script", ""))
    # speaker ratio similarity: smaller / larger
    sp_a = max(1, lang_a.get("speakers_M", 1))
    sp_b = max(1, lang_b.get("speakers_M", 1))
    speaker_sim = min(sp_a, sp_b) / max(sp_a, sp_b)

    # LLM score similarity (1 - delta)
    score_a = lang_a.get("llm_score", 0.75)
    score_b = lang_b.get("llm_score", 0.75)
    score_sim = 1.0 - abs(score_a - score_b)

    return round(0.5 * script_sim + 0.3 * score_sim + 0.2 * speaker_sim, 4)


# ── Elevator (meeting) protocol ───────────────────────────────────────────────

class ElevatorPairing:
    """
    Meeting protocol: controlled, deliberate pairing.
    Uses golden-ratio step timing.
    """
    def __init__(self, lang_a: dict, lang_b: dict):
        self.a   = lang_a
        self.b   = lang_b
        self.sim = fiku_similarity(lang_a, lang_b)
        self.ts  = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")

    def _floor_direction(self) -> str:
        score_a = self.a.get("llm_score", 0.75)
        score_b = self.b.get("llm_score", 0.75)
        if score_a > score_b:
            return "UP"
        elif score_a < score_b:
            return "DOWN"
        return "SAME_FLOOR"

    def _door_open_message(self) -> str:
        name_a = self.a.get("name", self.a.get("iso", "?"))
        name_b = self.b.get("name", self.b.get("iso", "?"))
        direction = self._floor_direction()
        return (
            f"[エレベーター扉開] {name_a} ⟷ {name_b} | "
            f"Direction: {direction} | Similarity: {self.sim:.4f}"
        )

    def run(self) -> dict:
        pair_id = hashlib.sha3_256(
            f"{self.a.get('iso', '')}:{self.b.get('iso', '')}:{self.ts}".encode()
        ).hexdigest()[:16]

        steps = []
        # Golden-ratio elevator timing steps
        t = 0.0
        for step_name in ["door_open", "board", "select_floor", "ascend", "arrive", "door_close"]:
            t += PHI_STEP
            steps.append({"step": step_name, "t_phi": round(t, 4)})

        return {
            "schema":       "FIKUPairingDriver/elevator/1",
            "protocol":     "elevator",
            "pair_id":      pair_id,
            "lang_a":       self.a.get("iso", self.a.get("name", "?")),
            "lang_b":       self.b.get("iso", self.b.get("name", "?")),
            "similarity":   self.sim,
            "direction":    self._floor_direction(),
            "door_message": self._door_open_message(),
            "phi_steps":    steps,
            "threshold":    ELEVATOR_THRESHOLD,
            "passed":       self.sim >= ELEVATOR_THRESHOLD,
            "mente":        round(MENTE, 7),
            "issued_jst":   self.ts,
        }


# ── Escalator (parting) protocol ─────────────────────────────────────────────

class EscalatorParting:
    """
    Parting protocol: continuous, one-directional flow.
    Uses Pythagorean step constant for smooth separation.
    """
    def __init__(self, lang_a: dict, lang_b: dict):
        self.a   = lang_a
        self.b   = lang_b
        self.sim = fiku_similarity(lang_a, lang_b)
        self.ts  = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")

    def _separation_velocity(self) -> float:
        return round(SQRT2 * (1.0 - self.sim), 6)

    def run(self) -> dict:
        pair_id = hashlib.sha3_256(
            f"esc:{self.a.get('iso', '')}:{self.b.get('iso', '')}:{self.ts}".encode()
        ).hexdigest()[:16]

        # Escalator steps — smooth √2 cadence
        steps = []
        sep_v = self._separation_velocity()
        pos = 0.0
        for i in range(6):
            pos += sep_v * SQRT2
            steps.append({
                "step":     i + 1,
                "position": round(pos, 4),
                "velocity": round(sep_v, 4),
            })

        name_a = self.a.get("name", self.a.get("iso", "?"))
        name_b = self.b.get("name", self.b.get("iso", "?"))

        return {
            "schema":             "FIKUPairingDriver/escalator/1",
            "protocol":           "escalator",
            "pair_id":            pair_id,
            "lang_a":             self.a.get("iso", name_a),
            "lang_b":             self.b.get("iso", name_b),
            "similarity":         self.sim,
            "separation_velocity":self._separation_velocity(),
            "escalator_message":  f"[エスカレーター退場] {name_a} ↑  {name_b} ↑  (diverging)",
            "steps":              steps,
            "threshold":          ESCALATOR_THRESHOLD,
            "triggered":          self.sim <= ESCALATOR_THRESHOLD,
            "mente":              round(MENTE, 7),
            "issued_jst":         self.ts,
        }


# ── Pairing Driver: decides which protocol to use ────────────────────────────

class PairingDriver:
    """
    Main pairing controller: given two FIKU language entries,
    decides elevator (meet) or escalator (part).
    """
    def __init__(self, lang_a: dict, lang_b: dict):
        self.a   = lang_a
        self.b   = lang_b
        self.sim = fiku_similarity(lang_a, lang_b)

    def route(self) -> dict:
        if self.sim >= ELEVATOR_THRESHOLD:
            return ElevatorPairing(self.a, self.b).run()
        elif self.sim <= ESCALATOR_THRESHOLD:
            return EscalatorParting(self.a, self.b).run()
        else:
            # Transition zone: waiting room
            ts = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
            return {
                "schema":     "FIKUPairingDriver/waiting_room/1",
                "protocol":   "waiting_room",
                "lang_a":     self.a.get("iso", "?"),
                "lang_b":     self.b.get("iso", "?"),
                "similarity": self.sim,
                "message":    "待合室: similarity in transition zone, monitoring...",
                "elevator_threshold": ELEVATOR_THRESHOLD,
                "escalator_threshold": ESCALATOR_THRESHOLD,
                "mente":      round(MENTE, 7),
                "issued_jst": ts,
            }

    def save(self, result: dict) -> Path:
        PAIR_DIR.mkdir(parents=True, exist_ok=True)
        fname = f"pair_{self.a.get('iso', 'x')}_{self.b.get('iso', 'y')}.json"
        path  = PAIR_DIR / fname
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        return path


# ── FIKU dataset sorter ───────────────────────────────────────────────────────

def sort_fiku_dataset(entries: list[dict]) -> dict:
    """
    Sort a list of FIKU language entries into elevator / escalator /
    waiting-room groups using the golden-ratio distance matrix.
    """
    groups: dict[str, list] = {
        "elevator":     [],
        "waiting_room": [],
        "escalator":    [],
    }
    for i, a in enumerate(entries):
        for j, b in enumerate(entries):
            if i >= j:
                continue
            driver = PairingDriver(a, b)
            result = driver.route()
            groups[result["protocol"]].append({
                "lang_a":     a.get("iso", "?"),
                "lang_b":     b.get("iso", "?"),
                "similarity": result["similarity"],
                "protocol":   result["protocol"],
            })

    return {
        "schema":       "FIKUPairingDriver/sort-result/1",
        "total_pairs":  sum(len(v) for v in groups.values()),
        "elevator":     len(groups["elevator"]),
        "waiting_room": len(groups["waiting_room"]),
        "escalator":    len(groups["escalator"]),
        "details":      groups,
        "issued_jst":   datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    }


# ── Demo ──────────────────────────────────────────────────────────────────────

DEMO_LANGS = [
    {"iso": "ja", "name": "Japanese", "script": "kanji",    "speakers_M": 125, "llm_score": 0.906},
    {"iso": "zh", "name": "Chinese",  "script": "kanji",    "speakers_M": 1310, "llm_score": 0.926},
    {"iso": "ar", "name": "Arabic",   "script": "arabic",   "speakers_M": 310,  "llm_score": 0.820},
    {"iso": "hi", "name": "Hindi",    "script": "phonetic", "speakers_M": 600,  "llm_score": 0.850},
    {"iso": "en", "name": "English",  "script": "alphabet", "speakers_M": 1500, "llm_score": 0.980},
    {"iso": "ko", "name": "Korean",   "script": "phonetic", "speakers_M": 80,   "llm_score": 0.880},
]


def demo():
    print(f"\n  FIKU Pairing Driver Demo  MENTE={MENTE:.7f}")
    print(f"  {'─'*60}")

    # Elevator: JA ↔ ZH (high similarity — kanji-based)
    drv = PairingDriver(DEMO_LANGS[0], DEMO_LANGS[1])
    r   = drv.route()
    path = drv.save(r)
    print(f"\n  JA ↔ ZH  sim={r['similarity']:.4f}  protocol={r['protocol']}")
    print(f"  {r.get('door_message', r.get('message', ''))}")

    # Escalator: JA ↔ AR (low similarity — kanji vs arabic)
    drv2 = PairingDriver(DEMO_LANGS[0], DEMO_LANGS[2])
    r2   = drv2.route()
    path2 = drv2.save(r2)
    print(f"\n  JA ↔ AR  sim={r2['similarity']:.4f}  protocol={r2['protocol']}")
    print(f"  {r2.get('escalator_message', r2.get('message', ''))}")

    # Sort all 6 demo languages
    sort_result = sort_fiku_dataset(DEMO_LANGS)
    print(f"\n  Sort result ({sort_result['total_pairs']} pairs):")
    print(f"    Elevator     : {sort_result['elevator']}")
    print(f"    Waiting room : {sort_result['waiting_room']}")
    print(f"    Escalator    : {sort_result['escalator']}")

    PAIR_DIR.mkdir(parents=True, exist_ok=True)
    sort_path = PAIR_DIR / f"sort_{datetime.now(JST).strftime('%Y%m%d')}.json"
    with open(sort_path, "w", encoding="utf-8") as f:
        json.dump(sort_result, f, indent=2, ensure_ascii=False)
    print(f"  ✓ Sort → {sort_path}")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    import argparse

    parser = argparse.ArgumentParser(description="FIKU Pairing Driver")
    parser.add_argument("--demo",   action="store_true", help="Run demo pairing")
    parser.add_argument("--pair",   action="store_true", help="Pair two languages")
    parser.add_argument("--diverge",action="store_true", help="Force escalator parting")
    parser.add_argument("--lang",   action="append",    help="ISO code (use twice for a pair)")
    parser.add_argument("--sort",   action="store_true", help="Sort FIKU demo dataset")
    args = parser.parse_args()

    if args.demo:
        demo()
        return

    if args.sort:
        result = sort_fiku_dataset(DEMO_LANGS)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    if (args.pair or args.diverge) and args.lang and len(args.lang) >= 2:
        a = next((l for l in DEMO_LANGS if l["iso"] == args.lang[0]), {"iso": args.lang[0], "script": "alphabet", "speakers_M": 10, "llm_score": 0.80})
        b = next((l for l in DEMO_LANGS if l["iso"] == args.lang[1]), {"iso": args.lang[1], "script": "alphabet", "speakers_M": 10, "llm_score": 0.80})
        if args.diverge:
            result = EscalatorParting(a, b).run()
        else:
            drv    = PairingDriver(a, b)
            result = drv.route()
            drv.save(result)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
