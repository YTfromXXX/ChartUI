"""`.vdna` — a proposed "punch card" for video/hologram scenes (prototype codec, not wired into cure_oracle).

Same spirit as `cure_oracle/hdna.py` (`.hdna`, the music card): the file stores a *structural description*, never pixels or audio samples.
A scene is replayed by re-drawing it from the description, so a camera feed is never stored.

Layout (big-endian): magic b"VDNA" | version u8 (=1) | flags u8 (=0) | chunks... | CRC-32 of everything before it
Chunk: tag (4 bytes) | length u16 | payload.   Required chunks, in this order:
  HEAD  bpm u16 | cord_count u8 | cut_count u8 | seed u32
  KNOT  per cord: letter u8 (A-F) | value u16 (0..9999, the quipu number on that cord)       (at most 6 cords)
  CUTS  per event: bar u16 | loops_cut u8 (1 or 2) | retied_mask u8 (bit k = cord k re-tied)
  RHYT  count u8 | per point: beat u16 | y i8 (permanent Y axis -1..+1 scaled to -100..+100)
Unknown chunk tags are refused, so nothing else (frames, audio, a face) can be smuggled in.
"""
from __future__ import annotations

import struct
import zlib

MAGIC, VERSION = b"VDNA", 1
MAX_CORDS, MAX_VALUE, MAX_CUTS, MAX_POINTS = 6, 9999, 64, 255
LETTERS = "ABCDEF"
TAGS = (b"HEAD", b"KNOT", b"CUTS", b"RHYT")


class VdnaError(ValueError):
    pass


def _chunk(tag: bytes, payload: bytes) -> bytes:
    if len(payload) > 0xFFFF:
        raise VdnaError("chunk too large")
    return tag + struct.pack(">H", len(payload)) + payload


def encode(bpm: int, seed: int, cords: dict[str, int], cuts: list[dict], rhythm: list[tuple[int, float]]) -> bytes:
    if not 30 <= bpm <= 300:
        raise VdnaError("bpm must be 30..300")
    if len(cords) > MAX_CORDS or any(k not in LETTERS or len(k) != 1 for k in cords):
        raise VdnaError("at most 6 cords, named A-F")
    if any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= MAX_VALUE for v in cords.values()):
        raise VdnaError(f"cord values are integers 0..{MAX_VALUE}")
    if len(cuts) > MAX_CUTS or len(rhythm) > MAX_POINTS:
        raise VdnaError("too many cuts or rhythm points")
    if not 0 <= seed < 2 ** 32:
        raise VdnaError("seed must fit u32")
    knot = b"".join(struct.pack(">BH", ord(k), cords[k]) for k in sorted(cords))
    cut = b""
    for c in cuts:
        if c["loops_cut"] not in (1, 2) or not 0 <= c["bar"] < 65536 or not 0 <= c["retied_mask"] < 64:
            raise VdnaError("bad cut event")
        cut += struct.pack(">HBB", c["bar"], c["loops_cut"], c["retied_mask"])
    rhy = struct.pack(">B", len(rhythm))
    for beat, y in rhythm:
        if not 0 <= beat < 65536 or not -1.0 <= y <= 1.0:
            raise VdnaError("rhythm point out of range (beat u16, y in -1..1)")
        rhy += struct.pack(">Hb", beat, round(y * 100))
    body = MAGIC + bytes([VERSION, 0])
    body += _chunk(b"HEAD", struct.pack(">HBBI", bpm, len(cords), len(cuts), seed))
    body += _chunk(b"KNOT", knot) + _chunk(b"CUTS", cut) + _chunk(b"RHYT", rhy)
    return body + struct.pack(">I", zlib.crc32(body))


def decode(raw: bytes) -> dict:
    if len(raw) < 10 or raw[:4] != MAGIC:
        raise VdnaError("not a VDNA file")
    if struct.unpack(">I", raw[-4:])[0] != zlib.crc32(raw[:-4]):
        raise VdnaError("checksum mismatch")
    if raw[4] != VERSION or raw[5] != 0:
        raise VdnaError("unsupported version or flags")
    pos, end, chunks = 6, len(raw) - 4, {}
    while pos < end:
        if pos + 6 > end:
            raise VdnaError("truncated chunk header")
        tag, (n,) = raw[pos:pos + 4], struct.unpack(">H", raw[pos + 4:pos + 6])
        if tag not in TAGS or tag in chunks:
            raise VdnaError(f"unknown or repeated chunk {tag!r}")
        if pos + 6 + n > end:
            raise VdnaError("chunk runs past the end")
        chunks[tag] = raw[pos + 6:pos + 6 + n]
        pos += 6 + n
    if list(chunks) != list(TAGS):
        raise VdnaError("required chunks missing or out of order")
    bpm, n_cords, n_cuts, seed = struct.unpack(">HBBI", chunks[b"HEAD"])
    if len(chunks[b"KNOT"]) != 3 * n_cords or n_cords > MAX_CORDS or len(chunks[b"CUTS"]) != 4 * n_cuts:
        raise VdnaError("chunk sizes disagree with HEAD")
    cords = {}
    for i in range(n_cords):
        letter, value = struct.unpack(">BH", chunks[b"KNOT"][3 * i:3 * i + 3])
        if chr(letter) not in LETTERS or value > MAX_VALUE:
            raise VdnaError("bad cord")
        cords[chr(letter)] = value
    cuts = []
    for i in range(n_cuts):
        bar, loops, mask = struct.unpack(">HBB", chunks[b"CUTS"][4 * i:4 * i + 4])
        if loops not in (1, 2) or mask >= 64:
            raise VdnaError("bad cut event")
        cuts.append({"bar": bar, "loops_cut": loops, "retied_mask": mask})
    r = chunks[b"RHYT"]
    if not r or len(r) != 1 + 3 * r[0]:
        raise VdnaError("bad rhythm chunk")
    rhythm = [(b, y / 100) for b, y in (struct.unpack(">Hb", r[1 + 3 * i:4 + 3 * i]) for i in range(r[0]))]
    return {"bpm": bpm, "seed": seed, "cords": cords, "cuts": cuts, "rhythm": rhythm}
