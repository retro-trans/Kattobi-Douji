"""Print the wrapped story pages and list pages that overflow their box (3 lines, 128 px)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
CH = {0x16: 1, 0x1A: 1}
bad = 0
for i in range(0x3F):
    try:
        _, pages = build.story_bytes(i, build.EN['story_%02X' % i], CH.get(i, 0))
        if '-v' in sys.argv: print('%02X' % i, ' || '.join(' / '.join(l for _, l in p) for p, _ in pages))
    except AssertionError as e: bad += 1; print('OVERFLOW', '%02X' % i, e)
print(bad, 'overflowing messages')
