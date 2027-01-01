"""Jade/UEF kaynak parçaları ve CMPR doku için ortak yardımcılar."""
import struct

from PIL import Image

SIHIR = b"\xef\xbe\xaf\xde"


def _parcalar(d):
    """anahtar -> [(veri başı, boy)]"""
    sonuc = {}
    p = d.find(SIHIR)
    while p >= 0:
        anahtar, boy = struct.unpack_from("<II", d, p + 4)
        if p + 12 + boy <= len(d):
            sonuc.setdefault(anahtar, []).append((p + 12, boy))
        p = d.find(SIHIR, p + 4)
    return sonuc


# ---------------------------------------------------------------- CMPR doku
def _bloklar(w, h):
    i = 0
    for by in range(0, h, 8):
        for bx in range(0, w, 8):
            for sy in (0, 4):
                for sx in (0, 4):
                    yield i, bx + sx, by + sy
                    i += 8


def _coz(t, w, h):
    im = Image.new("L", (w, h))
    px = im.load()
    for i, x, y in _bloklar(w, h):
        c0, c1, idx = struct.unpack_from(">HHI", t, i)
        a, b = ((c >> 5 & 63) * 255 // 63 for c in (c0, c1))
        pal = [a, b, (2 * a + b) // 3, (a + 2 * b) // 3] if c0 > c1 else [a, b, (a + b) // 2, 0]
        for k in range(16):
            px[x + k % 4, y + k // 4] = pal[idx >> (30 - 2 * k) & 3]
    return im


def _blok_kodla(px, x, y):
    idx = 0
    for k in range(16):
        v = px[x + k % 4, y + k // 4]
        # c0=beyaz > c1=siyah: 0=255, 1=0, 2=170, 3=85
        s = min(((abs(v - d), s) for s, d in enumerate((255, 0, 170, 85))))[1]
        idx = idx << 2 | s
    return struct.pack(">HHI", 0xFFFF, 0x0000, idx)


def _degistir(d, parcalar, yeniler):
    """{anahtar: yeni veri}: parçanın bütün kopyalarını boyuyla birlikte değiştirir."""
    isler = []
    for anahtar, veri in yeniler.items():
        eski = {d[b:b + n] for b, n in parcalar[anahtar]}
        assert len(eski) == 1, "parça kopyaları farklı"
        isler += [(b, n, veri) for b, n in parcalar[anahtar]]
    d = bytearray(d)
    for b, n, veri in sorted(isler, reverse=True):
        d[b - 4:b + n] = struct.pack("<I", len(veri)) + veri
    return bytes(d)
