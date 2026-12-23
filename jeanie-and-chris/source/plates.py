"""Build 3MF print plates from the exported STLs.

Run after build.py:  python jeanie-and-chris/source/plates.py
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


def clip_part():
    """The clip standing on its side, so it flexes along its layers."""
    m = load("clasp-clip")
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    return m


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


# ----------------------------------------------------------------- CANVAS multi-filament board plate
import xml.etree.ElementTree as ET  # noqa: E402
from zipfile import ZIP_DEFLATED, ZipFile  # noqa: E402

NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
TAG = "{" + NS + "}"
SLOTS = {"body": (1, "#111111"), "grid": (2, "#FFFFFF")}
SETTINGS = PKG / "profiles" / "v26-board-project_settings.config"   # V26 CC2 board settings, 0.10 mm layers


def canvas_plate(name, groups):
    """groups: [(label, {role: mesh}, (x, y))]. Each group is one object whose parts
    keep their own CANVAS filament slot (ElegooSlicer/Orca model_settings format)."""
    ET.register_namespace("", NS)
    root = ET.Element(TAG + "model", unit="millimeter")
    ET.SubElement(root, TAG + "metadata", name="BambuStudio:3mfVersion").text = "1"
    res = ET.SubElement(root, TAG + "resources")
    build = ET.SubElement(root, TAG + "build")
    cfg = ET.Element("config")
    mats = ET.SubElement(res, TAG + "basematerials", id="1000")
    for role, (_, col) in SLOTS.items():
        ET.SubElement(mats, TAG + "base", name=role, displaycolor=col + "FF")
    nid = 1
    expected = {}
    for label, parts, (ox, oy) in groups:
        lo = parts["body"].bounds[0]
        ids = []
        for role, m in parts.items():
            mm = m.copy()
            mm.apply_translation((ox - lo[0], oy - lo[1], -lo[2]))
            assert (mm.bounds[0] >= -1e-6).all() and (mm.bounds[1][:2] <= BED).all(), (label, mm.bounds)
            ob = ET.SubElement(res, TAG + "object", id=str(nid), type="model", name=f"{label}-{role}",
                               pid="1000", pindex=str(list(SLOTS).index(role)))
            me = ET.SubElement(ob, TAG + "mesh")
            vv = ET.SubElement(me, TAG + "vertices")
            tt = ET.SubElement(me, TAG + "triangles")
            for q in mm.vertices:
                ET.SubElement(vv, TAG + "vertex", x=f"{q[0]:.6f}", y=f"{q[1]:.6f}", z=f"{q[2]:.6f}")
            for f in mm.faces:
                ET.SubElement(tt, TAG + "triangle", v1=str(f[0]), v2=str(f[1]), v3=str(f[2]))
            expected[nid] = (f"{label}-{role}", SLOTS[role][0], mm)
            ids.append((nid, role))
            nid += 1
        gid = nid; nid += 1
        ob = ET.SubElement(res, TAG + "object", id=str(gid), type="model", name=label)
        comp = ET.SubElement(ob, TAG + "components")
        oc = ET.SubElement(cfg, "object", id=str(gid))
        ET.SubElement(oc, "metadata", key="name", value=label)
        ET.SubElement(oc, "metadata", key="extruder", value="1")
        for oid, role in ids:
            ET.SubElement(comp, TAG + "component", objectid=str(oid))
            part = ET.SubElement(oc, "part", id=str(oid), subtype="normal_part")
            ET.SubElement(part, "metadata", key="name", value=f"{label}-{role}")
            ET.SubElement(part, "metadata", key="extruder", value=str(SLOTS[role][0]))
        ET.SubElement(build, TAG + "item", objectid=str(gid))
    settings = json.loads(SETTINGS.read_text())
    settings["filament_colour"][:2] = [SLOTS["body"][1], SLOTS["grid"][1]]
    path = P / f"{name}.3mf"
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.writestr("3D/3dmodel.model", ET.tostring(root, encoding="utf-8", xml_declaration=True))
        z.writestr("Metadata/model_settings.config", ET.tostring(cfg, encoding="utf-8", xml_declaration=True))
        z.writestr("Metadata/project_settings.config", json.dumps(settings, indent=4))
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="text/xml"/></Types>')
        z.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    # readback: every part's mesh and filament slot survive the round trip
    with ZipFile(path) as z:
        assert z.testzip() is None
        rd = ET.fromstring(z.read("3D/3dmodel.model"))
        rc = ET.fromstring(z.read("Metadata/model_settings.config"))
    checks = []
    for oid, (label, slot, mm) in expected.items():
        ob = rd.find(f"{TAG}resources/{TAG}object[@id='{oid}']")
        v = np.array([[float(e.get(k)) for k in "xyz"] for e in ob.iter(TAG + "vertex")])
        got = int(rc.find(f".//part[@id='{oid}']/metadata[@key='extruder']").get("value"))
        ok = ob.get("name") == label and np.allclose(v, mm.vertices, atol=1e-5) and got == slot
        checks.append(dict(part=label, slot=got, mesh_and_slot_readback=bool(ok)))
        assert ok, label
    tower = (float(settings["wipe_tower_x"][0]), float(settings["wipe_tower_y"][0]), float(settings["prime_tower_width"]))
    return dict(file=f"PRINT/{name}.3mf", layer_height=settings["layer_height"],
                prime_tower_xy_width=tower, parts=checks)


def board_canvas():
    q = load("board-quarter"); g = load("board-quarter-grid-inlay")
    qx, qy = q.extents[:2]
    gap = 4.0
    groups = [(f"quarter-{i+1}", {"body": q, "grid": g}, (2 + (i % 2) * (qx + gap), 2 + (i // 2) * (qy + gap)))
              for i in range(4)]
    info = canvas_plate("01-board-quarters-x4-CANVAS", groups)
    tx, ty, tw = info["prime_tower_xy_width"]
    top = 2 + 2 * qy + gap
    right = 2 + 2 * qx + gap
    info["prime_tower_clear_of_parts"] = bool(ty >= top + 5 or tx >= right + 5)
    assert info["prime_tower_clear_of_parts"]
    return info


def main():
    P.mkdir(exist_ok=True)
    q = load("board-quarter"); cas = load("cassette"); base = load("box-base"); lid = load("box-lid")
    qx, qy = q.extents[:2]
    plates = [
        plate("02-cassettes-x2", [(f"cassette-{i+1}", place(cas, 0, i * (cas.extents[1] + 10))) for i in range(2)]),
        plate("03-box-base-and-lid", [("box-base", place(base, 0, 0, rot=90)),
                                      ("box-lid-upside-down", place(lid, base.extents[1] + 8, 0, rot=90, flip=True))]),
        plate("06-clasps", [(f"clip-{i+1}", place(clip_part(), i * 50, 0)) for i in range(2)]
              + [(f"hinge-pin-{i+1}", place(load("clasp-pin"), i * 45, 22)) for i in range(3)]),     # one spare pin
        plate("00-clasp-trial", [("trial-base", place(load("clasp-trial-base"), 0, 0)),
                                 ("trial-lid-upside-down", place(load("clasp-trial-lid"), 0, 30, flip=True)),
                                 ("clip", place(clip_part(), 0, 60)), ("hinge-pin", place(load("clasp-pin"), 60, 62))]),
    ]
    plates.insert(0, board_canvas())
    (B.REPORTS / "plates.json").write_text(json.dumps(plates, indent=2))
    print(json.dumps(plates, indent=1))


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
