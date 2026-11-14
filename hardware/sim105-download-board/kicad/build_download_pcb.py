#!/usr/bin/env python3
"""Build the SIM-105-ARP8 download board PCB with KiCad pcbnew."""
import pcbnew, os

MM = pcbnew.FromMM
V = pcbnew.VECTOR2I_MM
FP = '/usr/share/kicad/footprints/'

def add_net(b, name):
    n = pcbnew.NETINFO_ITEM(b, name); b.Add(n); return n

def outline(b, pts):
    for i in range(len(pts)-1):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*pts[i])); s.SetEnd(V(*pts[i+1]))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)

def smd(fp, num, x, y, w, h, net, shape=pcbnew.PAD_SHAPE_ROUNDRECT):
    p = pcbnew.PAD(fp); p.SetNumber(str(num)); p.SetShape(shape)
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetSize(V(w,h))
    if shape == pcbnew.PAD_SHAPE_ROUNDRECT: p.SetRoundRectRadiusRatio(0.1)
    p.SetPosition(V(x,y))
    ls = pcbnew.LSET()
    for l in (pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste): ls.AddLayer(l)
    p.SetLayerSet(ls); p.SetNet(net); fp.Add(p); return p

def load(b, lib, name, ref, value, x, y, netmap):
    fp = pcbnew.FootprintLoad(FP+lib, name); b.Add(fp)
    fp.SetReference(ref); fp.SetValue(value); fp.SetPosition(V(x,y))
    fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetLayer(pcbnew.F_Fab)
    for p in fp.Pads():
        num = p.GetNumber()
        if num in netmap: p.SetNet(netmap[num])
    return fp

def custom(b, name, ref, value, pads, fp_x=0, fp_y=0):
    fp = pcbnew.FOOTPRINT(b); fp.SetReference(ref); fp.SetValue(value)
    fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetLayer(pcbnew.F_Fab)
    fp.SetFPID(pcbnew.LIB_ID('Custom', name)); fp.SetPosition(V(fp_x,fp_y)); fp.SetLayer(pcbnew.F_Cu)
    for num,x,y,w,h,net in pads: smd(fp,num,x,y,w,h,net)
    b.Add(fp); return fp

def main():
    out = os.path.dirname(os.path.abspath(__file__))
    b = pcbnew.BOARD()
    names = ['VBUS','GND','+3V3','VCC_CARD','ISP_RX','ISP_TX','UART_TX','UART_RX',
             'USB_DP','USB_DM','CC1','CC2','V3','LED_A','TP_RST','TP_CLK','TP_VPP','TP_IO']
    N = {n: add_net(b,n) for n in names}
    outline(b, [(0,0),(60,0),(60,40),(0,40),(0,0)])

    # J1 socket placeholder: 8 contacts + 4 mechanical pads
    sx,sy=5.0,10.0
    j1=[('C1',sx+4.467,sy+11.892,2.0,1.7,N['VCC_CARD']),
        ('C2',sx+4.467,sy+9.164,2.0,1.7,N['TP_RST']),
        ('C3',sx+4.467,sy+6.437,2.0,1.7,N['TP_CLK']),
        ('C4',sx+4.467,sy+3.710,2.0,1.7,N['ISP_RX']),
        ('C5',sx+13.516,sy+11.892,2.0,1.7,N['GND']),
        ('C6',sx+13.516,sy+9.164,2.0,1.7,N['TP_VPP']),
        ('C7',sx+13.516,sy+6.437,2.0,1.7,N['TP_IO']),
        ('C8',sx+13.516,sy+3.710,2.0,1.7,N['ISP_TX']),
        ('M1',sx,sy,2.2,2.8,None),('M2',sx+29.9,sy,2.2,2.8,None),
        ('M3',sx,sy+17.35,2.2,2.8,None),('M4',sx+29.9,sy+17.35,2.2,2.8,None)]
    j1=[(n,x,y,w,h,net) for (n,x,y,w,h,net) in j1 if net is not None] + \
       [('M1',sx,sy,2.2,2.8,None),('M2',sx+29.9,sy,2.2,2.8,None),
        ('M3',sx,sy+17.35,2.2,2.8,None),('M4',sx+29.9,sy+17.35,2.2,2.8,None)]
    custom(b,'SIM105', 'J1','SIM-105-ARP8', j1)

    # U2 CH340N
    load(b,'Package_SO.pretty','SOIC-8_3.9x4.9mm_P1.27mm','U2','CH340N',46,12,
         {'1':N['USB_DP'],'2':N['USB_DM'],'3':N['GND'],
          '5':N['+3V3'],'6':N['UART_TX'],'7':N['UART_RX'],'8':N['V3']})
    # U3 LDO SOT-23
    load(b,'Package_TO_SOT_SMD.pretty','SOT-23','U3','3.3V LDO',46,20,
         {'1':N['GND'],'2':N['+3V3'],'3':N['VBUS']})
    # J2 USB-C
    load(b,'Connector_USB.pretty','USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A','J2','USB-C',46,34,
         {'A4':N['VBUS'],'A9':N['VBUS'],'B4':N['VBUS'],'B9':N['VBUS'],
          'A1':N['GND'],'A12':N['GND'],'B1':N['GND'],'B12':N['GND'],'SH':N['GND'],
          'A6':N['USB_DP'],'B6':N['USB_DP'],'A7':N['USB_DM'],'B7':N['USB_DM'],
          'A5':N['CC1'],'B5':N['CC2']})
    # passives
    def rc(lib,name,ref,val,x,y,net1,net2):
        load(b,lib,name,ref,val,x,y,{'1':net1,'2':net2})
    rc('Resistor_SMD.pretty','R_0603_1608Metric','R1','330R',38,14,N['UART_TX'],N['ISP_RX'])
    rc('Resistor_SMD.pretty','R_0603_1608Metric','R2','330R',38,16,N['UART_RX'],N['ISP_TX'])
    rc('Resistor_SMD.pretty','R_0603_1608Metric','R3','10k',38,10,N['VCC_CARD'],N['ISP_RX'])
    rc('Resistor_SMD.pretty','R_0603_1608Metric','R4','10k',38,12,N['VCC_CARD'],N['ISP_TX'])
    rc('Resistor_SMD.pretty','R_0603_1608Metric','R5','5.1k',38,20,N['CC1'],N['GND'])
    rc('Resistor_SMD.pretty','R_0603_1608Metric','R6','5.1k',38,22,N['CC2'],N['GND'])
    rc('Resistor_SMD.pretty','R_0603_1608Metric','R7','1k',56,28,N['+3V3'],N['LED_A'])
    rc('Capacitor_SMD.pretty','C_0603_1608Metric','C1','100nF',41,6,N['V3'],N['GND'])
    rc('Capacitor_SMD.pretty','C_0805_2012Metric','C2','10uF',56,22,N['VBUS'],N['GND'])
    rc('Capacitor_SMD.pretty','C_0805_2012Metric','C3','10uF',56,24,N['+3V3'],N['GND'])
    rc('Capacitor_SMD.pretty','C_0603_1608Metric','C4','100nF',41,22,N['+3V3'],N['GND'])
    # SW1
    custom(b,'SW_2P','SW1','POWER',[('1',7,4,1.5,1.2,N['+3V3']),('2',11,4,1.5,1.2,N['VCC_CARD'])],9,4)
    # D1 LED
    load(b,'LED_SMD.pretty','LED_0603_1608Metric','D1','LED',56,31,
         {'1':N['LED_A'],'2':N['GND']})
    # TPs
    for ref,x,y,net in [('TP1',5,32,N['TP_RST']),('TP2',8,32,N['TP_CLK']),
                        ('TP3',11,32,N['TP_VPP']),('TP4',14,32,N['TP_IO'])]:
        load(b,'TestPoint.pretty','TestPoint_Pad_D1.0mm',ref,net.GetNetname(),x,y,{'1':net})
    b.Save(os.path.join(out,'download_board.kicad_pcb'))
    print('saved download_board.kicad_pcb')

if __name__=='__main__': main()
