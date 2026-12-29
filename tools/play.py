"""Headless game driver (Mesen 2 test runner).
Usage: play.py [--disk img] [--load state] [--save state] [--sheet out.png] cmd...
Commands: wNNN wait frames | a b start select up down left right (append *N to repeat, :H to hold H frames)
          mash:N quick A presses | match:MAXFRAMES:NAME play a match with A, shots on score changes | reset | 2a 2up.. player 2 | s:NAME screenshot | dump:TYPE:START:LEN:FILE (ram/chr/oam/pal, hex) | poke:ADDR:VAL
          watch:START:END:read|write|exec | state:FILE | save:NAME (mid-run state)
States live in work/emulator/states, shots in work/emulator/shots."""
import subprocess, sys, os, re, tempfile, time
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMU = os.path.join(ROOT, 'work', 'emulator')
ORIG = os.path.join(ROOT, 'work', 'output', 'Kattobi! Douji (Japan).fds')
fwd = lambda p: os.path.abspath(p).replace('\\', '/')
esc = lambda p: fwd(p).replace(' ', '|')

def run(cmds, disk=ORIG, load=None, save=None, timeout=100, sheet=None):
    st = lambda n: os.path.join(EMU, 'states', n + '.mss')
    shots, lines = [], []
    if load: lines += [f'load {esc(st(load))}', 'wait 1']
    for c in cmds:
        m = re.fullmatch(r'(a|b|start|select|up|down|left|right)(?::(\d+))?(?:\*(\d+))?', c)
        if re.fullmatch(r'w\d+', c): lines.append(f'wait {c[1:]}')
        elif m: lines += [f'press {m[1]} {m[2] or 4} 10'] * int(m[3] or 1)
        elif c == 'reset': lines.append('reset')
        elif (m := re.fullmatch(r'2(a|b|start|select|up|down|left|right)(?:\*(\d+))?', c)): lines += [f'press2 {m[1]} 4 10'] * int(m[2] or 1)
        elif c.startswith('match:'):
            _, n, f = c.split(':'); lines.append(f'match {n} ' + esc(os.path.join(EMU, 'shots', f)))
        elif c.startswith('mash:'): lines += ['press a 3 5'] * int(c[5:])
        elif c.startswith('s:'):
            p = os.path.join(EMU, 'shots', c[2:] + '.png'); shots.append(p); lines.append(f'shot {esc(p)}')
        elif c.startswith('save:'): lines.append(f'save {esc(st(c[5:]))}')
        elif c.startswith('state:'): lines.append(f'state {esc(c[6:])}')
        elif c.startswith('dump:'):
            _, t, a, n, f = c.split(':', 4); lines.append(f'dump {t} {a} {n} {esc(f)}')
        elif c.startswith(('poke:', 'watch:')): lines.append(c.replace(':', ' '))
        else: raise SystemExit('unknown command ' + c)
    if save: lines.append(f'save {esc(st(save))}')
    lines.append('wait 1')
    os.makedirs(os.path.join(EMU, 'jobs'), exist_ok=True)
    with tempfile.TemporaryDirectory(dir=os.path.join(EMU, 'jobs')) as td:
        job = os.path.join(td, 'job.txt'); open(job, 'w').write('\n'.join(lines))
        lua = os.path.join(td, 'driver.lua')
        open(lua, 'w').write(f'JOBFILE="{fwd(job)}"\n' + open(os.path.join(ROOT, 'tools', 'mesen_driver.lua')).read())
        t = time.time()
        r = subprocess.run([os.path.join(EMU, 'mesen', 'Mesen.exe'), '--testRunner', f'--timeout={timeout}', lua, os.path.abspath(disk)],
                           capture_output=True, text=True, timeout=timeout + 20, creationflags=0x08000000)
        log = open(job + '.log').read() if os.path.exists(job + '.log') else '(no log: script did not start)'
    ok = 'done frame' in log
    if sheet and shots:
        ims = [Image.open(p).convert('RGB') for p in shots if os.path.exists(p)]
        n = min(4, len(ims)); w, h = ims[0].size
        out = Image.new('RGB', (n * (w + 4), -(-len(ims) // n) * (h + 4)), (255, 0, 255))
        for k, im in enumerate(ims): out.paste(im, (k % n * (w + 4), k // n * (h + 4)))
        out.save(sheet)
    return ok, log, r, time.time() - t

if __name__ == '__main__':
    a = sys.argv[1:]; kw = {}
    while a and a[0].startswith('--'): kw[a[0][2:]] = a[1]; a = a[2:]
    if 'timeout' in kw: kw['timeout'] = int(kw['timeout'])
    ok, log, r, dt = run(a, **kw)
    print(log[-6000:], r.stdout[-1500:], r.stderr[-1500:], f'rc={r.returncode} {dt:.1f}s', 'OK' if ok else 'FAILED')
