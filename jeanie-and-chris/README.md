# Tak set for Jeanie and Chris (commission)

This is a commission fork of [jigsaw v1](../jigsaw-v1/README.md). It starts as an exact copy: rebuilding it gives the same models byte for byte. Change this package for the commission and leave `jigsaw-v1/` as the reference design.

## Commission notes

Two teams: **Shamrock** and **ROB** (a stylised take on the R.O.B. robot).

![The two teams](previews/06-pieces.png)

| Part | File | Size (mm) | Notes |
|---|---|---|---|
| Shamrock pawn | `models/shamrock-pawn.stl` | 11.7 × 11.7 × 25.4 | Austen's Meshy model (task `cb0ae6b8`) |
| ROB pawn | `models/rob-pawn.stl` | 12.7 × 14.4 × 25.4 | Austen's Meshy model (task `b166160d`) |
| Shamrock flat | `models/shamrock-flat.stl` | 20 × 20 × 8 | **smooth edge**; three-leaf shamrock with raised veins and a stem, recessed 0.6 mm on both faces |
| ROB flat | `models/rob-flat.stl` | 20 × 20 × 8 | **knurled edge**; ROB's head, ring eyes, torso, arms and hands, recessed 0.6 mm on both faces |
| `*-simple` alternates | `models/*-simple.stl` | pawns 19.4 × 25.4 | drawn in CadQuery, print upright with no supports |

![The two flats](previews/08-flats.png)

![The two imprints from above](previews/09-flats-top.png)

**Knurl.** The diamond pattern is cut 0.6 mm *into* the four sides, so a knurled flat is still exactly 20 × 20 mm. The top and bottom rims and the rounded corners stay plain, so stacks sit flat. To move the knurl to the other team, change `KNURLED = "rob"` to `"shamrock"` in `source/pieces.py`, then run `pieces.py` and `piece_plates.py`.

### Piece plates

- `PRINT/04-shamrock-pieces.3mf`: 21 smooth flats and the shamrock pawn.
- `PRINT/05-rob-pieces.3mf`: 21 knurled flats and the ROB pawn.

Each plate is one colour on slot 1. They use the board's Centauri Carbon 2 PLA settings with 0.20 mm layers and no prime tower. The pawns are set to 0.10 mm layers with a brim, and tree supports are turned on for the ROB pawn only.

Digital checks: every flat and pawn is a watertight solid. A full set of each team (21 flats and a pawn) sits in the player tray with no overlap, even with the flats pushed into the corners of the wells. Both plates read back with all 22 objects. All four parts also slice in PrusaSlicer with generic PLA settings, at about 44 g for the shamrock set and 47 g for the ROB set. The plates have not been opened in ElegooSlicer, so check there that the pawn settings and the ROB supports came through.

**Next small physical trial:** print one flat of each team. Check that you can tell them apart by touch and that the imprint on the bed side is clean.

How to rebuild: download the two GLBs from Meshy, then run `source/meshy_import.py ROB.glb SHAMROCK.glb`, then `source/pieces.py`, then `source/piece_plates.py`, then `source/render.py`. The import turns each model Z-up, scales it to the 25.4 mm pawn height, reduces it to 200k faces, repairs it to one watertight solid and thickens the neck.

### Bento-style band

Austen chose an elastic band around the box, like a bento box, instead of a printed closure. The snaps, sliding bars and clasps are gone. The lid simply slides on.

![Band on and off](previews/09-band.png)

- **Band to use:** elastic, 25 mm (1 inch) wide, as a closed loop. The path around the box, front to back, is 308 mm. A loop of about 250 mm unstretched (125 mm lying flat) stretches by about a quarter. Loops from 220 to 270 mm should also work: shorter is tighter.
- **To make one:** cut 270 mm of 25 mm elastic, overlap the ends by 20 mm and sew them.
- **Guides:** two strips on the front and two on the back, 1.6 mm high and 28 mm apart, stop the band sliding sideways off the box. They line up across the lid and base.
- **Size:** 111 × 104 × 53 mm without the band. The inside, trays and board are unchanged.
- **Compatibility:** a band also works on an earlier jigsaw v1 or snap-fit box. Those have no guides, so the band can wander.
- **Not tested:** the grip depends on the elastic. Put the band on the packed box, hold it by the lid and shake it gently before trusting it in a bag.

Things to check on the first print (digital checks only so far):

- **ROB's arms and hands stick out forward**, so ROB needs supports when it prints upright. The shamrock leaves are a thin upright fan (about 2.2 mm thick) and print without supports.
- **Necks are thickened.** As imported, the ROB neck was only 2.0 × 2.9 mm and the shamrock's leaf joint was 2.1 mm. `meshy_import.py` now merges a solid round core into each one (`NECK_CORES`). The ROB neck and the shamrock stem are now 4.8 mm across, and the ROB lower stem is 5.6 mm. The thinnest part of the ROB pawn is now 4.45 mm. On the shamrock, the only thinner part is the leaf blades themselves (about 2.2 mm).
- Both Meshy pawns stand in the round seat in the piece holder (see below). They are slimmer than the Cat/Witch pawns because the 25.4 mm height sets the scale.

---

## Piece holder (player tray)

One per player: 21 flats in seven stacks of 3, plus the pawn. Print `PRINT/02-cassettes-x2.3mf` (two identical holders, open side up, no supports).

![Piece holder](previews/03-player-tray.png)

**Changed from jigsaw v1:** the pawn well now has a round seat, 13.2 mm across and 3 mm deep, with a sloped edge to guide the pawn in. The Shamrock and ROB pawns are much slimmer than the Cat and Witch pawns, so in the plain 27 × 21 mm well they could fall over. In the closed box the board sits 0.6 mm above the pawn, so the pawn can't lift out of the 3 mm seat.

![Pawn seat](previews/10-pawn-seat.png)

This holder is for the slim pawns only. The Cat and Witch pawns (19.4 mm) and the flat capstones need the jigsaw v1 tray. The outside size is the same, so it still fits this box and the plain jigsaw v1 box.

`source/check_holder.py` tests it against the real meshes: all 21 flats of each team (including the knurled ROB flats), each pawn turned to 24 angles, and two holders inside the closed box. No overlaps. Results are in `reports/piece-holder.json`. Digital checks only: not sliced, not printed.

**First print:** one holder. Check that the pawn drops in and lifts out easily, and that you can pinch the flats out. If the seat is tight or loose, change `SEAT_D` in `source/build.py`.

---

## Starting design: four-piece board, two player trays, one box

A much simpler Tak set. There are no hinges, hooks or sliding covers.

- **Board:** four identical quarters that press together like a jigsaw. Print the same part four times.
- **Player trays:** one per player. Each holds 21 flats in stacks of 3 and one capstone. During play, each player keeps their own tray beside the board, so nobody sorts through loose pieces.
- **Box:** a base and a slip-over lid, held shut by an elastic band. The trays go in first, then the four quarters stack on top of them.

![Ready to play](previews/01-ready-to-play.png)

## Sizes (mm)

| Part | Size | Notes |
|---|---|---|
| Assembled board | 190 × 190 × 5 (5.2 at the grid ridges) | 5 × 5 field, 36 mm cells, 180 mm field (same as V16 to V26) |
| One quarter | 105.5 × 95 × 5 | includes the 10.5 mm knob |
| Player tray | 105.9 × 47.5 × 27.6 | 8 wells: 7 square (21 mm), 1 long (27 × 21 mm, with the round pawn seat) |
| Closed box | 111.3 × 100.8 × 53 | without the band guides; 111.3 × 104 × 53 with them |

Pieces used for the original jigsaw v1 fit checks: the original **20 × 20 × 8 mm flats**, the **Cat and Witch pawn capstones** (round, 19.4 mm across, 25.4 mm tall, from `pieces/*-capstone.stl`) and the flat capstone envelope of **26 × 20 × 8 mm** (weighted v2). The tray is deep enough for the pawn to stand upright, with 0.6 mm to spare.

## How the parts work

**Board quarters.** Each quarter has a knob on one inside edge and a socket on the other. Turning one quarter 90° gives the next quarter, so all four are the same print. Press each knob straight down into its neighbour's socket. The socket is 0.15 mm larger than the knob on every side. The knob is 8 mm wide at its neck and 12 mm wide at its head, so the quarters can't pull apart sideways. The seams run through the middle row and middle column, and a small ring marks the centre point. The grid is a **CANVAS two-colour inlay**: white lines (slot 2) sunk 0.6 mm into the black quarter (slot 1) and standing **0.2 mm proud**. That's just enough to feel, without stopping stones from sliding. Testing showed that taller raised lines made play less enjoyable.

![The four quarters](previews/02-board-quarters.png)

**Player trays.** Each tray has 8 wells. One long well has the round pawn seat. The other 7 wells take 3 flats each, which is exactly 21 flats. A 12 mm finger channel runs across each column of wells. It cuts through both long walls and the middle divider and goes down to 2 mm above the floor. That lets you pinch a flat from either side, and the flats (20 mm) can't fall out through it. You can also tip the tray over to pour the pieces out.

**Box.** The trays stand 8 mm above the base rim, so they're easy to grab. The four quarters stack on top of the trays and act as the trays' lid. The box lid slides over a stepped lip on the base with 0.2 mm clearance on each side, and an elastic band holds it shut. Small ribs inside the lid keep the board stack centred.

![How it packs](previews/04-packing-order.png)

## Print

There are three board and box plates for the Elegoo Centauri Carbon 2 (256 mm bed). 

1. `PRINT/01-board-quarters-x4-CANVAS.3mf`: four quarters for the **CANVAS multi-filament system**. Each quarter is one object with two parts: the body on **slot 1 (black)** and the grid on **slot 2 (white)**. The project carries the V26 board print settings: Centauri Carbon 2, 0.4 mm nozzle, **0.10 mm layers**, prime tower in the back-right corner. Colour changes happen only in the top 0.8 mm (eight layers). To print the two-quarter trial, delete two quarters before slicing.
2. `PRINT/02-cassettes-x2.3mf`: two trays, open side up.
3. `PRINT/03-box-base-and-lid.3mf`: base open side up, lid upside down, no supports.

Plates 02 and 03 are single-colour geometry: open them, pick your PLA profile and slice. None of the plates has been opened in ElegooSlicer yet.

## Checks run (digital only)

`python jeanie-and-chris/source/build.py`, then `plates.py`, then `render.py`. Python 3.13 with manifold3d, shapely and trimesh. Previews are rendered from the exported STLs with three.js in headless Chromium.

- The lid and base overlap by 0 mm³ when shut and all the way through lifting off.
- The box plate slices in PrusaSlicer with generic PLA settings and no supports, at about 82 g. It has not been opened in ElegooSlicer.
- All five meshes are watertight single solids. Each 3MF loads back with every named object present.
- In the CANVAS board plate, all 8 parts read back with matching meshes and the right filament slot (body 1, grid 2). The prime tower is clear of the quarters.
- The four rotated quarters overlap by 0 mm² and tile the 190 mm square. The only open area is the 17.5 mm² of socket clearance.
- The trays fit inside the box with 0.3 mm on each side and a 0.4 mm gap between them. The quarter stack fits with 0.5 mm on each side. The stack height is 48.4 mm against 49 mm of inside height.
- Each tray holds 21 flats plus the pawn standing upright (0.6 mm headroom). Each player needs 21 flats and 1 pawn.

Nothing here has been printed yet. Knob fit, lid friction and tray handling all still need a physical check.

## Next small physical trial

Print **two quarters only** (about 45 cm³ each). Press them together and check that the knob seats with a light push and doesn't wobble. If it's too tight or too loose, change `FIT` in `source/build.py` (0.15 mm now) and rebuild. Then print one tray and test pinching flats out through the finger channels.
