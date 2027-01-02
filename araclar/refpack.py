#!/usr/bin/env python3
"""EA RefPack (QFS, 10 FB) açma ve sıkıştırma."""


DERINLIK = 1024  # eşleşme arama derinliği


def ac(b: bytes) -> bytes:
    assert b[:2] == b'\x10\xfb', 'RefPack başlığı yok'
    n = int.from_bytes(b[2:5], 'big')
    i, o = 5, bytearray()
    while True:
        a = b[i]
        if a < 0x80:
            c = b[i + 1]
            duz, uz, geri = a & 3, ((a >> 2) & 7) + 3, ((a & 0x60) << 3) + c + 1
            i += 2
        elif a < 0xC0:
            c, d = b[i + 1], b[i + 2]
            duz, uz, geri = c >> 6, (a & 0x3F) + 4, ((c & 0x3F) << 8) + d + 1
            i += 3
        elif a < 0xE0:
            c, d, e = b[i + 1], b[i + 2], b[i + 3]
            duz, uz, geri = a & 3, ((a & 0x0C) << 6) + e + 5, ((a & 0x10) << 12) + (c << 8) + d + 1
            i += 4
        elif a < 0xFC:
            duz = ((a & 0x1F) + 1) * 4
            o += b[i + 1:i + 1 + duz]
            i += 1 + duz
            continue
        else:
            duz = a & 3
            o += b[i + 1:i + 1 + duz]
            break
        o += b[i:i + duz]
        i += duz
        for _ in range(uz):
            o.append(o[-geri])
    assert len(o) == n, (len(o), n)
    return bytes(o)


def sikistir(d: bytes) -> bytes:
    """Açgözlü LZ; hash zinciriyle en uzun eşleşme."""
    n = len(d)
    out = bytearray(b'\x10\xfb' + n.to_bytes(3, 'big'))
    zincir, i, duz_bas = {}, 0, 0

    def ekle(k):
        if k + 3 <= n:
            zincir.setdefault(d[k:k + 3], []).append(k)

    def duz_yaz(son):
        """4'ün katı kadarını düz blok olarak yazar, kalan 0-3 baytı döndürür."""
        nonlocal duz_bas
        while son - duz_bas >= 4:
            k = min(112, (son - duz_bas) & ~3)
            out.append(0xE0 + k // 4 - 1)
            out.extend(d[duz_bas:duz_bas + k])
            duz_bas += k
        kalan = d[duz_bas:son]
        duz_bas = son
        return kalan

    def bul(i):
        """En kazançlı eşleşme (kazanç, uzunluk, geri); kazanç = uzunluk - komut boyu."""
        en = (0, 0, 0)
        for j in reversed(zincir.get(d[i:i + 3], [])[-DERINLIK:]):
            geri = i - j
            if geri > 131072:
                break
            uz = 3
            while uz < 1028 and i + uz < n and d[j + uz] == d[i + uz]:
                uz += 1
            komut = 2 if uz <= 10 and geri <= 1024 else 3 if 4 <= uz <= 67 and geri <= 16384 else 4 if uz >= 5 else 9999
            if uz - komut > en[0]:
                en = (uz - komut, uz, geri)
                if uz == 1028:
                    break
        return en

    sonraki = None
    while i < n:
        kazanc, iyi_uz, iyi_geri = sonraki or bul(i)
        sonraki = None
        ekle(i)
        if kazanc > 0 and iyi_uz < 128 and i + 1 < n:  # tembel eşleştirme
            aday = bul(i + 1)
            if aday[0] > kazanc:
                sonraki, kazanc = aday, 0
        if kazanc <= 0:
            i += 1
            continue
        lit = duz_yaz(i)
        p, g = len(lit), iyi_geri - 1
        if iyi_uz <= 10 and iyi_geri <= 1024:
            out += bytes([((g >> 3) & 0x60) | ((iyi_uz - 3) << 2) | p, g & 0xFF])
        elif 4 <= iyi_uz <= 67 and iyi_geri <= 16384:
            out += bytes([0x80 | (iyi_uz - 4), (p << 6) | (g >> 8), g & 0xFF])
        else:
            iyi_uz = max(5, iyi_uz)
            u = iyi_uz - 5
            out += bytes([0xC0 | ((g >> 16) << 4) | ((u >> 8) << 2) | p, (g >> 8) & 0xFF, g & 0xFF, u & 0xFF])
        out += lit
        for k in range(i + 1, i + iyi_uz):
            ekle(k)
        i += iyi_uz
        duz_bas = i
    lit = duz_yaz(n)
    out.append(0xFC + len(lit))
    out += lit
    return bytes(out)
