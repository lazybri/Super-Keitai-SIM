#!/usr/bin/env python3
"""Traditional wired schematic for the STC8G single-slot test board.
Components sit in a row with pins on the bottom; each net is a horizontal
rail below with vertical taps and junctions."""
import uuid, os
NS=uuid.UUID('a1b2c3d4-0000-4000-8000-000000000001')
def U(n): return str(uuid.uuid5(NS,n))
ROOT=U('root'); PROJECT='stc8g_test'

# (ref, value, [ (pin, name, net), ... ])
COMPONENTS=[
 ('J1','Phone FPC 6P',[('1','GND','GND'),('2','NC',None),('3','IO','PHONE_IO'),
    ('4','CLK','CLK'),('5','RST','PHONE_RST'),('6','VCC','VCC'),
    ('7','GND','GND'),('8','GND','GND')]),
 ('U1','STC8G1K17A',[('1','P5.4','CLK'),('2','VCC','VCC'),('3','P5.5','CARD_IO'),
    ('4','GND','GND'),('5','P3.0','P3_0'),('6','P3.1','P3_1'),
    ('7','P3.2','PHONE_IO'),('8','P3.3','PHONE_RST'),('9','EP','GND')]),
 ('U3','USER SIM',[('1','VCC','VCC'),('2','RST','PHONE_RST'),('3','CLK','CLK'),
    ('4','GND','GND'),('5','VPP',None),('6','I/O','CARD_IO'),
    ('7','GND','GND'),('8','GND','GND'),('9','GND','GND'),('10','GND','GND')]),
 ('J2','V G C D K',[('1','V','VCC'),('2','G','GND'),('3','C','CLK'),
    ('4','D','P3_0'),('5','K','P3_1')]),
 ('C1','100nF',[('1','1','VCC'),('2','2','GND')]),
 ('C2','100nF',[('1','1','VCC'),('2','2','GND')]),
]
NETS=['VCC','GND','CLK','PHONE_IO','PHONE_RST','CARD_IO','P3_0','P3_1']

def sym(name, value, pins, w):
    h=12.7
    out=[f'    (symbol "{name}"','      (pin_names (offset 0.254)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'      (property "Reference" "U" (at {-w/2} {h/2+2.54} 0) (effects (font (size 1.27 1.27)) (justify left)))',
         f'      (property "Value" "{value}" (at {-w/2} {-h/2-7.62} 0) (effects (font (size 1.27 1.27)) (justify left)))',
         f'      (symbol "{name.split(":")[-1]}_0_1"',
         f'        (rectangle (start {-w/2} {h/2}) (end {w/2} {-h/2}) (stroke (width 0.254) (type default)) (fill (type background)))',
         '      )',f'      (symbol "{name.split(":")[-1]}_1_1"']
    for i,(num,nm,net) in enumerate(pins):
        px=(i-(len(pins)-1)/2)*2.54
        out.append(f'        (pin passive line (at {px:.3f} {-h/2-2.54:.3f} 90) (length 2.54) (name "{nm}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
    out += ['      )','    )']
    return '\n'.join(out)

def inst(name, ref, value, x, y, pins, w):
    out=['  (symbol',f'    (lib_id "{name}")',f'    (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)',
         f'    (uuid "{U(ref+"i")}")',
         f'    (property "Reference" "{ref}" (at {x-w/2} {y+9} 0) (effects (font (size 1.27 1.27)) (justify left)))',
         f'    (property "Value" "{value}" (at {x-w/2} {y+15} 0) (effects (font (size 1.27 1.27)) (justify left)))',
         f'    (property "Footprint" "" (at {x} {y} 0) (effects (font (size 0.762 0.762)) (hide yes)))']
    for p in pins: out.append(f'    (pin "{p[0]}" (uuid "{U(ref+"p"+p[0])}"))')
    out.append('    (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))'%(PROJECT,ROOT,ref))
    out.append('  )')
    pts=[]
    for i,(num,nm,net) in enumerate(pins):
        px=(i-(len(pins)-1)/2)*2.54
        ax=x+px; ay=y-(-12.7/2-2.54)
        pts.append((num,nm,net,ax,ay))
    return '\n'.join(out), pts

def main():
    here=os.path.dirname(os.path.abspath(__file__)); out=[]
    out += ['(kicad_sch','  (version 20250114)','  (generator "eeschema") (generator_version "9.0")',
            f'  (uuid "{ROOT}")','  (paper "A4")','  (lib_symbols']
    xpos=[30,80,135,185,210,230]
    allpts={n:[] for n in NETS}
    nc=[]
    libs=[]
    for (ref,val,pins),x in zip(COMPONENTS,xpos):
        w=max(12.7,len(pins)*2.54+5.08)
        libs.append(sym('stc8g_test:'+ref,val,pins,w))
        s,pts=inst('stc8g_test:'+ref,ref,val,x,60,pins,w)
        out.append(s)
        for num,nm,net,ax,ay in pts:
            if net is None: nc.append((ax,ay))
            else: allpts[net].append((ax,ay))
    i=out.index('  (lib_symbols')+1
    out[i:i]=libs+['  )']
    # rails below the components, one per net
    rail_y={net:85+i*4.0 for i,net in enumerate(NETS)}
    for net in NETS:
        pts=allpts[net]
        if not pts: continue
        y=rail_y[net]
        xs=[p[0] for p in pts]
        # taps
        for ax,ay in pts:
            out.append(f'  (wire (pts (xy {ax:.3f} {ay:.3f}) (xy {ax:.3f} {y:.3f})) (stroke (width 0) (type solid)) (uuid "{U("t"+net+str(ax))}"))')
        # rail
        out.append(f'  (wire (pts (xy {min(xs):.3f} {y:.3f}) (xy {max(xs):.3f} {y:.3f})) (stroke (width 0) (type solid)) (uuid "{U("r"+net)}"))')
        # junctions at interior taps
        for ax in sorted(set(xs)):
            if min(xs) < ax < max(xs):
                out.append(f'  (junction (at {ax:.3f} {y:.3f}) (diameter 0) (color 0 0 0 0) (uuid "{U("j"+net+str(ax))}"))')
        # net label on the rail start
        out.append(f'  (label "{net}" (at {min(xs):.3f} {y:.3f} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{U("l"+net)}"))')
    for ax,ay in nc:
        out.append(f'  (no_connect (at {ax:.3f} {ay:.3f}) (uuid "{U("nc"+str(ax))}"))')
    out.append('  (sheet_instances (path "/" (page "1")))'); out.append(')')
    text='\n'.join(out)+'\n'
    open(os.path.join(here,'stc8g_test.kicad_sch'),'w',encoding='utf-8').write(text)
    d=0; ins=False; esc=False
    for ch in text:
        if ins:
            if esc: esc=False
            elif ch=='\\': esc=True
            elif ch=='"': ins=False
        else:
            if ch=='"': ins=True
            elif ch=='(': d+=1
            elif ch==')': d-=1
            if d<0: raise SystemExit('unbalanced')
    if d or ins: raise SystemExit(f'unbalanced {d} {ins}')
    print('wrote wired schematic',len(text))

if __name__=='__main__': main()
