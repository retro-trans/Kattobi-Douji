"""Title logo: draws "Kattobi! DOUJI" with round strokes and stores it in pattern table 1 (OP-1, tiles 08-7C)
and the title layout in OPEN (rows 2-9). Colours: 1 dark red, 2 salmon, 3 cream."""
import os
from PIL import Image, ImageDraw, ImageFilter
K = 8                                                   # drawing scale
COL, ROW, COLS, ROWS, NT = 5, 2, 22, 8, 0x9392 - 2*32 - 7
FREE = list(range(0x08, 0x7D))                          # the original logo's tiles plus its unused gaps
arc = lambda cx, cy, rx, ry, a, b, n=24: [(cx + rx*__import__('math').cos((a + (b-a)*i/n)*0.0174533), cy + ry*__import__('math').sin((a + (b-a)*i/n)*0.0174533)) for i in range(n+1)]
# strokes on a unit box: x 0..1, y 0 (top) .. 1 (base line)
L = {
 'K': [[(0, 0), (0, 1)], [(.95, 0), (.1, .58)], [(.4, .42), (1, 1)]],
 'a': [arc(.45, .68, .45, .32, 0, 360), [(.95, .36), (.95, 1)]],
 't': [[(.45, .08), (.45, .8), (.6, .98), (.9, .98)], [(0, .38), (.9, .38)]],
 'o': [arc(.5, .68, .5, .32, 0, 360)],
 'b': [[(0, 0), (0, 1)], arc(.5, .68, .5, .32, 0, 360)],
 'i': [[(0, .4), (0, 1)], [(0, .04), (0, .05)]],
 '!': [[(.3, 0), (.1, .62)]],
 'D': [[(0, 0), (0, 1), (.35, 1)] + arc(.35, .5, .65, .5, 90, -90) + [(0, 0)]],
 'O': [arc(.5, .5, .5, .5, 0, 360)],
 'U': [[(0, 0), (0, .55)] + arc(.5, .55, .5, .45, 180, 0) + [(1, 0)]],
 'J': [[(.2, 0), (1, 0)], [(.75, 0), (.75, .6)] + arc(.375, .6, .375, .4, 0, 170)],
 'I': [[(0, 0), (0, 1)]],
}
def mask(words, thick, W, H):
    im = Image.new('L', (W*K, H*K)); d = ImageDraw.Draw(im); r = thick*K/2
    for ch, x, y, w, h in words:
        for s in L[ch]:
            p = [((x + a*w)*K, (y + b*h)*K) for a, b in s]
            if len(p) > 1: d.line(p, fill=255, width=int(2*r), joint='curve')
            for a, b in p: d.ellipse((a-r, b-r, a+r, b+r), fill=255)
    return im.resize((W, H), Image.BOX).point(lambda v: 255 if v > 118 else 0)
def grow(m, n=1):
    for _ in range(n): m = m.filter(ImageFilter.MaxFilter(3))
    return m
P = dict(tx=28, ty=6, lx=23, ly=39, lw=17, gap=15, tg=7, lh=18)
def draw():
    W, H = COLS*8, ROWS*8; im = Image.new('L', (W, H), 0)
    # upper line, stepping upward slightly like the original
    top = []; x = P['tx']
    for i, (c, w) in enumerate((('K', 11), ('a', 9), ('t', 8), ('t', 8), ('o', 9), ('b', 9), ('i', 1), ('!', 5))):
        top.append((c, x, P['ty'], w, 16)); x += w + P['tg'] + (1 if c == 'i' else 0)
    low = []; x = P['lx']
    for c, w in (('D', P['lw']), ('O', P['lw']), ('U', P['lw']), ('J', P['lw']), ('I', 1)): low.append((c, x, P['ly'], w, P['lh'])); x += w + P['gap']
    a = mask(top, 5, W, H); b = mask(low, 10, W, H); inner = mask(low, 7.4, W, H)
    def paint(m, v): im.paste(v, mask=m)
    paint(grow(b, 2), 0); paint(grow(b), 1); paint(b, 3); paint(inner, 2)
    paint(grow(a, 2), 0); paint(grow(a), 1); paint(a, 3)
    ball = ImageDraw.Draw(im); bx, by = top[-1][1] + 1, P['ty'] + 18      # the exclamation mark's dot is a baseball
    ball.ellipse((bx-4, by-4, bx+4, by+4), fill=1); 
    for px, py in ((-2, -2), (-1, -1), (-1, 0), (-1, 1), (-2, 2), (2, -2), (1, -1), (1, 0), (1, 1), (2, 2)): im.putpixel((bx+px, by+py), 3)
    return im
def apply(op1, opn):
    im = draw(); px = im.load(); seen = {bytes(16): 0x04}; free = iter(FREE); grid = []
    for r in range(ROWS):
        for c in range(COLS):
            t = bytearray(16)
            for y in range(8):
                for x in range(8):
                    v = px[c*8+x, r*8+y]; t[y] |= (v & 1) << (7-x); t[y+8] |= (v >> 1) << (7-x)
            t = bytes(t)
            if t not in seen:
                seen[t] = next(free); op1.put(0x1000 + seen[t]*16, t)
            grid.append(seen[t])
    for r in range(ROWS): opn.put(NT + (ROW+r)*32 + COL, bytes(grid[r*COLS:(r+1)*COLS]))
    return len(seen) - 1
if __name__ == '__main__':
    im = draw().convert('P'); im.putpalette([0,0,0, 180,50,30, 250,130,110, 250,210,200] + [0]*756); im.resize((im.width*5, im.height*5), 0).save('work/emulator/shots/logo.png')
