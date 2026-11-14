#!/usr/bin/env python3
"""Build the STC8G production FPC PCB with KiCad's pcbnew API (KiCad 10)."""
import pcbnew, os

MM = pcbnew.FromMM
V = pcbnew.VECTOR2I_MM

def add_net(board, name):
    n = pcbnew.NETINFO_ITEM(board, name)
    board.Add(n)
    return n

def smd_pad(fp, num, x, y, w, h, layer, net, shape=pcbnew.PAD_SHAPE_ROUNDRECT):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetShape(shape)
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetSize(V(w, h))
    if shape == pcbnew.PAD_SHAPE_ROUNDRECT:
        p.SetRoundRectRadiusRatio(0.1)
    p.SetPosition(V(x, y))
    ls = pcbnew.LSET()
    if layer == 'F':
        for l in (pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste):
            ls.AddLayer(l)
    else:
        for l in (pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_Paste):
            ls.AddLayer(l)
    p.SetLayerSet(ls)
    if net is not None:
        p.SetNet(net)
    fp.Add(p)
    return p

def outline(board, pts):
    for i in range(len(pts) - 1):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*pts[i]))
        s.SetEnd(V(*pts[i + 1]))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.1))
        board.Add(s)

def main():
    out = os.path.dirname(os.path.abspath(__file__))
    b = pcbnew.BOARD()
    nets = {name: add_net(b, name) for name in
            ('VCC', 'GND', 'CLK', 'RST', 'DATA', 'DATA_U', 'ISP_RX', 'ISP_TX', 'VPP')}
    outline(b, [(0, 15), (0, 0), (25, 0), (25, 12), (22, 15), (0, 15)])

    # U2: 15 SIM contact pads.  Phone side F.Cu 1-9, user side B.Cu 10-15.
    u2 = pcbnew.FOOTPRINT(b)
    u2.SetReference('U2')
    u2.SetValue('SIM2')
    u2.SetFPID(pcbnew.LIB_ID('Custom', 'SIM2'))
    u2.SetPosition(V(0, 0))
    u2.SetLayer(pcbnew.F_Cu)
    u2.Reference().SetPosition(V(2.0, 14.0))
    u2.Value().SetPosition(V(12.0, 14.0))
    pads = [
        (1, 8.9915, 7.1825, 4.191, 10.795, 'F', 'GND'),
        (2, 4.467, 3.1084, 4.0, 2.5, 'F', 'VCC'),
        (3, 4.467, 5.8356, 4.0, 2.5, 'F', 'RST'),
        (4, 4.467, 8.5628, 4.0, 2.5, 'F', 'CLK'),
        (5, 4.467, 11.29, 4.0, 2.5, 'F', 'ISP_RX'),
        (6, 13.516, 11.29, 4.0, 2.5, 'F', 'ISP_TX'),
        (7, 13.516, 8.5628, 4.0, 2.5, 'F', 'DATA'),
        (8, 13.516, 5.8356, 4.0, 2.5, 'F', 'VPP'),
        (9, 13.516, 3.1084, 4.0, 2.5, 'F', 'GND'),
        (10, 4.467, 3.1084, 4.0, 2.5, 'B', 'VCC'),
        (11, 4.467, 5.8356, 4.0, 2.5, 'B', 'RST'),
        (12, 4.467, 8.5628, 4.0, 2.5, 'B', 'CLK'),
        (13, 13.516, 8.5628, 4.0, 2.5, 'B', 'DATA_U'),
        (14, 13.516, 5.8356, 4.0, 2.5, 'B', 'VPP'),
        (15, 13.516, 3.1084, 4.0, 2.5, 'B', 'GND'),
    ]
    for num, x, y, w, h, layer, net in pads:
        smd_pad(u2, num, x, y, w, h, layer, nets[net])
    b.Add(u2)

    # U1: STC8G DFN-8 on the user side (B.Cu), same chip area as the original.
    u1 = pcbnew.FootprintLoad('/usr/share/kicad/footprints/Package_DFN_QFN.pretty',
                              'DFN-8-1EP_3x3mm_P0.65mm_EP1.7x2.05mm')
    b.Add(u1)
    u1.SetReference('U1')
    u1.SetValue('STC8G1K17A')
    u1.SetPosition(V(20.17, 12.65))
    u1.Flip(u1.GetPosition(), False)
    pin_net = {1: 'CLK', 2: 'VCC', 3: 'DATA_U', 4: 'GND',
               5: 'ISP_RX', 6: 'ISP_TX', 7: 'DATA', 8: 'RST', 9: 'GND'}
    for p in u1.Pads():
        num = p.GetNumber()
        if num in ('1', '2', '3', '4', '5', '6', '7', '8', '9'):
            p.SetNet(nets[pin_net[int(num)]])
        elif num == '':
            p.SetNet(nets['GND'])

    b.Save(os.path.join(out, 'stc8g_fpc.kicad_pcb'))
    print('saved stc8g_fpc.kicad_pcb')

if __name__ == '__main__':
    main()
