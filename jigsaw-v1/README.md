# Tak jigsaw v1: four-piece board, two player trays, one box

A much simpler Tak set. There are no hinges, hooks or sliding covers.

- **Board:** four identical quarters that press together like a jigsaw. Print the same part four times.
- **Player trays:** one per player. Each holds 21 flats in stacks of 3 and one capstone. During play, each player keeps their own tray beside the board, so nobody sorts through loose pieces.
- **Box:** a base and a slip-over lid. The trays go in first, then the four quarters stack on top of them.

![Ready to play](previews/01-ready-to-play.png)

## Sizes (mm)

| Part | Size | Notes |
|---|---|---|
| Assembled board | 190 × 190 × 5 | 5 × 5 field, 36 mm cells, 180 mm field (same as V16 to V26) |
| One quarter | 105.5 × 95 × 5 | includes the 10.5 mm knob |
| Player tray | 105.9 × 47.5 × 27.6 | 8 wells: 7 square (21 mm), 1 long (27 × 21 mm) |
| Closed box | 111.3 × 100.8 × 52.2 | base 21.6 tall, lid 40.6 tall, 10 mm overlap |

Pieces used for every fit check: the original **20 × 20 × 8 mm flats**, the **Cat and Witch pawn capstones** (round, 19.4 mm across, 25.4 mm tall, from `pieces/*-capstone.stl`) and the flat capstone envelope of **26 × 20 × 8 mm** (weighted v2). The tray is deep enough for the pawn to stand upright, with 0.6 mm to spare.

## How the parts work

**Board quarters.** Each quarter has a knob on one inside edge and a socket on the other. Turning one quarter 90° gives the next quarter, so all four are the same print. Press each knob straight down into its neighbour's socket. The socket is 0.15 mm larger than the knob on every side. The knob is 8 mm wide at its neck and 12 mm wide at its head, so the quarters can't pull apart sideways. The seams run through the middle row and middle column, and a small ring marks the centre point. The grid is cut 0.8 mm into the top surface, so you can feel it as well as see it. A matching grid inlay (`models/board-quarter-grid-inlay.stl`) fills those grooves if you want contrasting-colour lines.

![The four quarters](previews/02-board-quarters.png)

**Player trays.** Each tray has 8 wells. The long well (26 mm deep) takes either a pawn capstone standing upright, or a flat capstone with 2 flats on top. The other 7 wells take 3 flats each, which is exactly 21 flats with a pawn, or room for 23 with a flat capstone. A 12 mm finger channel runs across each column of wells. It cuts through both long walls and the middle divider and goes down to 2 mm above the floor. That lets you pinch a flat from either side, and the flats (20 mm) can't fall out through it. You can also tip the tray over to pour the pieces out.

![Player tray](previews/03-player-tray.png)

**Box.** The trays stand 8 mm above the base rim, so they're easy to grab. The four quarters stack on top of the trays and act as the trays' lid. The box lid slides over a stepped lip on the base with 0.2 mm clearance on each side. Small ribs inside the lid keep the board stack centred.

![How it packs](previews/04-packing-order.png)

## Print

There are three plates for the Elegoo Centauri Carbon 2 (256 mm bed). Each one is a geometry-only 3MF: open it, pick your PLA profile and slice.

1. `PRINT/01-board-quarters-x4.3mf`: four quarters, grooves facing up. For two-colour lines, add the inlay STL to each quarter in the slicer and give it its own filament.
2. `PRINT/02-cassettes-x2.3mf`: two trays, open side up.
3. `PRINT/03-box-base-and-lid.3mf`: base open side up, lid upside down.

These plates have not been sliced. There's no ElegooSlicer in this environment, so there are no time or weight estimates yet.

## Checks run (digital only)

`python jigsaw-v1/source/build.py`, then `plates.py`, then `render.py`. Python 3.13 with manifold3d, shapely and trimesh. Previews are rendered from the exported STLs with three.js in headless Chromium.

- All five meshes are watertight single solids. Each 3MF loads back with every named object present.
- The four rotated quarters overlap by 0 mm² and tile the 190 mm square. The only open area is the 17.5 mm² of socket clearance.
- The trays fit inside the box with 0.3 mm on each side and a 0.4 mm gap between them. The quarter stack fits with 0.5 mm on each side. The stack height is 47.6 mm against 48.2 mm of inside height.
- Each tray holds 21 flats plus a pawn capstone standing upright (0.6 mm headroom), or 23 flats plus a flat capstone. Each player needs 21 flats and 1 capstone.

Nothing here has been printed yet. Knob fit, lid friction and tray handling all still need a physical check.

## Next small physical trial

Print **two quarters only** (about 45 cm³ each). Press them together and check that the knob seats with a light push and doesn't wobble. If it's too tight or too loose, change `FIT` in `source/build.py` (0.15 mm now) and rebuild. Then print one tray and test pinching flats out through the finger channels.
