LTspice simulation of the A25 ADR1001 board (2026-12-07). Run with Windows LTspice 26 in the CrossOver bottle "Tina": ./run.sh deck.cir
The Mac LTspice 17.2.4 cannot run the ADR1001 model.

ADR1001 model port order (from ADI example netlist + probe tests, NOT the datasheet pin numbers):
 ISET TSET REF6P6_F REF6P6_S VDIN INV2 INV1 BUF_S VDOUT BUF_INP BUF_F BUF_GND REF_GND HTR_GND HTR_ILIM HTR_IN VIN PWRGD TCHIP(sim, V = deg C)

Model limitations found:
 - grounds must be SPICE node 0, HTR_GND must equal REF_GND (EZ thread 597589: ADI confirms model bug with negative heater supply)
   -> decks use node 0 = ZGND, RG = meter REFGND; heater current moved to the -15 V rail by F1/F3.
 - buffer latches dead after any current-limit overload (>~15 mA, even in ADI's standard circuit) - treated as model artefact.
   Start-up with VIN tied to the meter rails always passes through such an overload, so a25_common.inc feeds the chip VIN/HTR_IN
   from ZGND-referenced sources (VVC, VHC) and copies the currents into the real network (F2, F3).
 - ADA4522 chopper model has no DC op point -> ealoop.cir uses a linear macro (GBW 3 MHz) for AC loop gain; transients use ADI's model.

Decks: dc.cir (warm-up, DC point), stab.cir (ZGND steps), ea.cir (-12Va load step, real ADA4522), ealoop.cir (U2/Q501 loop gain),
 seq2.cir + a25v2.inc (power-up sequencing with VIN gate idea; model latches, see above).
Q501 stage from schematic 5B: PNP follower, collector R512 390R to -18 V + C506 0.1u, CR503 9.09 V, CR502.

Rev 0.5 (R13 47R -> 1.0k off the island, C4 100n -> 2.2u, C14 4.7u): a25_rev05.inc (= a25_common.inc with R13 {r13} and the chip
VIN current drawn by B2 only once V(VIN) >= 9 V; with a 1k feed the ideal F2 sink would drag VIN negative at power-up).
seq5.cir via runcases.py, 2026-12-07:
 both rails together / -15 V first / slow 50 ms ramps: ZGND -7.002 V, VIN 15.57 V above ZGND, I(R13) 6.43 mA, I(R8) 9.92 mA,
   ZGND never above REFGND, I(R13) peak 10-16 mA (rev 0.4: 37.5 mA), I(C4) peak after 1 ms 1.6 mA.
 +15 V 50 ms before -15 V: D2 holds ZGND at REFGND + 0.31 V (rev 0.4: 0.32 V), I(C4) peak 8.8 mA; the model buffer then stays
   latched (ZGND -9.46 V), exactly as rev 0.4 (-9.41 V) = the known model artefact above, not a rev 0.5 change.
 The ~0.66 A I(C4) at t < 20 us is the 'startup' ramp of the ideal sources (rev 0.4 shows 53 mA there), not a board current.

U2 = ADA4523-1 check (2026-12-10; the fitted part, from own stock):
 LTspice model ADA4523-1.sub pin order: SD IN- IN+ V- OUT V+ SDCOM. In a25_common.inc use
   .lib ADA4523-1.sub
   XU2 U2_SD TAP EA_P N18 EA_OUT RG U2_SDCOM ADA4523-1      (SD and SDCOM open, as on the board: amplifier on)
 ealoop.cir with gbw=5Meg fp2=8Meg (datasheet Fig. 27, +-15 V: ~65 deg at the ~5 MHz crossover):
   fc 3.3-4.2 MHz, PM >= 62.6 deg over cld 1p..10u (ADA4522 macro, gbw=3Meg: fc 2.3-2.8 MHz, PM >= 72.4 deg).
   fp2 5 MHz (pessimistic) gives PM >= 50 deg, fp2 15 MHz >= 74 deg.
 ea.cir 1 mA step on -12Va, ADI models, cld 1u / 100n / 10n: peak 2.68 / 4.99 / 5.76 mV (ADA4522: 2.76 / 5.12 / 5.94 mV),
   below 40 uV after 100 us in both. eacases.py reports 'settle 5000 us' for the ADA4523 1u case: its peak finder catches
   the slow 345 Hz, ~80 uVpp model ripple that is identical with both op amps, not ringing.

Schematic (2026-12-13): a25_rev05.asc = the rev 0.5 circuit of a25_rev05.inc with the seq5.cir parameters, drawn for LTspice
(regenerate with: python3 make_asc.py). Uses LTspice's own ADR1001 and ADA4522-1 symbols. U1/U2 carry net labels; the other
parts stand in functional blocks with same-net pins wired on rails, ground symbol = ZGND (node 0, not the meter ground).
Same model workarounds as the decks (node 0 = ZGND, RG = REFGND, VVC/VHC/B2/F3). The netlist LTspice extracts from it is
element for element the one in a25_rev05.inc.
Opens in the Mac LTspice 17 for viewing; runs only in Windows LTspice. Its run matches seq5_A to 6-7 digits.

RISET R1 = 100 ohm (2026-12-13), as fitted on the board (TNPU0805, nearest 5 ppm/K value); all results above were run
with the datasheet's 102 ohm. seq5_A re-run with 100 ohm (102 ohm in brackets): ZGND -7.00232 V (-7.00193 V, i.e. the
zener node 0.39 mV = 56 ppm higher), VIN 15.488 V (15.569 V: the chip draws ~80 uA more zener current through R13),
I(R13) 6.514 mA (6.433 mA), I(R8) 9.923 mA (unchanged), -12Va -12.2893 V (-12.2886 V). The schematic gives the same.

Rev 0.6 (2026-12-26): a25_rev06.inc + seq6.cir = ADI models with the values on the board: R5 1.00k (the decks above still had
 1.10k, so their ZGND of -7.00 V is ~33 mV too negative), R8 909, R13 1.1k, U2 ADA4523-1, D3 8.2 V, C401 100n on -12Va. The chip supply
 (VVC, VHC) now ramps with trv, starting at tdv.
 Running values: ZGND -6.969 V, I(R8) 8.84 mA, -12Va -12.23 V.
 START-UP: whether the ADI model starts or stays latched depends on small details. With these values 5 ms and 50 ms ramps both
 start. With R13 1.3k instead, 5 ms ramps latched and 50 ms ramps started; with the chip supply present from t = 0 (as in the
 older decks) 50 ms ramps latched and 5 ms ramps started. Rev 0.5 values with the parts really on the board also latched in one deck.
 The model also sticks in ADI's own 5 V circuit with 38 uF at the output, which the datasheet
 says was tested. So the model cannot tell whether the real part starts: test it on the bench. If it does latch, D3 holds
 ZGND at -8.15 V and -12Va at -14.3 V (without D3: -8.7 V or worse and -15.3 V or worse).
fault6.cir = supply faults with a behavioural ADR1001 (datasheet limits, no latch; node 0 = REFGND):
   normal                    ZGND -6.98 V   -12Va -12.25 V
   +15 V 20 ms late          ZGND -8.24 V   -12Va -14.47 V, then normal
   -15/-18 V 20 ms late      ZGND +0.26 V above REFGND (D2), then normal
   +15 V open (r13=1G)       ZGND -8.24 V   -12Va -14.47 V
   the same without D3       ZGND -14.35 V  -12Va -16.98 V
 e.g. python3 runcases.py fault6.cir "late:dpc=20m" "open:r13=1G" "noD3:r13=1G d3=1e-9"

Rev 0.7 (2026-12-27): VIN from a 78L05 through R13 47 ohm, D4 at the regulator output.
fault7.cir = fault6.cir with the regulator and the U1 supply current of datasheet Figure 24 (with its peak, ipk = 9.3 mA):
   normal / slow ramps       ZGND -6.98 V   -12Va -12.25 V, VIN 11.66 V above ZGND
   +15 V 20 ms late          ZGND -8.15 V   -12Va -14.3 V, then normal
   -15 V missing             ZGND +0.27 V, U1 off, -12Va 0 V
   VIN feed open             ZGND -8.24 V   -12Va -14.47 V
start7.cir = START-UP CURRENT. U1 draws a peak just before it regulates (Fig. 24: 7.8 mA at 27 C, 9.2 mA at -40 C with RISET 120 ohm,
 about 0.8 mA more with 100 ohm). The peak has to come through R13 and leave through R8, or VIN hangs near 8 V with the heater off.
 Largest peak that still starts (sweep in 0.2-0.4 mA steps of pk, 5 ms ramps), nominal rails / -15 V at -14.25 V:
   rev 0.7                   11.2 / 10.4 mA
   rev 0.6                    8.6 / < 8.0 mA
   rev 0.5, R8 806 (BOM)      9.6 / 8.8 mA      with R13 470 ohm: 11.2 / 10.8 mA
   rev 0.5, R8 909            8.4 / 7.5 mA
 All 14 start-up and dropout cases in the file start with rev 0.7; 7 of them stall with rev 0.6 (all with a low -15 V rail).
 This is a behavioural model with assumed buffer head-room. It shows the trend; the bench test decides. seq6.cir and fault6.cir have
 no current peak in the chip model and cannot show this.
