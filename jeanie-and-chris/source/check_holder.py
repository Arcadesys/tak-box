"""Check the piece holder against the real piece and box meshes.

Run after build.py:  python jeanie-and-chris/source/check_holder.py
Writes reports/piece-holder.json. Digital fit only.
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402


def load(name):
    t = trimesh.load(B.MODELS / f"{name}.stl")
    m = Manifold(Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert t.is_watertight and m.volume() > 0, name
    return m


def centred(m, x, y, z):
    b = m.bounding_box()
    return m.translate((x - (b[0] + b[3]) / 2, y - (b[1] + b[4]) / 2, z - b[2]))


def main():
    rep = json.loads((B.REPORTS / "geometry.json").read_text())
    tray, base, lid = load("cassette"), load("box-base"), load("box-lid")
    L, W, H = rep["cassette"]["size"]
    wells = rep["cassette"]["wells"]
    lid_z = rep["box"]["closed_outer"][2] - rep["box"]["lid_height"]
    out = {}
    pawns = {}
    for team in ("shamrock", "rob"):
        flat, pawn = load(f"{team}-flat"), load(f"{team}-pawn")
        worst, n = 0.0, 0
        for x, y, w, d in wells[1:]:
            for k in range(B.STACK):
                f = centred(flat, x + w / 2, y + d / 2, B.CAS_FLOOR + 0.001 + B.PAD_FLAT + k * (B.FLAT[2] + B.PAD_FLAT))
                worst, n = max(worst, (f ^ tray).volume()), n + 1
        # the pawn's axis is the model origin; ROB's hands make its bounding box off-centre
        cx, cy = rep["cassette"]["pawn_seat"]["centre"]
        p = pawns[team] = pawn.translate((cx, cy, B.CAS_FLOOR + 0.001 - pawn.bounding_box()[2]))
        turn = max((pawn.rotate((0, 0, a)).translate((cx, cy, B.CAS_FLOOR + 0.001)) ^ tray).volume() for a in range(0, 360, 15))
        lift = B.HEADROOM + 0.3                         # the most the pawn can rise under the board stack
        # sideways push at that height: the seat must still block it
        held = min((p.translate((2 * np.cos(a), 2 * np.sin(a), lift)) ^ tray).volume() for a in np.linspace(0, 2 * np.pi, 12, False))
        out[team] = dict(flats=n, flat_overlap_mm3=round(worst, 4), pawn_overlap_any_turn_mm3=round(turn, 4),
                         pawn_headroom_mm=round(H - p.bounding_box()[5], 2),
                         pawn_blocked_sideways_when_shaken_mm3=round(held, 3))
        assert n == B.FLATS_PER_PLAYER and worst < 1e-3 and turn < 1e-3 and out[team]["pawn_headroom_mm"] > 0 and held > 0.1, out
    s = B.BOX_WALL + B.SLIDE
    for i, team in enumerate(("shamrock", "rob")):
        at = (s, s + i * (W + B.CAS_GAP), B.BOX_FLOOR + 0.001)
        t = tray.translate(at)
        hit = (t ^ base).volume() + (t ^ lid.translate((0, 0, lid_z))).volume()
        out[f"holder_{i + 1}_overlap_with_closed_box_mm3"] = round(hit, 4)
        assert hit < 1e-3, hit
    (B.REPORTS / "piece-holder.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
