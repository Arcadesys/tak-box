"""Print plates, one per team: 21 flats and 1 pawn, plus a trial plate
for each (1 flat and 1 pawn). Run after bp_pieces.py.

Uses the Jeanie and Chris plate writer, so the Centauri Carbon 2 settings are the
same: 0.20 mm layers, and 0.10 mm layers with a brim on the pawn. No supports.
The board uses the Jeanie and Chris quarters (black, white lines) and settings, on
its own plate layout: centred, no brim, purge tower clear behind. The shared plate
puts a 6 mm brim past the edge of the bed and into the neighbouring quarters.
"""
import json
import tempfile
from pathlib import Path

from manifold3d import Manifold

import bp_pieces as D
import piece_plates as P
import plates as PL

COLOURS = {"fish": "#1F8FFF", "sunflower": "#FF8A14"}
BOARD_SETTINGS = {"brim_type": "no_brim", "wipe_tower_x": ["110"], "wipe_tower_y": ["213"],
                  "print_settings_id": "Tak board 0.10 PLA",
                  "filament_settings_id": ["Tak black PLA @CC2", "Tak white PLA @CC2", "unused 3 PLA @CC2", "unused 4 PLA @CC2"]}
GAP, LEFT, FRONT = 4.0, 20.25, 4.75


NAMES = {"fish": "blue", "sunflower": "orange"}


def write(team, name, flats=P.B.FLATS_PER_PLAYER):
    """One plate. Filament 1 is the team colour; the other three slots are not used."""
    full = P.B.FLATS_PER_PLAYER
    spare = [f"unused {i} PLA @CC2" for i in (2, 3, 4)]
    P.PROJECT["filament_settings_id"] = [f"Tak {NAMES[team]} PLA @CC2", *spare]
    P.B.FLATS_PER_PLAYER = flats
    try:
        return P.write(team, name)
    finally:
        P.B.FLATS_PER_PLAYER = full


def canvas(name, groups):
    """Write a board plate with the shared CANVAS writer and the settings above."""
    shared = PL.SETTINGS
    settings = {**json.loads(shared.read_text()), **BOARD_SETTINGS}
    with tempfile.TemporaryDirectory() as tmp:
        PL.SETTINGS, PL.P = Path(tmp) / "settings.json", P.B.PLATES
        PL.SETTINGS.write_text(json.dumps(settings))
        try:
            return PL.canvas_plate(name, groups)
        finally:
            PL.SETTINGS = shared


def boards():
    quarter, grid = (PL.trimesh.load(D.JC_SOURCE.parent / "models" / f"board-quarter{k}.stl") for k in ("", "-grid-inlay"))
    w, d = quarter.extents[:2]
    four = [(f"quarter-{i + 1}", {"body": quarter, "grid": grid},
             (LEFT + (i % 2) * (w + GAP), FRONT + (i // 2) * (d + GAP))) for i in range(4)]
    # the real knob and the real socket, cut out of a quarter, for a quick fit test
    solid = D.load(D.JC_SOURCE.parent / "models" / "board-quarter.stl")[1]
    k = P.B.KNOB_AT
    crop = lambda x0, y0, x1, y1: P.B.to_trimesh(solid ^ Manifold.cube((x1 - x0, y1 - y0, 20)).translate((x0, y0, -5)))  # noqa: E731
    fit = [("knob", {"body": crop(-12, k - 14, 10, k + 14)}, (100, 110)),
           ("socket", {"body": crop(k - 14, -1, k + 14, 20)}, (130, 110))]
    return [canvas("03-black-board-x4-CANVAS", four), canvas("00-board-fit-trial", fit)]


def main():
    P.B.MODELS, P.B.PLATES = D.MODELS, D.PKG / "PRINT"
    P.B.PLATES.mkdir(exist_ok=True)
    P.COLOURS = COLOURS
    P.OVERRIDES = {f"{t}-pawn": P.PAWN for t in D.TEAMS}
    info = [write("fish", "01-fish-pieces"), write("sunflower", "02-sunflower-pieces"),
            write("fish", "00-fish-trial", flats=1), write("sunflower", "00-sunflower-trial", flats=1)]
    info += boards()
    (D.REPORTS / "plates.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
