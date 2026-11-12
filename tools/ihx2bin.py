#!/usr/bin/env python3
"""Convert an Intel HEX file to flat binaries.

Usage: ihx2bin.py input.ihx output_prefix [--size 8192]

Writes <prefix>.bin (used range) and <prefix>_8k.bin (padded with 0xFF).
"""
import sys

def parse(path):
    mem = bytearray(b'\xff' * 0x10000)
    used = []
    for line in open(path):
        line = line.strip()
        if not line.startswith(':'):
            continue
        n = int(line[1:3], 16)
        addr = int(line[3:7], 16)
        typ = int(line[7:9], 16)
        data = bytes.fromhex(line[9:9 + 2 * n])
        if (sum(bytes.fromhex(line[1:])) & 0xff) != 0:
            raise SystemExit(f"bad checksum: {line}")
        if typ == 0:
            mem[addr:addr + n] = data
            used.append((addr, addr + n))
    return mem, used

def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    inp, out = sys.argv[1], sys.argv[2]
    size = 0x2000
    if '--size' in sys.argv:
        size = int(sys.argv[sys.argv.index('--size') + 1], 0)
    mem, used = parse(inp)
    if not used:
        raise SystemExit('no data records')
    lo = min(a for a, _ in used)
    hi = max(b for _, b in used)
    if hi > size:
        raise SystemExit(f'data at {hi:#x} exceeds image size {size:#x}')
    img = bytes(mem[:size])
    open(out + '.bin', 'wb').write(bytes(mem[lo:hi]))
    open(out + '_8k.bin', 'wb').write(img)
    print(f'{out}.bin: {hi - lo} bytes ({lo:#06x}..{hi - 1:#06x})')
    print(f'{out}_8k.bin: {size} bytes')

if __name__ == '__main__':
    main()
