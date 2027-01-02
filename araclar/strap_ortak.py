#!/usr/bin/env python3
"""Başka oyunda çevrilmiş ortak Nintendo bilek kayışı dokularını yeniden kullanır.

Hedef dosya oyun imajından okunur (`"bicim": 4` olan kayıtlarda Türkçe doku
hedefin RGB565 biçimine dönüştürülür); Yaz0/LZ10/LZ11 ve U8 kapları açılır; özgün
SHA-256'sı `strap_ortak.json` içindeki bir dokuyla aynı olan her TPL görseli aynı
uzunluktaki Türkçe veriyle (bağışçıdan ya da `"ciz"` kutularına yazılarak) değiştirilir ve dosya aynı sıkıştırma türüyle yazılır.

    python -X utf8 araclar/strap_ortak.py            # uygula (E:\\wbfs gerekir)
    python -X utf8 araclar/strap_ortak.py --dogrula  # salt okunur, imaj gerekmez
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ARAC = Path(__file__).resolve().parent
REPO = ARAC.parent
MANIFEST = ARAC / "strap_ortak.json"
WBFS = Path(os.environ.get("WII_WBFS", "E:/wbfs"))
TPL_BIT = {0: 4, 1: 8, 2: 8, 3: 16, 4: 16, 5: 16, 6: 32, 8: 4, 9: 8, 10: 16, 14: 4}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def yaz0_ac(b: bytes) -> bytes:
    n = int.from_bytes(b[4:8], "big")
    o, i = bytearray(), 16
    while len(o) < n:
        kod = b[i]
        i += 1
        for bit in range(7, -1, -1):
            if len(o) >= n:
                break
            if kod >> bit & 1:
                o.append(b[i])
                i += 1
                continue
            d = ((b[i] & 15) << 8 | b[i + 1]) + 1
            uz = b[i] >> 4
            i += 2
            if uz == 0:
                uz = b[i] + 0x12
                i += 1
            else:
                uz += 2
            for _ in range(uz):
                o.append(o[-d])
    return bytes(o)


def lz_ac(b: bytes) -> bytes:
    tur, n, i = b[0], int.from_bytes(b[1:4], "little"), 4
    if n == 0:
        n, i = int.from_bytes(b[4:8], "little"), 8
    o = bytearray()
    while len(o) < n:
        bayrak = b[i]
        i += 1
        for bit in range(7, -1, -1):
            if len(o) >= n:
                break
            if not bayrak >> bit & 1:
                o.append(b[i])
                i += 1
                continue
            if tur == 0x10:
                uz, d = (b[i] >> 4) + 3, ((b[i] & 15) << 8 | b[i + 1]) + 1
                i += 2
            elif b[i] >> 4 == 0:
                uz = ((b[i] & 15) << 4 | b[i + 1] >> 4) + 0x11
                d = ((b[i + 1] & 15) << 8 | b[i + 2]) + 1
                i += 3
            elif b[i] >> 4 == 1:
                uz = ((b[i] & 15) << 12 | b[i + 1] << 4 | b[i + 2] >> 4) + 0x111
                d = ((b[i + 2] & 15) << 8 | b[i + 3]) + 1
                i += 4
            else:
                uz, d = (b[i] >> 4) + 1, ((b[i] & 15) << 8 | b[i + 1]) + 1
                i += 2
            for _ in range(uz):
                o.append(o[-d])
    return bytes(o[:n])


def _eslesmeler(b: bytes, en_cok: int):
    """Açgözlü LZ77: (uzunluk, mesafe) ya da (0, bayt) üretir; pencere 4096."""
    son: dict[bytes, list[int]] = {}
    i, n = 0, len(b)
    while i < n:
        uz, mesafe = 0, 0
        anahtar = b[i:i + 3]
        if len(anahtar) == 3:
            for j in reversed(son.get(anahtar, ())):
                d = i - j
                if d > 4096:
                    break
                if d < 2:
                    continue
                k, sinir = 3, min(en_cok, n - i)
                while k < sinir and b[j + k] == b[i + k]:
                    k += 1
                if k > uz:
                    uz, mesafe = k, d
                    if k == sinir:
                        break
        adim = uz if uz >= 3 else 1
        yield (uz, mesafe) if uz >= 3 else (0, b[i])
        for p in range(i, i + adim):
            liste = son.setdefault(b[p:p + 3], [])
            liste.append(p)
            if len(liste) > 32:
                del liste[0]
        i += adim


def _bloklar(b: bytes, en_cok: int, referans, bit_degeri: int) -> bytearray:
    o, grup, bayrak, adet = bytearray(), bytearray(), 0, 0
    for uz, x in _eslesmeler(b, en_cok):
        if bool(uz) == bool(bit_degeri):
            bayrak |= 0x80 >> adet
        grup += referans(uz, x) if uz else bytes((x,))
        adet += 1
        if adet == 8:
            o.append(bayrak)
            o += grup
            grup, bayrak, adet = bytearray(), 0, 0
    if adet:
        o.append(bayrak)
        o += grup
    return o


def yaz0_sikistir(b: bytes, baslik: bytes) -> bytes:
    def ref(uz, mesafe):
        d = mesafe - 1
        if uz >= 0x12:
            return bytes((d >> 8, d & 255, uz - 0x12))
        return bytes(((uz - 2) << 4 | d >> 8, d & 255))
    govde = _bloklar(b, 0x111, ref, 0)
    return b"Yaz0" + struct.pack(">I", len(b)) + baslik[8:16] + govde


def lz_sikistir(b: bytes, tur: int) -> bytes:
    def ref10(uz, mesafe):
        d = mesafe - 1
        return bytes(((uz - 3) << 4 | d >> 8, d & 255))

    def ref11(uz, mesafe):
        d = mesafe - 1
        if uz <= 0x10:
            return bytes(((uz - 1) << 4 | d >> 8, d & 255))
        if uz <= 0x110:
            v = uz - 0x11
            return bytes((v >> 4, (v & 15) << 4 | d >> 8, d & 255))
        v = uz - 0x111
        return bytes((0x10 | v >> 12, v >> 4 & 255, (v & 15) << 4 | d >> 8, d & 255))

    govde = _bloklar(b, 18 if tur == 0x10 else 0x1000, ref10 if tur == 0x10 else ref11, 1)
    boy = (bytes((tur,)) + len(b).to_bytes(3, "little") if len(b) < 1 << 24
           else bytes((tur, 0, 0, 0)) + len(b).to_bytes(4, "little"))
    veri = boy + govde
    return bytes(veri) + bytes(-len(veri) % 4)


def _cmpres_ac(b: bytes):
    """U8'i üyeleri sırayla dizilmiş, `.cmpres` (LZ) üyeleri açılmış bir biçime çevirir.

    Bu biçim sıkıştırma düzenine bağlı değildir; paketleme değişmeyen üyelerin özgün baytlarını
    korur, değişenleri geri sıkıştırır.
    """
    kok = int.from_bytes(b[4:8], "big")
    say = int.from_bytes(b[kok + 8:kok + 12], "big")
    adlar = kok + 12 * say
    baslik = int.from_bytes(b[12:16], "big")
    uyeler = []
    for i in range(1, say):
        e = kok + 12 * i
        t, o, z = struct.unpack_from(">III", b, e)
        if t >> 24:
            continue
        p = adlar + (t & 0xFFFFFF)
        ham = b[o:o + z]
        sikisik = b[p:b.index(0, p)].endswith(b".cmpres") and ham[:1] in (b"\x10", b"\x11")
        uyeler.append((e, ham, lz_ac(ham) if sikisik else ham, sikisik))

    def diz(parcalar: list) -> bytes:
        cikti = bytearray(b[:baslik])
        for (e, *_), veri in zip(uyeler, parcalar):
            cikti += bytes(-len(cikti) % 32)
            struct.pack_into(">II", cikti, e + 4, len(cikti), len(veri))
            cikti += veri
        return bytes(cikti)

    duz = diz([u[2] for u in uyeler])

    def paketle(d: bytes) -> bytes:
        if d == duz:
            return b
        parcalar = []
        for e, ham, acik, sikisik in uyeler:
            o, z = struct.unpack_from(">II", d, e + 4)
            veri = d[o:o + z]
            parcalar.append(ham if veri == acik else lz_sikistir(veri, ham[0]) if sikisik else veri)
        return diz(parcalar)

    return duz, paketle, any(u[3] for u in uyeler)


def _gfa_modulu():
    import importlib.util

    yol = oyun_klasoru("RK5P01") / "araclar/gfa_bpe.py"
    tanim = importlib.util.spec_from_file_location("gfa_bpe", yol)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


def _pak_modulu():
    import importlib.util

    yol = next(oyun_klasoru("R3MP01").rglob("pak_codec.py"))
    tanim = importlib.util.spec_from_file_location("pak_codec", yol)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


def _pak_ac(b: bytes):
    """Metroid Prime `.pak`: İngilizce kayış TXTR'leri `PAKT` adlı düz bir listeye açılır."""
    P = _pak_modulu()
    bilgi = P.package(b)
    duz, sira = bytearray(b"PAKT"), []
    for i, satir in enumerate(bilgi[4]):
        ad = bilgi[5].get((satir[1], satir[2]), "").rstrip("\0")
        if satir[1] == b"TXTR" and ad.startswith("TXTR_StrapScreen") and ad.endswith(("169", "43")):
            veri = P.extract_member(b, bilgi, i)
            w, h = struct.unpack_from(">HH", veri, 4)
            veri = veri[:12 + _doku_boyu(w, h, 14)]  # hizalama dolgusu atılır
            duz += struct.pack(">II", i, len(veri)) + veri
            sira.append((i, veri))
    duz = bytes(duz)

    def paketle(d: bytes) -> bytes:
        if d == duz:
            return b
        yeni, k = {}, 4
        for i, veri in sira:
            uz = struct.unpack_from(">I", d, k + 4)[0]
            yeni[i] = d[k + 8:k + 8 + uz]
            k += 8 + uz
        return P.pack(b, yeni)

    return duz, paketle


def pak_dokulari(b: bytes):
    """`PAKT` listesindeki CMPR TXTR'ler: (veri konumu, en, boy)."""
    k = 4
    while b[:4] == b"PAKT" and k < len(b):
        uz = struct.unpack_from(">I", b, k + 4)[0]
        bicim, w, h = struct.unpack_from(">IHH", b, k + 8)
        if bicim == 10:
            yield k + 8 + 12, w, h
        k += 8 + uz


def coz(b: bytes):
    """(düz veri, yeniden paketleme işlevi)."""
    if b[:4] == b"\0\3\0\5" or b[:8] == b"\0\0\0\2\0\0\0@":
        return _pak_ac(b)
    if b[:4] == b"GFAC":  # Kirby's Epic Yarn: GFAC + BPE (tek üyeli arşivler)
        g = _gfa_modulu().gfa_oku(b)
        return g["dec"], lambda d: b if d == g["dec"] else _gfa_modulu().gfa_yaz(g, d)
    if b[:4] == b"Yaz0":
        return yaz0_ac(b), lambda d: yaz0_sikistir(d, b[:16])
    if b[:4] == b"LZ77" and b[4] in (0x10, 0x11):
        return lz_ac(b[4:]), lambda d: b"LZ77" + lz_sikistir(d, b[4])
    if b[0] in (0x10, 0x11) and b[:4] != b"\x00\x20\xaf\x30":
        return lz_ac(b), lambda d: lz_sikistir(d, b[0])
    if b[:4] == b"\x55\xaa\x38\x2d" and b".cmpres\0" in b:
        duz, paketle, var = _cmpres_ac(b)
        if var:
            return duz, paketle
    return b, lambda d: d


def tex0_gorselleri(b: bytes):
    """`bres` içindeki TEX0 dokuları: (indis, veri konumu, en, boy, biçim); yalnız ilk mipmap düzeyi."""
    i, sira = 0, 0
    while (i := b.find(b"TEX0", i)) >= 0:
        if int.from_bytes(b[i + 8:i + 12], "big") in (1, 3):
            veri = i + int.from_bytes(b[i + 16:i + 20], "big")
            w, h, fmt = struct.unpack_from(">HHI", b, i + 28)
            yield sira, veri, w, h, fmt
            sira += 1
        i += 4


def _doku_boyu(w: int, h: int, fmt: int) -> int:
    bw, bh = (8, 8) if fmt in (0, 8, 14) else (8, 4) if fmt in (1, 2, 9) else (4, 4)
    return ((w + bw - 1) // bw * bw) * ((h + bh - 1) // bh * bh) * TPL_BIT[fmt] // 8


def bti_bilgisi(b: bytes):
    """Tek başına `.bti` dokusu ise (en, boy, biçim); değilse None. Veri 0x20'de başlar."""
    if len(b) < 0x40 or b[0] not in (4, 5, 14) or b[0x1C:0x20] != b"\0\0\0 ":
        return None
    w, h = struct.unpack_from(">HH", b, 2)
    return (w, h, b[0]) if w and h and len(b) >= 0x20 + _doku_boyu(w, h, b[0]) else None


def wii_doku_mu(b: bytes) -> bool:
    """Ghost Recon `.data` ekranı: 2048. bayttan 512×512 CMPR, ardından küçük mip düzeyleri."""
    return b[8:12] == b"WII\0" and b[14:18] == b"\x02\x00\x02\x00" and len(b) >= 2048 + 131072


def alig_gorselleri(b: bytes):
    """`ALAR` paketindeki RGB5A3 `ALIG` görselleri: (veri konumu, en, boy)."""
    i = 0
    while b[:4] == b"ALAR" and (i := b.find(b"ALIG\x02", i)) >= 0:
        if b[i + 8:i + 12] == b"G5A3":
            w, h = struct.unpack_from("<HH", b, i + 16)
            yield i + struct.unpack_from("<I", b, i + 28)[0], w, h
        i += 4


def yapraklar(b: bytes, taban: int = 0, ad: str = ""):
    """Düz verideki TPL görselleri: (U8 yolu, indis, başlangıç, uzunluk)."""
    if b[:4] == b"\x55\xaa\x38\x2d":
        kok = int.from_bytes(b[4:8], "big")
        say = int.from_bytes(b[kok + 8:kok + 12], "big")
        adlar = kok + 12 * say
        yigin = [("", say)]
        for i in range(1, say):
            while i >= yigin[-1][1]:
                yigin.pop()
            t, o, z = struct.unpack_from(">III", b, kok + 12 * i)
            p = adlar + (t & 0xFFFFFF)
            yol = yigin[-1][0] + "/" + b[p:b.index(0, p)].decode("latin1")
            if t >> 24:
                yigin.append((yol, z))
            else:
                yield from yapraklar(b[o:o + z], taban + o, yol)
    elif b[:4] == b"RARC":
        veri = 0x20 + int.from_bytes(b[0x0C:0x10], "big")
        say, girisler = (int.from_bytes(b[i:i + 4], "big") for i in (0x28, 0x2C))
        adlar = 0x20 + int.from_bytes(b[0x34:0x38], "big")
        for i in range(say):
            e = 0x20 + girisler + 20 * i
            if b[e + 4] & 1:  # dosya (klasör değil)
                t, o, z = struct.unpack_from(">III", b, e + 4)
                p = adlar + (t & 0xFFFFFF)
                yol = "/" + b[p:b.index(0, p)].decode("latin1")
                yield from yapraklar(b[veri + o:veri + o + z], taban + veri + o, yol)
    elif bti_bilgisi(b):
        w, h, fmt = bti_bilgisi(b)
        yield ad, 0, taban + 0x20, _doku_boyu(w, h, fmt)
    elif wii_doku_mu(b):
        yield ad, 0, taban + 2048, 131072
    elif b[:4] == b"ALAR":
        for i, (veri, w, h) in enumerate(alig_gorselleri(b)):
            yield ad, i, taban + veri, _doku_boyu(w, h, 5)
    elif b[:4] == b"PAKT":
        for i, (veri, w, h) in enumerate(pak_dokulari(b)):
            yield ad, i, taban + veri, _doku_boyu(w, h, 14)
    elif b[:4] == b"bres":
        for i, veri, w, h, fmt in tex0_gorselleri(b):
            yield ad, i, taban + veri, _doku_boyu(w, h, fmt)
    elif b[:4] == b"\x00\x20\xaf\x30":
        n, tablo = struct.unpack_from(">II", b, 4)
        for i in range(n):
            ih = struct.unpack_from(">I", b, tablo + 8 * i)[0]
            h, w, fmt, veri = struct.unpack_from(">HHII", b, ih)
            yield ad, i, taban + veri, _doku_boyu(w, h, fmt)


def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def oyun_klasoru(id6: str) -> Path:
    return next(p for p in REPO.iterdir() if p.is_dir() and p.name.endswith(f"[{id6}]"))


def strap_mi(yol: str) -> bool:
    """Disk yolu, dış yol ya da dosya yolu bu aracın yönettiği bir hedef mi?"""
    y = "/" + str(yol).replace("\\", "/")
    return any(y.endswith(disc) for h in manifest()["hedefler"].values() for disc in h)


def _gorsel_bilgisi(b: bytes, konum: int) -> tuple[int, int, int]:
    """Düz veride `konum` adresinden başlayan TPL görselinin (en, boy, biçim) değeri."""
    if konum == 2048 and wii_doku_mu(b):
        return 512, 512, 14
    for veri, w, h in pak_dokulari(b):
        if veri == konum:
            return w, h, 14
    for veri, w, h in alig_gorselleri(b):
        if veri == konum:
            return w, h, 5
    if konum == 0x20 and bti_bilgisi(b):
        return bti_bilgisi(b)
    i = 0
    while (i := b.find(b"\x00\x20\xaf\x30", i)) >= 0:
        n, tablo = struct.unpack_from(">II", b, i + 4)
        for g in range(n):
            ih = struct.unpack_from(">I", b, i + tablo + 8 * g)[0]
            h, w, fmt, veri = struct.unpack_from(">HHII", b, i + ih)
            if i + veri == konum:
                return w, h, fmt
        i += 4
    i = 0
    while (i := b.find(b"bres\xfe\xff", i)) >= 0:
        for _, veri, w, h, fmt in tex0_gorselleri(b[i:i + int.from_bytes(b[i + 8:i + 12], "big")]):
            if i + veri == konum:
                return w, h, fmt
        i += 4
    if konum >= 0x20 and bti_bilgisi(b[konum - 0x20:]):  # arşiv içindeki .bti`r
        return bti_bilgisi(b[konum - 0x20:])
    raise ValueError("Doku başlığı bulunamadı")


def rgb565_donustur(veri: bytes, w: int, h: int, fmt: int) -> bytes:
    """RGB565 (4), opak RGB5A3 (5) ya da CMPR (14) dokuyu RGB565'e çevirir."""
    import numpy as np

    def ac565(v):
        r, g, b = v >> 11 & 31, v >> 5 & 63, v & 31
        return np.stack([r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2], -1)

    W, H = (w + 3) // 4 * 4, (h + 3) // 4 * 4
    if fmt == 4:
        return veri
    if fmt == 5:
        v = np.frombuffer(veri, ">u2").astype(np.int32)
        if not (v & 0x8000).all():
            raise ValueError("Saydam RGB5A3 dönüştürülemez")
        r, g, b = (v >> s & 31 for s in (10, 5, 0))
        return ((r << 11) | ((g << 1 | g >> 4) << 5) | b).astype(">u2").tobytes()
    if fmt != 14:
        raise ValueError(f"Desteklenmeyen biçim {fmt}")
    x = np.frombuffer(veri, np.uint8).reshape(-1, 8).astype(np.int32)
    c0, c1 = x[:, 0] << 8 | x[:, 1], x[:, 2] << 8 | x[:, 3]
    a, b, buyuk = ac565(c0), ac565(c1), (c0 > c1)[:, None]
    palet = np.stack([a, b, np.where(buyuk, (2 * a + b) // 3, (a + b) // 2),
                      np.where(buyuk, (a + 2 * b) // 3, (a + b) // 2)], 1)
    ix = np.unpackbits(x[:, 4:8].astype(np.uint8), axis=1).reshape(-1, 16, 2)
    ix = ix[..., 0] * 2 + ix[..., 1]
    p = np.take_along_axis(palet, ix[..., None], 1)
    CW, CH = (w + 7) // 8 * 8, (h + 7) // 8 * 8
    p = p.reshape(CH // 8, CW // 8, 2, 2, 4, 4, 3).transpose(0, 2, 4, 1, 3, 5, 6).reshape(CH, CW, 3)
    p = p[:H, :W].reshape(H // 4, 4, W // 4, 4, 3).swapaxes(1, 2)
    v = (p[..., 0] >> 3) << 11 | (p[..., 1] >> 2) << 5 | p[..., 2] >> 3
    return v.astype(">u2").tobytes()


def cmpr_blok(pikseller: list) -> bytes:
    """16 RGB pikselden 8 baytlık CMPR bloğu (uçlar en açık ve en koyu renk)."""
    en_acik, en_koyu = max(pikseller, key=sum), min(pikseller, key=sum)
    c0, c1 = ((r >> 3) << 11 | (g >> 2) << 5 | b >> 3 for r, g, b in (en_acik, en_koyu))
    if c0 == c1:
        return struct.pack(">HHI", c0, c1, 0)
    if c0 < c1:
        c0, c1, en_acik, en_koyu = c1, c0, en_koyu, en_acik
    palet = [en_acik, en_koyu, [(2 * a + b) / 3 for a, b in zip(en_acik, en_koyu)],
             [(a + 2 * b) / 3 for a, b in zip(en_acik, en_koyu)]]
    bitler = 0
    for p in pikseller:
        bitler = bitler << 2 | min(range(4), key=lambda i: sum((a - b) ** 2 for a, b in zip(palet[i], p)))
    return struct.pack(">HHI", c0, c1, bitler)


def metin_ciz(veri: bytes, w: int, h: int, fmt: int, kutular: list, palet=None) -> bytes:
    """Kutuları zemin rengine (`zemin`, yoksa beyaz) boyayıp Türkçe satırları yazar.

    RGB565 (4), RGB5A3 (5, opak yazılır) ve CMPR (14; kutu kenarları 4'ün katı) desteklenir;
    kutu dışındaki baytlar aynen kalır.
    """
    from PIL import Image, ImageDraw, ImageFont

    if "tuval" in kutular[0] or fmt in (6, 8, 9):
        return tuval_ciz(veri, w, h, fmt, kutular, palet)
    if fmt not in (4, 5, 14):
        raise ValueError(f"Metin çizimi bu biçimi desteklemiyor: {fmt}")
    yeni = bytearray(veri)
    sutun = (w + 3) // 4
    yazi_tipi = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for k in kutular:
        x0, y0, x1, y1 = k["kutu"]
        resim = Image.new("RGB", (x1 - x0, y1 - y0), tuple(k.get("zemin", (255, 255, 255))))
        ciz = ImageDraw.Draw(resim)
        dosya = str(yazi_tipi / ("arialbd.ttf" if k.get("kalin") else "arial.ttf"))
        boy = k["boyut"]
        font = ImageFont.truetype(dosya, boy)
        while max(font.getlength(s) for s in k["satirlar"]) > x1 - x0 - 2:
            boy -= 1
            font = ImageFont.truetype(dosya, boy)
        for i, satir in enumerate(k["satirlar"]):
            taban = k["taban"] + i * k["aralik"] - y0
            if taban + boy // 4 > y1 - y0:
                raise ValueError(f"Satır kutuya sığmıyor: {satir}")
            ciz.text((1, taban), satir, font=font, fill=tuple(k["renk"]), anchor="ls")
        if fmt == 14:
            if any(v % 4 for v in k["kutu"]):
                raise ValueError("CMPR kutusu 4'ün katı olmalı")
            for y in range(y0, y1, 4):
                for x in range(x0, x1, 4):
                    o = ((y // 8 * ((w + 7) // 8) + x // 8) * 4 + y % 8 // 4 * 2 + x % 8 // 4) * 8
                    yeni[o:o + 8] = cmpr_blok([resim.getpixel((x - x0 + i, y - y0 + j))
                                               for j in range(4) for i in range(4)])
            continue
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b = resim.getpixel((x - x0, y - y0))
                v = ((r >> 3) << 11 | (g >> 2) << 5 | b >> 3) if fmt == 4 else (
                    0x8000 | (r >> 3) << 10 | (g >> 3) << 5 | b >> 3)
                o = ((y // 4 * sutun + x // 4) * 16 + y % 4 * 4 + x % 4) * 2
                yeni[o:o + 2] = v.to_bytes(2, "big")
    return bytes(yeni)


def tuval_ciz(veri: bytes, w: int, h: int, fmt: int, kutular: list, palet=None) -> bytes:
    """CMPR ya da paletli (CI) doku; `tuval` verilirse kutular ekrandaki esnetilmiş boyuta göredir."""
    from PIL import Image, ImageDraw, ImageFont
    import gorsel_metin as G

    tw, th = kutular[0].get("tuval", (w, h))
    if fmt not in (4, 14) and not ((fmt == 6 or fmt in (8, 9) and palet) and (tw, th) == (w, h)):
        raise ValueError("Bu yol RGB565, CMPR ya da esnetilmeyen paletli doku içindir")
    asil = G.ac(veri, w, h, fmt, palet)
    buyuk = asil.convert("RGB").resize((tw, th), Image.LANCZOS)
    ters = kutular[0].get("ters")  # Metroid TXTR dokuları baş aşağı saklanır
    if ters:
        buyuk = buyuk.transpose(Image.FLIP_TOP_BOTTOM)
    ciz = ImageDraw.Draw(buyuk)
    temiz = buyuk.copy()
    fontlar = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    alanlar = []
    for k in kutular:
        x0, y0, x1, y1 = k["kutu"]
        if k.get("zemin") == "kenar":  # geçişli zemin: her satır iki kenar rengi arasında
            for y in range(y0, y1):
                sol, sag = temiz.getpixel((x0 - 1, y)), temiz.getpixel((x1, y))
                for x in range(x0, x1):
                    o = (x - x0) / (x1 - x0)
                    ciz.point((x, y), fill=tuple(round(a + (c - a) * o) for a, c in zip(sol, sag)))
        else:
            ciz.rectangle((x0, y0, x1 - 1, y1 - 1), fill=tuple(k.get("zemin", (255, 255, 255))))
        dosya = str(fontlar / ("arialbd.ttf" if k.get("kalin") else "arial.ttf"))
        boy = k["boyut"]
        font = ImageFont.truetype(dosya, boy)
        while max(font.getlength(s) for s in k["satirlar"]) > x1 - x0 - 2:
            boy -= 1
            font = ImageFont.truetype(dosya, boy)
        for i, satir in enumerate(k["satirlar"]):
            x = (x0 + x1 - font.getlength(satir)) / 2 if k.get("orta") else x0 + 1
            if k.get("sag"):
                x = x1 - 1 - font.getlength(satir)
            ciz.text((x, k["taban"] + i * k["aralik"]), satir, font=font, fill=tuple(k["renk"]), anchor="ls")
        alanlar.append((x0 * w // tw, y0 * h // th, -(-x1 * w // tw), -(-y1 * h // th)))
    resim = buyuk.resize((w, h), Image.LANCZOS)
    if ters:
        resim = resim.transpose(Image.FLIP_TOP_BOTTOM)
        alanlar = [(x0, h - y1, x1, h - y0) for x0, y0, x1, y1 in alanlar]
    if fmt in (6, 8, 9):
        maske = Image.new("L", (w, h))
        for a in alanlar:
            maske.paste(255, a)
        sonuc = asil.copy()
        sonuc.paste(resim.convert("RGBA"), (0, 0), maske)
        return G.kodla(sonuc, veri, fmt, palet, maske)
    yeni = bytearray(veri)
    if fmt == 4:
        sutun = (w + 3) // 4
        for x0, y0, x1, y1 in alanlar:
            for y in range(y0, min(h, y1)):
                for x in range(x0, min(w, x1)):
                    r, g, b = resim.getpixel((x, y))
                    o = ((y // 4 * sutun + x // 4) * 16 + y % 4 * 4 + x % 4) * 2
                    yeni[o:o + 2] = ((r >> 3) << 11 | (g >> 2) << 5 | b >> 3).to_bytes(2, "big")
        return bytes(yeni)
    for x0, y0, x1, y1 in alanlar:
        for y in range(y0 // 4 * 4, min(h, y1), 4):
            for x in range(x0 // 4 * 4, min(w, x1), 4):
                o = ((y // 8 * ((w + 7) // 8) + x // 8) * 4 + y % 8 // 4 * 2 + x % 8 // 4) * 8
                yeni[o:o + 8] = cmpr_blok([resim.getpixel((x + i, y + j)) for j in range(4) for i in range(4)])
    return bytes(yeni)


def _yeni_doku(kayit: dict, duz: bytes, konum: int, boy: int) -> bytes:
    if "ciz" not in kayit:
        return _turkce_doku(kayit)
    bilgi = _gorsel_bilgisi(duz, konum)
    palet = None
    if bilgi[2] in (8, 9):
        import gorsel_metin as G
        palet = G.paletler(duz)[konum]
    veri = metin_ciz(duz[konum:konum + boy], *bilgi, kayit["ciz"], palet)
    if sha(veri) != kayit["yeni"]:
        raise ValueError("Çizilen doku beklenenden farklı (yazı tipi ya da Pillow sürümü değişmiş olabilir)")
    return veri


def _turkce_doku(kayit: dict) -> bytes:
    duz, _ = coz((REPO / kayit["dosya"]).read_bytes())
    for ad, i, o, z in yapraklar(duz):
        if ad == kayit["ad"] and i == kayit["indis"]:
            veri = duz[o:o + z]
            if kayit.get("bicim") == 4:
                veri = rgb565_donustur(veri, *_gorsel_bilgisi(duz, o))
            if sha(veri) != kayit["yeni"]:
                raise ValueError(f"Bağışçı doku değişmiş: {kayit['dosya']}{ad}")
            return veri
    raise ValueError(f"Bağışçı doku yok: {kayit['dosya']}{kayit['ad']}")


def _ozgun(id6: str, disc: str, gecici: Path) -> bytes:
    imaj = next(WBFS.glob(f"*/{id6}.wbfs"))
    subprocess.run([str(ARAC / "wit/wit.exe"), "extract", str(imaj), "--psel", "data", "--pmode", "none",
                    "--overwrite", "--files", "+/files" + disc, "--dest", str(gecici / id6)],
                   check=True, capture_output=True)
    return (gecici / id6 / "files" / disc.lstrip("/")).read_bytes()


def _tpl_dokusu(b: bytes, tpl: int) -> tuple[int, int]:
    """`tpl` konumundaki tek görselli TPL'in (veri başlangıcı, uzunluk) değeri."""
    ih = struct.unpack_from(">I", b, tpl + struct.unpack_from(">I", b, tpl + 8)[0])[0]
    h, w, fmt, veri = struct.unpack_from(">HHII", b, tpl + ih)
    return tpl + veri, _doku_boyu(w, h, fmt)


def _yerinde(hedef: Path, h: dict, m: dict) -> None:
    """Büyük paket (`.pkb`): yamalı dosyadaki dokular `konumlar` adreslerinde yerinde değiştirilir."""
    yeni = bytearray(hedef.read_bytes())
    for tpl, beklenen in zip(h["konumlar"], h["dokular"]):
        o, z = _tpl_dokusu(yeni, tpl)
        ozet = sha(bytes(yeni[o:o + z]))
        if ozet != beklenen:
            kayit = m["dokular"][ozet]
            # TPL başlığı paket içinde olduğundan görsel bilgisi TPL başlangıcından okunur.
            yeni[o:o + z] = _yeni_doku(kayit, bytes(yeni[tpl:o + z]), o - tpl, z)
    hedef.write_bytes(yeni)


def _yeniden_cizilen(id6: str, hedefler: dict) -> bool:
    """Bu oyunun bütün kayış dosyaları artık `kayis_ciz.py` ile mi çiziliyor?"""
    import kayis_ciz  # kayis_ciz bu modülü içe aktardığından burada yüklenir
    cizilen = {k[0] for k in kayis_ciz.OYUNLAR.get(id6, [])}
    return bool(cizilen) and set(hedefler) <= cizilen


def ekle(id6: str) -> int:
    m = manifest()
    if _yeniden_cizilen(id6, m["hedefler"][id6]):
        import kayis_ciz
        return kayis_ciz.uret(id6)
    riivo = oyun_klasoru(id6) / "yama/riivolution"
    xml = riivo / f"{id6}.xml"
    metin = xml.read_bytes()
    nl = b"\r\n" if b"\r\n" in metin else b"\n"
    satirlar = []
    with tempfile.TemporaryDirectory() as gecici:
        baska = {n.get("disc", "").lstrip("/").lower() for x in riivo.glob("*.xml") if x != xml
                 for n in ET.parse(x).getroot().iter("file") if n.get("offset") is None}
        for disc, h in m["hedefler"][id6].items():
            if disc.lstrip("/").lower() in baska:
                raise ValueError(f"{id6}: {disc} başka bir XML'de zaten yamalı")
            hedef = riivo / id6 / "files" / disc.lstrip("/")
            if "konumlar" in h:
                _yerinde(hedef, h, m)
            elif not (hedef.is_file() and sha(hedef.read_bytes()) == h.get("cikti")):
                kaynak = _ozgun(id6, disc, Path(gecici))
                if sha(kaynak) != h["kaynak"]:
                    raise ValueError(f"{id6}: özgün dosya farklı: {disc}")
                duz, paketle = coz(kaynak)
                yeni = bytearray(duz)
                degisen = []
                for _, _, o, z in yapraklar(duz):
                    kayit = m["dokular"].get(sha(duz[o:o + z]))
                    if kayit:
                        yeni[o:o + z] = _yeni_doku(kayit, duz, o, z)
                        degisen.append(kayit["yeni"])
                if degisen != h["dokular"]:
                    raise ValueError(f"{id6}: beklenen dokular bulunamadı: {disc}")
                cikti = paketle(bytes(yeni))
                if coz(cikti)[0] != bytes(yeni):
                    raise ValueError(f"{id6}: sıkıştırma geri açılamadı: {disc}")
                hedef.parent.mkdir(parents=True, exist_ok=True)
                hedef.write_bytes(cikti)
            if f'disc="{disc}"'.encode() not in metin:
                satirlar.append(f'    <file disc="{disc}" external="{id6}/files{disc}" />'.encode() + nl)
    if satirlar:
        if metin.count(b"</patch>") != 1:
            raise ValueError(f"{id6}: XML'de tek </patch> bekleniyor")
        i = metin.rindex(b"\n", 0, metin.index(b"</patch>")) + 1
        xml.write_bytes(metin[:i] + b"".join(satirlar) + metin[i:])
    return len(m["hedefler"][id6])


def dogrula(id6: str) -> int:
    m = manifest()
    riivo = oyun_klasoru(id6) / "yama/riivolution"
    eslemeler = {n.get("disc"): n.get("external")
                 for n in ET.parse(riivo / f"{id6}.xml").getroot().iter("file")}
    yeni_cizim = _yeniden_cizilen(id6, m["hedefler"][id6])
    for disc, h in m["hedefler"][id6].items():
        dis = f"{id6}/files{disc}"
        if eslemeler.get(disc) != dis:
            raise ValueError(f"{id6}: XML eşlemesi yok: {disc}")
        veri = (riivo / dis).read_bytes()
        if yeni_cizim:  # içerik kayis_ciz'e aittir; eski özetlerle karşılaştırılmaz
            continue
        if "konumlar" in h:
            for tpl, beklenen in zip(h["konumlar"], h["dokular"]):
                o, z = _tpl_dokusu(veri, tpl)
                if sha(veri[o:o + z]) != beklenen:
                    raise ValueError(f"{id6}: Türkçe doku eksik: {disc} @{tpl:#x}")
            continue
        if sha(veri) != h["cikti"]:
            raise ValueError(f"{id6}: çıktı değişmiş: {disc}")
        duz = coz(veri)[0]
        bulunan = {sha(duz[o:o + z]) for _, _, o, z in yapraklar(duz)}
        if not set(h["dokular"]) <= bulunan:
            raise ValueError(f"{id6}: Türkçe doku eksik: {disc}")
    return len(m["hedefler"][id6])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dogrula", action="store_true")
    ap.add_argument("--id", action="append")
    args = ap.parse_args()
    for id6 in args.id or manifest()["hedefler"]:
        adet = dogrula(id6) if args.dogrula else ekle(id6)
        print(id6, adet, "ortak strap dosyası", "doğrulandı" if args.dogrula else "yazıldı")


if __name__ == "__main__":
    main()
