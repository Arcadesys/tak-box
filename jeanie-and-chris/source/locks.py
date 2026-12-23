"""Travel lock: a bar on the front and back of the box slides through loops on the base and
over hooked feet on the lid. The lid cannot lift until both bars are slid 11 mm.

Local frame of the front lock: x along the wall from its middle, u outward from the wall, z up
from the bottom of the closed box. World y = -u. The back lock is the same turned 180 degrees.
"""
from __future__ import annotations

import math

import numpy as np
from manifold3d import CrossSection, Manifold

TRAVEL = 11.0                    # slide from locked to open
LUGS = (-22.0, 0.0, 22.0)        # hooked feet on the lid
LUG_W = 10.0
LOOPS = ((-46.0, 8.0), (-33.0, 10.0), (-11.0, 10.0), (11.0, 10.0), (33.0, 10.0))  # centre, width
LOOP_U = 9.0                     # how far the lock stands out from the wall
WIN_U, WIN_Z = (2.7, 7.2), (2.0, 9.5)          # opening the bar runs through
BAR_U, BAR_Z = (3.0, 7.0), (2.2, 9.3)
WEB_U = 5.2                      # the bar is thinned to WEB_U..7.0 between its teeth
LUG_U = (0.3, 2.7)
FOOT_U, FOOT_Z = 4.9, 0.5
SLOPE_Z = 4.3                    # height where the foot's 45 degree face meets the lug
TOOTH_GAP = 0.2                  # tooth to foot, measured vertically
FINGER_T = 3.8                   # springy tail that carries the click
NUB_H, NUB_ANGLE, NUB_X = 0.9, 50.0, -50.15    # click bump on top of the tail, just outside the last loop
HANDLE = (38.3, 50.0)


def prism_x(pts, x0, x1):
    """Extrude a (u, z) polygon along x."""
    p = np.array([(-u, z) for u, z in pts], float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) < 0:
        p = p[::-1]
    m = Manifold.extrude(CrossSection([p]), x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def prism_u(pts, u0, u1):
    """Extrude an (x, z) polygon outward from u0 to u1."""
    p = np.array(pts, float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) < 0:
        p = p[::-1]
    m = Manifold.extrude(CrossSection([p]), u1 - u0)
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, -1, -u0], [0, 1, 0, 0]], float))


def block(x0, x1, u0, u1, z0, z1):
    return prism_x([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], x0, x1)


def loops(seam):
    """Base side: closed loops, printed upright. The 4.5 mm window roof is a short bridge."""
    out = Manifold()
    for c, w in LOOPS:
        a, b, k = c - w / 2, c + w / 2, 1.2
        pts = [(x, y, z) for x, y, z in (
            [(x, 0.5, z) for x in (a, b) for z in (0, seam)] +
            [(x, -(LOOP_U - k), z) for x in (a, b) for z in (0, seam - k)] +
            [(x, -LOOP_U, z) for x in (a + k, b - k) for z in (0, seam - k)] +
            [(x, -(LOOP_U - k), seam) for x in (a + k, b - k)] + [(x, 0.5, seam) for x in (a, b)])]
        out += Manifold.hull_points(np.array(pts, float))
    return out, block(-60, 60, *WIN_U, *WIN_Z)


def lugs(seam, top):
    """Lid side: ribs up the wall ending in feet that hook outward under the bar."""
    out = Manifold()
    for c in LUGS:
        a, b = c - LUG_W / 2, c + LUG_W / 2
        out += block(a, b, *LUG_U, FOOT_Z, seam + 1)
        out += block(a, b, -0.3, LUG_U[1], seam, top)
        out += prism_x([(LUG_U[0] + 1, FOOT_Z), (FOOT_U, FOOT_Z), (FOOT_U, SLOPE_Z - (FOOT_U - LUG_U[1])),
                        (LUG_U[1], SLOPE_Z), (LUG_U[0] + 1, SLOPE_Z)], a, b)
    return out


def bar(shift=0.0):
    """One bar in its locked position (shift=TRAVEL is open). Prints flat on its outer face."""
    z0, z1 = BAR_Z
    tail_root = LUGS[0] - LUG_W / 2
    m = block(tail_root, HANDLE[0] + 1, WEB_U, BAR_U[1], z0, z1)
    e = SLOPE_Z + TOOTH_GAP                                     # tooth face: z = e - (u - 2.7)
    tooth = [(BAR_U[0], z1), (BAR_U[0], e - (BAR_U[0] - LUG_U[1])), (LUG_U[1] + e - z0, z0), (BAR_U[1], z0), (BAR_U[1], z1)]
    for c in LUGS:
        m += prism_x(tooth, c - LUG_W / 2, c + LUG_W / 2)
    # springy tail with the click bump
    run = NUB_H / math.tan(math.radians(NUB_ANGLE))
    n = NUB_X
    tip = n - 2 * run - 0.6 - 1.4
    m += prism_u([(tail_root + 0.5, z1), (n, z1), (n - run, z1 + NUB_H), (n - run - 0.6, z1 + NUB_H), (n - 2 * run - 0.6, z1),
                  (tip + 0.8, z1), (tip, z1 - 0.8), (tip, z1 - FINGER_T + 0.8), (tip + 0.8, z1 - FINGER_T),
                  (tail_root - 1.5, z1 - FINGER_T), (tail_root, z1 - FINGER_T - 1.5), (tail_root + 0.5, z1 - FINGER_T - 1.5)], WEB_U, BAR_U[1])   # thin, so the end foot can rise past it
    # handle: finger grooves on the outside, big enough to find by touch
    h0, h1 = HANDLE
    handle = prism_u([(h0, 0.7), (h1 - 1.5, 0.7), (h1, 2.2), (h1, 9.5), (h1 - 1.5, 11.0), (h0, 11.0)], 0.8, BAR_U[1])
    for g in (h0 + 2.2, h0 + 5.2, h0 + 8.2):
        handle -= block(g - 0.8, g + 0.8, BAR_U[1] - 1.0, BAR_U[1] + 1, 0, 12)
    return (m + handle).translate((shift, 0, 0))


def both(m, OX, OY):
    """Copy a front part to the front and the back of the box."""
    front = m.translate((OX / 2, 0, 0))
    back = m.rotate((0, 0, 180)).translate((OX / 2, OY, 0))
    return front + back


def check(base, lid, seam, OX, OY):
    """Rigid clearance and motion checks. lid is in its own frame (rim at z=0). Volumes in mm3."""
    v = lambda a, b: round(abs((a ^ b).volume()), 4)
    shut, open_ = both(bar(), OX, OY), both(bar(TRAVEL), OX, OY)
    at = lambda h: lid.translate((0, 0, seam + h))
    lifts = (0, 0.25, 0.5, 1, 2, 4, 6, 8, 10, 11, 12, 16, 24, 32, 42)
    out = dict(
        shut=dict(lid_base=v(at(0), base), bars_base=v(shut, base), bars_lid=v(shut, at(0))),
        locked_overlap_by_lift={str(h): v(shut, at(h)) for h in (0.1, 0.5, 1, 2)},
        open_lift_path_overlap=max(max(v(open_, at(h)), v(base, at(h))) for h in lifts),
        slide_overlap_with_lid=max(v(both(bar(s), OX, OY), at(0)) for s in np.linspace(0, TRAVEL, 12)),
        slide_overlap_with_base=[v(both(bar(s), OX, OY), base) for s in np.linspace(0, TRAVEL, 12)],
        one_bar_shut_overlap_at_1mm=v(bar().translate((OX / 2, 0, 0)), at(1)),
    )
    assert max(out["shut"].values()) < 1e-3, out
    assert out["locked_overlap_by_lift"]["1"] > 5, out           # locked: the lid is blocked
    assert out["open_lift_path_overlap"] < 1e-3, out             # open: the lid lifts straight off
    assert out["slide_overlap_with_lid"] < 1e-3, out
    assert out["slide_overlap_with_base"][0] < 1e-3 and max(out["slide_overlap_with_base"][1:-1]) > 0, out   # the click
    return out


def strength():
    """Hand calculation, PLA. Load is the pull on the lid shared by six feet."""
    E = 3000.0
    width = BAR_U[1] - WEB_U
    flex = BAR_Z[1] + NUB_H - WIN_Z[1]
    L = (LUGS[0] - LUG_W / 2) - (NUB_X - 1.1)
    F = 3 * E * (width * FINGER_T ** 3 / 12) * flex / L ** 3
    pull = [F * (math.tan(a) + mu) / (1 - mu * math.tan(a)) for a in [math.radians(NUB_ANGLE)] for mu in (0.2, 0.35)]
    # weakest section: the lug, bent across its layers by the foot, as if the wall behind gave no help
    t = LUG_U[1] - LUG_U[0]
    arm = (LUG_U[1] + FOOT_U) / 2 - sum(LUG_U) / 2
    stress_per_N = 1 / (LUG_W * t) + arm * 6 / (LUG_W * t * t)
    return dict(young_MPa=E, tail_flex_mm=round(flex, 2), tail_strain_percent=round(150 * FINGER_T * flex / L ** 2, 2),
                slide_force_per_bar_N=[round(p, 1) for p in pull],
                lug_layer_stress_MPa_per_N_on_one_foot=round(stress_per_N, 3),
                lid_pull_N_at_15_MPa=round(6 * 15 / stress_per_N))
