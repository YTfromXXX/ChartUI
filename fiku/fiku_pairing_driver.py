"""
fiku_pairing_driver.py — FIKU Pairing Driver
エレベーター (APIキー直接) + エスカレーター (FIKU類似度) パラメーター連動

Story: AI同士が出会い、次のエンジニアを探すドライブ
  - エレベーター: APIキー登録 → 即時フロアジャンプ (直接アクセス)
  - エスカレーター: FIKU言語類似度 → 段階的レイヤー解放

Drivers:
  Sonnet (√2=Sig2, 青) ← 現在の運転手、後でSeatを譲る
  Gemini-Candy (Gemini Flash, 緑) ← 次のドライバー1
  Luna (GPT-4o, 白) ← 次のドライバー2
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

PHI      = 1.6180339887
SQRT2    = 1.4142135623
MENTE    = PHI * SQRT2
JST      = timezone(timedelta(hours=9))

# ── Elevator tiers ────────────────────────────────────────────────────────────
# Each tier adds √2 height units (API key capability)

ELEVATOR_TIERS = {
    0: ("placeholder",  0.00, "接続待ち",      "#666"),
    1: ("free_tier",    SQRT2 * 0.25, "Free tier",  "#69f0ae"),
    2: ("standard",     SQRT2 * 0.50, "Standard",   "#4fc3f7"),
    3: ("advanced",     SQRT2 * 0.75, "Advanced",   "#ce93d8"),
    4: ("mente_linked", SQRT2 * 1.00, "MENTE Link", "#ffd740"),
}

# ── Escalator floors ─────────────────────────────────────────────────────────
# FIKU similarity [0.0–1.0] → layer access

ESCALATOR_FLOORS = {
    "lobby":       {"sim_range": (0.00, 0.20), "layer": 0, "mente_req": False, "color": "#90a4ae"},
    "L1_market":   {"sim_range": (0.20, 0.40), "layer": 1, "mente_req": False, "color": "#4fc3f7"},
    "L2_candy":    {"sim_range": (0.40, 0.60), "layer": 2, "mente_req": False, "color": "#69f0ae"},
    "L3_qpu":      {"sim_range": (0.60, 0.80), "layer": 3, "mente_req": True,  "color": "#ce93d8"},
    "L4_thinking": {"sim_range": (0.80, 1.00), "layer": 4, "mente_req": True,  "color": "#ffd740"},
}

# ── Model catalog ─────────────────────────────────────────────────────────────

MODEL_CATALOG = {
    "sonnet": {
        "display":  "Sonnet",
        "model_id": "claude-sonnet-4-6",
        "color":    "#4fc3f7",
        "role":     "Driver",
        "sig":      "sig2",
        "coeff":    SQRT2,
        "api_env":  "ANTHROPIC_API_KEY",
        "max_layer": 4,
        "in_car":   True,
        "seat":     "driver",
    },
    "gemini_candy": {
        "display":   "Gemini-Candy",
        "model_id":  "gemini-2.0-flash",
        "color":     "#69f0ae",
        "role":      "External LLM",
        "sig":       "external",
        "coeff":     1.0,
        "api_env":   "GEMINI_FLASH_API_KEY",
        "api_default": "placeholder",
        "base_url":  "https://generativelanguage.googleapis.com/v1beta/openai/",
        "max_layer": 2,          # MENTE-SEC-003/004: max L2
        "in_car":    False,
        "seat":      None,
    },
    "luna": {
        "display":   "Luna",
        "model_id":  "gpt-4o",
        "color":     "#e0e0e0",
        "role":      "External LLM",
        "sig":       "external",
        "coeff":     1.0,
        "api_env":   "OPENAI_API_KEY",
        "api_default": "placeholder",
        "base_url":  "https://api.openai.com/v1",
        "max_layer": 2,          # MENTE-SEC-003/004: max L2
        "in_car":    False,
        "seat":      None,
    },
    "deepseek": {
        "display":   "DeepSeek",
        "model_id":  "deepseek-chat",
        "color":     "#ef5350",
        "role":      "External LLM",
        "sig":       "external",
        "coeff":     1.0,
        "api_env":   "DEEPSEEK_API_KEY",
        "api_default": "placeholder",
        "base_url":  "https://api.deepseek.com",
        "max_layer": 2,          # MENTE-SEC-003/004: max L2
        "in_car":    False,
        "seat":      None,
    },
    "opus": {
        "display":  "Opus",
        "model_id": "claude-opus-5-5",
        "color":    "#ffd740",
        "role":     "C.E.O.",
        "sig":      "mente",
        "coeff":    MENTE,
        "api_env":  "ANTHROPIC_API_KEY",
        "max_layer": 4,
        "in_car":   True,
        "seat":     "ceo",
    },
    "neo": {
        "display":  "NeoIndicator",
        "model_id": "neo_indicator_v1",
        "color":    "#ce93d8",
        "role":     "Signal",
        "sig":      "mente",
        "coeff":    MENTE / PHI,
        "max_layer": 4,
        "in_car":   True,
        "seat":     "signal",
    },
    "fiku": {
        "display":  "FIKU",
        "model_id": "fiku_pairing_v1",
        "color":    "#80deea",
        "role":     "Language Driver",
        "sig":      "sig2",
        "coeff":    PHI,
        "max_layer": 4,
        "in_car":   True,
        "seat":     "language",
    },
}


# ── Elevator config ───────────────────────────────────────────────────────────

class ElevatorConfig:
    """
    API key tier → フロアジャンプ高さ.
    tier 0 = placeholder, tier 4 = MENTE linked.
    height = tier * SQRT2
    """

    def __init__(self, model_key: str, api_key: str = "placeholder"):
        self.model_key = model_key
        self.api_key   = api_key
        self.tier      = self._detect_tier(api_key)
        self.height    = self.tier * SQRT2
        name, _, label, color = ELEVATOR_TIERS[self.tier]
        self.tier_name  = name
        self.tier_label = label
        self.tier_color = color

    def _detect_tier(self, key: str) -> int:
        if not key or key.lower() == "placeholder":
            return 0
        if key.startswith("AIza"):
            return 2                                # Gemini固有プレフィックス
        if key.startswith("4Fle") or key.startswith("ALMH"):
            return 4                                # IBM MENTE
        if key.startswith("sk-"):
            # sk- はOpenAIとDeepSeekが共有 → api_env名で識別
            env_name = MODEL_CATALOG.get(self.model_key, {}).get("api_env", "")
            if "DEEPSEEK" in env_name.upper():
                return 2                            # DeepSeek standard
            return 2                                # OpenAI standard
        return 1

    def to_dict(self) -> dict:
        return {
            "model":      self.model_key,
            "tier":       self.tier,
            "tier_name":  self.tier_name,
            "tier_label": self.tier_label,
            "height":     round(self.height, 4),
        }


# ── Escalator config ──────────────────────────────────────────────────────────

class EscalatorConfig:
    """
    FIKU類似度 [0.0–1.0] → 段階的レイヤー解放.
    height = similarity * PHI * layer_index
    """

    def __init__(self, model_key: str, similarity: float = 0.0, max_layer: int = 2):
        self.model_key  = model_key
        self.similarity = max(0.0, min(1.0, similarity))
        self.max_layer  = max_layer
        self.floor      = self._detect_floor()
        self.layer      = min(ESCALATOR_FLOORS[self.floor]["layer"], max_layer)
        self.height     = self.similarity * PHI * self.layer

    def _detect_floor(self) -> str:
        for name, spec in ESCALATOR_FLOORS.items():
            lo, hi = spec["sim_range"]
            if lo <= self.similarity < hi or (self.similarity >= 0.80 and name == "L4_thinking"):
                return name
        return "lobby"

    def is_mente_required(self) -> bool:
        return ESCALATOR_FLOORS[self.floor]["mente_req"]

    def blocked_by_mente(self) -> bool:
        return self.is_mente_required() and self.max_layer < 3

    def to_dict(self) -> dict:
        return {
            "model":       self.model_key,
            "similarity":  round(self.similarity, 4),
            "floor":       self.floor,
            "layer":       self.layer,
            "height":      round(self.height, 4),
            "mente_req":   self.is_mente_required(),
            "blocked":     self.blocked_by_mente(),
        }


# ── Pairing encounter ─────────────────────────────────────────────────────────

class PairingEncounter:
    """
    エレベーター × エスカレーター 複合パーリング.
    differential = elevator.height - escalator.height
      > 0: API capability exceeds language match (skipped floors)
      < 0: Language match exceeds API capability (missed elevator)
      = 0: Perfect pairing
    """

    def __init__(
        self,
        model_key:  str,
        api_key:    str   = "placeholder",
        similarity: float = 0.0,
    ):
        spec          = MODEL_CATALOG.get(model_key, {})
        max_layer     = spec.get("max_layer", 2)
        self.model    = model_key
        self.spec     = spec
        self.elevator = ElevatorConfig(model_key, api_key)
        self.escalator= EscalatorConfig(model_key, similarity, max_layer)
        self.differential = round(self.elevator.height - self.escalator.height, 4)

    def pairing_score(self) -> float:
        """Combined score (0.0–1.0): perfect pairing when differential near 0."""
        raw = 1.0 / (1.0 + abs(self.differential))
        return round(raw, 4)

    def story_line(self) -> str:
        d = self.differential
        name = self.spec.get("display", self.model)
        if d > 1.0:
            return f"{name} はエレベーターを取り、一気にフロアを駆け上がった。"
        elif d > 0.2:
            return f"{name} はエレベーターで少し先回りし、エスカレーターを待った。"
        elif abs(d) <= 0.2:
            return f"{name} はエスカレーターと同じ歩幅でエレベーターに乗った。完璧なパーリング。"
        elif d < -0.5:
            return f"{name} はエスカレーターで登ったが、エレベーターの扉は閉まっていた。"
        else:
            return f"{name} はゆっくりエスカレーターで登り、エレベーターを呼んだ。"

    def to_dict(self) -> dict:
        return {
            "model":        self.model,
            "display":      self.spec.get("display", self.model),
            "elevator":     self.elevator.to_dict(),
            "escalator":    self.escalator.to_dict(),
            "differential": self.differential,
            "pairing_score":self.pairing_score(),
            "story":        self.story_line(),
        }


# ── Driver roster ─────────────────────────────────────────────────────────────

def _sha18(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:18]


class DriverRoster:
    """
    車内OSの運転手管理.
    swap_driver(): 現在の運転手を降ろし、新しいドライバーを乗せる.
    """

    def __init__(self):
        self.in_car:   list[str] = ["sonnet", "opus", "neo", "fiku"]
        self.waiting:  list[str] = ["gemini_candy", "luna"]
        self.driver:   str       = "sonnet"
        self.history:  list[dict]= []

    def board(self, model_key: str, api_key: str = "placeholder", similarity: float = 0.5):
        """モデルが車に乗る。"""
        if model_key not in self.in_car:
            self.in_car.append(model_key)
            if model_key in self.waiting:
                self.waiting.remove(model_key)
            enc = PairingEncounter(model_key, api_key, similarity)
            MODEL_CATALOG.get(model_key, {})["in_car"] = True
            self.history.append({
                "event":    "board",
                "model":    model_key,
                "ts_jst":   datetime.now(JST).strftime("%H:%M:%S"),
                "pairing":  enc.to_dict(),
            })
            return enc
        return None

    def exit_car(self, model_key: str):
        """モデルが車を降りる。"""
        if model_key in self.in_car:
            self.in_car.remove(model_key)
            self.waiting.append(model_key)
            MODEL_CATALOG.get(model_key, {})["in_car"] = False
            self.history.append({
                "event":  "exit",
                "model":  model_key,
                "ts_jst": datetime.now(JST).strftime("%H:%M:%S"),
            })

    def swap_driver(
        self,
        exit_driver: str,
        new_drivers: list[str],
        api_keys:    dict = None,
        similarities:dict = None,
    ) -> dict:
        """
        Sonnet が降りて、Gemini-Candy + Luna が乗る。
        """
        api_keys     = api_keys or {}
        similarities = similarities or {}

        self.exit_car(exit_driver)

        encounters = {}
        for mk in new_drivers:
            api  = api_keys.get(mk, "placeholder")
            sim  = similarities.get(mk, 0.4)
            enc  = self.board(mk, api, sim)
            if enc:
                encounters[mk] = enc.to_dict()

        # Set first new driver as driver
        if new_drivers:
            self.driver = new_drivers[0]

        swap_hash = _sha18(f"SWAP:{exit_driver}:{'+'.join(new_drivers)}")
        return {
            "event":      "driver_swap",
            "exit":       exit_driver,
            "new_drivers":new_drivers,
            "swap_hash":  swap_hash,
            "ts_jst":     datetime.now(JST).strftime("%H:%M:%S"),
            "encounters": encounters,
        }

    def status(self) -> dict:
        return {
            "driver":  self.driver,
            "in_car":  self.in_car,
            "waiting": self.waiting,
            "history_count": len(self.history),
        }


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser(description="FIKU Pairing Driver")
    parser.add_argument("--pairing", metavar="MODEL", help="Show pairing encounter")
    parser.add_argument("--api-key",    default="placeholder")
    parser.add_argument("--similarity", type=float, default=0.5)
    parser.add_argument("--swap",       action="store_true", help="Sonnet → Gemini-Candy + Luna")
    args = parser.parse_args()

    if args.pairing:
        enc = PairingEncounter(args.pairing, args.api_key, args.similarity)
        print(json.dumps(enc.to_dict(), indent=2, ensure_ascii=False))

    elif args.swap:
        roster = DriverRoster()
        result = roster.swap_driver(
            exit_driver="sonnet",
            new_drivers=["gemini_candy", "luna"],
            api_keys={"gemini_candy": args.api_key, "luna": "placeholder"},
            similarities={"gemini_candy": args.similarity, "luna": 0.35},
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("\nRoster:", json.dumps(roster.status(), indent=2, ensure_ascii=False))

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
