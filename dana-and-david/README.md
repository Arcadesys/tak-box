# Tak set for Dana and David

Two teams: a purple **pencil** for Dana and a black **wrench** for David.

![The two teams](previews/01-the-two-teams.png)

| Part | File | Size (mm) | Notes |
|---|---|---|---|
| Pencil pawn | `models/pencil-pawn.stl` | 12.6 × 12.6 × 25.4 | hexagonal barrel, scalloped sharpening, blunt 2 mm tip |
| Wrench pawn | `models/wrench-pawn.stl` | 14.8 × 12.6 × 25.2 | open jaw at the top, 6.4 × 5.6 mm handle |
| Pencil flat | `models/pencil-flat.stl` | 20 × 20 × 8 | **smooth edge** |
| Wrench flat | `models/wrench-flat.stl` | 20 × 20 × 8 | **knurled edge** |

Imprints are recessed 0.6 mm on both faces. The knurl is cut into the sides, so the flats keep their size.

![The two imprints](previews/03-imprints.png)

## Print

- `PRINT/01-pencil-pieces.3mf`: 21 flats and the pencil pawn, purple PLA. A medium purple stands out from both the black pieces and the mint board.
- `PRINT/02-wrench-pieces.3mf`: 21 flats and the wrench pawn, black PLA.

Both use the Centauri Carbon 2 settings from the Jeanie and Chris plates: 0.20 mm layers, and 0.10 mm layers with a brim on the pawns. No supports.

**First trial:** print one flat of each team and both pawns.

## Board: mint with black grid lines

![The mint board](previews/05-mint-board.png)

`PRINT/03-mint-board-x4-CANVAS.3mf`: the four Jeanie and Chris board quarters with the same shape and print settings (0.10 mm layers, lines 0.2 mm proud). Only the colours and slots differ:

- **Slot 1: black** (grid lines)
- **Slot 2: mint** (board)

First trial: two quarters, to check the knob fit and the mint. Use a medium purple for the pencil pieces, since lavender would fade into the mint.

## Trays and box

The pieces are the same sizes as the [Jeanie and Chris](../jeanie-and-chris/README.md) set and use its player trays (13.2 mm round pawn seat).

![In the trays](previews/04-in-the-trays.png)

## Checks (digital only, nothing printed)

- All four parts are single watertight solids. The pawns have no overhang past 45°.
- 21 flats and a pawn of each team fit the tray on main with no overlap, with the pawn turned to 24 angles. They also fit the deeper tray in PR 47.
- Both piece plates read back with all 22 objects. The board plate reads back with all 8 parts on the right slots.
- Each part slices in PrusaSlicer with generic settings and no supports, about 45 g per team. It suggests a brim for bed grip on the wrench pawn (the plate has one) and on the pencil flat (the plate has none), and notes bridging over the pencil flat's lower imprint. The plates have not been opened in ElegooSlicer.

## Rebuild

Install `../jeanie-and-chris/requirements.txt`, then run `source/dd_pieces.py`, `source/dd_plates.py` and `source/dd_render.py` (needs Node Playwright and `THREE_DIR` set to an npm `three` folder). The scripts share code with `../jeanie-and-chris/source/`.
