# HP 3456A A25 reference board with an ADR1001

A replacement for the **A25 reference board (03456-66525)** of the HP 3456A DMM. The original board carries an LM399
heated zener (U500) and the error amplifier U501. This board replaces it as a whole: it plugs into the same
P24/P25 connectors on A20 and uses an **Analog Devices ADR1001** ovenized buried-zener reference instead of the LM399.

![Top view of the board, rev 0.7](doc/3456-ADR1001_rev0.7_top.png)

> [!WARNING]
> **Work in progress: not built or tested yet.** The current files are rev 0.7. Boards of rev 0.5 can be used with
> small changes, see [Rev 0.5 boards](#rev-05-boards).
> The **positions of the connectors and of the mounting holes** were measured on a scan of an original A25
> (about ±0.1 mm), but the board has not been fitted to a real A20 yet.
> Check them against your A25/A20 before you order boards (see [Still to be confirmed](#still-to-be-confirmed)).

## How it works

The 3456A expects a *negative* zener node of 6.8-7.1 V (LM399) referred to the reference ground. The ADR1001 gives
6.6 V, so the chip is used "upside down":

- **BUF_F (pin 12) is the meter reference ground** (REFGND). The chip ground (REF_GND/BUF_GND, called ZGND here)
  floats at about **-6.96 V**.
- R8 (909 Ω) pulls ZGND toward -15 V. The internal buffer servos ZGND to -(1 + R5/R6) x 6.6 V while **sinking**
  about 1 to 1.7 mA (the datasheet specifies sinking from 0 to 8 mA). With R12 this leaves little current in the
  reference-ground pin, as on the original A25.
- **The buffer senses REFGND at the connector:** R5 has its own track to J3 pin 3, so the drop along the board does not count.
  Both tracks are one net, so DRC cannot check this; `tools/check_kelvin.py` does.
- **Gain 1 + R5/R6 = 1.050** (R5 = 1.00 k, R6 = 20.0 k) puts |ZGND| at 6.82-7.04 V over the ADR1001 tolerance.
  That is inside the 6.768-7.157 V window that the A20 coarse jumpers (J26-J28) can calibrate to -12.000 V.
  Only 0.048 of an R5/R6 ratio change reaches the output.
- **U2 (ADA4523-1; an ADA4522-1 also fits)** takes over U501's job: it compares ZGND (through R10, 1 k) with the fine-line tap on A20
  (P25A-1) and drives Q501 on A20, which makes -12 VA. It runs between PGND and -18 V.
- **Supplies:** a small 5 V regulator (U3, 78L05) feeds VIN through R13 (47 Ω) with C13/C4. That puts VIN about 11.6 V above
  ZGND, keeps heat out of the chip and still passes the 8-9 mA peak that the chip draws just before it starts. U3 returns to
  PGND, never to REFGND, and D4 keeps its output from being pulled below ground when -15 V comes up first.
  The heater runs from +15 V to -15 V with a 10 Ω current limit (R2). R14 (10 Ω) in its +15 V feed shows the heater current on
  its two ends, 10 mV per mA.
  TSET is left open, so the oven runs at 70 °C. RISET (R1) is 100 Ω, the nearest 5 ppm/K value in stock at Mouser.
  The datasheet trim condition is 102 Ω; 100 Ω raises the output by about 0.5 mV, which calibration removes.
- D2 (BAT54WS) keeps ZGND from rising more than about 0.3 V above REFGND at power-up (for example when +15 V
  comes up before -15 V). D3 (8.2 V zener) keeps it from falling more than about 8.3 V below REFGND when +15 V is late or
  missing. Without D3, -12 VA on A20 would go to about -17 V.

### Connector pin-out (Molex KK 254 female, bottom entry, on the top side)

| Board | A25 | Pin | Signal |
|---|---|---|---|
| J1 | P24 | 1 | -15 V |
| | | 2 | R12 8.66 k to REFGND (was R500) |
| | | 3 | Power ground (PGND) |
| | | 4 | -18 V (U2 supply) |
| | | 5 | +15 V |
| J2 | P25A | 1 | Fine-line tap (U2 inverting input) |
| | | 2 | ZGND (no pin on A20; guard of the TAP pin) |
| J3 | P25B | pin 1 = P25B-4 | -12 VA (not used) |
| | | pin 2 = P25B-3 | Drive to the Q501 base |
| | | pin 3 = P25B-2 | Reference ground (REFGND) |

### Test pads

| Pad | Signal |
|---|---|
| Zgnd | Zener node, at R8 |
| RefGnd | Reference ground |
| TP5 (no name on the board, next to RefGnd) | U2 output, drive to Q501 |

Heater current: measure across the two ends of R14, 10 mV per mA. Both ends are at about +15 V: use a floating meter.

## Board and cover

- 4 layers, 37.3 x 59.4 mm.
- U1 and its critical parts (R1, R5/R6, C1-C4, C13, C14, D2, plus C5/C6 on the bottom) sit on a **slotted thermal
  island** joined to the board by one bridge. The ZGND planes on In1/In2 are on the island only and join ZGND at a
  single via at U1 pins 14/15. Kelvin connections are used at the BUF_F and REF_GND pins.
- R8, D3 and the regulator are on the lower board, away from the island: at the end of the bridge, as in rev 0.5, R8 and R13
  warmed it.
- An **SLS-printed PA12 cover** keeps air currents off the island. The top cap is 6 mm tall with a rounded top,
  and its wall and ribs drop into the slot. The bottom plate is 3.1 mm thick with a flat underside. It keeps a
  0.5 mm air gap under the island and has a 2.3 mm pocket for C5/C6. Two M2x10 countersunk screws go in from below
  into hex nuts in the cap.
  The source is [mech/adr1001_cover.scad](mech/adr1001_cover.scad) (OpenSCAD); the STLs are in `mech/`.

## Critical parts

The full list with reasons is in the BOM ([doc/3456-ADR1001_BOM_rev0.7.xlsx](doc/3456-ADR1001_BOM_rev0.7.xlsx),
sheets *BOM* and *Design review*). The *Mouser order* sheet lists the parts to buy, with quantities and prices, for upload to
the Mouser BOM tool. The *Kit parts* sheet lists the plain 1 % resistors and X7R capacitors that can come from generic kits,
with what each one must meet and a fallback part. Stock was checked on 2026-12-28: every line can be bought in single units.
**Mouser no longer lists the ADR1001AEZ**, nor the other Analog Devices parts searched for, so U1 has to come from another
distributor or from ADI, which still recommends the part for new designs. The *DigiKey order* sheet
lists everything to buy from DigiKey, U1 included, with the prices of 2026-12-28. U2 is an ADA4523-1 from own stock.

| Ref | Value | Requirement | Planned part |
|---|---|---|---|
| U1 | ADR1001AEZ | genuine part, solder once, no rework | Analog Devices ADR1001AEZ |
| R5, R6 | 1.00 k, 20.0 k | gain pair of one type, ±2 ppm/K, 0.05 % or better; pads take 0805 or 1206 | VPG foil Y40221K00000T9R (0805), Y402320K0000T9R (1206); or both Vishay TNPU08051K00AWEN00, TNPU080520K0AWEN00 |
| R1 | 100 Ω | thin film, ≤5 ppm/K, 0.1 % | Vishay TNPU0805100RBZEN00 |
| U2 | ADA4523-1 | zero-drift amplifier, at least 30 V supply | Analog Devices ADA4523-1 (or ADA4522-1ARZ) |

## Still to be confirmed

- **Connector positions.** Measured on a ~600 dpi scan of the bottom of an original A25 with a ruler, fitted on
  the nine connector entry holes. The P25 entry holes are 22.34 mm (about 0.88") from the P24 row, not the 0.9"
  (22.86 mm) read from the A20 locator, and J2/J3 have been moved to match. Pin 1 of each connector and the 0.1"
  pitch line up with the original within ±0.05 mm. Before ordering, a caliper check of the spacing between the
  J24 and J25 pin rows on A20 is worthwhile (expect about 22.3 mm).
  The KK footprint itself is settled. The entry holes are 3.81 mm from the solder tails, as in the vendor footprint
  and in the [3458A A9 reference board by EleDes](https://github.com/EleDes/3458A_A9_REF_PCB_KICAD). That board
  uses the same Molex 22-17-2052, and was built and fitted in a 3458A. The connectors on the original A25 are a
  different part, with the tails about 4.3 mm from the entry holes.
- **Mounting holes.** The two M3 eyelets (H1, H2, 25.6 x 33.2 mm apart) are placed from the same scan.
- **Room at the coarse jumpers.** By HP's drawing the enlarged corner ends about 1.8 mm from J26-J28 and lies over the end of
  JMPR503 on A20. Try a 1:1 paper template, or a bare board, before ordering. The jumpers must stay reachable.
- **Mechanical fit.** The board grows 16 mm beyond the original outline (37.3 x 43.7 mm) at the top edge and 0.5 mm at
  the bottom edge. Its width now matches the original (37.26 mm): from the scan, the P25-side edge is about 0.2 mm
  inside the original edge and the P24-side edge about 0.1 mm outside it. The cover flange is 0.2 mm inside the
  P25-side edge. There is 6.3 mm of room under the board (measured). The bottom plate reaches 3.1 mm down over its
  whole footprint (about 26 x 23 mm under the island), not only under C5/C6, so check that nothing on A20 below it is
  taller than about 3 mm. Check the room for the 6 mm cap above the board.
- **Thermal margin.** A 2D thermal model of the island (about +/-5 °C) puts loss of oven regulation at about 53 °C air
  temperature at the board with the cover on (rev 0.6: about 50 °C, rev 0.5: about 41 °C). Measure the air temperature at the A25 position in a warm,
  closed meter before assembly, and the heater current across R14 afterwards. If the current falls toward zero, the oven has
  lost regulation: fit R4 (160 k for about 80 °C, 63 k for 90 °C).
- **Power-up behaviour.** This has only been simulated. The chip draws a current peak just before it starts, about 8.6 mA at room
  temperature by the datasheet curves. Rev 0.7 should pass about 10-11 mA, rev 0.6 about 8.6 mA, which leaves no margin. The ADI model cannot settle
  whether the real buffer can also latch (see [sim/README.txt](sim/README.txt)). Before the board goes into the meter, power it up
  cold on the bench in every supply order, with slow ramps, short dropouts and -15 V at -14.25 V. Check that heater current flows
  (across R14) and that VIN is about 11.6 V above ZGND. A stalled chip reads about 8 V there and has no heater current; ZGND
  alone can look almost right. Below about -13.8 V a small, reversible drop of ZGND is normal.
- **Calibration.** After fitting the board, the A20 coarse jumpers have to be re-selected and the meter recalibrated.

## Rev 0.5 boards

Rev 0.5 boards work with these changes at assembly:

- Solder an 8.2 V zener (SOD-323) on top of D2, band on the same side.
- Keep R8 = 806 Ω and R13 = 1.0 k. (An earlier version of this page said R8 = 909 Ω. That runs cooler, but it leaves too little
  current for the start-up peak of the chip.) Check on the bench that heater
  current flows (across R2) and that VIN is about 15 V above ZGND; a stalled chip reads about 8 V. If it stalls, fit R13 = 470 Ω.
  That puts about 25 mW more into U1 and costs about 4 °C of oven margin, so check the heater current again in the warm meter
  and fit R4 = 160 k if it comes near zero.
- Fill the vias in U1 pads 6, 11, 16 and 18 with solder and wick the pads flat before placing U1.
- To read the heater current with the cover on, solder two thin wires to R2, each through 1 k (both are at about -15 V).

## Repository layout

| Path | Contents |
|---|---|
| `3456-ADR1001.kicad_*` | KiCad 9 project, schematic and board (routed by hand) |
| `3456-ADR1001.kicad_sym`, `3456-ADR1001.pretty/` | Project symbol (ADR1001) and footprints (LCC-20, KK 254 bottom entry, cover) |
| `3dmodels/` | Cover models (STL and coloured VRML for KiCad). The vendor STEP models are not included, see below |
| `doc/` | Schematic PDF, per-layer PCB PDFs, assembly drawing, BOM with design review, renders |
| `mech/` | OpenSCAD source and STL files of the cover |
| `sim/` | LTspice decks (ADI models) and notes |
| `tools/` | Python scripts used to generate and check the design |

### Scripts

The schematic was generated by `tools/gen_sch.py` and has been edited since; do not run it again.
The footprints come from `tools/gen_fp.py` and the cover from
`tools/gen_cover.py` (shared geometry in `tools/island.py`). `tools/make_bom.py` writes the BOM. `tools/cover_clash.py`
(with `tools/crtdump.py`) checks the cover against the courtyards.

`tools/gen_pcb.py` and `tools/route.py` made the first placement and a rough first routing. **Do not run them on
the current board:** they would overwrite the hand routing. The `fix_*.py` scripts and `rev06_*.py`, `rev07_*.py` are one-shot edits that have
already been applied; they are kept for reference.

### 3D models

The STEP models of the connectors (Molex 22-17-2022, 22-17-3032, 22-17-2052) and of the ADR1001AEZ came from a
component library service whose licence does not allow redistribution. To see them in the KiCad 3D viewer,
download them yourself and save them as `3dmodels/22-17-2022.stp`, `3dmodels/22-17-3032.stp`,
`3dmodels/22-17-2052.stp` and `3dmodels/ADR1001AEZ.stp`.

## References

- [ADR1001 datasheet (Analog Devices)](https://www.analog.com/en/products/adr1001.html)
- EEVblog: [ADR1001 - Ovenized Voltage Reference System](https://www.eevblog.com/forum/metrology/adr1001-ovenized-voltage-reference-system/)
- EEVblog: [Getting 7 1/2 digits from HP 3456A; replace LM399 reference with ADR1399?](https://www.eevblog.com/forum/metrology/getting-7-12-digits-from-hp-3456a-replace-lm399-reference-with-adr1399/)
- HP 3456A Operating and Service Manual (A20 and A25 schematics and component locators)
- EleDes: [3458A A9 reference board in KiCad](https://github.com/EleDes/3458A_A9_REF_PCB_KICAD) (same Molex KK 254 bottom-entry receptacles)

## Licence

Copyright 2026 pignoniG.

The hardware design files, scripts and documentation in this repository are licensed under the
**CERN Open Hardware Licence Version 2 - Permissive** (CERN-OHL-P-2.0); see [LICENSE](LICENSE).

`SPDX-License-Identifier: CERN-OHL-P-2.0`

Source location: <https://github.com/pignoniG/HP3456a-ADR1001-A25>

Third-party material is not covered by this licence. The vendor STEP models are not included (see
[3D models](#3d-models)), and the datasheets and the HP manual belong to their owners.

## Disclaimer

This is an unfinished hobby design, shared as it is with no warranty. The 3456A is mains powered: work on it only
if you know how to do so safely. Replacing the reference changes the meter's calibration.
