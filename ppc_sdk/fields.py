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
           {points: [[x,y,z],...]}            or a 3-D polygon (window pane)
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
                if not (-0.3 <= pt[0] <= w + 0.3 and -0.3 <= pt[1] <= d + 0.3):
                    return False
        return True

    def stats(self) -> list[str]:
        tags = [p.tag for p in self.prims]
        windows = sum(t.startswith("window") for t in tags)
        if not windows:
            return []
        floors = len({t.split("_")[1] for t in tags if t.startswith("window")})
        fcus = sum(t.startswith("fcu") for t in tags)
        branches = sum(t.startswith("chw_branch") for t in tags)
        n = len(clashes(self))
        return [f"{floors}階 × 窓 {windows // floors} = 窓 {windows} か所",
                f"FCU {fcus} 台・冷却水分岐 {branches} 本（往/還）",
                f"ダクト×鋼製梁・柱 干渉 {n} 件" + ("（梁貫通なし）" if n == 0 else "")]

    def to_dict(self) -> dict:
        return {"id": self.field_id, "stats": self.stats(), "form": self.form, "discipline": self.discipline_ja,
                "title": self.title_ja, "task": self.task_ja, "size": list(self.size),
                "prims": [p.to_dict() for p in self.prims]}


def _box(x, y, z, w, d, h, style="frame", tag=""):
    return Prim("box", style, x, y, z, w, d, h, tag=tag)


def _path(points: Iterable, style="frame", flow=0.0, dashed=False, tag=""):
    return Prim("path", style, points=tuple(tuple(p) for p in points), flow=flow, dashed=dashed, tag=tag)


# ── (A) structural: two-storey steel frame, roof deck ────────────────────────

# Building parameters for form A: an 8-storey steel frame (7+ storeys), 104
# windows on the two street façades (south 9 + east 4 per floor), a perimeter
# fan-coil unit under every window on a chilled-water ring, and air ducts kept
# in the ceiling void below the beam soffit so no duct penetrates a steel beam.
A_BAY, A_STOREY, A_NX, A_NY, A_FLOORS = 6.0, 4.0, 3, 2, 8
A_BEAM_DEPTH, A_BEAM_WIDTH, A_COLUMN = 0.6, 0.3, 0.4
A_SOUTH_WINDOWS = (1.5, 3.0, 4.5)          # per 6 m bay, centre offsets
A_EAST_WINDOWS = (2.0, 4.0)
A_PIPE_R = 0.05                             # pipe radius incl. insulation


def structural() -> Field:
    bay, st, nf = A_BAY, A_STOREY, A_FLOORS
    W, D = A_NX * bay, A_NY * bay
    xs = [i * bay for i in range(A_NX + 1)]
    ys = [j * bay for j in range(A_NY + 1)]
    roof = nf * st
    c, bw, bd = A_COLUMN / 2, A_BEAM_WIDTH / 2, A_BEAM_DEPTH
    prims: list[Prim] = []

    # ── structure: columns and beams as solids (used by the clash check)
    for x in xs:
        for y in ys:
            prims.append(_box(x - c, y - c, 0, A_COLUMN, A_COLUMN, roof, "frame", tag="column"))
    for f in range(1, nf + 1):
        lvl = f * st
        for y in ys:
            prims.append(_box(0, y - bw, lvl - bd, W, A_BEAM_WIDTH, bd, "muted", tag="beam"))
        for x in xs:
            prims.append(_box(x - bw, 0, lvl - bd, A_BEAM_WIDTH, D, bd, "muted", tag="beam"))

    # ── chilled-water risers (supply / return) from the roof cooling tower
    sup_xy, ret_xy = (16.8, 1.2), (16.4, 1.2)
    prims.append(_box(14.0, 0.5, roof, 3.2, 3.0, 2.5, "qpu", tag="cooling_tower"))
    prims.append(_path([(*sup_xy, 0.3), (*sup_xy, roof)], "qpu", flow=1.5, tag="chw_riser_supply"))
    prims.append(_path([(*ret_xy, roof), (*ret_xy, 0.55)], "accent", flow=1.5, tag="chw_riser_return"))

    # ── per floor: windows, fan-coil units, chilled-water ring + branches, ducts
    ring_s, ring_e = D - 0.6, W - 0.6      # ring runs 0.6 m inside the façade, clear of columns
    for f in range(nf):
        z0 = f * st
        zs, zr = z0 + 0.3, z0 + 0.55        # supply low, return above it
        for zz, xy, style, tag in ((zs, sup_xy, "qpu", "chw_supply"), (zr, ret_xy, "accent", "chw_return")):
            prims.append(_path([(xy[0], xy[1], zz), (ring_e, xy[1], zz), (ring_e, ring_s, zz),
                                (0.6, ring_s, zz)], style, flow=1.2 if f % 2 == 0 else 0.0,
                               tag=f"{tag}_ring_f{f + 1}"))
        n = 0
        for b in range(A_NX):                                  # south façade (y = D)
            for off in A_SOUTH_WINDOWS:
                x = b * bay + off
                n += 1
                prims.append(Prim("area", "gold", points=((x - .6, D, z0 + .9), (x + .6, D, z0 + .9),
                                                          (x + .6, D, z0 + 2.7), (x - .6, D, z0 + 2.7)),
                                  tag=f"window_f{f + 1}_{n:02d}"))
                prims.append(_box(x - .5, D - .45, z0 + .1, 1.0, .3, .7, "frame", tag=f"fcu_f{f + 1}_{n:02d}"))
                for zz, style, kind in ((zs, "qpu", "s"), (zr, "accent", "r")):
                    prims.append(_path([(x + (-.2 if kind == "s" else .2), ring_s, zz),
                                        (x + (-.2 if kind == "s" else .2), D - .45, zz)],
                                       style, tag=f"chw_branch_{kind}_f{f + 1}_{n:02d}"))
        for b in range(A_NY):                                  # east façade (x = W)
            for off in A_EAST_WINDOWS:
                y = b * bay + off
                n += 1
                prims.append(Prim("area", "gold", points=((W, y - .6, z0 + .9), (W, y + .6, z0 + .9),
                                                          (W, y + .6, z0 + 2.7), (W, y - .6, z0 + 2.7)),
                                  tag=f"window_f{f + 1}_{n:02d}"))
                prims.append(_box(W - .45, y - .5, z0 + .1, .3, 1.0, .7, "frame", tag=f"fcu_f{f + 1}_{n:02d}"))
                for zz, style, kind in ((zs, "qpu", "s"), (zr, "accent", "r")):
                    prims.append(_path([(ring_e, y + (-.2 if kind == "s" else .2), zz),
                                        (W - .45, y + (-.2 if kind == "s" else .2), zz)],
                                       style, tag=f"chw_branch_{kind}_f{f + 1}_{n:02d}"))
        # air: main duct along x and one branch along y, top 50 mm below the beam soffit
        soffit = (f + 1) * st - bd
        dz, dh = soffit - 0.05 - 0.45, 0.45
        prims.append(_box(1.8, 2.6, dz, 15.0, 0.8, dh, "gold", tag=f"duct_main_f{f + 1}"))
        prims.append(_box(8.6, 3.4, dz, 0.8, 6.6, dh, "gold", tag=f"duct_branch_f{f + 1}"))
    prims.append(_box(1.0, 2.6, 0, 0.8, 0.8, roof, "gold", tag="duct_shaft"))

    # ── roof: deck ribs, design zone, snow and lateral loads
    for k in range(1, 18):
        x = k * W / 18
        prims.append(_path([(x, 0, roof), (x, D, roof)], "muted"))
    prims.append(Prim("area", "accent", z=roof, points=((bay, bay * 0.4), (2 * bay, bay * 0.4),
                                                        (2 * bay, bay * 1.4), (bay, bay * 1.4)), tag="roof_deck"))
    for x in (bay * 1.2, bay * 1.5, bay * 1.8):
        prims.append(Prim("load", "accent", x=x, y=bay * 0.9, z=roof + 3, dir="down", tag="snow_load"))
    prims.append(Prim("load", "qpu", x=0, y=bay, z=roof * 0.6, dir="east", tag="lateral_load"))
    return Field("structural", "A", "構造", "8階建てフレーム＋冷却水・空調",
                 "鋼製フレーム8層・窓104か所。窓ごとのFCUへ冷却水を配管し、ダクトは梁を貫通させない",
                 (W, D), tuple(prims))


# ── clash check: services must not intersect structure ───────────────────────

STRUCTURE_TAGS = ("column", "beam")
SERVICE_PREFIXES = ("duct", "chw_")


def _aabbs(p: Prim, pad: float = 0.0) -> list[tuple]:
    if p.kind == "box":
        return [(p.x, p.y, p.z, p.x + p.w, p.y + p.d, p.z + p.h)]
    if p.kind == "path":
        out = []
        for a, b in zip(p.points, p.points[1:]):
            out.append((min(a[0], b[0]) - pad, min(a[1], b[1]) - pad, min(a[2], b[2]) - pad,
                        max(a[0], b[0]) + pad, max(a[1], b[1]) + pad, max(a[2], b[2]) + pad))
        return out
    return []


def _overlap(a: tuple, b: tuple, eps: float = 1e-6) -> bool:
    return all(a[i] < b[i + 3] - eps and b[i] < a[i + 3] - eps for i in range(3))


def clashes(fld: Field) -> list[tuple[str, str]]:
    """Pairs (service tag, structure tag) whose volumes intersect."""
    structure = [(p.tag, bb) for p in fld.prims if p.tag in STRUCTURE_TAGS for bb in _aabbs(p)]
    found = []
    for p in fld.prims:
        if not p.tag.startswith(SERVICE_PREFIXES):
            continue
        for bb in _aabbs(p, A_PIPE_R):
            for tag, sb in structure:
                if _overlap(bb, sb):
                    found.append((p.tag, tag))
    return found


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
