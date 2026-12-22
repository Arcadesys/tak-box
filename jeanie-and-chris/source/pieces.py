"""Jeanie and Chris pieces: a shamrock team and a ROB team (flats + pawns).

Reuses the Cat/Witch piece system in pieces/tak_pieces.py: 20 x 20 x 8 flats
with the team emblem recessed 0.6 mm on both large faces, and a pawn capstone
revolved about Z that fits the round D19.8 x 25.4 envelope (the player tray's
long well is 26 mm deep).

    python jeanie-and-chris/source/pieces.py

Writes STLs to jeanie-and-chris/models/ and reports/pieces.json.
"""
import json
import math
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PKG.parent / "pieces"), str(Path(__file__).parent)]
import cadquery as cq  # noqa: E402
import tak_pieces as tp  # noqa: E402

# ------------------------------------------------------------ shamrock emblem
LEAF_ANGLES = (90.0, 210.0, 330.0)


def heart(angle_deg, dist=3.7, lobe_r=1.75, spread=1.35):
    """One heart-shaped leaf pointing its tip at the origin, in emblem units."""
    a = math.radians(angle_deg)
    d = (math.cos(a), math.sin(a))
    p = (-d[1], d[0])
    cx, cy = d[0] * dist, d[1] * dist
    lobes = [('circ', cx + s * p[0] * spread + d[0] * 0.6,
              cy + s * p[1] * spread + d[1] * 0.6, lobe_r) for s in (-1, 1)]
    w = spread + lobe_r * 0.93
    tri = ('poly', [(d[0] * 0.35, d[1] * 0.35),
                    (cx + p[0] * w + d[0] * 0.2, cy + p[1] * w + d[1] * 0.2),
                    (cx - p[0] * w + d[0] * 0.2, cy - p[1] * w + d[1] * 0.2)])
    return lobes + [tri]


def shamrock_prims():
    prims = []
    for ang in LEAF_ANGLES:
        prims += heart(ang)
    prims.append(('circ', 0, 0, 1.0))
    # curved stem: a thin band from the centre down and to the right
    pts_c = [(0.2 + 0.35 * t * t * 4, -0.6 - 6.4 * t) for t in [i / 6 for i in range(7)]]
    left = [(x - 0.45, y) for x, y in pts_c]
    right = [(x + 0.45, y) for x, y in reversed(pts_c)]
    prims.append(('poly', left + right))
    return prims


def shamrock_emblem(s):
    return tp.scaled(shamrock_prims(), s), []


FLAT_SCALE = 1.25   # emblem spans about 14 mm on the 20 mm face


def shamrock_flat():
    w, d, h = tp.FLAT
    body = (cq.Workplane('XY').box(w, d, h, centered=(True, True, False))
            .edges('|Z').fillet(2.0).faces('>Z or <Z').edges().chamfer(0.6))
    spec = shamrock_emblem(FLAT_SCALE)
    top = tp.emblem_cutter(spec, lambda: cq.Workplane('XY', origin=(0, 0, h - tp.ENGRAVE)),
                           tp.ENGRAVE + 0.1, False)
    bottom = tp.emblem_cutter(spec, lambda: cq.Workplane('XY', origin=(0, 0, -0.1)),
                              tp.ENGRAVE + 0.1, True)
    return body.cut(top).cut(bottom)


# -------------------------------------------------------------- shamrock pawn
# The head is the shamrock seen from above: three heart-shaped lobes around a
# centre, rising out of the pawn collar. Intersecting the trefoil prism with a
# 45-degree cone from the neck keeps every overhang at 45 deg or steeper, so
# it prints upright on its base with no supports. A shallow dome rounds the
# top, and the stem is engraved on the front of the collar zone.
HEAD_SCALE = 1.62     # trefoil reach ~9.6 mm, inside the 9.9 mm envelope radius
HEAD_Z0 = 9.6         # where the cone leaves the pawn neck (radius 3.4)
NECK_R = 3.4
TOP_Z = tp.PAWN_H


def trefoil_prism(z0, z1):
    out = None
    for p in tp.scaled(shamrock_prims()[:-1], HEAD_SCALE):   # leaves + centre, no stem
        wp = cq.Workplane('XY').workplane(offset=z0)
        if p[0] == 'poly':
            solid = wp.polyline(p[1]).close().extrude(z1 - z0)
        else:
            solid = wp.moveTo(p[1], p[2]).circle(p[3]).extrude(z1 - z0)
        out = solid if out is None else out.union(solid)
    return out


def shamrock_capstone():
    base = tp.pawn_base()
    head_top = TOP_Z - 2.2
    # 45 deg cone from the neck up to full radius, then straight
    grow = tp.revolve_profile([(0, HEAD_Z0), (NECK_R, HEAD_Z0), (tp.PAWN_R, HEAD_Z0 + tp.PAWN_R - NECK_R),
                               (tp.PAWN_R, TOP_Z + 1), (0, TOP_Z + 1)])
    # dome: 45 deg roof that rounds the leaf tops toward a low centre peak
    roof = tp.revolve_profile([(0, HEAD_Z0), (tp.PAWN_R, HEAD_Z0), (tp.PAWN_R, head_top),
                               (tp.PAWN_R - (TOP_Z - head_top), TOP_Z), (0, TOP_Z)])
    head = trefoil_prism(HEAD_Z0, TOP_Z).intersect(grow).intersect(roof)
    for r in (0.6, 0.4):
        try:
            head = head.edges('not |Z').fillet(r)
            break
        except Exception:
            continue
    return base.union(head)



# ----------------------------------------------------------------- ROB pieces
# A stylised take on the R.O.B. desk robot: wide foot, slim column, two arms
# raised at 45 deg ending in clamp hands, and a boxy head with two big eyes.
def rob_emblem(s):
    recess = [('poly', [(-4.2, 2.2), (4.2, 2.2), (4.2, 6.0), (-4.2, 6.0)]),     # head
              ('poly', [(-0.8, -4.0), (0.8, -4.0), (0.8, 2.2), (-0.8, 2.2)]),   # column
              ('poly', [(-5.2, -6.0), (5.2, -6.0), (4.2, -4.0), (-4.2, -4.0)])]  # foot
    for sx in (-1, 1):
        recess.append(('poly', [(sx * 0.8, -2.6), (sx * 4.4, 0.2), (sx * 4.4, 1.4), (sx * 0.8, -1.3)]))
        recess.append(('poly', [(sx * 3.9, 0.2), (sx * 5.4, 0.2), (sx * 5.4, 1.6), (sx * 3.9, 1.6)]))
    keep = [('circ', -1.9, 4.1, 1.15), ('circ', 1.9, 4.1, 1.15)]                # eyes stay raised
    return tp.scaled(recess, s), tp.scaled(keep, s)


def engraved_flat(spec):
    w, d, h = tp.FLAT
    body = (cq.Workplane('XY').box(w, d, h, centered=(True, True, False))
            .edges('|Z').fillet(2.0).faces('>Z or <Z').edges().chamfer(0.6))
    if spec is None:
        return body
    top = tp.emblem_cutter(spec, lambda: cq.Workplane('XY', origin=(0, 0, h - tp.ENGRAVE)),
                           tp.ENGRAVE + 0.1, False)
    bottom = tp.emblem_cutter(spec, lambda: cq.Workplane('XY', origin=(0, 0, -0.1)),
                              tp.ENGRAVE + 0.1, True)
    return body.cut(top).cut(bottom)


def rob_flat():
    return engraved_flat(rob_emblem(1.2))


def xz_prism(pts, thick):
    return cq.Workplane('XZ').polyline(pts).close().extrude(thick / 2, both=True)


def rob_capstone():
    """Upright, support-free: every downward face is at 45 deg or steeper."""
    body = tp.pawn_base()
    body = body.union(cq.Workplane('XY').workplane(offset=9.6).circle(2.9).extrude(7.0))   # column
    for sx in (-1, 1):
        arm = xz_prism([(sx * 1.5, 10.6), (sx * 2.9, 10.6), (sx * 7.3, 15.0), (sx * 7.3, 16.6),
                        (sx * 5.9, 16.6), (sx * 1.5, 12.2)], 3.0)
        hand = xz_prism([(sx * 5.8, 14.0), (sx * 6.8, 14.0), (sx * 8.4, 15.6), (sx * 8.4, 17.4),
                         (sx * 5.8, 17.4)], 4.0)
        slot = xz_prism([(sx * 6.75, 16.3), (sx * 7.55, 16.3), (sx * 7.55, 17.6), (sx * 6.75, 17.6)], 5.0)
        body = body.union(arm).union(hand.cut(slot))
    # head: 45 deg chin from the column, then a rounded box
    chin = cq.Workplane('XY').add(cq.Solid.makeLoft([
        cq.Workplane('XY').workplane(offset=16.4).rect(5.8, 5.8).val(),
        cq.Workplane('XY').workplane(offset=20.4).rect(13.6, 8.6).val()]))
    head = (cq.Workplane('XY').workplane(offset=20.4).rect(14.0, 9.0).extrude(tp.PAWN_H - 20.4)
            .edges('|Z').fillet(2.0).faces('>Z').edges().fillet(1.2))
    body = body.union(chin).union(head)
    # eyes: two round lenses engraved on the front (-Y) face (XZ normal is -Y), pupils left standing
    t = 0.6
    for sx in (-1, 1):
        ring = (cq.Workplane('XZ', origin=(0, -4.5 + t, 0)).center(sx * 3.2, 22.6).circle(2.0)
                .extrude(t + 0.1))
        pupil = cq.Workplane('XZ', origin=(0, -4.5 + 1.0, 0)).center(sx * 3.2, 22.6).circle(0.8).extrude(1.2)
        body = body.cut(ring.cut(pupil))
    return body


# -------------------------------------------------------- shamrock imprint
def shamrock_imprint():
    """Shapely area to recess: three heart leaves with a raised centre vein, and a stem."""
    from shapely.geometry import LineString, Point, Polygon
    from shapely.ops import unary_union
    k = FLAT_SCALE
    leaves = unary_union([Polygon([(x * k, y * k) for x, y in p[1]]) if p[0] == 'poly'
                          else Point(p[1] * k, p[2] * k).buffer(p[3] * k, quad_segs=24)
                          for p in shamrock_prims()[:-1]])
    veins = unary_union([LineString([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
                                     for r in (1.9, 5.4)]).buffer(0.4, quad_segs=8) for a in LEAF_ANGLES])
    stem = LineString([(0.5 * t * t * 3, -0.5 - 7.6 * t) for t in [i / 12 for i in range(13)]]).buffer(0.75, quad_segs=8)
    shape = unary_union([leaves.difference(veins), stem])
    cy = (shape.bounds[1] + shape.bounds[3]) / 2
    from shapely import affinity
    return affinity.translate(shape, 0, -cy)


# ---------------------------------------------------- ROB imprint and knurl
# The ROB imprint is a front view of Austen's Meshy pawn, redrawn as bold shapes
# with 0.8 mm or wider raised gaps between them: head with side tabs and two ring
# eyes, neck, torso, and the bent arms ending in the two hand blocks. (A plain
# silhouette trace merged the arms and torso into one blob.)
def rob_imprint():
    """Shapely area to recess, in mm, centred on the flat."""
    from shapely.geometry import Point, Polygon, box
    from shapely.ops import unary_union

    def soft(g, r=0.35):                      # round the outside corners
        return g.buffer(-r).buffer(r, quad_segs=8)

    head = Polygon([(-4.2, 2.9), (4.2, 2.9), (5.2, 3.9), (5.2, 6.4), (4.2, 7.4),
                    (-4.2, 7.4), (-5.2, 6.4), (-5.2, 3.9)])
    tabs = unary_union([box(-6.3, 4.1, -5.0, 6.2), box(5.0, 4.1, 6.3, 6.2)])
    top = soft(unary_union([head, tabs, box(-1.5, 0.9, 1.5, 3.2)]))
    for sx in (-1, 1):
        eye = Point(sx * 2.3, 5.15)
        top = top.difference(eye.buffer(1.55, quad_segs=16)).union(eye.buffer(0.65, quad_segs=16))
    shapes = [top, soft(Polygon([(-2.6, 0.1), (2.6, 0.1), (2.2, -4.0), (-2.2, -4.0)]))]
    for sx in (-1, 1):
        arm = Polygon([(sx * x, y) for x, y in [(3.4, 0.1), (5.4, 0.1), (6.6, -1.0), (6.6, -2.9), (4.7, -5.4),
                                                (3.0, -5.4), (4.7, -2.7), (3.4, -2.7)]])
        hand = box(min(sx * 0.6, sx * 5.0), -7.3, max(sx * 0.6, sx * 5.0), -5.1)
        shapes.append(soft(arm.union(hand), 0.25))
    return unary_union(shapes)


KNURLED = "rob"        # which team gets the knurled edge: "rob" or "shamrock"
KNURL_DEPTH = 0.6      # cut INTO the sides, so the 20 x 20 mm size never grows
KNURL_PITCH = 16.0 / 6 # diamond width along the edge
KNURL_BAND = 5.6       # height of the band, centred; plain rims are left above and below
KNURL_SPAN = 15.2      # length of the band on each side; the rounded corners stay plain


def knurl_cutter():
    """90-degree V grooves along both diagonals on all four sides (a Manifold)."""
    import numpy as np
    from manifold3d import CrossSection, Manifold
    w, _, h = tp.FLAT
    d, over = KNURL_DEPTH, 0.2
    # V section: apex d deep in local -Y, open at the surface (y = 0)
    vee = CrossSection([np.array([(0, -d), (d + over, over), (-d - over, over)])])
    n = 9
    grooves = Manifold()
    for ang in (45, -45):
        for i in range(-n, n + 1):
            grooves += (Manifold.extrude(vee, 30).translate((0, 0, -15))
                        .rotate((0, ang, 0)).translate((i * KNURL_PITCH, 0, 0)))
    band = Manifold.cube((KNURL_SPAN, 4, KNURL_BAND), True)
    side = (grooves ^ band).translate((0, w / 2, h / 2))
    return sum((side.rotate((0, 0, a)) for a in (90, 180, 270)), side)


def finish_flat(cq_body, stl, imprint, knurl=False):
    """Mesh a CadQuery flat, add the shapely imprint on both faces and the knurl, save it."""
    import numpy as np
    import trimesh
    from manifold3d import Manifold, Mesh
    import build as B
    cq.exporters.export(cq_body, str(stl), tolerance=0.02, angularTolerance=0.1)
    t = trimesh.load(stl)
    m = Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    h, e = tp.FLAT[2], tp.ENGRAVE
    cut = B.extrude(imprint, e + 0.1)
    m -= cut.translate((0, 0, h - e))
    m -= cut.mirror((1, 0, 0)).translate((0, 0, -0.1))   # reads the right way round from below
    if knurl:
        m -= knurl_cutter()
    B.to_trimesh(m).export(stl)


def tray_check():
    """Put a full set of each team in the player tray; report any overlap in mm3."""
    import numpy as np
    import trimesh
    from manifold3d import Manifold, Mesh
    import build as B

    def man(name):
        t = trimesh.load(PKG / "models" / f"{name}.stl")
        return Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    tray = man("cassette")
    wells = json.loads((B.REPORTS / "geometry.json").read_text())["cassette"]["wells"]
    out = {}
    for team in ("shamrock", "rob"):
        flat, pawn = man(f"{team}-flat"), man(f"{team}-pawn")
        clash, count, pawns = 0.0, 0, 0
        for x, y, cw, cd in wells:
            cx, cy = x + cw / 2, y + cd / 2
            if cw > B.WELL and not pawns:
                b = pawn.bounding_box()
                p = pawn.translate((cx - (b[0] + b[3]) / 2, cy - (b[1] + b[4]) / 2, B.CAS_FLOOR - b[2] + 0.01))
                clash += (p ^ tray).volume()
                pawns = 1
                continue
            for i in range(B.STACK):
                # worst case: pushed hard into one corner of the well (0.45 mm of the 0.5 mm play)
                clash += (flat.translate((cx + 0.45, cy + 0.45, B.CAS_FLOOR + 0.01 + i * tp.FLAT[2])) ^ tray).volume()
                count += 1
        out[team] = {"flats": count, "pawns": pawns, "overlap_with_tray_mm3": round(clash, 4)}
        assert clash < 1e-3 and count == B.FLATS_PER_PLAYER, out
    return out

# --------------------------------------------------------------------- export
def check(name, obj, stl):
    """Measure the exported mesh, which is what gets printed."""
    import numpy as np
    import trimesh
    m = trimesh.load(stl)
    lo, hi = m.bounds
    return {"name": name, "brep_valid": obj.val().isValid() if obj is not None else None, "watertight": bool(m.is_watertight),
            "volume_mm3": round(float(m.volume), 1),
            "size_mm": [round(float(x), 2) for x in hi - lo],
            "max_radius_mm": round(float(np.hypot(m.vertices[:, 0], m.vertices[:, 1]).max()), 2)}


if __name__ == '__main__':
    out = PKG / "models"
    out.mkdir(exist_ok=True)
    # Main set: Austen's Meshy pawns (imported by meshy_import.py) and flats
    # with matching imprints; one team's flats also get the knurled edge. The drawn "-simple" pawns and flats are
    # support-free alternates.
    finish_flat(engraved_flat(None), out / "shamrock-flat.stl", shamrock_imprint(), knurl=KNURLED == "shamrock")
    finish_flat(engraved_flat(None), out / "rob-flat.stl", rob_imprint(), knurl=KNURLED == "rob")
    parts = {"shamrock-flat-simple": shamrock_flat(), "shamrock-pawn-simple": shamrock_capstone(),
             "rob-flat-simple": rob_flat(), "rob-pawn-simple": rob_capstone()}
    report = [check(n, None, out / f"{n}.stl") for n in ("shamrock-flat", "rob-flat")]
    for name, obj in parts.items():
        cq.exporters.export(obj, str(out / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
        report.append(check(name, obj, out / f"{name}.stl"))
    for name in ("shamrock-pawn", "rob-pawn"):
        report.append(check(name + " (Meshy)", None, out / f"{name}.stl"))
    report.append({"name": "full set in player tray", "knurled_team": KNURLED, **tray_check()})
    (PKG / "reports").mkdir(exist_ok=True)
    (PKG / "reports" / "pieces.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
