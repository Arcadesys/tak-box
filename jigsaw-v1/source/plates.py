"""Build 3MF print plates from the exported STLs.

Run after build.py:  python jigsaw-v1/source/plates.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402

PKG = B.PKG
M = B.MODELS
P = B.PLATES
PV = PKG / "previews"
BED = 256.0  # Elegoo Centauri Carbon 2


def load(n):
    return trimesh.load(M / f"{n}.stl")


def place(mesh, x, y, rot=0.0, flip=False):
    m = mesh.copy()
    if flip:
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    if rot:
        m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(rot), [0, 0, 1]))
    b = m.bounds
    m.apply_translation([x - b[0][0], y - b[0][1], -b[0][2]])
    return m


def plate(name, items):
    scene = trimesh.Scene()
    allb = []
    for label, m in items:
        scene.add_geometry(m, node_name=label, geom_name=label)
        allb.append(m.bounds)
    allb = np.array(allb)
    lo, hi = allb[:, 0, :2].min(0), allb[:, 1, :2].max(0)
    span = hi - lo
    assert span[0] <= BED and span[1] <= BED, (name, span)
    # centre on bed
    off = (BED - span) / 2 - lo
    for node in scene.graph.nodes_geometry:
        T, g = scene.graph[node]
        T = T.copy(); T[:2, 3] += off
        scene.graph.update(node, matrix=T)
    scene.export(P / f"{name}.3mf")
    return dict(file=f"PRINT/{name}.3mf", objects=[l for l, _ in items], footprint=np.round(span, 1).tolist())


def main():
    P.mkdir(exist_ok=True)
    q = load("board-quarter"); cas = load("cassette"); base = load("box-base"); lid = load("box-lid")
    qx, qy = q.extents[:2]
    plates = [
        plate("01-board-quarters-x4", [(f"quarter-{i+1}", place(q, (i % 2) * (qx + 8), (i // 2) * (qy + 8))) for i in range(4)]),
        plate("02-cassettes-x2", [(f"cassette-{i+1}", place(cas, 0, i * (cas.extents[1] + 10))) for i in range(2)]),
        plate("03-box-base-and-lid", [("box-base", place(base, 0, 0, rot=90)),
                                      ("box-lid-upside-down", place(lid, base.extents[1] + 10, 0, rot=90, flip=True))]),
    ]
    (B.REPORTS / "plates.json").write_text(json.dumps(plates, indent=2))
    print(json.dumps(plates, indent=1))


if __name__ == "__main__":
    main()
