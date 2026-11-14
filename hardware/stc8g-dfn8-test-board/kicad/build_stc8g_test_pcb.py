#!/usr/bin/env python3
"""STC8G single-slot SIM test board, V0.6 mechanics, 4-layer KiCad 10."""
import pcbnew, os
MM=pcbnew.FromMM; V=pcbnew.VECTOR2I_MM
FPLIB='/usr/share/kicad/footprints/'

def net(b,n):
    x=pcbnew.NETINFO_ITEM(b,n); b.Add(x); return x

def outline(b):
    pts=[((1,0),(34,0)),((35,1),(35,49)),((34,50),(1,50)),((0,49),(0,1))]
    for a,c in pts:
        s=pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a)); s.SetEnd(V(*c)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)
    arcs=[((0,1),(0.2929,0.2929),(1,0)),((34,0),(34.7071,0.2929),(35,1)),
          ((35,49),(34.7071,49.7071),(34,50)),((1,50),(0.2929,49.7071),(0,49))]
    for a,m,e in arcs:
        s=pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(V(*a),V(*m),V(*e)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)

def smd(fp,num,x,y,w,h,net0,shape=pcbnew.PAD_SHAPE_ROUNDRECT):
    p=pcbnew.PAD(fp); p.SetNumber(str(num)); p.SetShape(shape)
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetSize(V(w,h))
    if shape==pcbnew.PAD_SHAPE_ROUNDRECT: p.SetRoundRectRadiusRatio(0.1)
    p.SetPosition(V(x,y)); ls=pcbnew.LSET()
    for l in (pcbnew.F_Cu,pcbnew.F_Mask,pcbnew.F_Paste): ls.AddLayer(l)
    p.SetLayerSet(ls)
    if net0 is not None: p.SetNet(net0)
    fp.Add(p)

def tht(fp,num,x,y,net0):
    p=pcbnew.PAD(fp); p.SetNumber(str(num)); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetSize(V(1.7,1.7)); p.SetDrillSize(V(1.0,1.0))
    p.SetPosition(V(x,y)); ls=pcbnew.LSET()
    for l in (pcbnew.F_Cu,pcbnew.B_Cu,pcbnew.F_Mask,pcbnew.B_Mask): ls.AddLayer(l)
    p.SetLayerSet(ls)
    if net0 is not None: p.SetNet(net0)
    fp.Add(p)

def custom(b,name,ref,val,x,y,ang,build):
    fp=pcbnew.FOOTPRINT(b); fp.SetReference(ref); fp.SetValue(val)
    fp.SetFPID(pcbnew.LIB_ID('Custom',name)); fp.SetPosition(V(0,0)); build(fp)
    b.Add(fp); fp.SetPosition(V(x,y)); fp.SetOrientationDegrees(ang)
    fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetLayer(pcbnew.F_Fab)
    return fp

def zone(b,net0,layer):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net0); z.SetLocalClearance(MM(0.3))
    o=z.Outline(); o.NewOutline()
    for x,y in [(0.3,0.3),(34.7,0.3),(34.7,49.7),(0.3,49.7)]: o.Append(V(x,y))
    b.Add(z)

def main():
    out=os.path.dirname(os.path.abspath(__file__)); b=pcbnew.BOARD(); b.SetCopperLayerCount(4)
    names=['VCC','GND','CLK','PHONE_IO','PHONE_RST','CARD_IO','P3_0','P3_1']
    N={n:net(b,n) for n in names}
    outline(b)
    # J1 phone FPC6
    def fpc(fp):
        for n,x,y,w,h,nt in [(1,-2.5,1.05,0.6,2.5,N['GND']),(2,-1.5,1.05,0.6,2.5,None),
            (3,-0.5,1.05,0.6,2.5,N['PHONE_IO']),(4,0.5,1.05,0.6,2.5,N['CLK']),
            (5,1.5,1.05,0.6,2.5,N['PHONE_RST']),(6,2.5,1.05,0.6,2.5,N['VCC']),
            (7,5.0,-1.25,2.2,2.8,N['GND']),(8,-5.0,-1.25,2.2,2.8,N['GND'])]:
            smd(fp,n,x,y,w,h,nt)
    custom(b,'FPC6','J1','Phone FPC 6P',5.5,25.0,270,fpc)
    # J2 V G C D K, STC ISP
    def hdr(fp):
        for n,nt in [(1,N['VCC']),(2,N['GND']),(3,N['CLK']),(4,N['P3_0']),(5,N['P3_1'])]:
            tht(fp,n,-5.08+(n-1)*2.54,0,nt)
    custom(b,'HDR5','J2','V G C D K',9.46,44.75,0,hdr)
    # U3 user SIM
    def sim(fp):
        for n,x,y,w,h,nt in [(1,-3.90,6.30,1.0,1.5,N['VCC']),(2,-1.36,6.30,1.0,1.5,N['PHONE_RST']),
            (3,1.18,6.30,1.0,1.5,N['CLK']),(4,-3.90,-6.30,1.0,1.5,N['GND']),
            (5,-1.36,-6.30,1.0,1.5,None),(6,1.18,-6.30,1.0,1.5,N['CARD_IO']),
            (7,7.65,1.95,2.0,1.6,N['GND']),(8,-7.65,1.95,2.0,1.6,N['GND']),
            (9,7.65,-0.75,2.0,1.6,N['GND']),(10,-7.65,-0.75,2.0,1.6,N['GND'])]:
            smd(fp,n,x,y,w,h,nt)
    custom(b,'SIM6','U3','USER SIM',25.0,11.75,90,sim)
    # U1 STC8G DFN8
    u1=pcbnew.FootprintLoad(FPLIB+'Package_DFN_QFN.pretty','DFN-8-1EP_3x3mm_P0.65mm_EP1.7x2.05mm')
    b.Add(u1); u1.SetReference('U1'); u1.SetValue('STC8G1K17A'); u1.SetPosition(V(25.0,44.75))
    mapn={'1':N['CLK'],'2':N['VCC'],'3':N['CARD_IO'],'4':N['GND'],
          '5':N['P3_0'],'6':N['P3_1'],'7':N['PHONE_IO'],'8':N['PHONE_RST'],'9':N['GND']}
    for p in u1.Pads():
        if p.GetNumber() in mapn: p.SetNet(mapn[p.GetNumber()])
        elif p.GetNumber()=='': p.SetNet(N['GND'])
    u1.Reference().SetLayer(pcbnew.F_Fab); u1.Value().SetLayer(pcbnew.F_Fab)
    # C1/C2
    def cap(fp):
        smd(fp,1,-0.95,0,1.0,1.3,N['VCC']); smd(fp,2,0.95,0,1.0,1.3,N['GND'])
    custom(b,'C0805','C1','100nF',19.5,46.6,0,cap)
    custom(b,'C0805','C2','100nF',16.0,8.0,0,cap)
    zone(b,N['GND'],pcbnew.In1_Cu); zone(b,N['VCC'],pcbnew.In2_Cu)
    f=pcbnew.ZONE_FILLER(b); f.Fill(b.Zones())
    b.Save(os.path.join(out,'stc8g_test.kicad_pcb')); print('saved')

if __name__=='__main__': main()
