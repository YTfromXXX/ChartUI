"""Four-form field layouts (4形態フィールド).

Each field is engine-neutral scene data: metres, Z up, origin at the field's
south-west corner. The same data drives the PinkPop canvas preview
(desktop/ppc/fields.html) and can later be exported to glTF for an engine
or for a publisher's official mod tooling. Nothing here reads or writes game
files, so a launcher's file-integrity check is unaffected.

Primitive kinds
    box    {x, y, z, w, d, h}                  solid, drawn as wireframe + fill
    path   {points: [[x,y,z],...], flow}       pipe / cable / route; flow animates
    area   {points: [[x,y],...], z}            flat polygon at height z (zone, buffer)
    load   {x, y, z, dir}                      animated load arrow (dir: down|east)
    heat   {x, y, z}                           animated heat plume
Style is one of: frame, accent (#FF69B4), qpu (#00c8c0), gold (#f5c518), muted.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Iterable

STYLES = ("frame", "accent", "qpu", "gold", "muted")
KINDS = ("box", "path", "area", "load", "heat")


@dataclass(frozen=True)
class Prim:
    kind: str
    style: str = "frame"
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    w: float = 0.0
    d: float = 0.0
    h: float = 0.0
    points: tuple = ()
    flow: float = 0.0          # m/s along a path; 0 = static
    dashed: bool = False
    dir: str = ""
    tag: str = ""              # gameplay hook name, e.g. "roof_deck"

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"unknown primitive kind {self.kind!r}")
        if self.style not in STYLES:
            raise ValueError(f"unknown style {self.style!r}")

    def to_dict(self) -> dict:
        d = {k: v for k, v in asdict(self).items() if v not in (0.0, "", (), False)}
        d["kind"] = self.kind
        if self.points:
            d["points"] = [list(p) for p in self.points]
        return d


@dataclass(frozen=True)
class Field:
    field_id: str
    form: str                   # "A".."D"
    discipline_ja: str
    title_ja: str
    task_ja: str
    size: tuple[float, float]   # width (x), depth (y) in metres
    prims: tuple[Prim, ...] = field(default_factory=tuple)

    def bounds_ok(self) -> bool:
        w, d = self.size
        for p in self.prims:
            pts = list(p.points) or [(p.x, p.y), (p.x + p.w, p.y + p.d)]
            for pt in pts:
                if not (-0.01 <= pt[0] <= w + 0.01 and -0.01 <= pt[1] <= d + 0.01):
                    return False
        return True

    def to_dict(self) -> dict:
        return {"id": self.field_id, "form": self.form, "discipline": self.discipline_ja,
                "title": self.title_ja, "task": self.task_ja, "size": list(self.size),
                "prims": [p.to_dict() for p in self.prims]}


def _box(x, y, z, w, d, h, style="frame", tag=""):
    return Prim("box", style, x, y, z, w, d, h, tag=tag)


def _path(points: Iterable, style="frame", flow=0.0, dashed=False, tag=""):
    return Prim("path", style, points=tuple(tuple(p) for p in points), flow=flow, dashed=dashed, tag=tag)


# ── (A) structural: two-storey steel frame, roof deck ────────────────────────

def structural() -> Field:
    bay, storey, nx, ny = 6.0, 4.0, 3, 2
    prims: list[Prim] = []
    xs = [i * bay for i in range(nx + 1)]
    ys = [j * bay for j in range(ny + 1)]
    for x in xs:
        for y in ys:
            prims.append(_path([(x, y, 0), (x, y, 2 * storey)], tag="column"))
    for lvl in (storey, 2 * storey):
        for y in ys:
            prims.append(_path([(xs[0], y, lvl), (xs[-1], y, lvl)], tag="beam"))
        for x in xs:
            prims.append(_path([(x, ys[0], lvl), (x, ys[-1], lvl)], tag="beam"))
    for j in range(ny):                          # X-bracing on the east face
        y0, y1 = ys[j], ys[j + 1]
        for k in range(2):
            z0, z1 = k * storey, (k + 1) * storey
            prims.append(_path([(xs[-1], y0, z0), (xs[-1], y1, z1)], "muted", tag="brace"))
            prims.append(_path([(xs[-1], y1, z0), (xs[-1], y0, z1)], "muted", tag="brace"))
    roof = 2 * storey
    for k in range(1, 18):                       # steel deck ribs
        x = k * xs[-1] / 18
        prims.append(_path([(x, 0, roof), (x, ys[-1], roof)], "muted"))
    # roof-deck design zone (snow-drift area next to the parapet)
    prims.append(Prim("area", "accent", z=roof, points=((bay, bay * 0.4), (2 * bay, bay * 0.4),
                                                (2 * bay, bay * 1.4), (bay, bay * 1.4)), tag="roof_deck"))
    for k in range(5):                           # joists in the zone
        y = bay * 0.4 + k * bay * 0.25
        prims.append(_path([(bay, y, roof - 0.6), (2 * bay, y, roof - 0.6)], "accent", tag="joist"))
    for x in (bay * 1.2, bay * 1.5, bay * 1.8):  # gravity / snow loads
        prims.append(Prim("load", "accent", x=x, y=bay * 0.9, z=roof + 3, dir="down", tag="snow_load"))
    prims.append(Prim("load", "qpu", x=0, y=bay, z=storey * 1.5, dir="east", tag="lateral_load"))
    return Field("structural", "A", "構造", "構造フレーム",
                 "重力と水平力を受けるフレームを設計する（屋根デッキ）", (xs[-1], ys[-1]), tuple(prims))


# ── (B) civil: campus site with wetland buffer and utility routes ────────────

def civil() -> Field:
    W, D = 60.0, 40.0
    prims: list[Prim] = []
    for x in range(0, int(W) + 1, 5):
        prims.append(_path([(x, 0, 0), (x, D, 0)], "muted"))
    for y in range(0, int(D) + 1, 5):
        prims.append(_path([(0, y, 0), (W, y, 0)], "muted"))
    prims.append(Prim("area", "qpu", points=((8, 14), (26, 14), (26, 32), (8, 32)), tag="wetland"))
    prims.append(_path([(5, 11, 0), (29, 11, 0), (29, 35, 0), (5, 35, 0), (5, 11, 0)],
                       "accent", dashed=True, tag="wetland_buffer"))
    prims.append(_box(34, 22, 0, 18, 8, 4, tag="building_north"))
    prims.append(_box(30, 6, 0, 16, 8, 4, tag="building_south"))
    prims.append(_box(39, 26, 4, 2, 2, 1, "muted"))      # rooftop units
    prims.append(_box(34, 9, 4, 2, 2, 1, "muted"))
    prims.append(_path([(2, 38, 0), (2, 3, 0), (33, 3, 0), (33, 6, 0)], "accent", flow=3, tag="water_main"))
    prims.append(_path([(2, 18, 0), (31, 18, 0), (31, 22, 0), (34, 22, 0)], "accent", flow=3, tag="water_branch"))
    prims.append(_path([(58, 38, 0), (58, 14, 0), (46, 14, 0)], "gold", flow=4, tag="power_feed"))
    for i, (cx, cy) in enumerate(((50, 34), (50, 4))):    # grading contours
        for r in (2.0, 3.5):
            prims.append(_path([(cx - r, cy, 0), (cx, cy - r * .6, 0), (cx + r, cy, 0),
                                (cx, cy + r * .6, 0), (cx - r, cy, 0)], "muted", tag=f"grade_{i}"))
    return Field("civil", "B", "土木", "敷地レイアウト",
                 "建物・造成・ユーティリティ経路の敷地計画（湿地バッファ）", (W, D), tuple(prims))


# ── (C) electrical: switchboard room and feeders ─────────────────────────────

def electrical() -> Field:
    W, D, H = 20.0, 10.0, 4.0
    prims: list[Prim] = [
        _path([(0, D, 0), (0, D, H)]), _path([(0, D, H), (W, D, H)]), _path([(W, D, 0), (W, D, H)]),
        _path([(0, 0, 0), (0, D, 0)]), _path([(0, D, 0), (W, D, 0)]),
        _path([(0, 0, 0), (0, 0, H)], "muted"), _path([(0, 0, H), (0, D, H)], "muted"),
    ]
    prims.append(_box(1.0, 7.6, 0, 2.0, 1.4, 2.2, "muted", tag="incomer"))
    for i in range(5):
        prims.append(_box(3.2 + i * 1.1, 7.6, 0, 1.0, 1.4, 2.2, "accent", tag=f"switchboard_{i}"))
    tray = [(3.2, 9.4, 3.4), (18.5, 9.4, 3.4)]
    prims.append(_path(tray, "muted", tag="cable_tray"))
    loads = {"motor": (8.0, 2.5), "transformer": (13.0, 3.0), "panel": (18.5, 6.0)}
    prims.append(_box(7.0, 1.8, 0, 2.0, 1.4, 1.0, tag="load_motor"))
    prims.append(_box(12.0, 2.0, 0, 2.2, 2.0, 2.0, tag="load_transformer"))
    prims.append(_box(18.8, 5.2, 0.8, 0.6, 1.6, 2.0, tag="load_panel"))
    for i, (name, (lx, ly)) in enumerate(loads.items()):
        sx = 3.7 + i * 1.1
        prims.append(_path([(sx, 8.3, 2.2), (sx, 9.4, 3.4), (lx, 9.4, 3.4), (lx, ly, 3.4),
                            (lx, ly, 2.0 if name != "motor" else 1.0)],
                           "gold", flow=2.5, tag=f"feeder_{name}"))
    return Field("electrical", "C", "電気", "配電盤と幹線",
                 "接続負荷に対する配電盤・幹線レイアウトを設計する（低圧ケーブル選定）", (W, D), tuple(prims))


# ── (D) mechanical: cooling loop rejecting rack heat ─────────────────────────

def mechanical() -> Field:
    W, D = 20.0, 12.0
    prims: list[Prim] = []
    racks = []
    for i in range(4):
        x = 8.0 + i * 2.6
        prims.append(_box(x, 4.0, 0, 1.6, 1.2, 2.6, "accent", tag=f"rack_{i}"))
        prims.append(Prim("heat", "accent", x=x + 0.8, y=4.6, z=2.6, tag=f"heat_{i}"))
        racks.append(x)
    prims.append(_box(1.5, 7.0, 0, 3.0, 2.5, 2.4, tag="chiller"))
    prims.append(_path([(3.0, 8.2, 2.4), (3.0, 8.2, 6.0), (6.0, 8.2, 6.0)], "muted", tag="exhaust"))
    prims.append(_box(1.0, 1.5, 0, 2.0, 2.0, 1.2, tag="pump"))
    supply = [(2.0, 3.5, 1.2), (2.0, 3.2, 0.4), (7.2, 3.2, 0.4), (18.6, 3.2, 0.4)]
    ret = [(18.6, 5.8, 2.8), (7.2, 5.8, 2.8), (4.5, 5.8, 2.8), (4.5, 8.2, 2.0)]
    prims.append(_path(supply, "qpu", flow=1.5, tag="supply"))
    prims.append(_path(ret, "accent", flow=1.5, tag="return"))
    prims.append(_path([(1.5, 7.0, 0.6), (2.0, 3.5, 0.6)], "qpu", flow=1.5, tag="chiller_to_pump"))
    for x in racks:
        prims.append(_path([(x + 0.8, 3.2, 0.4), (x + 0.8, 4.0, 0.4)], "qpu", flow=1.0))
        prims.append(_path([(x + 0.8, 5.2, 2.6), (x + 0.8, 5.8, 2.8)], "accent", flow=1.0))
    prims.append(_path([(0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0), (0, 0, 0)], "muted"))
    return Field("mechanical", "D", "機械", "冷却ループ",
                 "施設の熱負荷を排出する冷却ループを設計する（冷却塔LCC）", (W, D), tuple(prims))


def all_fields() -> list[Field]:
    return [structural(), civil(), electrical(), mechanical()]


def fields_json() -> str:
    return json.dumps({"format": "ppcfield/1", "fields": [f.to_dict() for f in all_fields()]},
                      ensure_ascii=False, separators=(",", ":"))


def fields_data_js() -> str:
    """The file desktop/ppc/fields.data.js (loaded by fields.html; works from file://)."""
    return "// generated by `python -m ppc_sdk fields --js` — do not edit\nwindow.PPC_FIELDS = " + fields_json() + ";\n"
