"""Tak set for Jeanie and Chris (commission fork of jigsaw v1): four interlocking board quarters, two piece cassettes, one box.

All dimensions in millimetres. Run from the repository root:
    python jeanie-and-chris/source/build.py
Writes STL models, 3MF print plates and reports/geometry.json under jeanie-and-chris/.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold
from shapely import affinity
from shapely.geometry import MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

PKG = Path(__file__).resolve().parents[1]
MODELS = PKG / "models"
PLATES = PKG / "PRINT"
REPORTS = PKG / "reports"

# ---------------------------------------------------------------- pieces used
FLAT = (20.0, 20.0, 8.0)        # original Cat/Witch regular flats (weighted v2 keeps this)
CAP = (26.0, 20.0, 8.0)         # flat capstone envelope (weighted v2 Cat/Witch)
PAWN = (19.4, 25.4)             # Cat/Witch pawn capstones: diameter, height (pieces/*-capstone.stl)
FLATS_PER_PLAYER = 21
CAPS_PER_PLAYER = 1

# ---------------------------------------------------------------- board
CELL = 36.0                      # same 36 mm cells / 180 mm field as V16-V26
FIELD = 5 * CELL
HALF = FIELD / 2                 # 90
MARGIN = 5.0
Q = HALF + MARGIN                # 95: quarter body edge
BOARD_T = 5.0
GROOVE_W = 1.6
GROOVE_D = 0.6                   # inlay sunk into the body (six 0.10 mm layers)
RIDGE_H = 0.2                    # inlay stands this proud: felt, but stones still slide
OUTER_R = 3.0                    # only the true outside corner is rounded

# jigsaw knob, measured along the seam (u) and out of the seam (s)
KNOB_AT = CELL                   # centre of the second cell from the middle
NECK_HALF = 4.0
HEAD_R = 6.0
HEAD_C = 4.5                     # head centre distance from the seam
KNOB_DEPTH = HEAD_C + HEAD_R     # 10.5
FIT = 0.15                       # socket grows by this on every side

# ---------------------------------------------------------------- box/cassette
BOX_WALL = 2.4
BOX_FLOOR = 2.0
LID_TOP = 2.0
BOX_R = 4.0
SLIDE = 0.3                      # contents to box wall, each side
LIP_H = 10.0                     # lid skirt overlap on the base
LIP_STEP = 1.2                   # base wall is thinned by this where the lid slides on
LID_FIT = 0.2                    # skirt clearance, each side
# snap fit, sized for PLA: 4 bumps inside the lid (2 on each long wall) click into grooves in the base lip
SNAP_IN = 24.0                   # bump centre from the box corner; closer to the corner is much stiffer
SNAP_L = 12.0                    # bump length along the wall
SNAP_Z = 5.0                     # bump centre above the lid rim (middle of the 10 mm overlap)
SNAP_P = 0.6                     # bump height; minus LID_FIT = 0.4 mm that the wall must flex
SNAP_FLAT = 0.2                  # half height of the bump's flat tip; both flanks are 45 deg
SNAP_GROOVE = 0.5                # groove depth in the 1.2 mm base lip (0.7 mm of wall stays)
SNAP_PLAY = 0.5                  # extra groove length at each end
NOTCH_W, NOTCH_H = 22.0, 3.0     # finger notch in the lid rim, middle of each short side
CASSETTE_PROUD = 8.0             # cassettes stand this far above the base rim (grab them)

CAS_FLOOR = 1.6
WELL = 21.0                      # square well for 20 mm flats
CAP_WELL = 27.0                  # long well for the capstone (+2 flats on top)
STACK = 3                        # flats per standard well
HEADROOM = 0.6
SLOT_W = 12.0                    # finger channel across each column of wells
SLOT_KEEP = 2.0                  # wall left below the channel (retains the bottom flat)
# round seat for the pawn in the long well: stops the slim Shamrock and ROB pawns from tipping over
SEAT_D = 13.2                    # pawn bases are 11.7 (shamrock) and 12.7 (ROB) across
SEAT_H = 3.0                     # seat depth; the pawn still stands on the tray floor
SEAT_LEAD = 0.8                  # 45 deg lead-in so the pawn drops in easily
CAS_R = 2.0
CAS_GAP = 0.4                    # between the two cassettes


# ================================================================ helpers
def to_cs(geom) -> CrossSection:
    polys = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    loops = []
    for p in polys:
        p = p.buffer(0)
        ext = list(p.exterior.coords)[:-1]
        if Polygon(ext).exterior.is_ccw is False:
            ext = ext[::-1]
        loops.append(ext)
        for h in p.interiors:
            hl = list(h.coords)[:-1]
            if Polygon(hl).exterior.is_ccw:
                hl = hl[::-1]
            loops.append(hl)
    return CrossSection([np.asarray(l, dtype=float) for l in loops])


def extrude(geom, h, z0=0.0) -> Manifold:
    return Manifold.extrude(to_cs(geom), h).translate((0, 0, z0))


def rrect(w, d, r, x0=0.0, y0=0.0):
    return box(x0 + r, y0 + r, x0 + w - r, y0 + d - r).buffer(r, quad_segs=16)


def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mg = m.to_mesh()
    v = np.asarray(mg.vert_properties)[:, :3]
    f = np.asarray(mg.tri_verts)
    return trimesh.Trimesh(v, f, process=True)


# ================================================================ board quarter
def knob_profile(grow=0.0):
    """Knob in (u, s): u along seam centred on 0, s out of the seam (s>0)."""
    neck = box(-NECK_HALF, -1.0, NECK_HALF, HEAD_C)
    head = Point(0, HEAD_C).buffer(HEAD_R, quad_segs=32)
    k = unary_union([neck, head])
    k = k.buffer(0.8, quad_segs=8).buffer(-0.8, quad_segs=8)    # fillet the neck
    k = k.intersection(box(-20, -1.0, 20, 40))
    return k.buffer(grow, quad_segs=16) if grow else k


def quarter_outline():
    """Quarter in local XY: body x,y in [0,Q]; board centre at the origin.

    Edge x=0 carries a knob pointing to -x; edge y=0 carries a socket.
    Rotating one quarter 90 deg about the origin produces the next, so all
    four quarters are the same printed part.
    """
    body = box(0, 0, Q, Q)
    # round only the true outside corner
    corner = box(Q - OUTER_R, Q - OUTER_R, Q, Q).difference(
        Point(Q - OUTER_R, Q - OUTER_R).buffer(OUTER_R, quad_segs=16))
    body = body.difference(corner)
    k = knob_profile()
    # knob on x=0 edge: (u,s) -> (x=-s, y=KNOB_AT+u)
    knob = affinity.affine_transform(k, [0, -1, 1, 0, 0, KNOB_AT])
    # socket on y=0 edge: (u,s) -> (x=KNOB_AT+u, y=s)
    sock = affinity.affine_transform(knob_profile(FIT), [1, 0, 0, 1, KNOB_AT, 0])
    shape = unary_union([body, knob]).difference(sock)
    return shape, knob, sock


def grid_lines():
    """Grid in board coordinates restricted to this quarter (x,y >= 0 side)."""
    lines = []
    for g in (0.0, CELL / 2, CELL / 2 + CELL, HALF):    # 0 is not a line; filtered below
        pass
    coords = [CELL / 2, CELL / 2 + CELL, HALF]          # 18, 54, 90
    full = (-KNOB_DEPTH - 1, Q + 1)
    for c in coords:
        lines.append(box(c - GROOVE_W / 2, full[0], c + GROOVE_W / 2, HALF + GROOVE_W / 2))
        lines.append(box(full[0], c - GROOVE_W / 2, HALF + GROOVE_W / 2, c + GROOVE_W / 2))
    # the central cell is split by the seams: mark the centre with a small ring
    return unary_union(lines)


def centre_mark():
    ring = Point(0, 0).buffer(5.0, quad_segs=32).difference(Point(0, 0).buffer(5.0 - GROOVE_W, quad_segs=32))
    return ring


def build_quarter():
    shape, knob, sock = quarter_outline()
    body = extrude(shape, BOARD_T)
    lines = grid_lines()
    # grid on the quarter, plus the parts of other quarters' lines that land on our knob
    rot = [affinity.rotate(lines, a, origin=(0, 0)) for a in (0, 90, 180, 270)]
    marks = unary_union(rot + [centre_mark()]).intersection(shape)
    inlay = extrude(marks, GROOVE_D + RIDGE_H, BOARD_T - GROOVE_D)
    body = body - inlay
    return body, inlay, shape


# ================================================================ cassette
def cassette_dims(inner_x, inner_y):
    L = inner_x - 2 * SLIDE
    W = (inner_y - 2 * SLIDE - CAS_GAP) / 2
    # deep enough for 3 flats, or a pawn capstone standing upright
    H = CAS_FLOOR + max(STACK * FLAT[2], PAWN[1]) + HEADROOM
    return L, W, H


def build_cassette(L, W, H):
    outer = rrect(L, W, CAS_R)
    shell = extrude(outer, H)
    # wells: 2 rows x 4 columns; column 0 is the capstone well
    cols = [CAP_WELL] + [WELL] * 3
    wall_x = (L - sum(cols)) / (len(cols) + 1)
    wall_y = (W - 2 * WELL) / 3
    wells = []
    x = wall_x
    for cw in cols:
        for row in range(2):
            y = wall_y + row * (WELL + wall_y)
            wells.append((x, y, cw, WELL, row))
        x += cw + wall_x
    cut = []
    for (x, y, cw, cd, row) in wells:
        cut.append(rrect(cw, cd, 0.8, x, y))
    cav = extrude(unary_union(cut), H, CAS_FLOOR)
    # finger channel across each column: cuts both long walls and the middle divider,
    # so a thumb and finger can pinch any flat from either side while the tray sits
    # beside the board. 12 mm < 20 mm, so pieces cannot fall out sideways.
    slots = []
    x = wall_x
    for cw in cols:
        cx = x + cw / 2
        slot = box(cx - SLOT_W / 2, -1, cx + SLOT_W / 2, W + 1)
        slots.append(slot)
        x += cw + wall_x
    slot_m = extrude(unary_union(slots), H, CAS_FLOOR + SLOT_KEEP)
    m = shell - cav - slot_m
    # pawn seat: fill the bottom of the long well, then bore the round seat down to the tray floor
    px, py, pw, pd, _ = wells[0]
    e = 0.05                                     # overlap the walls so the union is clean
    seat = extrude(box(px - e, py - e, px + pw + e, py + pd + e), SEAT_H + e, CAS_FLOOR - e)
    r, top = SEAT_D / 2, CAS_FLOOR + SEAT_H
    bore = Manifold.cylinder(SEAT_H + 1, r, r, 96).translate((0, 0, CAS_FLOOR))
    lead = Manifold.cylinder(SEAT_LEAD + e, r, r + SEAT_LEAD + e, 96).translate((0, 0, top - SEAT_LEAD))
    m = m + (seat - (bore + lead).translate((px + pw / 2, py + pd / 2, 0)))
    return m, dict(wall_x=wall_x, wall_y=wall_y, wells=[w[:4] for w in wells],
                   pawn_seat=dict(diameter=SEAT_D, depth=SEAT_H, centre=(round(px + pw / 2, 2), round(py + pd / 2, 2))))


# ================================================================ box
def snap_prism(depth, half_tip, length, x, y_face, z, sign):
    """45-degree ridge along X. Its foot is on the plane y=y_face and it points along sign*Y."""
    foot = half_tip + depth
    e = 0.05                                     # sink the foot so the union/cut is clean
    prof = Polygon([(-e, -foot - e), (depth, -half_tip), (depth, half_tip), (-e, foot + e)])
    prof = affinity.scale(prof, sign, 1, origin=(0, 0))
    ridge = Manifold.extrude(to_cs(prof), length)                  # (y, z, x)
    ridge = ridge.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    return ridge.translate((x - length / 2, y_face, z))


def build_box(inner_x, inner_y, contents_h):
    OX, OY = inner_x + 2 * BOX_WALL, inner_y + 2 * BOX_WALL
    base_inner_h = contents_h["cassette"] - CASSETTE_PROUD
    base_h = BOX_FLOOR + base_inner_h
    inside_h = contents_h["total"] + 0.6
    closed_h = BOX_FLOOR + inside_h + LID_TOP
    shoulder_z = base_h - LIP_H

    outer = rrect(OX, OY, BOX_R)
    inner = rrect(inner_x, inner_y, max(BOX_R - BOX_WALL, 0.6), BOX_WALL, BOX_WALL)
    step = rrect(OX - 2 * LIP_STEP, OY - 2 * LIP_STEP, BOX_R - LIP_STEP, LIP_STEP, LIP_STEP)

    base = extrude(outer, shoulder_z) + extrude(step, LIP_H, shoulder_z)
    base = base - extrude(inner, base_h, BOX_FLOOR)
    # two shallow thumb scoops make the cassettes easy to lift
    lid_h = closed_h - shoulder_z
    skirt_in = step.buffer(LID_FIT, join_style=1)
    lid = extrude(outer, lid_h) - extrude(skirt_in, lid_h - LID_TOP)
    # locating ribs: keep the board stack centred above the base rim
    rib_bottom = (base_h + 0.5) - shoulder_z
    ribs = []
    rw = 8.0
    cx, cy = OX / 2, OY / 2
    ix0, iy0, ix1, iy1 = BOX_WALL, BOX_WALL, BOX_WALL + inner_x, BOX_WALL + inner_y
    sx0, sy0 = LIP_STEP - LID_FIT, LIP_STEP - LID_FIT
    sx1, sy1 = OX - sx0, OY - sy0
    for fx in (0.3, 0.7):
        ribs.append(box(cx + (fx - 0.5) * inner_x - rw / 2, sy0 - 0.01, cx + (fx - 0.5) * inner_x + rw / 2, iy0))
        ribs.append(box(cx + (fx - 0.5) * inner_x - rw / 2, iy1, cx + (fx - 0.5) * inner_x + rw / 2, sy1 + 0.01))
    for fy in (0.3, 0.7):
        ribs.append(box(sx0 - 0.01, cy + (fy - 0.5) * inner_y - rw / 2, ix0, cy + (fy - 0.5) * inner_y + rw / 2))
        ribs.append(box(ix1, cy + (fy - 0.5) * inner_y - rw / 2, sx1 + 0.01, cy + (fy - 0.5) * inner_y + rw / 2))
    lid = lid + extrude(unary_union(ribs), lid_h - LID_TOP - rib_bottom, rib_bottom)
    # snap fit on the two long walls
    for x in (SNAP_IN, OX - SNAP_IN):
        for face, inward in ((LIP_STEP, 1), (OY - LIP_STEP, -1)):
            base = base - snap_prism(SNAP_GROOVE, SNAP_FLAT, SNAP_L + 2 * SNAP_PLAY, x, face, shoulder_z + SNAP_Z, inward)
            lid = lid + snap_prism(SNAP_P, SNAP_FLAT, SNAP_L, x, face - inward * LID_FIT, SNAP_Z, inward)
    # finger notches on the short sides: lift here to pop the lid
    notch = Polygon([(-NOTCH_W / 2, -1), (NOTCH_W / 2, -1), (NOTCH_W / 2, 0),
                     (NOTCH_W / 2 - NOTCH_H, NOTCH_H), (-NOTCH_W / 2 + NOTCH_H, NOTCH_H), (-NOTCH_W / 2, 0)])
    bar = Manifold.extrude(to_cs(notch), OX + 2)                   # (y, z, x)
    bar = bar.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    lid = lid - bar.translate((-1, OY / 2, 0))
    return base, lid, dict(outer=(OX, OY, closed_h), base_h=base_h, lid_h=lid_h,
                           shoulder_z=shoulder_z, inside_h=inside_h,
                           rib_bottom_above_base_rim=rib_bottom - (base_h - shoulder_z))


def check_snap(base, lid, shoulder_z):
    """Overlap volume (mm3) of the rigid lid and base as the lid lifts off."""
    lifts = [0, 0.05, 0.5, 1, 2, 3, 4, 4.9, 6, 8, 12]
    vol = {str(h): round((base ^ lid.translate((0, 0, shoulder_z + h))).volume(), 4) for h in lifts}
    assert vol["0"] < 1e-3 and vol["12"] < 1e-3, vol          # free when shut, free when off
    assert vol["1"] > 1, vol                                  # blocked in between, so it holds
    return vol


# ================================================================ main
def main():
    for d in (MODELS, PLATES, REPORTS):
        d.mkdir(parents=True, exist_ok=True)

    quarter, inlay, q_shape = build_quarter()
    minx, miny, maxx, maxy = q_shape.bounds
    stack_x, stack_y = maxx - minx, maxy - miny

    inner_x, inner_y = stack_x + 2 * SLIDE + 0.4, stack_y + 2 * SLIDE + 0.4
    # the cassettes need at least 4 columns of wells
    L, W, H = cassette_dims(inner_x, inner_y)
    cassette, cinfo = build_cassette(L, W, H)
    contents = dict(cassette=H, total=H + 4 * (BOARD_T + RIDGE_H))
    base, lid, binfo = build_box(inner_x, inner_y, contents)

    snap = check_snap(base, lid, binfo["shoulder_z"])
    parts = {
        # just the top of the base: with one real lid it tests the click before the full base is printed
        "snap-trial-base-ring": base ^ extrude(box(-5, -5, 200, 200), 20, binfo["shoulder_z"] - 2),
        "board-quarter": quarter,
        "board-quarter-grid-inlay": inlay,
        "cassette": cassette,
        "box-base": base,
        "box-lid": lid,
    }
    meshes = {}
    for name, m in parts.items():
        tm = to_trimesh(m)
        meshes[name] = tm
        tm.export(MODELS / f"{name}.stl")

    # assembled board check: four rotated quarters must not overlap and must tile the square
    shapes = [affinity.rotate(q_shape, a, origin=(0, 0)) for a in (0, 90, 180, 270)]
    overlap = 0.0
    for i in range(4):
        for j in range(i + 1, 4):
            overlap += shapes[i].intersection(shapes[j]).area
    union = unary_union(shapes)
    target = box(-Q, -Q, Q, Q)
    corners_lost = 4 * (OUTER_R ** 2 - math.pi * OUTER_R ** 2 / 4)
    gap_area = target.difference(union).area - corners_lost

    # knob lock: head wider than mouth
    k = knob_profile()
    mouth = k.intersection(box(-20, 0, 20, 0.01)).bounds
    head = k.bounds

    # cassette capacity
    std_wells = 7
    flat_capacity = std_wells * STACK       # the long well holds the pawn only
    well_depth = H - CAS_FLOOR
    pawn = dict(diameter=PAWN[0], height=PAWN[1], well_depth=round(well_depth, 2),
                headroom=round(well_depth - PAWN[1], 2),
                fits_square_well=PAWN[0] < WELL, fits_long_well=PAWN[0] < min(CAP_WELL, WELL),
                flats_left_with_pawn=std_wells * STACK)
    report = dict(
        units="mm",
        pieces=dict(flat=FLAT, capstone=CAP, per_player=dict(flats=FLATS_PER_PLAYER, capstones=CAPS_PER_PLAYER)),
        board=dict(field=FIELD, cell=CELL, assembled=(2 * Q, 2 * Q), thickness=BOARD_T,
                   grid_inlay=dict(sunk=GROOVE_D, raised_ridge=RIDGE_H, width=GROOVE_W),
                   quarter_envelope=(round(stack_x, 2), round(stack_y, 2)),
                   knob=dict(depth=KNOB_DEPTH, mouth_width=round(2 * NECK_HALF, 2),
                             head_width=round(head[2] - head[0], 2), fit_per_side=FIT),
                   quarters_identical=True,
                   assembled_overlap_mm2=round(overlap, 4),
                   assembled_open_gap_mm2_nominal=round(max(gap_area, 0), 3),
                   socket_clearance_area_mm2=round(union.area and (target.area - corners_lost - union.area), 3)),
        cassette=dict(size=(round(L, 2), round(W, 2), round(H, 2)), wells=cinfo["wells"],
                      wall_x=round(cinfo["wall_x"], 2), wall_y=round(cinfo["wall_y"], 2),
                      flat_capacity=flat_capacity, capstone_capacity=1, pawn_seat=cinfo["pawn_seat"],
                      needs=dict(flats=FLATS_PER_PLAYER, capstones=CAPS_PER_PLAYER),
                      capacity_ok=flat_capacity >= FLATS_PER_PLAYER,
                      pawn_capstone=pawn, pawn_ok=pawn['headroom'] > 0 and pawn['flats_left_with_pawn'] >= FLATS_PER_PLAYER),
        box=dict(inner=(round(inner_x, 2), round(inner_y, 2), round(binfo["inside_h"], 2)),
                 closed_outer=tuple(round(v, 2) for v in binfo["outer"]),
                 base_height=round(binfo["base_h"], 2), lid_height=round(binfo["lid_h"], 2),
                 cassettes_stand_above_rim=CASSETTE_PROUD, lid_overlap=LIP_H, lid_fit_per_side=LID_FIT,
                 snap=dict(bumps=4, on="long walls", centre_from_corner=SNAP_IN, length=SNAP_L,
                           wall_flex_needed=round(SNAP_P - LID_FIT, 2), groove_depth=SNAP_GROOVE,
                           wall_left_behind_groove=round(LIP_STEP - SNAP_GROOVE, 2),
                           finger_notch=(NOTCH_W, NOTCH_H), rigid_overlap_mm3_by_lift_mm=snap)),
        meshes={n: dict(watertight=bool(t.is_watertight), volume_cm3=round(t.volume / 1000, 2),
                        bounds=np.round(t.bounds, 2).tolist()) for n, t in meshes.items()},
    )
    (REPORTS / "geometry.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in ("board", "cassette", "box")}, indent=1))
    for n, t in meshes.items():
        print(n, t.is_watertight, round(t.volume / 1000, 2), "cm3")
    return meshes, report


if __name__ == "__main__":
    main()
