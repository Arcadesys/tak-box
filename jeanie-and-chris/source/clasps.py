"""Pencil-box clasp: a clip hangs from the lid on the front and the back, swings down, and
clicks its hook under a ledge on the base.

Local frame of the front clasp: x along the wall from its middle, u outward from the wall, z up
from the bottom of the closed box. World y = -u. The back clasp is the same turned 180 degrees.
"""
from __future__ import annotations

import math

import numpy as np
from manifold3d import CrossSection, Manifold
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

CLIP_W = 24.0
SIDE = 0.45                      # gap between the clip and its neighbours, each side
EAR_W = 5.0                      # lid ears that hold the hinge pin
PIVOT = (3.4, 40.0)              # hinge pin centre (u, z)
KNUCKLE_R = 3.0
PIN_D, EAR_HOLE, CLIP_HOLE = 3.0, 3.15, 3.5
PIN_HEAD = 3.35                  # the last 4 mm of the pin tapers up to this, so it wedges in the ear
ARM_U = (6.1, 7.6)               # the 1.5 mm springy arm
LEDGE_U, LEDGE_Z = (4.6, 5.6), 8.0             # the edge the hook sits under
RECESS_Z = 8.9                   # hollow behind the edge that takes the click bump
HOOK_GAP = 0.15
BUMP = 0.30                      # bump height above the edge; the swing adds a little (see click_flex)
BUMP_U = (3.0, 4.2)
HOOK_BOTTOM = 4.6
CHEEK_U = 7.6                    # base cheeks beside the clip stop bag knocks from the side
LIP_U = 10.4                     # finger lip on the clip


def prism_x(shape, x0, x1):
    """Extrude a shapely (u, z) polygon along x."""
    loops = [np.array([(-u, z) for u, z in r.coords[:-1]]) for r in (shape.exterior, *shape.interiors)]
    for i, p in enumerate(loops):
        area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))
        if (area < 0) == (i == 0):
            loops[i] = p[::-1]
    m = Manifold.extrude(CrossSection(loops), x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def disc(d):
    return Point(PIVOT).buffer(d / 2, quad_segs=24)


def catch(seam):
    """Base side. The ledge is the roof of a pocket, so it prints as a short bridge between the cheeks."""
    half = CLIP_W / 2 + SIDE
    k = 1.2
    cheek = Polygon([(-0.5, 0), (CHEEK_U - k, 0), (CHEEK_U, k), (CHEEK_U, seam - k), (CHEEK_U - k, seam), (-0.5, seam)])
    ledge = box(-0.5, LEDGE_Z, LEDGE_U[1], seam).difference(box(0, 0, LEDGE_U[0], RECESS_Z))
    return (prism_x(cheek, -half - EAR_W, -half) + prism_x(cheek, half, half + EAR_W)
            + prism_x(ledge, -half - 0.1, half + 0.1))


def ears(top):
    """Lid side. They run up to the top of the lid, so they start on the bed when it prints upside down."""
    half = CLIP_W / 2 + SIDE
    u, z = PIVOT
    side = unary_union([disc(2 * KNUCKLE_R), box(-0.4, z, u + KNUCKLE_R, top),
                        Polygon([(-0.4, z - 2 * KNUCKLE_R - 3), (u, z - KNUCKLE_R), (u, z), (-0.4, z)])])
    side = side.difference(disc(EAR_HOLE))
    return prism_x(side, -half - EAR_W, -half) + prism_x(side, half, half + EAR_W)


def hook_top(u, extra=0.0):
    """Hook face: an arc about the hinge, so a pull on the lid does not swing the clip open."""
    ref = math.hypot(LEDGE_U[1] - PIVOT[0], PIVOT[1] - (LEDGE_Z - HOOK_GAP))
    return PIVOT[1] - math.sqrt((ref - extra) ** 2 - (u - PIVOT[0]) ** 2)


def clip_profile():
    u, z = PIVOT
    a0, a1 = ARM_U
    # top: a solid bend from the knuckle into the arm
    top = unary_union([disc(2 * KNUCKLE_R), Polygon([(u, z + KNUCKLE_R), (a1 - 1.6, z + KNUCKLE_R), (a1, z + KNUCKLE_R - 1.6),
                                                     (a1, z - 4), (a0, z - 4), (a0 - 0.6, z - 2.6), (u, z - 2.6)])])
    arm = box(a0, HOOK_BOTTOM, a1, z)
    b0, b1 = BUMP_U
    face = [(q, hook_top(q)) for q in np.linspace(a1, b1 + BUMP + HOOK_GAP, 8)]
    b = BUMP + HOOK_GAP
    bump = [(b1, hook_top(b1, b)), (b0 + 0.6, hook_top(b0 + 0.6, b)), (b0, hook_top(b0, b) - 0.6)]
    hook = Polygon(face + bump + [(b0, HOOK_BOTTOM + 1.2), (b0 + 1.2, HOOK_BOTTOM), (a1, HOOK_BOTTOM)])
    fillet = Polygon([(a0, hook_top(a0) - 0.5), (a0 + 0.2, hook_top(a0) - 0.5), (a0 + 0.2, hook_top(a0) + 1.0), (a0, hook_top(a0) + 1.0)])
    lip = Polygon([(a1 - 0.4, 15.0), (a1, 15.0), (LIP_U, 11.2), (LIP_U, 9.6), (LIP_U - 0.6, 9.0), (a1, 8.2), (a1 - 0.4, 8.2)])
    return unary_union([top, arm, hook, fillet, lip]).difference(disc(CLIP_HOLE))


def clip(open_deg=0.0):
    m = prism_x(clip_profile(), -CLIP_W / 2, CLIP_W / 2)
    if open_deg:
        u, z = PIVOT
        m = m.translate((0, u, -z)).rotate((-open_deg, 0, 0)).translate((0, -u, z))
    return m


def pin():
    """Along x, with a flat so it prints lying down. The wide end goes in last."""
    half = CLIP_W / 2 + SIDE + EAR_W
    m = Manifold.cylinder(2 * half - 4, PIN_D / 2, PIN_D / 2, 48)
    m += Manifold.cylinder(4, PIN_D / 2, PIN_HEAD / 2, 48).translate((0, 0, 2 * half - 4))
    m = m.transform(np.array([[0, 0, 1, -half], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    flat = Manifold.cube((100, 10, 10)).translate((-50, -5, -10 - PIN_D / 2 + 0.35))
    return (m - flat).translate((0, -PIVOT[0], PIVOT[1]))


def both(m, OX, OY):
    """Copy a front part to the front and the back of the box."""
    return m.translate((OX / 2, 0, 0)) + m.rotate((0, 0, 180)).translate((OX / 2, OY, 0))


def check(base, lid, seam, OX, OY):
    """Rigid clearance and motion checks. lid is in its own frame (rim at z=0). Volumes in mm3."""
    v = lambda a, b: round(abs((a ^ b).volume()), 4)
    at = lambda h: lid.translate((0, 0, seam + h))
    clips = lambda deg, h=0: both(clip(deg), OX, OY).translate((0, 0, h))
    swing = {str(d): v(clips(d), base) for d in (0, 1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 45, 60, 90)}
    lifts = (0, 0.5, 1, 2, 4, 6, 8, 10, 12, 16, 24, 32, 42)
    out = dict(
        shut=dict(lid_base=v(at(0), base), clips_base=v(clips(0), base), clips_lid=v(clips(0), at(0))),
        swing_overlap_with_base_by_degree=swing,
        swing_overlap_with_lid=max(v(clips(d), at(0)) for d in (0, 5, 10, 20, 30, 45, 60, 80, 90)),
        shut_overlap_by_lift={str(h): v(clips(0, h), base) for h in (0.1, 0.5, 1, 2)},
        open_lift_path_overlap=max(max(v(clips(30, h), base), v(at(h), base)) for h in lifts),
    )
    assert max(out["shut"].values()) < 1e-3, out
    assert out["shut_overlap_by_lift"]["1"] > 5, out                          # shut: the lid is blocked
    assert out["open_lift_path_overlap"] < 1e-3, out                          # open: the lid lifts straight off
    assert out["swing_overlap_with_lid"] < 1e-3, out
    assert max(list(swing.values())[1:6]) > 0.05 and max(swing[k] for k in ("10", "15", "20", "30", "45", "60", "90")) < 1e-3, out
    return out


def click_flex():
    """How far the hook must spring down for the bump to pass the edge, over the whole swing."""
    from shapely.affinity import rotate
    worst = 0.0
    for deg in np.arange(0, 6, 0.1):
        under = rotate(clip_profile(), deg, origin=PIVOT).intersection(box(LEDGE_U[0], 0, LEDGE_U[1], LEDGE_Z + 1))
        worst = max(worst, under.bounds[3] - LEDGE_Z if not under.is_empty else 0.0)
    return worst


def strength():
    """Beam estimate of the C-shaped clip, PLA at 3000 MPa. Printed on its side, so it bends along its layers."""
    E, t = 3000.0, ARM_U[1] - ARM_U[0]
    I, Z = CLIP_W * t ** 3 / 12, CLIP_W * t ** 2 / 6
    a = (ARM_U[0] + ARM_U[1]) / 2 - PIVOT[0]                                  # arm offset from the line of pull
    L = PIVOT[1] - LEDGE_Z
    per_N = (a * a * L + a ** 3 / 3) / (E * I)                                # mm the hook drops per newton
    flex = click_flex()
    F = flex / per_N
    push = [F * (1 + mu) / (1 - mu) for mu in (0.15, 0.3)]                    # 45 degree bump
    limit = 40.0 / (a / Z + 1 / (CLIP_W * t))
    return dict(young_MPa=E, click_flex_mm=round(flex, 2), click_strain_percent=round(100 * F * a / Z / E, 2),
                push_to_click_N=[round(p, 1) for p in push],
                two_clip_pull_N_at_40_MPa=round(2 * limit), hook_drop_mm_at_that_pull=round(limit * per_N, 2),
                hook_drop_mm_per_10N_on_one_clip=round(10 * per_N, 2))
