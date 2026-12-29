"""Render raw bytes as 2bpp NES tiles. Usage: chr_sheet.py out.png file.bin [file.bin ...]"""
import sys
from PIL import Image, ImageDraw
def sheet(data, cols=16, z=3):
    n = len(data) // 16
    im = Image.new('L', (cols*9*z+30, ((n+cols-1)//cols)*9*z+4), 60)
    dr = ImageDraw.Draw(im)
    for t in range(n):
        x, y = t % cols, t // cols
        if x == 0: dr.text((2, y*9*z+6), f'{t:03X}', fill=255)
        for r in range(8):
            a, b = data[t*16+r], data[t*16+r+8]
            for c in range(8):
                v = (a >> (7-c) & 1) | (b >> (7-c) & 1) << 1
                X, Y = 30+(x*9+c)*z, (y*9+r)*z
                im.paste((0, 110, 180, 255)[v], (X, Y, X+z, Y+z))
    return im
if __name__ == '__main__':
    ims = [sheet(open(f, 'rb').read()) for f in sys.argv[2:]]
    W = sum(i.width+8 for i in ims); H = max(i.height for i in ims)
    out = Image.new('L', (W, H), 30); x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width+8
    out.save(sys.argv[1])
