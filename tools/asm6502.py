"""Tiny two-pass 6502 assembler: labels, NAME = expr, .byte, .word, <, >, + - arithmetic, local use only."""
import re
from dis6502 import M, L
OP = {(n, m): o for o, (n, m) in M.items()}
def assemble(src, org, syms=None):
    syms = dict(syms or {}); lines = []
    for ln in src.split('\n'):
        ln = ln.split(';')[0].strip()
        while True:
            m = re.match(r'(\w+):\s*(.*)', ln)
            if not m: break
            lines.append(('label', m[1])); ln = m[2]
        if not ln: continue
        m = re.match(r'(\w+)\s*=\s*(.+)', ln)
        if m: lines.append(('set', m[1], m[2])); continue
        p = ln.split(None, 1); lines.append(('op', p[0], p[1].strip() if len(p) > 1 else ''))
    def ev(e, final):
        e = e.strip()
        if e[0] in '<>':
            v = ev(e[1:], final); return None if v is None else (v & 255 if e[0] == '<' else v >> 8)
        py = re.sub(r'\$([0-9A-Fa-f]+)', r'0x\1', e); names = re.findall(r'\b[A-Za-z_]\w*', re.sub(r'0x[0-9A-Fa-f]+', '', py))
        if any(n not in syms for n in names):
            if final: raise NameError(f'undefined in {e}')
            return None
        return eval(py, {}, syms)
    size = {}
    for pas in (0, 1, 2):
        out = bytearray(); pc = org
        for k, l in enumerate(lines):
            if l[0] == 'label':
                if pas == 0 and l[1] in syms: raise NameError('duplicate label ' + l[1])
                syms[l[1]] = pc; continue
            if l[0] == 'set': syms[l[1]] = ev(l[2], pas == 2); continue
            _, op, a = l; op = op.upper(); b = b''
            if op == '.BYTE': b = bytes((ev(x, pas == 2) or 0) & 255 for x in a.split(','))
            elif op == '.WORD':
                for x in a.split(','): b += ((ev(x, pas == 2) or 0) & 65535).to_bytes(2, 'little')
            else:
                if a == '' or a.upper() == 'A': mode, v = 'imp', None
                elif a[0] == '#': mode, v = 'imm', ev(a[1:], pas == 2)
                elif (op, 'rel') in OP: mode, v = 'rel', ev(a, pas == 2)
                elif re.fullmatch(r'\(.+\),\s*[Yy]', a): mode, v = 'izy', ev(a[1:a.rindex(')')], pas == 2)
                elif re.fullmatch(r'\(.+,\s*[Xx]\)', a): mode, v = 'izx', ev(a[1:a.rindex(',')], pas == 2)
                elif a[0] == '(' and op == 'JMP': mode, v = 'ind', ev(a[1:-1], pas == 2)
                else:
                    ix = re.search(r',\s*([XxYy])$', a); s = ix[1].lower() if ix else ''
                    v = ev(a[:ix.start()] if ix else a, pas == 2)
                    if k not in size: size[k] = 'zp' if v is not None and v < 256 and (op, 'zp'+s) in OP else 'ab' + ('s' if not s else '')
                    mode = size[k] + s
                    mode = {'abx': 'abx', 'aby': 'aby', 'abs': 'abs'}.get(mode, mode)
                if (op, mode) not in OP: raise SyntaxError(f'{op} {a} ({mode})')
                b = bytes([OP[op, mode]]); n = L[mode] - 1; v = v or 0
                if mode == 'rel':
                    v = v - pc - 2
                    if pas == 2 and not -128 <= v <= 127: raise ValueError(f'branch out of range: {op} {a}')
                    b += bytes([v & 255])
                elif n:
                    if pas == 2 and not -128 <= v < 256**n: raise ValueError(f'operand too large: {op} {a}')
                    b += (v & (256**n - 1)).to_bytes(n, 'little')
            out += b; pc += len(b)
    return bytes(out), syms
if __name__ == '__main__':
    b, s = assemble('X1 = $20\nstart: LDA #<tbl\nSTA X1\nLDA (X1),Y\nLDA tbl,X\nBNE start\nJMP start\ntbl: .byte 1,$FF\n.word start', 0x9000)
    assert b.hex() == 'a90e8520b120bd0e90d0f54c009001ff0090', b.hex(); print('assembler self-test OK')
