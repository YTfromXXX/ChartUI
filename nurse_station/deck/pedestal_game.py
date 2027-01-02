#!/usr/bin/env python3
"""The 'pedestal card' game: one playing card sits on a pedestal of three of the sixteen 12-qubit (tarot-style) cards. Four CPUP characters exchange SIMULATED online messages (delays, drops, mistakes) to work out which playing card sits on the pedestal. Each character has a difficulty level 1-4 that changes what it knows at the start, how often its messages are wrong, and (with its partner's) how often messages are delayed or dropped.
This file is the reference: the page's JS must reproduce it exactly (same random numbers, same events). No real network, no money, no stakes; the points of the game are not money. Standard library only.

  python deck/pedestal_game.py   # prints win rates per uniform level"""
M = 0xFFFFFFFF
CHARS = ["紅", "藍", "灰", "朱"]
LEVELS = {1: {"known": 2, "loss": 5, "lat": 1, "err": 0, "votes": 1}, 2: {"known": 1, "loss": 15, "lat": 2, "err": 10, "votes": 1}, 3: {"known": 1, "loss": 30, "lat": 3, "err": 25, "votes": 2}, 4: {"known": 1, "loss": 45, "lat": 4, "err": 40, "votes": 2}}
NAMES = {1: "やさしい", 2: "ふつう", 3: "むずかしい", 4: "たいへん"}
MAX_TICKS = 40
SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]


def imul(a, b):
    return (a * b) & M


def mulberry32(seed):
    s = [seed & M]

    def nxt():
        s[0] = (s[0] + 0x6D2B79F5) & M
        a = s[0]
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M) ^ t
        return ((t ^ (t >> 14)) & M) / 4294967296
    return nxt


def card_name(i):
    return SUITS[i // 13] + RANKS[i % 13]


def seat(ped):
    """Which playing card (0..51) sits on the pedestal of three cards (ordered). A fixed integer hash."""
    return imul(ped[0] * 256 + ped[1] * 16 + ped[2] + 1, 2654435761) % 52


def run(seed, levels, max_ticks=MAX_TICKS):
    rng = mulberry32(seed)
    ids = list(range(16))
    ped = []
    for k in range(3):
        j = k + int(rng() * (16 - k))
        ids[k], ids[j] = ids[j], ids[k]
        ped.append(ids[k])
    target = seat(ped)
    votes = [[[0] * 16 for _ in range(3)] for _ in range(4)]
    perm = [0, 1, 2]                                                      # who is told which position: together the four always cover all three
    for k in range(3):
        j = k + int(rng() * (3 - k))
        perm[k], perm[j] = perm[j], perm[k]
    for i in range(4):
        for k in range(LEVELS[levels[i]]["known"]):
            pos = perm[(i + k) % 3]
            votes[i][pos][ped[pos]] = 3
    inbox, out, events = [], [False] * 4, []

    def belief(i, p):
        best, card = 0, -1
        for c in range(16):
            if votes[i][p][c] > best:
                best, card = votes[i][p][c], c
        return card, best

    for t in range(1, max_ticks + 1):
        for i in range(4):
            if out[i]:
                continue
            for m in [m for m in inbox if m[1] == i and m[0] <= t]:
                votes[i][m[2]][m[3]] += 1
                inbox.remove(m)
            bs = [belief(i, p) for p in range(3)]
            need = LEVELS[levels[i]]["votes"]
            if all(b[0] >= 0 and b[1] >= need for b in bs) and len({b[0] for b in bs}) == 3:
                g = seat([b[0] for b in bs])
                out[i] = True
                events.append(["guess", t, i, g, g == target])
                if g == target:
                    return {"pedestal": ped, "target": target, "events": events, "winner": i, "ticks": t}
                continue
            known = [p for p in range(3) if bs[p][0] >= 0]
            if known:
                p = known[int(rng() * len(known))]
                card = bs[p][0]
                others = [x for x in range(4) if x != i]
                to = others[int(rng() * 3)]
                wrong = False
                if rng() * 100 < LEVELS[levels[i]]["err"]:
                    c = int(rng() * 15)
                    card = c + 1 if c >= card else c
                    wrong = True
                lv = max(levels[i], levels[to])
                lost = rng() * 100 < LEVELS[lv]["loss"]
                lat = 1 + int(rng() * LEVELS[lv]["lat"])
                events.append(["send", t, i, to, p, card, lat, lost, wrong])
                if not lost:
                    inbox.append([t + lat, to, p, card])
    return {"pedestal": ped, "target": target, "events": events, "winner": -1, "ticks": max_ticks}


def stats(levels, seeds=range(200)):
    wins = wrong = games = ticks = 0
    for s in seeds:
        r = run(s, levels)
        games += 1
        wins += r["winner"] >= 0
        wrong += sum(1 for e in r["events"] if e[0] == "guess" and not e[4])
        ticks += r["ticks"]
    return {"games": games, "win_rate": round(wins / games, 3), "wrong_guesses_per_game": round(wrong / games, 3), "mean_ticks": round(ticks / games, 2)}


if __name__ == "__main__":
    for L in (1, 2, 3, 4):
        print(L, NAMES[L], stats([L] * 4))
