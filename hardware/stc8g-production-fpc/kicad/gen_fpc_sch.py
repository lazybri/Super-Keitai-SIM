#!/usr/bin/env python3
"""Generate a simple KiCad 9/10 schematic for the STC8G production FPC.
Symbols are embedded; pins are connected with short wires + local labels."""
import uuid, os

NS = uuid.UUID('5a1f3c2e-1b7d-4e8a-9c6f-0a1b2c3d4e5f')
def U(n): return str(uuid.uuid5(NS, n))

ROOT = U('root')
PROJECT = 'stc8g_fpc'

# pin data: number, name, x, y, angle, net
U1_PINS = [
    ('1','P5.4',-10.16, 5.08,0,'CLK'),
    ('2','VCC', -10.16, 2.54,0,'VCC'),
    ('3','P5.5',-10.16, 0.0,0,'DATA_U'),
    ('4','GND', -10.16,-2.54,0,'GND'),
    ('5','P3.0', 10.16,-2.54,180,'ISP_RX'),
    ('6','P3.1', 10.16, 0.0,180,'ISP_TX'),
    ('7','P3.2', 10.16, 2.54,180,'DATA'),
    ('8','P3.3', 10.16, 5.08,180,'RST'),
    ('9','EP',   0.0,-10.16,90,'GND'),
]
U2_NAMES = ['GND','VCC','RST','CLK','NET9','NET5','DATA','VPP',
            'GND','VCC','RST_U','CLK','DATA_U','VPP_U','GND']
U2_NETS  = ['GND','VCC','RST','CLK','ISP_RX','ISP_TX','DATA','VPP',
            'GND','VCC','RST','CLK','DATA_U','VPP','GND']
U2_PINS = []
for i,(nm,net) in enumerate(zip(U2_NAMES,U2_NETS), start=1):
    if i <= 8:
        x,y,a = -12.7, 7.62 - (i-1)*2.54, 0
    else:
        x,y,a = 12.7, 7.62 - (i-9)*2.54, 180
    U2_PINS.append((str(i),nm,x,y,a,net))

def pin_sexpr(p):
    num,nm,x,y,a,net = p
    return (f'        (pin passive line (at {x} {y} {a}) (length 2.54)\n'
            f'          (name "{nm}" (effects (font (size 1.27 1.27))))\n'
            f'          (number "{num}" (effects (font (size 1.27 1.27))))\n'
            f'        )')

def rect(x1,y1,x2,y2):
    return (f'        (rectangle (start {x1} {y1}) (end {x2} {y2})\n'
            f'          (stroke (width 0.254) (type default)) (fill (type background))\n'
            f'        )')

def symbol_def(lib, name, ref_prefix, value, pins, half_w, half_h):
    out=[]
    out.append(f'    (symbol "{lib}:{name}"')
    out.append('      (pin_names (offset 0.254))')
    out.append('      (exclude_from_sim no) (in_bom yes) (on_board yes)')
    out.append(f'      (property "Reference" "{ref_prefix}" (at 0 {half_h+2.54} 0) (effects (font (size 1.27 1.27))))')
    out.append(f'      (property "Value" "{value}" (at 0 {-half_h-2.54} 0) (effects (font (size 1.27 1.27))))')
    out.append(f'      (symbol "{name}_0_1"')
    out.append(rect(-half_w, half_h, half_w, -half_h))
    out.append('      )')
    out.append(f'      (symbol "{name}_1_1"')
    for p in pins: out.append(pin_sexpr(p))
    out.append('      )')
    out.append('    )')
    return '\n'.join(out)

def inst(lib, name, ref, value, x, y, pins, footprint=''):
    out=[]
    out.append('  (symbol')
    out.append(f'    (lib_id "{lib}:{name}")')
    out.append(f'    (at {x} {y} 0)')
    out.append('    (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)')
    out.append(f'    (uuid "{U(ref+"inst")}")')
    out.append(f'    (property "Reference" "{ref}" (at {x} {y-12.7} 0) (effects (font (size 1.27 1.27)) (justify left)))')
    out.append(f'    (property "Value" "{value}" (at {x} {y+12.7} 0) (effects (font (size 1.27 1.27)) (justify left)))')
    out.append(f'    (property "Footprint" "{footprint}" (at {x} {y} 0) (effects (font (size 0.762 0.762)) (hide yes)))')
    for p in pins:
        out.append(f'    (pin "{p[0]}" (uuid "{U(ref+"pin"+p[0])}"))')
    out.append('    (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT, ROOT, ref))
    out.append('  )')
    return '\n'.join(out)

def pin_label(p, ix, iy):
    num,nm,px,py,a,net = p
    # pin connection point in schematic coordinates (y down)
    ax, ay = ix + px, iy - py
    # stub outward: left pins go left, right pins go right, bottom pin goes down
    if a == 0: dx, dy = -2.54, 0
    elif a == 180: dx, dy = 2.54, 0
    elif a == 90: dx, dy = 0, 2.54
    else: dx, dy = 0, -2.54
    ex, ey = ax + dx, ay + dy
    w = (f'  (wire (pts (xy {ax:.3f} {ay:.3f}) (xy {ex:.3f} {ey:.3f}))\n'
         f'    (stroke (width 0) (type solid)) (uuid "{U("w"+net+str(ax)+str(ay))}"))')
    l = (f'  (label "{net}" (at {ex:.3f} {ey:.3f} 0)\n'
         f'    (effects (font (size 1.27 1.27)) (justify {"right" if dx<0 else "left"} bottom))\n'
         f'    (uuid "{U("l"+net+str(ex)+str(ey))}"))')
    return w+'\n'+l

def main():
    here=os.path.dirname(os.path.abspath(__file__))
    out=[]
    out.append('(kicad_sch')
    out.append('  (version 20250114)')
    out.append('  (generator "eeschema") (generator_version "9.0")')
    out.append(f'  (uuid "{ROOT}")')
    out.append('  (paper "A4")')
    out.append('  (lib_symbols')
    out.append(symbol_def('stc8g_fpc','STC8G_DFN8','U','STC8G1K17A',U1_PINS,10.16,10.16))
    out.append(symbol_def('stc8g_fpc','SIM2','U','SIM2',U2_PINS,15.24,12.7))
    out.append('  )')
    out.append(inst('stc8g_fpc','STC8G_DFN8','U1','STC8G1K17A',80,80,U1_PINS,'Package_DFN_QFN:DFN-8-1EP_3x3mm_P0.65mm_EP1.7x2.05mm'))
    out.append(inst('stc8g_fpc','SIM2','U2','SIM2',150,80,U2_PINS,''))
    for p in U1_PINS: out.append(pin_label(p,80,80))
    for p in U2_PINS: out.append(pin_label(p,150,80))
    out.append('  (sheet_instances (path "/" (page "1")))')
    out.append(')')
    text='\n'.join(out)+'\n'
    with open(os.path.join(here,'stc8g_fpc.kicad_sch'),'w',encoding='utf-8') as f: f.write(text)
    # paren check
    d=0; ins=False; esc=False
    for ch in text:
        if ins:
            if esc: esc=False
            elif ch=='\\': esc=True
            elif ch=='"': ins=False
        else:
            if ch=='"': ins=True
            elif ch=='(': d+=1
            elif ch==')':
                d-=1
                if d<0: raise SystemExit('unbalanced')
    if d or ins: raise SystemExit(f'unbalanced {d} {ins}')
    print('wrote stc8g_fpc.kicad_sch', len(text))

if __name__=='__main__': main()
