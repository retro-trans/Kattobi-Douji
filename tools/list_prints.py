"""List inline print calls (JSR $B0B6 + .word ptr) with position, box format and decoded text."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scan_text import T
sys.stdout.reconfigure(encoding='utf-8')
def load(files):
    mem = {}
    for f in files:
        b = int(re.search(r'_([0-9A-F]{4})\.bin', f)[1], 16)
        for i, x in enumerate(open(f, 'rb').read()): mem[b+i] = x
    return mem
def dec(mem, p, n): return ''.join(T.get(mem.get(p+i, 0), '<%02X>' % mem.get(p+i, 0)) for i in range(n))
if __name__ == '__main__':
    mem = load(sys.argv[1:])
    for a in sorted(mem):
        if mem.get(a) == 0x20 and mem.get(a+1) in (0xB6,) and mem.get(a+2) == 0xB0:
            p = mem[a+3] | mem[a+4] << 8; x = y = None
            for k in range(a-8, a):
                if mem.get(k) == 0xA2: x = mem[k+1]
                if mem.get(k) == 0xA0: y = mem[k+1]
            h = mem.get(p, 0)
            print('%04X x=%s y=%s ptr=%04X hdr=%02X %s' % (a, x, y, p, h, dec(mem, p+1, (h >> 4)*(h & 15))))
