"""SHELL ARCHITECT // THE GREAT LEVIATHAN: the five-action state machine for the dorsal sockets (design data, pure functions).

Three dorsal sockets take framework bubbles shaped as Platonic solids (the solid stands for a channel theme: see channels.json).
Actions: COMPILE, DEPLOY, MORPH, SYNC, EMERGE. State is a plain dict; every function returns a new dict or raises ActionRefused.
Nothing here calls the network or a model; it only encodes which action is allowed when.
"""
import copy
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SOCKETS = 3
ACTIONS = ["COMPILE", "DEPLOY", "MORPH", "SYNC", "EMERGE"]
SOCKET_STATES = ["EMPTY", "CONNECTED"]
POLYHEDRA = {"tetrahedron": 4, "cube": 6, "octahedron": 8, "dodecahedron": 12, "icosahedron": 20}   # face counts (geometry)
STAGES = ["IDLE", "COMPILED", "DEPLOYED", "SYNCED", "EMERGED"]


class ActionRefused(ValueError):
    pass


def new_state():
    return {"sockets": [None] * SOCKETS, "stage": "IDLE", "channel": None, "bpm": None}


def connect(state, socket, polyhedron):
    if polyhedron not in POLYHEDRA:
        raise ActionRefused("unknown polyhedron %r" % polyhedron)
    if not 0 <= socket < SOCKETS:
        raise ActionRefused("socket must be 0..%d" % (SOCKETS - 1))
    s = copy.deepcopy(state)
    s["sockets"][socket] = polyhedron
    s["stage"] = "IDLE"                      # a changed socket needs compiling again
    return s


def apply(state, action, door_state=None, channel=None, bpm=None, polyhedron=None, socket=0):
    """door_state is the ChannelDoorState of the channel being tuned (needed by DEPLOY and EMERGE)."""
    if action not in ACTIONS:
        raise ActionRefused("unknown action %r" % action)
    s = copy.deepcopy(state)
    st = s["stage"]
    if action == "COMPILE":
        if not any(s["sockets"]):
            raise ActionRefused("COMPILE needs at least one connected bubble")
        s["stage"] = "COMPILED"
    elif action == "DEPLOY":
        if st != "COMPILED":
            raise ActionRefused("DEPLOY needs a compiled shell")
        if channel is None or not 1 <= channel <= 19:
            raise ActionRefused("DEPLOY needs a channel 1..19")
        if door_state in ("NO_ENTRY", "ZZZ"):
            raise ActionRefused("channel %d is %s" % (channel, door_state))
        s["stage"], s["channel"] = "DEPLOYED", channel
    elif action == "MORPH":
        if not s["sockets"][socket if 0 <= socket < SOCKETS else 0]:
            raise ActionRefused("MORPH needs a connected bubble in that socket")
        if polyhedron not in POLYHEDRA:
            raise ActionRefused("MORPH needs a target polyhedron")
        s["sockets"][socket] = polyhedron
        s["stage"], s["channel"] = "IDLE", None   # morphing invalidates compile and deploy
    elif action == "SYNC":
        if st != "DEPLOYED":
            raise ActionRefused("SYNC needs a deployed shell")
        if bpm is None or not 90 <= bpm <= 140:
            raise ActionRefused("SYNC needs the beat's BPM (90..140)")
        s["stage"], s["bpm"] = "SYNCED", bpm
    elif action == "EMERGE":
        if st != "SYNCED":
            raise ActionRefused("EMERGE needs a synced shell")
        if door_state != "AVAILABLE":
            raise ActionRefused("EMERGE needs the channel door to be AVAILABLE (now %s)" % door_state)
        s["stage"] = "EMERGED"
    return s


def definitions():
    """The block stored in unity_webgl_coords.json."""
    return {
        "dorsal_sockets": SOCKETS, "socket_states": SOCKET_STATES, "polyhedra": POLYHEDRA, "stages": STAGES,
        "actions": {
            "COMPILE": {"requires": "at least one connected bubble", "sets_stage": "COMPILED"},
            "DEPLOY": {"requires": "stage COMPILED and a channel 1..19 whose door is not NO_ENTRY or ZZZ", "sets_stage": "DEPLOYED"},
            "MORPH": {"requires": "a connected bubble and a target polyhedron", "sets_stage": "IDLE (compile again)"},
            "SYNC": {"requires": "stage DEPLOYED and the beat's BPM (90..140)", "sets_stage": "SYNCED"},
            "EMERGE": {"requires": "stage SYNCED and the channel door AVAILABLE", "sets_stage": "EMERGED"}},
        "note": "design data (仮); the 5 solids' face counts are geometry, everything else is a proposal"}


def channels():
    return json.load(open(HERE / "channels.json", encoding="utf-8"))
