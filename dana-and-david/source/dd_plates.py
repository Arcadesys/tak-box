"""One print plate per team: 21 flats and 1 pawn, single colour PLA. Run after dd_pieces.py.

Uses the Jeanie and Chris plate writer, so the Centauri Carbon 2 settings are the
same: 0.20 mm layers, and 0.10 mm layers with a brim on the pawn. No supports.
"""
import json

import dd_pieces as D
import piece_plates as P

COLOURS = {"pencil": "#8E44D6", "wrench": "#1A1A1A"}


def main():
    P.B.MODELS, P.B.PLATES = D.MODELS, D.PKG / "PRINT"
    P.B.PLATES.mkdir(exist_ok=True)
    P.COLOURS = {"pencil": "#8E44D6", "wrench": "#1A1A1A"}
    P.OVERRIDES = {f"{t}-pawn": P.PAWN for t in D.TEAMS}
    info = [P.write("pencil", "01-pencil-pieces"), P.write("wrench", "02-wrench-pieces")]
    (D.REPORTS / "plates.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
