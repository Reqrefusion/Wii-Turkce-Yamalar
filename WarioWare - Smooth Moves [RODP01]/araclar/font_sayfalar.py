#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Font.tplp'nin program içi metinlerde kullanılan sayfalarına (0-4) Türkçe glifler ekler.

7. sayfa (.msg metinleri) font_varliklari.py ile yamalanır. Bu modül öteki sayfalarda aynı
bayt->karakter yerlerini (â->Ç, á->Ö, à->Ü, ä->ğ, ê->Ğ, é->ı, è->İ, ë->ş, î->Ş) kendi
glif hücrelerinden üretir. 1 ve 3. sayfalar 0 ve 2'nin kontur (kalın) eşidir.
"""
import struct

import numpy as np

# sayfa: hücre kenarı, hedef hücreler, verici hücreler
DUZEN = {
    0: dict(c=32, hedef=dict(Ç=348, Ö=346, Ü=347, ğ=349, Ğ=360, ı=358, İ=359, ş=361, Ş=367),
            Ç=331, Ö=345, Ü=376, g=224, G=198, i=226, I=200, s=236, S=210),
    2: dict(c=40, hedef=dict(Ç=303, Ö=301, Ü=302, ğ=304, Ğ=315, ı=313, İ=314, ş=316, Ş=322),
            Ç=286, Ö=300, Ü=331, g=232, G=206, i=234, I=208, s=244, S=218),
    4: dict(c=32, hedef=dict(Ç=470, Ö=471, Ü=472, ğ=473, Ğ=475, ı=476, İ=477, ş=478, Ş=479),
            Ç=452, Ö=465, Ü=469, g=224, G=198, i=226, I=200, s=236, S=210),
}
KONTUR = {1: 0, 3: 2}


def coz(ham, h, w):
    t = np.frombuffer(ham, np.uint8).reshape(h // 8, w // 8, 8, 4)
    return np.stack([t >> 4, t & 15], -1).reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w).copy()


def pakla(a):
    h, w = a.shape
    t = a.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(h // 8, w // 8, 8, 4, 2)
    return ((t[..., 0] << 4) | t[..., 1]).astype(np.uint8).tobytes()


def kutu(g):
    y, x = np.where(g > 4)
    return x.min(), y.min(), x.max() + 1, y.max() + 1


def sikistir(g, ust, alt):
    """Mürekkebi dikey olarak [ust, alt) aralığına sığdırır."""
    x0, y0, x1, y1 = kutu(g)
    kaynak = g[y0:y1]
    secim = np.round(np.linspace(0, y1 - y0 - 1, alt - ust)).astype(int)
    o = np.zeros_like(g)
    o[ust:alt] = kaynak[secim]
    return o


def breve(g, ust, k):
    x0, _, x1, _ = kutu(g)
    orta, yari = (x0 + x1) / 2, max(4, (x1 - x0) * 0.36)
    for y in range(k):
        for x in range(g.shape[1]):
            u = (x + 0.5 - orta) / yari
            if abs(u) <= 1:
                egri = (1 - u * u) * (k - 2)
                if abs(y - egri) < 1.3:
                    g[ust + y, x] = 15


def cedilla(g, y, k):
    """Gliften aşağı sarkan küçük çengel."""
    x0, _, x1, _ = kutu(g)
    m = int((x0 + x1) // 2)
    t = max(2, k // 2)
    g[y:y + t, m - 1:m - 1 + t] = 15
    g[y + t - 1:y + k, m:m + t] = 15
    g[y + k - 1:y + k + 1, m - t:m + 1] = 15


def glifler(hucre, d):
    c = d['c']
    k = max(4, c // 7)  # aksan yüksekliği
    o = {h: hucre(d[h]) for h in 'ÇÖÜ'}
    _, Gu, _, Ga = kutu(hucre(d['G']))
    for ad, verici in (('ğ', 'g'), ('Ğ', 'G')):
        g = hucre(d[verici])
        x0, y0, x1, y1 = kutu(g)
        if y0 < k + 2:
            g = sikistir(g, k + 2, y1)
            y0 = k + 2
        breve(g, y0 - k - 1, k)
        o[ad] = g
    i = hucre(d['i'])
    x0, y0, x1, y1 = kutu(i)
    satirlar = [y for y in range(y0, y1) if i[y].max() <= 4]
    # noktayı gövdeden ayıran boş satır; yoksa üst dörtte bir silinir
    bos = satirlar[0] if satirlar and satirlar[0] < (y0 + y1) // 2 else y0 + (y1 - y0) // 4
    i[:bos + 1] = 0
    o['ı'] = i
    I = hucre(d['I'])
    x0, y0, x1, y1 = kutu(I)
    n = max(3, k - 1)
    I = sikistir(I, max(y0, n + 2) if y0 < n + 1 else y0 + n, y1)
    yu = kutu(I)[1]
    m = int((x0 + x1) // 2)
    I[yu - n - 1:yu - 1, m - n // 2:m - n // 2 + n] = 15
    o['İ'] = I
    for ad, verici in (('ş', 's'), ('Ş', 'S')):
        g = hucre(d[verici])
        x0, y0, x1, y1 = kutu(g)
        alt = min(y1, c - k - 3)
        g = sikistir(g, y0, alt)
        cedilla(g, alt, k)
        o[ad] = g
    return o


def genislet(g, r):
    t = np.pad(g, r)
    o = t.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                o = np.maximum(o, np.roll(np.roll(t, dy, 0), dx, 1))
    return o[r:-r, r:-r]


def yamala(veri: bytes) -> bytes:
    d = bytearray(veri)
    magic, n, tablo = struct.unpack_from('>III', d)
    assert magic == 0x20af30 and n == 8
    sayfa = {}
    for j in list(DUZEN) + list(KONTUR):
        bas = struct.unpack_from('>I', d, tablo + 8 * j)[0]
        h, w, fmt, ofs = struct.unpack_from('>HHII', d, bas)
        assert fmt == 0
        sayfa[j] = (ofs, coz(bytes(d[ofs:ofs + w * h // 2]), h, w))

    def yer(j, c, no):
        w = sayfa[j][1].shape[1]
        r, k = divmod(no, w // c)
        return slice(r * c, (r + 1) * c), slice(k * c, (k + 1) * c)

    uretilen = {}
    for j, dz in DUZEN.items():
        a = sayfa[j][1]
        uretilen[j] = glifler(lambda no: a[yer(j, dz['c'], no)].copy(), dz)
    for j, dz in DUZEN.items():
        for ad, g in uretilen[j].items():
            sayfa[j][1][yer(j, dz['c'], dz['hedef'][ad])] = g
    for j, ana in KONTUR.items():
        dz = DUZEN[ana]
        c = dz['c']
        # kontur yarıçapı: var olan A-Z çiftlerine en iyi uyan
        ornek = [dz['I'], dz['S'], dz['G'], dz['g'], dz['s']]
        r = min(range(1, 7), key=lambda r: sum(
            np.abs(genislet(sayfa[ana][1][yer(ana, c, no)], r).astype(int) - sayfa[j][1][yer(j, c, no)]).sum()
            for no in ornek))
        for ad, g in uretilen[ana].items():
            sayfa[j][1][yer(j, c, dz['hedef'][ad])] = genislet(g, r)
    for ofs, a in sayfa.values():
        d[ofs:ofs + a.size // 2] = pakla(a)
    return bytes(d)
