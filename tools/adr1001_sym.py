"""ADR1001 (20-terminal LCC, E-20-1) schematic symbol, KiCad 9 format."""

FONT = '(effects (font (size 1.27 1.27)))'
HFONT = '(effects (font (size 1.27 1.27)) (hide yes))'

# (number, name, electrical type, x, y, angle)
L, R, T, B = -22.86, 22.86, 22.86, -22.86
PINS = [
    # top edge: supplies and buffer input
    ('19', 'VIN', 'power_in', -12.7, T, 270),
    ('18', 'HTR_IN', 'power_in', -7.62, T, 270),
    ('17', 'HTR_ILIM', 'passive', -2.54, T, 270),
    ('16', 'HTR_GND', 'power_in', 2.54, T, 270),
    ('11', 'BUF_INP', 'input', 7.62, T, 270),
    # left edge
    ('20', 'PWRGD', 'open_collector', L, 10.16, 0),
    ('2', 'NC/TCHIP', 'passive', L, 5.08, 0),
    ('3', 'TSET', 'passive', L, -2.54, 0),
    ('1', 'ISET', 'passive', L, -10.16, 0),
    # right edge (BUF_F drives the meter reference ground in this design)
    ('4', 'REF6P6_F', 'passive', R, 12.7, 180),
    ('5', 'REF6P6_S', 'input', R, 10.16, 180),
    ('6', 'VDIN', 'input', R, 7.62, 180),
    ('10', 'VDOUT', 'passive', R, 2.54, 180),
    ('12', 'BUF_F', 'power_out', R, 0, 180),
    ('9', 'BUF_S', 'input', R, -7.62, 180),
    ('7', 'INV2', 'passive', R, -12.7, 180),
    ('8', 'INV1', 'passive', R, -15.24, 180),
    # bottom edge: grounds
    ('14', 'REF_GND', 'passive', -2.54, B, 90),
    ('15', 'REF_GND', 'passive', 0, B, 90),
    ('13', 'BUF_GND', 'passive', 5.08, B, 90),
]


def symbol_text(name='ADR1001'):
    pins = '\n'.join(
        f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name "{n}" {FONT}) (number "{num}" {FONT}))'
        for num, n, t, x, y, a in PINS)
    return f'''(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
 (property "Value" "ADR1001AEZ" (at 0 0 0) (effects (font (size 1.27 1.27))))
 (property "Footprint" "3456-ADR1001:ADR1001_E-20-1" (at 0 0 0) {HFONT})
 (property "Datasheet" "https://www.analog.com/media/en/technical-documentation/data-sheets/adr1001.pdf" (at 0 0 0) {HFONT})
 (property "Description" "Oven-controlled buried-zener reference, 6.6 V core, divider and buffer, LCC-20" (at 0 0 0) {HFONT})
 (symbol "{name}_0_1" (rectangle (start -20.32 20.32) (end 20.32 -20.32) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "{name}_1_1"
{pins})
 (embedded_fonts no))'''


def library_text():
    return ('(kicad_symbol_lib (version 20241209) (generator "gen_sch") (generator_version "9.0")\n'
            + symbol_text() + ')\n')
