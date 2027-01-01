"""Brandon and Phil pieces: a fish team and a sunflower team (flats + pawns).

Same sizes as the Jeanie and Chris set, so the board, trays, box and case are shared:
20 x 20 x 8 mm flats with a 0.6 mm imprint on both faces, and a pawn up to 25.4 mm
tall whose 12.6 mm foot drops into the round tray seat (13.2 mm).

    python brandon-and-phil/source/bp_pieces.py

Writes models/*.stl and reports/pieces.json.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh, OpType
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

PKG = Path(__file__).resolve().parents[1]
JC_SOURCE = PKG.parent / "jeanie-and-chris" / "source"
sys.path.insert(0, str(JC_SOURCE))
import build as B  # noqa: E402
import pieces as JC  # noqa: E402

MODELS, REPORTS = PKG / "models", PKG / "reports"
TEAMS = ("fish", "sunflower")
KNURLED = "sunflower"       # diamond edge, like a seed head; the fish flats stay smooth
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


def slab(shape, thick, c=0.5, steps=6):
    """Upright slab with chamfered front and back edges."""
    out = upright(shape, thick - 2 * c)
    for i in range(1, steps + 1):
        out += upright(shape.buffer(-c * i / steps), thick - 2 * c + 2 * c * i / steps)
    return out


def smooth(pts, n=12):
    """Catmull-Rom curve through the points."""
    p = np.array([pts[0], *pts, pts[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return [tuple(q) for q in out] + [tuple(pts[-1])]


def foot(top_r, top_z):
    """Pawn foot: a round disc, then a cone in to the body. Nothing overhangs."""
    return revolve([(0, 0), (FOOT_R - 0.4, 0), (FOOT_R, 0.4), (FOOT_R, 2.4), (FOOT_R - 0.6, 3.0),
                    (top_r, top_z), (0, top_z)])


# -------------------------------------------------------------------- pawns
FLATTEN = 0.72              # the fish is this much thinner than it is wide
BODY = [(3.0, 8.0), (3.5, 9.8), (4.7, 12.0), (5.8, 14.8), (6.0, 17.2), (5.2, 20.2), (3.5, 22.9), (2.2, 24.5), (1.5, 25.1)]


def bend(m):
    """Curve the fish towards its belly (-x), so it looks like it is leaping."""
    def f(p):
        t = max(p[2] - 8.0, 0) / 17.4
        return (p[0] + 6.0 * t**2 - 8.3 * t**3, p[1], p[2])
    return m.refine_to_length(0.8).warp(f)


def fish_body(inset=0.0):
    side = [(max(r - inset, 0.3), z) for r, z in smooth(BODY)]
    return revolve([(0, 7.4), (side[0][0] - 0.6, 7.4), *side, (0.8, H), (0, H)]).scale((1, FLATTEN, 1))


def fish_pawn():
    """A fish leaping up: forked tail on the foot, back fin to the right, nose at the top."""
    arc = lambda x, z, r, a0=0, a1=math.pi: LineString(  # noqa: E731
        [(x + r * math.cos(a), z - r * math.sin(a)) for a in np.linspace(a0, a1, 16)])
    tail = Polygon([(-2.6, 11.0), (2.6, 11.0), (2.8, 8.4), (6.1, 3.9), (6.1, 1.5), (-6.1, 1.5), (-6.1, 3.9), (-2.8, 8.4)])
    fork = Polygon([(-3.2, 1.5), (-3.2, 2.6), (0, 6.2), (3.2, 2.6), (3.2, 1.5)])
    back = Polygon([(2.5, 9.6), (4.0, 10.8), (8.9, 15.7), (9.1, 17.6), (7.6, 18.4), (6.2, 20.2), (2.5, 21.4)]).buffer(-.5).buffer(.5)
    belly = Polygon([(-2.5, 9.4), (-4.2, 11.0), (-7.4, 14.2), (-7.3, 15.8), (-5.0, 16.0), (-2.5, 16)]).buffer(-.4).buffer(.4)
    rays = unary_union([LineString([(5.4, z), (8.2, z + 2.8)]).buffer(0.35) for z in (14.2, 16.0)])
    body = fish_body()
    # surface details, cut 0.6 mm into both sides: ring eye, side fin and three rows of scales
    eye = Point(0.9, 21.0)
    lines = [eye.buffer(1.6).difference(eye.buffer(0.75)),
             affinity.rotate(affinity.scale(Point(-1.3, 16.6).buffer(1), 1.0, 2.1), -28)]
    for z, xs in ((14.4, (1.5, 4.1)), (12.4, (-2.6, 0.1, 2.8)), (10.4, (-1.3, 1.3))):
        lines += [arc(x, z, 1.25).buffer(0.35) for x in xs]
    grooves = upright(unary_union(lines), 30) ^ (body - fish_body(0.6))
    mouth = upright(Polygon([(-1.0, 22.4), (-6, 22.9), (-6, 24.6)]), 20)
    fin = slab(back, 2.8) - sum((upright(rays, 2).translate((0, s * 1.9, 0)) for s in (-1, 1)), Manifold())
    disc = revolve([(0, 0), (FOOT_R - 0.4, 0), (FOOT_R, 0.4), (FOOT_R, 2.0), (FOOT_R - 0.6, 2.6), (0, 2.6)])
    fish = bend(fin + slab(belly, 2.6) + (body - grooves) - mouth)
    return disc + slab(tail, 4.8) - upright(fork, 20).trim_by_plane((0, 0, 1), 2.6) + fish


STEM_R = 2.6
CUP_Z = 14.2                # the petals leave the stem here at 45 degrees
TIP = 9.5


def petal(r0, r1, w, ang):
    """One pointed petal (x, y) from radius r0 to r1, w wide at its middle."""
    half = smooth([(r0, w * 0.36), (r0 + (r1 - r0) * 0.45, w / 2), (r0 + (r1 - r0) * 0.8, w * 0.3), (r1, 0.0)])
    p = Polygon(half + [(x, -y) for x, y in reversed(half[:-1])]).buffer(-0.25).buffer(0.25)
    return affinity.rotate(p, ang, origin=(0, 0))


def sunflower_pawn():
    """A sunflower looking up: leafy stem, two rows of petals, and a domed seed head."""
    def cup(shape, top):
        under = revolve([(0, CUP_Z - STEM_R), (STEM_R, CUP_Z), (12, CUP_Z + 12 - STEM_R), (12, 30), (0, 30)])
        over = revolve([(0, 5), (12, 5), (12, top + 12 * 0.1), (0, top)])
        return B.extrude(shape, 20).translate((0, 0, 8)) ^ under ^ over
    n = 10
    rows = [(unary_union([petal(1, TIP, 3.9, 360 / n * (i + .5)) for i in range(n)]), 21.1),
            (unary_union([petal(1, 8.6, 3.3, 360 / n * i) for i in range(n)]), 22.3)]
    flower = cup(*rows[0]) + cup(*rows[1])
    R, z0 = 5.0, 22.2                                                       # seed head
    dome = [(R * math.cos(t), 23.2 + (H - 23.2) * math.sin(t)) for t in np.linspace(0, math.pi / 2, 24)]
    under = revolve([(0, CUP_Z), (STEM_R, CUP_Z), (R, CUP_Z + R - STEM_R), *dome])
    seeds = []
    for i in range(1, 60):                                                  # spiral of pits, as in a real seed head
        r, a = 0.95 * math.sqrt(i + .0), math.radians(137.508) * i
        if r < R - 0.55:
            z = 23.2 + (H - 23.2) * math.sqrt(1 - (r / R) ** 2)
            seeds.append(Manifold.sphere(0.62, 20).translate((r * math.cos(a), r * math.sin(a), z + 0.12)))
    head = under - Manifold.batch_boolean(seeds, OpType.Add)
    leaf = Polygon(smooth([(0, 4.6), (2.4, 6.6), (5.6, 9.9), (8.3, 13.6)]) + smooth([(8.3, 13.6), (5.2, 13.0), (2.6, 10.9), (0, 9.4)])[1:])
    leaf = leaf.buffer(-0.3).buffer(0.3)
    vein = LineString([(2.9, 8.9), (6.6, 12.1)]).buffer(0.35)
    leaves = slab(leaf, 3.0) - sum((upright(vein, 2).translate((0, s * 2.0, 0)) for s in (-1, 1)), Manifold())
    leaves += leaves.mirror((1, 0, 0))
    stem = revolve([(0, 1), (STEM_R, 1), (STEM_R, CUP_Z + .5), (0, CUP_Z + .5)])
    return foot(STEM_R, 5.4) + stem + leaves + flower + head


# ----------------------------------------------------------------- imprints
def fish_imprint():
    """Area to recess: body, tail and fins, with the eye, gill and scales left standing."""
    top = smooth([(-8.6, 0.3), (-7.0, 2.3), (-3.6, 4.5), (0.0, 4.3), (3.4, 2.2), (5.0, 1.1)])
    body = Polygon(top + [(x, -y) for x, y in reversed(top)])
    tail = Polygon([(4.6, 1.1), (6.2, 2.4), (8.9, 5.0), (8.0, 0), (8.9, -5.0), (6.2, -2.4), (4.6, -1.1)])
    back = Polygon([(-3.8, 3.4), (-1.6, 6.9), (1.0, 6.6), (3.0, 5.2), (2.0, 2.6)])
    belly = Polygon([(-2.2, -3.6), (-0.4, -6.7), (1.6, -5.8), (1.6, -3.2)])
    fins = unary_union([back, belly]).difference(body.buffer(0.75))         # a raised line sets the fins off
    shape = unary_union([body, tail, fins]).buffer(-0.35).buffer(0.35)
    eye = Point(-5.3, 1.1)
    gill = LineString([(-3.6 + 1.5 * math.cos(a), 3.1 * math.sin(a)) for a in np.linspace(-1.15, 1.15, 20)]).buffer(0.4)
    scales = []
    for x, ys in ((1.0, (-1.45, 1.45)), (3.6, (0,))):
        scales += [LineString([(x - 0.2 + 1.3 * math.cos(a), y + 1.3 * math.sin(a)) for a in np.linspace(-1.4, 1.4, 16)]).buffer(0.38) for y in ys]
    return shape.difference(unary_union([eye.buffer(0.85), gill, *scales]))


def sunflower_imprint():
    """Area to recess: twelve petals, then a raised seed head with seven seeds."""
    n = 12
    petals = [petal(4.5, 9.0, 2.1, 360 / n * i + 15).buffer(0.05) for i in range(n)]
    seeds = [Point(0, 0).buffer(0.75)] + [Point(2.35 * math.cos(math.radians(a)), 2.35 * math.sin(math.radians(a))).buffer(0.75)
                                         for a in range(0, 360, 60)]
    return unary_union(petals + seeds)


IMPRINTS = {"fish": fish_imprint, "sunflower": sunflower_imprint}
PAWNS = {"fish": fish_pawn, "sunflower": sunflower_pawn}


# ------------------------------------------------------------------- checks
def load(path):
    t = trimesh.load(path)
    return t, Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def measure(name, pawn=False):
    t, m = load(MODELS / f"{name}.stl")
    assert t.is_watertight and len(m.decompose()) == 1, (name, t.is_watertight, len(m.decompose()))
    out = dict(name=name, watertight=True, solids=1, volume_mm3=round(float(t.volume), 1),
               size_mm=np.round(t.extents, 2).tolist())
    if pawn:
        # area that leans out more than 45 degrees, leaving out the face on the bed
        low = (t.face_normals[:, 2] < -math.sin(math.radians(47))) & (t.triangles_center[:, 2] > 0.05)
        out["overhang_past_45deg_mm2"] = round(float(t.area_faces[low].sum()), 3)
        out["max_radius_mm"] = round(float(np.hypot(*t.vertices[:, :2].T).max()), 2)
        areas = {round(float(z), 2): m.slice(float(z)).area() for z in np.arange(0.5, H - 1.0, 0.25)}
        z = min(areas, key=areas.get)
        out["smallest_cross_section_mm2"], out["at_height_mm"] = round(areas[z], 2), z
        com = t.center_mass
        out["tips_past_deg"] = round(math.degrees(math.atan2(FOOT_R - 0.4 - math.hypot(*com[:2]), com[2])), 1)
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
        head = rep["size"][2] - B.CAS_FLOOR - pawn.bounding_box()[5]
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
