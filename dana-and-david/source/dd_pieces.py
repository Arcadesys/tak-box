"""Dana and David pieces: a pencil team and a wrench team (flats + pawns).

Same sizes as the Jeanie and Chris set, so the trays, box and case are shared:
20 x 20 x 8 mm flats with a 0.6 mm imprint on both faces, and a 25.4 mm pawn
whose 12.6 mm foot drops into the round tray seat (13.2 mm).

    python dana-and-david/source/dd_pieces.py

Writes models/*.stl and reports/pieces.json.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

PKG = Path(__file__).resolve().parents[1]
JC_SOURCE = PKG.parent / "jeanie-and-chris" / "source"
sys.path.insert(0, str(JC_SOURCE))
import build as B  # noqa: E402
import pieces as JC  # noqa: E402

MODELS, REPORTS = PKG / "models", PKG / "reports"
TEAMS = ("pencil", "wrench")
KNURLED = "wrench"          # the wrench flats get the knurled edge, like a tool handle
H = B.PAWN[1]               # 25.4
FOOT_R = 6.3                # the tray seat is 13.2 mm across
SEG = 96


# ------------------------------------------------------------------ helpers
def revolve(pts):
    """Revolve an (r, z) outline about Z."""
    return Manifold.revolve(CrossSection([np.array(pts, float)]), SEG)


def upright(geom, thick):
    """Extrude an (x, z) shape along Y, centred on y = 0."""
    return B.extrude(geom, thick).translate((0, 0, -thick / 2)).rotate((90, 0, 0))


def foot(top_r, top_z):
    """Pawn foot: a round disc, then a cone in to the body. Nothing overhangs."""
    return revolve([(0, 0), (FOOT_R - 0.4, 0), (FOOT_R, 0.4), (FOOT_R, 2.6), (FOOT_R - 0.6, 3.2),
                    (top_r, top_z), (0, top_z)])


# -------------------------------------------------------------------- pawns
BARREL_R = 4.9              # pencil hexagon, centre to corner (8.5 mm across the flats)
CONE_Z = 13.6               # sharpening starts here on the corners
LEAD_Z = 20.6
TIP_R = 1.0                 # blunt, so it is strong and not sharp


def pencil_pawn():
    """A pencil standing point up. The hexagon cut by a cone gives the real scalloped edge."""
    slope = (BARREL_R - TIP_R) / (H - 0.6 - CONE_Z)
    r = lambda z: BARREL_R - slope * (z - CONE_Z)  # noqa: E731
    barrel = Manifold.extrude(CrossSection.circle(BARREL_R, 6), H).translate((0, 0, 1))
    sharpen = revolve([(0, 0), (9, 0), (9, CONE_Z - 0.9), (BARREL_R + 0.5, CONE_Z - 0.9), (BARREL_R - 0.45, CONE_Z),
                       (r(LEAD_Z) - 0.1, LEAD_Z), (r(LEAD_Z) - 0.5, LEAD_Z + 0.4),
                       (TIP_R, H - 0.6), (TIP_R - 0.5, H), (0, H)])
    return foot(BARREL_R - 0.6, 5.2) + (barrel ^ sharpen)


HEAD_R, HEAD_Z = 7.4, H - 7.4
JAW_W, JAW_TILT = 5.6, 15.0
HANDLE_W, WRENCH_T = 6.4, 5.6


def wrench_outline():
    """Front view (x, z) of an open-end wrench, jaw up. 45 degree shoulders, so no supports."""
    head = Point(0, HEAD_Z).buffer(HEAD_R, quad_segs=32)
    k = HEAD_R * math.sqrt(0.5)
    shoulders = Polygon([(k, HEAD_Z - k), (-k, HEAD_Z - k), (0, HEAD_Z - 2 * k)])
    solid = unary_union([head, shoulders, box(-HANDLE_W / 2, 1, HANDLE_W / 2, HEAD_Z)])
    solid = solid.buffer(1.0, quad_segs=8).buffer(-1.0, quad_segs=8)       # soften the inner corners
    w = JAW_W / 2
    jaw = Polygon([(-w, 20), (-w, -0.4), (-w * 0.45, -2.2), (w * 0.45, -2.2), (w, -0.4), (w, 20)])
    jaw = affinity.translate(affinity.rotate(jaw, -JAW_TILT, origin=(0, 0)), 0, HEAD_Z)
    return solid.difference(jaw).buffer(-0.4).buffer(0.4, quad_segs=8)


def wrench_pawn():
    shape = wrench_outline()
    c = 0.5                                                                # chamfered front and back edges
    body = upright(shape, WRENCH_T - 2 * c)
    for i in range(1, 11):
        body += upright(shape.buffer(-c * i / 10), WRENCH_T - 2 * c + 2 * c * i / 10)
    return foot(3.4, 6.0) + body


# ----------------------------------------------------------------- imprints
def pencil_imprint():
    """Area to recess: eraser, ferrule, ridged barrel, bare wood and lead, on the diagonal."""
    w = 2.85
    eraser = unary_union([box(-9.2, -w, -7.0, w).buffer(-0.8).buffer(0.8), box(-8.2, -w, -7.0, w)])
    ferrule = box(-6.2, -w, -4.8, w)
    lobes = [affinity.scale(Point(1.8, s * w * 2 / 3).buffer(w / 3, quad_segs=16), 1.4, 1) for s in (-1, 0, 1)]
    barrel = unary_union([box(-4.0, -w, 1.8, w)] + lobes)                  # scalloped edge, like a sharpened pencil
    ridges = unary_union([LineString([(-3.0, s * w / 3), (1.0, s * w / 3)]).buffer(0.4) for s in (-1, 1)])
    cone = Polygon([(1.8, w), (3.0, w), (9.8, 0.6), (9.8, -0.6), (3.0, -w), (1.8, -w)])
    wood = cone.difference(barrel.buffer(0.8)).difference(box(6.6, -5, 7.4, 5))   # raised line before the lead
    wood = wood.buffer(-0.3).buffer(0.3, join_style=2)                     # drop slivers too thin to print
    shape = affinity.translate(unary_union([eraser, ferrule, barrel.difference(ridges), wood]), -0.1, 0)
    return affinity.rotate(shape, 225, origin=(0, 0))                      # point down and to the left, as if drawing


def wrench_imprint():
    """Area to recess: open jaw at one end, ring at the other."""
    head = Point(0, 0).buffer(4.7, quad_segs=24)
    jaw = Polygon([(-1.8, 9), (-1.8, -0.2), (-0.8, -1.4), (0.8, -1.4), (1.8, -0.2), (1.8, 9)])
    head = affinity.translate(head.difference(affinity.rotate(jaw, -15, origin=(0, 0))), 0, 6.0)
    ring = affinity.translate(Point(0, 0).buffer(3.6, quad_segs=24), 0, -7.2)
    nut = affinity.translate(Polygon([(2.0 * math.cos(math.radians(a)), 2.0 * math.sin(math.radians(a)))
                                      for a in range(0, 360, 60)]), 0, -7.2)
    shape = unary_union([head, ring, box(-1.6, -7.2, 1.6, 6 - 2.2)])
    shape = shape.buffer(0.8, quad_segs=8).buffer(-0.8, quad_segs=8).difference(nut)
    shape = affinity.scale(shape, 0.92, 0.92, origin=(0, 0))
    shape = affinity.translate(shape, 0, -(shape.bounds[1] + shape.bounds[3]) / 2)
    return affinity.rotate(shape, -45, origin=(0, 0))


IMPRINTS = {"pencil": pencil_imprint, "wrench": wrench_imprint}
PAWNS = {"pencil": pencil_pawn, "wrench": wrench_pawn}


# ------------------------------------------------------------------- checks
def load(path):
    t = trimesh.load(path)
    return t, Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def measure(name, check_overhang=False):
    t, m = load(MODELS / f"{name}.stl")
    assert t.is_watertight and len(m.decompose()) == 1, name
    out = dict(name=name, watertight=True, solids=1, volume_mm3=round(float(t.volume), 1),
               size_mm=np.round(t.extents, 2).tolist())
    if check_overhang:
        # faces that lean out more than 45 degrees, leaving out the face on the bed
        low = (t.face_normals[:, 2] < -math.sin(math.radians(46))) & (t.triangles_center[:, 2] > 0.05)
        out["overhang_past_45deg_mm2"] = round(float(t.area_faces[low].sum()), 3)
        zs = np.arange(0.5, H - 1.0, 0.25)
        out["smallest_cross_section_mm2"] = round(min(m.slice(float(z)).area() for z in zs), 2)
    return out


def imprint_check(team):
    """Thinnest groove and thinnest raised line, by opening and closing the shape; plus the rim left over."""
    s = IMPRINTS[team]()
    lost = lambda g, d: g.difference(g.buffer(-d / 2).buffer(d / 2 * 1.02)).area  # noqa: E731
    face = box(-9.4, -9.4, 9.4, 9.4)
    return dict(area_mm2=round(s.area, 1), rim_to_edge_mm=round(face.exterior.distance(s), 2),
                groove_area_under_0_8mm=round(lost(s, 0.8), 2),
                raised_area_under_0_7mm=round(lost(face.difference(s), 0.7), 2))


def tray_check(tray_stl, geometry):
    """A full set of each team in the tray, flats pushed into a corner, pawn at 24 angles."""
    _, tray = load(tray_stl)
    rep = json.loads(Path(geometry).read_text())["cassette"]
    wells, (sx, sy) = rep["wells"], rep["pawn_seat"]["centre"]
    z0, out = B.CAS_FLOOR + 0.001, {}
    for team in TEAMS:
        flat, pawn = (load(MODELS / f"{team}-{k}.stl")[1] for k in ("flat", "pawn"))
        clash = n = 0
        for x, y, w, d in wells[1:]:
            for i in range(B.STACK):
                clash += (flat.translate((x + w / 2 + .45, y + d / 2 + .45, z0 + i * B.FLAT[2])) ^ tray).volume()
                n += 1
        turn = max((pawn.rotate((0, 0, a)).translate((sx, sy, z0)) ^ tray).volume() for a in range(0, 360, 15))
        head = rep["size"][2] - B.CAS_FLOOR - H
        assert clash < 1e-3 and turn < 1e-3 and head > 0 and n == B.FLATS_PER_PLAYER, (team, clash, turn, head)
        out[team] = dict(flats=n, flat_overlap_mm3=round(clash, 4), pawn_overlap_any_turn_mm3=round(turn, 4),
                         pawn_headroom_mm=round(head, 2))
    return out


def main():
    MODELS.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    for team in TEAMS:
        JC.finish_flat(JC.engraved_flat(None), MODELS / f"{team}-flat.stl", IMPRINTS[team](), knurl=team == KNURLED)
        B.to_trimesh(PAWNS[team]()).export(MODELS / f"{team}-pawn.stl")
    jc = JC_SOURCE.parent
    report = dict(parts=[measure(f"{t}-{k}", k == "pawn") for t in TEAMS for k in ("flat", "pawn")],
                  imprints={t: imprint_check(t) for t in TEAMS}, knurled_team=KNURLED,
                  tray=tray_check(jc / "models" / "cassette.stl", jc / "reports" / "geometry.json"))
    (REPORTS / "pieces.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
