"""Jump to story scenes in the built disk and save contact sheets of the distinct screens.
Usage: python tools/scene_sweep.py FIRST LAST OUT.png [state]   (scene numbers in hex; state = a save made on the first map screen)"""
import sys, os, glob, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.path.join(R, 'work', 'emulator', 'shots')
first, last, out = int(sys.argv[1], 16), int(sys.argv[2], 16), sys.argv[3]; state = sys.argv[4] if len(sys.argv) > 4 else 'e_mapnow'
disk = max(glob.glob(os.path.join(R, 'work', 'output', '*English*.fds')), key=os.path.getmtime)
N = 8
def run(sc):
    acts = ['w400', f'poke:80AD:{sc:02X}', f'poke:80AE:{sc:02X}', 'a', 'w300'] + sum([[f's:sw{sc:02X}_{i}', 'a', 'w200'] for i in range(N)], [])
    r = subprocess.run([sys.executable, os.path.join(R, 'tools', 'play.py'), '--disk', disk, '--load', state] + acts, capture_output=True, text=True)
    return sc, r.stdout.strip().splitlines()[-1:] 
with ThreadPoolExecutor(3) as ex: res = list(ex.map(run, range(first, last + 1)))
tiles = []
for sc, msg in res:
    if not msg or 'OK' not in msg[0]: print('%02X' % sc, msg)
    seen = set()
    for i in range(N):
        p = os.path.join(S, f'sw{sc:02X}_{i}.png')
        if not os.path.exists(p): print('no shot', p); continue
        im = Image.open(p).convert('RGB').crop((16, 16, 240, 208)); k = im.tobytes()
        if k in seen or not im.getbbox(): continue
        seen.add(k); d = ImageDraw.Draw(im); d.text((2, 178), f'{sc:02X}.{i}', fill=(255, 255, 0)); tiles.append(im)
W = 6; sheet = Image.new('RGB', (W*228, ((len(tiles)+W-1)//W)*196), (255, 0, 255))
for i, t in enumerate(tiles): sheet.paste(t, ((i % W)*228, (i//W)*196))
sheet.save(out); print(len(tiles), 'screens', out)
