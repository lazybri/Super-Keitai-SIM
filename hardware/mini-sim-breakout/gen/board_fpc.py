#!/usr/bin/env python3
"""2FF mini-SIM breakout with an on-card 6P 1.0 mm FPC connector.

Same 25 x 15 mm card as board.py, but instead of solder pads it carries the
same 6P 1.0 mm FPC connector footprint used on the STC8G test board J1, so a
standard double-ended 6P 1.0 mm FPC cable connects the two boards directly.

The connector pin order is the test board's J1 order, so the cable is 1:1:
  pin1 GND, pin2 VPP/NC, pin3 I/O, pin4 CLK, pin5 RST, pin6 VCC.
The card uses 2 layers with 6 vias to cross the two contact columns.

FABRICATE: 2 layers, 0.8 mm, ENIG.  The connector adds height; check that the
phone's SIM slot/tray closes before soldering the connector.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board as b   # geometry, Pad/Trace, Gerber, stroke font, outline

OUT = os.path.normpath(os.path.join(HERE, "..", "out", "fpc"))
CLEAR = 0.20
TRACE_W = 0.30
VIA_D, VIA_DRILL = 0.60, 0.30

CARD_W, CARD_H = b.CARD_W, b.CARD_H
OUTLINE = b.OUTLINE

# --- connector footprint: same "1.0-6P CTXJ-H2.5" as the test board J1 ------
# local pads from the original EasyEDA footprint, origin at (8.5, 4.6)
CONN_X, CONN_Y = 8.5, 4.6
CONN_PINS = [
    (1, -2.5, 1.05, "GND"),
    (2, -1.5, 1.05, "VPP"),
    (3, -0.5, 1.05, "IO"),
    (4, 0.5, 1.05, "CLK"),
    (5, 1.5, 1.05, "RST"),
    (6, 2.5, 1.05, "VCC"),
]
CONN_MECH = [(-5.0, -1.25), (5.0, -1.25)]

PADS = []
for name, col, row, net in b.CONTACTS:
    x0 = b.CX_L if col == "L" else b.CX_R
    PADS.append(b.Pad(name, net, x0 + b.CW / 2,
                      b.ROW_Y[row] + b.CH / 2, b.CW, b.CH))
for num, lx, ly, net in CONN_PINS:
    PADS.append(b.Pad(f"P{num}", net, CONN_X + lx, CONN_Y + ly, 0.60, 2.50))
for i, (lx, ly) in enumerate(CONN_MECH, 1):
    PADS.append(b.Pad(f"M{i}", "GND", CONN_X + lx, CONN_Y + ly, 2.20, 2.80))

def connector_fit_ok(cx, cy):
    """Mechanical keep-out policy for the FPC connector origin (cx, cy).

    TODO(human): implement this placement check.  It is the one mechanical
    decision the generator cannot make for you, because it depends on your
    phone's SIM tray and on the real connector height.

    Things worth checking (the footprint constants are CONN_MECH, CARD_W/H,
    and the 3 x 3 chamfer at the card's lower-left corner):
      - the left mech pad, centred at (cx - 5.0, cy - 1.25) and 2.2 x 2.8 mm,
        must stay clear of the chamfer line x + y >= 3.0;
      - the right mech pad at (cx + 5.0, cy - 1.25) must stay >= 0.3 mm
        inside x = CARD_W;
      - the connector body extends roughly 1.5 mm below the mech pads, so the
        card must still have room above y = 0 for the FPC to exit;
      - top-side height (card 0.8 mm + connector ~1.2-1.5 mm) versus the
        phone slot's ~1 mm clearance is a user decision, not a PCB rule.

    Return (True, "") when the placement is acceptable, or (False, reason).
    """
    return True, ""


# --- routing ---------------------------------------------------------------
TOP = [
    # left column contacts -> connector pins on the top layer
    ("VCC", [(5.60, 21.40), (7.60, 21.40), (7.60, 10.30),
             (11.00, 10.30), (11.00, 5.65)]),
    ("RST", [(5.60, 18.86), (7.00, 18.86), (7.00, 9.60),
             (10.00, 9.60), (10.00, 5.65)]),
    ("CLK", [(5.60, 16.32), (6.40, 16.32), (6.40, 8.90),
             (9.00, 8.90), (9.00, 5.65)]),
    # right column contacts down to the first via row
    ("GND", [(12.00, 21.40), (9.70, 21.40), (9.70, 11.00)]),
    ("VPP", [(12.00, 18.86), (10.50, 18.86), (10.50, 11.00)]),
    ("IO",  [(12.00, 16.32), (11.30, 16.32), (11.30, 11.00)]),
    # via row to connector pins
    ("GND", [(6.00, 7.50), (6.00, 5.65)]),
    ("VPP", [(7.00, 7.50), (7.00, 5.65)]),
    ("IO",  [(8.00, 7.50), (8.00, 5.65)]),
    # connector shell / mech pads to GND
    ("GND", [(3.50, 3.35), (13.50, 3.35)]),
    ("GND", [(6.00, 5.65), (6.00, 3.35)]),
]
BOTTOM = [
    ("GND", [(9.70, 11.00), (9.70, 9.70), (6.00, 9.70), (6.00, 7.50)]),
    ("VPP", [(10.50, 11.00), (10.50, 8.90), (7.00, 8.90), (7.00, 7.50)]),
    ("IO",  [(11.30, 11.00), (11.30, 8.10), (8.00, 8.10), (8.00, 7.50)]),
]
VIAS = [
    (9.70, 11.00, "GND"), (10.50, 11.00, "VPP"), (11.30, 11.00, "IO"),
    (6.00, 7.50, "GND"), (7.00, 7.50, "VPP"), (8.00, 7.50, "IO"),
]

TRACES = [(n, "L1", pts) for n, pts in TOP] + \
         [(n, "L4", pts) for n, pts in BOTTOM]


# --- silk ------------------------------------------------------------------
SILK = []
SILK += b.text_strokes("2FF FPC", 3.6, 23.6, 0.75)
# pin names above the connector pads, rotated, small
for num, lx, ly, net in CONN_PINS:
    x = CONN_X + lx
    label = {"GND": "G", "VPP": "P", "IO": "I", "CLK": "C",
             "RST": "R", "VCC": "V"}[net]
    SILK += b.text_strokes(label, x + 0.26, 7.9, 0.55, angle=90)

SILK_BOTTOM = []
for txt, y in [("1 GND   2 VPP", 20.5),
               ("3 I/O   4 CLK", 19.2),
               ("5 RST   6 VCC", 17.9),
               ("straight FPC to J1", 16.2),
               ("2FF FPC BREAKOUT", 6.0)]:
    strokes = b.text_strokes(txt, 1.2, y, 0.50)
    SILK_BOTTOM += [[(CARD_W - x, yy) for x, yy in poly] for poly in strokes]


# --- geometry helpers ------------------------------------------------------
def pad_rect(p):
    return [(p.cx - p.w / 2, p.cy - p.h / 2), (p.cx + p.w / 2, p.cy - p.h / 2),
            (p.cx + p.w / 2, p.cy + p.h / 2), (p.cx - p.w / 2, p.cy + p.h / 2)]


def pad_pad(a, c):
    return b.poly_poly_dist(pad_rect(a), pad_rect(c))


def pad_seg(p, seg):
    return b.pad_seg_gap(p, seg)


def seg_seg(a, c):
    return b.seg_seg_dist((a[0], a[1]), (a[2], a[3]), (c[0], c[1]), (c[2], c[3]))


def seg_via(seg, v):
    return b.seg_point_dist((seg[0], seg[1]), (seg[2], seg[3]), (v[0], v[1])) \
        - TRACE_W / 2 - VIA_D / 2


def via_pad(v, p):
    if b.point_in_poly((v[0], v[1]), pad_rect(p)):
        return 0.0
    return min(b.seg_point_dist(a, c, (v[0], v[1]))
               for a, c in b.poly_edges(pad_rect(p))) - VIA_D / 2


def check():
    bad = []
    for i in range(len(PADS)):
        for j in range(i + 1, len(PADS)):
            if PADS[i].net == PADS[j].net or "NC" in (PADS[i].net, PADS[j].net):
                continue
            d = pad_pad(PADS[i], PADS[j])
            if d < CLEAR:
                bad.append(("pad", PADS[i].ref, PADS[j].ref, d))
    for t in TRACES:
        net, layer, pts = t
        for a, c in zip(pts, pts[1:]):
            seg = (a[0], a[1], c[0], c[1])
            for p in PADS:
                if p.net == net or p.net == "NC":
                    continue
                d = pad_seg(p, seg) - TRACE_W / 2
                if d < CLEAR:
                    bad.append(("pad-trace", p.ref, net, d))
            for v in VIAS:
                if v[2] == net:
                    continue
                d = seg_via(seg, v)
                if d < CLEAR:
                    bad.append(("via-trace", f"via{ v[0]},{v[1]}", net, d))
    for i in range(len(TRACES)):
        for j in range(i + 1, len(TRACES)):
            if TRACES[i][1] != TRACES[j][1] or TRACES[i][0] == TRACES[j][0]:
                continue
            if TRACES[i][0] == "NC" or TRACES[j][0] == "NC":
                continue
            for a, c in zip(TRACES[i][2], TRACES[i][2][1:]):
                for e, f in zip(TRACES[j][2], TRACES[j][2][1:]):
                    g = seg_seg((a[0], a[1], c[0], c[1]),
                                (e[0], e[1], f[0], f[1])) - TRACE_W
                    if g < CLEAR:
                        bad.append(("trace-trace", TRACES[i][0], TRACES[j][0], g))
    for v in VIAS:
        for p in PADS:
            if p.net == v[2] or p.net == "NC":
                continue
            d = via_pad(v, p)
            if d < CLEAR:
                bad.append(("via-pad", f"{v[0]},{v[1]}", p.ref, d))
    # edge
    for p in PADS:
        for pt in pad_rect(p):
            if not b.point_in_poly(pt, OUTLINE):
                bad.append(("outside", p.ref, "", 0.0))
            d = min(b.seg_point_dist(a, c, pt) for a, c in b.poly_edges(OUTLINE))
            if d < 0.30:
                bad.append(("edge-pad", p.ref, "", d))
    for v in VIAS:
        if not b.point_in_poly((v[0], v[1]), OUTLINE):
            bad.append(("outside", "via", "", 0.0))
        d = min(b.seg_point_dist(a, c, (v[0], v[1]))
                for a, c in b.poly_edges(OUTLINE)) - VIA_D / 2
        if d < 0.30:
            bad.append(("edge-via", f"{v[0]},{v[1]}", "", d))
    for net, layer, pts in TRACES:
        for a, c in zip(pts, pts[1:]):
            for pt in (a, c):
                if not b.point_in_poly(pt, OUTLINE):
                    bad.append(("outside", net, "", 0.0))
            for e, f in b.poly_edges(OUTLINE):
                g = b.seg_seg_dist(a, c, e, f) - TRACE_W / 2
                if g < 0.30:
                    bad.append(("edge-trace", net, "", g))
    return bad


def connectivity():
    """Union pads / trace segments / vias of the same net if they touch."""
    from collections import defaultdict
    nets = {p.net for p in PADS if p.net != "NC"}
    for net in nets:
        nodes = []           # (kind, layer, object)
        for p in PADS:
            if p.net == net:
                nodes.append(("pad", "L1", p))
        for t in TRACES:
            if t[0] == net:
                for a, c in zip(t[2], t[2][1:]):
                    nodes.append(("seg", t[1], (a[0], a[1], c[0], c[1])))
        for v in VIAS:
            if v[2] == net:
                nodes.append(("via", "BOTH", (v[0], v[1])))
        n = len(nodes)
        parent = list(range(n))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, c):
            ra, rc = find(a), find(c)
            if ra != rc:
                parent[rc] = ra

        def touch(x, y):
            kx, lx, ox = x
            ky, ly, oy = y
            if kx == "via" or ky == "via":
                if kx == "via" and ky == "via":
                    return False
                v = ox if kx == "via" else oy
                o = oy if kx == "via" else ox
                ko = ky if kx == "via" else kx
                if ko == "pad":
                    return via_pad(v, o) <= 1e-6
                if ko == "seg":
                    return seg_via(o, v) <= 1e-6
                return False
            if lx != ly:
                return False
            if kx == "pad" and ky == "pad":
                return pad_pad(ox, oy) <= 1e-6
            if kx == "pad" and ky == "seg":
                return pad_seg(ox, oy) <= 1e-6
            if kx == "seg" and ky == "pad":
                return pad_seg(oy, ox) <= 1e-6
            if kx == "seg" and ky == "seg":
                return seg_seg(ox, oy) <= 1e-6
            return False

        for i in range(n):
            for j in range(i + 1, n):
                if touch(nodes[i], nodes[j]):
                    union(i, j)
        pads = [i for i, nd in enumerate(nodes) if nd[0] == "pad"]
        if len(pads) > 1:
            r0 = find(pads[0])
            for i in pads[1:]:
                if find(i) != r0:
                    return (net, nodes[pads[0]][2].ref, nodes[i][2].ref)
    return None


# --- gerber ----------------------------------------------------------------
def write_gerber():
    gdir = os.path.join(OUT, "gerber")
    os.makedirs(gdir, exist_ok=True)
    base = "SIM2FF_fpc"
    files = {}

    g = b.Gerber("Copper,L1,Top", "2FF FPC breakout top")
    for net, layer, pts in TRACES:
        if layer == "L1":
            g.polyline(pts, TRACE_W)
    for p in PADS:
        g.flash(p.cx, p.cy, ("R", p.w, p.h))
    for v in VIAS:
        g.flash(v[0], v[1], ("C", VIA_D))
    files["F_Cu"] = (g, f"{base}-F_Cu.gbr")

    g = b.Gerber("Copper,L2,Bot", "2FF FPC breakout bottom")
    for net, layer, pts in TRACES:
        if layer == "L4":
            g.polyline(pts, TRACE_W)
    for v in VIAS:
        g.flash(v[0], v[1], ("C", VIA_D))
    files["B_Cu"] = (g, f"{base}-B_Cu.gbr")

    g = b.Gerber("Soldermask,Top", "2FF FPC breakout top mask")
    for p in PADS:
        g.flash(p.cx, p.cy, ("R", p.w + 0.10, p.h + 0.10))
    files["F_Mask"] = (g, f"{base}-F_Mask.gbr")

    g = b.Gerber("Soldermask,Bot", "2FF FPC breakout bottom mask")
    files["B_Mask"] = (g, f"{base}-B_Mask.gbr")

    g = b.Gerber("Legend,Top", "2FF FPC breakout silk")
    for poly in SILK:
        g.polyline(poly, 0.13)
    files["F_Silkscreen"] = (g, f"{base}-F_Silkscreen.gbr")

    g = b.Gerber("Legend,Bot", "2FF FPC breakout bottom silk")
    for poly in SILK_BOTTOM:
        g.polyline(poly, 0.13)
    files["B_Silkscreen"] = (g, f"{base}-B_Silkscreen.gbr")

    g = b.Gerber("Profile,NP", "2FF FPC breakout outline")
    g.polyline(OUTLINE + [OUTLINE[0]], 0.10)
    files["Edge_Cuts"] = (g, f"{base}-Edge_Cuts.gbr")

    for fn, (gg, name) in files.items():
        gg.save(os.path.join(gdir, name))

    with open(os.path.join(gdir, f"{base}-PTH.drl"), "w") as f:
        f.write("M48\n;2FF FPC breakout: 0.30 mm vias\nMETRIC\nT1C0.300\n%\n"
                "G90\nT1\n")
        for v in VIAS:
            f.write(f"X{v[0]:.3f}Y{v[1]:.3f}\n")
        f.write("M30\n")

    import zipfile
    zpath = os.path.join(gdir, "SIM2FF_fpc_gerber.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, (gg, name) in files.items():
            z.write(os.path.join(gdir, name), name)
        z.write(os.path.join(gdir, f"{base}-PTH.drl"), f"{base}-PTH.drl")
    return zpath


# --- svg -------------------------------------------------------------------
def sx(x, y):
    return f"{x:.3f},{CARD_H - y:.3f}"


def poly_svg(poly, fill, stroke="none", sw=0.0):
    pts = " ".join(sx(x, y) for x, y in poly)
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def svg_top():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W*30}mm" '
         f'height="{CARD_H*30}mm" viewBox="-3 -3 {CARD_W+6} {CARD_H+6}">',
         f'<rect x="-3" y="-3" width="{CARD_W+6}" height="{CARD_H+6}" fill="#f4f1ea"/>']
    o.append(poly_svg(OUTLINE, "#1d3a2a", "#3a7d3a", 0.12))
    for net, layer, pts in TRACES:
        col = "#c83232" if layer == "L1" else "#2a5db0"
        for a, c in zip(pts, pts[1:]):
            o.append(f'<line x1="{a[0]:.3f}" y1="{CARD_H-a[1]:.3f}" '
                     f'x2="{c[0]:.3f}" y2="{CARD_H-c[1]:.3f}" stroke="{col}" '
                     f'stroke-width="{TRACE_W}" stroke-linecap="round"/>')
    for v in VIAS:
        o.append(f'<circle cx="{v[0]:.3f}" cy="{CARD_H-v[1]:.3f}" '
                 f'r="{VIA_D/2:.3f}" fill="#8a8a8a" stroke="#555" stroke-width="0.02"/>')
    for p in PADS:
        gold = p.ref.startswith("C")
        o.append(poly_svg(pad_rect(p), "#d4af37" if gold else "#c98f3d",
                          "#7a5220", 0.03))
    for poly in SILK:
        pts = " ".join(sx(x, y) for x, y in poly)
        o.append(f'<polyline points="{pts}" fill="none" stroke="#ffffff" '
                 f'stroke-width="0.13" stroke-linecap="round"/>')
    o.append("</svg>")
    return "\n".join(o)


def svg_bottom():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W*30}mm" '
         f'height="{CARD_H*30}mm" viewBox="-3 -3 {CARD_W+6} {CARD_H+6}">',
         f'<rect x="-3" y="-3" width="{CARD_W+6}" height="{CARD_H+6}" fill="#f4f1ea"/>']

    def mx(x, y):
        return f"{CARD_W - x:.3f},{CARD_H - y:.3f}"
    o.append(f'<polygon points="{" ".join(mx(x, y) for x, y in OUTLINE)}" '
             f'fill="#223028" stroke="#3a7d3a" stroke-width="0.12"/>')
    # bottom traces, mirrored for the bottom view
    for net, layer, pts in TRACES:
        if layer != "L4":
            continue
        for a, c in zip(pts, pts[1:]):
            o.append(f'<line x1="{CARD_W-a[0]:.3f}" y1="{CARD_H-a[1]:.3f}" '
                     f'x2="{CARD_W-c[0]:.3f}" y2="{CARD_H-c[1]:.3f}" '
                     f'stroke="#2a5db0" stroke-width="{TRACE_W}" stroke-linecap="round"/>')
    for poly in SILK_BOTTOM:
        pts = " ".join(mx(x, y) for x, y in poly)
        o.append(f'<polyline points="{pts}" fill="none" stroke="#ffffff" '
                 f'stroke-width="0.13" stroke-linecap="round"/>')
    o.append("</svg>")
    return "\n".join(o)


def svg_mech():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W*30}mm" '
         f'height="{CARD_H*30}mm" viewBox="-4 -4 {CARD_W+8} {CARD_H+8}">',
         f'<rect x="-4" y="-4" width="{CARD_W+8}" height="{CARD_H+8}" fill="#f4f1ea"/>']
    o.append(poly_svg(OUTLINE, "#ffffff", "#3a7d3a", 0.12))
    for p in PADS:
        o.append(poly_svg(pad_rect(p), "#e8d48a", "#333", 0.04))
    for v in VIAS:
        o.append(f'<circle cx="{v[0]:.3f}" cy="{CARD_H-v[1]:.3f}" r="{VIA_D/2:.3f}" '
                 f'fill="#888"/>')
    o.append(f'<line x1="0" y1="-1.5" x2="{CARD_W}" y2="-1.5" '
             f'stroke="#333" stroke-width="0.08"/>')
    o.append(f'<text x="{CARD_W/2}" y="-2.2" font-family="monospace" '
             f'font-size="1.0" fill="#333" text-anchor="middle">15.0 mm</text>')
    o.append(f'<line x1="{CARD_W+1.5}" y1="0" x2="{CARD_W+1.5}" y2="{CARD_H}" '
             f'stroke="#333" stroke-width="0.08"/>')
    o.append(f'<text x="{CARD_W+2.7}" y="{CARD_H/2}" font-family="monospace" '
             f'font-size="1.0" fill="#333" text-anchor="middle" '
             f'transform="rotate(-90 {CARD_W+2.7} {CARD_H/2})">25.0 mm</text>')
    o.append(f'<line x1="0.2" y1="26.8" x2="1.2" y2="25.4" stroke="#c33" '
             f'stroke-width="0.08"/>')
    o.append(f'<text x="0.4" y="27.4" font-family="monospace" font-size="0.9" '
             f'fill="#c33">3 x 3 chamfer</text>')
    o.append(f'<text x="0.3" y="1.2" font-family="monospace" font-size="0.8" '
             f'fill="#333">contacts this end (phone side)</text>')
    o.append(f'<text x="0.3" y="17.4" font-family="monospace" font-size="0.8" '
             f'fill="#333">FPC connector this end (top side)</text>')
    o.append(f'<text x="{CARD_W/2}" y="24.3" font-family="monospace" '
             f'font-size="0.7" fill="#a33" text-anchor="middle">'
             f'connector height ~1.2-1.5 mm</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    os.makedirs(OUT, exist_ok=True)
    fit, why = connector_fit_ok(CONN_X, CONN_Y)
    if not fit:
        print("FIT:", why)
        return 1
    bad = check()
    open(os.path.join(OUT, "drc.txt"), "w").write(
        f"pads={len(PADS)} traces={len(TRACES)} vias={len(VIAS)}\n"
        f"violations: {len(bad)}\n" + "".join(f"  {x}\n" for x in bad))
    if bad:
        print("ERRORS:", bad[:12])
        return 1
    op = connectivity()
    if op:
        print("OPEN:", op)
        return 1
    z = write_gerber()
    open(os.path.join(OUT, "pcb_top.svg"), "w").write(svg_top())
    open(os.path.join(OUT, "pcb_bottom.svg"), "w").write(svg_bottom())
    open(os.path.join(OUT, "mechanical.svg"), "w").write(svg_mech())
    import csv
    netmap = {"VCC": [], "RST": [], "CLK": [], "GND": [], "VPP": [], "IO": []}
    for p in PADS:
        if p.net in netmap:
            netmap[p.net].append(p.ref)
    with open(os.path.join(OUT, "netlist.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Net", "Pads"])
        for k, v in netmap.items():
            w.writerow([k, " ".join(v)])
    with open(os.path.join(OUT, "bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Qty", "Note"])
        w.writerow(["2FF FPC breakout PCB", 1,
                    "2-layer 0.8 mm, ENIG, 25x15 mm"])
        w.writerow(["6P 1.0 mm FPC connector", 1,
                    "same series as test board J1, bottom contact"])
        w.writerow(["6P 1.0 mm double-ended FPC cable", 1,
                    "straight, 1:1 pin order"])
    print("ok:", z)
    return 0


if __name__ == "__main__":
    sys.exit(main())
