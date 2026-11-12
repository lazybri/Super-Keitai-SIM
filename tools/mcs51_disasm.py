#!/usr/bin/env python3
"""Recursive MCS-51 disassembler for the C8051F300 application image.

The input image is the 0x1500-byte application segment found in
2.23_analysis.bin.  It maps to flash 0x0200..0x16FF (logical address =
file offset + 0x200).
"""
import sys, json, re
from collections import defaultdict

SFR = {
    0x80: "P0", 0x81: "SP", 0x82: "DPL", 0x83: "DPH", 0x87: "PCON",
    0x88: "TCON", 0x89: "TMOD", 0x8A: "TL0", 0x8B: "TL1", 0x8C: "TH0",
    0x8D: "TH1", 0x8E: "CKCON", 0x8F: "PSCTL", 0x90: "P1", 0x98: "SCON0",
    0x99: "SBUF0", 0xA0: "P2", 0xA8: "IE", 0xB8: "IP", 0xC8: "TMR2CN",
    0xD0: "PSW", 0xD8: "PCA0CN", 0xD9: "PCA0MD", 0xE0: "ACC", 0xE1: "XBR0",
    0xE2: "XBR1", 0xE8: "ADC0CN", 0xF0: "B", 0xF8: "OSCICN", 0xF9: "OSCICL",
}
BIT = {
    0x88: "IT0", 0x89: "IE0", 0x8A: "IT1", 0x8B: "IE1", 0x8C: "TR0",
    0x8D: "TF0", 0x8E: "TR1", 0x8F: "TF1", 0x98: "RI", 0x99: "TI",
    0x9A: "RB8", 0x9B: "TB8", 0x9C: "REN", 0x9D: "SM2", 0x9E: "SM1",
    0x9F: "SM0", 0xA8: "EX0", 0xA9: "ET0", 0xAA: "EX1", 0xAB: "ET1",
    0xAC: "ES0", 0xAD: "ET2", 0xAF: "EA", 0xB8: "PX0", 0xB9: "PT0",
    0xBA: "PX1", 0xBB: "PT1", 0xBC: "PS0", 0xBD: "PT2",
    0xD0: "P", 0xD1: "F1", 0xD2: "OV", 0xD3: "RS0", 0xD4: "RS1",
    0xD5: "F0", 0xD6: "AC", 0xD7: "CY",
}
for i in range(8):
    BIT[0xE0 + i] = f"ACC.{i}"
    BIT[0xF0 + i] = f"B.{i}"
    BIT[0x80 + i] = f"P0.{i}"
    BIT[0x90 + i] = f"P1.{i}"
    BIT[0xA0 + i] = f"P2.{i}"

import os

_HDR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                    "firmware", "inc", "C8051F300.H")
if os.path.exists(_HDR):
    _txt = open(_HDR, encoding="latin-1").read()
    _sfr_by_name = {}
    for _m in re.finditer(r"sfr\s+(\w+)\s*=\s*(0x[0-9A-Fa-f]+)\s*;", _txt):
        SFR[int(_m.group(2), 16)] = _m.group(1)
        _sfr_by_name[_m.group(1)] = int(_m.group(2), 16)
    for _m in re.finditer(r"sbit\s+(\w+)\s*=\s*(\w+)\s*\^\s*(\d+)\s*;",
                          _txt):
        if _m.group(2) in _sfr_by_name:
            BIT[_sfr_by_name[_m.group(2)] + int(_m.group(3))] = _m.group(1)
    for _i in range(8):
        BIT.setdefault(0x80 + _i, f"P0.{_i}")
        BIT.setdefault(0x90 + _i, f"P1.{_i}")
        BIT.setdefault(0xA0 + _i, f"P2.{_i}")


def bitname(b):
    if b in BIT:
        return BIT[b]
    if b < 0x80:
        return f"({0x20 + b // 8:#04x}.{b % 8})"
    return f"bit{b:#04x}"

def direct(a):
    if a in SFR:
        return SFR[a]
    if a < 0x80:
        return f"RAM{a:#04x}"
    return f"{a:#04x}h"

LEN = [1] * 256
# ACALL/AJMP: x1
for op in range(0x01, 0x100, 0x10):
    LEN[op] = 2
# 2-byte opcodes
for op in [0x05,0x15,0x24,0x25,0x34,0x35,0x40,0x42,0x44,0x45,0x50,0x52,
           0x54,0x55,0x60,0x62,0x64,0x65,0x70,0x72,0x74,0x76,0x77,0x80,
           0x82,0x86,0x87,0x94,0x95,0xA0,0xA2,0xA6,0xA7,0xB0,0xB2,0xC0,
           0xC2,0xC5,0xD0,0xD2,0xE5,0xF5]:
    LEN[op] = 2
for op in list(range(0x78, 0x80)) + list(range(0x88, 0x90)) + \
          list(range(0xA8, 0xB0)) + list(range(0xD8, 0xE0)):
    LEN[op] = 2
# 3-byte opcodes
for op in [0x02,0x10,0x12,0x20,0x30,0x43,0x53,0x63,0x75,0x85,0x90,0xD5]:
    LEN[op] = 3
for op in range(0xB4, 0xC0):
    LEN[op] = 3

RN = ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"]

def fmt(op, b, a):
    hi = op >> 4
    lo = op & 0x0F
    def rel(o, idx=1):
        v = b[idx]
        return (o + LEN[op] + (v - 256 if v > 127 else v)) & 0xFFFF
    if op == 0x00: return "NOP"
    if op == 0x02: return f"LJMP {(b[1] << 8) | b[2]:#06x}"
    if op == 0x12: return f"LCALL {(b[1] << 8) | b[2]:#06x}"
    if lo == 0x01:
        t = ((a + 2) & 0xF800) | ((op & 0xE0) << 3) | b[1]
        return f"{'AJMP' if hi in (0,2,4,6,8,0xA,0xC,0xE) else 'ACALL'} {t:#06x}"
    if op == 0x22: return "RET"
    if op == 0x32: return "RETI"
    if op == 0x73: return "JMP @A+DPTR"
    if op == 0x80: return f"SJMP {rel(a):#06x}"
    if op in (0x10, 0x20, 0x30):
        return f"{ {0x10:'JBC',0x20:'JB',0x30:'JNB'}[op] } {bitname(b[1])}, {rel(a,2):#06x}"
    if op in (0x40, 0x50, 0x60, 0x70):
        return f"{ {0x40:'JC',0x50:'JNC',0x60:'JZ',0x70:'JNZ'}[op] } {rel(a):#06x}"
    if op == 0xB4: return f"CJNE A, #{b[1]:#04x}, {rel(a,2):#06x}"
    if op == 0xB5: return f"CJNE A, {direct(b[1])}, {rel(a,2):#06x}"
    if op in (0xB6, 0xB7): return f"CJNE @R{op-0xB6}, #{b[1]:#04x}, {rel(a,2):#06x}"
    if 0xB8 <= op <= 0xBF: return f"CJNE {RN[op & 7]}, #{b[1]:#04x}, {rel(a,2):#06x}"
    if op == 0xD5: return f"DJNZ {direct(b[1])}, {rel(a,2):#06x}"
    if 0xD8 <= op <= 0xDF: return f"DJNZ {RN[op & 7]}, {rel(a):#06x}"
    if op == 0xD4: return "DA A"
    if op == 0xA4: return "MUL AB"
    if op == 0x84: return "DIV AB"
    if op == 0xA3: return "INC DPTR"
    # MOV
    if op == 0x74: return f"MOV A, #{b[1]:#04x}"
    if op == 0x75: return f"MOV {direct(b[1])}, #{b[2]:#04x}"
    if op == 0x76: return f"MOV @R0, #{b[1]:#04x}"
    if op == 0x77: return f"MOV @R1, #{b[1]:#04x}"
    if 0x78 <= op <= 0x7F: return f"MOV {RN[op & 7]}, #{b[1]:#04x}"
    if op == 0x85: return f"MOV {direct(b[2])}, {direct(b[1])}"
    if op == 0x86: return f"MOV {direct(b[1])}, @R0"
    if op == 0x87: return f"MOV {direct(b[1])}, @R1"
    if 0x88 <= op <= 0x8F: return f"MOV {direct(b[1])}, {RN[op & 7]}"
    if op == 0x90: return f"MOV DPTR, #{(b[1] << 8) | b[2]:#06x}"
    if op == 0x92: return f"MOV {bitname(b[1])}, C"
    if op == 0xA2: return f"MOV C, {bitname(b[1])}"
    if op == 0xA6: return f"MOV @R0, {direct(b[1])}"
    if op == 0xA7: return f"MOV @R1, {direct(b[1])}"
    if 0xA8 <= op <= 0xAF: return f"MOV {RN[op & 7]}, {direct(b[1])}"
    if op == 0xE5: return f"MOV A, {direct(b[1])}"
    if op == 0xE6: return "MOV A, @R0"
    if op == 0xE7: return "MOV A, @R1"
    if 0xE8 <= op <= 0xEF: return f"MOV A, {RN[op & 7]}"
    if op == 0xF5: return f"MOV {direct(b[1])}, A"
    if op == 0xF6: return "MOV @R0, A"
    if op == 0xF7: return "MOV @R1, A"
    if 0xF8 <= op <= 0xFF: return f"MOV {RN[op & 7]}, A"
    if op == 0x83: return "MOVC A, @A+PC"
    if op == 0x93: return "MOVC A, @A+DPTR"
    if op == 0xE0: return "MOVX A, @DPTR"
    if op == 0xE2: return "MOVX A, @R0"
    if op == 0xE3: return "MOVX A, @R1"
    if op == 0xF0: return "MOVX @DPTR, A"
    if op == 0xF2: return "MOVX @R0, A"
    if op == 0xF3: return "MOVX @R1, A"
    # logic
    if op == 0x42: return f"ORL {direct(b[1])}, A"
    if op == 0x43: return f"ORL {direct(b[1])}, #{b[2]:#04x}"
    if op == 0x44: return f"ORL A, #{b[1]:#04x}"
    if op == 0x45: return f"ORL A, {direct(b[1])}"
    if op == 0x46: return "ORL A, @R0"
    if op == 0x47: return "ORL A, @R1"
    if 0x48 <= op <= 0x4F: return f"ORL A, {RN[op & 7]}"
    if op == 0x52: return f"ANL {direct(b[1])}, A"
    if op == 0x53: return f"ANL {direct(b[1])}, #{b[2]:#04x}"
    if op == 0x54: return f"ANL A, #{b[1]:#04x}"
    if op == 0x55: return f"ANL A, {direct(b[1])}"
    if op == 0x56: return "ANL A, @R0"
    if op == 0x57: return "ANL A, @R1"
    if 0x58 <= op <= 0x5F: return f"ANL A, {RN[op & 7]}"
    if op == 0x62: return f"XRL {direct(b[1])}, A"
    if op == 0x63: return f"XRL {direct(b[1])}, #{b[2]:#04x}"
    if op == 0x64: return f"XRL A, #{b[1]:#04x}"
    if op == 0x65: return f"XRL A, {direct(b[1])}"
    if op == 0x66: return "XRL A, @R0"
    if op == 0x67: return "XRL A, @R1"
    if 0x68 <= op <= 0x6F: return f"XRL A, {RN[op & 7]}"
    if op == 0x72: return f"ORL C, {bitname(b[1])}"
    if op == 0x82: return f"ANL C, {bitname(b[1])}"
    if op == 0xA0: return f"ORL C, /{bitname(b[1])}"
    if op == 0xB0: return f"ANL C, /{bitname(b[1])}"
    if op == 0xB2: return f"CPL {bitname(b[1])}"
    if op == 0xB3: return "CPL C"
    if op == 0xF4: return "CPL A"
    # arith
    if op == 0x24: return f"ADD A, #{b[1]:#04x}"
    if op == 0x25: return f"ADD A, {direct(b[1])}"
    if op == 0x26: return "ADD A, @R0"
    if op == 0x27: return "ADD A, @R1"
    if 0x28 <= op <= 0x2F: return f"ADD A, {RN[op & 7]}"
    if op == 0x34: return f"ADDC A, #{b[1]:#04x}"
    if op == 0x35: return f"ADDC A, {direct(b[1])}"
    if op == 0x36: return "ADDC A, @R0"
    if op == 0x37: return "ADDC A, @R1"
    if 0x38 <= op <= 0x3F: return f"ADDC A, {RN[op & 7]}"
    if op == 0x94: return f"SUBB A, #{b[1]:#04x}"
    if op == 0x95: return f"SUBB A, {direct(b[1])}"
    if op == 0x96: return "SUBB A, @R0"
    if op == 0x97: return "SUBB A, @R1"
    if 0x98 <= op <= 0x9F: return f"SUBB A, {RN[op & 7]}"
    if op == 0x04: return "INC A"
    if op == 0x05: return f"INC {direct(b[1])}"
    if op == 0x06: return "INC @R0"
    if op == 0x07: return "INC @R1"
    if 0x08 <= op <= 0x0F: return f"INC {RN[op & 7]}"
    if op == 0x14: return "DEC A"
    if op == 0x15: return f"DEC {direct(b[1])}"
    if op == 0x16: return "DEC @R0"
    if op == 0x17: return "DEC @R1"
    if 0x18 <= op <= 0x1F: return f"DEC {RN[op & 7]}"
    if op == 0xC5: return f"XCH A, {direct(b[1])}"
    if op == 0xC6: return "XCH A, @R0"
    if op == 0xC7: return "XCH A, @R1"
    if 0xC8 <= op <= 0xCF: return f"XCH A, {RN[op & 7]}"
    if op == 0xD6: return "XCHD A, @R0"
    if op == 0xD7: return "XCHD A, @R1"
    # bit / misc
    if op == 0xC0: return f"PUSH {direct(b[1])}"
    if op == 0xD0: return f"POP {direct(b[1])}"
    if op == 0xC2: return f"CLR {bitname(b[1])}"
    if op == 0xD2: return f"SETB {bitname(b[1])}"
    if op == 0xC3: return "CLR C"
    if op == 0xD3: return "SETB C"
    if op == 0xE4: return "CLR A"
    if op == 0xF4: return "CPL A"
    if op == 0x03: return "RR A"
    if op == 0x13: return "RRC A"
    if op == 0x23: return "RL A"
    if op == 0x33: return "RLC A"
    if op == 0xC4: return "SWAP A"
    return f"DB {op:#04x}"

CFLOW_BRANCH = {0x10, 0x20, 0x30, 0x40, 0x50, 0x60, 0x70}
CFLOW_NEXT = {0x22, 0x32, 0x73}

def target_of(op, b, a):
    if op == 0x02: return (b[1] << 8) | b[2]
    if op == 0x12: return (b[1] << 8) | b[2]
    if (op & 0x0F) == 0x01:
        return ((a + 2) & 0xF800) | ((op & 0xE0) << 3) | b[1]
    if op == 0x80: return (a + 2 + (b[1] - 256 if b[1] > 127 else b[1])) & 0xFFFF
    if op in (0x10, 0x20, 0x30):
        return (a + 3 + (b[2] - 256 if b[2] > 127 else b[2])) & 0xFFFF
    if op in (0x40, 0x50, 0x60, 0x70):
        return (a + 2 + (b[1] - 256 if b[1] > 127 else b[1])) & 0xFFFF
    if 0xB4 <= op <= 0xBF:
        return (a + 3 + (b[2] - 256 if b[2] > 127 else b[2])) & 0xFFFF
    if op == 0xD5: return (a + 3 + (b[2] - 256 if b[2] > 127 else b[2])) & 0xFFFF
    if 0xD8 <= op <= 0xDF: return (a + 2 + (b[1] - 256 if b[1] > 127 else b[1])) & 0xFFFF
    return None

def decode(img, seeds, lo, hi):
    code = {}
    funcs = set()
    work = list(seeds)
    seen = set()
    calls = defaultdict(set)
    while work:
        addr = work.pop()
        if addr in seen:
            continue
        seen.add(addr)
        while lo <= addr < hi:
            if addr in code:
                break
            op = img[addr]
            n = LEN[op]
            b = img[addr:addr + n]
            if len(b) < n:
                break
            code[addr] = (op, b)
            t = target_of(op, b, addr)
            if op == 0x02 or (op & 0x0F) == 0x01 and (op & 0xF0) != 0x10:
                if t is not None:
                    funcs.add(t); work.append(t)
                break
            if op == 0x12:
                if t is not None:
                    funcs.add(t); calls[addr].add(t); work.append(t)
                if t == 0x1568:
                    break          # case table follows the call
                addr += n
                continue
            if op in CFLOW_NEXT:
                break
            if t is not None:
                if op != 0x80:
                    work.append(t)
                if op == 0x80:
                    work.append(t)
            addr += n
    return code, funcs, calls

def main():
    path = sys.argv[1]
    data = open(path, "rb").read()
    img = bytearray(b"\xff" * 0x200) + bytearray(data)
    img += b"\xff" * (0x2000 - len(img))
    seeds = [0x0200, 0x0203, 0x0206, 0x07AA, 0x07ED, 0x16DE]
    for a in (0x0800, 0x0945, 0x095A, 0x0B06, 0x0C7D,
              0x0ED4, 0x0FE7, 0x108F, 0x111E, 0x11A5, 0x1229,
              0x12A8, 0x1326, 0x13A2, 0x141E, 0x1489, 0x14ED, 0x154F,
              0x1568, 0x158E, 0x15C6, 0x15FC, 0x1632, 0x1657, 0x167B,
              0x169B, 0x16B9, 0x16C8, 0x16D6,
              0x090F, 0x0915, 0x091B, 0x0921, 0x0927, 0x092D,
              0x0933, 0x0939, 0x093F, 0x094B, 0x0951,
              0x1028, 0x1030, 0x1034, 0x1038, 0x103E, 0x1044,
              0x104A, 0x1050, 0x1056, 0x105C, 0x1062, 0x106A,
              0x1072, 0x107A, 0x108E):
        seeds.append(a)
    code, funcs, calls = decode(img, seeds, 0x200, 0x1700)
    print(f"; decoded {len(code)} instructions, {len(funcs)} function entries", file=sys.stderr)
    addrs = sorted(code)
    # output listing
    out = []
    last = None
    for a in addrs:
        if last is not None and a > last:
            out.append(f"; --- data {last:#06x}..{a:#06x} ---")
        op, b = code[a]
        mn = fmt(op, b, a)
        tag = ""
        if a in funcs:
            tag = " ; FUNC"
        line = f"{a:04X}: {b.hex():<8} {mn}{tag}"
        out.append(line)
        last = a + len(b)
    print("\n".join(out))

if __name__ == "__main__":
    main()
