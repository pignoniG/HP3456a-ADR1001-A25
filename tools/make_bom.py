#!/usr/bin/env python3
"""Write doc/3456-ADR1001_BOM_rev0.7.xlsx: BOM with criticality colouring, Mouser ordering data, design review and sources.
Content is maintained here (not generated from the schematic) because it carries review notes."""
import csv
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJ, 'doc', '3456-ADR1001_BOM_rev0.7.xlsx')
EEV = 'https://www.eevblog.com/forum/metrology/adr1001-ovenized-voltage-reference-system/'

def m(msg):
    return '%smsg%s/#msg%s' % (EEV, msg, msg)

F = 'Arial'
FILL = {'CRITICAL': PatternFill('solid', fgColor='F4C7C3'), 'IMPORTANT': PatternFill('solid', fgColor='FCE8B2'),
        'STANDARD': None, 'PROPOSED': PatternFill('solid', fgColor='D9EAD3')}
SEV = {'HIGH': PatternFill('solid', fgColor='F4C7C3'), 'MEDIUM': PatternFill('solid', fgColor='FCE8B2'),
       'LOW': PatternFill('solid', fgColor='FFF2CC'), 'OK': PatternFill('solid', fgColor='D9EAD3'),
       'INFO': PatternFill('solid', fgColor='E8EEF7')}
HEAD = PatternFill('solid', fgColor='1F3864')
thin = Side(style='thin', color='BFBFBF')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)

# ref, qty, value, function, package, fitted, location, criticality, why it matters, required spec, suggested part, review
BOM = [
    ('U1', 1, 'ADR1001AEZ', 'Ovenized buried-zener reference, mounted "upside down": BUF_F = meter REFGND, chip ground floats at ZGND = -6.96 V',
     'LCC-20 (E-20-1)', 'Yes', 'Island, top', 'CRITICAL',
     'Is the meter reference. Heated TC 0.2 ppm/K typ, 6.6 V noise ~0.6 uVpp, aging -3 ppm/200 h and -5 ppm/1000 h typ; solder shift (SHR) up to 80 ppm.',
     'Genuine ADI part from an authorised distributor. Output window 6.491-6.702 V at RISET 102 ohm, 70 C.',
     'Analog Devices ADR1001AEZ',
     'Solder ONCE (hot plate or hot air), no rework, wash. Burn in >= 1000 h before the final calibration. Units differ in popcorn noise (Andreas): buy two if possible.',
     '#1, #10, #14, #15'),
    ('U2', 1, 'ADA4523-1', 'Error amplifier (replaces U501 OP07): compares ZGND with the A20 fine-line tap, drives Q501 on A20',
     'SOIC-8', 'Yes', 'Main board, top', 'CRITICAL',
     'Its offset adds directly to ZGND vs. tap. ADA4523-1: 4 uV max, drift 0.01 uV/K max (0.0014 ppm/K); IB 125 pA typ, 300 pA max '
     'at 25 C through the ~25 kohm tap = 0.5-1.1 ppm static offset of -12Va, removed by calibration. Pin 1 (SD) and pin 8 (SDCOM) '
     'stay open: the datasheet says both floating = on. Pin 1 is unconnected on the board, so any standard single op amp in SOIC-8 '
     'fits (ADA4522-1: pins 1/8 NC; OP07 types: trim pins float).',
     'Zero-drift, IB <= 0.6 nA, supply >= 30 V (runs on PGND / -18 V = 18 V). Do not substitute without re-running the loop '
     'simulation (sim/ealoop.cir, sim/ea.cir).',
     'Analog Devices ADA4523-1 (fitted) or ADA4522-1ARZ',
     'Fitted: ADA4523-1 from own stock (2026-12-10). Loop re-simulated: phase margin >= 63 deg (ADA4522-1: >= 72 deg); '
     '1 mA load step on -12Va with the ADI model: 2.7 mV peak, below 40 uV within 100 us, same as the ADA4522-1.', '#8'),
    ('R5', 1, '1.00k', 'Gain resistor Ra, BUF_F (pad, Kelvin) to BUF_S; gain = 1 + R5/R6 = 1.050', '0805 or 1206', 'Yes', 'Island, top', 'CRITICAL',
     'Output moves by 0.048 x the R5/R6 ratio change: two +-2 ppm/K parts mismatch by at most 4 ppm/K = 0.19 ppm/K at the output (same-batch tracking is usually much better); 20 ppm ratio drift = 1 ppm.',
     'TCR <= +-2 ppm/K (or tracking <= 2 ppm/K with R6), tolerance <= 0.1 %, long-term drift <= 25 ppm/year. Same type and maker as R6.',
     'VPG foil Y40221K00000T9R (FRSM0805, 0.01 %, +-0.2 ppm/K typ, +-2 worst case). Fallback, only as a pair with R6: Vishay TNPU08051K00AWEN00 (thin film, 0.05 %, +-2 ppm/K).',
     'rev 0.5 (2026-12-09): 1.10k -> 1.00k so both gain resistors come from the TNPU +-2 ppm/K range. ZGND 6.82-7.04 V, still inside the A20 window (#10).', '#11'),
    ('R6', 1, '20.0k', 'Gain resistor Rb, BUF_S to REF_GND pins 14/15 (Kelvin)', '0805 or 1206', 'Yes', 'Island, top', 'CRITICAL',
     'Ratio pair with R5 (see R5).', 'As R5.', 'VPG foil Y402320K0000T9R (FRSM1206, 0.01 %). Fallback, only as a pair with R5: Vishay TNPU080520K0AWEN00 (0805).', 'rev 0.7 (2026-12-28): R5 and R6 have 1206 pads, longer on the inside so an 0805 fits too; foil pair chosen. R6 has a via in its lower pad: fill it with solder and level it before fitting the part (R5\'s via is outside the pad since 2026-12-29).', '#11'),
    ('R1', 1, '100', 'RISET: sets the zener current (~4 mA at 70 C)', '0805', 'Yes', 'Island, top', 'IMPORTANT',
     'Output sensitivity ~1/267 (datasheet) to ~1/390 (forum: -250..-340 uV/ohm at 10 V) of the R1 change: 10 ppm/K gives <= 0.04 ppm/K. '
     'The datasheet trim condition is 102 ohm; 100 ohm raises the output by ~0.3-0.5 mV (see #10).',
     '100 ohm (or 102 ohm), TCR <= 5 ppm/K, 0.1 %, low noise.',
     'Vishay TNPU0805100RBZEN00 (0.1 %, +-5 ppm/K). 102 ohm options, not stocked at Mouser: Vishay TNPU0805102RAZEN00, Susumu RG2012V-1020-B-T1, or Vishay Foil Resistors VFCP0805 (as on the ADI evaluation board).',
     '2026-12-09: 102 -> 100 ohm, the nearest 5 ppm/K value stocked at Mouser.', '#10'),
    ('C1', 1, '100n', 'CFB across R5 (BUF_F to BUF_S)', '1206', 'Yes', 'Island, top', 'IMPORTANT',
     'Sits in the feedback divider at the reference output: dielectric absorption, piezo (microphonic) noise and leakage would show up in the output.',
     'C0G/NP0 50 V (or PPS/PEN film). Never X7R/X5R.',
     'e.g. TDK C3216C0G1H104J160AA or Murata GRM31C5C1H104JA01 (verify stock).', '', ''),
    ('C2', 1, '1u', 'Buffer load capacitor at BUF_F (to ZGND)', '1206', 'Yes', 'Island, top', 'IMPORTANT',
     'Datasheet: >= 0.2 uF effective near BUF_F for stability; forum model unstable above ~10 ohm ESR. X7R is ferroelectric (microphonic; the 3456A has a fan).',
     'Now: 1 uF X7R 1206, 50 V preferred (about 0.8 uF left at 7 V), at least 25 V. Better: 1 uF PPS/PEN film if a larger footprint fits.',
     'X7R 50 V 1206 (any major maker) or SMD PPS/PEN film 1 uF >= 16 V.', 'Consider film (footprint change).', '#3'),
    ('C3', 1, '1u', 'Optional BUF_INP noise filter to ZGND (with R7 >= 1 kohm)', '1206', 'DNP', 'Island, top', 'IMPORTANT',
     'Its leakage flows through R7 and appears directly as an offset: an X7R (~10 nA) would give ~10 uV = 1.5 ppm.',
     'Film only (PET/PEN/PP), >= 16 V. Fit only together with R7 >= 1 kohm (REF6P6 may drive 1 nF at most).',
     'SMD PEN/PPS film 1 uF.', 'Optional: fit with R7 = 1.00k.', '#12'),
    ('R7', 1, '0', 'BUF_INP feed from REF6P6', '0805', 'Yes', 'Island, top', 'IMPORTANT',
     'With C3 fitted it becomes a filter resistor in the reference path.',
     '0 ohm jumper now. For the filter option: 1.00 kohm thin film, 0.1 %, <= 25 ppm/K.',
     '0 ohm, or Vishay TNPU0805 / any 0.1 % 25 ppm thin film 1.00k.', 'Optional: 1.00k with C3.', '#12'),
    ('C10', 1, '39p', 'U2 loop compensation, out to -in (= original C501)', '0805', 'Yes', 'Main board, top', 'IMPORTANT',
     'Sets the U2/Q501 loop phase margin (> 55 deg in LTspice). Its pads sit across the TAP node (25 k, 5.7 V across): leakage under it is a reference error.',
     'C0G/NP0 50 V, 5 %. Wash under it.', 'Any C0G 0805.', '', '#18'),
    ('C4', 1, '2.2u', 'VIN bypass to ZGND at U1 pin 19', '0805', 'Yes', 'Island, top', 'IMPORTANT',
     'Datasheet asks for >= 1 uF at VIN, close to the pin. ~11.6 V across it.', 'X7R 50 V 0805 (about 1.2 uF left at 15 V DC bias).',
     'e.g. TDK C2012X7R1H225K125AC (verify stock).', 'rev 0.5: 100n -> 2.2u (power-up checked, sim/seq5.cir).', '#2'),
    ('C14', 1, '4.7u', 'HTR_IN to HTR_GND bypass at U1 pins 18/16', '1206', 'Yes', 'Island, top', 'IMPORTANT',
     'Datasheet asks for >= 1 uF on HTR_IN and an equal bypass on a level-shifted HTR_GND; 30 V across it.',
     'X7R 50 V 1206 (about 1.5 uF left at 30 V DC bias). Do not use a 35 V part.',
     'e.g. TDK C3216X7R1H475K160AC (verify stock).', 'rev 0.5: 100n 0805 -> 4.7u 1206.', '#2'),
    ('R13', 1, '47', 'Between the 5 V regulator U3 and VIN', '0805', 'Yes', 'Main board, top', 'IMPORTANT',
     'Keeps U3 off the 12 uF of ceramics. Must stay low: U1 draws an 8-9 mA peak just before it starts, and that current has to get through. Its drop shows the U1 supply current, ~47 mV per mA.',
     '1 % (2 mW).', 'Any 1 % 0805.', 'rev 0.7: 1.1k from +15 V -> 47 ohm after U3, moved to the top side.', '#23'),
    ('U3', 1, '78L05', '5 V regulator for VIN of U1', 'TO-92', 'Yes', 'Main board, top (lower end)', 'IMPORTANT',
     'VIN ~11.6 V above ZGND instead of ~14.4 V: ~19 mW less heat in U1 and a safer start-up. Runs 20-30 C above the air. Stand it up with 2-4 mm of lead, ends trimmed to 2 mm below the board.',
     '78L05, TO-92, pins 1 = OUT, 2 = GND, 3 = IN (check the data sheet of the part you buy), input >= 30 V.', 'ST L78L05ABZ, TI UA78L05 or equivalent.', 'rev 0.7: new.', '#23'),
    ('C15', 1, '1u', 'U3 input bypass', '1206', 'Yes', 'Main board, top', 'STANDARD', '', 'X7R, 50 V preferred, at least 25 V (15 V across it).', 'Any X7R 1206.', 'rev 0.7: new.', ''),
    ('C16', 1, '100n', 'U3 output bypass', '0805', 'Yes', 'Main board, top', 'STANDARD', '', 'X7R, at least 16 V (5 V across it).', 'Any X7R 0805.', 'rev 0.7: new.', ''),
    ('D4', 1, 'BAT54WS', 'Keeps the U3 output above -0.3 V when -15 V is up and +15 V is not', 'SOD-323', 'Yes', 'Main board, top', 'STANDARD',
     'Regulators of this family must not have their output pulled below ground.', 'As D2.', 'As D2.', 'rev 0.7: new.', '#23'),
    ('C13', 1, '10u', 'VIN bulk, returned to REFGND; behind R13 (~0.5 ms)', '1206', 'Yes', 'Island, top', 'STANDARD',
     '~4.7 V across it.', 'X7R >= 25 V (50 V preferred), <= 1.8 mm thick.', 'Any X7R 1206.',
     'Layout 2026-12-08: moved onto the island next to C4.', ''),
    ('C5, C6', 2, '1u', '+15 V / -15 V heater supply bypass to PGND, under U1', '1206', 'Yes', 'Island, bottom', 'IMPORTANT',
     'They sit in the 2.3 mm pocket of the bottom plate: a taller part will not fit. Bulk; the local bypass across the heater is C14.',
     'X7R, 50 V preferred, at least 25 V, thickness <= 1.8 mm (1.6 mm nominal).', 'TDK C3216X7R1H105K160AB (1.6 mm), or any X7R 50 V 1206 no taller than 1.8 mm.',
     'Layout 2026-12-08: moved to the island bottom side, PGND pour on B.Cu.', ''),
    ('C11', 1, '1u', '-18 V bypass (= original C500)', '1206', 'Yes', 'Main board, bottom', 'STANDARD', '', 'X7R, 50 V preferred, at least 35 V (18 V across it).', 'Any X7R 1206.', '', ''),
    ('C12', 1, '100n', '-18 V bypass at U2', '0805', 'Yes', 'Main board, bottom', 'STANDARD', '', 'X7R, 50 V preferred, at least 35 V (18 V across it).', 'Any X7R 0805.', '', ''),
    ('C9', 1, '1u', 'Optional filter at U2 + input (with R10)', '1206', 'DNP', 'Main board, top', 'STANDARD',
     'Not needed with R10 = 1k.', 'Film if ever fitted.', '', '', ''),
    ('R2', 1, '10', 'RILIM: heater current limit (~58 mA at start-up)', '0805', 'Yes', 'Island, top', 'STANDARD',
     'Under the cover; read the heater current across R14 instead.',
     '1 %, >= 0.125 W (34 mW during warm-up).', 'Any 1 % 0805.', '', '#1'),
    ('R14', 1, '10', 'Heater current sense in the +15 V heater feed', '0805', 'Yes', 'Main board, top', 'STANDARD',
     '10 mV per mA. It must stay clearly above zero in a warm, closed meter. Both pads are at +15 V: use a floating meter.',
     '1 %, >= 0.125 W (34 mW during warm-up).', 'Any 1 % 0805.', 'rev 0.6: new.', '#1'),
    ('R3', 1, '79k', 'TSET to REF6P6: 60 C oven', '0805', 'DNP', 'Island, top', 'STANDARD',
     'Not usable here (would lower the regulation margin).', '1 % thin film if ever fitted (TSET resistor effects are attenuated ~5500x).', '', '', '#1'),
    ('R4', 1, '160k', 'TSET to REF_GND: hotter oven', '0805', 'DNP', 'Island, top', 'STANDARD',
     'Fit if the air at A25 in the warm meter is above ~40 C, or if the heater current falls near zero. About 160k = 80 C (estimate from the datasheet table), 63k = 90 C (datasheet).',
     '1 % thin film if fitted.', '', 'rev 0.6: 63k -> 160k as the first step. Decide before closing the cover.', '#1'),
    ('R8', 1, '909', 'Pull-down ZGND to -15 V: ~8.8 mA, buffer sinks ~1-1.7 mA', '1206', 'Yes', 'Main board, bottom', 'IMPORTANT',
     '71 mW dissipation, on the lower board. Also sets how much start-up current U1 can draw. With R12 it leaves little current in the reference-ground pin (P25B-2), as on the original A25.',
     '909 or 910 ohm (E24), 1 %, 0.25 W.', 'Any 1 % 1206.', 'If the start-up test shows a stall, fit 806 ohm (+1.2 mA of start-up current, ~1 C less oven margin).', '#9, #21'),
    ('R10', 1, '1k', 'U2 + input series resistor (ZGND sense)', '0805', 'Yes', 'Main board, top', 'STANDARD',
     'IB x 1 kohm is negligible.', '1 %.', 'Any 1 % 0805.', '', ''),
    ('R11', 1, '0', 'Series option to Q501 base', '0805', 'Yes', 'Main board, top', 'STANDARD', '', '0 ohm jumper.', '', '', ''),
    ('R12', 1, '8.66k', 'Load of the A20 +12 V buffer U505 and ground-current balance (= original R500)', '0805', 'Yes', 'Main board, top', 'STANDARD',
     'Its 1.39 mA cancels most of the current the board draws from the reference-ground pin, as R500 did for the LM399.', '1 % thin film, <= 50 ppm/K.', 'Any thin film 0805.', '', ''),
    ('D2', 1, 'BAT54WS', 'Power-up clamp ZGND to REFGND', 'SOD-323F', 'Yes', 'Island, top', 'STANDARD',
     'Its reverse leakage at 7 V (uA when hot) only loads the buffer: negligible.', 'Schottky, SOD-323F (SOD-323 also fits the pads).',
     'Diotec BAT54WS or Nexperia BAT54J (same BAT54 ratings)',
     'Diotec BAT54WS (SOD-323F, same package) replaces the backordered Nexperia BAT54J.', ''),
    ('D3', 1, 'BZX384-B8V2', 'Clamp: limits ZGND to about -8.3 V below REFGND', 'SOD-323', 'Yes', 'Main board, bottom', 'IMPORTANT',
     'Without it -12Va on A20 goes to about -17 V if +15 V is late or missing, or if the U1 buffer does not start. Off in normal use (ZGND is at most 7.04 V below REFGND).',
     '8.2 V, 2 %, SOD-323. Not below 7.5 V.', 'Vishay BZX384B8V2-HG3_A08, Nexperia BZX384-B8V2 or any 8.2 V 2 % SOD-323 zener.', 'rev 0.6: new.', '#19'),
    ('J1', 1, 'P24', 'Molex KK 254, 5 way, female bottom entry', 'Through hole', 'Yes', 'Main board, top', 'STANDARD',
     '', 'As the original A25.', 'Molex 22-17-2052', '', ''),
    ('J2', 1, 'P25A', 'Molex KK 254, 2 way, female bottom entry', 'Through hole', 'Yes', 'Main board, top', 'STANDARD',
     'Pin 2 has no A20 pin and is tied to ZGND as the guard of the TAP pin in the same housing.', 'As the original A25.', 'Molex 22-17-2022', '', '#18'),
    ('J3', 1, 'P25B', 'Molex KK 254, 3 way, female bottom entry', 'Through hole', 'Yes', 'Main board, top', 'STANDARD',
     '', 'As the original A25.', 'Molex 22-17-3032', '', ''),
    ('H1, H2', 2, 'M3 eyelet', 'Plated mounting eyelets, no net (as HP original)', 'Pad', 'Yes', 'Main board', 'STANDARD',
     '', 'Reuse the original A25 mounting hardware.', '', '', ''),
    ('PCB', 1, 'rev 0.7', '4-layer FR4 1.6 mm, milled island slot 1.6 mm, single bridge', '', 'Yes', '', 'IMPORTANT',
     'TSET (U1 pin 3) floats: flux or humidity leakage moves the oven set point (100 Mohm = ~0.3 ppm).',
     'HASL (solder coated) or ENIG; 1 oz copper. Wash after assembly: no flux residue under U1.', '', '', '#7'),
    ('COVER-T', 1, 'Top cover', 'SLS PA12, mech/adr1001_cover_top.stl', '', 'Yes', 'Island, top', 'IMPORTANT',
     'Keeps air drafts off the solder joints (thermocouple noise). PA12 only slows humidity changes.',
     'Print as exported (6 mm tall, 4.5 mm cavity). The wall rests on the bridge and plugs fill the round slot ends.', '', 'rev 0.5: 10 -> 6 mm, bridge sealed.', '#6'),
    ('COVER-B', 1, 'Bottom plate', 'SLS PA12, mech/adr1001_cover_bottom.stl', '', 'Yes', 'Island, bottom', 'STANDARD',
     'Flat plate, 3.1 mm thick (2026-12-10: was 1.2 mm plus a bump under C5/C6). The 0.5 mm air gap under the island is unchanged; C5/C6 sit in a 2.3 mm pocket.',
     'Print as exported; its plugs close the slot ends from below.', '', 'rev 0.5: slot-end plugs; C5/C6 pocket; flat 3.1 mm plate.', '#6'),
    ('H3, H4', 2, 'M2 x 10', 'Cover screw holes; countersunk screw from the bottom plate into the nut pocket', '', 'Yes', '', 'STANDARD',
     'Length for the 3.1 mm bottom plate: the tip ends 0.8 mm above the boss top. An M2 x 8 would catch the nut by only ~0.6 mm.', 'ISO 10642 (hex socket) or ISO 7046 (Phillips), steel or stainless.', '', '', ''),
    ('NUT', 2, 'M2', 'Hex nut in the top-cover boss pocket', '', 'Yes', '', 'STANDARD', '', 'ISO 4032 (4.0 mm across flats, 1.6 mm thick).', '', '', ''),
]

# no, severity, topic, finding, evidence, recommendation
REVIEW = [
    (1, 'MEDIUM', 'Thermal regulation margin (improved up to rev 0.7, verify at bring-up)',
     'U1 loses oven regulation once its own dissipation alone heats it to 70 C. Rev 0.4: VIN ~21.6 V above ZGND (146 mW) + buffer sink 22 mW = ~168 mW, ~20 C self-heating, regulation lost above ~50 C around the chip (~40 C at 180 C/W with the cover). Rev 0.5 (R13 1.0k): VIN ~15.2 V above ZGND, ~125 mW, ~15 C: regulation to ~55 C (~47 C at 180 C/W). The 3456A runs warm inside, so this still needs a measurement.',
     'Datasheet Rev 0, Table 10 and text: 15 V x 6.74 mA = 95 mW self-heats ~11 C, so a 70 C setting deregulates at ~59 C ambient; "set TCHIP as low as the system can tolerate".',
     'Rev 0.6: R8 and R13 moved away from the island bridge. Rev 0.7: VIN from a 5 V regulator (#23), ~19 mW less in U1. At bring-up measure across R14 (10 mV/mA) in a fully warmed, closed meter; it must stay well above 0. Fallback: R4 (160k = ~80 C, 63k = 90 C).'),
    (2, 'OK', 'Supply bypass (fixed in rev 0.5)',
     'Rev 0.4 had 100 nF for C4 (VIN) and C14 (HTR_IN-HTR_GND). Rev 0.5: C4 2.2 uF X7R 50 V 0805 (~1.2 uF at 15 V), C14 4.7 uF X7R 50 V 1206 (~1.5 uF at 30 V).',
     'Datasheet: bypass VIN and HTR_IN with >= 1 uF as close to the pins as possible; bypass a level-shifted HTR_GND equivalently.',
     'Done. LTspice sim/seq5.cir: with R13 1k the C4 charging current stays below 2 mA (9 mA with +15 V 50 ms ahead of -15 V) and ZGND never rises above REFGND except where D2 clamps it (+0.31 V, as in rev 0.4).'),
    (3, 'LOW', 'Output capacitor C2 dielectric',
     'C2 1 uF X7R works (>= 0.2 uF needed) but X7R is ferroelectric: microphonic, high dielectric absorption. The 3456A fan vibrates the board.',
     'Datasheet: >= 0.2 uF near BUF_F, tested with WIMA film up to 38 uF. Forum: model unstable above ~10 ohm ESR (' + m('4579339') + '); Kleinstein and tszaboo on X7R microphonics.',
     'Prefer 1 uF PPS/PEN film (larger footprint). If it stays X7R, keep 50 V 1206 so DC-bias loss is small.'),
    (4, 'OK', 'Upside-down use, buffer sinking, heater at +-15 V',
     'Nobody on EEVblog has published this topology. All operating points are inside the datasheet: buffer sinks ~3.2 mA (sink load regulation specified for -8..0 mA, -14..+18 uV/mA; sink limit 11-13 mA); 30 V across the heater (abs max 36 V; HTR_GND characterised to -22 V); VIN-REF_GND ~15.2 V and VIN-HTR_GND ~23.3 V in rev 0.5 (abs max 36 V; line rejection specified 9-30 V).',
     'Datasheet Rev 0 tables 2, 5; Figure 42 (heater ground level-shifted). LTspice with the ADI model (sim/).',
     'No change. Verify ZGND and the buffer current on the bench before fitting the board into the meter.'),
    (5, 'OK', 'Bare 6.6 V plus external divider',
     'The design buffers the raw 6.6 V zener with an external 1.00k/20.0k divider instead of the internal 5/10 V divider.',
     'Forum: 5 V and 10 V modes measured noisier than the bare zener (Andreas, TiN, Jaromir); iMo proposes exactly an external divider for low output impedance (' + m('6313116') + ').',
     'No change.'),
    (6, 'OK', 'Cover cavity and openings (fixed in rev 0.5)',
     'Rev 0.4: 8.5 mm cavity, slot open at both bridge ends (wall 0.3 mm above the traces, ribs stopped short). Rev 0.5: 6 mm cover (4.5 mm cavity), the wall rests on the bridge, and plugs fill the round slot ends from above and below (0.15 mm play per side).',
     'Datasheet: air gradients across dissimilar-metal solder joints cause LF noise. Forum: a smaller cavity is better and open slots let turbulence through (iMo, ' + m('4586200') + '); a plastic cover is only a short-term humidity barrier (Kleinstein, ' + m('6238885') + ').',
     'Done (tools/island.py TOP_H 6; tools/gen_cover.py BRIDGE_GAP 0, PLUG_CLEAR 0.15). U1 is at most 2.54 mm tall (datasheet outline), so ~2 mm stays above it. Optional: aluminium tape over the cover as a diffusion barrier.'),
    (7, 'LOW', 'TSET pin floats (70 C default)',
     'Leakage from TSET to its neighbours moves the oven set point: 100 Mohm to REF6P6 shifts TCHIP ~0.008 C, i.e. ~0.3 ppm via the 36 ppm/C unheated TC.',
     'Datasheet: a 20 ppm TSET-resistor change moves TCHIP ~0.0001 C (0.0036 ppm).',
     'Wash the board thoroughly; no flux residue under U1. Keep the area dry (the cover helps). Since the 2026-12-08 layout the +15 V / -15 V traces to the C5/C6 vias run under the U1 body (tented vias ~3 mm from TSET), so washing under U1 matters more.'),
    (8, 'LOW', 'Error-amplifier current noise and bias',
     'The U2 - input sees the A20 fine-line tap, ~25 kohm. ADA4522 current noise 16 pApp gives ~0.4 uVpp; IB (500 pA max) gives up to 12.5 uV of offset that calibration removes; its change with temperature stays below ~0.2 ppm. The original OP07 had similar current noise. The fitted ADA4523-1 is alike: 1 pA/rtHz current noise at 1 kHz, IB 300 pA max at 25 C (600 pA over temperature, up to ~15 uV of offset).',
     'ADA4522 and ADA4523-1 datasheets; A20 divider model (3456A_75digit/noise_test/ref_divider_range.py). Forum: Kleinstein recommends RC filtering ahead of chopper amplifiers.',
     'No change. Check -12Va noise after the build.'),
    (9, 'OK', 'Pull-down R8 and buffer current',
     'R8 909 ohm sets ~8.8 mA; the chip takes ~6.8 mA at VIN and R5/R6 0.33 mA, the buffer sinks the rest: ~1.7 mA, 0.5 to 3 mA over rail and part tolerances (specified to 8 mA). It must never reach zero: the buffer cannot help R8 by sourcing, and ZGND would no longer be regulated.',
     'Datasheet sink specs (see #4).',
     'Done in rev 0.6 (806 -> 909).'),
    (10, 'OK', 'RISET and output window',
     'The datasheet trim condition is R1 = 102 ohm (forum builds used 109-120 ohm for 10 V). With R5/R6 = 1.00k/20.0k (gain 1.050) ZGND = 6.82-7.04 V (typ 6.96 V), inside the A20 window 6.768-7.157 V with 48 mV to spare at the low end and 120 mV at the top (1.10k gave 6.85-7.07 V). R1 = 100 ohm (2026-12-09, no 102 ohm 5 ppm/K part in stock at Mouser) raises the zener current ~2 % and the output by ~50-73 ppm, i.e. ZGND by ~0.35-0.5 mV: still 120 mV under the top of the window. The 0.05 % R5/R6 tolerance (+-0.3 mV), the 0.1 % R1 tolerance (+-0.03 mV) and SHR (80 ppm) are negligible against the window.',
     'Datasheet Table 1; forum RISET sensitivity -250..-340 uV/ohm at 10 V (' + m('5307115') + ').',
     'Fitted: 100 ohm 5 ppm/K thin film (TNPU0805100RBZEN00). The output specification (6.491-6.702 V) is given at 102 ohm, so expect ~0.5 mV more; calibration removes it. Use 102 ohm foil or 5 ppm/K thin film where obtainable.'),
    (11, 'OK', 'Gain resistors R5/R6',
     'Ratio sensitivity is 0.048 (1.00k/20.0k), so the divider is far less critical than in a 10 V design, but it still sets part of the TC and aging.',
     'Forum: Dr. Frank found the ADR1000 divider less critical than the datasheet implies.',
     'Fitted: Vishay TNPU0805 +-2 ppm/K, 0.05 % (worst case 0.19 ppm/K at the output; R6 dissipates ~2 mW, 2 % of its rating, so load drift stays well below the 0.05 %/1000 h spec). Fit Z-foil (VFCP0805) if the board shows a temperature coefficient.'),
    (12, 'INFO', 'Optional BUF_INP filter',
     'R7 = 0 ohm feeds BUF_INP straight from REF6P6 (max load 1 nF), so C3 must stay unfitted unless R7 >= 1 kohm. ADI uses 2.3 kohm + 1 uF (70 Hz). Reference noise enters the 3456A at run-up frequencies (5-50 kHz).',
     'Datasheet noise section; Kleinstein in the 3456A thread (https://www.eevblog.com/forum/metrology/getting-7-12-digits-from-hp-3456a-replace-lm399-reference-with-adr1399/msg6384677/#msg6384677).',
     'Optional: R7 = 1.00 kohm thin film + C3 = 1 uF film (not X7R).'),
    (13, 'INFO', 'FR4, humidity and power-off',
     'FR4 swelling stresses the soldered LCC. Expect ~1 ppm humidity-related moves and up to ~1 ppm after a long power-off, recovering over 1-2.5 weeks.',
     'Datasheet: PCB cutouts per EVAL-ADR1001 / AN-82 (the island with one bridge does this). Forum: iMo would not use FR4 for top-end work (' + m('6036767') + '); Andreas after one week off (' + m('6234067') + ').',
     'Keep the meter powered. Flex or wire-spider mounting only if sub-ppm stability is needed.'),
    (14, 'INFO', 'Soldering, burn-in, calibration',
     'Solder heat shifts the output (SHR up to 80 ppm); early aging is the largest drift term.',
     'Datasheet SHR section and typical drift (-3 ppm/200 h, -5 ppm/1000 h). Forum: soldering heat effects (CalibrationGuy, Andreas).',
     'Solder U1 once, no rework, wash. Run the meter >= 1000 h before the final calibration; check again after ~3 months.'),
    (15, 'OK', 'U1 footprint pin order',
     'Pads run counter-clockwise in top view, pin 1 in the middle of a side (datasheet shows the bottom view, clockwise).',
     'Datasheet outline E-20-1. Forum: early EVAL boards had a wrong pin-1 mark (' + m('4488898') + ').',
     'Check the package pin-1 mark against the silkscreen when placing.'),
    (16, 'INFO', 'Outside this board (A20)',
     'Forum suggestions for the 3456A reference path: ~100 nF filtering of the reference near R507, and replacing old LM307s in the reference inverter (OPA177/OPA205).',
     'Kleinstein, 3456A thread (msg6384677).', 'Not part of this board; for later.'),
    (17, 'OK', 'Layout 2026-12-08: bypass caps moved onto the island',
     'C5/C6 now sit under U1 on the bottom: +15 V / -15 V pin-to-cap trace 18.0 / 14.5 mm -> 3.1 / 2.9 mm. C13 is on the island, so the R13/C13 filter ends at U1 (VIN pin to C13 17.6 -> 8.6 mm) and the VIN trace across the bridge is filtered. Costs: PGND crosses the bridge (7 traces instead of 6, ~15 % more bridge heat conduction); a PGND pour on the island bottom (~50 pF to the ZGND planes, harmless: ZGND is driven and has C2); +/-15 V traces and vias under the U1 body; the bottom plate now reaches 3.1 mm below the board under U1.',
     'Datasheet layout guidance: >= 1 uF on HTR_IN and on a level-shifted HTR_GND, close to the pins.',
     'Keep. Check there is 3.1 mm of room under the whole bottom plate (measured 6.3 mm under the board). Reflow the top side with U1 first, with the bottom bare so that the board lies flat; then hand-solder C5/C6 and the other bottom parts, U3 last. Wash under U1.'),
    (18, 'OK', 'TAP node leakage (P25A-1 -> U2 -IN)',
     'The TAP sees ~25.4 kOhm (A20 fine-line divider: 45k || ~58k; the original R502 25.5k matched it). Leakage into it shifts -12Va by I x 25.4k / 6.96 V: 1 ppm = 274 pA, 0.1 ppm = 27 pA, 0.01 ppm = 2.7 pA (U2 IB is 50 pA typ, but steady). Neighbours on the board: REFGND 0.66 mm (7 V), the C10 pads 0.9 mm (5.7 V, under the body), PGND 1.3 mm, -18 V 1.9 mm, +12 V (R12-1) 2.5 mm. Humidity and flux residue would show as slow drift. HP put P25A-1 on a Teflon standoff on the original A25.',
     'A20 divider values (schematic 5B, ref_divider_range.py); ADA4522 datasheet (IB 50 pA typ, 150 pA max at 30 V); user: original P25A-1 on a Teflon standoff.',
     'Done 2026-12-10. Schematic (tools/add_tap_guard.py): J2-2 (no A20 pin) on ZGND, the TAP potential. U2-1 was tied too, then freed again (tools/untie_u2_pin1.py): it is SD on the ADA4523-1 and offset trim on OP07 types. Board: ZGND guard routed by hand on F.Cu along both sides of the TAP trace, from R10 pin 1 around J2-1, between C10 pads and into the U2 pin 2/3 gap; C10 moved next to U2. tools/guard_bottom_mask.py: B.Cu ring around J2-1 (via the J2-2 pads); mask opened on the guard. tools/ring_u2_pin1.py: TAP branch to C10 moved off U2-1, which sits in a bare ZGND ring of its own (0.15 mm line between pins 1 and 2, like the one between pins 2 and 3), so a live pin 1 leaks into the guard, not into TAP. The ring clips the U2 silkscreen pin-1 triangle; a silkscreen arrow left of the ring marks pin 1. Wash under J2, U2 and C10; after assembly TAP to ZGND should read open.'),
    (19, 'OK', 'ZGND over-voltage (fixed in rev 0.6)',
     'Up to rev 0.5 nothing limited ZGND in the negative direction. With +15 V late or missing, R8 pulled it to -9.8 or -14.4 V and -12Va on A20 went to about -17 V; the A20 CMOS runs from that rail.',
     'LTspice sim/fault6.cir; HP schematics 4 and 5B.',
     'D3 (8.2 V) added: worst case ZGND -8.3 V, -12Va about -14.5 V. Boards of rev 0.5: solder a SOD-323 8.2 V zener on top of D2, same band direction.'),
    (20, 'OK', 'REFGND sensed at the connector (rev 0.6)',
     'Up to rev 0.5 R5 was sensed at U1 pin 12, so 100-140 uV of track drop (copper tempco, about 0.07 ppm/K) was outside the buffer loop.',
     'Track lengths from the board file, currents from the datasheet.',
     'R5 pad 1 has its own track to the J3-3 solder tail. C1 and C2 stay at BUF_F. Do not join the two tracks: they are one net, so DRC cannot see it: run tools/check_kelvin.py after any layout edit or teardrop update.'),
    (21, 'MEDIUM', 'Start-up has to be tested on the bench',
     'Two separate questions. (a) Stall: U1 draws a peak of about 8.6 mA (27 C) to 9.3 mA (0 C) just before it starts (datasheet Fig. 24 scaled to R1 = 100 ohm), and R13 and R8 must pass it. Estimated limits, nominal / -15 V 5 % low: rev 0.7 11.2 / 10.4 mA; rev 0.6 about 8.6 / below 8.0 mA (no margin); rev 0.5 with R8 806 9.6 / 8.8 mA, with R8 909 8.4 / 7.5 mA. (b) Latch: the ADI model can stay latched depending on small details of the supply ramps; it also sticks with a 38 uF load that the datasheet says was tested, so it proves nothing about the real part.',
     'sim/start7.cir (behavioural, its assumptions are listed in the file), sim/README.txt; ADR1001 datasheet Figures 24 and 26, Capacitors section.',
     'Before fitting the board: with the board cold, power up in every supply order, with slow ramps, short dropouts and -15 V lowered to -14.25 V. Check two things: heater current flows (across R14), and VIN is about 11.6 V above ZGND (rev 0.5 and 0.6: about 15 V). A stall reads about 8 V there with no heater current; ZGND alone can look almost right. Below about -13.8 V R8 can no longer hold ZGND: a small, reversible drop there is normal.'),
    (22, 'OK', 'Vias in the U1 pads (fixed in rev 0.6)',
     'Pads 6, 11, 16 and 18 had open vias that could draw the solder away.', 'Board file.',
     'Moved off the pads. Other parts still have vias in their pads: use a little extra solder. Boards of rev 0.5: fill the four vias before placing U1.'),
    (23, 'OK', 'VIN from a 5 V regulator (rev 0.7)',
     'A series resistor from +15 V either wastes heat in U1 (VIN too high) or limits the start-up current. Up to rev 0.6 the +15 V node on the lower board had no capacitor either.',
     'Review of 2026-12-27; ADR1001 datasheet Figure 24 and line rejection (2 ppm/V max).',
     'U3 78L05 + R13 47 ohm + C15, C16, D4. Not worth doing: a low-noise regulator (the 78L05 noise is ~0.0002 ppm at the output), 3.3 V (too close to the 9 V limit), 8 V (no gain).'),
]

# Ordering data, checked on mouser.it: Mouser no., stock, minimum order (1 on every line) and the price of one piece
# without VAT. Stock changes daily: check before ordering.
# ref: (maker and part number, Mouser no., Mouser status, EUR for one)
MOUSER_DATE = '2026-12-28'
ONE_UF = ('TDK C3216X7R1H105K160AB (50 V, 1.6 mm)', '810-C3216X7R1H105K', 'In stock (2,500)', 0.577)
BAT54 = ('Diotec BAT54WS (SOD-323F, 30 V, 0.2 A)', '637-BAT54WS', 'In stock (122,358)', 0.124)
C100N = ('KEMET C0805C104K5RACTU (50 V)', '80-C0805C104K5R', 'In stock (5,907,264)', 0.151)
R10R = ('Yageo RC0805FR-0710RL', '603-RC0805FR-0710RL', 'In stock (387,831)', 0.089)
R0R = ('Yageo RC0805JR-070RL', '603-RC0805JR-070RL', 'In stock (1,507,173)', 0.089)
MOUSER = {
    'U1': ('Analog Devices ADR1001AEZ', '',
           'NOT AT MOUSER ANY MORE: 584-ADR1001AEZ had 189 in stock on 2026-12-10; now neither it nor any other Analog Devices part searched '
           'for is listed. Buy from DigiKey (see the DigiKey order sheet) or directly from Analog Devices.', None),
    'U2': ('Analog Devices ADA4523-1 (own stock)', '',
           'Own stock, not ordered. Mouser no longer lists the ADA4523-1 or the ADA4522-1ARZ.', None),
    'R5': ('VPG Y40221K00000T9R (foil, 0805, 0.01 %)', '', 'From DigiKey, not looked up at Mouser. Fallback pair at Mouser: 71-TNPU08051K00AWEN with 71-TNPU080520K0AWEN, both in stock.', None),
    'R6': ('VPG Y402320K0000T9R (foil, 1206, 0.01 %)', '', 'From DigiKey, see R5.', None),
    'R1': ('Vishay TNPU0805100RBZEN00 (0.1 %, 5 ppm/K)', '71-TNPU0805100RBZEN', 'In stock (754)', 1.79),
    'C1': ('TDK C3216C0G1H104J160AA (C0G, 50 V, 5 %)', '810-C3216C0G1H104J', 'In stock (12,393)', 0.87),
    'C2': ONE_UF,
    'R7': R0R,
    'C10': ('KYOCERA AVX KGM21BCG1H390JT (C0G, 50 V, 5 %)', '581-KGM21BCG1H390JT', 'In stock (8,976)', 0.124),
    'C4': ('TDK C2012X7R1H225K125AC (50 V)', '810-C2012X7R1H225K', 'In stock (1,170)', 0.95),
    'C14': ('TDK C3216X7R1H475K160AC (50 V)', '810-C3216X7R1H475K', 'In stock (63,726)', 0.639),
    'R13': ('Yageo RC0805FR-0747RL', '603-RC0805FR-0747RL', 'In stock (497,703)', 0.089),
    'U3': ('ST L78L05ABZ (TO-92, bulk; 1 = OUT, 2 = GND, 3 = IN)', '511-L78L05ABZ', 'In stock (5,900)', 0.346),
    'C15': ONE_UF,
    'C16': C100N,
    'D4': BAT54,
    'C13': ('Murata GRM31CR71E106KA12L (25 V, 1.6 mm)', '81-GRM31CR71E106KA12', 'In stock (2,605)', 0.293),
    'C5, C6': ONE_UF,
    'C11': ONE_UF,
    'C12': C100N,
    'R2': R10R,
    'R14': R10R,
    'R8': ('Yageo RC1206FR-07909RL (0.25 W)', '603-RC1206FR-07909RL', 'In stock (140,934)', 0.089),
    'D3': ('Vishay BZX384B8V2-HG3_A08 (8.2 V, 2 %, SOD-323)', '78-BZX384B82-HG3_A08',
           'In stock (7,942). Nexperia BZX384-B8V2,115 is on order only.', 0.48),
    'R10': ('Susumu RG2012P-102-B-T5 (0.1 %, 25 ppm/K)', '754-RG2012P-102-B-T5', 'In stock (62,430)', 0.089),
    'R11': R0R,
    'R12': ('Susumu RG2012P-8661-B-T5 (0.1 %, 25 ppm/K)', '754-RG2012P-8661-BT5', 'In stock (2,139)', 0.107),
    'D2': BAT54,
    'J1': ('Molex 22-17-2052', '538-22-17-2052', 'In stock (1,789)', 2.43),
    'J2': ('Molex 22-17-2022', '538-22-17-2022', 'In stock (3,945)', 0.87),
    'J3': ('Molex 22-17-3032', '538-22-17-3032', 'In stock (5,408)', 0.382),
}
# Parts taken from generic 1 % resistor and X7R capacitor kits: what the kit part must meet
KIT = {
    'R2': '10 ohm, 1 %, 0805, at least 0.125 W', 'R14': '10 ohm, 1 %, 0805, at least 0.125 W', 'R13': '47 ohm, 1 %, 0805',
    'R10': '1 k, 1 %, 0805', 'R7': '0 ohm jumper, 0805', 'R11': '0 ohm jumper, 0805',
    'R8': '910 ohm (or 909), 1 %, 1206, 0.25 W',
    'C2': 'X7R, 1206, at least 25 V', 'C5, C6': 'X7R, 1206, at least 25 V, no taller than 1.8 mm (measure: it sits in the bottom-plate pocket)',
    'C11': 'X7R, 1206, at least 35 V', 'C15': 'X7R, 1206, at least 25 V',
    'C12': 'X7R, 0805, at least 35 V', 'C16': 'X7R, 0805, at least 16 V',
    'C13': 'X7R, 1206, at least 16 V, no taller than 1.8 mm',
}


# DigiKey order data from a digikey.it cart of DK_DATE: every line was available. EUR without VAT, at the quantity ordered.
# ref: (part number to order, maker, DigiKey no., least quantity to order, EUR each, estimated price?, note)
DK_DATE = '2026-12-28'
DIGIKEY = {
    'U1': ('ADR1001AEZ', 'Analog Devices', '505-ADR1001AEZ-ND', 1, 142.85, False,
           'ADI offers samples and charges 155.46 USD from stock; its list price of 100.36 USD means a 50-week wait.'),
    'R5': ('Y40221K00000T9R', 'VPG Foil Resistors', '804-1102-1-ND', 1, 17.41, False,
           'Foil, 0805, 0.01 %. Cheaper pair, about 4 EUR each: TNPU08051K00AWEN00, only if R6 is a TNPU too.'),
    'R6': ('Y402320K0000T9R', 'VPG Foil Resistors', '804-1103-1-ND', 1, 17.29, False,
           'Foil, 1206, 0.01 %: needs the 1206 pads of 2026-12-28. Cheaper pair: TNPU080520K0AWEN00 (not ...AZEN00, 5 ppm/K), only if R5 is a TNPU too.'),
    'R1': ('TNPU0805100RBZEN00', 'Vishay Dale', 'TNPU100BBCT-ND', 1, 1.86, True,
           'Price estimated from 2.02 USD. The cart had the foil Y4022100R000Q9R (804-Y4022100R000Q9RCT-ND, 14.99 EUR): it fits, with almost no gain here.'),
    'C1': ('C3216C0G1H104J160AA', 'TDK', '445-7694-1-ND', 1, 0.59, False, ''),
    'C10': ('KGM21BCG1H390JT', 'KYOCERA AVX', '478-KGM21BCG1H390JTCT-ND', 10, 0.082, False, ''),
    'C4': ('C2012X7R1H225K125AC', 'TDK', '445-5968-1-ND', 1, 0.51, False, ''),
    'C14': ('GRM31CR71H475KA12L', 'Murata', '490-6521-1-ND', 10, 0.187, False, '4.7 uF, X7R, 50 V, 1206, as the TDK part on the Mouser sheet.'),
    'U3': ('L78L05ABZ', 'STMicroelectronics', '497-1009-ND', 1, 0.42, False, ''),
    'D4, D2': ('BAT54WS_R1_00001', 'Panjit', '3757-BAT54WS_R1_00001CT-ND', 10, 0.082, False, '30 V, 0.2 A, SOD-323: fits the pads of D2 and D4.'),
    'R12': ('RT0805BRD078K66L', 'YAGEO', 'YAG1990CT-ND', 1, 0.11, False, '0.1 %, 25 ppm/K'),
    'D3': ('BZX384-B8V2,115', 'Nexperia', '1727-BZX384-B8V2,115CT-ND', 5, 0.18, False, ''),
    'J1': ('0022172052', 'Molex', 'WM22760-ND', 1, 2.52, False, ''),
    'J2': ('0022172032', 'Molex', 'WM22758-ND', 1, 1.39, False,
           'The 2-way part is not available: cut a 3-way to 2 positions, file to about 5 mm before soldering, cut end towards the cover (pin 2). '
           'Clean it well: pin 1 is the 25 k TAP node.'),
    'J3': ('0022172032', 'Molex', 'WM22758-ND', 1, 1.39, False, ''),
}


def source(row):
    if row[5] != 'Yes':
        return ''
    if row[0] in KIT:
        return 'Kit'
    if row[0] in ('U1', 'R5', 'R6'):
        return 'Other shop'
    if row[0] == 'U2':
        return 'Own stock'
    return 'Mouser' if MOUSER.get(row[0], NONE)[1] else 'Other'


SOURCES = [
    ('ADR1001 datasheet Rev 0 (1/2024)', 'https://www.analog.com/en/products/adr1001.html', 'Local copy: ~/Downloads/adr1001.pdf'),
    ('ADA4522-1 datasheet', 'https://www.analog.com/en/products/ada4522-1.html', 'Local copy: ~/Downloads/ada4522-1_4522-2_4522-4.pdf'),
    ('Vishay TNPU e3 datasheet (doc 28779, rev 04-Mar-2025)', 'https://www.vishay.com/docs/28779/tnpue3.pdf', 'Local copy: ~/Downloads/tnpue3.pdf'),
    ('EEVblog: ADR1001 - Ovenized Voltage Reference System (all 22 pages read)', EEV, 'Main source for forum findings'),
    ('EEVblog: Lowest drift, lowest noise voltage reference (ADR1000AHZ)', 'https://www.eevblog.com/forum/metrology/lowest-drift-lowest-noise-voltage-reference/', 'Pages 1-3 read'),
    ('EEVblog: C0G/NP0 microphonic/piezoelectric vs film', 'https://www.eevblog.com/forum/projects/c0gnp0-micro-phonicpiezoelectric-vs-film/', ''),
    ('EEVblog: Getting 7 1/2 digits from HP 3456A; replace LM399 reference with ADR1399?', 'https://www.eevblog.com/forum/metrology/getting-7-12-digits-from-hp-3456a-replace-lm399-reference-with-adr1399/', 'Pages 1-2 read'),
    ('DigiKey Italy, cart export', 'https://www.digikey.it/', 'Availability and prices on ' + DK_DATE),
    ('Mouser Electronics Italy, part search', 'https://www.mouser.it/', 'Mouser numbers, stock and minimum order, checked ' + MOUSER_DATE),
]


RANK = {'CRITICAL': 0, 'PROPOSED': 1, 'IMPORTANT': 2, 'STANDARD': 3}
NONE = ('', '', '', None)


def merge(rows):
    """Merge BOM rows that share a Mouser part number into one line. Notes that differ are labelled by reference."""
    if len(rows) == 1:
        return rows[0]

    def same(i, sep='; '):
        out = []
        for r in rows:
            if r[i] and r[i] not in out:
                out.append(r[i])
        return sep.join(out)

    def text(i):
        if all(r[i] == rows[0][i] for r in rows):
            return rows[0][i]
        return '\n'.join('%s: %s' % (r[0], r[i]) for r in rows if r[i])
    review = []
    for r in rows:
        review += [t for t in r[12].split(', ') if t and t not in review]
    return (', '.join(r[0] for r in rows), sum(r[1] for r in rows), same(2), text(3), same(4), same(5), same(6),
            min((r[7] for r in rows), key=RANK.get), text(8), text(9), text(10), text(11), ', '.join(review))


# BOM lines: fitted parts merged by Mouser part number (first occurrence sets the order); everything else as listed
groups, by_mno = [], {}
for row in BOM:
    mno = MOUSER.get(row[0], NONE)[1]
    if mno and row[5] == 'Yes':
        if mno not in by_mno:
            by_mno[mno] = []
            groups.append(by_mno[mno])
        by_mno[mno].append(row)
    else:
        groups.append([row])
LINES = [(merge(g), MOUSER.get(g[0][0], NONE), source(g[0]), g) for g in groups]
assert all(source(x) == src for _, _, src, g in LINES for x in g), 'a merged line mixes sources'
assert sum(l[0][1] for l in LINES) == sum(r[1] for r in BOM)
mnos = [l[1][1] for l in LINES if l[1][1]]
assert len(mnos) == len(set(mnos)), 'a Mouser part number is on more than one line'


def style_row(ws, r, ncol, fill=None, italic=False, grey=False):
    for c in range(1, ncol + 1):
        cell = ws.cell(r, c)
        cell.font = Font(name=F, size=9, italic=italic, color='7F7F7F' if grey else '000000')
        cell.alignment = Alignment(wrap_text=True, vertical='top')
        cell.border = BOX
        if fill:
            cell.fill = fill


def header(ws, r, names, widths):
    for c, (n, w) in enumerate(zip(names, widths), 1):
        cell = ws.cell(r, c, n)
        cell.font = Font(name=F, size=9, bold=True, color='FFFFFF')
        cell.fill = HEAD
        cell.alignment = Alignment(wrap_text=True, vertical='center')
        cell.border = BOX
        ws.column_dimensions[get_column_letter(c)].width = w


wb = Workbook()
ws = wb.active
ws.title = 'BOM'
ws['A1'] = 'HP 3456A A25 replacement (ADR1001): BOM rev 0.7 with review notes'
ws['A1'].font = Font(name=F, size=13, bold=True)
ws['A2'] = ('Criticality: red = CRITICAL (sets the reference value, TC or aging directly); amber = IMPORTANT (dielectric, '
            'stability, thermal margin or noise); white = STANDARD. Grey italic = not fitted (DNP). '
            'Red text in "Change / option" = changed in the revision named there or an optional change; in "Mouser status" = not orderable from stock. '
            'The "Review" column points to the Design review sheet. One line per Mouser part number: parts that share one are '
            'merged, with notes that differ labelled by reference. Source: Mouser = on the Mouser order sheet; Kit = from a generic 1 % resistor or '
            'X7R capacitor kit, see the Kit parts sheet for what the part must meet (its Mouser no. here is only the fallback).')
ws['A2'].font = Font(name=F, size=9, italic=True)
ws['A2'].alignment = Alignment(wrap_text=True, vertical='top')
ws.merge_cells('A2:Q2')
ws.row_dimensions[2].height = 40
H = 4
names = ['Ref', 'Qty', 'Value', 'Function', 'Package', 'Fitted', 'Source', 'Location', 'Criticality', 'Why it matters',
         'Required specification', 'Suggested part / type', 'Order part', 'Mouser no.', 'Mouser status ' + MOUSER_DATE,
         'Change / option', 'Review']
header(ws, H, names, [9, 5, 11, 34, 11, 8, 10, 13, 11, 46, 40, 36, 28, 22, 34, 24, 9])
for i, (row, mz, src, _) in enumerate(LINES):
    r = H + 1 + i
    for c, v in enumerate(row[:6] + (src,) + row[6:11] + mz[:3] + row[11:], 1):
        ws.cell(r, c, v)
    dnp = row[5] == 'DNP'
    style_row(ws, r, len(names), FILL[row[7]], italic=dnp, grey=dnp)
    ws.cell(r, 9).font = Font(name=F, size=9, bold=row[7] in ('CRITICAL', 'PROPOSED'), italic=dnp, color='7F7F7F' if dnp else '000000')
    if row[11]:
        ws.cell(r, 16).font = Font(name=F, size=9, bold=True, color='9C0006')
    if mz[2] and not mz[2].startswith(('In stock', 'Own stock')):
        ws.cell(r, 15).font = Font(name=F, size=9, bold=True, color='9C0006')
last = H + len(LINES)
s = last + 2
lab = [('Fitted parts (lines with Fitted = Yes, total quantity)', '=SUMIFS(B%d:B%d,F%d:F%d,"Yes")' % (H + 1, last, H + 1, last)),
       ('Critical lines', '=COUNTIF(I%d:I%d,"CRITICAL")' % (H + 1, last)),
       ('Important lines', '=COUNTIF(I%d:I%d,"IMPORTANT")' % (H + 1, last))]
for k, (t, f) in enumerate(lab):
    ws.cell(s + k, 4, t).font = Font(name=F, size=9, bold=True)
    ws.cell(s + k, 2, f).font = Font(name=F, size=9, bold=True)
ws.freeze_panes = ws.cell(H + 1, 2)
ws.auto_filter.ref = 'A%d:Q%d' % (H, last)
ws.page_setup.orientation = 'landscape'
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_setup.fitToHeight = 0

mo = wb.create_sheet('Mouser order')
mo['A1'] = 'Mouser order list: parts to buy, rev 0.7'
mo['A1'].font = Font(name=F, size=13, bold=True)
mo['A2'] = ('Quantities are summed from the BOM sheet (Fitted = Yes, Source = Mouser) and multiplied by the number of boards. '
            'Columns A and B can be pasted into the Mouser BOM tool. Checked on mouser.it on ' + MOUSER_DATE + ': every line has a '
            'minimum order of 1. Prices are for one piece, without VAT and shipping.')
mo['A2'].font = Font(name=F, size=9, italic=True)
mo['A2'].alignment = Alignment(wrap_text=True, vertical='top')
mo.merge_cells('A2:G2')
mo.row_dimensions[2].height = 28
mo['A3'] = 'Boards'
mo['A3'].font = Font(name=F, size=9, bold=True)
mo['B3'] = 1
mo['B3'].font = Font(name=F, size=9, color='0000FF')
mo['B3'].fill = PatternFill('solid', fgColor='FFFF00')
mo['C3'] = '<- number of boards to order for (yellow cell is the input)'
mo['C3'].font = Font(name=F, size=9, italic=True)
OH = 5
RED = Font(name=F, size=9, bold=True, color='9C0006')
header(mo, OH, ['Mouser Part Number', 'Quantity', 'Refs', 'Order part', 'Mouser status ' + MOUSER_DATE, 'EUR each', 'EUR line'],
       [24, 10, 16, 50, 46, 10, 10])
rng = lambda col: 'BOM!$%s$%d:$%s$%d' % (col, H + 1, col, last)
qty = lambda cell, src: '=SUMIFS(%s,%s,%s,%s,"Yes",%s,"%s")*\'Mouser order\'!$B$3' % (rng('B'), rng('N'), cell, rng('F'), rng('G'), src)
order = [l for l in LINES if l[2] == 'Mouser']
for i, (row, mz, _, _) in enumerate(order):
    r = OH + 1 + i
    for c, v in enumerate((mz[1], qty('A%d' % r, 'Mouser'), row[0], mz[0], mz[2], mz[3], '=B%d*F%d' % (r, r)), 1):
        mo.cell(r, c, v)
    style_row(mo, r, 7)
    mo.cell(r, 6).number_format = '0.000'
    mo.cell(r, 7).number_format = '0.00'
    if not mz[2].startswith('In stock'):
        mo.cell(r, 5).font = RED
n = OH + len(order) + 1
mo.cell(n, 4, 'Total, without VAT and shipping').font = Font(name=F, size=9, bold=True)
mo.cell(n, 7, '=SUM(G%d:G%d)' % (OH + 1, n - 1)).font = Font(name=F, size=9, bold=True)
mo.cell(n, 7).number_format = '0.00'
notes = [('U1 ADR1001AEZ is not on this list: ' + MOUSER['U1'][2], RED),
         ('R5 and R6 (VPG foil pair) come from DigiKey, see the DigiKey order sheet. If you use the TNPU fallback pair instead, add 71-TNPU08051K00AWEN and 71-TNPU080520K0AWEN.',
          Font(name=F, size=9)),
         ('C4 and C14 are ordered because kit parts are often below 50 V. Skip them only if your kit has X7R 50 V: 2.2 uF 0805 (C4), 4.7 uF 1206 (C14).',
          Font(name=F, size=9)),
         ('R12 (8.66 k) is ordered because it is not an E24 value.', Font(name=F, size=9)),
         ('Also not on this list: U2 (own stock), kit parts (see the Kit parts sheet), H1/H2, PCB, covers, M2 screws and nuts.', Font(name=F, size=9))]
for k, (t, f) in enumerate(notes):
    c = mo.cell(n + 2 + k, 1, t)
    c.font = f
    c.alignment = Alignment(wrap_text=True, vertical='top')
    mo.merge_cells(start_row=n + 2 + k, start_column=1, end_row=n + 2 + k, end_column=7)
    mo.row_dimensions[n + 2 + k].height = 28 if len(t) > 170 else 14
mo.freeze_panes = 'A%d' % (OH + 1)

kt = wb.create_sheet('Kit parts')
kt['A1'] = 'Parts from generic resistor and capacitor kits, rev 0.7'
kt['A1'].font = Font(name=F, size=13, bold=True)
kt['A2'] = ('Check the kit part against "Must be" before fitting it. If it does not meet it, or the kit has no such value, order the fallback part. '
            'Do not use Y5V or Z5U. Quantities follow the number of boards on the Mouser order sheet.')
kt['A2'].font = Font(name=F, size=9, italic=True)
kt['A2'].alignment = Alignment(wrap_text=True, vertical='top')
kt.merge_cells('A2:H2')
kt.row_dimensions[2].height = 28
header(kt, 4, ['Refs', 'Quantity', 'Value', 'Must be', 'Fallback part', 'Fallback Mouser no.', 'Mouser status ' + MOUSER_DATE, 'EUR each'],
       [20, 10, 9, 62, 42, 24, 24, 10])
kits = sorted((l for l in LINES if l[2] == 'Kit'), key=lambda l: l[0][0][0] != 'R')
for i, (row, mz, _, g) in enumerate(kits):
    r = 5 + i
    need = [KIT[x[0]] for x in g]
    need = need[0] if len(set(need)) == 1 else '\n'.join('%s: %s' % (x[0], KIT[x[0]]) for x in g)
    for c, v in enumerate((row[0], qty('F%d' % r, 'Kit'), row[2], need, mz[0], mz[1], mz[2], mz[3]), 1):
        kt.cell(r, c, v)
    style_row(kt, r, 8)
    kt.row_dimensions[r].height = 13 * (need.count('\n') + 1 + (1 if 'measure' in need else 0))
    kt.cell(r, 8).number_format = '0.000'
kt.freeze_panes = 'A5'
dk = wb.create_sheet('DigiKey order')
dk['A1'] = 'DigiKey order list: everything to buy from one shop, rev 0.7'
dk['A1'].font = Font(name=F, size=13, bold=True)
dk['A2'] = ('Alternative to the Mouser order sheet, with U1 included. Availability and prices are from a digikey.it cart of ' + DK_DATE + ', without VAT and '
            'shipping; amber prices are estimates. "Needed" follows the number of boards on the Mouser order sheet; "Order" rounds cheap parts up to 5 or 10. '
            'For import: doc/3456-ADR1001_DigiKey_rev0.7.csv (one board).')
dk['A2'].font = Font(name=F, size=9, italic=True)
dk['A2'].alignment = Alignment(wrap_text=True, vertical='top')
dk.merge_cells('A2:I2')
dk.row_dimensions[2].height = 40
header(dk, 4, ['Manufacturer part number', 'Needed', 'Order', 'Refs', 'Maker', 'DigiKey no.', 'EUR each', 'EUR line', 'Note'],
       [26, 8, 8, 9, 19, 30, 10, 10, 70])
buy = [l for l in LINES if l[2] in ('Other shop', 'Mouser')]
assert {l[0][0] for l in buy} == set(DIGIKEY), 'DigiKey list does not match the parts to buy'
upload = {}
for i, (row, _, _, _) in enumerate(buy):
    d, r = DIGIKEY[row[0]], 5 + i
    up = upload.setdefault(d[0], [0, [], d[1], d[2]])           # one line per part number
    up[0] += max(row[1], d[3])
    up[1].append(row[0].replace(', ', ' '))
    k = H + 1 + [l[0][0] for l in LINES].index(row[0])
    for c, v in enumerate((d[0], '=BOM!$B$%d*\'Mouser order\'!$B$3' % k, '=MAX(B%d,%d)' % (r, d[3]) if d[3] > 1 else '=B%d' % r,
                           row[0], d[1], d[2], d[4], '=C%d*G%d' % (r, r), d[6]), 1):
        dk.cell(r, c, v)
    style_row(dk, r, 9)
    dk.cell(r, 1).number_format = '@'
    dk.cell(r, 7).number_format = '0.000'
    dk.cell(r, 8).number_format = '0.00'
    if d[5]:
        dk.cell(r, 7).fill = FILL['IMPORTANT']
    dk.row_dimensions[r].height = 13 * max(1, -(-len(d[6]) // 62))
n = 5 + len(buy)
for t, f in (('Total, without VAT and shipping', '=SUM(H5:H%d)' % (n - 1)), ('of which U1', '=H5')):
    dk.cell(n, 6, t).font = Font(name=F, size=9, bold=True)
    dk.cell(n, 8, f).font = Font(name=F, size=9, bold=True)
    dk.cell(n, 8).number_format = '0.00'
    n += 1
assert buy[0][0][0] == 'U1'
dk.freeze_panes = 'A5'
with open(os.path.join(PROJ, 'doc', '3456-ADR1001_DigiKey_rev0.7.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['DigiKey Part Number', 'Manufacturer Part Number', 'Manufacturer Name', 'Quantity', 'Customer Reference'])
    for pn, (q, refs, maker, dkn) in upload.items():
        w.writerow([dkn, pn, maker, q, ' '.join(refs)])
for sh in (mo, kt, dk):
    sh.page_setup.orientation = 'landscape'
    sh.page_setup.fitToWidth = 1
    sh.page_setup.fitToHeight = 0
    sh.sheet_properties.pageSetUpPr.fitToPage = True

rv = wb.create_sheet('Design review')
rv['A1'] = 'Design review rev 0.7: datasheet and forum recommendations, and the reviews of 2026-12-26 and 27 (#19-#23)'
rv['A1'].font = Font(name=F, size=13, bold=True)
rv['A2'] = 'Severity: HIGH = fix before ordering; MEDIUM = should fix; LOW = minor; OK = checked, no change; INFO = handling or follow-up.'
rv['A2'].font = Font(name=F, size=9, italic=True)
names = ['#', 'Severity', 'Topic', 'Finding', 'Evidence', 'Recommendation']
header(rv, 4, names, [4, 9, 22, 60, 55, 55])
for i, row in enumerate(REVIEW):
    r = 5 + i
    for c, v in enumerate(row, 1):
        rv.cell(r, c, v)
    style_row(rv, r, len(names))
    rv.cell(r, 2).fill = SEV[row[1]]
    rv.cell(r, 2).font = Font(name=F, size=9, bold=True)
rv.freeze_panes = 'C5'
rv.page_setup.orientation = 'landscape'
rv.sheet_properties.pageSetUpPr.fitToPage = True
rv.page_setup.fitToHeight = 0

so = wb.create_sheet('Sources')
so['A1'] = 'Sources'
so['A1'].font = Font(name=F, size=13, bold=True)
header(so, 3, ['Source', 'URL', 'Note'], [60, 80, 40])
for i, (a, b, c) in enumerate(SOURCES):
    r = 4 + i
    so.cell(r, 1, a); so.cell(r, 2, b); so.cell(r, 3, c)
    style_row(so, r, 3)
    so.cell(r, 2).hyperlink = b
    so.cell(r, 2).font = Font(name=F, size=9, color='0563C1', underline='single')
n = 4 + len(SOURCES) + 1
so.cell(n, 1, 'Forum numbers are hobbyist measurements, mostly on early samples; datasheet values take precedence. '
              'Suggested part numbers are examples: check stock and the exact ordering code before buying.').font = Font(name=F, size=9, italic=True)

wb.save(OUT)
print('wrote', OUT)
