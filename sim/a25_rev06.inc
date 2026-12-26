* ---- A25 replacement rev 0.6 (= a25_rev05.inc with the values on the board: R5 1.00k, R8 909, R13 1.1k, U2 ADA4523-1, D3; chip supply ramps with trv) ----
* MODEL WORKAROUND: the ADI ADR1001 model only works with its grounds at SPICE node 0 (EZ thread 597589 and own tests),
* so node 0 = ZGND (REF_GND/BUF_GND) and the meter reference ground REFGND = node RG (floats, held by the buffer).
* Report voltages relative to RG.  Heater ground: the model needs HTR_GND = node 0, so its current is sensed (VHG) and
* moved to the -15 V rail by F1 - it does not flow in the ZGND network, as on the real board (heater sees 22 V, not 30 V).
.lib ADR1001.sub
.lib ADA4523-1.sub
V15  P15 RG PWL(0 0 {tdp+1n} 0 {tdp+tr} 15 {tstep1} 15 {tstep1+1u} {15+dvp})
V15N N15 RG PWL(0 0 {tdn+1n} 0 {tdn+trn} -15 {tstep2} -15 {tstep2+1u} {-15+dvn})
V18N N18 RG PWL(0 0 {tdn+1n} 0 {tdn+trn} -18)
* U1 ports: ISET TSET REF6P6_F REF6P6_S VDIN INV2 INV1 BUF_S VDOUT BUF_INP BUF_F BUF_GND REF_GND HTR_GND HTR_ILIM HTR_IN VIN PWRGD TCHIP
* 2nd workaround: the model buffer also fails when VIN/HTR_IN are tied to BUF_F through ideal sources (upside-down use).
* The chip pins VINC/HTRC are fed from ZGND-referenced ideal sources at the real operating voltages; F2/F3 copy those
* currents into the real network (+15 V -> R13 -> VIN node -> ZGND; heater +15 V -> -15 V), so all KCL in the
* ZGND/REFGND network is as on the board. Lost: VIN/HTR_IN line ripple seen by the chip (filtered by R13/C4, PSRR ~ppm/V).
XU1 ISET TSET REF6P6 REF6P6 REF6P6 INV2 INV1 FB VDOUT BUF_INP RG 0 0 HGN HTR_ILIM HTRC VINC PWRGD TCHIP ADR1001
VVC VINC 0 PWL(0 0 {tdv+1n} 0 {tdv+trv} {vinz})
* rev 0.5: chip VIN current drawn from the real VIN node only once it is up (>= 9 V), so a 1k feed is not
* pulled negative at power-up by an ideal current sink
B2  VIN 0 I=-I(VVC)*limit(V(VIN)/9, 0, 1)
VHC HTRC 0 PWL(0 0 {tdv+1n} 0 {tdv+trv} {vhz})
VHG HGN 0 0
F3  P15 N15 VHG 1
R1  ISET 0 100
RTS TSET 0 1G
RI1 INV1 0 1G
RI2 INV2 0 1G
RTC TCHIP 0 1G
R2  HTR_ILIM HGN 10
R7  REF6P6 BUF_INP 1m
R5  RG FB 1.00k
R6  FB 0 20.0k
C1  RG FB {c1}
C2  RG 0 {c2}
R8  0 N15 {r8}
R13 P15 VIN {r13}
C4  VIN 0 {c4}
C4B VIN RG {c4b}
* optional clamp ZGND -> REFGND (Schottky), area 1 or ~0
DCL 0 RG DSCH {dcl}
.model DSCH D(IS=1e-7 N=1.05 RS=2 CJO=10p)
R9  P15 LEDA 39k
D1  LEDA PWRGD LED
.model LED D(IS=1e-20 N=1.8 RS=10)
* error amp U2 (In+ In- V+ V- OUT), supplies PGND(=RG) / -18 V
R10 0 EA_P 1k
C9  EA_P 0 {c9}
XU2 U2_SD TAP EA_P N18 EA_OUT RG U2_SDCOM ADA4523-1
* D3 BZX384-B8V2: cathode REFGND, anode ZGND
D3  0 RG DZ82 {d3}
.model DZ82 D(IS=1e-14 BV=8.2 IBV=5m RS=5)
C10 EA_OUT TAP {c10}
R11 EA_OUT Q501B {r11}
* A20 side (approximate): Q501 PNP follower -> -12Va, load, divider tap Thevenin (45k / 59.6k to REFGND)
* from schematic 5B: Q501 PNP follower, collector via R512 390R to -18 V, C506 0.1u collector to ground,
* CR503 9.09 V zener emitter-collector protection, CR502 clamp -12Va to ground
Q501 QC Q501B M12VA QP
R512 QC N18 390
C506 QC RG 100n
DZ503 QC M12VA DZ9
D502 M12VA RG DSI
.model DZ9 D(IS=1e-14 BV=9.09 IBV=1m RS=10)
.model DSI D(IS=2.5e-9 N=1.75 RS=0.5 CJO=2p)
RLD M12VA RG 4k
IM12 RG M12VA PWL(0 0 {tstep4} 0 {tstep4+1u} {dim})
CLD M12VA RG {cld}
RDT M12VA TAP 45k
RDB TAP RG 59.6k
.model QP PNP(BF=150 IS=1e-14 VAF=80 CJC=8p CJE=20p TF=0.5n RB=50)
* test current injected into ZGND (from REFGND)
ITZ RG 0 PWL(0 0 {tstep3} 0 {tstep3+1u} {dit})
