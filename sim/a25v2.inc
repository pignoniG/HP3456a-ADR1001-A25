* ---- A25 replacement v2: ADR1001 upside down, with start-up protection ----
* Model workaround (EZ thread 597589 + own tests): ADR1001 model grounds must be at SPICE node 0 and HTR_GND = REF_GND,
* so node 0 = ZGND, meter REFGND = node RG. The heater current (P15 -> HTR_IN ... HTR_GND) is sensed by VHG and moved by
* F1 from ZGND to the -15 V rail, as on the board (where HTR_GND = -15 V). Heater sees 22 V instead of 30 V.
.lib ADR1001.sub
.lib ADA4522-1.sub
V15  P15 RG PWL(0 0 {tdp+1n} 0 {tdp+tr} 15 {tstep1} 15 {tstep1+1u} {15+dvp})
V15N N15 RG PWL(0 0 {tdn+1n} 0 {tdn+trn} -15 {tstep2} -15 {tstep2+1u} {-15+dvn})
V18N N18 RG PWL(0 0 {td18+1n} 0 {td18+trn} -18)
* U1 ports: ISET TSET REF6P6_F REF6P6_S VDIN INV2 INV1 BUF_S VDOUT BUF_INP BUF_F BUF_GND REF_GND HTR_GND HTR_ILIM HTR_IN VIN PWRGD TCHIP
XU1 ISET TSET REF6P6 REF6P6 REF6P6 INV2 INV1 FB VDOUT BUF_INP RG 0 0 HGN HTR_ILIM P15 VIN PWRGD TCHIP ADR1001
VHG HGN 0 0
F1  0 N15 VHG 1
R1  ISET 0 102
RTS TSET 0 1G
RI1 INV1 0 1G
RI2 INV2 0 1G
RTC TCHIP 0 1G
R2  HTR_ILIM HGN 10
R7  REF6P6 BUF_INP 1m
R5  RG FB 1.10k
R6  FB 0 20.0k
C1  RG FB {c1}
C2  RG 0 {c2}
R8  0 N15 {r8}
* VIN feed: +15 -> [gate Q3, bypassed by RBYP when gate=off] -> VSW -> R13 -> VIN; C4A VIN-ZGND, C4B VIN-REFGND
Q3  VSW QB P15 QPG
RBE P15 QB 47k
RB  QB QZ 22k
DZ  N15 QZ DZ24
RBYP P15 VSW {rbyp}
.model QPG PNP(BF=200 IS=2e-14 VAF=80 CJC=5p CJE=10p)
.model DZ24 D(IS=1e-14 BV=24 IBV=1m RS=20)
R13 VSW VIN 47
C4A VIN 0 {c4a}
C4B VIN RG {c4b}
* clamp ZGND -> REFGND (Schottky), dcl = area (1e-9 = absent)
DCL 0 RG DSCH {dcl}
.model DSCH D(IS=1e-7 N=1.05 RS=2 CJO=10p)
R9  VIN LEDA 39k
D1  LEDA PWRGD LED
.model LED D(IS=1e-20 N=1.8 RS=10)
* error amp U2 (In+ In- V+ V- OUT), supplies PGND(=RG) / -18 V
R10 0 EA_P 1k
C9  EA_P 0 {c9}
XU2 EA_P TAP RG N18 EA_OUT ADA4522-1
C10 EA_OUT TAP {c10}
R11 EA_OUT Q501B {r11}
* A20 side (approximate): Q501 PNP follower -> -12Va, load, divider tap Thevenin (45k / 59.6k)
Q501 M12VA Q501B N18 QP
RLD M12VA RG 4k
CLD M12VA RG {cld}
RDT M12VA TAP 45k
RDB TAP RG 59.6k
.model QP PNP(BF=150 IS=1e-14 VAF=80 CJC=8p CJE=20p TF=0.5n RB=50)
* test current injected from REFGND into ZGND
ITZ RG 0 PWL(0 0 {tstep3} 0 {tstep3+1u} {dit})
