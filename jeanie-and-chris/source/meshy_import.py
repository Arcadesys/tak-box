"""Turn Austen's Meshy pawn models (GLB, Y-up) into print-ready STLs.

    python jeanie-and-chris/source/meshy_import.py ROB.glb SHAMROCK.glb

Source models (Meshy image-to-3d, made by Austen on 21 Dec 2026):
    ROB:      RobotChessPawnModel  task b166160d-9155-5fc7-8f14-42ba06778043
    shamrock: shamrock_pawn_3d     task cb0ae6b8-286d-5f55-a213-80e3b709338a
The GLBs (35 MB and 22 MB) are not committed; download them from Meshy.

Each model is turned Z-up, scaled uniformly to the 25.4 mm pawn height,
centred on its base footprint, grounded, reduced to 200k faces and repaired
to a single watertight solid. Then the thin necks get a solid round core
(NECK_CORES) so they stand up to handling. Writes models/rob-pawn.stl and
models/shamrock-pawn.stl.
"""
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import pymeshfix
import trimesh

PKG = Path(__file__).resolve().parents[1]
HEIGHT = 25.4
FACES = 200_000

# Revolved (radius, z) cores unioned into each pawn, in mm. Thinnest sections
# before: ROB neck 2.0 x 2.9 mm (z 18.6-21.7), ROB stem 4.2 mm (z 12-14);
# shamrock stem 3.2 mm (z 13.5) and leaf joint 2.1 mm (z 17.5).
NECK_CORES = {
    "rob": [
        [(0, 9.0), (3.0, 9.0), (2.8, 15.5), (0, 15.5)],                      # lower stem -> 5.6 mm
        [(0, 18.0), (2.4, 18.0), (2.4, 21.4), (1.9, 22.4), (0, 22.4)],       # neck -> 4.8 mm
    ],
    "shamrock": [
        [(0, 9.0), (2.6, 9.0), (2.4, 12.0), (2.4, 16.5), (1.7, 18.6),
         (1.2, 19.2), (0, 19.2)],                                            # stem and leaf joint -> 4.8 mm
    ],
}


def reinforce(m, cores):
    """Union revolved cores into the mesh (manifold3d boolean)."""
    body = mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, dtype=np.float32),
                               tri_verts=np.asarray(m.faces, dtype=np.uint32)))
    for prof in cores:
        body = body + mf.Manifold.revolve(mf.CrossSection([prof]), 96)
    out = body.to_mesh()
    return trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts)


def prepare(src, dst, cores):
    m = trimesh.load(src).to_geometry()
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))  # Y-up -> Z-up, front -> -Y
    m.apply_scale(HEIGHT / m.extents[2])
    lo = m.bounds[0]
    base = m.vertices[m.vertices[:, 2] < lo[2] + 2.0]
    c = (base[:, :2].max(0) + base[:, :2].min(0)) / 2
    m.apply_translation([-c[0], -c[1], -lo[2]])
    m = m.simplify_quadric_decimation(face_count=FACES)
    v, f = pymeshfix.clean_from_arrays(np.ascontiguousarray(m.vertices, dtype=np.float64),
                                       np.ascontiguousarray(m.faces, dtype=np.int32))
    m = trimesh.Trimesh(v, f)
    trimesh.repair.fix_normals(m)
    m.apply_translation([0, 0, -m.bounds[0][2]])
    m = reinforce(m, cores)
    m.export(dst)
    r = np.hypot(m.vertices[:, 0], m.vertices[:, 1]).max()
    print(dst.name, "watertight", m.is_watertight, "bodies", len(m.split()),
          "size", m.extents.round(2), "max radius", round(r, 2), "volume", round(m.volume, 1))


if __name__ == "__main__":
    rob, shamrock = sys.argv[1:3]
    prepare(rob, PKG / "models" / "rob-pawn.stl", NECK_CORES["rob"])
    prepare(shamrock, PKG / "models" / "shamrock-pawn.stl", NECK_CORES["shamrock"])
