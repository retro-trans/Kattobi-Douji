"""Play a match to its end with button presses only, rewinding to the best of several attempts.
Usage: play_match.py DISK STATE_IN STATE_OUT NAME [chunk frames] [lanes]
Each chunk is played by several lanes that start a few frames apart (so the cards fall differently);
the lane with the best lead is kept. Lanes use their own disk copies."""
import sys, os, re, shutil
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import play
disk, src, dst, name = sys.argv[1:5]
n = int(sys.argv[5]) if len(sys.argv) > 5 else 6000
lanes = int(sys.argv[6]) if len(sys.argv) > 6 else 3
ST = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work', 'emulator', 'states')
disks = []
for j in range(lanes):
    d = os.path.join(os.path.dirname(disk), f'lane{j}.fds'); shutil.copyfile(disk, d); disks.append(d)
def lane(k, j, state):
    tag = f'{name}_{k:02d}{"abcdef"[j]}'
    ok, log, r, dt = play.run([f'w{1 + j * 11 + k % 5}', f'match:{n}:{tag}'], disk=disks[j], load=state, save=f'{dst}_l{j}', timeout=300)
    m = re.findall(r'^match .*?(\d+) (top|bottom) +(\d+)-(\d+)', log, re.M)
    if not ok or not m: return None
    i, h, a, b = m[-1]
    return int(a) - int(b), int(i), h, f'{a}-{b}', 'match over' in log, j, dt
state = src
for k in range(80):
    with ThreadPoolExecutor(lanes) as ex: res = [x for x in ex.map(lambda j: lane(k, j, state), range(lanes)) if x]
    if not res: print('FAILED', k); break
    best = max(res, key=lambda x: (x[0] - (50 if x[4] and x[0] <= 0 else 0), x[1]))
    shutil.copyfile(os.path.join(ST, f'{dst}_l{best[5]}.mss'), os.path.join(ST, f'{dst}.mss')); state = dst
    print(f'chunk {k} {best[6]:.0f}s keep {"abcdef"[best[5]]}: {best[1]} {best[2]} {best[3]}  (all: {", ".join(x[3] for x in res)})', flush=True)
    if best[4]: print('OVER', best[3]); break
