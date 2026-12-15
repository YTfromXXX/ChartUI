"""Venetian Solitaire Code: a Churchill-Solitaire engine plus a deterministic bot. Stdlib only.

Rules come from the supplied reference (Churchill Solitaire): two decks (104 cards), a front-to-back row of
six "Devil's Six" that may only go straight to a foundation, 10 tableau columns, 8 foundations (A->K by suit),
empty columns accept only a King-led run, and a one-pass stock dealt one card per column.

Assumptions where the reference is inconsistent (it says 44 left in stock, which does not add up to 104):
  * tableau face-down counts 5,4,3,2,1,1,2,3,4,5 plus 1 face-up per column (V shape) = 40 cards,
    Devil's Six = 6, so the stock starts with 58 cards.
  * a deal puts one face-up card on every column *not* led by a King; the last deal may be partial.
Card id c in 0..103: suit=(c%52)//13 (0=S,1=H,2=D,3=C), rank=c%13+1.
"""
from __future__ import annotations
import random
from dataclasses import dataclass, field

SUITS = "SHDC"
SYMBOLS = "♠♥♦♣"
FACE_DOWN = (5, 4, 3, 2, 1, 1, 2, 3, 4, 5)

def suit(c: int) -> int: return (c % 52) // 13
def rank(c: int) -> int: return c % 13 + 1
def red(c: int) -> bool: return suit(c) in (1, 2)
def name(c: int) -> str: return SYMBOLS[suit(c)] + {1: "A", 11: "J", 12: "Q", 13: "K"}.get(rank(c), str(rank(c)))

@dataclass
class Board:
    devils: list            # front first; only devils[0] may move
    down: list              # 10 lists of face-down card ids (last = next to flip)
    up: list                # 10 lists of face-up ids, base -> top
    stock: list             # next card = stock[-1]
    found: list = field(default_factory=lambda: [[None, 0] for _ in range(8)])  # [suit, top rank]
    moves: int = 0
    polarity: bool = False  # Venetian rule layer: odd turns invert the heaviest exposed card
    inv: set = field(default_factory=set)  # cards whose angel/devil colour is currently inverted
    freed: list = field(default_factory=list)  # move counts at which each devil was freed

    def key(self) -> tuple:
        return (tuple(sorted(self.inv)), tuple(self.devils), tuple(map(tuple, self.down)), tuple(map(tuple, self.up)),
                len(self.stock), tuple(sorted((s if s is not None else -1, r) for s, r in self.found)))

def deal(seed: int) -> Board:
    rng = random.Random(seed)
    cards = list(range(104)); rng.shuffle(cards)
    it = iter(cards)
    devils = [next(it) for _ in range(6)]
    down = [[next(it) for _ in range(n)] for n in FACE_DOWN]
    up = [[next(it)] for _ in range(10)]
    return Board(devils, down, up, list(it))

def won(b: Board) -> bool: return sum(r for _, r in b.found) == 104

# ---- move generation / application -------------------------------------------------
def found_slot(b: Board, c: int):
    for i, (s, r) in enumerate(b.found):
        if s == suit(c) and r == rank(c) - 1: return i
    if rank(c) == 1:
        for i, (s, r) in enumerate(b.found):
            if s is None: return i
    return None

def eff_red(b: "Board", c: int) -> bool:
    return red(c) != (c in b.inv)        # inverted card = colour flipped

def is_run(b: "Board", cards: list) -> bool:
    return all(rank(x) == rank(y) + 1 and eff_red(b, x) != eff_red(b, y) for x, y in zip(cards, cards[1:]))

def column_empty(b: Board, j: int) -> bool: return not b.up[j] and not b.down[j]

def base_is_king(b: Board, j: int) -> bool:
    base = b.down[j][0] if b.down[j] else (b.up[j][0] if b.up[j] else None)
    return base is not None and rank(base) == 13

def legal(b: Board) -> list:
    """Moves: ('dev',) | ('tf', col) | ('tt', col, k, dest) | ('deal',)."""
    out = []
    if b.devils and found_slot(b, b.devils[0]) is not None: out.append(("dev",))
    for i in range(10):
        if not b.up[i]: continue
        if found_slot(b, b.up[i][-1]) is not None: out.append(("tf", i))
        for k in range(len(b.up[i])):
            if not is_run(b, b.up[i][k:]): continue
            head = b.up[i][k]
            for j in range(10):
                if j == i: continue
                if b.up[j]:
                    t = b.up[j][-1]
                    if rank(t) == rank(head) + 1 and eff_red(b, t) != eff_red(b, head): out.append(("tt", i, k, j))
                elif not b.down[j] and rank(head) == 13 and (k > 0 or b.down[i]):
                    out.append(("tt", i, k, j))
    if b.stock: out.append(("deal",))
    return out

def _flip(b: Board, i: int) -> None:
    if not b.up[i] and b.down[i]: b.up[i].append(b.down[i].pop())

def apply(b: Board, m: tuple) -> None:
    b.moves += 1
    if m[0] == "dev": b.inv.discard(b.devils[0])
    elif m[0] == "tf": b.inv.discard(b.up[m[1]][-1])
    elif m[0] == "tt": b.inv.discard(b.up[m[1]][m[2]])      # moving a card restores it
    _apply(b, m)
    if b.polarity and b.moves % 2 == 1:                      # odd turn: the heaviest exposed card flips
        tops = [(rank(u[-1]), -i, u[-1]) for i, u in enumerate(b.up) if u]
        if tops: b.inv ^= {max(tops)[2]}

def _apply(b: Board, m: tuple) -> None:
    if m[0] == "dev":
        c = b.devils.pop(0); s = found_slot(b, c); b.found[s] = [suit(c), rank(c)]; b.freed.append(b.moves)
    elif m[0] == "tf":
        c = b.up[m[1]].pop(); s = found_slot(b, c); b.found[s] = [suit(c), rank(c)]; _flip(b, m[1])
    elif m[0] == "tt":
        _, i, k, j = m; run = b.up[i][k:]; del b.up[i][k:]; b.up[j].extend(run); _flip(b, i)
    elif m[0] == "deal":
        for j in range(10):
            if not b.stock: break
            if not base_is_king(b, j): b.up[j].append(b.stock.pop())

# ---- Venetian rule layer: symbols and the "story" score ----------------------------
def symbol(b: Board, c: int) -> str:
    """Abstract, non-figurative glyph: triangle up = angel, down = devil (after inversion), then a Roman numeral."""
    from cards import roman
    return ("▲" if eff_red(b, c) else "▼") + roman(rank(c))

def story_score(b: Board) -> int:
    """How coherent is the restored order? Foundation cards count 1 each, every tableau run of n cards adds (n-1)^2
    (a longer alternating sequence reads as a longer sentence), and each card still inverted costs 2."""
    total = sum(r for _, r in b.found) - 2 * len(b.inv)
    for u in b.up:
        n = 1
        for x, y in zip(u, u[1:]):
            if is_run(b, [x, y]): n += 1
            else: total += (n - 1) ** 2; n = 1
        total += (n - 1) ** 2 if u else 0
    return total

# ---- bots ---------------------------------------------------------------------------
def _score(b: Board, m: tuple) -> int:
    if m[0] == "dev": return 1000
    needed = {(suit(c), r) for c in b.devils for r in range(1, rank(c))}
    if m[0] == "tf":
        c = b.up[m[1]][-1]
        if (suit(c), rank(c)) in needed or rank(c) <= 2: return 800
        return 200
    if m[0] == "tt":
        _, i, k, j = m
        under = b.up[i][k - 1] if k > 0 else None
        nxt = {(s, r + 1) for s, r in b.found if s is not None}
        if k == 0 and b.down[i]: return 600
        if under is not None and (suit(under), rank(under)) in nxt: return 550
        if not b.up[j] and rank(b.up[i][k]) == 13: return 300
        if k == 0: return 100
        return 0
    return -1                                                   # deal is the last resort

MIN_SCORE = 1

def play(seed: int, bot: str = "greedy", max_moves: int = 4000, polarity: bool = False) -> dict:
    """Play one full deal. Returns a result dict that is a pure function of (seed, bot)."""
    b = deal(seed); b.polarity = polarity; rng = random.Random(seed ^ 0x5EED); seen = {b.key()}
    while b.moves < max_moves and not won(b):
        ms = legal(b)
        if not ms: break
        if bot == "random":
            m = rng.choice(ms)
        else:
            order = sorted(ms, key=lambda m: -_score(b, m)); m = None
            for cand in order:
                if cand[0] == "deal": m = cand; break
                if _score(b, cand) < MIN_SCORE: continue
                t = Board([*b.devils], [[*d] for d in b.down], [[*u] for u in b.up], [*b.stock], [[*f] for f in b.found], b.moves, b.polarity, set(b.inv))
                apply(t, cand)
                if t.key() not in seen: m = cand; break
            if m is None: break
        apply(b, m); seen.add(b.key())
    return {"seed": seed, "won": won(b), "devils_freed": 6 - len(b.devils), "moves": b.moves,
            "on_foundation": sum(r for _, r in b.found), "stock_left": len(b.stock),
            "story": story_score(b), "inverted_left": len(b.inv)}
