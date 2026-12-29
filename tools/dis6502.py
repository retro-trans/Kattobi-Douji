"""Minimal 6502 disassembler with recursive tracing.
Usage: dis6502.py out.asm file.bin[,file.bin...] entry[,entry...]   (load address = last _XXXX in the file name)
Without entries, a linear listing is produced. '--refs LO HI' style searches: grep the output."""
import sys, re
M = {}
def d(s):
    for t in s.split():
        o, n, a = t.split(':'); M[int(o, 16)] = (n, a)
d("""00:BRK:imp 01:ORA:izx 05:ORA:zp 06:ASL:zp 08:PHP:imp 09:ORA:imm 0A:ASL:imp 0D:ORA:abs 0E:ASL:abs 10:BPL:rel 11:ORA:izy 15:ORA:zpx 16:ASL:zpx 18:CLC:imp 19:ORA:aby 1D:ORA:abx 1E:ASL:abx
20:JSR:abs 21:AND:izx 24:BIT:zp 25:AND:zp 26:ROL:zp 28:PLP:imp 29:AND:imm 2A:ROL:imp 2C:BIT:abs 2D:AND:abs 2E:ROL:abs 30:BMI:rel 31:AND:izy 35:AND:zpx 36:ROL:zpx 38:SEC:imp 39:AND:aby 3D:AND:abx 3E:ROL:abx
40:RTI:imp 41:EOR:izx 45:EOR:zp 46:LSR:zp 48:PHA:imp 49:EOR:imm 4A:LSR:imp 4C:JMP:abs 4D:EOR:abs 4E:LSR:abs 50:BVC:rel 51:EOR:izy 55:EOR:zpx 56:LSR:zpx 58:CLI:imp 59:EOR:aby 5D:EOR:abx 5E:LSR:abx
60:RTS:imp 61:ADC:izx 65:ADC:zp 66:ROR:zp 68:PLA:imp 69:ADC:imm 6A:ROR:imp 6C:JMP:ind 6D:ADC:abs 6E:ROR:abs 70:BVS:rel 71:ADC:izy 75:ADC:zpx 76:ROR:zpx 78:SEI:imp 79:ADC:aby 7D:ADC:abx 7E:ROR:abx
81:STA:izx 84:STY:zp 85:STA:zp 86:STX:zp 88:DEY:imp 8A:TXA:imp 8C:STY:abs 8D:STA:abs 8E:STX:abs 90:BCC:rel 91:STA:izy 94:STY:zpx 95:STA:zpx 96:STX:zpy 98:TYA:imp 99:STA:aby 9A:TXS:imp 9D:STA:abx
A0:LDY:imm A1:LDA:izx A2:LDX:imm A4:LDY:zp A5:LDA:zp A6:LDX:zp A8:TAY:imp A9:LDA:imm AA:TAX:imp AC:LDY:abs AD:LDA:abs AE:LDX:abs B0:BCS:rel B1:LDA:izy B4:LDY:zpx B5:LDA:zpx B6:LDX:zpy B8:CLV:imp B9:LDA:aby BA:TSX:imp BC:LDY:abx BD:LDA:abx BE:LDX:aby
C0:CPY:imm C1:CMP:izx C4:CPY:zp C5:CMP:zp C6:DEC:zp C8:INY:imp C9:CMP:imm CA:DEX:imp CC:CPY:abs CD:CMP:abs CE:DEC:abs D0:BNE:rel D1:CMP:izy D5:CMP:zpx D6:DEC:zpx D8:CLD:imp D9:CMP:aby DD:CMP:abx DE:DEC:abx
E0:CPX:imm E1:SBC:izx E4:CPX:zp E5:SBC:zp E6:INC:zp E8:INX:imp E9:SBC:imm EA:NOP:imp EC:CPX:abs ED:SBC:abs EE:INC:abs F0:BEQ:rel F1:SBC:izy F5:SBC:zpx F6:INC:zpx F8:SED:imp F9:SBC:aby FD:SBC:abx FE:INC:abx""")
L = dict(imp=1, imm=2, zp=2, zpx=2, zpy=2, izx=2, izy=2, rel=2, abs=3, abx=3, aby=3, ind=3)
F = dict(imp='', imm='#$%02X', zp='$%02X', zpx='$%02X,X', zpy='$%02X,Y', izx='($%02X,X)', izy='($%02X),Y', rel='$%04X', abs='$%04X', abx='$%04X,X', aby='$%04X,Y', ind='($%04X)')
def ins(mem, a):
    n, m = M.get(mem.get(a, -1), (None, None))
    if n is None or any(a+i not in mem for i in range(L[m])): return None
    k = L[m]; v = None
    if k == 2: v = mem[a+1]
    if k == 3: v = mem[a+1] | mem[a+2] << 8
    if m == 'rel': v = a + 2 + (v - 256 if v > 127 else v)
    return n, m, k, v
def text(i): return (i[0] + ' ' + (F[i[1]] % i[3] if i[3] is not None else '')).strip()
if __name__ == '__main__':
    mem = {}
    for f in sys.argv[2].split(','):
        b = int(re.search(r'_([0-9A-F]{4})\.bin$', f)[1], 16)
        for i, x in enumerate(open(f, 'rb').read()): mem[b+i] = x
    seen = {}
    todo = [int(x, 16) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else []
    labels = set(todo)
    while todo:
        a = todo.pop()
        while a not in seen:
            i = ins(mem, a)
            if not i: break
            seen[a] = i
            if i[1] == 'rel' or i[0] == 'JSR' or (i[0] == 'JMP' and i[1] == 'abs'): labels.add(i[3]); todo.append(i[3])
            if i[0] in ('RTS', 'RTI', 'JMP', 'BRK'): break
            a += i[2]
    with open(sys.argv[1], 'w') as o:
        if not seen:
            a = min(mem)
            while a in mem:
                i = ins(mem, a)
                o.write(f"{a:04X}  {text(i) if i else '.db $%02X' % mem[a]}\n"); a += i[2] if i else 1
        else:
            prev = None
            for a in sorted(seen):
                if prev is not None and a != prev: o.write(f"---- gap {prev:04X}-{a-1:04X}\n")
                if a in labels: o.write(f"L{a:04X}:\n")
                o.write(f"{a:04X}  {text(seen[a])}\n"); prev = a + seen[a][2]
