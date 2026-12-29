"""Build the English disk image from the verified original. Usage: python tools/build.py [--version 0.x.y]
Memory/CHR plan is documented in docs/technical_notes.md."""
import sys, os, json, re, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fds import parse, SIDE
from asm6502 import assemble
from extract import files, ORIG, ROOT, MSG_SITES
import font
VERSION = '0.8.0'
SHA1 = 'cd8338b2adce9579a1876950ac1a2f275764efb3'
EN = json.load(open(os.path.join(ROOT, 'work', 'translation', 'en', 'script.en.json'), encoding='utf-8'))
SHORT = dict(Matsumoto='Matsu', Tsukahara='Tsuka', Yamashita='Yama', Wakamatsu='Waka', Yamamoto='Yama', Kawakami='Kawa',
             Shishimaru='Shishi', Tetsumaru='Tetsu', Nekoyama='Neko', Toshimichi='Toshi')
# ---- fixed 8x8 menu font: tile codes that replace the hiragana
FIX = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.!?\',:"/-&'
CODE = {c: i for i, c in enumerate(FIX)}
CODE.update({c: 0x40 + (int(c) - 1) % 10 for c in '0123456789'}); CODE[' '] = 0x6E
TOK = {'{B}': 0xFB, '{?}': 0xE9, '{>}': 0xEA}
def fixed(s):
    return bytes(TOK[t] if t in TOK else CODE[t] for t in re.findall(r'\{.\}|.', s))
def field(s, w=None):
    b = fixed(s); w = w or len(b); assert len(b) <= w <= 15, (s, len(b), w)
    return bytes([0x10 | w]) + b.ljust(w, b'\x6e')
two = lambda rows: bytes(rows) * 2                      # 1bpp -> colour 3 on both planes

class File:
    def __init__(s, meta, data): s.meta, s.d, s.base = meta, data, meta['load']
    def put(s, a, b):
        o = a - s.base; assert 0 <= o and o + len(b) <= len(s.d), f"{s.meta['name']} {a:04X}+{len(b)}"; s.d[o:o+len(b)] = b
    def get(s, a, n=1): return bytes(s.d[a-s.base:a-s.base+n])
    def expect(s, a, h): assert s.get(a, len(h)//2).hex() == h, f"{s.meta['name']} {a:04X}: {s.get(a, len(h)//2).hex()} != {h}"
    def patch(s, a, old, new):
        s.expect(a, old); n = bytes.fromhex(new) if isinstance(new, str) else new
        assert len(n) <= len(old)//2; s.put(a, n + b'\xEA' * (len(old)//2 - len(n)))
    def grow(s, end): assert end + 1 >= s.base + len(s.d); s.d += bytes(end + 1 - s.base - len(s.d))
class Pool:
    """First-fit allocator over free ranges [(file, start, end)]."""
    def __init__(s, *r): s.r = [list(x) for x in r]
    def add(s, b):
        for r in sorted(s.r, key=lambda r: r[2] - r[1]):
            if r[2] - r[1] + 1 >= len(b): a = r[1]; r[0].put(a, b); r[1] += len(b); return a
        raise MemoryError(f'pool full ({len(b)} bytes)')
    def free(s): return sum(r[2] - r[1] + 1 for r in s.r)
w16 = lambda v: v.to_bytes(2, 'little')

# ---- story text: glyph index bytes + F1 indent, FC choice, FD chain, FE newline, FF end; FB = page break
STORY_CHARS = [c for c in font.MAIN]
ARROW = 119         # a third line longer than this would touch the "more" arrow
def rewrap(words, room):
    """Three-line split with a short third line; the other two as even as possible."""
    c = []
    for i in range(1, len(words) - 1):
        for j in range(i + 1, len(words)):
            l = [' '.join(words[:i]), ' '.join(words[i:j]), ' '.join(words[j:])]; w = [font.width(x) for x in l]
            if w[0] - 1 <= room and w[1] - 1 <= room and w[2] <= ARROW: c.append((max(w), l))
    return min(c)[1]
WEAK = set('a an the i to of if in and or but my your any how from with for is lag'.split())    # do not end a line on these
def balance(words, room):
    """Wrap into the fewest lines, then choose the breaks with the most even line lengths."""
    n = len(words); best = {n: (0, 0, [])}
    for i in range(n - 1, -1, -1):
        c = []
        for j in range(i + 1, n + 1):
            l = ' '.join(words[i:j]); w = font.width(l) - 1
            if w <= room or j == i + 1: c.append((best[j][0] + 1, best[j][1] + (room - w) ** 2, [l] + best[j][2]))
        best[i] = min(c)
    out = best[0][2]
    if len(out) == 2:                       # short text: break after a sentence, else fill the first line
        ok = [i for i in range(1, n) if all(font.width(' '.join(x)) - 1 <= room for x in (words[:i], words[i:]))]
        full = [i for i in ok if n - i > 1 and words[i-1].lower() not in WEAK]
        k = max([i for i in ok if words[i-1][-1] in '.!?'] or full or [0])
        if k: out = [' '.join(words[:k]), ' '.join(words[k:])]
    return out
def story_bytes(sid, text, chained=0):
    W = 128; idx = {c: i for i, c in enumerate(STORY_CHARS)}; pages = []
    for page in text.split('{page}'):
        tail = b''
        for t, c in (('{next}', 0xFD), ('{choice}', 0xFC)):
            if page.endswith(t): page = page[:-len(t)]; tail = bytes([c])
        lines = []
        for para in page.split('\n'):
            ind = para.startswith('{in}'); para = para.replace('{in}', ''); room = W - (16 if ind else 0)
            for l in balance(para.split(' '), room): lines.append((ind, l))
            if len(lines) == 3 and font.width(lines[2][1]) > ARROW: lines[-3:] = [(ind, l) for l in rewrap(para.split(' '), room)]
            assert all(font.width(l) - 1 <= room for _, l in lines), (sid, para)
        lim = 3 - (chained if not pages else 0)
        assert len(lines) <= lim, (sid, [l for _, l in lines])
        pages.append((lines, tail))
    out = b''
    for i, (lines, tail) in enumerate(pages):
        if i: out += b'\xFB'
        out += b'\xFE'.join((b'\xF1' if ind else b'') + bytes(idx[c] for c in l) for ind, l in lines) + tail
    return out + (b'' if tail else b'\xFF'), pages

STORY_ASM = '''
; Replaces the message printer. $1E = message id (bit 6 = lower box), $14 = scene script pointer.
        JSR $9729               ; $18 = text pointer
page:   LDA #0
        STA vline
        JSR newbuf
loop:   LDY #0
        LDA ($18),Y
        INC $18
        BNE l1
        INC $19
l1:     CMP #$F0
        BCS ctl
        JSR putc
        JMP loop
ctl:    CMP #$FE
        BEQ newln
        CMP #$FB
        BEQ pgbrk
        CMP #$FD
        BEQ chain
        CMP #$FC
        BEQ choice
        CMP #$F1
        BEQ indent
        LDA vline               ; FF: wait only when something is on the page
        ORA vpen
        BEQ done
        JMP waitclr
choice: JMP $96E3
indent: LDA #16
        STA vpen
        JMP loop
pgbrk:  JSR waitclr
        JMP page
chain:  LDA ($14),Y
        STA $1E
        INC $14
        BNE c1
        INC $15
c1:     JSR $9729
newln:  INC vline
        JSR newbuf
        JMP loop
done:   RTS
newbuf: LDX #15
        LDA #0
        STA vpen
n1:     STA vbuf,X
        DEX
        BPL n1
        RTS
waitclr: LDA $07FF              ; scene 1 (staff roll) advances by itself
        CMP #1
        BEQ w1
        JSR $9660
        JMP w2
w1:     LDA #$78
        JSR $9644
w2:     LDA #0
        JSR $A800
        JSR base
        JMP $99C2
base:   LDA #$20
        LDX #$A6
        BIT $1E
        BVC b1
        LDA #$22
        LDX #$2A
b1:     STA $17
        STX $16
        RTS
end:
'''
PUTC_ASM = '''
; A = glyph index. Shifts the glyph into a 2-tile buffer, uploads the touched tiles, waits like the original.
putc:   STA vch
        TAX
        LDA widths,X
        STA vw
        LDA #0
        STA $17
        LDA vch
        ASL
        ROL $17
        ASL
        ROL $17
        ASL
        ROL $17
        CLC
        ADC #<glyphs
        STA $16
        LDA $17
        ADC #>glyphs
        STA $17
        LDY #7
p1:     LDA #0
        STA vlo
        LDA vpen
        AND #7
        TAX
        LDA ($16),Y
p2:     DEX
        BMI p3
        LSR
        ROR vlo
        JMP p2
p3:     ORA vbuf,Y
        STA vbuf,Y
        LDA vlo
        ORA vbuf+8,Y
        STA vbuf+8,Y
        DEY
        BPL p1
        LDA vpen                ; column in tiles
        LSR
        LSR
        LSR
        STA vcol
        LDA #0
        STA vsrc
        LDA #3                  ; frames per letter (the original used 6 per kana)
        STA $1D
        JSR column
        LDA vpen
        AND #7
        CLC
        ADC vw
        CMP #10                 ; pixels used (width includes the gap) reach the second tile?
        BCC p4
        LDA #1                  ; send the first column before building the second
        JSR $9644
        DEC $1D
        INC vcol
        LDA #8
        STA vsrc
        JSR column
p4:
        LDA vpen
        AND #7
        CLC
        ADC vw
        CMP #8
        BCC p6
        LDX #7                  ; crossed a tile: second half becomes the first
p5:     LDA vbuf+8,X
        STA vbuf,X
        LDA #0
        STA vbuf+8,X
        DEX
        BPL p5
p6:     LDA vpen
        CLC
        ADC vw
        STA vpen
p7:     LDA #1
        JSR $9644
        JSR $900F
        LDA $F7
        AND #$C0
        BNE p8
        DEC $1D
        BNE p7
p8:     LDA vch
        CMP #spacech
        BEQ p9
        INC vtick
        LDA vtick
        LSR
        BCS p9
        LDA #0
        JSR $A800
p9:     RTS
; Text sits 4 px below the tile grid: glyph rows 0-3 go to the lower half of one tile, rows 4-7 to the upper half of the next.
column: LDY #0                  ; Y = write index in the BIOS VRAM buffer
        STY vhalf
        JSR tile
        INC vhalf
        JSR tile
        LDA #$FF
        STA $0302,Y
        RTS
tile:   LDA vline               ; pool index = half * 48 + line * 16 + column
        ASL
        ASL
        ASL
        ASL
        ORA vcol
        LDX vhalf
        BEQ t2
        CLC
        ADC #48
t2:     TAX
        LDA pool,X
        STA vtile
        LSR
        LSR
        LSR
        LSR
        ORA #$10                ; pattern table 1
        STA $0302,Y
        INY
        LDA vtile
        ASL
        ASL
        ASL
        ASL
        STA $0302,Y
        INY
        LDA #16
        STA $0302,Y
        INY
        LDA #2
        STA vcnt
t0:     LDX vsrc
        LDA vhalf
        BEQ t3
        INX
        INX
        INX
        INX
        JSR four
        JSR zero4
        JMP t4
t3:     JSR zero4
        JSR four
t4:
        DEC vcnt
        BNE t0
        TYA
        PHA
        JSR base
        PLA
        TAY
        LDA vline               ; name table = box + line * 64 + column
        LSR
        ROR
        ROR
        AND #$C0
        ORA vcol
        LDX vhalf
        BEQ t5
        ORA #$20
t5:     STA vlo
        LDA vline
        LSR
        LSR
        STA vcnt                ; (line >> 2) = 0
        LDA vlo
        CLC
        ADC $16
        STA vlo
        LDA $17
        ADC #0
        STA $0302,Y
        INY
        LDA vlo
        STA $0302,Y
        INY
        LDA #1
        STA $0302,Y
        INY
        LDA vtile
        STA $0302,Y
        INY
        RTS
four:   LDA #4
        STA vlo
f1:     LDA vbuf,X
        STA $0302,Y
        INX
        INY
        DEC vlo
        BNE f1
        RTS
zero4:  LDX #4
        LDA #0
z1:     STA $0302,Y
        INY
        DEX
        BNE z1
        LDX vsrc
        RTS
vhalf:  .byte 0
vbuf:   .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
vch:    .byte 0
vw:     .byte 0
vlo:    .byte 0
vpen:   .byte 0
vline:  .byte 0
vcol:   .byte 0
vsrc:   .byte 0
vtile:  .byte 0
vcnt:   .byte 0
vtick:  .byte 0
'''
LINEUP_ASM = '''
; File NAMES (side B), loaded over the story text at $8680 for the lineup phase only.
; Gives each of the 18 records ($070C, 8 bytes each) a slot, renders its name and stores it in
; pattern table 0 ($20 + slot*4, copied by the match) and pattern table 1 ($80 + slot*5, lineup).
initnames: JSR $A974
        LDA $FF
        AND #$7B                ; NMI off, VRAM increment 1; rendering is already off here
        STA $2000
        LDA #0
        STA slot
i1:     LDA slot
        ASL
        ASL
        ASL
        TAX
        LDA slot
        STA $070D,X
        LDA $070C,X
        CMP #99                 ; unset record (two-player select screen)
        BCC i1a
        LDA #0
i1a:    TAX
        LDA nameslo,X
        STA $36
        LDA nameshi,X
        STA $37
        JSR render              ; match form (at most 32 px)
        LDA #0                  ; table 0 address = $0200 + slot * 64
        STA $38
        LDA slot
        LSR
        ROR $38
        LSR
        ROR $38
        CLC
        ADC #2
        STA $2006
        LDA $38
        STA $2006
        LDA #4
        JSR tiles
        LDY endpos              ; a second string follows for names with a longer lineup form
        INY
        LDA ($36),Y
        CMP #$FE
        BNE i2
        TYA
        SEC                     ; skip the marker
        ADC $36
        STA $36
        BCC i1b
        INC $37
i1b:    JSR render
i2:     LDA #0                  ; table 1 address = $1800 + slot * 80
        STA $38
        LDA #$18
        STA $39
        LDX slot
        BEQ i4
i3:     LDA $38
        CLC
        ADC #80
        STA $38
        BCC i3a
        INC $39
i3a:    DEX
        BNE i3
i4:     LDA $39
        STA $2006
        LDA $38
        STA $2006
        LDA #5
        JSR tiles
        INC slot
        LDA slot
        CMP #18
        BEQ i6
        JMP i1
i6:     LDA $2002
        LDA $FF
        STA $2000
        RTS
render: LDX #39                 ; string at ($36): glyph indexes, $FD = kern back 1 px, $FF = end
        LDA #0
        STA pen
r1:     STA buf,X
        DEX
        BPL r1
        LDY #0
r2:     STY endpos
        LDA ($36),Y
        CMP #$FF
        BEQ r9
        CMP #$FD
        BNE r3
        DEC pen
        JMP r8
r3:     TAX
        LDA nwidths,X
        STA nw
        TXA
        LDX #0
        STX $3B
        ASL
        ROL $3B
        ASL
        ROL $3B
        ASL
        ROL $3B
        CLC
        ADC #<nglyphs
        STA $3A
        LDA $3B
        ADC #>nglyphs
        STA $3B
        LDA pen
        AND #7
        STA sh
        LDA pen
        AND #$F8
        TAX                     ; X = tile * 8 + row
        LDY #0
r4:     LDA #0
        STA lo
        LDA ($3A),Y
        STY row
        LDY sh
        BEQ r6
r5:     LSR
        ROR lo
        DEY
        BNE r5
r6:     ORA buf,X
        STA buf,X
        LDA lo
        ORA buf+8,X
        STA buf+8,X
        INX
        LDY row
        INY
        CPY #8
        BNE r4
        LDA pen
        CLC
        ADC nw
        STA pen
r8:     LDY endpos
        INY
        JMP r2
r9:     RTS
tiles:  STA cnt                 ; A tiles from buf, both planes, at the current VRAM address
        LDY #0
t1:     TYA
        TAX
        JSR plane
        JSR plane
        TXA
        TAY
        DEC cnt
        BNE t1
        RTS
plane:  TYA
        TAX
t2:     LDA buf,X
        STA $2007
        INX
        TXA
        AND #7
        BNE t2
        RTS
linename: LDA $B57C             ; prints the name of the record copied to $B57B at X,Y
        ASL
        ASL
        CLC
        ADC $B57C
        ADC #$80
        STA lnbuf+1
        ADC #1
        STA lnbuf+2
        ADC #1
        STA lnbuf+3
        ADC #1
        STA lnbuf+4
        ADC #1
        STA lnbuf+5
        JSR $B0B6
        .word lnbuf
        RTS
lnbuf:  .byte $15,0,0,0,0,0
slot:   .byte 0
cnt:    .byte 0
pen:    .byte 0
nw:     .byte 0
sh:     .byte 0
lo:     .byte 0
row:    .byte 0
endpos: .byte 0
buf:    .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
        .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
'''
HOOK_ASM = '''
; NMI hook in place of JSR $E86A: when asked, fetch 4 name tiles (plane 0) from pattern table 0.
        LDA nreq
        BNE h1
        JMP $E86A
h1:     LDX #0
h2:     LDA nhi
        STA $2006
        LDA nlo
        STA $2006
        LDA $2007               ; dummy read
        LDY #8
h3:     LDA $2007
        STA nbuf,X
        INX
        DEY
        BNE h3
        LDA nlo
        CLC
        ADC #16
        STA nlo
        CPX #32
        BNE h2
        LDA #0
        STA nreq
        RTS
nreq:   .byte 0
nhi:    .byte 0
nlo:    .byte 0
'''
MATCH_ASM = '''
; A = name slot, Y = first of 4 destination tiles in pattern table 1. Fills the string at $A1A9.
; $36-$3D belong to callers/helpers that run before; only X, Y and local bytes are used here.
matchname: STY dst
        STY $A1A9
        INY
        STY $A1AA
        INY
        STY $A1AB
        INY
        STY $A1AC
        LDX #0                  ; source = $0200 + slot * 64
        STX nlo
        LSR
        ROR nlo
        LSR
        ROR nlo
        CLC
        ADC #2
        STA nhi
        JSR $B040               ; let pending VRAM writes finish
        INC nreq
m1:     LDA nreq
        BNE m1
        LDA dst                 ; tiles $Bx -> $1Bx0
        ASL
        ASL
        ASL
        ASL
        STA nlo
        LDX #0
m2:     LDY #0                  ; two tiles per frame
m3:     LDA #$1B
        STA $0302,Y
        INY
        LDA nlo
        STA $0302,Y
        INY
        CLC
        ADC #16
        STA nlo
        LDA #16
        STA $0302,Y
        INY
        LDA #2
        STA pl
m4:     LDA nbuf,X
        STA $0302,Y
        INY
        INX
        TXA
        AND #7
        BNE m4
        TXA
        SEC
        SBC #8
        TAX
        DEC pl
        BNE m4
        TXA
        CLC
        ADC #8
        TAX
        AND #8
        BNE m3
        LDA #$FF
        STA $0302,Y
        TXA
        PHA
        JSR $B040
        PLA
        TAX
        CPX #32
        BNE m2
        RTS
dst:    .byte 0
pl:     .byte 0
nbuf:   .byte 0
'''
def build(version=VERSION, quiet=False):
    raw = open(ORIG, 'rb').read(); assert hashlib.sha1(raw).hexdigest() == SHA1, 'unexpected source image'
    F = {k: File(*v) for k, v in files().items()}; info = {}
    title, main1, main2, game1, game2 = F[0, 0x82], F[0, 5], F[0, 6], F[0, 0x93], F[1, 0x95]
    # --- fixed font in the hiragana tiles; '-' keeps tile 3C, which the scoreboard code uses directly
    c1 = F[0, 0x90]; assert CODE['-'] == 0x3C
    for t in range(0x40): c1.put(0x1000 + t*16, two(font.menu(FIX[t]) if t < len(FIX) else bytes(8)))
    # --- map labels in the katakana tiles
    c2 = F[0, 0x91]; c2.put(0x1B00, bytes(768)); t = 0xB0
    from extract import records
    for r in records():
        if r['cat'] != 'map': continue
        n = r['width']; s = EN[r['id']]; pad = (n*8 - font.width(s, font.NARROW) + 1) // 2
        for k, v in enumerate(font.render(s, n)):
            c2.put(0x1000 + (t+k)*16, two(v))
        big = [font.render(s, n)]
        shifted = [sum(big[0][k][y] << (8*(n-1-k)) for k in range(n)) >> pad for y in range(8)]
        for k in range(n): c2.put(0x1000 + (t+k)*16, two(bytes(shifted[y] >> (8*(n-1-k)) & 255 for y in range(8))))
        title.put(int(r['addr'], 16), bytes(range(t, t+n))); t += n
    assert t <= 0xE0
    # --- system tiles E0-EF: "Please wait", "Error"
    for s, first, n in ((EN['gfx_wait'], 0, 8), (EN['gfx_error'], 11, 3)):
        for k, v in enumerate(font.render(s, n, font.MAIN, False)): main2.put(0xCEBE + (first+k)*8, v)
    for ch, t in (('A', 26), ('B', 27)): main2.put(0xCEBE + t*8, font.menu(ch))      # disk side letters
    # --- story engine
    main1.grow(0x8FFF); ext = 0x8680
    widths = bytes(len(font.MAIN[c][0]) + 1 for c in STORY_CHARS); glyphs = b''.join(bytes(font.rows(c)) for c in STORY_CHARS)
    pooltiles = [x for x in list(range(0x40, 0x5D)) + list(range(0x60, 0x6D)) + list(range(0x70, 0x7D))][:48] + [r + k for r in range(0x80, 0xE0, 16) for k in range(8, 16)]   # second half: beside the portraits
    for a, b in (('widths', widths), ('glyphs', glyphs), ('pool', bytes(pooltiles))): info[a] = ext; main1.put(ext, b); ext += len(b)
    # two-step: the two code blocks reference each other
    sy = dict(widths=info['widths'], glyphs=info['glyphs'], pool=info['pool'], spacech=STORY_CHARS.index(' '), base=0)
    _, s1 = assemble(PUTC_ASM, ext, sy)
    ref = {k: s1[k] for k in ('putc', 'vbuf', 'vpen', 'vline')}
    code, s2 = assemble(STORY_ASM, 0x9743, ref); sy['base'] = s2['base']
    pcode, s1 = assemble(PUTC_ASM, ext, sy); assert {k: s1[k] for k in ref} == ref
    title.expect(0x9743, '202997a900851b'); assert s2['end'] <= 0x987F, hex(s2['end'])
    title.patch(0x96C9, 'a937', b'\xA9\x3B'); title.patch(0x96CE, 'a947', b'\xA9\x4B')      # yes/no pointer follows the text, 4 px lower
    title.put(0x9743, code); main1.put(ext, pcode); ext += len(pcode); info['putc'] = s1['putc']; info['vars'] = {k: v for k, v in s1.items() if k.startswith('v')}
    # --- names: record bytes 0-3 become id, slot, 0, 0; data and code go to the new side B file NAMES
    names = [EN['name_%02d' % i] for i in range(99)]
    for i in range(99): main2.put(0xB1B2 + 8*i, bytes([i, 0, 0, 0]))
    nch = sorted(set(''.join(names) + ''.join(SHORT.values()))); blob = bytearray(); at = []
    def nstr(n):
        o = b''
        for i, c in enumerate(n): o += (b'\xFD' if i and n[i-1] in 'TY' and c in 'aeosu' else b'') + bytes([nch.index(c)])
        return o + b'\xFF'
    lab = {}; org = 0x8680
    lab['nwidths'] = org + len(blob); blob += bytes(len(font.NARROW[c][0]) + 1 for c in nch)
    lab['nglyphs'] = org + len(blob); blob += b''.join(bytes(font.rows(c, font.NARROW)) for c in nch)
    for n in names:
        at.append(org + len(blob))
        if font.fits(n, 4): blob += nstr(n)
        else: font.render(n, 5); font.render(SHORT[n], 4); blob += nstr(SHORT[n]) + b'\xFE' + nstr(n)
    blob += b'\xFF'
    lab['nameslo'] = org + len(blob); blob += bytes(x & 255 for x in at)
    lab['nameshi'] = org + len(blob); blob += bytes(x >> 8 for x in at)
    code, s3 = assemble(LINEUP_ASM, org + len(blob), lab); blob += code
    assert org + len(blob) <= 0x9000; info['names_end'] = org + len(blob)
    namesf = File(dict(side=1, id=0x94, name='NAMES\0\0\0', load=org, kind=0), blob)
    title.put(0x9EBA, bytes(0xA7FD - 0x9EBA))
    pool = Pool([main1, ext, 0x8FFF], [title, 0x9EBA, 0xA7FC], [title, s2['end'], 0x987E])
    NEXTS = {0x16: 1, 0x17: 0, 0x1A: 1}
    texts = [(i, story_bytes(i, EN['story_%02X' % i], NEXTS.get(i, 0))[0]) for i in range(0x3F)]
    for i, b in sorted(texts, key=lambda x: -len(x[1])): title.put(0x9E3C + 2*i, w16(pool.add(b)))
    info['story_free'] = pool.free()
    # --- team names, lists (title phase and lineup)
    main1.put(0x8600, bytes(0x80)); tp = Pool([main1, 0x8600, 0x867F])      # must stay in MAIN1: TITLE is gone in the lineup
    for i in range(11): main1.put(0x85EA + 2*i, w16(tp.add(field(EN['team_%d' % i]))))
    main1.expect(0x8400, '17'); main1.expect(0x8408, '17'); main1.expect(0x8410, '18')
    main1.put(0x8400, field(EN['ui_player1'], 7)); main1.put(0x8408, field(EN['ui_player2'], 7)); main1.put(0x8410, field(EN['ui_listhead'], 8))
    main1.patch(0x838A, '2074a9', b'\x20' + w16(s3['initnames'])); main1.patch(0x8510, '20b6b07ab5', b'\x20' + w16(s3['linename']))
    # --- match: NMI hook (MAIN2 tail) and name box code (after the song data, both song files)
    assert not any(main2.get(0xCFBE, 66)); hs = dict(nbuf=0xDD00); _, h = assemble(HOOK_ASM, 0xCFBE, hs)
    ms = {k: h[k] for k in ('nreq', 'nhi', 'nlo')}; mcode, m = assemble(MATCH_ASM, 0xDCEE, ms)
    hcode, h = assemble(HOOK_ASM, 0xCFBE, dict(nbuf=m['nbuf'])); assert len(hcode) <= 66 and all(h[k] == v for k, v in ms.items()); main2.put(0xCFBE, hcode)
    main2.patch(0xA9BA, '206ae8', b'\x20' + w16(0xCFBE))
    match_end = 0xDCEE + len(mcode) + 31; assert match_end <= 0xDDEF
    for k in ((1, 0x75), (1, 0x76)): f = F[k]; f.grow(match_end); f.put(0xDCEE, mcode)
    game2.expect(0xA15C, 'bd0c078da9a1'); game2.expect(0xA186, 'bd54078da9a1')
    mn = w16(m['matchname'])
    for at, end, src, tile in ((0xA15C, 0xA174, 0x070D, 0xB0), (0xA186, 0xA19E, 0x0755, 0xB4)):
        c = b'\xBD' + w16(src) + bytes([0xA0, tile, 0x20]) + mn + b'\x4C' + w16(end); game2.put(at, c + b'\xEA' * (end - at - len(c)))
    # --- skill cost in the match box: digits only at columns 21-22, so 11-letter skill names are not cut off
    game2.expect(0xA7D9, '8539863a843b20b6b0'); cost = bytes.fromhex('8539863a843b4ce4a7')
    game2.expect(0xA167, 'ea' * 13); game2.put(0xA167, cost); main2.patch(0xB8FF, 'a597a213a00920d9a7', bytes.fromhex('a597a214a0092067a1'))
    # --- skill page: selection ball goes on the cost row (x-32, y+8); it used to cover the 11th letter of the name
    game2.patch(0xA2F1, 'a0e0', b'\xA0\xC0'); game2.patch(0xA2F9, 'a070', b'\xA0\x50')
    game2.patch(0xA308, '201ca3', b'\x20\x22\xA3')
    game2.expect(0xA313, 'a565201ca38d040260c9fff0080a0a0a0a18694860a9fa60')
    game2.put(0xA313, bytes.fromhex('a5652022a3c9f0b00269088d0402600a0a0a0a3002694860'))   # no skill: y = F0, off screen
    # --- match/menu strings: relocated through their pointers into the freed string space of MAIN2
    slots = []
    for i in range(11): p = int.from_bytes(main2.get(0xB63C + 2*i, 2), 'little'); slots.append((p, p + (main2.get(p)[0] & 15)))
    for s in MSG_SITES: p = int.from_bytes(main2.get(s + 3, 2), 'little'); slots.append((p, p + (main2.get(p)[0] & 15)))
    for s in (0xA931, 0xAD6A): slots.append((s, s + (main2.get(s)[0] & 15)))
    slots = sorted(set(slots)); merged = []
    for lo, hi in slots:
        if merged and merged[-1][1] + 1 == lo: merged[-1][1] = hi
        else: merged.append([lo, hi])
    class Both:                                   # match-only strings: same bytes in both song files
        def put(_, a, b):
            for k in ((1, 0x75), (1, 0x76)): F[k].put(a, b)
    for k in ((1, 0x75), (1, 0x76)): F[k].grow(0xDDEF)
    mp = Pool(*[[main2, lo, hi] for lo, hi in merged], [F[0, 7], 0xDFC6, 0xDFF5]); sp = Pool([Both(), match_end + 1, 0xDDEF]); cache = {}
    def ms_(s, w=None):
        b = field(s, w)
        if b not in cache: cache[b] = None
        return b
    jobs = [('w', 0xB63C + 2*i, ms_(EN['skill_%d' % i])) for i in range(11)] + [('w', s + 3, ms_(EN['match_%02d' % i])) for i, s in enumerate(MSG_SITES)]
    jobs += [('w', 0xA929, ms_(EN['ui_end'])), ('w', 0xAD67, ms_(EN['ui_save']))]
    # load lists: GAME2 + NAMES before the lineup; card tiles (overwritten by the lineup names) + song + stage after it
    lst2 = bytes([0x95, 0x94, 0x40, 0xFF]); lst3 = bytes([0x92, 0x75, 0x30, 0xFF]); jobs += [('l', 0, lst2), ('l', 0, lst3)]
    # GAME2 strings live in GAME2 itself: put headings over the old ones when they fit, else in this pool
    jobs += [('g', 0x9C3C + 0, ms_(EN['ui_batting'])), ('g', 0, ms_(EN['ui_pitching']))]
    always = {j[2] for j in jobs if j[0] == 'l' or j[1] in (0xA929, 0xAD67)}
    for b in sorted(always, key=lambda b: (-len(b), b)): cache[b] = mp.add(b)
    for b in sorted({j[2] for j in jobs} - always, key=lambda b: (-len(b), b)):
        try: cache[b] = mp.add(b)
        except MemoryError: cache[b] = sp.add(b)
    info['match_free2'] = sp.free()
    for k, at, b in jobs:
        if k == 'w': main2.put(at, w16(cache[b]))
    info['match_free'] = mp.free()
    main2.patch(0xAA70, '7daa', w16(cache[lst2])); main2.patch(0xAA65, '8e7eaa', b'\x8E' + w16(cache[lst2] + 2)); l3 = cache[lst3]
    main2.patch(0xAA99, 'c2aa', w16(l3)); main2.patch(0xAA8B, '8ec3aa', b'\x8E' + w16(l3 + 1))
    for x in (0xAAE2, 0xAAF5, 0xAAFE): main2.patch(x, '8dc4aa', b'\x8D' + w16(l3 + 2))
    main2.expect(0xA922, 'a20d'); main2.put(0xA923, b'\x0C')
    def rep(f, old, new):
        n = bytes(f.d).count(old); assert n == 1, (old.hex(), n); i = bytes(f.d).index(old); f.d[i:i+len(old)] = new
    rep(game2, bytes.fromhex('20489f3d9e8624'), b'\x20\x48\x9f' + w16(cache[field(EN['ui_batting'])]) + b'\x85\x24')
    rep(game2, bytes.fromhex('20489f429e9424'), b'\x20\x48\x9f' + w16(cache[field(EN['ui_pitching'])]) + b'\x93\x24')
    game2.put(0xA439, field(EN['ui_top'], 5)); game2.put(0xA43F, field(EN['ui_bottom'], 5))
    side = field(EN['ui_side'], 14); main2.put(0xAD28, side); main2.patch(0xAD08, '8d29ad', b'\x8D' + w16(0xAD28 + side.index(0xFB)))
    main2.put(0xAD7E, field(EN['ui_yes'], 8)); main2.put(0xAD91, field(EN['ui_no'], 8))
    # --- title logo
    import logo; info['logo_tiles'] = logo.apply(F[0, 1], F[0, 2])
    # --- write the disk: side B gains NAMES and a copy of the GAMCHR tiles
    img = open(ORIG, 'rb').read(); out = bytearray()
    order = {0: [f for k, f in F.items() if k[0] == 0], 1: [f for k, f in F.items() if k[0] == 1]}
    g = File(dict(F[0, 0x92].meta, side=1), bytearray(F[0, 0x92].d)); order[1] += [g, namesf]
    for s in (0, 1):
        side = bytearray(img[s*SIDE:s*SIDE+56]) + bytes([2, len(order[s])])
        for n, f in enumerate(order[s]):
            h = f.meta; side += bytes([3, n, h['id']]) + h['name'].encode('latin1') + w16(h['load']) + w16(len(f.d)) + bytes([h['kind'], 4]) + f.d
        info['side%d_free' % s] = SIDE - len(side); assert len(side) <= SIDE - 1500; out += side.ljust(SIDE, b'\0')
    path = os.path.join(ROOT, 'work', 'output', f'Kattobi! Douji (English v{version}).fds'); open(path, 'wb').write(out)
    if not quiet: print(path); print({k: (hex(v) if isinstance(v, int) and v > 0x4000 else v) for k, v in info.items()})
    return path, info
if __name__ == '__main__':
    build(sys.argv[sys.argv.index('--version')+1] if '--version' in sys.argv else VERSION)
