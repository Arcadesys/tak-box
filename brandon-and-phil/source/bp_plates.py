"""Print plates, one per team: 21 flats and 1 pawn. Run after bp_pieces.py.

Uses the Jeanie and Chris plate writer, so the Centauri Carbon 2 settings are the
same: 0.20 mm layers, and 0.10 mm layers with a brim on the pawn. No supports.
The board is the Jeanie and Chris board file, copied unchanged (black, white lines).
"""
import json
import shutil

import bp_pieces as D
import piece_plates as P

COLOURS = {"fish": "#1F8FFF", "sunflower": "#FF8A14"}
BOARD = "01-board-quarters-x4-CANVAS.3mf"


def main():
    P.B.MODELS, P.B.PLATES = D.MODELS, D.PKG / "PRINT"
    P.B.PLATES.mkdir(exist_ok=True)
    P.COLOURS = COLOURS
    P.OVERRIDES = {f"{t}-pawn": P.PAWN for t in D.TEAMS}
    info = [P.write("fish", "01-fish-pieces"), P.write("sunflower", "02-sunflower-pieces")]
    shutil.copyfile(D.JC_SOURCE.parent / "PRINT" / BOARD, P.B.PLATES / "03-black-board-x4-CANVAS.3mf")
    info.append(dict(file="PRINT/03-black-board-x4-CANVAS.3mf", copied_from=f"jeanie-and-chris/PRINT/{BOARD}"))
    (D.REPORTS / "plates.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
