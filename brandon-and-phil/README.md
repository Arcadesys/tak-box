# Tak set for Brandon and Phil

Two teams: a blue **fish** for Brandon and an orange **sunflower** for Phil.

![The two teams](previews/01-the-two-teams.png)

| Part | File | Size (mm) | Notes |
|---|---|---|---|
| Fish pawn | `models/fish-pawn.stl` | 16.5 × 12.6 × 25.4 | leaping fish standing on its forked tail |
| Sunflower pawn | `models/sunflower-pawn.stl` | 17.8 × 18.7 × 25.4 | two rows of petals, domed seed head, 5.2 mm stem |
| Fish flat | `models/fish-flat.stl` | 20 × 20 × 8 | **smooth edge** |
| Sunflower flat | `models/sunflower-flat.stl` | 20 × 20 × 8 | **knurled edge** |

Imprints are recessed 0.6 mm on both faces. The knurl is cut into the sides, so the flats keep their size.

![The two imprints](previews/03-imprints.png)

## Print

- `PRINT/01-fish-pieces.3mf`: 21 flats and the fish pawn, blue PLA. Use a bright blue; navy would disappear on the black board.
- `PRINT/02-sunflower-pieces.3mf`: 21 flats and the sunflower pawn, orange PLA.
- `PRINT/03-black-board-x4-CANVAS.3mf`: all four board quarters on one plate. Slot 1 black, slot 2 white. 0.10 mm layers, lines 0.2 mm proud, no brim. About 7 h 46 min, 113 g black and 8 g white.
- `PRINT/00-board-fit-trial.3mf`: one real knob and one real socket cut from a quarter, black only. About 22 min, 4 g.

The quarters are the Jeanie and Chris shape and settings, on a corrected plate: the shared plate's 6 mm brim runs off the front edge of the bed and into the neighbouring quarters and sockets.

The piece plates use the Centauri Carbon 2 settings from the Jeanie and Chris plates: 0.20 mm layers, and 0.10 mm layers with a brim on the pawns. No supports.

**First trial:** one flat and the pawn: `PRINT/00-fish-trial.3mf` (about 28 min, 4 g) or `PRINT/00-sunflower-trial.3mf` (about 33 min, 5 g).

Sliced estimates for the full plates: fish 3 h 9 min, 49 g; sunflower 3 h 41 min, 51 g. The plates print from filament 1, so map filament 1 to the orange (or blue) CANVAS slot before sending.

![On the board](previews/05-on-the-board.png)

## Trays and box

The pieces use the [Jeanie and Chris](../jeanie-and-chris/README.md) player trays and box.

![In the trays](previews/04-in-the-trays.png)

## Checks (digital only, nothing printed)

- All four parts are single watertight solids.
- Sliced every 0.1 mm, neither pawn has a part that starts in mid-air. The sunflower has no layer step over 0.2 mm. The fish has small ones, at the roof of its mouth and the scale grooves.
- 21 flats and a pawn of each team fit the tray on main with no overlap, with the pawn turned to 24 angles. They also fit the deeper tray in PR 47.
- Both piece plates read back with all 22 objects.
- Each part slices in PrusaSlicer with generic PLA settings and no supports, about 43 to 45 g per team. It suggests a brim for bed grip on both pawns (the plates have one) and on the fish flat (the plate has none), and notes bridging over the sunflower flat's lower imprint. The board plate slices in OrcaSlicer with no conflicts: parts 3.5 mm or more inside the bed, purge tower 11 mm behind them. The knob fit has not been test printed. All four piece plates also slice in OrcaSlicer 2.5.5 (ElegooSlicer is based on it) with the plates' own Centauri Carbon 2 settings: no warnings, one filament, brim on the pawn only. Not opened in ElegooSlicer itself.

## Rebuild

Install `../jeanie-and-chris/requirements.txt`, then run `source/bp_pieces.py`, `source/bp_plates.py` and `source/bp_render.py` (needs Node Playwright and `THREE_DIR` set to an npm `three` folder). The scripts share code with `../jeanie-and-chris/source/`.
