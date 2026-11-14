#!/usr/bin/env python3
"""2FF (mini-SIM) breakout card generator.

A 25 x 15 mm, 0.8 mm plug-in SIM card that exposes the ISO 7816-2 contacts
to six solder pads at the outer end, so a 6-wire pigtail can feed the
STC8G test board's 6-pin FPC connector (J1).

Contact geometry is from ISO/IEC 7816-2: the plug-in UICC is the ID-1
25 x 15 mm area starting 6.25 mm from the ID-1 left edge and 16.48 mm from
the ID-1 top edge; contact rows are 2.54 mm apart, columns 7.62 mm apart,
each contact at least 2.0 x 1.7 mm.

Outputs: out/gerber/*.gbr + zip, out/pcb_top.svg/pdf, out/mechanical.svg/pdf,
out/netlist.csv, out/bom.csv, out/drc.txt.

2-layer board, only the top copper is used; fabrication finish must be ENIG.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "out"))
sys.path.insert(0, HERE)
from strokefont import text_strokes, text_width

CARD_W, CARD_H = 15.0, 25.0
CHAMFER = 3.0
CORNER_R = 0.6
CLEAR = 0.20
TRACE_W = 0.30


# ------------------------------------------------------------------ geometry --
def arc(cx, cy, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def card_outline():
    """Counter-clockwise outline, chamfer at (0,0), R0.6 other corners."""
    p = []
    p += [(CHAMFER, 0.0)]
    p += [(CARD_W - CORNER_R, 0.0)]
    p += arc(CARD_W - CORNER_R, CORNER_R, CORNER_R, -90, 0)
    p += [(CARD_W, CARD_H - CORNER_R)]
    p += arc(CARD_W - CORNER_R, CARD_H - CORNER_R, CORNER_R, 0, 90)
    p += [(CORNER_R, CARD_H)]
    p += arc(CORNER_R, CARD_H - CORNER_R, CORNER_R, 90, 180)
    p += [(0.0, CHAMFER)]
    # back to the start along the chamfer
    return p


OUTLINE = card_outline()


def poly_edges(poly):
    return [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]


def seg_point_dist(a, b, p):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.hypot(p[0] - ax, p[1] - ay)
    t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2
    t = max(0.0, min(1.0, t))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def seg_seg_dist(a, b, c, d):
    best = min(seg_point_dist(a, b, c), seg_point_dist(a, b, d),
               seg_point_dist(c, d, a), seg_point_dist(c, d, b))

    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if ((cr(c, d, a) > 0) != (cr(c, d, b) > 0)) and \
       ((cr(a, b, c) > 0) != (cr(a, b, d) > 0)):
        return 0.0
    return best


def point_in_poly(pt, poly):
    x, y = pt
    inside = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y):
            if x1 + (y - y1) * (x2 - x1) / (y2 - y1) > x:
                inside = not inside
    return inside


# ------------------------------------------------------------------- design --
# 2FF contact positions derived from ISO 7816-2 (see module docstring).
CX_L, CX_R = 4.00, 11.62          # left edges of the two columns
CW, CH = 2.00, 1.70               # contact size
ROW_Y = [20.55, 18.01, 15.47, 12.93]   # bottom edge of each row (y-up)

CONTACTS = [
    # name, column, row, net
    ("C1", "L", 0, "VCC"),
    ("C2", "L", 1, "RST"),
    ("C3", "L", 2, "CLK"),
    ("C4", "L", 3, "NC"),
    ("C5", "R", 0, "GND"),
    ("C6", "R", 1, "VPP"),
    ("C7", "R", 2, "IO"),
    ("C8", "R", 3, "NC"),
]

OUT_PADS = [
    # number, x, net, label
    (1, 3.5, "CLK", "CLK"),
    (2, 5.5, "RST", "RST"),
    (3, 7.5, "VCC", "VCC"),
    (4, 9.5, "GND", "GND"),
    (5, 11.5, "VPP", "VPP"),
    (6, 13.5, "IO", "I/O"),
]
OUT_Y = 2.6
OUT_W, OUT_H = 1.5, 2.4

ROUTES = [
    ("VCC", [(5.60, 21.40), (7.60, 21.40), (7.60, 10.50), (7.50, 7.00), (7.50, OUT_Y)]),
    ("RST", [(5.60, 18.86), (7.00, 18.86), (7.00, 10.50), (5.50, 7.50), (5.50, OUT_Y)]),
    ("CLK", [(5.60, 16.32), (6.40, 16.32), (6.40, 10.50), (3.50, 8.50), (3.50, OUT_Y)]),
    ("GND", [(12.00, 21.40), (9.90, 21.40), (9.90, 10.50), (9.50, 8.00), (9.50, OUT_Y)]),
    ("VPP", [(12.00, 18.86), (10.50, 18.86), (10.50, 10.50), (11.50, 7.50), (11.50, OUT_Y)]),
    ("IO",  [(12.00, 16.32), (11.10, 16.32), (11.10, 10.50), (13.50, 8.50), (13.50, OUT_Y)]),
]


class Pad:
    def __init__(self, ref, net, cx, cy, w, h):
        self.ref, self.net = ref, net
        self.cx, self.cy, self.w, self.h = cx, cy, w, h

    def rect(self):
        return [(self.cx - self.w / 2, self.cy - self.h / 2),
                (self.cx + self.w / 2, self.cy - self.h / 2),
                (self.cx + self.w / 2, self.cy + self.h / 2),
                (self.cx - self.w / 2, self.cy + self.h / 2)]


PADS = []
for name, col, row, net in CONTACTS:
    x0 = CX_L if col == "L" else CX_R
    PADS.append(Pad(name, net, x0 + CW / 2, ROW_Y[row] + CH / 2, CW, CH))
for num, x, net, label in OUT_PADS:
    PADS.append(Pad(f"P{num}", net, x, OUT_Y, OUT_W, OUT_H))


class Trace:
    def __init__(self, net, pts):
        self.net, self.pts = net, pts


TRACES = [Trace(n, p) for n, p in ROUTES]

# silk: output numbers and legend
SILK = []
for num, x, net, label in OUT_PADS:
    SILK += text_strokes(label, x + 0.28, 5.10, 0.60, angle=90)
SILK += text_strokes("2FF BREAKOUT", 1.9, 23.6, 0.75)
# contact names in the middle gap (small)
for name, col, row, net in CONTACTS:
    x = 7.0 if col == "L" else 10.6
    y = ROW_Y[row] + 0.55
    SILK += text_strokes(name, x, y, 0.55)

# bottom-side legend, mirrored so it reads from the bottom
SILK_BOTTOM = []
for txt, y in [("1 CLK   2 RST", 20.6),
               ("3 VCC   4 GND", 19.4),
               ("5 VPP   6 I/O", 18.2),
               ("to J1  4 5 6 1 2 3", 17.0),
               ("2FF SIM BREAKOUT", 6.0)]:
    strokes = text_strokes(txt, 1.0, y, 0.55)
    SILK_BOTTOM += [[(CARD_W - x, yy) for x, yy in poly] for poly in strokes]


# -------------------------------------------------------------------- checks --
def pad_poly(p):
    return p.rect()


def poly_poly_dist(p, q):
    best = 1e9
    for a, b in poly_edges(p):
        for c, d in poly_edges(q):
            best = min(best, seg_seg_dist(a, b, c, d))
        for c in q:
            best = min(best, seg_point_dist(a, b, c))
    for a in p:
        for c, d in poly_edges(q):
            best = min(best, seg_point_dist(c, d, a))
    return best


def pad_seg_gap(p, seg):
    a, b = (seg[0], seg[1]), (seg[2], seg[3])
    poly = pad_poly(p)
    best = 1e9
    for c, d in poly_edges(poly):
        best = min(best, seg_seg_dist(c, d, a, b))
    if point_in_poly(a, poly) or point_in_poly(b, poly):
        return 0.0
    return best


def check():
    bad = []
    # pad-pad
    for i in range(len(PADS)):
        for j in range(i + 1, len(PADS)):
            if PADS[i].net == PADS[j].net or "NC" in (PADS[i].net, PADS[j].net):
                continue
            d = poly_poly_dist(pad_poly(PADS[i]), pad_poly(PADS[j]))
            if d < CLEAR:
                bad.append(("pad", PADS[i].ref, PADS[j].ref, d))
    # pad-trace
    for p in PADS:
        for t in TRACES:
            if t.net == p.net or p.net == "NC":
                continue
            for a, b in zip(t.pts, t.pts[1:]):
                d = pad_seg_gap(p, (a[0], a[1], b[0], b[1])) - TRACE_W / 2
                if d < CLEAR:
                    bad.append(("pad-trace", p.ref, t.net, d))
    # trace-trace
    for i in range(len(TRACES)):
        for j in range(i + 1, len(TRACES)):
            if TRACES[i].net == TRACES[j].net:
                continue
            for a, b in zip(TRACES[i].pts, TRACES[i].pts[1:]):
                for c, d in zip(TRACES[j].pts, TRACES[j].pts[1:]):
                    g = seg_seg_dist((a[0], a[1]), (b[0], b[1]),
                                     (c[0], c[1]), (d[0], d[1])) - TRACE_W
                    if g < CLEAR:
                        bad.append(("trace-trace", TRACES[i].net,
                                    TRACES[j].net, g))
    # edge
    for p in PADS:
        for pt in pad_poly(p):
            if not point_in_poly(pt, OUTLINE):
                bad.append(("outside", p.ref, "", 0.0))
            d = min(seg_point_dist(a, b, pt) for a, b in poly_edges(OUTLINE))
            if d < 0.30:
                bad.append(("edge-pad", p.ref, "", d))
    for t in TRACES:
        for a, b in zip(t.pts, t.pts[1:]):
            for pt in (a, b):
                if not point_in_poly(pt, OUTLINE):
                    bad.append(("outside", t.net, "", 0.0))
            for c, d in poly_edges(OUTLINE):
                g = seg_seg_dist(a, b, c, d) - TRACE_W / 2
                if g < 0.30:
                    bad.append(("edge-trace", t.net, "", g))
    return bad


def connectivity():
    # same-net pads must be joined by same-net traces
    from collections import defaultdict
    for net in {p.net for p in PADS if p.net != "NC"}:
        pads = [p for p in PADS if p.net == net]
        if len(pads) < 2:
            continue
        adj = {id(p): set() for p in pads}
        for t in TRACES:
            if t.net != net:
                continue
            touched = []
            for a, b in zip(t.pts, t.pts[1:]):
                for p in pads:
                    if pad_seg_gap(p, (a[0], a[1], b[0], b[1])) <= 1e-6:
                        if p not in touched:
                            touched.append(p)
            for p in touched:
                for q in touched:
                    if p is not q:
                        adj[id(p)].add(id(q))
        seen = set()
        stack = [id(pads[0])]
        while stack:
            k = stack.pop()
            if k in seen:
                continue
            seen.add(k)
            stack.extend(adj[k] - seen)
        for p in pads:
            if id(p) not in seen:
                return (net, p.ref)
    return None


# -------------------------------------------------------------------- gerber --
def gc(v):
    return str(int(round(v * 1_000_000)))


class Gerber:
    def __init__(self, fn, comment):
        self.b = [f"G04 {comment}*", f"%TF.FileFunction,{fn}*%",
                  "%FSLAX46Y46*%", "%MOMM*%", "%LPD*%"]
        self.aps, self.d = {}, 10

    def ap(self, key):
        if key not in self.aps:
            if key[0] == "R":
                self.b.append(
                    f"%ADD{self.d}R,{key[1]:.4f}X{key[2]:.4f}*%")
            else:
                self.b.append(f"%ADD{self.d}C,{key[1]:.4f}*%")
            self.aps[key] = self.d
            self.d += 1
        return self.aps[key]

    def flash(self, x, y, key):
        self.b += [f"D{self.ap(key)}*", f"X{gc(x)}Y{gc(y)}D03*"]

    def line(self, x1, y1, x2, y2, w):
        self.b += [f"D{self.ap(('C', w))}*",
                   f"X{gc(x1)}Y{gc(y1)}D02*", f"X{gc(x2)}Y{gc(y2)}D01*"]

    def polyline(self, pts, w):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], w)

    def save(self, path):
        self.b.append("M02*")
        open(path, "w").write("\n".join(self.b) + "\n")


def write_gerber():
    gdir = os.path.join(OUT, "gerber")
    os.makedirs(gdir, exist_ok=True)
    base = "SIM2FF_breakout"
    files = {}

    g = Gerber("Copper,L1,Top", "2FF SIM breakout top copper")
    for t in TRACES:
        g.polyline(t.pts, TRACE_W)
    for p in PADS:
        g.flash(p.cx, p.cy, ("R", p.w, p.h))
    files["F_Cu"] = (g, f"{base}-F_Cu.gbr")

    g = Gerber("Copper,L2,Bot", "2FF SIM breakout bottom copper (empty)")
    files["B_Cu"] = (g, f"{base}-B_Cu.gbr")

    g = Gerber("Soldermask,Top", "2FF SIM breakout top mask")
    for p in PADS:
        g.flash(p.cx, p.cy, ("R", p.w + 0.10, p.h + 0.10))
    files["F_Mask"] = (g, f"{base}-F_Mask.gbr")

    g = Gerber("Soldermask,Bot", "2FF SIM breakout bottom mask (empty)")
    files["B_Mask"] = (g, f"{base}-B_Mask.gbr")

    g = Gerber("Legend,Top", "2FF SIM breakout silk")
    for poly in SILK:
        g.polyline(poly, 0.13)
    files["F_Silkscreen"] = (g, f"{base}-F_Silkscreen.gbr")

    g = Gerber("Legend,Bot", "2FF SIM breakout bottom silk")
    for poly in SILK_BOTTOM:
        g.polyline(poly, 0.13)
    files["B_Silkscreen"] = (g, f"{base}-B_Silkscreen.gbr")

    g = Gerber("Profile,NP", "2FF SIM breakout outline")
    g.polyline(OUTLINE + [OUTLINE[0]], 0.10)
    files["Edge_Cuts"] = (g, f"{base}-Edge_Cuts.gbr")

    for fn, (g, name) in files.items():
        g.save(os.path.join(gdir, name))

    # no holes -> empty drill file for CAM tools
    with open(os.path.join(gdir, f"{base}-PTH.drl"), "w") as f:
        f.write("M48\n;2FF SIM breakout: no drilled holes\nMETRIC\n%\nM30\n")

    import zipfile
    zpath = os.path.join(gdir, "SIM2FF_breakout_gerber.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, (g, name) in files.items():
            z.write(os.path.join(gdir, name), name)
        z.write(os.path.join(gdir, f"{base}-PTH.drl"), f"{base}-PTH.drl")
    return zpath


# ---------------------------------------------------------------------- svg --
def sx(x, y):
    return f"{x:.3f},{CARD_H - y:.3f}"


def poly_svg(poly, fill, stroke="none", sw=0.0):
    pts = " ".join(sx(x, y) for x, y in poly)
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def svg_top(mech=False):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W*30}mm" '
         f'height="{CARD_H*30}mm" viewBox="-3 -3 {CARD_W+6} {CARD_H+6}">',
         f'<rect x="-3" y="-3" width="{CARD_W+6}" height="{CARD_H+6}" fill="#f4f1ea"/>']
    o.append(poly_svg(OUTLINE, "#1d3a2a" if not mech else "#ffffff",
                      "#3a7d3a", 0.12))
    if not mech:
        for t in TRACES:
            for a, b in zip(t.pts, t.pts[1:]):
                o.append(f'<line x1="{a[0]:.3f}" y1="{CARD_H-a[1]:.3f}" '
                         f'x2="{b[0]:.3f}" y2="{CARD_H-b[1]:.3f}" '
                         f'stroke="#c83232" stroke-width="{TRACE_W}" '
                         f'stroke-linecap="round"/>')
        for p in PADS:
            gold = p.ref.startswith("C")
            o.append(poly_svg(p.rect(), "#d4af37" if gold else "#c98f3d",
                              "#7a5220", 0.03))
        for poly in SILK:
            pts = " ".join(sx(x, y) for x, y in poly)
            o.append(f'<polyline points="{pts}" fill="none" stroke="#ffffff" '
                     f'stroke-width="0.13" stroke-linecap="round"/>')
    else:
        for p in PADS:
            o.append(poly_svg(p.rect(), "#e8d48a", "#333", 0.04))
        # dimensions
        o.append(f'<line x1="0" y1="-1.5" x2="{CARD_W}" y2="-1.5" '
                 f'stroke="#333" stroke-width="0.08"/>')
        o.append(f'<text x="{CARD_W/2}" y="-2.1" font-family="monospace" '
                 f'font-size="1.0" fill="#333" text-anchor="middle">15.0 mm</text>')
        o.append(f'<line x1="{CARD_W+1.5}" y1="0" x2="{CARD_W+1.5}" y2="{CARD_H}" '
                 f'stroke="#333" stroke-width="0.08"/>')
        o.append(f'<text x="{CARD_W+2.7}" y="{CARD_H/2}" font-family="monospace" '
                 f'font-size="1.0" fill="#333" text-anchor="middle" '
                 f'transform="rotate(-90 {CARD_W+2.7} {CARD_H/2})">25.0 mm</text>')
        o.append(f'<line x1="0.2" y1="26.8" x2="1.2" y2="25.4" stroke="#c33" '
                 f'stroke-width="0.08"/>')
        o.append(f'<text x="0.4" y="27.3" font-family="monospace" font-size="0.9" '
                 f'fill="#c33">3 x 3 chamfer</text>')
        o.append(f'<text x="0.3" y="1.2" font-family="monospace" '
                 f'font-size="0.8" fill="#333">contacts this end (phone side)</text>')
        o.append(f'<text x="0.3" y="24.6" font-family="monospace" '
                 f'font-size="0.8" fill="#333">solder pads this end</text>')
    o.append("</svg>")
    return "\n".join(o)


def svg_bottom():
    """Bottom view seen from below (x mirrored, so bottom silk reads normally)."""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W*30}mm" '
         f'height="{CARD_H*30}mm" viewBox="-3 -3 {CARD_W+6} {CARD_H+6}">',
         f'<rect x="-3" y="-3" width="{CARD_W+6}" height="{CARD_H+6}" fill="#f4f1ea"/>']

    def mx(x, y):
        return f"{CARD_W - x:.3f},{CARD_H - y:.3f}"

    pts = " ".join(mx(x, y) for x, y in OUTLINE)
    o.append(f'<polygon points="{pts}" fill="#223028" stroke="#3a7d3a" stroke-width="0.12"/>')
    for poly in SILK_BOTTOM:
        pts = " ".join(mx(x, y) for x, y in poly)
        o.append(f'<polyline points="{pts}" fill="none" stroke="#ffffff" '
                 f'stroke-width="0.13" stroke-linecap="round"/>')
    o.append("</svg>")
    return "\n".join(o)


def write_svg(path, txt):
    open(path, "w").write(txt)


def main():
    os.makedirs(OUT, exist_ok=True)
    bad = check()
    open(os.path.join(OUT, "drc.txt"), "w").write(
        f"pads={len(PADS)} traces={len(TRACES)}\n"
        f"clearance/edge violations: {len(bad)}\n" +
        "".join(f"  {b}\n" for b in bad))
    if bad:
        print("ERRORS:", bad[:10])
        return 1
    if connectivity():
        print("OPEN:", connectivity())
        return 1

    z = write_gerber()
    write_svg(os.path.join(OUT, "pcb_top.svg"), svg_top(False))
    write_svg(os.path.join(OUT, "pcb_bottom.svg"), svg_bottom())
    write_svg(os.path.join(OUT, "mechanical.svg"), svg_top(True))

    import csv
    with open(os.path.join(OUT, "netlist.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Net", "Pads"])
        for net in ("CLK", "RST", "VCC", "GND", "VPP", "IO"):
            pins = [p.ref for p in PADS if p.net == net]
            w.writerow([net, " ".join(pins)])
    with open(os.path.join(OUT, "bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Qty", "Note"])
        w.writerow(["2FF breakout PCB", 1,
                    "2-layer 0.8 mm, ENIG, 25x15 mm"])
        w.writerow(["6P 1.0 mm FPC pigtail", 1,
                    "connector to J1, bare wires to this card"])
    print("ok:", z)
    return 0


if __name__ == "__main__":
    sys.exit(main())
