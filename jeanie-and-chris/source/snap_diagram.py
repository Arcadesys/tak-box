"""Draw previews/08-snap-fit.png: a cut through one snap, taken from the exported STLs.
    python jeanie-and-chris/source/snap_diagram.py
"""
import sys
from pathlib import Path

import trimesh
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402

LID, BASE, INK = "#e8a33d", "#1f3b73", "#111111"
Y0, Y1, Z0, Z1 = -1.0, 4.6, 8.0, 24.5      # window in mm around the front wall
S, PW, TOP = 78, 720, 210
font = lambda n, bold=True: ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", n)


def cut(name):
    m = trimesh.load(B.MODELS / f"{name}.stl")
    sec = m.section(plane_origin=[B.SNAP_IN, 0, 0], plane_normal=[1, 0, 0])
    flat, T = sec.to_2D(to_2D=[[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -B.SNAP_IN], [0, 0, 0, 1]])
    return unary_union(flat.polygons_full)


def main():
    from shapely.affinity import translate
    base, lid = cut("box-base"), cut("box-lid")
    shoulder = base.bounds[3] - B.LIP_H
    H = TOP + int((Z1 - Z0) * S)
    img = Image.new("RGB", (2 * PW + 60, H), "white")
    d = ImageDraw.Draw(img)
    for i, (title, sub, lift, out) in enumerate((("Shut", "Bump sits in the groove", 0, 0),
                                                 ("Opening", f"Lid wall flexes {B.SNAP_P - B.LID_FIT:.1f} mm", 2.5, -(B.SNAP_P - B.LID_FIT)))):
        ox = 30 + i * PW
        d.text((ox + 20, 25), title, font=font(72), fill=INK)
        d.text((ox + 20, 125), sub, font=font(40, False), fill=INK)
        win = box(Y0, Z0, Y1, Z1)
        for shape, col in ((base, BASE), (translate(lid, out, shoulder + lift), LID)):
            g = shape.intersection(win)
            for p in getattr(g, "geoms", [g]):
                d.polygon([(ox + (y - Y0) * S + 100, TOP + (Z1 - z) * S) for y, z in p.exterior.coords],
                          fill=col, outline=INK, width=5)
        d.text((ox + 335, TOP + 30), "LID", font=font(56), fill="#8a5200")
        d.text((ox + 385, TOP + 620), "BASE", font=font(56), fill=BASE)
    img.save(B.PKG / "previews" / "08-snap-fit.png")


if __name__ == "__main__":
    main()
