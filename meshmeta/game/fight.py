"""Yosei-Ninken (妖精忍拳): a tiny stance-duel for the film "砂漠の国の城と、忍者の国の妖精達". Stdlib only.

The reference material does not define the Gemini-proposed martial art, so this is a first design to be replaced
or extended. Four stances map to the minor-arcana suits in cards.py:
    sword ◇ = strike (突)   wand △ = throw (投)   cup ○ = guard (受)   coin ⬡ = feint (幻, costs 1 ki)
Beats: strike>throw,feint  throw>guard  guard>strike  feint>guard,throw. A win at ki>=3 is an Ougi (+12 damage, -3 ki).
Every round is decided by the seeded rng and a per-fighter style, so a whole bout is a pure function of its seed.
"""
from __future__ import annotations
import random
from dataclasses import dataclass

STANCES = ("strike", "throw", "guard", "feint")
SUIT_OF = {"strike": "sword ◇", "throw": "wand △", "guard": "cup ○", "feint": "coin ⬡"}
BEATS = {"strike": {"throw", "feint"}, "throw": {"guard"}, "guard": {"strike"}, "feint": {"guard", "throw"}}
BASE_DAMAGE, OUGI_BONUS, KI_MAX = 10, 12, 5

@dataclass
class Fighter:
    name: str
    hp: int = 100
    ki: int = 0
    style: tuple = (1, 1, 1, 1)        # relative weights for STANCES

def with_devils(f: Fighter, devils_freed: int) -> Fighter:
    """Link to the solitaire: each Devil's Six freed gives 1 starting ki (max 3)."""
    f.ki = min(3, devils_freed); return f

def choose(f: Fighter, rng: random.Random) -> str:
    w = [x if (s != "feint" or f.ki >= 1) else 0 for s, x in zip(STANCES, f.style)]
    return rng.choices(STANCES, w)[0]

def resolve(a: Fighter, sa: str, b: Fighter, sb: str) -> str | None:
    """Returns 'a', 'b' or None (clash). Mutates hp and ki."""
    for f, s in ((a, sa), (b, sb)):
        if s == "feint": f.ki -= 1
    if sb in BEATS[sa]: win, lose, ws = a, b, sa
    elif sa in BEATS[sb]: win, lose, ws = b, a, sb
    else: return None
    dmg = BASE_DAMAGE + (OUGI_BONUS if win.ki >= 3 else 0)
    lose.hp = max(0, lose.hp - dmg)
    win.ki = win.ki - 3 if dmg > BASE_DAMAGE else min(KI_MAX, win.ki + 1)
    return "a" if win is a else "b"

def bout(seed: int, a: Fighter | None = None, b: Fighter | None = None, max_rounds: int = 60) -> dict:
    rng = random.Random(seed)
    a = a or Fighter("fairy", style=(1, 1, 1, 3)); b = b or Fighter("ninja", style=(3, 2, 1, 1))
    log = []
    for n in range(1, max_rounds + 1):
        sa, sb = choose(a, rng), choose(b, rng)
        w = resolve(a, sa, b, sb); log.append((n, sa, sb, w))
        if a.hp == 0 or b.hp == 0: break
    winner = a.name if a.hp > b.hp else b.name if b.hp > a.hp else "draw"
    return {"seed": seed, "winner": winner, "rounds": len(log), "hp": (a.hp, b.hp), "log": log}

if __name__ == "__main__":
    r = bout(1); print(r["winner"], r["hp"], "in", r["rounds"], "rounds")
