"""HOME menüsü fontuna, arşiv boyunu değiştirmeden Türkçe harf koyar.

HOME arşivi oyunda sabit bir bellek alanına yüklenir; büyütülemez. Bu araç İngilizce/Türkçe
metinde kullanılmayan aksanlı harflerin hücresini, genişliğini ve CMAP kaydını eksik Türkçe
harfe devreder.

    python araclar/home_harf.py <homeBtn_ENG.arc> <home.csv> [<csv> ...]
"""
from __future__ import annotations

import csv
import io
import struct
import sys
from pathlib import Path

import aksan_kur
import brfnt_tr as BT
import font_arama_dogrula as F

KURBAN = "ÀÁÂÃÄÅÈÉÊËÌÍÎÏÒÓÔÕÙÚÛÝÑÆØÐÞŒàáâãäåèéêëìíîïòóôõùúûýÿñæøðþœßªº¿¡ŠšŽžŸ"
TR = "çÇğĞıİöÖşŞüÜ"


def csv_metni(yollar) -> set:
    """HOME csv dosyalarının İngilizce yuvasındaki (2. sütun) karakterler."""
    harfler = set()
    for y in yollar:
        b = Path(y).read_bytes()
        t = b.decode("utf-16" if b[:2] in (b"\xfe\xff", b"\xff\xfe") else "utf-8-sig")
        for satir in csv.reader(io.StringIO(t, newline=""), delimiter="\t"):
            if len(satir) > 1:
                harfler.update(satir[1])
    return harfler


def _planlar(f, c):
    if c == "ı":
        return [BT.noktasiz(p, f) for p in BT.glyph_planes(f, f.cmap[ord("i")])]
    return aksan_kur.kur(f, c)


def font_koy(veri: bytes, metin: set) -> tuple[bytes, str]:
    zincir = list(F.bloklar(veri))
    eksik = [c for c in TR if c in metin and F.bul(veri, zincir, ord(c)) is None]
    if not eksik:
        return veri, ""
    m = F.birlesik(veri)
    f = BT.Font(veri)
    f.cmap = dict(m)
    taramalar = [d - 20 for _, _, y, d in zincir if y == 2]
    assert len(taramalar) == 1, "tek tarama bloğu bekleniyor"
    blok = taramalar[0]
    adet = struct.unpack_from(">H", veri, blok + 20)[0]
    cift = dict(struct.unpack_from(">HH", veri, blok + 22 + 4 * i) for i in range(adet))
    kurbanlar = [c for c in KURBAN if ord(c) in cift and c not in metin
                 and list(m.values()).count(cift[ord(c)]) == 1]
    assert len(kurbanlar) >= len(eksik), f"yer yok: {len(kurbanlar)} < {len(eksik)}"
    cwdh = veri.find(b"CWDH")
    assert struct.unpack_from(">H", veri, cwdh + 8)[0] == 0
    yeni_olcu = []
    for c, k in zip(eksik, kurbanlar):
        planlar = _planlar(f, c)
        gid = cift.pop(ord(k))
        cift[ord(c)] = gid
        BT.write_planes(f, gid, planlar)
        taban = m[ord(aksan_kur.KAYNAK.get(c, "i"))]
        yeni_olcu.append((gid, veri[cwdh + 16 + 3 * taban:cwdh + 19 + 3 * taban]))
    f.f[f.ptr:f.ptr + len(f.tex)] = f.tex
    out = bytearray(f.f[:len(veri)])
    for gid, olcu in yeni_olcu:
        out[cwdh + 16 + 3 * gid:cwdh + 19 + 3 * gid] = olcu
    for i, (kod, gid) in enumerate(sorted(cift.items())):
        struct.pack_into(">HH", out, blok + 22 + 4 * i, kod, gid)
    out = bytes(out)
    z = list(F.bloklar(out))
    assert len(out) == len(veri) and all(F.bul(out, z, ord(c)) == cift[ord(c)] for c in eksik)
    return out, "".join(eksik)


def arsiv_koy(b: bytes, metin: set) -> tuple[bytes, str]:
    out, konan = bytearray(b), ""
    for i, boy in F.konumlar(b):
        yeni, k = font_koy(bytes(b[i:i + boy]), metin)
        out[i:i + boy] = yeni
        konan += k
    return bytes(out), konan


def main() -> None:
    arc = Path(sys.argv[1])
    b = arc.read_bytes()
    yeni, konan = arsiv_koy(b, csv_metni(sys.argv[2:]))
    assert len(yeni) == len(b)
    arc.write_bytes(yeni)
    print(arc.name, "konan harfler:", konan or "-", "boy:", len(yeni))


if __name__ == "__main__":
    main()
