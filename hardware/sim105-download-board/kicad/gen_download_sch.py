#!/usr/bin/env python3
"""Generate a simple KiCad schematic for the SIM-105-ARP8 download board.
Uses system symbols embedded in lib_symbols; pins connect by local labels."""
import uuid, os, re

NS = uuid.UUID('9d2e4f6a-3c5b-4a71-8e90-123456789abc')
def U(n): return str(uuid.uuid5(NS, n))
ROOT = U('root'); PROJECT='download_board'
SYM='/usr/share/kicad/symbols/'

def extract(path, name):
    s=open(path,encoding='utf-8').read()
    key=f'(symbol "{name}"'
    start=s.find(key)
    if start<0: raise SystemExit('missing '+name+' in '+path)
    depth=0; instr=False; esc=False; i=start
    while i<len(s):
        c=s[i]
        if instr:
            if esc: esc=False
            elif c=='\\': esc=True
            elif c=='"': instr=False
        else:
            if c=='"': instr=True
            elif c=='(': depth+=1
            elif c==')':
                depth-=1
                if depth==0 and i>start:
                    return s[start:i+1]
        i+=1
    raise SystemExit('unterminated '+name)

def pins_of(block):
    pins=[]; i=0
    while True:
        j=block.find('(pin ',i)
        if j<0: break
        # find matching close
        depth=0; instr=False; esc=False; k=j
        while k<len(block):
            c=block[k]
            if instr:
                if esc: esc=False
                elif c=='\\': esc=True
                elif c=='"': instr=False
            else:
                if c=='"': instr=True
                elif c=='(': depth+=1
                elif c==')':
                    depth-=1
                    if depth==0: break
            k+=1
        b=block[j:k+1]
        m=re.search(r'\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)',b)
        n=re.search(r'\(number\s+"([^"]+)"',b)
        if m and n:
            pins.append((n.group(1),float(m.group(1)),float(m.group(2)),float(m.group(3))))
        i=k+1
    return pins

def symbol_entry(lib,name):
    block=extract(SYM+lib+'.kicad_sym',name)
    block=block.replace(f'(symbol "{name}"',f'(symbol "{lib}:{name}"',1)
    return block, pins_of(extract(SYM+lib+'.kicad_sym',name))

def custom_symbol(name, value, pins):
    # pins: num,name,x,y,angle
    out=[f'    (symbol "custom:{name}"']
    out.append('      (pin_names (offset 0.254)) (exclude_from_sim no) (in_bom yes) (on_board yes)')
    out.append(f'      (property "Reference" "J" (at 0 12 0) (effects (font (size 1.27 1.27))))')
    out.append(f'      (property "Value" "{value}" (at 0 -12 0) (effects (font (size 1.27 1.27))))')
    out.append(f'      (symbol "{name}_0_1"')
    out.append('        (rectangle (start -7.62 10.16) (end 7.62 -10.16) (stroke (width 0.254) (type default)) (fill (type background)))')
    out.append('      )')
    out.append(f'      (symbol "{name}_1_1"')
    for num,nm,x,y,a in pins:
        out.append(f'        (pin passive line (at {x} {y} {a}) (length 2.54) (name "{nm}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
    out.append('      )')
    out.append('    )')
    return '\n'.join(out)

def inst(lib,name,ref,value,x,y,netmap,fp=''):
    block,pins=symbol_entry(lib,name) if lib!='custom' else (None,[(p[0],p[2],p[3],p[4]) for p in CUSTOM[name]])
    out=[]
    out.append('  (symbol')
    out.append(f'    (lib_id "{lib}:{name}")')
    out.append(f'    (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)')
    out.append(f'    (uuid "{U(ref+"inst")}")')
    out.append(f'    (property "Reference" "{ref}" (at {x} {y-14} 0) (effects (font (size 1.27 1.27)) (justify left)))')
    out.append(f'    (property "Value" "{value}" (at {x} {y+14} 0) (effects (font (size 1.27 1.27)) (justify left)))')
    out.append(f'    (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 0.762 0.762)) (hide yes)))')
    for p in pins:
        out.append(f'    (pin "{p[0]}" (uuid "{U(ref+"pin"+p[0])}"))')
    out.append('    (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJECT,ROOT,ref))
    out.append('  )')
    # wires/labels
    for p in pins:
        num,px,py,a=p
        if num not in netmap: continue
        net=netmap[num]
        ax,ay=x+px,y-py
        if a==0: dx,dy=-2.54,0
        elif a==180: dx,dy=2.54,0
        elif a==90: dx,dy=0,2.54
        else: dx,dy=0,-2.54
        ex,ey=ax+dx,ay+dy
        out.append(f'  (wire (pts (xy {ax:.3f} {ay:.3f}) (xy {ex:.3f} {ey:.3f})) (stroke (width 0) (type solid)) (uuid "{U(ref+num+"w")}"))')
        out.append(f'  (label "{net}" (at {ex:.3f} {ey:.3f} 0) (effects (font (size 1.27 1.27)) (justify {"right" if dx<0 else "left"} bottom)) (uuid "{U(ref+num+"l")}"))')
    return '\n'.join(out)

CUSTOM={
 'SIM105': [('C1','VCC',-7.62,7.62,0),('C2','RST',-7.62,5.08,0),('C3','CLK',-7.62,2.54,0),
            ('C4','ISP_RX',-7.62,0,0),('C5','GND',-7.62,-2.54,0),('C6','VPP',-7.62,-5.08,0),
            ('C7','IO',-7.62,-7.62,0),('C8','ISP_TX',7.62,-7.62,180)],
 'SW_2P': [('1','A',-2.54,0,0),('2','B',2.54,0,180)],
}

def main():
    here=os.path.dirname(os.path.abspath(__file__))
    out=[]; out.append('(kicad_sch'); out.append('  (version 20250114)')
    out.append('  (generator "eeschema") (generator_version "9.0")')
    out.append(f'  (uuid "{ROOT}")'); out.append('  (paper "A4")'); out.append('  (lib_symbols')
    libs={}
    def addlib(lib,name):
        if (lib,name) not in libs:
            b,_=symbol_entry(lib,name); libs[(lib,name)]=b
    for lib,name in [('Device','R'),('Device','C'),('Device','LED'),
                     ('Switch','SW_SPST'),('Connector','TestPoint'),
                     ('Connector','USB_C_Receptacle_USB2.0_16P'),
                     ('Interface_USB','CH330N'),('Regulator_Linear','APE8865N-12-HF-3')]:
        addlib(lib,name)
    for key,b in libs.items(): out.append(b)
    out.append(custom_symbol('SIM105','SIM-105-ARP8',CUSTOM['SIM105']))
    out.append(custom_symbol('SW_2P','POWER',CUSTOM['SW_2P']))
    out.append('  )')
    # components
    out.append(inst('custom','SIM105','J1','SIM-105-ARP8',40,50,
        {'C1':'VCC_CARD','C2':'TP_RST','C3':'TP_CLK','C4':'ISP_RX','C5':'GND','C6':'TP_VPP','C7':'TP_IO','C8':'ISP_TX'},'custom:SIM105'))
    out.append(inst('Interface_USB','CH330N','U2','CH340N',90,50,
        {'1':'USB_DP','2':'USB_DM','3':'GND','5':'+3V3','6':'UART_TX','7':'UART_RX','8':'V3'},'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'))
    out.append(inst('Regulator_Linear','APE8865N-12-HF-3','U3','XC6206',130,50,
        {'1':'GND','2':'+3V3','3':'VBUS'},'Package_TO_SOT_SMD:SOT-23'))
    out.append(inst('Connector','USB_C_Receptacle_USB2.0_16P','J2','USB-C',40,120,
        {'A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS','A1':'GND','A12':'GND','B1':'GND','B12':'GND',
         'A6':'USB_DP','B6':'USB_DP','A7':'USB_DM','B7':'USB_DM','A5':'CC1','B5':'CC2','SH':'GND'},'Connector_USB:USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A'))
    rc=[('R','R1','330R',80,90,{'1':'UART_TX','2':'ISP_RX'},'Resistor_SMD:R_0603_1608Metric'),
        ('R','R2','330R',80,100,{'1':'UART_RX','2':'ISP_TX'},'Resistor_SMD:R_0603_1608Metric'),
        ('R','R3','10k',60,90,{'1':'VCC_CARD','2':'ISP_RX'},'Resistor_SMD:R_0603_1608Metric'),
        ('R','R4','10k',60,100,{'1':'VCC_CARD','2':'ISP_TX'},'Resistor_SMD:R_0603_1608Metric'),
        ('R','R5','5.1k',100,90,{'1':'CC1','2':'GND'},'Resistor_SMD:R_0603_1608Metric'),
        ('R','R6','5.1k',100,100,{'1':'CC2','2':'GND'},'Resistor_SMD:R_0603_1608Metric'),
        ('R','R7','1k',140,90,{'1':'+3V3','2':'LED_A'},'Resistor_SMD:R_0603_1608Metric'),
        ('C','C1','100nF',120,80,{'1':'V3','2':'GND'},'Capacitor_SMD:C_0603_1608Metric'),
        ('C','C2','10uF',160,100,{'1':'VBUS','2':'GND'},'Capacitor_SMD:C_0805_2012Metric'),
        ('C','C3','10uF',160,110,{'1':'+3V3','2':'GND'},'Capacitor_SMD:C_0805_2012Metric'),
        ('C','C4','100nF',140,80,{'1':'+3V3','2':'GND'},'Capacitor_SMD:C_0603_1608Metric')]
    for lib,ref,val,x,y,nm,fp in rc:
        out.append(inst('Device',lib,ref,val,x,y,nm,fp))
    out.append(inst('custom','SW_2P','SW1','POWER',30,30,{'1':'+3V3','2':'VCC_CARD'},'custom:SW_2P'))
    out.append(inst('Device','LED','D1','LED',150,120,{'1':'LED_A','2':'GND'},'LED_SMD:LED_0603_1608Metric'))
    for ref,x,y,net in [('TP1',30,120,'TP_RST'),('TP2',30,130,'TP_CLK'),('TP3',30,140,'TP_VPP'),('TP4',30,150,'TP_IO')]:
        out.append(inst('Connector','TestPoint',ref,net,x,y,{'1':net},'TestPoint:TestPoint_Pad_D1.0mm'))
    out.append('  (sheet_instances (path "/" (page "1")))'); out.append(')')
    text='\n'.join(out)+'\n'
    open(os.path.join(here,'download_board.kicad_sch'),'w',encoding='utf-8').write(text)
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
    print('wrote download_board.kicad_sch',len(text))

if __name__=='__main__': main()
