#!/usr/bin/env python3
"""Generate KiCad 8 PCB files for the STC8G production FPC and the
SIM-105-ARP8 download board.

These are placed/netlisted boards (no tracks).  Import into EasyEDA Pro,
then route, replace placeholder footprints with the LCSC/JLC ones and run DRC.
"""
import os
import uuid

NS = uuid.UUID("8f1c2a44-7a1e-4b2e-9a3c-5d6e7f809102")


def U(name):
    return str(uuid.uuid5(NS, name))


class Board:
    def __init__(self, name):
        self.name = name
        self.lines = []
        self.nets = []          # (num, name)
        self.footprints = []
        self.graphics = []

    def net(self, num, name):
        self.nets.append((num, name))

    def line(self, x1, y1, x2, y2, layer="Edge.Cuts", width=0.1):
        self.graphics.append(
            f'  (gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f})'
            f' (stroke (width {width}) (type solid)) (layer "{layer}")'
            f' (uuid "{U(self.name + "line" + str(len(self.graphics)))}"))'
        )

    def text(self, s, x, y, layer="F.SilkS", size=1.0):
        self.graphics.append(
            f'  (gr_text "{s}" (at {x:.4f} {y:.4f}) (layer "{layer}")'
            f' (uuid "{U(self.name + "text" + str(len(self.graphics)))}")'
            f' (effects (font (size {size} {size}) (thickness 0.15))))'
        )

    def footprint(self, name, layer, ref, value, pads, ox=0.0, oy=0.0,
                  lcsc=None, attr="smd"):
        """pads: list of dicts with num,x,y,w,h,net,shape,drill
        x/y are absolute board coordinates."""
        player = "F" if layer == "F" else "B"
        cu = "F.Cu" if player == "F" else "B.Cu"
        mask = "F.Mask" if player == "F" else "B.Mask"
        paste = "F.Paste" if player == "F" else "B.Paste"
        silk = "F.SilkS" if player == "F" else "B.SilkS"
        fab = "F.Fab" if player == "F" else "B.Fab"
        out = []
        out.append(f'  (footprint "{name}" (layer "{cu}") (uuid "{U(self.name + name + ref)}") (at {ox:.4f} {oy:.4f})')
        out.append(f'    (property "Reference" "{ref}" (at 0 0) (layer "{silk}") (uuid "{U(self.name + ref + "ref")}") (effects (font (size 1 1) (thickness 0.15))))')
        out.append(f'    (property "Value" "{value}" (at 0 0) (layer "{fab}") (uuid "{U(self.name + ref + "val")}") (effects (font (size 1 1) (thickness 0.15))))')
        if lcsc:
            out.append(f'    (property "LCSC" "{lcsc}" (at 0 0) (layer "{fab}") (uuid "{U(self.name + ref + "lcsc")}") (hide yes) (effects (font (size 1 1) (thickness 0.15))))')
        out.append(f'    (attr {attr})')
        for p in pads:
            num = str(p["num"])
            if player == "B":
                lx = ox - p["x"]
            else:
                lx = p["x"] - ox
            ly = p["y"] - oy
            shape = p.get("shape", "roundrect")
            drill = p.get("drill")
            netn = p.get("net")
            netline = ""
            if netn is not None:
                netline = f' (net {netn[0]} "{netn[1]}")'
            if drill:
                out.append(f'    (pad "{num}" thru_hole {shape} (at {lx:.4f} {ly:.4f}) (size {p["w"]:.4f} {p["h"]:.4f}) (drill {drill:.4f}) (layers "*.Cu" "*.Mask"){netline} (pintype "passive") (uuid "{U(self.name + ref + num)}"))')
            else:
                out.append(f'    (pad "{num}" smd {shape} (at {lx:.4f} {ly:.4f}) (size {p["w"]:.4f} {p["h"]:.4f}) (layers "{cu}" "{mask}" "{paste}") (roundrect_rratio 0.1){netline} (pintype "passive") (uuid "{U(self.name + ref + num)}"))')
        out.append('  )')
        self.footprints.extend(out)

    def write(self, path):
        hdr = []
        hdr.append('(kicad_pcb')
        hdr.append('  (version 20240108)')
        hdr.append('  (generator "pcbnew")')
        hdr.append('  (generator_version "8.0")')
        hdr.append('  (general (thickness 1.6))')
        hdr.append('  (paper "A4")')
        hdr.append('  (layers')
        hdr.append('    (0 "F.Cu" signal)')
        hdr.append('    (2 "B.Cu" signal)')
        hdr.append('    (5 "F.SilkS" user "F.Silkscreen")')
        hdr.append('    (7 "B.SilkS" user "B.Silkscreen")')
        hdr.append('    (1 "F.Mask" user)')
        hdr.append('    (3 "B.Mask" user)')
        hdr.append('    (13 "F.Paste" user)')
        hdr.append('    (15 "B.Paste" user)')
        hdr.append('    (25 "Edge.Cuts" user)')
        hdr.append('    (31 "F.CrtYd" user "F.Courtyard")')
        hdr.append('    (29 "B.CrtYd" user "B.Courtyard")')
        hdr.append('    (35 "F.Fab" user)')
        hdr.append('    (33 "B.Fab" user)')
        hdr.append('  )')
        hdr.append('  (setup (pad_to_mask_clearance 0))')
        hdr.append('  (net 0 "")')
        for num, name in self.nets:
            hdr.append(f'  (net {num} "{name}")')
        body = hdr + self.graphics + self.footprints + [')']
        text = "\n".join(body) + "\n"
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        # basic paren/quote check
        depth = 0
        instr = False
        esc = False
        for ch in text:
            if instr:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    instr = False
            else:
                if ch == '"':
                    instr = True
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth < 0:
                        raise SystemExit("unbalanced ) in " + path)
        if depth != 0 or instr:
            raise SystemExit(f"bad sexp in {path}: depth={depth} instr={instr}")
        print(path, "ok", len(text), "bytes")


def pad(num, x, y, w, h, net=None, shape="roundrect", drill=None):
    return {"num": num, "x": x, "y": y, "w": w, "h": h, "net": net,
            "shape": shape, "drill": drill}


def build_fpc():
    b = Board("stc8g_fpc")
    for n, name in [(1, "VCC"), (2, "GND"), (3, "CLK"), (4, "RST"),
                    (5, "DATA"), (6, "DATA_U"), (7, "ISP_RX"), (8, "ISP_TX"),
                    (9, "VPP")]:
        b.net(n, name)
    N = {name: (n, name) for n, name in
         [(1, "VCC"), (2, "GND"), (3, "CLK"), (4, "RST"), (5, "DATA"),
          (6, "DATA_U"), (7, "ISP_RX"), (8, "ISP_TX"), (9, "VPP")]}
    # 25 x 15 mm, 3 mm chamfer at bottom-right, KiCad y down
    pts = [(0, 15), (0, 0), (25, 0), (25, 12), (22, 15), (0, 15)]
    for i in range(len(pts) - 1):
        b.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
    # phone side (F.Cu), pads 2-9 + pad 1
    f_pads = [
        pad(1, 8.9915, 7.1825, 4.191, 10.795, N["GND"]),
        pad(2, 4.4670, 3.1084, 4.0, 2.5, N["VCC"]),
        pad(3, 4.4670, 5.8356, 4.0, 2.5, N["RST"]),
        pad(4, 4.4670, 8.5628, 4.0, 2.5, N["CLK"]),
        pad(5, 4.4670, 11.2900, 4.0, 2.5, N["ISP_RX"]),
        pad(6, 13.5160, 11.2900, 4.0, 2.5, N["ISP_TX"]),
        pad(7, 13.5160, 8.5628, 4.0, 2.5, N["DATA"]),
        pad(8, 13.5160, 5.8356, 4.0, 2.5, N["VPP"]),
        pad(9, 13.5160, 3.1084, 4.0, 2.5, N["GND"]),
    ]
    b.footprint("SIM2_F", "F", "U2", "SIM2", f_pads)
    # user side (B.Cu), pads 10-15
    b_pads = [
        pad(10, 4.4670, 3.1084, 4.0, 2.5, N["VCC"]),
        pad(11, 4.4670, 5.8356, 4.0, 2.5, N["RST"]),
        pad(12, 4.4670, 8.5628, 4.0, 2.5, N["CLK"]),
        pad(13, 13.5160, 8.5628, 4.0, 2.5, N["DATA_U"]),
        pad(14, 13.5160, 5.8356, 4.0, 2.5, N["VPP"]),
        pad(15, 13.5160, 3.1084, 4.0, 2.5, N["GND"]),
    ]
    b.footprint("SIM2_B", "B", "U2B", "SIM2_B", b_pads)
    # STC8G DFN8 on the user side; centre kept at the original U1 area
    cx, cy = 20.17, 12.65
    rows = [cy - 0.975, cy - 0.325, cy + 0.325, cy + 0.975]
    u1 = [
        pad(1, cx - 1.35, rows[0], 0.6, 0.4, N["CLK"]),
        pad(2, cx - 1.35, rows[1], 0.6, 0.4, N["VCC"]),
        pad(3, cx - 1.35, rows[2], 0.6, 0.4, N["DATA_U"]),
        pad(4, cx - 1.35, rows[3], 0.6, 0.4, N["GND"]),
        pad(5, cx + 1.35, rows[3], 0.6, 0.4, N["ISP_RX"]),
        pad(6, cx + 1.35, rows[2], 0.6, 0.4, N["ISP_TX"]),
        pad(7, cx + 1.35, rows[1], 0.6, 0.4, N["DATA"]),
        pad(8, cx + 1.35, rows[0], 0.6, 0.4, N["RST"]),
        pad("EP", cx, cy, 1.7, 2.3, N["GND"]),
    ]
    b.footprint("DFN8_STC8G", "B", "U1", "STC8G1K17A", u1)
    b.text("PHONE SIDE 8P", 12.5, 13.8, "F.SilkS", 0.8)
    b.text("USER SIDE 6P + U1", 12.5, 6.0, "B.SilkS", 0.8)
    b.text("25 x 15 mm", 2.0, 1.0, "F.SilkS", 0.8)
    return b


def build_download():
    b = Board("download_board")
    nets = [(1, "VBUS"), (2, "GND"), (3, "+3V3"), (4, "VCC_CARD"),
            (5, "ISP_RX"), (6, "ISP_TX"), (7, "UART_TX"), (8, "UART_RX"),
            (9, "USB_DP"), (10, "USB_DM"), (11, "CC1"), (12, "CC2"),
            (13, "V3"), (14, "LED_A"), (15, "TP_RST"), (16, "TP_CLK"),
            (17, "TP_VPP"), (18, "TP_IO")]
    for n, name in nets:
        b.net(n, name)
    N = {name: (n, name) for n, name in nets}
    # 45 x 30 mm
    pts = [(0, 0), (45, 0), (45, 30), (0, 30), (0, 0)]
    for i in range(len(pts) - 1):
        b.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
    # J1 SIM-105-ARP8 placeholder; replace with the LCSC footprint in EasyEDA.
    sx, sy = 7.0, 7.0
    j1 = [
        pad("C1", sx + 4.467, sy + 11.892, 2.0, 1.7, N["VCC_CARD"]),
        pad("C2", sx + 4.467, sy + 9.164, 2.0, 1.7, N["TP_RST"]),
        pad("C3", sx + 4.467, sy + 6.437, 2.0, 1.7, N["TP_CLK"]),
        pad("C4", sx + 4.467, sy + 3.710, 2.0, 1.7, N["ISP_RX"]),
        pad("C5", sx + 13.516, sy + 11.892, 2.0, 1.7, N["GND"]),
        pad("C6", sx + 13.516, sy + 9.164, 2.0, 1.7, N["TP_VPP"]),
        pad("C7", sx + 13.516, sy + 6.437, 2.0, 1.7, N["TP_IO"]),
        pad("C8", sx + 13.516, sy + 3.710, 2.0, 1.7, N["ISP_TX"]),
        pad("M1", sx, sy, 2.2, 2.8, None),
        pad("M2", sx + 29.9, sy, 2.2, 2.8, None),
        pad("M3", sx, sy + 17.35, 2.2, 2.8, None),
        pad("M4", sx + 29.9, sy + 17.35, 2.2, 2.8, None),
    ]
    b.footprint("SIM105_ARP8", "F", "J1", "SIM-105-ARP8", j1, sx, sy,
                lcsc="C920195")
    # CH340N SOP-8
    ux, uy = 36.0, 8.0
    ch = [
        pad(1, ux - 2.7, uy + 1.905, 0.6, 1.5, N["+3V3"]),
        pad(2, ux - 2.7, uy + 0.635, 0.6, 1.5, N["GND"]),
        pad(3, ux - 2.7, uy - 0.635, 0.6, 1.5, N["UART_TX"]),
        pad(4, ux - 2.7, uy - 1.905, 0.6, 1.5, N["UART_RX"]),
        pad(5, ux + 2.7, uy - 1.905, 0.6, 1.5, N["V3"]),
        pad(6, ux + 2.7, uy - 0.635, 0.6, 1.5, N["USB_DP"]),
        pad(7, ux + 2.7, uy + 0.635, 0.6, 1.5, N["USB_DM"]),
        pad(8, ux + 2.7, uy + 1.905, 0.6, 1.5, None),
    ]
    b.footprint("SOP-8_CH340N", "F", "U2", "CH340N", ch, ux, uy)
    # LDO SOT-23 (placeholder pinout; verify against the chosen LCSC part)
    lx, ly = 36.0, 20.0
    ldo = [
        pad(1, lx - 1.0, ly - 0.95, 1.0, 0.6, N["GND"]),
        pad(2, lx - 1.0, ly + 0.95, 1.0, 0.6, N["VBUS"]),
        pad(3, lx + 1.0, ly, 1.0, 0.6, N["+3V3"]),
    ]
    b.footprint("SOT-23_LDO", "F", "U3", "3.3V LDO", ldo, lx, ly)
    # USB-C 16P placeholder (replace with the LCSC footprint)
    cx, cy = 5.0, 26.0
    usb = []
    usb_nets = ["GND", "VBUS", "CC1", "USB_DP", "USB_DM", None,
                "VBUS", "GND", "GND", "VBUS", "CC2", "USB_DP",
                "USB_DM", None, "VBUS", "GND"]
    for i, name in enumerate(usb_nets):
        usb.append(pad(i + 1, cx + 0.25 + i * 0.5, cy, 0.3, 1.0,
                       N[name] if name else None))
    for i, (dx, dy) in enumerate([(0, -2), (15, -2), (0, 2), (15, 2)]):
        usb.append(pad("S%d" % (i + 1), cx + dx, cy + dy, 1.5, 1.5,
                       N["GND"], shape="circle", drill=0.8))
    b.footprint("USB-C-16P", "F", "J2", "USB-C", usb, cx, cy)

    def passive(ref, value, x, y, net1, net2, size="0603"):
        if size == "0603":
            pw, ph, off = 0.8, 0.95, 0.75
        else:
            pw, ph, off = 1.0, 1.2, 0.95
        p = [pad(1, x - off, y, pw, ph, net1),
             pad(2, x + off, y, pw, ph, net2)]
        b.footprint("R_C_%s" % size, "F", ref, value, p, x, y)

    passive("R1", "330R", 29.0, 14.0, N["UART_TX"], N["ISP_RX"])
    passive("R2", "330R", 29.0, 16.0, N["UART_RX"], N["ISP_TX"])
    passive("R3", "10k", 24.0, 10.0, N["VCC_CARD"], N["ISP_RX"])
    passive("R4", "10k", 24.0, 12.0, N["VCC_CARD"], N["ISP_TX"])
    passive("R5", "5.1k", 10.0, 26.0, N["CC1"], N["GND"])
    passive("R6", "5.1k", 13.0, 26.0, N["CC2"], N["GND"])
    passive("R7", "1k", 40.0, 24.0, N["+3V3"], N["LED_A"])
    passive("C1", "100nF", 32.0, 11.0, N["V3"], N["GND"])
    passive("C2", "10uF", 42.0, 21.0, N["VBUS"], N["GND"], "0805")
    passive("C3", "10uF", 42.0, 23.0, N["+3V3"], N["GND"], "0805")
    passive("C4", "100nF", 38.0, 15.0, N["+3V3"], N["GND"])
    # power switch
    sw = [pad(1, 7.0, 3.0, 1.5, 1.2, N["+3V3"]),
          pad(2, 11.0, 3.0, 1.5, 1.2, N["VCC_CARD"])]
    b.footprint("SW_2P", "F", "SW1", "POWER", sw, 9.0, 3.0)
    # LED
    led = [pad(1, 38.5, 27.0, 0.8, 0.95, N["LED_A"]),
           pad(2, 40.0, 27.0, 0.8, 0.95, N["GND"])]
    b.footprint("LED_0603", "F", "D1", "LED", led, 39.25, 27.0)
    # test points
    for ref, x, y, name in [("TP1", 25.0, 20.0, "TP_RST"),
                            ("TP2", 27.0, 20.0, "TP_CLK"),
                            ("TP3", 29.0, 20.0, "TP_VPP"),
                            ("TP4", 31.0, 20.0, "TP_IO")]:
        b.footprint("TP", "F", ref, name,
                    [pad(1, x, y, 1.2, 1.2, N[name], shape="circle")], x, y)
    b.text("SIM-105-ARP8 UART ISP", 4.0, 1.5, "F.SilkS", 0.8)
    b.text("3.3V / USB-C", 33.0, 1.5, "F.SilkS", 0.8)
    return b


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    fpc = build_fpc()
    fpc.write(os.path.join(here, "stc8g_fpc.kicad_pcb"))
    dl = build_download()
    out = os.path.join(here, "..", "..", "sim105-download-board", "kicad")
    os.makedirs(out, exist_ok=True)
    dl.write(os.path.abspath(os.path.join(out, "download_board.kicad_pcb")))


if __name__ == "__main__":
    main()
