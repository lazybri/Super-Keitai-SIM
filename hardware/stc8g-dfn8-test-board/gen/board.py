#!/usr/bin/env python3
"""STC8G1K08A-DFN8 SIM test board generator.

Recreates the au Dual-SIM Test Board V0.6 mechanics (same 35 x 50 mm outline,
phone FPC, au/GSM SIM sockets, 5-pin header) with an STC8G1K08A-36I-DFN8.

Outputs (out/):
  gerber/*.gbr, gerber/*.drl, gerber/STC8G_test_board_gerber.zip
  schematic.svg / schematic.pdf
  pcb_top.svg, pcb_bottom.svg, pcb_assembly.svg (+ pdf)
  cpl.csv, netlist.csv, bom.csv
  drc.txt

4-layer stack: L1 signal, L2 GND plane, L3 VCC plane, L4 signal.
Units: mm, y-up, origin at board lower-left.
"""

import math
import os
import sys
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "out"))

# ---------------------------------------------------------------- geometry --

def rot(x, y, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (x * c - y * s, x * s + y * c)


def seg_point_dist(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / L2
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def seg_seg_dist(a, b, c, d):
    # sample-based is enough for the tiny clearances here
    best = min(seg_point_dist(*a, *b, *c), seg_point_dist(*a, *b, *d),
               seg_point_dist(*c, *d, *a), seg_point_dist(*c, *d, *b))
    # check intersection
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2 = cr(c, d, a), cr(c, d, b)
    d3, d4 = cr(a, b, c), cr(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return best


def rect_poly(cx, cy, w, h):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
            (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def poly_edges(poly):
    return [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]


def poly_poly_dist(p, q):
    best = 1e9
    for a, b in poly_edges(p):
        for c, d in poly_edges(q):
            best = min(best, seg_seg_dist(a, b, c, d))
        for c in q:
            best = min(best, seg_point_dist(*a, *b, *c))
    for a in p:
        for c, d in poly_edges(q):
            best = min(best, seg_point_dist(*c, *d, *a))
    return best


def point_in_poly(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xi > x:
                inside = not inside
    return inside


# ------------------------------------------------------------------- design --
BOARD_W, BOARD_H, BOARD_R = 35.0, 50.0, 1.0
CLEAR = 0.20          # copper-copper clearance
TRACE_W = 0.25
POWER_TRACE_W = 0.50

# footprint pad table: pin -> (x, y, shape, w, h, drill)
# shape: 'rect' | 'circle'; drill != 0 -> through hole
FOOTPRINTS = {
    "FPC6": {
        1: (-2.5, 1.05, "rect", 0.60, 2.50, 0),
        2: (-1.5, 1.05, "rect", 0.60, 2.50, 0),
        3: (-0.5, 1.05, "rect", 0.60, 2.50, 0),
        4: (0.5, 1.05, "rect", 0.60, 2.50, 0),
        5: (1.5, 1.05, "rect", 0.60, 2.50, 0),
        6: (2.5, 1.05, "rect", 0.60, 2.50, 0),
        7: (5.0, -1.25, "rect", 2.20, 2.80, 0),
        8: (-5.0, -1.25, "rect", 2.20, 2.80, 0),
    },
    "SIM6": {
        1: (-3.90, 6.30, "rect", 1.00, 1.50, 0),
        2: (-1.36, 6.30, "rect", 1.00, 1.50, 0),
        3: (1.18, 6.30, "rect", 1.00, 1.50, 0),
        4: (-3.90, -6.30, "rect", 1.00, 1.50, 0),
        5: (-1.36, -6.30, "rect", 1.00, 1.50, 0),
        6: (1.18, -6.30, "rect", 1.00, 1.50, 0),
        7: (7.65, 1.95, "rect", 2.00, 1.60, 0),
        8: (-7.65, 1.95, "rect", 2.00, 1.60, 0),
        9: (7.65, -0.75, "rect", 2.00, 1.60, 0),
        10: (-7.65, -0.75, "rect", 2.00, 1.60, 0),
    },
    "HDR2": {
        1: (-1.27, 0.0, "circle", 1.70, 1.70, 1.00),
        2: (1.27, 0.0, "circle", 1.70, 1.70, 1.00),
    },
    "HDR3": {
        1: (-2.54, 0.0, "circle", 1.70, 1.70, 1.00),
        2: (0.0, 0.0, "circle", 1.70, 1.70, 1.00),
        3: (2.54, 0.0, "circle", 1.70, 1.70, 1.00),
    },
    "HDR5": {
        1: (-5.08, 0.0, "circle", 1.70, 1.70, 1.00),
        2: (-2.54, 0.0, "circle", 1.70, 1.70, 1.00),
        3: (0.0, 0.0, "circle", 1.70, 1.70, 1.00),
        4: (2.54, 0.0, "circle", 1.70, 1.70, 1.00),
        5: (5.08, 0.0, "circle", 1.70, 1.70, 1.00),
    },
    "DFN8": {
        1: (-1.40, -0.975, "rect", 0.60, 0.40, 0),
        2: (-1.40, -0.325, "rect", 0.60, 0.40, 0),
        3: (-1.40, 0.325, "rect", 0.60, 0.40, 0),
        4: (-1.40, 0.975, "rect", 0.60, 0.40, 0),
        5: (1.40, 0.975, "rect", 0.60, 0.40, 0),
        6: (1.40, 0.325, "rect", 0.60, 0.40, 0),
        7: (1.40, -0.325, "rect", 0.60, 0.40, 0),
        8: (1.40, -0.975, "rect", 0.60, 0.40, 0),
        9: (0.0, 0.0, "rect", 1.70, 2.40, 0),   # exposed pad
    },
    "C0805": {
        1: (-0.95, 0.0, "rect", 1.00, 1.30, 0),
        2: (0.95, 0.0, "rect", 1.00, 1.30, 0),
    },
}

# ref: (footprint, x, y, angle, value, package, description)
PLACEMENTS = {
    "J1": ("FPC6", 5.5, 25.0, 270, "Phone FPC 6P", "FPC-1.0mm-6P", "phone side"),
    "J2": ("HDR5", 9.46, 44.75, 0, "V G C D K", "HDR-2.54-5P", "power/ISP/CLK header"),
    "U1": ("DFN8", 25.0, 44.75, 0, "STC8G1K08A/1K17A", "DFN-8-3x3-0.65", "MCU"),
    "U3": ("SIM6", 25.0, 11.75, 90, "USER SIM", "SIM-SMD", "user card socket"),
    "C1": ("C0805", 19.5, 46.6, 0, "100nF", "0805", "MCU decoupling"),
    "C2": ("C0805", 16.0, 8.0, 0, "100nF", "0805", "user card decoupling"),
}

NETS = {
    "J1": {1: "GND", 2: "NC", 3: "PHONE_IO", 4: "CLK", 5: "PHONE_RST",
           6: "VCC", 7: "GND", 8: "GND"},
    "J2": {1: "VCC", 2: "GND", 3: "CLK", 4: "P3_0", 5: "P3_1"},
    "U1": {1: "CLK", 2: "VCC", 3: "CARD_IO", 4: "GND", 5: "P3_0",
           6: "P3_1", 7: "PHONE_IO", 8: "PHONE_RST", 9: "GND"},
    "U3": {1: "VCC", 2: "PHONE_RST", 3: "CLK", 4: "GND", 5: "NC",
           6: "CARD_IO", 7: "GND", 8: "GND", 9: "GND", 10: "GND"},
    "C1": {1: "VCC", 2: "GND"},
    "C2": {1: "VCC", 2: "GND"},
}

# routes: list of (net, layer, [(x,y), ...])  (layer 'L1' or 'L4')
ROUTES = [
    # CLK
    ("CLK", "L1", [(6.55, 24.5), (8.19, 24.5)]),
    ("CLK", "L4", [(8.19, 12.93), (8.19, 44.75), (9.46, 44.75)]),
    ("CLK", "L1", [(8.19, 12.93), (18.7, 12.93)]),
    ("CLK", "L1", [(8.19, 42.5), (22.6, 42.5)]),
    ("CLK", "L4", [(22.6, 42.5), (22.6, 43.775)]),
    ("CLK", "L1", [(22.6, 43.775), (23.6, 43.775)]),
    # PHONE_IO
    ("PHONE_IO", "L1", [(6.55, 25.5), (10.73, 25.5)]),
    ("PHONE_IO", "L4", [(10.73, 25.5), (10.73, 40.0)]),
    ("PHONE_IO", "L1", [(10.73, 40.0), (27.2, 40.0)]),
    ("PHONE_IO", "L4", [(27.2, 40.0), (27.2, 44.425)]),
    ("PHONE_IO", "L1", [(27.2, 44.425), (26.4, 44.425)]),
    # PHONE_RST
    ("PHONE_RST", "L1", [(6.55, 23.5), (7.4, 23.5)]),
    ("PHONE_RST", "L4", [(7.4, 10.39), (7.4, 41.0)]),
    ("PHONE_RST", "L1", [(7.4, 10.39), (18.7, 10.39)]),
    ("PHONE_RST", "L1", [(7.4, 41.0), (28.6, 41.0)]),
    ("PHONE_RST", "L4", [(28.6, 41.0), (28.6, 43.775)]),
    ("PHONE_RST", "L1", [(28.6, 43.775), (26.4, 43.775)]),
    # CARD_IO: U1 P5.5 -> user SIM socket U3.6
    ("CARD_IO", "L1", [(23.6, 45.075), (22.7, 45.075)]),
    ("CARD_IO", "L4", [(22.7, 45.075), (22.7, 46.4)]),
    ("CARD_IO", "L1", [(22.7, 46.4), (34.3, 46.4)]),
    ("CARD_IO", "L4", [(34.3, 46.4), (34.3, 12.93)]),
    ("CARD_IO", "L1", [(34.3, 12.93), (31.3, 12.93)]),
    # P3_0
    ("P3_0", "L1", [(26.4, 45.725), (27.2, 45.725)]),
    ("P3_0", "L4", [(27.2, 45.725), (27.2, 49.3)]),
    ("P3_0", "L1", [(27.2, 49.3), (12.0, 49.3)]),
    ("P3_0", "L4", [(12.0, 49.3), (12.0, 44.75)]),
    # P3_1
    ("P3_1", "L1", [(26.4, 45.075), (28.6, 45.075)]),
    ("P3_1", "L4", [(28.6, 45.075), (28.6, 48.2)]),
    ("P3_1", "L1", [(28.6, 48.2), (14.54, 48.2)]),
    ("P3_1", "L4", [(14.54, 48.2), (14.54, 44.75)]),
]

# explicit signal vias (x, y, net) for route bends
SIGNAL_VIAS = [
    # CLK
    (8.19, 24.5, "CLK"), (8.19, 12.93, "CLK"),
    (8.19, 42.5, "CLK"), (22.6, 42.5, "CLK"), (22.6, 43.775, "CLK"),
    # PHONE_IO
    (10.73, 25.5, "PHONE_IO"), (10.73, 40.0, "PHONE_IO"),
    (27.2, 40.0, "PHONE_IO"), (27.2, 44.425, "PHONE_IO"),
    # PHONE_RST
    (7.4, 23.5, "PHONE_RST"),
    (7.4, 10.39, "PHONE_RST"), (7.4, 41.0, "PHONE_RST"),
    (28.6, 41.0, "PHONE_RST"), (28.6, 43.775, "PHONE_RST"),
    # CARD_IO
    (34.3, 46.4, "CARD_IO"), (22.7, 46.4, "CARD_IO"),
    (22.7, 45.075, "CARD_IO"), (34.3, 12.93, "CARD_IO"),
    # P3_0 / P3_1
    (27.2, 45.725, "P3_0"), (27.2, 49.3, "P3_0"), (12.0, 49.3, "P3_0"),
    (28.6, 45.075, "P3_1"), (28.6, 48.2, "P3_1"), (14.54, 48.2, "P3_1"),
]

VIA_D, VIA_DRILL = 0.60, 0.30


# --------------------------------------------------------------- model ------
@dataclass
class Pad:
    ref: str
    pin: int
    net: str
    x: float
    y: float
    shape: str
    w: float
    h: float
    drill: float
    layer: str          # 'L1' (SMD) or 'THT'

    def poly(self):
        if self.shape == "circle":
            return circle_poly(self.x, self.y, self.w / 2, 24)
        return rect_poly(self.x, self.y, self.w, self.h)


def circle_poly(cx, cy, r, n=24):
    return [(cx + r * math.cos(2 * math.pi * i / n),
             cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


PADS = []
for ref, (fp, px, py, ang, val, pkg, desc) in PLACEMENTS.items():
    for pin, (lx, ly, shape, w, h, drill) in FOOTPRINTS[fp].items():
        dx, dy = rot(lx, ly, ang)
        if abs(ang) % 180 == 90:
            w, h = h, w
        net = NETS[ref].get(pin, "NC")
        PADS.append(Pad(ref, pin, net, px + dx, py + dy, shape, w, h, drill,
                        "THT" if drill else "L1"))


@dataclass
class Trace:
    net: str
    layer: str
    width: float
    pts: list


TRACES = []
for net, layer, pts in ROUTES:
    TRACES.append(Trace(net, layer, TRACE_W, pts))


@dataclass
class Via:
    x: float
    y: float
    net: str
    d: float = VIA_D
    drill: float = VIA_DRILL


VIAS = [Via(x, y, n) for x, y, n in SIGNAL_VIAS]


# ------------------------------------------------------------- auto power ---
def _pad_seg_gap(pad, seg):
    """Copper gap from a pad to a trace segment (no trace width applied)."""
    sx1, sy1, sx2, sy2 = seg
    if pad.shape == "circle":
        return max(0.0, seg_point_dist(sx1, sy1, sx2, sy2, pad.x, pad.y) - pad.w / 2)
    poly = pad.poly()
    best = 1e9
    for a, b in poly_edges(poly):
        best = min(best, seg_seg_dist(a, b, (sx1, sy1), (sx2, sy2)))
    if point_in_poly((sx1, sy1), poly) or point_in_poly((sx2, sy2), poly):
        return 0.0
    return best


def _pad_point_gap(pad, px, py):
    if pad.shape == "circle":
        return max(0.0, math.hypot(px - pad.x, py - pad.y) - pad.w / 2)
    poly = pad.poly()
    best = 1e9
    for a, b in poly_edges(poly):
        best = min(best, seg_point_dist(a[0], a[1], b[0], b[1], px, py))
    if point_in_poly((px, py), poly):
        return 0.0
    return best


def feature_clearance(f, g):
    """Copper-to-copper gap between two features on a shared layer."""
    fk, fo = f
    gk, go = g
    if fk == "pad" and gk == "pad":
        return poly_poly_dist(fo.poly(), go.poly())
    if fk == "pad" and gk == "trace":
        return _pad_seg_gap(fo, go[0:4]) - go[4] / 2
    if fk == "trace" and gk == "pad":
        return _pad_seg_gap(go, fo[0:4]) - fo[4] / 2
    if fk == "pad" and gk == "via":
        return _pad_point_gap(fo, go.x, go.y) - go.d / 2
    if fk == "via" and gk == "pad":
        return _pad_point_gap(go, fo.x, fo.y) - fo.d / 2
    if fk == "trace" and gk == "trace":
        return seg_seg_dist((fo[0], fo[1]), (fo[2], fo[3]),
                            (go[0], go[1]), (go[2], go[3])) \
            - fo[4] / 2 - go[4] / 2
    if fk == "trace" and gk == "via":
        return seg_point_dist(fo[0], fo[1], fo[2], fo[3], go.x, go.y) \
            - fo[4] / 2 - go.d / 2
    if fk == "via" and gk == "trace":
        return seg_point_dist(go[0], go[1], go[2], go[3], fo.x, fo.y) \
            - go[4] / 2 - fo.d / 2
    if fk == "via" and gk == "via":
        return math.hypot(fo.x - go.x, fo.y - go.y) - fo.d / 2 - go.d / 2
    return 9.0


def layers_of(pad):
    return ("L1", "L4") if pad.layer == "THT" else ("L1",)


def via_layers(via):
    return ("L1", "L4")


def collect_layer_features(layer, extra_vias=()):
    feats = []
    for p in PADS:
        if layer in layers_of(p):
            feats.append((p.net, ("pad", p)))
    for t in TRACES:
        if t.layer == layer:
            for a, b in zip(t.pts, t.pts[1:]):
                feats.append((t.net, ("trace", (a[0], a[1], b[0], b[1], t.width))))
    for v in list(VIAS) + list(extra_vias):
        if layer in via_layers(v):
            feats.append((v.net, ("via", v)))
    return feats


def check_clearance(verbose=True):
    bad = []
    for layer in ("L1", "L4"):
        feats = collect_layer_features(layer)
        for i in range(len(feats)):
            ni, fi = feats[i]
            for j in range(i + 1, len(feats)):
                nj, fj = feats[j]
                if ni == nj or ni == "NC" or nj == "NC":
                    continue
                d = feature_clearance(fi, fj)
                if d < CLEAR - 1e-6:
                    bad.append((layer, ni, nj, d, fi, fj))
    if verbose:
        for layer, ni, nj, d, fi, fj in sorted(bad, key=lambda z: z[3]):
            print(f"  DRC {layer} {ni}/{nj} gap={d:.3f}")
    return bad


# auto-place a via + stub for each SMD pad of VCC/GND
def auto_power_vias():
    placed = []
    order = [p for p in PADS if p.net in ("VCC", "GND") and p.layer == "L1"]
    # larger pads first so small ones can dodge them
    order.sort(key=lambda p: -p.w * p.h)
    for pad in order:
        best = None
        r0 = max(pad.w, pad.h) / 2
        for r in [r0 + 0.55, r0 + 0.75, r0 + 1.0, r0 + 1.3]:
            for k in range(24):
                a = math.radians(k * 15)
                vx = pad.x + r * math.cos(a)
                vy = pad.y + r * math.sin(a)
                if not (0.6 < vx < BOARD_W - 0.6 and 0.6 < vy < BOARD_H - 0.6):
                    continue
                v = Via(vx, vy, pad.net)
                # candidate stub from pad centre to via
                stub = Trace(pad.net, "L1", TRACE_W,
                             [(pad.x, pad.y), (vx, vy)])
                if stub_ok(pad, v, stub, placed):
                    best = (v, stub)
                    break
            if best:
                break
        if best:
            placed.append(best)
    return placed


def stub_ok(pad, via, stub, placed):
    stubf = ("trace", (stub.pts[0][0], stub.pts[0][1],
                       stub.pts[1][0], stub.pts[1][1], stub.width))
    for layer in ("L1", "L4"):
        for n, f in collect_layer_features(layer):
            if n == pad.net:
                continue
            d1 = feature_clearance(("via", via), f)
            if d1 < CLEAR:
                return False
            if layer == "L1":
                d2 = feature_clearance(stubf, f)
                if d2 < CLEAR:
                    return False
    # and against candidate vias already chosen
    for v2, s2 in placed:
        if v2.net != via.net:
            if math.hypot(v2.x - via.x, v2.y - via.y) < VIA_D + CLEAR:
                return False
    return True


# --------------------------------------------------------------- outlines --
def rounded_rect_poly(w, h, r, n=8):
    pts = []
    centers = [(w - r, h - r, 0), (r, h - r, 90), (r, r, 180), (w - r, r, 270)]
    for cx, cy, a0 in centers:
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


BOARD_POLY = rounded_rect_poly(BOARD_W, BOARD_H, BOARD_R)


def edge_check(margin=0.30, verbose=True):
    bad = []
    for p in PADS:
        for x, y in p.poly():
            if not (margin <= x <= BOARD_W - margin and margin <= y <= BOARD_H - margin):
                bad.append((f"{p.ref}.{p.pin}", x, y))
                break
    for v in VIAS:
        if not (margin + v.d / 2 <= v.x <= BOARD_W - margin - v.d / 2 and
                margin + v.d / 2 <= v.y <= BOARD_H - margin - v.d / 2):
            bad.append((f"via {v.net}", v.x, v.y))
    for t in TRACES:
        for a, b in zip(t.pts, t.pts[1:]):
            for x, y in (a, b):
                if not (margin <= x <= BOARD_W - margin and
                        margin <= y <= BOARD_H - margin):
                    bad.append((f"trace {t.net}", x, y))
                    break
    if verbose:
        for n, x, y in bad:
            print(f"  EDGE {n} at ({x:.2f},{y:.2f})")
    return bad


# ------------------------------------------------------------ connectivity --
def net_connectivity(verbose=True):
    """Build a per-net copper graph and report disconnected pads."""
    from collections import defaultdict
    per = defaultdict(list)          # net -> [(feat, layer_set)]

    for p in PADS:
        if p.net != "NC":
            lys = set(layers_of(p))
            if p.net in ("VCC", "GND") and p.layer == "THT":
                lys.add("PLANE")
            per[p.net].append((("pad", p), lys))
    for t in TRACES:
        for a, b in zip(t.pts, t.pts[1:]):
            per[t.net].append((("trace", (a[0], a[1], b[0], b[1], t.width)),
                               {t.layer}))
    for v in VIAS:
        per[v.net].append((("via", v), {"L1", "L4", "PLANE"}))

    problems = []
    for net, lst in per.items():
        n = len(lst)
        parent = list(range(n))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        for i in range(n):
            fi, li = lst[i]
            for j in range(i + 1, n):
                fj, lj = lst[j]
                if not (li & lj):
                    continue
                if feature_clearance(fi, fj) <= 1e-6:
                    union(i, j)

        if net in ("VCC", "GND"):
            plane_pts = [i for i, (f, l) in enumerate(lst)
                         if "PLANE" in l and
                         (f[0] == "via" or
                          (f[0] == "pad" and f[1].layer == "THT"))]
            for k in plane_pts[1:]:
                union(plane_pts[0], k)

        pad_idx = [i for i, (f, l) in enumerate(lst) if f[0] == "pad"]
        if len(pad_idx) > 1:
            r0 = find(pad_idx[0])
            for i in pad_idx[1:]:
                if find(i) != r0:
                    problems.append((net, lst[pad_idx[0]][0], lst[i][0]))
    if verbose:
        for net, f1, f2 in problems:
            def desc(f):
                if f[0] == "pad":
                    return f"{f[1].ref}.{f[1].pin}({f[1].x:.2f},{f[1].y:.2f})"
                if f[0] == "via":
                    return f"via({f[1].x:.2f},{f[1].y:.2f})"
                return "trace"
            print(f"  OPEN {net}: {desc(f1)} .. {desc(f2)}")
    return problems


# ------------------------------------------------------------------- svg ----
SVG_COLORS = {
    "L1": "#c83232", "L4": "#2a5db0", "GND": "#3a7d3a", "VCC": "#c79a1a",
    "silk": "#f2f2f2", "pad": "#b07a3a", "via": "#9a9a9a",
}


def _sx(x, y):
    return f"{x:.3f},{BOARD_H - y:.3f}"


def _poly_svg(poly, fill, stroke="none", sw=0.0):
    pts = " ".join(_sx(x, y) for x, y in poly)
    return (f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{sw}"/>')


def svg_board(layer_view="top", show_silk=True, show_refs=True):
    w, h = BOARD_W, BOARD_H
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*20}mm" '
           f'height="{h*20}mm" viewBox="0 0 {w} {h}">',
           f'<rect x="0" y="0" width="{w}" height="{h}" fill="#101418"/>']
    # board substrate
    out.append(_poly_svg(BOARD_POLY, "#1b2a20" if layer_view == "solder"
                         else "#223028", "#7ab87a", 0.15))
    # copper
    if layer_view in ("top", "assembly"):
        layers = ["L1"]
    elif layer_view == "bottom":
        layers = ["L4"]
    else:
        layers = []
    for t in TRACES:
        if t.layer in layers:
            for a, b in zip(t.pts, t.pts[1:]):
                out.append(f'<line x1="{a[0]:.3f}" y1="{BOARD_H-a[1]:.3f}" '
                           f'x2="{b[0]:.3f}" y2="{BOARD_H-b[1]:.3f}" '
                           f'stroke="{SVG_COLORS[t.layer]}" '
                           f'stroke-width="{t.width}" stroke-linecap="round"/>')
    for p in PADS:
        if layer_view == "bottom" and p.layer != "THT":
            continue
        color = SVG_COLORS["pad"] if layer_view == "assembly" else "#c98f3d"
        out.append(_poly_svg(p.poly(), color, "#e0c080", 0.03))
    for v in VIAS:
        out.append(f'<circle cx="{v.x:.3f}" cy="{BOARD_H-v.y:.3f}" r="{v.d/2:.3f}" '
                   f'fill="#8a8a8a" stroke="#d0d0d0" stroke-width="0.02"/>')
    if show_silk:
        for ref, (fp, x, y, ang, val, pkg, desc) in PLACEMENTS.items():
            if show_refs:
                out.append(f'<text x="{x:.3f}" y="{BOARD_H-y-1.6:.3f}" '
                           f'font-family="monospace" font-size="1.3" '
                           f'fill="{SVG_COLORS["silk"]}" text-anchor="middle">'
                           f'{ref}</text>')
    out.append("</svg>")
    return "\n".join(out)


def write_svg(path, txt):
    with open(path, "w") as f:
        f.write(txt)


# ------------------------------------------------------------------ silk ----
from strokefont import text_strokes, text_width


def centered_strokes(txt, cx, y, h=1.0, angle=0):
    return text_strokes(txt, cx - text_width(txt, h) / 2, y, h, angle=angle)


def silk_top():
    S = []

    def rect(x1, y1, x2, y2):
        S.append([(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)])

    # component outlines
    rect(3.0, 21.6, 8.2, 28.4)            # J1 body
    rect(3.3, 43.7, 15.6, 45.8)           # J2 body
    rect(23.0, 43.2, 27.0, 46.3)          # U1 body
    rect(18.2, 3.8, 31.8, 19.7)           # U3 body
    for ref, (fp, x, y, ang, val, pkg, desc) in PLACEMENTS.items():
        if fp == "C0805":
            rect(x - 0.9, y - 0.75, x + 0.9, y + 0.75)

    # pin-1 markers
    S.append([(22.9, 42.9), (23.5, 42.9), (23.2, 43.4), (22.9, 42.9)])  # U1
    S.append([(3.2, 21.9), (3.8, 21.9), (3.5, 22.4), (3.2, 21.9)])      # J1

    # labels
    for txt, x, y, h, ang in [
        ("J1", 6.2, 18.9, 1.0, 0),
        ("PHONE", 10.0, 31.6, 1.1, 0),
        ("J2", 3.0, 46.1, 1.0, 0),
        ("U1", 27.3, 46.2, 1.0, 0),
        ("USER CARD", 19.0, 20.6, 0.9, 0),
        ("C1", 19.5, 48.2, 0.9, 0),
        ("C2", 16.0, 9.7, 0.9, 0),
    ]:
        S += text_strokes(txt, x, y, h, angle=ang)

    for txt, cx, y in [("V", 4.38, 42.9), ("G", 6.92, 42.9),
                       ("C", 9.46, 42.9), ("D", 12.0, 42.9),
                       ("K", 14.54, 42.9)]:
        S += centered_strokes(txt, cx, y, 1.1)

    # vertical board title on the left edge
    S += text_strokes("STC8G1K08A-DFN8 SIM TEST V1.0", 1.4, 7.0, 0.85, angle=90)
    return S


def silk_bottom():
    S = text_strokes("STC8G DFN8 TEST BOTTOM", 4.0, 47.4, 1.0)
    # mirror about the text centre so it reads correctly from the bottom
    w = text_width("STC8G DFN8 TEST BOTTOM", 1.0)
    cx = 4.0 + w / 2
    return [[(2 * cx - x, y) for x, y in poly] for poly in S]


def silk_svg(S, color="#e8e8e8"):
    out = []
    for poly in S:
        pts = " ".join(_sx(x, y) for x, y in poly)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" '
                   f'stroke-width="0.16" stroke-linecap="round"/>')
    return "\n".join(out)


# ---------------------------------------------------------------- gerber ----
def _gc(v):
    """Gerber 4.6 coordinate."""
    n = int(round(v * 1_000_000))
    return str(n)


class Gerber:
    def __init__(self, file_function):
        self.b = ["G04 STC8G1K08A DFN8 SIM test board*"]
        self.b.append(f"%TF.FileFunction,{file_function}*%")
        self.b.append("%FSLAX46Y46*%")
        self.b.append("%MOMM*%")
        self.b.append("%LPD*%")
        self.aps = {}
        self.dcode = 10

    def ap(self, key):
        if key not in self.aps:
            kind = key[0]
            if kind == "C":
                self.b.append(f"%ADD{self.dcode}C,{key[1]:.4f}*%")
            elif kind == "R":
                self.b.append(f"%ADD{self.dcode}R,{key[1]:.4f}X{key[2]:.4f}*%")
            self.aps[key] = self.dcode
            self.dcode += 1
        return self.aps[key]

    def flash(self, x, y, key):
        d = self.ap(key)
        self.b.append(f"D{d}*")
        self.b.append(f"X{_gc(x)}Y{_gc(y)}D03*")

    def line(self, x1, y1, x2, y2, width):
        d = self.ap(("C", width))
        self.b.append(f"D{d}*")
        self.b.append(f"X{_gc(x1)}Y{_gc(y1)}D02*")
        self.b.append(f"X{_gc(x2)}Y{_gc(y2)}D01*")

    def polyline(self, pts, width):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width)

    def region(self, poly):
        self.b.append("G36*")
        self.b.append(f"X{_gc(poly[0][0])}Y{_gc(poly[0][1])}D02*")
        for x, y in poly[1:]:
            self.b.append(f"X{_gc(x)}Y{_gc(y)}D01*")
        self.b.append(f"X{_gc(poly[0][0])}Y{_gc(poly[0][1])}D01*")
        self.b.append("G37*")

    def polarity(self, dark):
        self.b.append("%LPD*%" if dark else "%LPC*%")

    def save(self, path):
        self.b.append("M02*")
        with open(path, "w") as f:
            f.write("\n".join(self.b) + "\n")


def pad_key(p):
    if p.shape == "circle":
        return ("C", p.w)
    return ("R", p.w, p.h)


def write_gerber():
    gdir = os.path.join(OUT, "gerber")
    os.makedirs(gdir, exist_ok=True)
    base = "STC8G_test"
    files = {}

    # outer copper
    for layer, fn in (("L1", "F_Cu"), ("L4", "B_Cu")):
        g = Gerber("Copper,{},{}".format("L1" if layer == "L1" else "L4",
                                         "Top" if layer == "L1" else "Bot"))
        for t in TRACES:
            if t.layer == layer:
                g.polyline(t.pts, t.width)
        for p in PADS:
            if layer in layers_of(p):
                g.flash(p.x, p.y, pad_key(p))
        for v in VIAS:
            g.flash(v.x, v.y, ("C", v.d))
        files[fn] = (g, f"{base}-{fn}.gbr")

    # inner planes
    inset = 0.4
    plane_poly = rounded_rect_poly(BOARD_W - 2 * inset, BOARD_H - 2 * inset,
                                   max(0.2, BOARD_R - inset), 8)
    plane_poly = [(x + inset, y + inset) for x, y in plane_poly]
    for plane_net, fn in (("GND", "In1_Cu"), ("VCC", "In2_Cu")):
        g = Gerber("Copper,{},Inr".format("L2" if plane_net == "GND" else "L3"))
        g.region(plane_poly)
        g.polarity(False)
        for p in PADS:
            if p.layer != "THT" or p.net == plane_net:
                continue
            if p.shape == "circle":
                g.flash(p.x, p.y, ("C", p.w + 0.6))
            else:
                g.flash(p.x, p.y, ("R", p.w + 0.6, p.h + 0.6))
        for v in VIAS:
            if v.net != plane_net:
                g.flash(v.x, v.y, ("C", v.d + 0.6))
        g.polarity(True)
        files[fn] = (g, f"{base}-{fn}.gbr")

    # solder mask
    for layer, fn in (("L1", "F_Mask"), ("L4", "B_Mask")):
        g = Gerber("Soldermask,{}".format("Top" if layer == "L1" else "Bot"))
        for p in PADS:
            if layer not in layers_of(p):
                continue
            if p.shape == "circle":
                g.flash(p.x, p.y, ("C", p.w + 0.15))
            else:
                g.flash(p.x, p.y, ("R", p.w + 0.15, p.h + 0.15))
        files[fn] = (g, f"{base}-{fn}.gbr")

    # silkscreen
    for fn, strokes in (("F_Silkscreen", silk_top()),
                        ("B_Silkscreen", silk_bottom())):
        g = Gerber("Legend,{}".format("Top" if fn.startswith("F") else "Bot"))
        for poly in strokes:
            g.polyline(poly, 0.15)
        files[fn] = (g, f"{base}-{fn}.gbr")

    # board outline
    g = Gerber("Profile,NP")
    g.polyline(BOARD_POLY + [BOARD_POLY[0]], 0.10)
    files["Edge_Cuts"] = (g, f"{base}-Edge_Cuts.gbr")

    for fn, (g, name) in files.items():
        g.save(os.path.join(gdir, name))

    # drill
    holes = {}
    for p in PADS:
        if p.drill:
            holes.setdefault(p.drill, []).append((p.x, p.y))
    for v in VIAS:
        holes.setdefault(v.drill, []).append((v.x, v.y))
    drl = ["M48", ";DRILL file {STC8G test board}", ";FORMAT={-:-/ absolute / metric / decimal}",
           "FMAT,2", "METRIC"]
    tools = sorted(holes)
    for i, d in enumerate(tools, 1):
        drl.append(f"T{i}C{d:.3f}")
    drl.append("%")
    drl.append("G90")
    drl.append("G05")
    for i, d in enumerate(tools, 1):
        drl.append(f"T{i}")
        for x, y in holes[d]:
            drl.append(f"X{x:.3f}Y{y:.3f}")
    drl.append("M30")
    with open(os.path.join(gdir, f"{base}-PTH.drl"), "w") as f:
        f.write("\n".join(drl) + "\n")

    # zip
    import zipfile
    zpath = os.path.join(gdir, "STC8G_test_gerber.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, (g, name) in files.items():
            z.write(os.path.join(gdir, name), name)
        z.write(os.path.join(gdir, f"{base}-PTH.drl"), f"{base}-PTH.drl")
    return zpath


# ------------------------------------------------------------------- csv ----
def write_csvs():
    import csv
    # netlist
    bynet = {}
    for p in PADS:
        bynet.setdefault(p.net, []).append(f"{p.ref}.{p.pin}")
    with open(os.path.join(OUT, "netlist.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Net", "Pins"])
        for net in sorted(bynet):
            if net == "NC":
                continue
            w.writerow([net, " ".join(sorted(bynet[net]))])

    # BOM
    parts = {
        "U1": ("STC8G1K17A-36I-DFN8", "C3013133", "17 KB IAP, custom BL/self-update; 8 KB 1K08A uses STC system-area UART/USB ISP"),
        "J1": ("1.0-6P CTXJ-H2.5 119 (SHOU HAN, 下接/抽屉式)", "C5373507", "原 V0.6 同款；下接、抽屉锁、H2.5"),
        "J2": ("PZ254V-11-05P", "C492404", "silkscreen V G C D K"),
        "U3": ("HYCW209-SIM06-180B", "C42421473", "user card socket"),
        "C1": ("CC0805X7R25V104KN", "C53084462", "MCU decoupling"),
        "C2": ("CC0805X7R25V104KN", "C53084462", "user card decoupling"),
    }
    with open(os.path.join(OUT, "bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Quantity", "Value", "Footprint", "MPN", "LCSC", "Note"])
        for ref in ("U1", "J1", "J2", "U3", "C1", "C2"):
            fp, x, y, a, val, pkg, desc = PLACEMENTS[ref]
            part, lcsc, note = parts[ref]
            w.writerow([ref, 1, val, pkg, part, lcsc, note])

    # CPL (SMT only)
    with open(os.path.join(OUT, "cpl.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref in ("U1", "J1", "U3", "C1", "C2"):
            fp, x, y, a, val, pkg, desc = PLACEMENTS[ref]
            w.writerow([ref, f"{x:.3f}", f"{y:.3f}", "Top", a])


# ------------------------------------------------------------- schematic ----
def schematic_svg():
    W, H = 262, 172
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" '
         f'viewBox="0 0 {W} {H}">',
         '<rect width="100%" height="100%" fill="#ffffff"/>',
         '<g font-family="monospace" fill="#111">']
    ink = "#1a1a1a"
    netc = "#0a5aa8"

    def line(x1, y1, x2, y2, w=0.35, c=ink):
        o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                 f'stroke="{c}" stroke-width="{w}"/>')

    def rect(x, y, w, h, sw=0.45):
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" '
                 f'stroke="{ink}" stroke-width="{sw}"/>')

    def text(x, y, s, sz=2.4, c=ink, anchor="start", weight="normal"):
        o.append(f'<text x="{x}" y="{y}" font-size="{sz}" fill="{c}" '
                 f'text-anchor="{anchor}" font-weight="{weight}">{s}</text>')

    def netlabel(x, y, s, anchor="start"):
        o.append(f'<text x="{x}" y="{y}" font-size="2.2" fill="{netc}" '
                 f'text-anchor="{anchor}">{s}</text>')

    def comp(x, y, w, h, ref, val):
        rect(x, y, w, h)
        text(x + 1.4, y - 1.4, ref, 2.8, weight="bold")
        text(x + 1.4, y + h + 3.2, val, 2.2, "#555")

    def pin_left(bx, y, name, num, net, stub=10):
        line(bx - stub, y, bx, y)
        text(bx + 1.2, y + 0.9, f"{num} {name}", 2.2)
        netlabel(bx - stub - 1.2, y - 1.0, net, "end")

    def pin_right(bx, y, name, num, net, stub=10):
        line(bx, y, bx + stub, y)
        text(bx - 1.2, y + 0.9, f"{num} {name}", 2.2, anchor="end")
        netlabel(bx + stub + 1.2, y - 1.0, net, "start")

    # ---- title
    text(10, 12, "STC8G1K08A-DFN8  SIM  TEST  BOARD", 4.6, weight="bold")
    text(10, 17.6,
         "au Dual-SIM Test Board V0.6 mechanics with an STC8G1K08A-36I-DFN8",
         2.4, "#444")
    line(10, 20.0, 100, 20.0, 0.5)

    # ---- U1
    comp(105, 50, 45, 50, "U1", "STC8G1K08A-36I-DFN8")
    for i, (name, num, net) in enumerate([
            ("P5.4/T0", 1, "CLK"), ("VCC", 2, "VCC"),
            ("P5.5", 3, "CARD_IO"), ("GND", 4, "GND")]):
        pin_left(105, 58 + i * 10, name, num, net)
    for i, (name, num, net) in enumerate([
            ("P3.0", 5, "P3_0"), ("P3.1", 6, "P3_1"),
            ("P3.2", 7, "PHONE_IO"), ("P3.3", 8, "PHONE_RST")]):
        pin_right(150, 58 + i * 10, name, num, net)
    line(145, 100, 145, 108)
    netlabel(145, 111.5, "GND", "middle")
    text(146.5, 105.5, "EP", 2.2)

    # ---- J1 phone FPC
    comp(30, 50, 30, 46, "J1", "Phone FPC 6P (1.0 mm)")
    for i, (num, net, name) in enumerate([
            (1, "GND", "GND"), (2, "NC", "NC"), (3, "PHONE_IO", "I/O"),
            (4, "CLK", "CLK"), (5, "PHONE_RST", "RST"),
            (6, "VCC", "VCC")]):
        pin_left(30, 57 + i * 6.2, name, num, net)

    # ---- J2 header
    comp(30, 112, 30, 26, "J2", "V G C D K  2.54 mm")
    for i, (num, net, name) in enumerate([
            (1, "VCC", "V"), (2, "GND", "G"), (3, "CLK", "C"),
            (4, "P3_0", "D"), (5, "P3_1", "K")]):
        pin_right(60, 117 + i * 4.1, name, num, net)

    # ---- user SIM socket
    comp(205, 60, 40, 30, "U3", "user SIM socket")
    pins = [(1, "VCC", "VCC"), (2, "PHONE_RST", "RST"),
            (3, "CLK", "CLK"), (4, "GND", "GND"),
            (5, "NC", "VPP"), (6, "CARD_IO", "I/O")]
    for i, (num, net, name) in enumerate(pins):
        pin_left(205, 60 + 5 + i * 4.2, name, num, net)

    # ---- decoupling caps
    for i, ref in enumerate(("C1", "C2")):
        x = 66 + i * 16
        y = 150
        line(x, y, x, y + 3, 0.45)
        line(x - 2.6, y + 3, x + 2.6, y + 3, 0.7)
        line(x - 2.6, y + 4.8, x + 2.6, y + 4.8, 0.7)
        line(x, y + 4.8, x, y + 8, 0.45)
        text(x + 3.6, y + 2.0, ref, 2.4, weight="bold")
        text(x + 3.6, y + 4.6, "100nF", 2.0, "#555")
        netlabel(x, y - 1.6, "VCC", "middle")
        netlabel(x, y + 11.2, "GND", "middle")

    # ---- notes
    notes = [
        ("Notes", 2.8, True),
        ("1. J2 silkscreen V G C D K = VCC, GND, CLK,", 2.0, False),
        ("   P3.0, P3.1 (STC-ISP D/K).", 2.0, False),
        ("2. SKS needs one user card only: au ATR/EF", 2.0, False),
        ("   are virtual, only 7F20 goes to the card.", 2.0, False),
        ("3. Card RST (U3 pin 2) is tied to PHONE_RST:", 2.0, False),
        ("   the firmware RST_GSM bit is a dummy.", 2.0, False),
        ("4. CLK is one net through the phone FPC, the", 2.0, False),
        ("   user card and J2-C; T0 counts it on P5.4.", 2.0, False),
        ("5. Do not run Monitor-51 while the firmware", 2.0, False),
        ("   drives P3.0/P3.1.", 2.0, False),
        ("6. SIM VCC can be 1.8 V. STC8G needs >= 1.9 V:", 2.0, False),
        ("   use an external 3.3 V rail and level shifting.", 2.0, False),
        ("7. Stack: L1 signal, L2 GND, L3 VCC, L4 signal.", 2.0, False),
    ]
    for i, (s, sz, bold) in enumerate(notes):
        text(108, 122 + i * 3.5, s, sz,
             weight="bold" if bold else "normal",
             c=ink if bold else "#333")

    # ---- title block
    line(200, 138, 252, 138, 0.5)
    text(202, 144, "STC8G DFN8 SIM TEST V1.0", 3.0, weight="bold")
    text(202, 149, "Sheet 1/1   Rev A   2026-11-13", 2.3)
    text(202, 154, "Generated; verify before fabrication", 2.1, "#a33")

    o.append("</g></svg>")
    return "\n".join(o)


# --------------------------------------------------------------- pcb svg ----
def svg_pcb(view="top"):
    w, h = BOARD_W, BOARD_H
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*20}mm" '
         f'height="{h*20}mm" viewBox="-3 -3 {w+6} {h+6}">',
         f'<rect x="-3" y="-3" width="{w+6}" height="{h+6}" fill="#f4f1ea"/>']
    o.append(_poly_svg(BOARD_POLY, "#1d3a2a" if view != "assembly" else "#ffffff",
                       "#3a7d3a", 0.12))
    if view in ("top", "assembly", "bottom"):
        layers = ["L1"] if view != "bottom" else ["L4"]
        for t in TRACES:
            if t.layer in layers:
                for a, b in zip(t.pts, t.pts[1:]):
                    o.append(f'<line x1="{a[0]:.3f}" y1="{h-a[1]:.3f}" '
                             f'x2="{b[0]:.3f}" y2="{h-b[1]:.3f}" '
                             f'stroke="{"#c83232" if t.layer=="L1" else "#2a5db0"}" '
                             f'stroke-width="{t.width}" stroke-linecap="round"/>')
        for p in PADS:
            if view == "bottom" and p.layer != "THT":
                continue
            o.append(_poly_svg(p.poly(), "#c98f3d", "#7a5220", 0.03))
        for v in VIAS:
            o.append(f'<circle cx="{v.x:.3f}" cy="{h-v.y:.3f}" r="{v.d/2:.3f}" '
                     f'fill="#8a8a8a" stroke="#555" stroke-width="0.02"/>')
        if view != "bottom":
            o.append(silk_svg(silk_top(), "#ffffff" if view == "top" else "#222"))
    elif view in ("gnd", "vcc"):
        color = "#3a7d3a" if view == "gnd" else "#c79a1a"
        inset = 0.4
        poly = [(x + inset, y + inset) for x, y in
                rounded_rect_poly(w - 2 * inset, h - 2 * inset,
                                  max(0.2, BOARD_R - inset), 8)]
        o.append(_poly_svg(poly, color, color, 0.1))
        net = "GND" if view == "gnd" else "VCC"
        for p in PADS:
            if p.layer == "THT" and p.net != net:
                o.append(_poly_svg(p.poly(), "#f4f1ea", "none"))
        for v in VIAS:
            if v.net != net:
                o.append(f'<circle cx="{v.x:.3f}" cy="{h-v.y:.3f}" '
                         f'r="{(v.d+0.6)/2:.3f}" fill="#f4f1ea"/>')
        for p in PADS:
            if p.net == net:
                o.append(_poly_svg(p.poly(), "#d9c27a", "#7a5220", 0.03))
        for v in VIAS:
            if v.net == net:
                o.append(f'<circle cx="{v.x:.3f}" cy="{h-v.y:.3f}" r="{v.d/2:.3f}" '
                         f'fill="#8a8a8a"/>')

    if view == "assembly":
        o.append(f'<line x1="0" y1="{h+1.3}" x2="{w}" y2="{h+1.3}" '
                 f'stroke="#333" stroke-width="0.08"/>')
        o.append(f'<line x1="0" y1="{h+0.7}" x2="0" y2="{h+1.9}" '
                 f'stroke="#333" stroke-width="0.08"/>')
        o.append(f'<line x1="{w}" y1="{h+0.7}" x2="{w}" y2="{h+1.9}" '
                 f'stroke="#333" stroke-width="0.08"/>')
        o.append(f'<text x="{w/2}" y="{h+3.0}" font-family="monospace" '
                 f'font-size="1.1" fill="#333" text-anchor="middle">{w:.0f} mm</text>')
        o.append(f'<line x1="{w+1.3}" y1="0" x2="{w+1.3}" y2="{h}" '
                 f'stroke="#333" stroke-width="0.08"/>')
        o.append(f'<line x1="{w+0.7}" y1="0" x2="{w+1.9}" y2="0" '
                 f'stroke="#333" stroke-width="0.08"/>')
        o.append(f'<line x1="{w+0.7}" y1="{h}" x2="{w+1.9}" y2="{h}" '
                 f'stroke="#333" stroke-width="0.08"/>')
        o.append(f'<text x="{w+2.9}" y="{h/2}" font-family="monospace" '
                 f'font-size="1.1" fill="#333" '
                 f'text-anchor="middle" transform="rotate(-90 {w+2.9} {h/2})">'
                 f'{h:.0f} mm</text>')
    o.append(f'<text x="0.5" y="-0.6" font-family="monospace" font-size="1.1" '
             f'fill="#333">STC8G1K08A-DFN8 SIM TEST V1.0  {view.upper()}  (1:1)</text>')
    o.append("</svg>")
    return "\n".join(o)


# ------------------------------------------------------------------ main ----
def main():
    os.makedirs(OUT, exist_ok=True)
    pw = auto_power_vias()
    for v, s in pw:
        VIAS.append(v)
        TRACES.append(s)

    drc = check_clearance()
    opens = net_connectivity()
    edges = edge_check()
    with open(os.path.join(OUT, "drc.txt"), "w") as f:
        f.write(f"pads={len(PADS)} traces={len(TRACES)} vias={len(VIAS)}\n")
        f.write(f"clearance violations: {len(drc)}\n")
        f.write(f"connectivity problems: {len(opens)}\n")
        f.write(f"edge problems: {len(edges)}\n")
        for layer, ni, nj, d, fi, fj in drc:
            f.write(f"  DRC {layer} {ni}/{nj} gap={d:.3f}\n")
        for net, f1, f2 in opens:
            f.write(f"  OPEN {net}\n")
        for n, x, y in edges:
            f.write(f"  EDGE {n} ({x:.2f},{y:.2f})\n")

    if drc or opens or edges:
        print("ERRORS, see out/drc.txt")
        return 1

    z = write_gerber()
    write_csvs()
    for v in ("top", "bottom", "assembly", "gnd", "vcc"):
        write_svg(os.path.join(OUT, f"pcb_{v}.svg"), svg_pcb(v))
    write_svg(os.path.join(OUT, "schematic.svg"), schematic_svg())
    print("ok:", z)
    return 0


if __name__ == "__main__":
    sys.exit(main())
