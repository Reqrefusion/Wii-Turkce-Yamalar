#!/usr/bin/env python3
"""Nintendo LZ77 (LZ10, 0x10) ve LZ11 (0x11) sıkıştırma / açma.

Wii oyunlarındaki `.msbt.lz`, `.arc.lz` gibi dosyalar iki biçimden biriyle
sıkıştırılır:

LZ10 (0x10):
    0x00  1 bayt   0x10
    0x01  3 bayt   açılmış boyut (big-endian)

LZ11 (0x11):
    0x00  1 bayt   0x11
    0x01  3 bayt   açılmış boyut (little-endian)

LZ11 başlığı Wii Play gibi oyunlarda görülür. Geri başvuru uzunluğu 3'e kadar
kısa olabildiği için LZ11 daha iyi sıkıştırır; yeni yamalarda LZ11 kullanılır.
"""

from __future__ import annotations

LZ10 = 0x10
LZ11 = 0x11


# --- LZ10 / LZ11 açma --------------------------------------------------------

def _lz10_ac(veri: bytes) -> bytes:
    boyut = int.from_bytes(veri[1:4], "big")
    cikti = bytearray()
    i = 4
    while len(cikti) < boyut:
        if i >= len(veri):
            raise ValueError("LZ10 akışı beklenenden önce bitti")
        bayrak = veri[i]
        i += 1
        for bit in range(7, -1, -1):
            if len(cikti) >= boyut:
                break
            if bayrak & (1 << bit):
                b1, b2 = veri[i], veri[i + 1]
                i += 2
                uzunluk = (b1 >> 4) + 3
                mesafe = (((b1 & 0x0F) << 8) | b2) + 1
                if mesafe > len(cikti):
                    raise ValueError(f"LZ10 mesafesi geçersiz: {mesafe} > {len(cikti)}")
                for _ in range(uzunluk):
                    cikti.append(cikti[-mesafe])
            else:
                cikti.append(veri[i])
                i += 1
    return bytes(cikti)


def _lz11_ac(veri: bytes) -> bytes:
    boyut = veri[1] | (veri[2] << 8) | (veri[3] << 16)
    cikti = bytearray()
    i = 4
    while len(cikti) < boyut:
        if i >= len(veri):
            raise ValueError("LZ11 akışı beklenenden önce bitti")
        bayrak = veri[i]
        i += 1
        for bit in range(8):
            if len(cikti) >= boyut:
                break
            if bayrak & (0x80 >> bit):
                b1 = veri[i]
                i += 1
                tur = b1 >> 4
                if tur == 0:
                    b2, b3 = veri[i], veri[i + 1]
                    i += 2
                    uzunluk = (((b1 & 0x0F) << 4) | (b2 >> 4)) + 0x11
                    mesafe = (((b2 & 0x0F) << 8) | b3) + 1
                elif tur == 1:
                    b2, b3, b4 = veri[i], veri[i + 1], veri[i + 2]
                    i += 3
                    uzunluk = (((b1 & 0x0F) << 12) | (b2 << 4) | (b3 >> 4)) + 0x111
                    mesafe = (((b3 & 0x0F) << 8) | b4) + 1
                else:
                    b2 = veri[i]
                    i += 1
                    uzunluk = tur + 1
                    mesafe = (((b1 & 0x0F) << 8) | b2) + 1
                if mesafe > len(cikti):
                    raise ValueError(f"LZ11 mesafesi geçersiz: {mesafe} > {len(cikti)}")
                for _ in range(uzunluk):
                    cikti.append(cikti[-mesafe])
            else:
                cikti.append(veri[i])
                i += 1
    if len(cikti) != boyut:
        raise ValueError(f"LZ11 boyutu tutmadı: {len(cikti)} != {boyut}")
    return bytes(cikti)


def ac(veri: bytes) -> bytes:
    """Başlıktaki türe göre LZ10 veya LZ11 açar."""
    if len(veri) < 4:
        raise ValueError("Sıkıştırılmış veri çok kısa")
    if veri[0] == LZ10:
        sonuc = _lz10_ac(veri)
        boyut = int.from_bytes(veri[1:4], "big")
        if len(sonuc) != boyut:
            raise ValueError("LZ10 boyutu tutmadı")
        return sonuc
    if veri[0] == LZ11:
        return _lz11_ac(veri)
    raise ValueError(f"Tanınmayan LZ başlığı: {veri[:4].hex()}")


def lz_mi(veri: bytes) -> bool:
    return len(veri) >= 4 and veri[0] in (LZ10, LZ11)


# --- LZ11 sıkıştırma ---------------------------------------------------------

_MAX_MESAFE = 4096
_MAX_UZUNLUK = 4368  # 0x1110 (4 baytlık biçimin sınırı)
# Hız için: konum başına en fazla bu kadar son aday denenir ve eşleşme bu uzunlukta kesilir.
# 272 = 3 baytlık LZ11 biçiminin üst sınırı (0x11 + 0xFF); büyük fontlarda yeterli ve hızlı.
_EN_UZUN = 272
_EN_FAZLA_ADAY = 8


def _uzunluk(veri: bytes, a: int, b: int, sinir: int) -> int:
    """a ve b'den başlayan ortak bayt sayısı (en çok sinir); 8'li bloklarla hızlı."""
    n = 0
    while n + 8 <= sinir and veri[a + n : a + n + 8] == veri[b + n : b + n + 8]:
        n += 8
    while n < sinir and veri[a + n] == veri[b + n]:
        n += 1
    return n


def _eslesmeler(veri: bytes, tablo: dict, konum: int, en_uzun: int = _EN_UZUN) -> tuple[int, int]:
    """`konum` için en iyi (uzunluk, mesafe); yoksa (0, 0)."""
    n = len(veri)
    if konum + 3 > n:
        return 0, 0
    adaylar = tablo.get(veri[konum : konum + 3])
    if not adaylar:
        return 0, 0
    sinir = min(en_uzun, n - konum)
    en_uzun_b = 0
    en_mesafe = 0
    for p in reversed(adaylar[-_EN_FAZLA_ADAY:]):
        mesafe = konum - p
        if mesafe > _MAX_MESAFE:
            break
        uzunluk = _uzunluk(veri, p, konum, sinir)
        if uzunluk > en_uzun_b:
            en_uzun_b = uzunluk
            en_mesafe = mesafe
            if uzunluk == sinir:
                break
    return en_uzun_b, en_mesafe


def _tabloya_ekle(tablo: dict, veri: bytes, konum: int) -> None:
    if konum + 3 > len(veri):
        return
    anahtar = veri[konum : konum + 3]
    liste = tablo.setdefault(anahtar, [])
    liste.append(konum)
    eski = konum - _MAX_MESAFE
    if liste[0] < eski:
        del liste[: len(liste) - _EN_FAZLA_ADAY * 4]


def sikistir_lz11(veri: bytes) -> bytes:
    """LZ11 (0x11) biçiminde sıkıştırır."""
    n = len(veri)
    cikti = bytearray([LZ11, n & 0xFF, (n >> 8) & 0xFF, (n >> 16) & 0xFF])
    ekle = cikti.extend
    tablo: dict = {}
    konum = 0
    while konum < n:
        bayrak_idx = len(cikti)
        cikti.append(0)
        bayrak = 0
        for bit in range(8):
            if konum >= n:
                break
            uzunluk, mesafe = _eslesmeler(veri, tablo, konum)
            if uzunluk >= 3:
                bayrak |= 0x80 >> bit
                d = mesafe - 1
                if uzunluk <= 16:
                    # 2 bayt: nibble = uzunluk - 1 (2..15)
                    ekle((((uzunluk - 1) << 4) | ((d >> 8) & 0x0F), d & 0xFF))
                elif uzunluk <= 0x110:
                    # 3 bayt: uzunluk - 0x11 (0..0xFF)
                    v = uzunluk - 0x11
                    ekle(((v >> 4) & 0x0F, ((v & 0x0F) << 4) | ((d >> 8) & 0x0F), d & 0xFF))
                else:
                    # 4 bayt: uzunluk - 0x111 (0..0xFFF)
                    v = uzunluk - 0x111
                    ekle((0x10 | ((v >> 12) & 0x0F), (v >> 4) & 0xFF, ((v & 0x0F) << 4) | ((d >> 8) & 0x0F), d & 0xFF))
                for k in range(uzunluk):
                    _tabloya_ekle(tablo, veri, konum + k)
                konum += uzunluk
            else:
                cikti.append(veri[konum])
                _tabloya_ekle(tablo, veri, konum)
                konum += 1
        cikti[bayrak_idx] = bayrak
    return bytes(cikti)


def sikistir_lz10(veri: bytes) -> bytes:
    """LZ10 (0x10) biçiminde sıkıştırır (en fazla 18 bayt eşleşme)."""
    n = len(veri)
    cikti = bytearray([LZ10, (n >> 16) & 0xFF, (n >> 8) & 0xFF, n & 0xFF])
    tablo: dict = {}
    konum = 0
    while konum < n:
        bayrak_idx = len(cikti)
        cikti.append(0)
        bayrak = 0
        for bit in range(8):
            if konum >= n:
                break
            en_uzun = 0
            en_mesafe = 0
            if konum + 3 <= n:
                for p in reversed(tablo.get(veri[konum : konum + 3], [])):
                    mesafe = konum - p
                    if mesafe > _MAX_MESAFE:
                        break
                    uzunluk = 3
                    while (
                        uzunluk < 18
                        and konum + uzunluk < n
                        and veri[p + uzunluk] == veri[konum + uzunluk]
                    ):
                        uzunluk += 1
                    if uzunluk > en_uzun:
                        en_uzun = uzunluk
                        en_mesafe = mesafe
                        if uzunluk == 18:
                            break
            if en_uzun >= 3:
                bayrak |= 0x80 >> bit
                d = en_mesafe - 1
                cikti.append(((en_uzun - 3) << 4) | ((d >> 8) & 0x0F))
                cikti.append(d & 0xFF)
                for k in range(en_uzun):
                    _tabloya_ekle(tablo, veri, konum + k)
                konum += en_uzun
            else:
                cikti.append(veri[konum])
                _tabloya_ekle(tablo, veri, konum)
                konum += 1
        cikti[bayrak_idx] = bayrak
    return bytes(cikti)
