#!/usr/bin/env python3
"""C8051F300 single-slot SIM test board based on the au Dual-SIM V0.6
mechanics: 35 x 50 mm, R1.0, phone FPC, V/G/C/D/K header, one user SIM."""
import pcbnew, os
MM=pcbnew.FromMM; V=pcbnew.VECTOR2I_MM
FPLIB='/usr/share/kicad/footprints/'

def net(b,n):
    x=pcbnew.NETINFO_ITEM(b,n); b.Add(x); return x

def outline(b):
    # rounded 35 x 50, R1.0, V0.6 outline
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
    p.SetPosition(V(x,y))
    ls=pcbnew.LSET()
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
    fp.SetFPID(pcbnew.LIB_ID('Custom',name)); fp.SetPosition(V(0,0))
    build(fp)
    b.Add(fp); fp.SetPosition(V(x,y)); fp.SetOrientationDegrees(ang)
    fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetLayer(pcbnew.F_Fab)
    return fp

def main():
    out=os.path.dirname(os.path.abspath(__file__)); b=pcbnew.BOARD()
    names=['VCC','VCC_PHONE','GND','PHONE_IO','PHONE_RST','CLK','CARD_IO',
           'RST_GSM','C2CK','C2D']
    N={n:net(b,n) for n in names}
    outline(b)
    # J1 phone FPC6
    def fpc(fp):
        for n,x,y,w,h,nt in [(1,-2.5,1.05,0.6,2.5,N['GND']),(2,-1.5,1.05,0.6,2.5,None),
            (3,-0.5,1.05,0.6,2.5,N['PHONE_IO']),(4,0.5,1.05,0.6,2.5,N['CLK']),
            (5,1.5,1.05,0.6,2.5,N['PHONE_RST']),(6,2.5,1.05,0.6,2.5,N['VCC_PHONE']),
            (7,5.0,-1.25,2.2,2.8,N['GND']),(8,-5.0,-1.25,2.2,2.8,N['GND'])]:
            smd(fp,n,x,y,w,h,nt)
    custom(b,'FPC6','J1','Phone FPC 6P',5.5,25.0,270,fpc)
    # J2 V G C D K
    def hdr(fp):
        for n,nt in [(1,N['VCC']),(2,N['GND']),(3,N['CLK']),(4,N['C2D']),(5,N['C2CK'])]:
            tht(fp,n,-5.08+(n-1)*2.54,0,nt)
    custom(b,'HDR5','J2','V G C D K',9.46,44.75,0,hdr)
    # U3 user SIM (GSM side)
    def sim(fp):
        for n,x,y,w,h,nt in [(1,-3.90,6.30,1.0,1.5,N['VCC']),(2,-1.36,6.30,1.0,1.5,N['RST_GSM']),
            (3,1.18,6.30,1.0,1.5,N['CLK']),(4,-3.90,-6.30,1.0,1.5,N['GND']),
            (5,-1.36,-6.30,1.0,1.5,None),(6,1.18,-6.30,1.0,1.5,N['CARD_IO']),
            (7,7.65,1.95,2.0,1.6,N['GND']),(8,-7.65,1.95,2.0,1.6,N['GND']),
            (9,7.65,-0.75,2.0,1.6,N['GND']),(10,-7.65,-0.75,2.0,1.6,N['GND'])]:
            smd(fp,n,x,y,w,h,nt)
    custom(b,'SIM6','U3','USER SIM',25.0,11.75,90,sim)
    # U1 C8051F300 WSON-10
    u1=pcbnew.FootprintLoad(FPLIB+'Package_DFN_QFN.pretty','DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm')
    b.Add(u1); u1.SetReference('U1'); u1.SetValue('C8051F300-GMR'); u1.SetPosition(V(25.0,44.75))
    mapn={'1':N['PHONE_IO'],'2':N['PHONE_RST'],'3':N['VCC'],'4':N['CLK'],
          '7':N['CARD_IO'],'8':N['C2CK'],'9':N['RST_GSM'],'10':N['C2D'],'11':N['GND']}
    for p in u1.Pads():
        if p.GetNumber() in mapn: p.SetNet(mapn[p.GetNumber()])
        elif p.GetNumber()=='': p.SetNet(N['GND'])
    u1.Reference().SetLayer(pcbnew.F_Fab); u1.Value().SetLayer(pcbnew.F_Fab)
    # caps and C2CK pull-up
    def cap(fp):
        smd(fp,1,-0.95,0,1.0,1.3,N['VCC']); smd(fp,2,0.95,0,1.0,1.3,N['GND'])
    custom(b,'C0805','C1','100nF',19.5,46.6,0,cap)
    custom(b,'C0805','C2','100nF',16.0,8.0,0,cap)
    def cap3(fp):
        smd(fp,1,-0.95,0,1.0,1.3,N['VCC_PHONE']); smd(fp,2,0.95,0,1.0,1.3,N['GND'])
    custom(b,'C0805','C3','100nF',5.0,38.0,0,cap3)
    def res(fp):
        smd(fp,1,-0.75,0,0.8,0.95,N['C2CK']); smd(fp,2,0.75,0,0.8,0.95,N['VCC'])
    custom(b,'R0603','R1','10k',30.0,44.75,0,res)
    # test points: phone D/R, GSM I/O/RST, CLK
    def tp(fp,nt):
        smd(fp,1,0,0,1.2,1.2,nt,shape=pcbnew.PAD_SHAPE_CIRCLE)
    for ref,x,y,nt in [('TP1',5,32,N['PHONE_IO']),('TP2',5,35,N['PHONE_RST']),
                       ('TP3',33.5,9,N['CARD_IO']),('TP4',33.5,12,N['RST_GSM']),
                       ('TP5',33.5,15,N['CLK'])]:
        custom(b,'TP','%s'%ref,nt.GetNetname(),x,y,0,lambda fp,n=nt: tp(fp,n))
    b.Save(os.path.join(out,'c8051_single_slot.kicad_pcb'))
    print('saved')

if __name__=='__main__': main()
