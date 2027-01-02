"""BcrnFile: the in-game card BCRN_File, its SHA-356 fingerprint container, and a small in-game ledger. Standard library only, offline.

BCRN_File is a card that exists only inside the game. Its values are game points: points are not money, cannot be withdrawn and cannot be traded outside the game. It is not a token or a crypto-asset, it is not sold or listed anywhere, and nothing here keeps any price up. There is no network, no file writing and no key in this module.

SHA-350 and SHA-356 are project-only names, not standards and not security claims (for real integrity use SHA-256 or SHA3-256):
- sha_n(data, n): SHAKE256 of b"SHA-<n>\\0" + data, truncated to n bits (the length is part of the input).
- The SHA-356 container holds the 350-bit fingerprint in its upper 350 bits and a 6-bit check tag in its lower 6 bits (350 + 6 = 356 bits = 89 hexadecimal digits). The tag is a typo catcher (it misses about 1 in 64 random changes), not a security feature.

Names follow this folder: snake_case modules and functions, UPPER_CASE constants, LABEL and PROVISIONAL marks. The owner's game meters DAY_CANDY and Section_Candy are called day_meter and section_meter here so that they are not mistaken for candy.py (CandyMode, a provider route): they count in-game actions and are not prices or trading signals.
"""
import hashlib
import re

FORMAT = "bcrn-file/1"
DIGEST_BITS = 350
TAG_BITS = 6
CONTAINER_BITS = DIGEST_BITS + TAG_BITS
HEX_DIGITS = CONTAINER_BITS // 4                      # 356 / 4 = 89 exactly
OWNERS = ("紅", "藍", "灰", "朱")
LABEL = "[game only / not money / PROVISIONAL]"
FIELDS = ("format", "number", "name", "density", "owner", "points", "fingerprint356", "isProvisional", "label")
MAX_POINTS = 1_000_000
BURN_DIVISOR = 100                                    # the public fixed rule: one hundredth of the points spent in a day leaves the game
_HEX356 = re.compile(r"^[0-9a-f]{%d}$" % HEX_DIGITS)


def sha_n(data, n):
    """An n-bit digest of data for any 1 <= n <= 512 (SHAKE256 of b'SHA-<n>' + 0x00 + data, truncated). A project-only name, not a NIST standard."""
    if not isinstance(data, (bytes, bytearray)) or not 1 <= n <= 512:
        raise ValueError("data must be bytes and n must be 1..512")
    nbytes = (n + 7) // 8
    raw = hashlib.shake_256(b"SHA-%d\x00" % n + bytes(data)).digest(nbytes)
    return int.from_bytes(raw, "big") >> (8 * nbytes - n)


def fingerprint_350(data):
    return sha_n(data, DIGEST_BITS)


def _tag(fp350):
    return sha_n(b"SHA-356-tag\x00" + fp350.to_bytes(44, "big"), TAG_BITS)


def pack_356(fp350):
    """Store a 350-bit fingerprint in a 356-bit container: (fingerprint << 6) | tag."""
    if not isinstance(fp350, int) or not 0 <= fp350 < 2 ** DIGEST_BITS:
        raise ValueError("a 350-bit fingerprint is required")
    return (fp350 << TAG_BITS) | _tag(fp350)


def unpack_356(value):
    if not isinstance(value, int) or not 0 <= value < 2 ** CONTAINER_BITS:
        raise ValueError("a 356-bit container is required")
    return value >> TAG_BITS, value & (2 ** TAG_BITS - 1)


def verify_356(value):
    """True when the container's tag matches its fingerprint (a typo check)."""
    fp, tag = unpack_356(value)
    return tag == _tag(fp)


def to_hex_356(value):
    unpack_356(value)
    return format(value, "0%dx" % HEX_DIGITS)


def from_hex_356(text):
    if not isinstance(text, str) or not _HEX356.match(text):
        raise ValueError("89 lower-case hexadecimal digits are required")
    return int(text, 16)


def make_file(number, name, owner, density, points, payload):
    """A BCRN_File card whose fingerprint is the SHA-356 container of payload's SHA-350."""
    card = {"format": FORMAT, "number": number, "name": name, "density": density, "owner": owner, "points": points,
            "fingerprint356": to_hex_356(pack_356(fingerprint_350(bytes(payload)))), "isProvisional": True, "label": LABEL}
    problems = validate_file(card)
    if problems:
        raise ValueError("; ".join(problems))
    return card


def validate_file(card):
    """A list of problems (empty when the card is valid). The schema is strict: a field that is not listed, such as a price, an amount of money or a wallet, is refused."""
    if not isinstance(card, dict):
        return ["not a dict"]
    out = []
    extra, missing = set(card) - set(FIELDS), set(FIELDS) - set(card)
    if extra:
        out.append("unknown field(s): " + ", ".join(sorted(map(str, extra))))
    if missing:
        out.append("missing field(s): " + ", ".join(sorted(missing)))
    if out:
        return out
    intlike = lambda v: isinstance(v, int) and not isinstance(v, bool)
    if card["format"] != FORMAT:
        out.append("format")
    if not (intlike(card["number"]) and 1 <= card["number"] <= 9):
        out.append("number must be 1..9")
    if not (isinstance(card["name"], str) and 1 <= len(card["name"]) <= 30):
        out.append("name must be 1..30 characters")
    if not (intlike(card["density"]) and 0 <= card["density"] <= 100):
        out.append("density must be 0..100")
    if card["owner"] not in OWNERS:
        out.append("owner must be one of the four fairies")
    if not (intlike(card["points"]) and 0 <= card["points"] <= MAX_POINTS):
        out.append("points must be 0..%d" % MAX_POINTS)
    try:
        if not verify_356(from_hex_356(card["fingerprint356"])):
            out.append("fingerprint tag does not match")
    except ValueError:
        out.append("fingerprint356 must be 89 lower-case hexadecimal digits")
    if card["isProvisional"] is not True:
        out.append("isProvisional must be True")
    if card["label"] != LABEL:
        out.append("label")
    return out


def matches_payload(card, payload):
    """True when the card is valid and its fingerprint is the container of the payload's SHA-350 (tamper detection)."""
    return not validate_file(card) and from_hex_356(card["fingerprint356"]) == pack_356(fingerprint_350(bytes(payload)))


def burn_points(spent):
    """The public fixed burn rule: one hundredth of the points spent in a day (rounded down). Nobody operates it to hold a price."""
    if not (isinstance(spent, int) and not isinstance(spent, bool) and spent >= 0):
        raise ValueError("spent must be a non-negative int")
    return spent // BURN_DIVISOR


class Ledger:
    """Which fairy holds how many cards, the points burned so far, and the two in-game meters. There is no method that turns anything into money."""

    def __init__(self, holdings):
        if set(holdings) != set(OWNERS) or any(not (isinstance(v, int) and not isinstance(v, bool) and v >= 0) for v in holdings.values()):
            raise ValueError("holdings must give a non-negative whole number for each of the four fairies")
        self.holdings = dict(holdings)
        self.burned_total = 0
        self.day_meter = []
        self.section_meter = []

    def total(self):
        return sum(self.holdings.values())

    def transfer(self, src, dst, n):
        if src not in OWNERS or dst not in OWNERS or src == dst or not (isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= self.holdings[src]):
            raise ValueError("a transfer is between two different fairies and at most what the giver holds")
        self.holdings[src] -= n
        self.holdings[dst] += n

    def end_of_day(self, spent, day_actions, section_actions):
        """Close a day: burn by the fixed rule and record the meters (section_actions counts every action of the day, so it is at least day_actions)."""
        if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in (day_actions, section_actions)) or section_actions < day_actions:
            raise ValueError("meters are whole numbers and section_actions >= day_actions")
        burned = burn_points(spent)
        self.burned_total += burned
        self.day_meter.append(day_actions)
        self.section_meter.append(section_actions)
        return {"burned": burned, "burned_total": self.burned_total, "label": LABEL}
