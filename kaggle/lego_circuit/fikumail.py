"""fikumail/1: a signed message between two parties A and B that carries a FIKU placement, and either a line (セリフ) or one allow-listed command. Structure only: no mail is sent or read.

Mail is just a transport. A message is acted on only if its sigma2 signature verifies against a key registered for the sender, its nonce is new and its time is in the window; a command is
never executed here, `Inbox.accept` returns it as data and the caller decides. Commands come from a fixed allow-list with typed, range-checked arguments (no shell, no eval, no free text):
  hologram.map [years 1..400]   kit.qubits [3|4]   metal.show [symbol from metaltable]   fiku.place [ax, ay, bx, by, each 0..255]
Lines are printable text of at most 120 characters. Templates may use only the slots {fiku} {pos_a} {pos_b} {metal} {ly}; anything else is refused before rendering.
E-mail addresses never enter a message or the repository: each party's address stays in a private local file or environment variable, and only a keyed handle (`address_handle`) is used to match mail to a party.
Game positions come from the query of game URL A and B (x and y, integers 0..255); the URL is parsed, never fetched. The FIKU shape from two positions is LINE, or KNOT (the "crossing" shape) when they are within 8 cells.
"""
import hashlib
import hmac
import json
import re
import secrets
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metaltable as MT  # noqa: E402

FORMAT, DOMAIN = "fikumail/1", b"fikumail/1 sigma2\x00"
BODY_KEYS = {"format", "frm", "to", "kind", "fiku", "text", "cmd", "nonce", "iat"}
SLOTS = {"fiku", "pos_a", "pos_b", "metal", "ly"}
MAX_TEXT, WINDOW = 120, 900


class MailError(ValueError):
    pass


def canon(o) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def address_handle(secret: bytes, address: str) -> str:
    """Keyed handle for matching mail to a party without storing the address: mh1- + 16 hex of HMAC(secret, lower-cased address)."""
    if len(secret) < 16 or "@" not in address:
        raise MailError("need a 128-bit secret and an address")
    return "mh1-" + hmac.new(secret, address.strip().lower().encode(), hashlib.sha256).hexdigest()[:16]


def position_from_url(url: str) -> list[int]:
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise MailError("game URL must be http(s)")
    q = parse_qs(u.query)
    try:
        xy = [int(q["x"][0]), int(q["y"][0])]
    except (KeyError, ValueError, IndexError):
        raise MailError("game URL needs integer x and y in its query") from None
    if not all(0 <= v <= 255 for v in xy):
        raise MailError("x and y must be 0..255")
    return xy


def fiku_of(a: list[int], b: list[int]) -> dict:
    d = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
    return {"shape": "KNOT" if d <= 8 else "LINE", "a": a, "b": b}


def _int(x, lo, hi) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and lo <= x <= hi


def _pt(p) -> bool:
    return isinstance(p, list) and len(p) == 2 and all(_int(v, 0, 255) for v in p)


COMMANDS = {
    "hologram.map": lambda a: len(a) == 1 and _int(a[0], 1, 400),
    "kit.qubits": lambda a: len(a) == 1 and a[0] in (3, 4) and _int(a[0], 3, 4),
    "metal.show": lambda a: len(a) == 1 and isinstance(a[0], str) and a[0] in MT.BY_SYMBOL,
    "fiku.place": lambda a: len(a) == 4 and all(_int(v, 0, 255) for v in a),
}


def validate(c) -> dict:
    if not isinstance(c, dict) or not (BODY_KEYS <= set(c) <= BODY_KEYS | {"sigma"}):
        raise MailError("message must have exactly: " + ", ".join(sorted(BODY_KEYS)) + " (+ sigma)")
    if c["format"] != FORMAT or c["frm"] not in ("A", "B") or c["to"] not in ("A", "B") or c["frm"] == c["to"] or c["kind"] not in ("line", "command"):
        raise MailError("bad format, parties or kind")
    f = c["fiku"]
    if not (isinstance(f, dict) and set(f) == {"shape", "a", "b"} and f["shape"] in ("LINE", "KNOT") and _pt(f["a"]) and _pt(f["b"]) and f == fiku_of(f["a"], f["b"])):
        raise MailError("fiku does not follow from its two positions")
    if c["kind"] == "line":
        t = c["text"]
        if c["cmd"] is not None or not (isinstance(t, str) and 0 < len(t) <= MAX_TEXT and t.isprintable()):
            raise MailError(f"a line needs printable text of at most {MAX_TEXT} characters and no command")
    else:
        m = c["cmd"]
        if c["text"] is not None or not (isinstance(m, dict) and set(m) == {"name", "args"} and m["name"] in COMMANDS and isinstance(m["args"], list) and COMMANDS[m["name"]](m["args"])):
            raise MailError("a command needs an allow-listed name with valid arguments and no text")
    if not (isinstance(c["nonce"], str) and re.fullmatch(r"[0-9a-f]{16}", c["nonce"]) and _int(c["iat"], 1, 10**11)):
        raise MailError("bad nonce or time")
    return c


def render(template: str, ctx: dict) -> str:
    """Fill {slot}s from ctx. Only the five known slots are allowed; the result is checked like any line."""
    found = re.findall(r"\{([^{}]*)\}", template)
    if any(s not in SLOTS for s in found) or re.sub(r"\{[^{}]*\}", "", template).count("{") or "}" in re.sub(r"\{[^{}]*\}", "", template):
        raise MailError("template may only use the slots " + ", ".join(sorted(SLOTS)))
    out = re.sub(r"\{([^{}]*)\}", lambda m: str(ctx[m.group(1)]), template)
    if not (0 < len(out) <= MAX_TEXT and out.isprintable()):
        raise MailError("rendered line is empty, too long or not printable")
    return out


def make_line(frm: str, to: str, a, b, text: str, iat: int, nonce: str | None = None) -> dict:
    return validate({"format": FORMAT, "frm": frm, "to": to, "kind": "line", "fiku": fiku_of(a, b), "text": text, "cmd": None, "nonce": nonce or secrets.token_hex(8), "iat": iat})


def make_command(frm: str, to: str, a, b, name: str, args: list, iat: int, nonce: str | None = None) -> dict:
    return validate({"format": FORMAT, "frm": frm, "to": to, "kind": "command", "fiku": fiku_of(a, b), "text": None, "cmd": {"name": name, "args": args}, "nonce": nonce or secrets.token_hex(8), "iat": iat})


def sign(c: dict, key) -> dict:
    from ppc_sdk import sigma2
    body = {k: v for k, v in validate(c).items() if k != "sigma"}
    return dict(body, sigma=f"{sigma2.PREFIX}:{sigma2._b64(key.public)}:{sigma2._b64(sigma2.sign_bytes(key, DOMAIN + canon(body)))}")


class Inbox:
    """One party's inbox: sender key ids by label, a time window and a nonce set. `accept` returns the message data; it runs nothing."""

    def __init__(self, trusted: dict[str, set[str]], clock, window: int = WINDOW):
        self.trusted, self.clock, self.window, self.seen = trusted, clock, window, set()

    def accept(self, c: dict) -> dict:
        from ppc_sdk import sigma2
        validate(c)
        try:
            pub, sig = sigma2.parse(c.get("sigma"))
        except ValueError as e:
            raise MailError(str(e)) from None
        body = {k: v for k, v in c.items() if k != "sigma"}
        if not sigma2.verify_bytes(pub, sig, DOMAIN + canon(body)):
            raise MailError("signature does not match this message")
        if sigma2.key_id(pub) not in self.trusted.get(c["frm"], set()):
            raise MailError("sender key is not registered for this party")
        if abs(int(self.clock()) - c["iat"]) > self.window:
            raise MailError("message is outside the time window")
        k = (c["frm"], c["nonce"])
        if k in self.seen:
            raise MailError("nonce already used")
        self.seen.add(k)
        return body


def dispatch(msg: dict, kit) -> dict:
    """Apply an accepted command to a BikeKit and return data (the only place a command takes effect; it only reaches the kit, the metal table and arithmetic)."""
    import bikekit as BK
    if msg["kind"] == "line":
        return {"say": msg["text"], "fiku": msg["fiku"]}
    name, args = msg["cmd"]["name"], msg["cmd"]["args"]
    if name == "hologram.map":
        return {"rings": BK.holo_map(kit, args[0], max(1, args[0] // 8))}
    if name == "kit.qubits":
        return {"qubits": kit.set_qubits(args[0])}
    if name == "metal.show":
        m = MT.BY_SYMBOL[args[0]]
        return {"metal": {"symbol": m[0], "name": m[1], "z": m[2], "group": m[3], "cell": list(MT.sigma_cell(m[2]))}}
    return {"fiku": fiku_of(args[0:2], args[2:4])}
