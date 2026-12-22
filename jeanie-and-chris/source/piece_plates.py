"""Build one print plate per team: 21 flats and 1 pawn, single colour PLA.

Run after pieces.py:  python jeanie-and-chris/source/piece_plates.py

Uses the same Centauri Carbon 2 PLA settings file as the board, changed for
pieces: 0.20 mm layers, no prime tower, no brim or supports on the flats. The
pawns get 0.10 mm layers and a brim, and the ROB pawn gets tree supports.
"""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402
import plates as PL  # noqa: E402

TAG = PL.TAG
COLS, PITCH = 5, 26.0          # 20 mm flats, 6 mm apart
COLOURS = {"shamrock": "#1F8A4C", "rob": "#C9CCD2"}
PROJECT = {"layer_height": "0.2", "enable_support": "0", "enable_prime_tower": "0", "brim_type": "no_brim",
           "print_settings_id": "Tak pieces 0.20 PLA"}
PAWN = {"layer_height": "0.1", "brim_type": "outer_only"}
OVERRIDES = {"shamrock-pawn": PAWN,
             "rob-pawn": {**PAWN, "enable_support": "1", "support_type": "tree(auto)"}}


def layout(team):
    """[(label, model name, mesh placed on the bed)]"""
    flat, pawn = (trimesh.load(B.MODELS / f"{team}-{k}.stl") for k in ("flat", "pawn"))
    names = [(f"{team}-flat-{i + 1:02d}", f"{team}-flat", flat) for i in range(B.FLATS_PER_PLAYER)]
    names.append((f"{team}-pawn", f"{team}-pawn", pawn))
    start = PL.BED / 2 - PITCH * (COLS - 1) / 2
    out = []
    for i, (label, model, mesh) in enumerate(names):
        m = mesh.copy()
        lo, hi = m.bounds
        c = (lo + hi) / 2
        m.apply_translation((start + (i % COLS) * PITCH - c[0], start + (i // COLS) * PITCH - c[1], -lo[2]))
        out.append((label, model, m))
    return out


def write(team, name):
    items = layout(team)
    ET.register_namespace("", PL.NS)
    root = ET.Element(TAG + "model", unit="millimeter")
    ET.SubElement(root, TAG + "metadata", name="BambuStudio:3mfVersion").text = "1"
    res, bld = ET.SubElement(root, TAG + "resources"), ET.SubElement(root, TAG + "build")
    cfg = ET.Element("config")
    for i, (label, model, m) in enumerate(items):
        part, group = str(2 * i + 1), str(2 * i + 2)
        mesh = ET.SubElement(ET.SubElement(res, TAG + "object", id=part, type="model", name=label), TAG + "mesh")
        vv, tt = ET.SubElement(mesh, TAG + "vertices"), ET.SubElement(mesh, TAG + "triangles")
        for q in m.vertices:
            ET.SubElement(vv, TAG + "vertex", x=f"{q[0]:.6f}", y=f"{q[1]:.6f}", z=f"{q[2]:.6f}")
        for f in m.faces:
            ET.SubElement(tt, TAG + "triangle", v1=str(f[0]), v2=str(f[1]), v3=str(f[2]))
        ob = ET.SubElement(res, TAG + "object", id=group, type="model", name=label)
        ET.SubElement(ET.SubElement(ob, TAG + "components"), TAG + "component", objectid=part)
        ET.SubElement(bld, TAG + "item", objectid=group)
        oc = ET.SubElement(cfg, "object", id=group)
        for k, v in {"name": label, "extruder": "1", **OVERRIDES.get(model, {})}.items():
            ET.SubElement(oc, "metadata", key=k, value=v)
        pc = ET.SubElement(oc, "part", id=part, subtype="normal_part")
        ET.SubElement(pc, "metadata", key="name", value=label)
        ET.SubElement(pc, "metadata", key="extruder", value="1")
    settings = json.loads(PL.SETTINGS.read_text())
    assert set(PROJECT) <= set(settings), "setting name not in the profile"
    settings.update(PROJECT)
    settings["filament_colour"][0] = COLOURS[team]
    path = B.PLATES / f"{name}.3mf"
    with ZipFile(PL.SETTINGS.parents[1] / "PRINT" / "01-board-quarters-x4-CANVAS.3mf") as board:
        fixed = {n: board.read(n) for n in ("[Content_Types].xml", "_rels/.rels")}
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.writestr("3D/3dmodel.model", ET.tostring(root, encoding="utf-8", xml_declaration=True))
        z.writestr("Metadata/model_settings.config", ET.tostring(cfg, encoding="utf-8", xml_declaration=True))
        z.writestr("Metadata/project_settings.config", json.dumps(settings, indent=4))
        for n, data in fixed.items():
            z.writestr(n, data)
    return verify(path, items)


def verify(path, items):
    """Read the plate back: every mesh survives, sits on the bed and clears its neighbours."""
    with ZipFile(path) as z:
        assert z.testzip() is None
        rd = ET.fromstring(z.read("3D/3dmodel.model"))
    boxes = []
    for i, (label, _, m) in enumerate(items):
        ob = rd.find(f"{TAG}resources/{TAG}object[@id='{2 * i + 1}']")
        v = np.array([[float(e.get(k)) for k in "xyz"] for e in ob.iter(TAG + "vertex")])
        assert ob.get("name") == label and np.allclose(v, m.vertices, atol=1e-5), label
        boxes.append((v.min(0), v.max(0)))
    lo, hi = np.min([b[0] for b in boxes], 0), np.max([b[1] for b in boxes], 0)
    assert (lo[:2] > 5).all() and (hi[:2] < PL.BED - 5).all() and all(abs(b[0][2]) < 1e-6 for b in boxes)
    gap = min(max((b[0] - a[1])[:2].max(), (a[0] - b[1])[:2].max())
              for i, a in enumerate(boxes) for b in boxes[i + 1:])
    assert gap > 3
    return dict(file=f"PRINT/{path.name}", objects=len(items), footprint_mm=np.round((hi - lo)[:2], 1).tolist(),
                min_gap_mm=round(float(gap), 2), mesh_readback=True)


if __name__ == "__main__":
    info = [write("shamrock", "04-shamrock-pieces"), write("rob", "05-rob-pieces")]
    (B.REPORTS / "piece-plates.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=1))
