"""Print plates: one per team (21 flats and 1 pawn) and the two-colour board. Run after dd_pieces.py.

Uses the Jeanie and Chris plate writer, so the Centauri Carbon 2 settings are the
same: 0.20 mm layers, and 0.10 mm layers with a brim on the pawn. No supports.

The board is the Jeanie and Chris board (same meshes and settings) in mint with
black grid lines. Black stays on slot 1, so only the slot 2 spool changes.
"""
import json

import dd_pieces as D
import piece_plates as P
import plates as PL

COLOURS = {"pencil": "#8E44D6", "wrench": "#1A1A1A"}
BOARD = {"body": (2, "#A4E5D6"), "grid": (1, "#111111")}   # (CANVAS slot, colour)


def main():
    P.B.MODELS, P.B.PLATES = D.MODELS, D.PKG / "PRINT"
    P.B.PLATES.mkdir(exist_ok=True)
    PL.P, PL.SLOTS = P.B.PLATES, BOARD
    P.COLOURS = COLOURS
    P.OVERRIDES = {f"{t}-pawn": P.PAWN for t in D.TEAMS}
    info = [P.write("pencil", "01-pencil-pieces"), P.write("wrench", "02-wrench-pieces"),
            PL.board_canvas("03-mint-board-x4-CANVAS")]
    (D.REPORTS / "plates.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
