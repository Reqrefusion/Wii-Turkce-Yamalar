"""Eighting FPK paketleri (Tatsunoko vs. Capcom): PRS benzeri, bayrak bitleri MSB'den okunan LZ."""
import struct


def ac(d: bytes, boy: int) -> bytes:
    o, i, bayrak, kalan = bytearray(), 0, 0, 0

    def bit():
        nonlocal bayrak, kalan, i
        if not kalan:
            bayrak, kalan, i = d[i], 8, i + 1
        kalan -= 1
        return bayrak >> kalan & 1

    while len(o) < boy:
        if bit():
            o.append(d[i])
            i += 1
            continue
        if bit():
            w = d[i] << 8 | d[i + 1]
            i += 2
            geri = 0x2000 - (w >> 3)
            n = w & 7
            if n:
                n += 2
            else:
                n = d[i] + 1
                i += 1
        else:
            n = bit() << 1
            n |= bit()
            n += 2
            geri = 0x100 - d[i]
            i += 1
        for _ in range(n):
            o.append(o[-geri])
    return bytes(o)


def sikistir(d: bytes) -> bytes:
    o = bytearray()
    yer, kalan = 0, 0

    def bit(b):
        nonlocal yer, kalan
        if not kalan:
            yer, kalan = len(o), 8
            o.append(0)
        kalan -= 1
        o[yer] |= b << kalan

    zincir: dict = {}
    i, n = 0, len(d)
    while i < n:
        en, geri, sinir = 0, 0, min(256, n - i)
        adaylar = zincir.get(d[i:i + 3])
        if adaylar:
            for p in adaylar[::-1][:48]:
                if i - p > 0x1FFF:
                    break
                if en and d[p + en] != d[i + en]:
                    continue
                u = 0
                while u < sinir and d[p + u] == d[i + u]:
                    u += 1
                if u > en:
                    en, geri = u, i - p
                    if u == sinir:
                        break
        if en < 3 and i + 1 < n:  # iki baytlık kısa eşleşme
            p = d.rfind(d[i:i + 2], max(0, i - 0x100), i + 1)
            if p >= 0 and p < i:
                en, geri = 2, i - p
        if en >= 2 and geri <= 0x100 and en <= 5:
            bit(0)
            bit(0)
            bit((en - 2) >> 1)
            bit((en - 2) & 1)
            o.append(0x100 - geri)
        elif en >= 3:
            bit(0)
            bit(1)
            w = (0x2000 - geri) << 3 | (en - 2 if en <= 9 else 0)
            o += struct.pack('>H', w)
            if en > 9:
                o.append(en - 1)
        else:
            en = 1
            bit(1)
            o.append(d[i])
        for k in range(i, i + en):
            liste = zincir.setdefault(d[k:k + 3], [])
            liste.append(k)
            if len(liste) > 96:
                del liste[:48]
        i += en
    bit(0)
    bit(1)
    o += b'\0\0'
    return bytes(o)


def dizin(d: bytes):
    """(ad, konum, sıkışık boy, açık boy, dizin kaydı konumu)."""
    _, n, _, _ = struct.unpack_from('>IIII', d)
    for k in range(n):
        off = 16 + 48 * k
        ad = d[off:off + 32].split(b'\0')[0].decode()
        _, a, c, u = struct.unpack_from('>IIII', d, off + 32)
        yield ad, a, c, u, off


def degistir(d: bytes, yeni: dict[str, bytes]) -> bytes:
    """Verilen üyelerin açık verisini değiştirip paketi yeniden kurar."""
    kayitlar = list(dizin(d))
    o = bytearray(d[:min(a for _, a, *_ in kayitlar)])
    for ad, a, c, u, off in kayitlar:
        veri = d[a:a + c]
        if ad in yeni:
            veri = sikistir(yeni[ad])
            assert ac(veri, len(yeni[ad])) == yeni[ad], ad
            u = len(yeni[ad])
        o += b'\0' * (-len(o) % 16)
        struct.pack_into('>III', o, off + 36, len(o), len(veri), u)
        o += veri
    o += b'\0' * (-len(o) % 16)
    struct.pack_into('>I', o, 12, len(o))
    return bytes(o)
