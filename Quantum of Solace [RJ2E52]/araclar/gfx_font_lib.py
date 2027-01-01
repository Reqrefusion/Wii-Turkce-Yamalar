import struct, zlib, os

# ---------- bit helpers ----------
class BitReader:
    def __init__(self, data, bitpos=0):
        self.d = data; self.bp = bitpos
    def rb(self, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | ((self.d[self.bp >> 3] >> (7 - (self.bp & 7))) & 1)
            self.bp += 1
        return v
    def rbs(self, n):
        v = self.rb(n)
        if n and (v & (1 << (n - 1))):
            v -= 1 << n
        return v
    def align(self):
        self.bp = (self.bp + 7) & ~7
    def bytepos(self):
        return (self.bp + 7) // 8

class BitWriter:
    def __init__(self):
        self.buf = bytearray(); self.cur = 0; self.n = 0
    def wb(self, v, n):
        for i in range(n - 1, -1, -1):
            self.cur = (self.cur << 1) | ((v >> i) & 1); self.n += 1
            if self.n == 8:
                self.buf.append(self.cur); self.cur = 0; self.n = 0
    def wbs(self, v, n):
        if v < 0: v += 1 << n
        self.wb(v, n)
    def align(self):
        if self.n:
            self.cur <<= (8 - self.n); self.buf.append(self.cur); self.cur = 0; self.n = 0
    def bytes(self):
        self.align(); return bytes(self.buf)

def encode_rect(vals):
    # vals signed ints (xmin,xmax,ymin,ymax)
    nb = 0
    for v in vals:
        for s in (v, -v - 1):
            pass
    # minimal bits to represent signed values two's complement
    def bits(v):
        for n in range(1, 33):
            if -(1 << (n - 1)) <= v <= (1 << (n - 1)) - 1:
                return n
        return 32
    nb = max(bits(v) for v in vals)
    nb = max(nb, 1)
    w = BitWriter(); w.wb(nb, 5)
    for v in vals: w.wbs(v, nb)
    return w.bytes()

def decode_rect(d, pos):
    br = BitReader(d, pos * 8)
    nb = br.rb(5)
    vals = [br.rbs(nb) for _ in range(4)]
    return vals, br.bytepos()

# ---------- GFX container ----------
def gfx_read(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'CFX\x08'
    raw = zlib.decompress(d[8:])
    return d[:8], raw

def gfx_write(path, hdr, raw):
    out = bytes(hdr[:4]) + struct.pack('<I', len(raw)) + zlib.compress(raw, 9)
    open(path, 'wb').write(out)

def parse_tags(raw):
    # returns prefix_end, list of (pos, code, hdrlen, body, total_len)
    br = BitReader(raw, 0)
    nb = br.rb(5)
    for _ in range(4): br.rb(nb)
    pos = br.bytepos() + 4
    tags = []
    while pos + 2 <= len(raw):
        v = struct.unpack_from('<H', raw, pos)[0]
        code = v >> 6; ln = v & 0x3f; hl = 2
        if ln == 0x3f:
            ln = struct.unpack_from('<I', raw, pos + 2)[0]; hl = 6
        body = raw[pos + hl: pos + hl + ln]
        tags.append((pos, code, hl, body, hl + ln))
        pos += hl + ln
        if code == 0: break
    return tags, pos

def build_tag(code, body, longhdr=False):
    ln = len(body)
    if ln < 0x3f and not longhdr:
        h = struct.pack('<H', (code << 6) | ln)
    else:
        h = struct.pack('<HI', (code << 6) | 0x3f, ln)
    return h + body

# ---------- DefineFont3 ----------
class Font:
    pass

def parse_font_body(body):
    f = Font()
    f.body = body
    f.fid = struct.unpack_from('<H', body, 0)[0]
    f.flags = body[2]; f.lang = body[3]
    nl = body[4]
    f.name_raw = body[4:5 + nl]
    p = 5 + nl
    f.ng = struct.unpack_from('<H', body, p)[0]; p += 2
    f.start = p
    wideOff = (f.flags >> 3) & 1; wideCodes = (f.flags >> 2) & 1; hasLayout = (f.flags >> 7) & 1
    f.wideOff = wideOff; f.wideCodes = wideCodes; f.hasLayout = hasLayout
    offs = []
    for i in range(f.ng):
        if wideOff:
            offs.append(struct.unpack_from('<I', body, p)[0]); p += 4
        else:
            offs.append(struct.unpack_from('<H', body, p)[0]); p += 2
    f.cto = struct.unpack_from('<I' if wideOff else '<H', body, p)[0]; p += 4 if wideOff else 2
    base = f.start
    f.shapes = []
    for i in range(f.ng):
        a = base + offs[i]; b = base + (offs[i + 1] if i + 1 < f.ng else f.cto)
        f.shapes.append(body[a:b])
    p = base + f.cto
    f.codes = []
    for i in range(f.ng):
        if wideCodes:
            f.codes.append(struct.unpack_from('<H', body, p)[0]); p += 2
        else:
            f.codes.append(body[p]); p += 1
    f.tail = b''
    if hasLayout:
        f.asc, f.desc, f.lead = struct.unpack_from('<HHh', body, p); p += 6
        f.adv = list(struct.unpack_from('<%dh' % f.ng, body, p)); p += 2 * f.ng
        f.bounds = []
        for i in range(f.ng):
            vals, p = decode_rect(body, p)
            f.bounds.append(vals)
        f.kc = struct.unpack_from('<H', body, p)[0]; p += 2
        f.kerning = body[p:p + f.kc * 6]
        p += f.kc * 6
        assert p == len(body), (p, len(body))
    return f

def build_font_body(f):
    out = bytearray()
    out += struct.pack('<HBB', f.fid, f.flags, f.lang)
    out += f.name_raw
    out += struct.pack('<H', len(f.codes))
    offs = []
    cur = len(f.codes) * (4 if f.wideOff else 2) + (4 if f.wideOff else 2)
    for s in f.shapes:
        offs.append(cur); cur += len(s)
    fmt = '<I' if f.wideOff else '<H'
    for o in offs:
        out += struct.pack(fmt, o)
    out += struct.pack(fmt, cur)
    for s in f.shapes:
        out += s
    for c in f.codes:
        if f.wideCodes: out += struct.pack('<H', c)
        else: out += bytes([c])
    if f.hasLayout:
        out += struct.pack('<HHh', f.asc, f.desc, f.lead)
        out += struct.pack('<%dh' % len(f.adv), *f.adv)
        for b in f.bounds:
            out += encode_rect(b)
        out += struct.pack('<H', f.kc) + f.kerning
    return bytes(out)

# ---------- FontTextureInfo ----------
class FTI:
    pass

def parse_fti(body):
    r = bytes(body); o = 0
    t = FTI()
    t.tid, t.idt, t.fmt = struct.unpack_from('<HHH', r, 0); o = 6
    nl = r[o]; o += 1; t.name = r[o:o + nl]; o += nl
    t.w, t.h, t.pad, t.ngs = struct.unpack_from('<HHBH', r, o); o += 7
    ntg = struct.unpack_from('<H', r, o)[0]; o += 2
    t.tgs = [list(struct.unpack_from('<6f', r, o + 24 * i)) for i in range(ntg)]; o += 24 * ntg
    nf = struct.unpack_from('<H', r, o)[0]; o += 2
    t.maps = []
    for _ in range(nf):
        fid, cnt = struct.unpack_from('<HH', r, o); o += 4
        gl = [list(struct.unpack_from('<HH', r, o + 4 * i)) for i in range(cnt)]; o += 4 * cnt
        t.maps.append([fid, gl])
    assert o == len(r)
    return t

def build_fti(t):
    out = bytearray(struct.pack('<HHH', t.tid, t.idt, t.fmt))
    out += bytes([len(t.name)]) + t.name
    out += struct.pack('<HHBH', t.w, t.h, t.pad, t.ngs)
    out += struct.pack('<H', len(t.tgs))
    for tg in t.tgs: out += struct.pack('<6f', *tg)
    out += struct.pack('<H', len(t.maps))
    for fid, gl in t.maps:
        out += struct.pack('<HH', fid, len(gl))
        for gi, ts in gl: out += struct.pack('<HH', gi, ts)
    return bytes(out)

# ---------- DDS ----------
def dds_read(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'DDS '
    h, w = struct.unpack_from('<II', d, 12)[0], struct.unpack_from('<II', d, 12)[1]
    # actually offset 12 = height, 16 = width
    h, w = struct.unpack_from('<II', d, 12)
    pix = bytearray(d[128:128 + h * w * 4])
    return d[:128], w, h, pix, d[128 + h * w * 4:]

def dds_write(path, hdr, w, h, pix, tail=b''):
    open(path, 'wb').write(hdr + bytes(pix) + tail)
