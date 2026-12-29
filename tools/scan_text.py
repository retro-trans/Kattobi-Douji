"""Find runs of tile-encoded text. Usage: scan_text.py out.txt file... (load address = last _XXXX in the name)"""
import sys, re, os
H = 'あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわんぁぃぅぇぉゃゅょっ、。「」！＆ー？・゛1234567890RPWを゜▶'
K = 'アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワンェョッ'
T = {i: c for i, c in enumerate(H)}
T.update({0xB0+i: c for i, c in enumerate(K)})
if __name__ == '__main__':
    out = open(sys.argv[1], 'w', encoding='utf-8')
    for f in sys.argv[2:]:
        d = open(f, 'rb').read(); base = int(re.search(r'_([0-9A-F]{4})\.bin$', f)[1], 16)
        out.write(f'\n##### {os.path.basename(f)}\n')
        for p in range(0, len(d), 32):
            r = d[p:p+32]
            out.write(f"{base+p:04X} {r.hex(' ')}  {''.join(T.get(b, '.') for b in r)}\n")
