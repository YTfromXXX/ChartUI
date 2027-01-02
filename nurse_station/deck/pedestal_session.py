#!/usr/bin/env python3
"""The 'pedestal card' game with a HUMAN as the fifth player (reference; the page's JS must reproduce it exactly).
Four CPUP characters (0-3) act as in deck/pedestal_game.py, except that each now has four others to write to (three characters and the human, index 4). The human acts once per tick after the characters: wait, send a message (any card, true or not) to a character, or answer once with a pedestal of three cards. The human sees only the messages that reached the human. Messages pass through the same simulated channel. Simulated only: no network, no money, no stakes. Standard library only.
"""
import importlib.util
import pathlib

_sp = importlib.util.spec_from_file_location("pedestal_game", pathlib.Path(__file__).resolve().parent / "pedestal_game.py")
g = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(g)
LEVELS, MAX_TICKS, CHARS, seat, mulberry32 = g.LEVELS, g.MAX_TICKS, g.CHARS, g.seat, g.mulberry32
HUMAN = 4
NAMES5 = CHARS + ["あなた"]


def new(seed, levels):
    rng = mulberry32(seed)
    ids = list(range(16))
    ped = []
    for k in range(3):
        j = k + int(rng() * (16 - k))
        ids[k], ids[j] = ids[j], ids[k]
        ped.append(ids[k])
    votes = [[[0] * 16 for _ in range(3)] for _ in range(5)]
    perm = [0, 1, 2]
    for k in range(3):
        j = k + int(rng() * (3 - k))
        perm[k], perm[j] = perm[j], perm[k]
    for i in range(5):
        for k in range(LEVELS[levels[i]]["known"]):
            pos = perm[(i + k) % 3]
            votes[i][pos][ped[pos]] = 3
    return {"rng": rng, "levels": list(levels), "tick": 0, "ped": ped, "target": seat(ped), "votes": votes, "inbox": [], "out": [False] * 5, "events": [], "done": False, "winner": -1}


def belief(st, i, p):
    best, card = 0, -1
    for c in range(16):
        if st["votes"][i][p][c] > best:
            best, card = st["votes"][i][p][c], c
    return card, best


def cpu_phase(st):
    st["tick"] += 1
    t, rng, lv = st["tick"], st["rng"], st["levels"]
    for i in range(4):
        if st["out"][i]:
            continue
        for m in [m for m in st["inbox"] if m[1] == i and m[0] <= t]:
            st["votes"][i][m[2]][m[3]] += 1
            st["inbox"].remove(m)
        bs = [belief(st, i, p) for p in range(3)]
        need = LEVELS[lv[i]]["votes"]
        if all(b[0] >= 0 and b[1] >= need for b in bs) and len({b[0] for b in bs}) == 3:
            gs = seat([b[0] for b in bs])
            st["out"][i] = True
            st["events"].append(["guess", t, i, gs, gs == st["target"]])
            if gs == st["target"]:
                st["done"], st["winner"] = True, i
                return
            continue
        known = [p for p in range(3) if bs[p][0] >= 0]
        if known:
            p = known[int(rng() * len(known))]
            card = bs[p][0]
            others = [x for x in range(5) if x != i]
            to = others[int(rng() * 4)]
            wrong = False
            if rng() * 100 < LEVELS[lv[i]]["err"]:
                c = int(rng() * 15)
                card = c + 1 if c >= card else c
                wrong = True
            lvl = max(lv[i], lv[to])
            lost = rng() * 100 < LEVELS[lvl]["loss"]
            lat = 1 + int(rng() * LEVELS[lvl]["lat"])
            st["events"].append(["send", t, i, to, p, card, lat, lost, wrong])
            if not lost:
                st["inbox"].append([t + lat, to, p, card])
    for m in [m for m in st["inbox"] if m[1] == HUMAN and m[0] <= t]:           # what reached the human by now
        st["votes"][HUMAN][m[2]][m[3]] += 1
        st["inbox"].remove(m)


def human_act(st, action):
    t, rng, lv = st["tick"], st["rng"], st["levels"]
    kind = action[0]
    if kind == "send":
        _, to, p, card = action
        if not (0 <= to < 4 and 0 <= p < 3 and 0 <= card < 16):
            raise ValueError("bad send")
        lvl = max(lv[HUMAN], lv[to])
        lost = rng() * 100 < LEVELS[lvl]["loss"]
        lat = 1 + int(rng() * LEVELS[lvl]["lat"])
        st["events"].append(["send", t, HUMAN, to, p, card, lat, lost, False])
        if not lost:
            st["inbox"].append([t + lat, to, p, card])
    elif kind == "answer":
        tri = list(action[1:4])
        if st["out"][HUMAN] or len(set(tri)) != 3 or any(not 0 <= c < 16 for c in tri):
            raise ValueError("bad answer")
        gs = seat(tri)
        st["out"][HUMAN] = True
        st["events"].append(["guess", t, HUMAN, gs, gs == st["target"]])
        if gs == st["target"]:
            st["done"], st["winner"] = True, HUMAN
            return
    elif kind != "wait":
        raise ValueError("bad action")
    if t >= MAX_TICKS:
        st["done"] = True


def play(seed, levels, script):
    st = new(seed, levels)
    cpu_phase(st)
    i = 0
    while not st["done"]:
        a = script[i] if i < len(script) else ["wait"]
        i += 1
        human_act(st, a)
        if st["done"]:
            break
        cpu_phase(st)
    return {"pedestal": st["ped"], "target": st["target"], "events": st["events"], "winner": st["winner"], "ticks": st["tick"], "human_votes": st["votes"][HUMAN]}


def policy_run(seed, levels, helper):
    """A simple stand-in for a human: answer as soon as all three positions are believed; the helper also shares what it believes with the characters in turn."""
    st = new(seed, levels)
    cpu_phase(st)
    while not st["done"]:
        bs = [belief(st, HUMAN, p) for p in range(3)]
        if not st["out"][HUMAN] and all(b[0] >= 0 for b in bs) and len({b[0] for b in bs}) == 3:
            human_act(st, ["answer"] + [b[0] for b in bs])
        else:
            known = [p for p in range(3) if bs[p][0] >= 0]
            if helper and known:
                p = known[st["tick"] % len(known)]
                human_act(st, ["send", st["tick"] % 4, p, bs[p][0]])
            else:
                human_act(st, ["wait"])
        if st["done"]:
            break
        cpu_phase(st)
    return st["winner"], st["tick"]


def human_stats(cpu_level, human_level, helper, seeds=range(200)):
    wins = draws = 0
    ticks = 0
    for s in seeds:
        w, t = policy_run(s, [cpu_level] * 4 + [human_level], helper)
        wins += w == HUMAN
        draws += w == -1
        ticks += t
    n = len(list(seeds))
    return {"games": n, "human_win_rate": round(wins / n, 3), "draw_rate": round(draws / n, 3), "mean_ticks": round(ticks / n, 2)}


if __name__ == "__main__":
    for hl in (1, 2, 3, 4):
        print("human level", hl, "silent", human_stats(2, hl, False), "helper", human_stats(2, hl, True))
