"""Previews from the exported STLs, using the Jeanie and Chris three.js page.

    THREE_DIR=/path/to/node_modules/three python dana-and-david/source/dd_render.py
Needs Node with playwright, and npm three.
"""
import functools
import http.server
import json
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import dd_pieces as D

B = D.B
BLACK, PURPLE = "#2b2b2b", "#9a4fe0"
HERE = Path(__file__).parent


def at(x=0, y=0, z=0):
    return [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z, 0, 0, 0, 1]


def item(name, color, *pos):
    return dict(stl=f"{name}.stl", color=color, matrix=at(*pos))


def main():
    out = D.PKG / "previews"
    out.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp())
    shutil.copy(D.JC_SOURCE / "render" / "index.html", root)
    (root / "three").symlink_to(os.environ["THREE_DIR"])
    for f in D.MODELS.glob("*.stl"):
        shutil.copy(f, root)
    shutil.copy(D.JC_SOURCE.parent / "models" / "cassette.stl", root)
    for t in D.TEAMS:
        B.to_trimesh(B.extrude(D.IMPRINTS[t](), 0.05)).export(root / f"{t}-ink.stl")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def shoot(name, title, sub, items, view, fov=20, zoom=0.8, w=1600, h=1100):
        (root / "scene.json").write_text(json.dumps(dict(width=w, height=h, items=items, view=view, fov=fov, zoom=zoom)))
        raw = root / "raw.png"
        subprocess.run(["node", str(HERE / "shot.mjs"), str(srv.server_port), str(w), str(h), str(raw)], check=True)
        img = Image.new("RGB", (w, h + 190), "white")
        img.paste(Image.open(raw).convert("RGB"), (0, 190))
        d = ImageDraw.Draw(img)
        d.text((50, 25), title, font=ImageFont.truetype("DejaVuSans-Bold.ttf", 70), fill="black")
        d.text((50, 118), sub, font=ImageFont.truetype("DejaVuSans.ttf", 44), fill="black")
        img.save(out / f"{name}.png")

    team = {"pencil": BLACK, "wrench": PURPLE}
    shoot("01-the-two-teams", "Dana: pencil.  David: wrench.", "Dana's flats are smooth. David's have a knurled edge.",
          [item(f"{t}-{k}", c, x, y) for (t, c), x in zip(team.items(), (-13, 13)) for k, y in (("pawn", 0), ("flat", -26))],
          [0, -1, 0.75], zoom=0.72, h=1300)
    shoot("02-pawns-front", "The two capstone pawns", "Front . 25.4 mm tall. No supports needed.",
          [item(f"{t}-pawn", c, x) for (t, c), x in zip(team.items(), (-10, 10))], [0, -1, 0.15], zoom=0.85)
    shoot("03-imprints", "The two imprints, from above", "Dark and white fill is for this picture only. Each prints in one color.",
          [item(f"{t}-flat", c, x) for (t, c), x in zip(team.items(), (-12, 12))]
          + [item("pencil-ink", "#ffffff", -12, 0, 7.4), item("wrench-ink", "#000000", 12, 0, 7.4)], [0, -0.02, 1], zoom=0.68, h=1000)
    rep = json.loads((D.JC_SOURCE.parent / "reports" / "geometry.json").read_text())["cassette"]
    items = []
    for i, (t, c) in enumerate(team.items()):
        oy = -i * (rep["size"][1] + 16)
        items.append(item("cassette", "#d9d9d9", 0, oy))
        sx, sy = rep["pawn_seat"]["centre"]
        items.append(item(f"{t}-pawn", c, sx, oy + sy, B.CAS_FLOOR))
        items += [item(f"{t}-flat", c, x + w / 2, oy + y + d / 2, B.CAS_FLOOR + k * 8)
                  for x, y, w, d in rep["wells"][1:] for k in range(B.STACK)]
    shoot("04-in-the-trays", "Full sets in the player trays", "21 flats and 1 pawn each.", items, [-0.35, -0.9, 1.0], zoom=1.0)
    srv.shutdown()
    shutil.rmtree(root)


if __name__ == "__main__":
    main()
