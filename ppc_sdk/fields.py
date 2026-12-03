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
    label  {x, y, z, text, dir, h}             text laid flat on the ground (field name)
Style is one of: frame, accent (#FF69B4), qpu (#00c8c0), gold (#f5c518), muted.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, replace
from typing import Iterable

STYLES = ("frame", "accent", "qpu", "gold", "muted")
KINDS = ("box", "path", "area", "load", "heat", "label")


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
    text: str = ""             # label text (kind "label"; dir "x", "y" or "-y", h = letter height in m, centred)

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
    name: str = ""              # field name shown on the card and in `fields --list`
    notes: tuple[str, ...] = ()  # design figures shown before the derived stats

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
            return list(self.notes)
        floors = len({t.split("_")[1] for t in tags if t.startswith("window")})
        fcus = sum(t.startswith("fcu") for t in tags)
        branches = sum(t.startswith("chw_branch") for t in tags)
        n = len(clashes(self))
        extra = []
        for p in self.prims:
            if p.tag == "ceo_carpet":
                xs_, ys_ = [q[0] for q in p.points], [q[1] for q in p.points]
                extra.append(f"C.E.O カーペット {max(xs_) - min(xs_):g} m × {max(ys_) - min(ys_):g} m"
                             "（正門 → エントランス）")
        return extra + [f"{floors}階 × 窓 {windows // floors} = 窓 {windows} か所",
                f"FCU {fcus} 台・冷却水分岐 {branches} 本（往/還）",
                f"ダクト×鋼製梁・柱 干渉 {n} 件" + ("（梁貫通なし）" if n == 0 else "")]

    def to_dict(self) -> dict:
        return {"id": self.field_id, "stats": self.stats(), "form": self.form, "discipline": self.discipline_ja,
                "title": self.title_ja, "name": self.name, "task": self.task_ja, "size": list(self.size),
                "notes": list(self.notes), "prims": [p.to_dict() for p in self.prims]}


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


def ppc_mansion(ox: float = 0.0, oy: float = 0.0) -> list[Prim]:
    """The PPC mansion: 8-storey steel frame with 104 windows, chilled water and ducts."""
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

    return [_shift(p, ox, oy) for p in prims]


def _shift(p: Prim, dx: float, dy: float) -> Prim:
    if not (dx or dy):
        return p
    pts = tuple((q[0] + dx, q[1] + dy, *q[2:]) for q in p.points)
    return replace(p, x=p.x + dx if not p.points else p.x, y=p.y + dy if not p.points else p.y, points=pts)


def structural() -> Field:
    bay, st, nf = A_BAY, A_STOREY, A_FLOORS
    W, D = A_NX * bay, A_NY * bay
    roof = nf * st
    prims = ppc_mansion()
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
                 (W, D), tuple(prims), name="PPCマンション 躯体・設備")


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
    """Site for the PPC mansion, with the C.E.O carpet from the front gate to its entrance."""
    W, D = 60.0, 40.0
    mx, my = 36.0, 6.0                                   # PPC mansion footprint 18 x 12 m
    mw, md = A_NX * A_BAY, A_NY * A_BAY
    entrance_x = mx + mw / 2
    prims: list[Prim] = []
    for x in range(0, int(W) + 1, 5):
        prims.append(_path([(x, 0, 0), (x, D, 0)], "muted"))
    for y in range(0, int(D) + 1, 5):
        prims.append(_path([(0, y, 0), (W, y, 0)], "muted"))
    prims.append(Prim("area", "qpu", points=((8, 14), (26, 14), (26, 32), (8, 32)), tag="wetland"))
    prims.append(_path([(5, 11, 0), (29, 11, 0), (29, 35, 0), (5, 35, 0), (5, 11, 0)],
                       "accent", dashed=True, tag="wetland_buffer"))
    prims += ppc_mansion(mx, my)
    prims.append(_box(31, 27, 0, 11, 8, 4, tag="annex"))
    prims.append(_box(34, 30, 4, 2, 2, 1, "muted"))
    # ── C.E.O carpet: gate (south edge) -> mansion entrance (south façade)
    cw, c0, c1 = 2.4, my + md + 0.1, D - 0.5
    cx0, cx1 = entrance_x - cw / 2, entrance_x + cw / 2
    prims.append(Prim("area", "accent", z=0.02, points=((cx0, c0), (cx1, c0), (cx1, c1), (cx0, c1)),
                      tag="ceo_carpet"))
    for ex in (cx0 + 0.15, cx1 - 0.15):
        prims.append(_path([(ex, c0, 0.03), (ex, c1, 0.03)], "gold", tag="ceo_carpet_border"))
    prims.append(_path([(cx0, c0 + 1.2, 0.03), (cx1, c0 + 1.2, 0.03)], "gold", tag="ceo_carpet_border"))
    for i, y in enumerate(range(int(c0) + 3, int(c1), 3)):              # stanchions both sides
        for sx in (cx0 - 0.6, cx1 + 0.4):
            prims.append(_box(sx, y, 0, 0.2, 0.2, 1.0, "gold", tag=f"ceo_stanchion_{i:02d}"))
    prims.append(Prim("label", "gold", x=entrance_x, y=(c0 + c1) / 2, z=0.04, text="C.E.O",
                      dir="-y", h=1.8, tag="ceo_carpet_label"))      # reads from the gate inwards
    prims.append(_box(entrance_x - 3.0, D - 0.4, 0, 0.4, 0.4, 3.0, "gold", tag="gate"))
    prims.append(_box(entrance_x + 2.6, D - 0.4, 0, 0.4, 0.4, 3.0, "gold", tag="gate"))
    # ── utilities and grading
    prims.append(_path([(2, 38, 0), (2, 3, 0), (39, 3, 0), (39, 6, 0)], "accent", flow=3, tag="water_main"))
    prims.append(_path([(2, 18, 0), (30, 18, 0), (30, 31, 0), (31, 31, 0)], "accent", flow=3, tag="water_branch"))
    prims.append(_path([(58, 38, 0), (58, 14, 0), (54, 14, 0)], "gold", flow=4, tag="power_feed"))
    for i, (gx, gy) in enumerate(((53, 31), (22, 5))):
        for r in (2.0, 3.5):
            prims.append(_path([(gx - r, gy, 0), (gx, gy - r * .6, 0), (gx + r, gy, 0),
                                (gx, gy + r * .6, 0), (gx - r, gy, 0)], "muted", tag=f"grade_{i}"))
    prims.append(Prim("label", "frame", x=17.0, y=38.4, z=0.04, text="PPC MANSION", dir="x", h=1.8,
                      tag="field_name"))
    return Field("civil", "B", "土木", "PPCマンション敷地",
                 "PPCマンション（窓104）を配置し、正門からエントランスまでC.E.Oカーペットを敷く。湿地バッファと経路を確保",
                 (W, D), tuple(prims), name="PPCマンション C.E.O アプローチ")


# ── (C) electrical: switchboard room and feeders ─────────────────────────────

def electrical() -> Field:
    """Main switchboard MSB-1 with 32 feeders sized by ppc_sdk.lvsizing (30 input files).
    Feeders leave on the cable tray to three ports: the PPC mansion riser (fields A/B),
    the cooling plant (field D) and the roof/basement; a data port carries the
    game-loop / QPU status bus."""
    from ppc_sdk.lvsizing import size_design

    design = size_design()
    W, D, H = 24.0, 12.0, 4.5
    prims: list[Prim] = [
        _path([(0, D, 0), (0, D, H)]), _path([(0, D, H), (W, D, H)]), _path([(W, D, 0), (W, D, H)]),
        _path([(0, 0, 0), (0, D, 0)]), _path([(0, D, 0), (W, D, 0)]),
        _path([(0, 0, 0), (0, 0, H)], "muted"), _path([(0, 0, H), (0, D, H)], "muted"),
        _path([(W, 0, 0), (W, D, 0)], "muted"), _path([(0, 0, 0), (W, 0, 0)], "muted"),
    ]
    section_style = {"S1": "frame", "S2": "qpu", "S3": "gold", "S4": "accent"}
    prims.append(_box(1.5, 9.6, 0, 1.0, 0.8, 2.2, "muted", tag="msb_incomer"))
    tray_z, tray_y = 3.6, 11.2
    prims.append(_path([(1.5, tray_y, tray_z), (22.5, tray_y, tray_z)], "muted", tag="cable_tray"))
    cub_w = 0.55
    xs: dict[str, float] = {}
    for f in design.feeders:
        sec = int(f.section[1]) - 1
        slot = f.index - sec * 8
        x = 2.7 + sec * (8 * cub_w + 0.3) + slot * cub_w
        xs[f.feeder_id] = x + cub_w / 2
        fid = f.feeder_id.lower().replace("-", "_")
        prims.append(_box(x, 9.6, 0, cub_w - 0.05, 0.8, 2.2, section_style[f.section], tag=f"msb_{fid}"))
        prims.append(_path([(x + cub_w / 2, 10.0, 2.2), (x + cub_w / 2, tray_y, tray_z)],
                           section_style[f.section], tag=f"feeder_{fid}"))
        limit = max([b.limit_pct for b in f.branches], default=f.limit_pct)
        ratio = f.worst_total_vd_pct / limit
        prims.append(_box(x + 0.12, 8.9, 0, 0.3, 0.2, max(0.05, 1.6 * ratio),
                          "accent" if ratio >= 0.8 else "gold", tag=f"vd_{fid}"))
    # bundles to the three ports
    prims.append(_path([(xs["F08-FCU"], tray_y, tray_z), (0.6, tray_y, tray_z), (0.6, tray_y, H)],
                       "frame", flow=2.0, tag="bundle_to_mansion"))
    prims.append(_box(0.1, 10.6, 3.2, 0.4, 1.2, 1.2, "frame", tag="port_field_ab"))
    prims.append(_path([(xs["D-chiller_1"], tray_y, tray_z), (23.4, tray_y, tray_z), (23.4, 5.6, tray_z),
                        (23.4, 5.6, 3.0)], "gold", flow=2.0, tag="bundle_to_field_d"))
    prims.append(_box(23.5, 4.8, 2.4, 0.4, 1.6, 1.4, "gold", tag="port_field_d"))
    prims.append(_path([(xs["B-lift_1"], tray_y, tray_z), (21.6, tray_y, H)], "accent", flow=2.0,
                       tag="bundle_to_roof_basement"))
    prims.append(_path([(2.0, 9.6, 1.8), (2.0, 2.0, 0.05), (0.5, 2.0, 0.05), (0.5, 2.0, 1.6)],
                       "qpu", flow=1.0, dashed=True, tag="qpu_game_loop_bus"))
    prims.append(_box(0.1, 1.4, 1.0, 0.4, 1.2, 1.0, "qpu", tag="port_qpu_bus"))
    prims.append(Prim("label", "frame", x=12.0, y=6.0, z=0.02, text="MSB-1  32 FEEDERS", dir="x", h=0.9,
                      tag="field_name"))
    prims.append(Prim("label", "gold", x=21.0, y=5.4, z=0.02, text="→ D", dir="x", h=1.0, tag="label_d"))
    prims.append(Prim("label", "frame", x=2.6, y=12.0 - 1.3, z=0.02, text="← A/B", dir="x", h=0.7,
                      tag="label_ab"))
    prims.append(Prim("label", "qpu", x=3.2, y=3.0, z=0.02, text="QPU / GAME LOOP", dir="x", h=0.6,
                      tag="label_qpu"))

    worst_f = max(design.feeders, key=lambda f: f.vd_pct)
    worst_t = max(design.feeders, key=lambda f: f.worst_total_vd_pct)
    sys_ = design.system["vd_limits_pct"]
    d_links = [f for f in design.feeders if f.link]
    notes = (
        f"入力ファイル {len(design.input_files)} / フィーダー {len(design.feeders)} / 分岐回路 {design.branch_count}",
        f"電圧降下 最大: 幹線 {worst_f.vd_pct:.2f}%（{worst_f.feeder_id}, 限度 {sys_['feeder']}%）"
        f" / 幹線+分岐 {worst_t.worst_total_vd_pct:.2f}%（{worst_t.feeder_id}, 限度 {sys_['total']['power']}%）",
        f"需要 {design.demand_kw:.0f} kW（不等率 {design.system['diversity']}） → MSB {design.msb_current_a:.0f} A"
        f" ≤ 受電 {design.switchboard['incomer_a']} A",
        f"フィールドD連携 {len(d_links)} 回路（冷却機器 "
        f"{sum(f.link['role'] == 'cooling_equipment' for f in d_links)} + 発熱ラック "
        f"{sum(f.link['role'] == 'heat_source' for f in d_links)}）/ QPU {design.interfaces['qpu']['width']} bit",
        "判定: " + ("全回路 OK" if design.ok else "NG あり"),
    )
    return Field("electrical", "C", "電気", "配電盤と幹線（低圧ケーブル選定）",
                 "接続負荷に対する主配電盤・幹線レイアウト。32幹線と分岐回路を電圧降下限度内で選定し、"
                 "ゲームループ／QPUとフィールドDに接続する", (W, D), tuple(prims),
                 name="PPC 配電室 MSB-1", notes=notes)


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
                 "施設の熱負荷を排出する冷却ループを設計する（冷却塔LCC）", (W, D), tuple(prims),
                 name="PPC 冷却プラント")


def all_fields() -> list[Field]:
    return [structural(), civil(), electrical(), mechanical()]


def fields_listing() -> str:
    lines = []
    for f in all_fields():
        lines.append(f"({f.form}) {f.name}  — {f.discipline_ja} / {f.title_ja}  [{f.size[0]:g} x {f.size[1]:g} m]")
        lines += [f"      {s}" for s in f.stats()]
    return "\n".join(lines) + "\n"


def fields_json() -> str:
    return json.dumps({"format": "ppcfield/1", "fields": [f.to_dict() for f in all_fields()]},
                      ensure_ascii=False, separators=(",", ":"))


def fields_data_js() -> str:
    """The file desktop/ppc/fields.data.js (loaded by fields.html; works from file://)."""
    return "// generated by `python -m ppc_sdk fields --js` — do not edit\nwindow.PPC_FIELDS = " + fields_json() + ";\n"
