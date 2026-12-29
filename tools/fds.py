"""FDS disk image parser. Usage: python tools/fds.py <image.fds> [extract_dir]"""
import sys, os
SIDE = 65500

def parse(img):
    """Return a list of file dicts; 'off' is the absolute offset of the file data in the image."""
    base = 16 if img[:4] == b'FDS\x1a' else 0
    files = []
    for side in range((len(img) - base) // SIDE):
        s = base + side * SIDE
        assert img[s] == 1 and img[s+1:s+15] == b'*NINTENDO-HVC*', 'bad disk header'
        assert img[s+56] == 2, 'missing file-count block'
        count, p, idx = img[s+57], s + 58, 0
        while p < s + SIDE and img[p] == 3:
            h = img[p:p+16]
            size = h[13] | h[14] << 8
            assert img[p+16] == 4, 'missing data block'
            files.append(dict(side=side, index=idx, num=h[1], id=h[2], name=h[3:11].decode('latin1'),
                              load=h[11] | h[12] << 8, size=size, kind=h[15], off=p+17,
                              hidden=idx >= count))
            p += 17 + size
            idx += 1
        files.append(dict(side=side, index=-1, name='<free>', off=p, size=s + SIDE - p, count=count))
    return files

if __name__ == '__main__':
    img = open(sys.argv[1], 'rb').read()
    for f in parse(img):
        if f['index'] < 0:
            tail = img[f['off']:f['off']+f['size']]
            print(f"side {f['side']} declared={f['count']} free={f['size']} nonzero_tail={sum(b != 0 for b in tail)}")
            continue
        print(f"s{f['side']} #{f['index']:2} num={f['num']:02X} id={f['id']:02X} {f['name']!r:12} "
              f"load={f['load']:04X}-{f['load']+f['size']-1:04X} size={f['size']:5} kind={'PCN'[f['kind']] if f['kind']<3 else f['kind']} off={f['off']:05X}{' HIDDEN' if f['hidden'] else ''}")
        if len(sys.argv) > 2:
            os.makedirs(sys.argv[2], exist_ok=True)
            n = ''.join(c if c.isalnum() else '_' for c in f['name'])
            open(os.path.join(sys.argv[2], f"s{f['side']}_{f['index']:02}_{n}_{f['load']:04X}.bin"), 'wb').write(img[f['off']:f['off']+f['size']])
