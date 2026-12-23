"""Hinged case for Jeanie and Chris: a book-style box with a captive hinge and a captive latch.

Open it flat. The two piece trays drop into one half. The four board quarters slide into the
other half, under two lips that hold them when that half swings over. Prints open and flat, in one piece.

    python jeanie-and-chris/source/case.py
Writes models/case-*.stl, PRINT/00-hinge-latch-trial.3mf, PRINT/06-hinged-case.3mf and reports/hinged-case.json.

Closed-box coordinates, mm: x along the front, y from the front face (0) to the back, z up.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402

BED = 256.0
SEAM = 0.2                       # gap between the two rims
EDGE = 0.4                       # gap where the lid half passes the tall front wall
# lips that hold the board stack in the lid half
LIP_IN, LIP_FLAT = 2.4, 0.4      # how far they reach over the boards; flat edge under the 45 deg slope
STACK_SLACK = 0.5
WING = 16.0                      # side returns on the tall front wall; also where you pinch the boards
SCOOP_W, SCOOP_FLOOR = 40.0, 11.0  # side openings in the tray half, for lifting the trays
# main hinge: the V26 arrangement (fixed axle between two supports, moving barrel trapped between)
AXLE_R, GAP, BARREL_R = 2.0, 0.4, 4.5
SUPPORT_W, BARREL_W = 4.0, 5.0
HINGE_OUT = 5.2                  # axis to back wall
HINGE_X = 22.0                   # station centre from each end
# latch
L_AXLE_R, L_BARREL_R = 1.5, 3.3
L_BARREL_W, L_SUPPORT_W = 6.0, 5.0   # two barrels, three supports: the axle only bridges 6.8 mm
L_MID = 3.0                      # half width of the middle support
L_OUT = 2.5                      # axis in front of the front face
L_T = 2.4                        # latch plate thickness
BOSS_W, BOSS_OUT = 24.0, 3.0     # raised block on the front wall that the latch grips
HOOK_W, HOOK_H, HOOK_AT = 10.0, 4.0, 14.0   # HOOK_AT: axis down to the load face
ARM_W, ARM_L, SNAP = 3.4, 21.0, 0.7         # side spring arms and how far each one is pushed apart
TIP = 33.0                       # latch length below its axis


def ycyl(r, x0, x1, y, z, n=64):
    """Cylinder along x."""
    m = Manifold.cylinder(x1 - x0, r, r, n).rotate((0, 90, 0))
    return m.translate((x0, y, z))


def xprism(poly, x0, x1):
    """Extrude a (y, z) polygon along x."""
    m = Manifold.extrude(B.to_cs(poly), x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def block(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def turn_x(m, deg, y, z):
    return m.translate((0, -y, -z)).rotate((deg, 0, 0)).translate((0, y, z))


def trial_layout(g):
    """A short, narrow box with one real hinge and the real latch, at the real height."""
    ix, iy = 42.0, 34.0
    OX, OY = ix + 2 * B.BOX_WALL, iy + 2 * B.BOX_WALL
    return dict(g, ix=ix, iy=iy, OX=OX, OY=OY, axis=(OY + HINGE_OUT, g["axis"][1]), trial=True)


def layout():
    minx, miny, maxx, maxy = B.quarter_outline()[0].bounds
    ix, iy = maxx - minx + 2 * B.SLIDE + 0.4, maxy - miny + 2 * B.SLIDE + 0.4
    L, W, H = B.cassette_dims(ix, iy)
    stack = 4 * (B.BOARD_T + B.RIDGE_H + B.PAD_BOARD)
    rim = B.BOX_FLOOR + H + 0.2
    lid_rim = rim + SEAM
    top = lid_rim + LIP_IN + LIP_FLAT + stack + STACK_SLACK + B.LID_TOP
    return dict(ix=ix, iy=iy, OX=ix + 2 * B.BOX_WALL, OY=iy + 2 * B.BOX_WALL, tray=(L, W, H), stack=stack,
                rim=rim, lid_rim=lid_rim, top=top, axis=(iy + 2 * B.BOX_WALL + HINGE_OUT, top / 2),
                latch_axis=(-L_OUT, top - L_BARREL_R))


def build_case(g):
    w, OX, OY, T = B.BOX_WALL, g["OX"], g["OY"], g["top"]
    ay, az = g["axis"]
    ly, lz = g["latch_axis"]
    cx = OX / 2
    outer = B.rrect(OX, OY, B.BOX_R)
    inner = B.rrect(g["ix"], g["iy"], B.BOX_R - w, w, w)
    split = WING                                    # y where the lid half's side walls start

    # ---- tray half
    base = B.extrude(outer, g["rim"])
    front = outer.intersection(box(-1, -1, OX + 1, split - EDGE))
    base = base + B.extrude(front, T)
    base = base - B.extrude(inner, T, B.BOX_FLOOR)
    s = SCOOP_W / 2
    zf, zr = SCOOP_FLOOR, g["rim"] + 1
    mid = OY / 2 + 4
    scoop = Polygon([(mid - s + 6, zf), (mid + s - 6, zf), (mid + s, zf + 6), (mid + s, zr), (mid - s, zr), (mid - s, zf + 6)])
    if not g.get("trial"):
        base = base - xprism(scoop, -1, w + 0.01) - xprism(scoop, OX - w - 0.01, OX + 1)
    # room for the latch hinge at the top of the front wall
    k0, k1 = L_MID + GAP, L_MID + GAP + L_BARREL_W   # each barrel, measured from the middle
    half = k1 + GAP + L_SUPPORT_W
    base = base - block(cx - half - 0.6, cx + half + 0.6, -1, w + 0.01, T - 2 * L_BARREL_R - 1.2, T + 1)
    # boss: V-shaped sides for the spring arms, a pocket with a bridged roof for the hook
    b, o = BOSS_W / 2, BOSS_OUT
    right = [(b, 0.5), (b, -0.9), (b + 1.0, -1.9), (b + 1.0, -2.1), (b + 0.2, -o)]
    prof = Polygon(right + [(-x, y) for x, y in right[::-1]])
    boss_top = T - 2 * L_BARREL_R - 1.2
    boss_low = lz - ARM_L - 6.0
    boss = B.extrude(prof, boss_top - (boss_low - 3.5), 0).translate((cx, 0, boss_low - 3.5))
    ramp = Polygon([(0, boss_low - 3.6), (-o - 1, boss_low - 3.6), (-o - 1, boss_low + 0.6)])   # 45 deg underside
    boss = boss - xprism(ramp, 0, OX)
    base = base + boss
    zc = lz - HOOK_AT
    pocket = block(cx - HOOK_W / 2 - 0.5, cx + HOOK_W / 2 + 0.5, -o - 1, 1.5, zc - HOOK_H - 1.4, zc)
    base = base - pocket

    # ---- board half
    lid_out = outer.intersection(box(-1, split, OX + 1, OY + 1))
    lid = B.extrude(lid_out, T - g["lid_rim"], g["lid_rim"]) - B.extrude(inner, T - B.LID_TOP - g["lid_rim"] + 1, g["lid_rim"] - 1)
    # behind the front wall and its returns the top plate is the inside outline, shrunk by the gap
    front_part = inner.buffer(-EDGE).intersection(box(-1, -1, OX + 1, split + 1))
    top_plate = unary_union([lid_out, front_part])
    lid = lid + B.extrude(top_plate, B.LID_TOP, T - B.LID_TOP)
    z0 = g["lid_rim"]
    for x_wall, d in ((w, 1), (OX - w, -1)):        # lips: flat edge, then a 45 deg slope back to the wall
        lip = Polygon([(x_wall - d * 0.5, z0), (x_wall + d * LIP_IN, z0), (x_wall + d * LIP_IN, z0 + LIP_FLAT),
                       (x_wall, z0 + LIP_FLAT + LIP_IN), (x_wall - d * 0.5, z0 + LIP_FLAT + LIP_IN)])
        m = Manifold.extrude(B.to_cs(lip), OY - w - split)
        lid = lid + m.transform(np.array([[1, 0, 0, 0], [0, 0, 1, split], [0, 1, 0, 0]], float))

    # ---- main hinge
    reach = BARREL_R / np.sqrt(2)                   # column width that leaves no overhang under a barrel
    for hx in ((cx,) if g.get("trial") else (HINGE_X, OX - HINGE_X)):
        a, c = hx - BARREL_W / 2, hx + BARREL_W / 2
        for x0, x1 in ((a - GAP - SUPPORT_W, a - GAP), (c + GAP, c + GAP + SUPPORT_W)):
            base = base + block(x0, x1, OY - 0.5, ay + reach, 0, min(g["rim"], az))
            base = base + block(x0, x1, OY + 0.2, ay + reach, 0, az) + ycyl(BARREL_R, x0, x1, ay, az)
        base = base + ycyl(AXLE_R, a - GAP - 1, c + GAP + 1, ay, az)
        arm = block(a, c, OY - 0.5, ay + reach, max(g["lid_rim"], az), T)
        arm = arm + block(a, c, OY + 0.2, ay + reach, az, T) + ycyl(BARREL_R, a, c, ay, az)
        lid = lid + arm - ycyl(AXLE_R + GAP, a - 1, c + 1, ay, az)

    # ---- latch hinge on the lid half
    # root bar behind the barrel, tied into the top plate
    lid = lid + block(cx - half, cx + half, 1.3, w + EDGE, T - 4.5, T)
    lid = lid + block(cx - half, cx + half, 1.3, w + EDGE + 1.0, T - B.LID_TOP, T)
    for x0, x1 in ((cx - half, cx - k1 - GAP), (cx - L_MID, cx + L_MID), (cx + k1 + GAP, cx + half)):
        lid = lid + ycyl(L_BARREL_R, x0, x1, ly, lz) + block(x0, x1, ly, 1.8, T - 4.5, T)
        lid = lid + block(x0, x1, ly - L_BARREL_R / np.sqrt(2), ly, T - L_BARREL_R, T)
    lid = lid + ycyl(L_AXLE_R, cx - k1 - GAP - 1, cx + k1 + GAP + 1, ly, lz)

    # ---- latch, drawn shut
    y_out, y_in = ly - L_BARREL_R, ly - L_BARREL_R + L_T
    tw = b - 0.6                                    # centre tongue half width
    ai = b + 1.0 + 0.4                              # spring arm inner face
    root = lz - 5.0
    latch = block(cx - ai - ARM_W, cx + ai + ARM_W, y_out, y_in, root - 2.5, root + 1.0)
    for x0, x1 in ((cx - k1, cx - k0), (cx + k0, cx + k1)):
        latch = latch + ycyl(L_BARREL_R, x0, x1, ly, lz) + block(x0, x1, y_out, y_in, root, lz) + block(x0, x1, y_out, ly, lz - 2.6, lz)
    latch = latch + block(cx - tw, cx + tw, y_out, y_in, lz - TIP, root)
    tip_z = root - 2.5 - ARM_L + 2.5
    for sgn in (-1, 1):
        x0, x1 = sorted((cx + sgn * ai, cx + sgn * (ai + ARM_W)))
        latch = latch + block(x0, x1, y_out, y_in, tip_z, root)
        n = ai - 0.1
        bead = Polygon([(ai + ARM_W, y_in - 0.5), (n, y_in - 0.5), (n, -2.0), (b + 1.0 - SNAP, -0.95), (b + 1.0 - SNAP, -0.7),
                        (b + 1.0 - SNAP + 0.4, -0.3), (ai + ARM_W, -0.3)])
        bead = Polygon([(cx + sgn * x, y) for x, y in bead.exterior.coords])
        latch = latch + B.extrude(bead, 5.0, tip_z)
    hz = zc - 0.25
    hook = Polygon([(y_in - 0.5, hz - HOOK_H), (0.2, hz - HOOK_H), (1.0, hz - HOOK_H + 0.8), (1.0, hz), (y_in - 0.5, hz)])
    latch = latch + xprism(hook, cx - HOOK_W / 2, cx + HOOK_W / 2)
    latch = latch - ycyl(L_AXLE_R + GAP, cx - k1 - 1, cx + k1 + 1, ly, lz)
    return base, lid, latch


def pose(g, lid, latch, lid_deg, latch_deg):
    """lid_deg 0 = shut, 180 = open flat. latch_deg 0 = shut, 90 = swung out (as printed)."""
    la = turn_x(latch, -latch_deg, *g["latch_axis"])
    return turn_x(lid, -lid_deg, *g["axis"]), turn_x(la, -lid_deg, *g["axis"])


def load(name):
    t = trimesh.load(B.MODELS / f"{name}.stl")
    return Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def boards(g):
    """The four quarters (with their pads) as they sit in the shut case, resting on the lips."""
    shape = B.quarter_outline()[0]
    q = B.extrude(shape, B.BOARD_T + B.RIDGE_H + B.PAD_BOARD)
    x = B.BOX_WALL + B.SLIDE + 0.2 + B.KNOB_DEPTH
    y = B.BOX_WALL + B.SLIDE + 0.2
    # a quarter's edge meets the 45 deg slope after the side clearance is used up
    z = g["lid_rim"] + LIP_FLAT + LIP_IN - (B.SLIDE + 0.2) + 0.05
    t = B.BOARD_T + B.RIDGE_H + B.PAD_BOARD
    return sum((q.translate((x, y, z + i * t)) for i in range(1, 4)), q.translate((x, y, z)))


def main():
    g = layout()
    base, lid, latch = build_case(g)
    vol = lambda a, b: max((a ^ b).volume(), 0.0)
    L, W, H = g["tray"]
    s = B.BOX_WALL + B.SLIDE
    tray = load("cassette")
    trays = [tray.translate((s, s + i * (W + B.CAS_GAP), B.BOX_FLOOR + 0.05)) for i in (0, 1)]
    stack = boards(g)
    chk = {}
    chk["shut_overlap"] = vol(base, lid) + vol(base, latch) + vol(lid, latch)
    chk["trays_in_shut_case"] = sum(vol(t, m) for t in trays for m in (base, lid, latch))
    chk["boards_in_shut_case"] = sum(vol(stack, m) for m in (base, lid, latch)) + sum(vol(stack, t) for t in trays)
    # whole opening swing with the boards riding in the lid half
    worst = 0.0
    for a in list(np.arange(0, 6, 0.5)) + list(range(6, 181, 3)):
        l, la = pose(g, lid, latch, a, 90)
        bd = turn_x(stack, -a, *g["axis"])
        worst = max(worst, vol(base, l) + vol(base, la) + vol(base, bd), sum(vol(t, bd + l) for t in trays))
    chk["opening_swing_worst"] = worst
    # latch swing: away from the snap itself nothing may touch
    sweep = {}
    for a in (0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30, 45, 60, 75, 90):
        _, la = pose(g, lid, latch, 0, a)
        sweep[a] = round(vol(la, base) + vol(la, lid), 3)
    chk["latch_swing_overlap_by_degree"] = sweep
    chk["latch_rubs_only_at_snap"] = all(v < 1e-3 for a, v in sweep.items() if a == 0 or a >= 10)
    # the hook must stop the lid lifting, the lips must stop the boards dropping, the tray lid gap must hold pieces
    l, la = pose(g, lid, latch, 1.0, 0)
    chk["hook_blocks_lid_at_1_degree"] = vol(la, base)
    chk["lips_block_boards_dropping_1mm"] = vol(stack.translate((0, 0, -1.0)), lid)
    chk["lips_still_hold_when_boards_shift_sideways"] = min(vol(stack.translate((d, 0, -2.0)), lid) for d in (-0.45, 0.45))
    rise = H - B.CAS_FLOOR - B.PAWN[1] + (g["lid_rim"] - B.BOX_FLOOR - H) + LIP_FLAT + LIP_IN + STACK_SLACK
    chk["most_a_pawn_can_rise"] = round(rise, 2)
    assert rise < B.SEAT_H, rise
    # as printed: open flat, latch out
    pl, pla = pose(g, lid, latch, 180, 90)
    printed = base + pl + pla
    solids = printed.decompose()
    bb = printed.bounding_box()
    span = (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2])
    floor = [round(m.bounding_box()[2], 3) for m in (base, pl, pla)]
    chk["separate_moving_parts_as_printed"] = len(solids)
    chk["each_part_sits_on_the_bed_z"] = floor
    zero = ("shut_overlap", "trays_in_shut_case", "boards_in_shut_case", "opening_swing_worst")
    E, I = 2800.0, L_T * ARM_W ** 3 / 12            # PLA modulus, MPa
    force = 3 * E * I * SNAP / ARM_L ** 3
    rep = dict(units="mm", pads=dict(board_quarter=B.PAD_BOARD, flat=B.PAD_FLAT, note="from a matching eBay listing (0.04 inch), not measured"),
               closed_outer=dict(body=(round(g["OX"], 1), round(g["OY"], 1), round(g["top"], 1)),
                                 depth_with_hinge_and_latch=round(g["axis"][0] + BARREL_R + L_OUT + L_BARREL_R, 1)),
               as_printed=[round(v, 1) for v in span],
               board_space=round(g["stack"] + STACK_SLACK, 1),
               latch=dict(arm_strain_pct=round(150 * ARM_W * SNAP / ARM_L ** 2, 2), side_force_per_arm_N=round(force, 1),
                          note="hand calculation, E = 2800 MPa; not a strength test"),
               checks_mm3={k: (round(v, 4) if isinstance(v, float) else v) for k, v in chk.items()})
    print(json.dumps(rep, indent=1))
    for m, n in ((base, "case-tray-half"), (lid, "case-board-half"), (latch, "case-latch"), (printed, "case-as-printed")):
        t = B.to_trimesh(m)
        assert t.is_watertight, n
        t.export(B.MODELS / f"{n}.stl")
    (B.REPORTS / "hinged-case.json").write_text(json.dumps(rep, indent=2))
    assert all(chk[k] < 1e-2 for k in zero), chk
    assert chk["latch_rubs_only_at_snap"] and len(solids) == 3 and max(map(abs, floor)) < 1e-3, chk
    assert min(chk["hook_blocks_lid_at_1_degree"], chk["lips_block_boards_dropping_1mm"],
               chk["lips_still_hold_when_boards_shift_sideways"]) > 0.5, chk
    assert max(span[:2]) <= BED - 4, span
    # small trial: same hinge, latch and lips, no contents
    tg = trial_layout(g)
    tb, tl, tla = build_case(tg)
    bad = vol(tb, tl) + vol(tb, tla) + vol(tl, tla)
    for a in range(0, 181, 3):
        l, la = pose(tg, tl, tla, a, 90)
        bad = max(bad, vol(tb, l) + vol(tb, la))
    pl2, pla2 = pose(tg, tl, tla, 180, 90)
    trial = tb + pl2 + pla2
    assert bad < 1e-2 and len(trial.decompose()) == 3, bad
    save_plate(trial, "00-hinge-latch-trial")
    save_plate(printed, "06-hinged-case")


def save_plate(m, name):
    bb = m.bounding_box()
    t = B.to_trimesh(m)
    assert t.is_watertight, name
    t.apply_translation([BED / 2 - (bb[0] + bb[3]) / 2, BED / 2 - (bb[1] + bb[4]) / 2, 0])
    scene = trimesh.Scene()
    scene.add_geometry(t, node_name=name, geom_name=name)
    scene.export(B.PLATES / f"{name}.3mf")


if __name__ == "__main__":
    main()
