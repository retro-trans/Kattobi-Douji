"""Extract every text record to work/source/script.json (local only: contains the Japanese source)."""
import json, os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fds import parse
from scan_text import T
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'work', 'output', 'Kattobi! Douji (Japan).fds')
CTL = {0xFE: '\n', 0xFD: '{next}', 0xFC: '{choice}', 0xFF: '', 0x6E: ' '}
def files(path=ORIG):
    img = open(path, 'rb').read()
    return {(f['side'], f['id']): (f, bytearray(img[f['off']:f['off']+f['size']])) for f in parse(img) if f['index'] >= 0}
class Mem:
    def __init__(s, fs, keys):
        s.m = {}
        for k in keys:
            f, d = fs[k]
            for i, b in enumerate(d): s.m[f['load']+i] = b
    def __getitem__(s, a): return s.m[a]
    def w(s, a): return s.m[a] | s.m[a+1] << 8
    def raw(s, a, n): return bytes(s.m[a+i] for i in range(n))
dec = lambda b: ''.join(CTL.get(x, T.get(x, '<%02X>' % x)) for x in b)
MSG_SITES = [0xBA34, 0xBA45, 0xBA53, 0xBA64, 0xBA73, 0xBA88, 0xBA98, 0xBAA7, 0xBAB3, 0xBABE, 0xBAC9, 0xBAD4, 0xBADE, 0xBAEA, 0xBAFB]
def records():
    fs = files(); t = Mem(fs, [(0, 0x82)]); m = Mem(fs, [(0, 5), (0, 6), (0, 0x93), (1, 0x95)]); out = []
    def add(i, cat, a, b, **k): out.append(dict(id=i, cat=cat, addr='%04X' % a, src=dec(b), crc='%08X' % zlib.crc32(b), **k))
    for i in range(0x3F):
        p = q = t.w(0x9E3C+2*i)
        while t[q] < 0xFC or t[q] in (0xFE,) or (t[q] == 0xFC and i in (0x14, 0x15) and False): q += 1
        add('story_%02X' % i, 'story', p, t.raw(p, q-p+1))
    for i in range(11):
        p = m.w(0x85EA+2*i); add('team_%d' % i, 'team', p, m.raw(p+1, m[p] & 15), width=11)
        r = m.w(0xB19C+2*i)
        for k in range(9): add('name_%02d' % (i*9+k), 'name', r+8*k, m.raw(r+8*k, 4), team=i, stats=m.raw(r+8*k+4, 4).hex())
    for i in range(11): p = m.w(0xB63C+2*i); add('skill_%d' % i, 'skill', p, m.raw(p+1, m[p] & 15), width=11)
    for i, a in enumerate(MSG_SITES): p = m.w(a+3); add('match_%02d' % i, 'match', p, m.raw(p+1, m[p] & 15), width=13)
    for n, a, wd in (('ui_player1', 0x8400, 7), ('ui_player2', 0x8408, 7), ('ui_listhead', 0x8410, 8), ('ui_top', 0xA439, 5), ('ui_bottom', 0xA43F, 5),
                 ('ui_end', 0xA931, 7), ('ui_side', 0xAD28, 14), ('ui_save', 0xAD6A, 11), ('ui_yes', 0xAD7E, 8), ('ui_no', 0xAD91, 8),
                 ('ui_batting', 0x9E3D, 10), ('ui_pitching', 0x9E42, 10)):
        add(n, 'ui', a, m.raw(a+1, m[a] & 15), width=wd)
    for n, a, k in (('map_eisai', 0x921C, 4), ('map_uemachi', 0x9254, 4), ('map_american', 0x9263, 9), ('map_daigo', 0x9355, 4), ('map_shiratori', 0x9367, 4), ('map_arashi', 0x939C, 7), ('map_aozora', 0x9452, 4)):
        add(n, 'map', a, t.raw(a, k), width=k)
    for n in ('gfx_wait', 'gfx_error', 'gfx_logo'): out.append(dict(id=n, cat='gfx', src='(graphic)', crc='', addr=''))
    return out
if __name__ == '__main__':
    r = records(); p = os.path.join(ROOT, 'work', 'source', 'script.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(r, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    from collections import Counter; print(len(r), 'records', dict(Counter(x['cat'] for x in r)))
