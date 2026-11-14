#!/usr/bin/env python3
"""Simple schematic for the C8051 single-slot test board (labels connect pins)."""
import uuid, os
NS=uuid.UUID('c8051f30-0000-4000-8000-000000000001')
def U(n): return str(uuid.uuid5(NS,n))
ROOT=U('root'); PROJECT='c8051_single_slot'

# pins: num,name,x,y,angle,net
U1=[('1','P0.0',-10.16,5.08,0,'PHONE_IO'),('2','P0.1',-10.16,2.54,0,'PHONE_RST'),
    ('3','VDD',-10.16,0,0,'VCC'),('4','P0.2',-10.16,-2.54,0,'CLK'),
    ('5','P0.3',-10.16,-5.08,0,None),('6','P0.4',10.16,-5.08,180,None),
    ('7','P0.5',10.16,-2.54,180,'CARD_IO'),('8','RST/C2CK',10.16,0,180,'C2CK'),
    ('9','P0.6',10.16,2.54,180,'RST_GSM'),('10','P0.7/C2D',10.16,5.08,180,'C2D'),
    ('11','GND',0,-10.16,90,'GND')]
J1=[('1','GND',-8.89,5.08,0,'GND'),('2','NC',-8.89,2.54,0,None),
    ('3','IO',-8.89,0,0,'PHONE_IO'),('4','CLK',-8.89,-2.54,0,'CLK'),
    ('5','RST',-8.89,-5.08,0,'PHONE_RST'),('6','VCC',8.89,5.08,180,'VCC_PHONE'),
    ('7','GND',8.89,2.54,180,'GND'),('8','GND',8.89,0,180,'GND')]
J2=[('1','V',-6.35,6.35,270,'VCC'),('2','G',-3.81,6.35,270,'GND'),('3','C',-1.27,6.35,270,'CLK'),
    ('4','D',1.27,6.35,270,'C2D'),('5','K',3.81,6.35,270,'C2CK')]
U3=[('1','VCC',-10.16,5.08,0,'VCC'),('2','RST',-10.16,2.54,0,'RST_GSM'),
    ('3','CLK',-10.16,0,0,'CLK'),('4','GND',-10.16,-2.54,0,'GND'),
    ('5','VPP',-10.16,-5.08,0,None),('6','I/O',10.16,-5.08,180,'CARD_IO'),
    ('7','GND',10.16,-2.54,180,'GND'),('8','GND',10.16,0,180,'GND'),
    ('9','GND',10.16,2.54,180,'GND'),('10','GND',10.16,5.08,180,'GND')]
P2=[('1','1',-2.54,0,0,None),('2','2',2.54,0,180,None)]
P1=[('1','1',0,0,90,None)]

def sym(name,val,pins,w=10.16,h=10.16):
    out=[f'    (symbol "{name}"', '      (pin_names (offset 0.254)) (exclude_from_sim no) (in_bom yes) (on_board yes)']
    out.append(f'      (property "Reference" "U" (at 0 {h+2.54} 0) (effects (font (size 1.27 1.27))))')
    out.append(f'      (property "Value" "{val}" (at 0 {-h-2.54} 0) (effects (font (size 1.27 1.27))))')
    out.append(f'      (symbol "{name.split(":")[-1]}_0_1"')
    out.append(f'        (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background)))')
    out.append('      )')
    out.append(f'      (symbol "{name.split(":")[-1]}_1_1"')
    for num,nm,x,y,a,nt in pins:
        out.append(f'        (pin passive line (at {x} {y} {a}) (length 2.54) (name "{nm}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
    out.append('      )')
    out.append('    )')
    return '\n'.join(out)

def inst(name,ref,value,x,y,pins,netmap,fp=''):
    out=['  (symbol',f'    (lib_id "{name}")',f'    (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)',
         f'    (uuid "{U(ref+"i")}")',
         f'    (property "Reference" "{ref}" (at {x} {y-12.7} 0) (effects (font (size 1.27 1.27)) (justify left)))',
         f'    (property "Value" "{value}" (at {x} {y+12.7} 0) (effects (font (size 1.27 1.27)) (justify left)))',
         f'    (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 0.762 0.762)) (hide yes)))']
    for p in pins: out.append(f'    (pin "{p[0]}" (uuid "{U(ref+"p"+p[0])}"))')
    out.append('    (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))'%(PROJECT,ROOT,ref))
    out.append('  )')
    for num,nm,px,py,a,nt in pins:
        if nt is None: continue
        ax,ay=x+px,y-py
        row = len(pins) > 1 and len({round(p[3], 3) for p in pins}) == 1
        if row: dx,dy=0,-2.54
        elif a==0: dx,dy=-2.54,0
        elif a==180: dx,dy=2.54,0
        elif a==90: dx,dy=0,2.54
        else: dx,dy=0,-2.54
        ex,ey=ax+dx,ay+dy
        out.append(f'  (wire (pts (xy {ax:.3f} {ay:.3f}) (xy {ex:.3f} {ey:.3f})) (stroke (width 0) (type solid)) (uuid "{U(ref+num+"w")}"))')
        out.append(f'  (label "{nt}" (at {ex:.3f} {ey:.3f} {90 if row else 0}) (effects (font (size 1.27 1.27)) (justify {"right" if dx<0 else "left"} bottom)) (uuid "{U(ref+num+"l")}"))')
    return '\n'.join(out)

def main():
    here=os.path.dirname(os.path.abspath(__file__)); out=[]
    out.append('(kicad_sch'); out.append('  (version 20250114)')
    out.append('  (generator "eeschema") (generator_version "9.0")')
    out.append(f'  (uuid "{ROOT}")'); out.append('  (paper "A4")'); out.append('  (lib_symbols')
    out.append(sym('c8051_test:C8051F300','C8051F300',U1))
    out.append(sym('c8051_test:FPC6','Phone FPC 6P',J1,8.89,8.89))
    out.append(sym('c8051_test:HDR5','V G C D K',J2,6.35,6.35))
    out.append(sym('c8051_test:SIM6','USER SIM',U3,10.16,8.89))
    out.append(sym('c8051_test:C','C',P2,2.54,2.54))
    out.append(sym('c8051_test:R','R',P2,2.54,2.54))
    out.append(sym('c8051_test:TP','TP',P1,2.54,2.54))
    out.append('  )')
    out.append(inst('c8051_test:C8051F300','U1','C8051F300-GMR',80,80,U1,{},'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm'))
    out.append(inst('c8051_test:FPC6','J1','Phone FPC 6P',40,80,J1,{},'Custom:FPC6'))
    out.append(inst('c8051_test:HDR5','J2','V G C D K',40,120,J2,{},'Custom:HDR5'))
    out.append(inst('c8051_test:SIM6','U3','USER SIM',150,80,U3,{},'Custom:SIM6'))
    # passives
    def pas(name,ref,val,x,y,n1,n2):
        pins=[('1','1',-2.54,0,0,n1),('2','2',2.54,0,180,n2)]
        return inst('c8051_test:'+name,ref,val,x,y,pins,{},'Custom:'+name)
    out.append(pas('C','C1','100nF',80,110,'VCC','GND'))
    out.append(pas('C','C2','100nF',110,80,'VCC','GND'))
    out.append(pas('C','C3','100nF',60,60,'VCC_PHONE','GND'))
    out.append(pas('R','R1','10k',110,60,'C2CK','VCC'))
    for ref,x,y,nt in [('TP1',30,40,'PHONE_IO'),('TP2',30,45,'PHONE_RST'),
                       ('TP3',150,110,'CARD_IO'),('TP4',160,110,'RST_GSM'),
                       ('TP5',170,110,'CLK')]:
        pins=[('1','1',0,0,90,nt)]
        out.append(inst('c8051_test:TP',ref,nt,x,y,pins,{},'Custom:TP'))
    for x,y in [(31.11,77.46),(69.84,85.08),(90.16,85.08),(139.84,85.08)]:
        out.append(f'  (no_connect (at {x:.3f} {y:.3f}) (uuid "{U("nc"+str(x)+str(y))}"))')
    out.append('  (sheet_instances (path "/" (page "1")))'); out.append(')')
    text='\n'.join(out)+'\n'
    open(os.path.join(here,'c8051_single_slot.kicad_sch'),'w',encoding='utf-8').write(text)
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
    print('wrote c8051_single_slot.kicad_sch',len(text))
if __name__=='__main__': main()
