"""BPS patches. Usage: bps.py make SOURCE TARGET PATCH | bps.py apply SOURCE PATCH OUT"""
import sys, zlib
def num(n):
    o = bytearray()
    while True:
        x = n & 0x7f; n >>= 7
        if n == 0: o.append(0x80 | x); return bytes(o)
        o.append(x); n -= 1
def make(s, t):
    """Greedy: SourceRead for equal offsets, SourceCopy for moved blocks, TargetRead for new bytes."""
    o = bytearray(b'BPS1' + num(len(s)) + num(len(t)) + num(0)); idx = {}; N = 8
    for i in range(len(s) - N, -1, -1): idx[s[i:i+N]] = i
    i = 0; lit = bytearray(); rel = 0; run = 0; ro = 0
    def flush():
        nonlocal lit
        if lit: o.extend(num((len(lit) - 1) << 2 | 1) + lit); lit = bytearray()
    while i < len(t):
        n = 0
        while i + n < len(s) and i + n < len(t) and s[i+n] == t[i+n]: n += 1
        j = idx.get(t[i:i+N]); m = 0
        if j is not None:
            while j + m < len(s) and i + m < len(t) and s[j+m] == t[i+m]: m += 1
        run = 1
        while i + run < len(t) and t[i+run] == t[i] and run < 1 << 20: run += 1
        if n >= 4 and n >= m and n >= run - 4: flush(); o += num((n - 1) << 2); i += n
        elif m >= 8 and m >= run - 4: flush(); o += num((m - 1) << 2 | 2); d = j - rel; o += num(abs(d) << 1 | (d < 0)); rel = j + m; i += m
        elif run >= 8:                                      # run: one literal, then TargetCopy from it
            lit.append(t[i]); flush(); o += num((run - 2) << 2 | 3); d = i - ro; o += num(abs(d) << 1 | (d < 0)); ro = i + run - 1; i += run
        else: lit.append(t[i]); i += 1
    flush(); o += zlib.crc32(s).to_bytes(4, 'little') + zlib.crc32(t).to_bytes(4, 'little')
    return bytes(o + zlib.crc32(o).to_bytes(4, 'little'))
def apply(s, p):
    assert p[:4] == b'BPS1' and zlib.crc32(p[:-4]) == int.from_bytes(p[-4:], 'little'), 'damaged patch'
    assert zlib.crc32(s) == int.from_bytes(p[-12:-8], 'little'), 'wrong source file'
    pos = 4
    def rd():
        nonlocal pos; v = 0; k = 1
        while True:
            x = p[pos]; pos += 1; v += (x & 0x7f) * k
            if x & 0x80: return v
            k <<= 7; v += k
    rd(); size = rd(); m = rd(); pos += m; t = bytearray(); a = b = 0
    while pos < len(p) - 12:
        x = rd(); n = (x >> 2) + 1; x &= 3
        if x == 0: t += s[len(t):len(t)+n]
        elif x == 1: t += p[pos:pos+n]; pos += n
        else:
            d = rd(); d = -(d >> 1) if d & 1 else d >> 1
            if x == 2: a += d; t += s[a:a+n]; a += n
            else:
                b += d
                for _ in range(n): t.append(t[b]); b += 1
    assert len(t) == size and zlib.crc32(t) == int.from_bytes(p[-8:-4], 'little'), 'bad result'
    return bytes(t)
if __name__ == '__main__':
    r = lambda i: open(sys.argv[i], 'rb').read()
    out = make(r(2), r(3)) if sys.argv[1] == 'make' else apply(r(2), r(3)); open(sys.argv[4], 'wb').write(out); print(sys.argv[4], len(out), 'bytes')
