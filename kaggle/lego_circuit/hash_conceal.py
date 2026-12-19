"""Hash concealment study: can a bare hash of a small-label field hide the label?

Uses the label set from the public design notes (4 colour letters, 8 sub-notes, an 8x5 grid). Toy data, no secrets. Three schemes:
  plain      sha256(label)                         -> inverted by a dictionary of every possible label
  keyed      HMAC(key, game|cell|nonce|label)      -> hides the label from anyone WITHOUT the key; whoever holds the key can still test all guesses
  commit     sha256(domain|label|r), r = 128 random bits kept by the player -> hides the label even from a verifier with unlimited guesses
                                                      (until r is revealed); binding because sha256 collisions are not findable
Nothing here is encryption; all primitives are classical.
"""
import hashlib
import hmac
import math
import secrets
import time

COLORS = {"S": ("SWEET", ("FLOWERY", "FRUITY")), "R": ("SOUR", ("CITRUS", "DAIRY")),
          "B": ("BITTER", ("NUTTY", "VEGETAL")), "P": ("SPICY", ("WARM", "SHARP"))}
GRID_X, GRID_Y = 8, 5
DOMAIN = b"hashconceal/1 commit\x00"


def labels() -> list[str]:
    out = []
    for name, subs in COLORS.values():
        out += [name, *subs]
    return out


def cells() -> list[str]:
    return [f"G_{x}_{y}" for x in range(GRID_X) for y in range(GRID_Y)]


def plain(label: str) -> str:
    return hashlib.sha256(label.encode()).hexdigest()


def invert_plain(digest: str, space=None) -> list[str]:
    """Every label whose bare hash matches. The attacker needs no key."""
    return [l for l in (space or labels()) if plain(l) == digest]


def keyed(key: bytes, game: str, cell: str, nonce: str, label: str) -> str:
    return hmac.new(key, f"{game}|{cell}|{nonce}|{label}".encode(), hashlib.sha256).hexdigest()


def keyed_check(key: bytes, game: str, cell: str, nonce: str, tag: str, space=None) -> list[str]:
    """What a verifier holding the key can do: test every candidate. This is why a verifier that can check a label can also guess it."""
    return [l for l in (space or labels()) if hmac.compare_digest(keyed(key, game, cell, nonce, l), tag)]


def commit(label: str, r: bytes | None = None) -> tuple[str, bytes]:
    r = r if r is not None else secrets.token_bytes(16)
    if len(r) < 16:
        raise ValueError("blinder must be at least 128 bits")
    return hashlib.sha256(DOMAIN + len(label.encode()).to_bytes(2, "big") + label.encode() + r).hexdigest(), r


def open_commit(c: str, label: str, r: bytes) -> bool:
    return hmac.compare_digest(commit(label, r)[0], c)


def entropy_bits(space_size: int) -> float:
    return math.log2(space_size)


def measure(n: int = 200_000) -> dict:
    """Measured sha256 rate of this machine (one Python thread) and what it means for the search spaces."""
    t = time.perf_counter()
    for i in range(n):
        hashlib.sha256(b"x%d" % i).digest()
    rate = n / (time.perf_counter() - t)
    sp = {"labels": len(labels()), "label x cell": len(labels()) * len(cells())}
    return {"hashes_per_second": rate, "spaces": {k: {"size": v, "bits": round(entropy_bits(v), 2), "seconds": v / rate} for k, v in sp.items()},
            "salt_bits_to_resist_one_hour": round(math.log2(3600 * rate * len(labels())), 1)}
