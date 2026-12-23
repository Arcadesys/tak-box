"""Render previews from the exported STLs with three.js in headless Chromium.

Needs: npm three (symlinked at source/render/three) and Python playwright.
    python jeanie-and-chris/source/render.py            # all previews
    python jeanie-and-chris/source/render.py 06 08      # only these previews
"""
from __future__ import annotations

import functools
import http.server
import json
import shutil
import sys
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402

R = Path(__file__).parent / "render"
PV = B.PKG / "previews"
BOARD = "#232323"
NAVY, GOLD, WHITE, INK, RED, GREY = "#1f3b73", "#e8a33d", "#f7f7f2", "#1a1a1a", "#d43a2f", "#7d7d7d"
BAR = "#ff5a00"
GREEN, SILVER = "#1f8a4c", "#c9ccd2"   # shamrock team, ROB team
REP = json.loads((B.REPORTS / "geometry.json").read_text())


def T(tx=0, ty=0, tz=0, rz=0):
    c, s = np.cos(np.radians(rz)), np.sin(np.radians(rz))
    M = np.eye(4)
    M[:2, :2] = [[c, -s], [s, c]]
    M[:3, 3] = [tx, ty, tz]
    return M.flatten().tolist()


def stl(name, color, M, **kw):
    return dict(stl=f"models/{name}.stl", color=color, matrix=M, **kw)


def quarter(color, M, inlay=WHITE):
    return [stl("board-quarter", color, M), stl("board-quarter-grid-inlay", inlay, M)]


def board(z=0, spread=0.0):
    out = []
    for i, a in enumerate((0, 90, 180, 270)):
        d = np.array([np.cos(np.radians(a + 45)), np.sin(np.radians(a + 45))]) * spread
        out += quarter(BOARD, T(d[0], d[1], z, a))
    return out


import trimesh  # noqa: E402
PAWNS = {}


def pawn_item(name, color, cx, cy, z):
    if name not in PAWNS:
        PAWNS[name] = trimesh.load(B.MODELS / f"{name}.stl").bounds
    b = PAWNS[name]
    if name.endswith("-pawn"):                   # stand on the pawn's own axis; ROB's hands skew its bounding box
        return dict(stl=f"models/{name}.stl", color=color, matrix=T(cx, cy, z - b[0][2]))
    return dict(stl=f"models/{name}.stl", color=color,
                matrix=T(cx - (b[0][0] + b[1][0]) / 2, cy - (b[0][1] + b[1][1]) / 2, z - b[0][2]))


def tray_pieces(ox, oy, oz, team, cap, n_flats=21, pawn=None):
    """pawn: name of a pieces/*-capstone.stl to stand upright in the long well."""
    items = []
    left = n_flats
    cap_done = False
    for (x, y, cw, cd) in REP["cassette"]["wells"]:
        z = B.CAS_FLOOR
        if cw > B.WELL and pawn and not cap_done:
            cap_done = True
            items.append(pawn_item(pawn, cap, ox + x + cw / 2, oy + y + cd / 2, oz + z + B.PAD_FLAT))
            continue
        if cw > B.WELL and not cap_done:
            cap_done = True
            items.append(dict(box=list(B.CAP), color=cap, matrix=T(ox + x + 0.5, oy + y + 0.5, oz + z), edges=True))
            z += B.CAP[2]
            n = min(2, left)
        else:
            n = min(3, left)
        for _ in range(n):
            z += B.PAD_FLAT
            if pawn:                             # the real engraved flats of the same team
                items.append(pawn_item(pawn.replace("-pawn", "-flat"), team, ox + x + cw / 2, oy + y + cd / 2, oz + z))
                z += B.FLAT[2]
                continue
            items.append(dict(box=list(B.FLAT), color=team, matrix=T(ox + x + 0.5, oy + y + 0.5, oz + z), edges=True))
            z += B.FLAT[2]
        left -= n
    return items


ONLY = tuple(sys.argv[1:])


# ---------------------------------------------------------------- hinged case
def about_x(deg, y, z):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    M = np.eye(4)
    M[1:3, 1:3] = [[c, -s], [s, c]]
    M[1:3, 3] = [y - c * y + s * z, z - s * y - c * z]
    return M


def moved(items, M):
    return [dict(it, matrix=(M @ np.array(it["matrix"]).reshape(4, 4)).flatten().tolist()) for it in items]


def case_items(lid=180, latch=90, trays=True, slide=0.0, boards=True, lift=0.0):
    """The hinged case at any opening angle. slide: how far the board stack is pulled out of its half."""
    import case as C
    g = C.layout()
    I = T()
    swing = about_x(-lid, *g["axis"])
    out = [stl("case-tray-half", NAVY, I)]
    out += moved([stl("case-board-half", GOLD, I)], swing)
    out += moved([stl("case-latch", BAR, I)], swing @ about_x(-latch, *g["latch_axis"]))
    s, (L, W, H) = B.BOX_WALL + B.SLIDE, g["tray"]
    if trays:
        for i, (col, pawn, tc) in enumerate(((GREEN, "shamrock-pawn", GREY), (SILVER, "rob-pawn", "#4a4a4a"))):
            y, z = s + i * (W + B.CAS_GAP), B.BOX_FLOOR + lift
            out += [stl("cassette", tc, T(s, y, z))] + tray_pieces(s, y, z, col, col, pawn=pawn)
    if boards:
        t = B.BOARD_T + B.RIDGE_H + B.PAD_BOARD
        z = g["lid_rim"] + C.LIP_FLAT + C.LIP_IN - (B.SLIDE + 0.2) + 0.05
        q = []
        for i in range(4):                       # grid side towards the trays, so it faces up when the case is open
            flip = np.diag([-1.0, 1.0, -1.0, 1.0])
            flip[:3, 3] = [B.BOX_WALL + s + 0.2 + B.Q - B.BOX_WALL, s + 0.2, z + i * t + B.BOARD_T + B.RIDGE_H]
            q += moved(quarter(BOARD, T()), T4(0, -slide, 0) @ flip)
        out += moved(q, swing)
    return out


def T4(x, y, z):
    return np.array(T(x, y, z)).reshape(4, 4)


def shoot(page, name, spec, title, sub, crop=False):
    if ONLY and not name.startswith(ONLY):
        return
    (R / "scene.json").write_text(json.dumps(spec))
    page.goto("http://127.0.0.1:8765/index.html")
    page.wait_for_function("window.DONE === true", timeout=60000)
    tmp = R / "_shot.png"
    page.locator("canvas").screenshot(path=str(tmp))
    img = Image.open(tmp).convert("RGB")
    if crop:                                     # trim the empty white around a wide scene
        x0, y0, x1, y1 = ImageChops.difference(img, Image.new("RGB", img.size, "white")).getbbox()
        img = img.crop((max(x0 - 50, 0), max(y0 - 30, 0), x1 + 50, y1 + 40))
    band = 190
    out = Image.new("RGB", (img.width, img.height + band), "white")
    out.paste(img, (0, band))
    d = ImageDraw.Draw(out)
    fb = ImageFont.truetype("DejaVuSans-Bold.ttf", 64)
    fr = ImageFont.truetype("DejaVuSans.ttf", 40)
    d.text((50, 30), title, font=fb, fill="black")
    d.text((50, 115), sub, font=fr, fill="#1a1a1a")
    out.save(PV / f"{name}.png")
    tmp.unlink()


def main():
    PV.mkdir(exist_ok=True)
    for old in PV.glob("*.png"):
        if not ONLY or old.name.startswith(ONLY):
            old.unlink()
    models = R / "models"
    if models.exists() or models.is_symlink():
        models.unlink() if models.is_symlink() else shutil.rmtree(models)
    models.symlink_to(B.MODELS)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(R))
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None

    from playwright.sync_api import sync_playwright
    L, Wc, Hc = REP["cassette"]["size"]
    o = REP["box"]["closed_outer"]
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        page = br.new_page(viewport=dict(width=1800, height=1300), device_scale_factor=1)
        size = dict(width=1800, height=1300)

        # 1 assembled board in play, trays beside it
        items = board()
        items.append(stl("cassette", GREY, T(-60, -95 - Wc - 14, 0)))
        items += tray_pieces(-60, -95 - Wc - 14, 0, GREEN, GREEN, pawn="shamrock-pawn")
        items.append(stl("cassette", GREY, T(60 - L + 0, 95 + 14, 0)))
        items += tray_pieces(60 - L, 95 + 14, 0, SILVER, SILVER, pawn="rob-pawn")
        shoot(page, "01-ready-to-play", dict(size, width=1800, height=1300, items=items, view=[-0.25, -0.75, 1.1], fov=24),
              "Ready to play", "4 board quarters joined. Each player keeps their own tray of pieces.")

        # 2 board exploded
        shoot(page, "02-board-quarters", dict(size, items=board(spread=26), view=[-0.35, -0.7, 1.2], fov=24),
              "Board: 4 identical jigsaw quarters", "Black body, white grid 0.2 mm proud (CANVAS). All 4 are the same print.")

        # 3 tray close-up
        items = [stl("cassette", GREY, T(0, 0, 0))] + tray_pieces(0, 0, 0, GREEN, GREEN, pawn="shamrock-pawn")
        items += [stl("cassette", GREY, T(0, Wc + 20, 0))] + tray_pieces(0, Wc + 20, 0, SILVER, SILVER, pawn="rob-pawn")
        shoot(page, "03-player-tray", dict(size, items=items, view=[-0.45, -0.9, 0.9], fov=22),
              "Piece holder (one per player)", f"21 flats and 1 pawn each. {L:.0f} × {Wc:.0f} × {Hc:.0f} mm")
        # 10 the pawn seat, empty and in use
        corner = trimesh.load(B.MODELS / "cassette.stl").slice_plane([31.5, 0, 0], [-1, 0, 0], cap=True)
        corner = corner.slice_plane([0, 25, 0], [0, -1, 0], cap=True)
        corner.export(R / "_corner.stl")
        x, y, cw, cd = REP["cassette"]["wells"][0]
        items = []
        for i, pn in enumerate([None, ("shamrock-pawn", GREEN), ("rob-pawn", NAVY)]):
            items.append(dict(stl="_corner.stl", color=GOLD, matrix=T(i * 42, 0, 0)))
            if pn:
                items.append(pawn_item(*pn, i * 42 + x + cw / 2, y + cd / 2, B.CAS_FLOOR))
        shoot(page, "10-pawn-seat", dict(size, height=1000, items=items, view=[0.0, -0.8, 1.5], fov=20, zoom=0.64),
              "New: a round seat for the pawn", "Left: empty seat. Middle: shamrock. Right: ROB. (Cut-away corner.)")
        (R / "_corner.stl").unlink()

        # 4 packing order, exploded
        S = B.BOX_WALL + B.SLIDE
        items = [stl("box-base", NAVY, T(0, 0, 0))]
        z = B.BOX_FLOOR + 22
        items += [stl("cassette", GREY, T(S, S, z))] + tray_pieces(S, S, z, GREEN, GREEN, pawn="shamrock-pawn")
        items += [stl("cassette", "#4a4a4a", T(S, S + Wc + B.CAS_GAP, z))] + tray_pieces(S, S + Wc + B.CAS_GAP, z, SILVER, SILVER, pawn="rob-pawn")
        z += Hc + 22
        qx0 = -B.KNOB_DEPTH
        for i in range(4):
            items += quarter(BOARD, T(S + 0.2 - qx0, S + 0.2, z + i * (B.BOARD_T + 6)))
        z += 4 * (B.BOARD_T + 6) + 22
        items.append(stl("box-lid", GOLD, T(0, 0, z)))
        shoot(page, "04-packing-order", dict(size, width=1400, height=1800, items=items, view=[-0.6, -1.0, 0.45], fov=26),
              "How it packs", "Base, 2 trays, 4 quarters, lid.")

        # 5 closed box, 9 the band
        OX, OY, OZ = o
        lid_z = OZ - REP["box"]["lid_height"]

        def box_items(dx=0, band=True):
            out = [stl("box-base", NAVY, T(dx, 0, 0)), stl("box-lid", GOLD, T(dx, 0, lid_z))]
            if band:                                  # a bought band, drawn as four flat straps
                w, t = B.BAND_W, 1.2
                x = dx + (OX - w) / 2
                for dims, at in (([w, OY + 2 * t, t], (x, -t, OZ)), ([w, OY + 2 * t, t], (x, -t, -t)),
                                 ([w, t, OZ], (x, -t, 0)), ([w, t, OZ], (x, OY, 0))):
                    out.append(dict(box=dims, color=BAR, matrix=T(*at)))
            return out
        wl = REP["box"]["with_guides"]
        shoot(page, "05-box-closed", dict(size, width=1400, height=1100, items=box_items(), view=[0.6, -1.0, 0.7], fov=24),
              "Closed box with its band", f"{wl[0]:.0f} × {wl[1]:.0f} × {wl[2]:.0f} mm. A 25 mm elastic band holds it shut.")
        shoot(page, "09-band", dict(size, width=2600, height=1500, items=box_items() + box_items(165, False),
                                    view=[0.45, -1.0, 0.6], fov=22),
              "Left: band on.  Right: band off", "Two low guides on the front and back keep the band centred.", crop=True)
        # 11 to 14 the hinged case
        fit = json.loads((B.REPORTS / "hinged-case.json").read_text())
        shoot(page, "11-case-open", dict(size, width=1800, height=1300, items=case_items(), view=[-0.75, -0.35, 1.0], fov=24, zoom=0.8),
              "Hinged case, open and packed", "Trays in one half. The 4 board pieces in the other.")
        steps = [("1. Drop in both trays", case_items(boards=False, lift=38)),
                 ("2. Slide in the board pieces", case_items(slide=62)),
                 ("3. Swing the board half over", case_items(lid=80)),
                 ("4. Fold the latch down, click", case_items(lid=0, latch=0))]
        if not ONLY or "12-case-packing".startswith(ONLY):
            cells = []
            for i, (label, items) in enumerate(steps):
                shoot(page, "12-case-packing", dict(size, width=1300, height=1000, items=items, view=[-0.75, -0.45 if i < 3 else -1.0, 0.85], fov=24, zoom=(0.8, 0.8, 1.0, 1.0)[i]), label, "")
                cells.append(Image.open(PV / "12-case-packing.png").convert("RGB"))
            w, h = cells[0].size
            sheet = Image.new("RGB", (2 * w, 2 * h), "white")
            for i, c in enumerate(cells):
                sheet.paste(c, ((i % 2) * w, (i // 2) * h))
            sheet.save(PV / "12-case-packing.png")
        b = fit["closed_outer"]
        shoot(page, "13-case-shut", dict(size, width=1500, height=1150, items=case_items(lid=0, latch=0), view=[0.55, -1.0, 0.65], fov=24, zoom=0.9),
              "Hinged case, shut", f"{b['body'][0]:.0f} × {b['depth_with_hinge_and_latch']:.0f} × {b['body'][2]:.0f} mm, with the hinge and latch.")
        shoot(page, "14-case-as-printed", dict(size, width=1800, height=1300, items=case_items(trays=False, boards=False), view=[-0.75, -0.45, 1.0], fov=24, zoom=0.8),
              "How the case prints", "Open and flat, in one piece. The hinge and latch are already joined.")
        # 6 the two teams up close
        items = [stl("shamrock-pawn", GREEN, T(-14, 0, 0)), stl("rob-pawn", SILVER, T(14, 0, 0, 0)),
                 stl("shamrock-flat", GREEN, T(-14, -30, 0)), stl("rob-flat", SILVER, T(14, -30, 0))]
        shoot(page, "06-pieces", dict(size, width=1600, height=1300, items=items, view=[0.0, -1.0, 0.75], fov=22),
              "Shamrock team and ROB team", "ROB flats have a knurled edge. Shamrock flats are smooth.")
        items = [stl("shamrock-pawn", GREEN, T(-12, 0, 0)), stl("rob-pawn", SILVER, T(12, 0, 0))]
        shoot(page, "07-pawns-front", dict(size, width=1600, height=1300, items=items, view=[0.0, -1.0, 0.18], fov=20),
              "The two pawns, front view", "Meshy models, 25.4 mm tall, necks thickened to 4.8 mm.")
        # 8 the two flats: imprint and edge
        items = [stl("shamrock-flat", GREEN, T(-13, 0, 0)), stl("rob-flat", SILVER, T(13, 0, 0))]
        shoot(page, "08-flats", dict(size, width=1600, height=1000, items=items, view=[0.0, -1.0, 1.0], fov=20, zoom=0.65),
              "Tell them apart by touch", "Shamrock: smooth edge. ROB: knurled edge. Imprint on both faces.")
        # 9 from above, with the recess shaded dark so the shapes are easy to see
        if not ONLY or "09-flats-top".startswith(ONLY):
            import pieces as PC
            for team, shape, x in (("shamrock", PC.shamrock_imprint(), -13), ("rob", PC.rob_imprint(), 13)):
                B.to_trimesh(B.extrude(shape, 0.05)).export(R / f"_{team}.stl")
                items.append(dict(stl=f"_{team}.stl", color="#101010", matrix=T(x, 0, 7.4)))
            shoot(page, "09-flats-top", dict(size, width=1600, height=1000, items=items, view=[0.0, -0.02, 1.0], fov=20, zoom=0.65),
                  "The two imprints, from above", "Recess shaded dark in this picture only. It prints in one colour.")
            for team in ("shamrock", "rob"):
                (R / f"_{team}.stl").unlink()
        br.close()
    srv.shutdown()
    models.unlink()


if __name__ == "__main__":
    main()
