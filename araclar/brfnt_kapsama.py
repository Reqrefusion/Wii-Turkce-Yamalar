#!/usr/bin/env python3
"""BRFNT yazı tipi karakter kapsama denetleyicisi.

Wii oyunlarının yazı tipleri genellikle `RFNT` (BRFNT) biçimindedir. Bu araç
dosyayı (gerekirse önce LZ10/LZ11 `.lz` veya U8 `.arc` içinden bulup) açar,
CMAP bloklarını okur ve verilen karakter kümesinin (varsayılan: Türkçe harfler)
yazı tipinde glifi olup olmadığını listeler.

Kullanım:
    python araclar/brfnt_kapsama.py --girdi font.brfnt
    python araclar/brfnt_kapsama.py --girdi text_box01.arc.lz --bloklar
    python araclar/brfnt_kapsama.py --girdi font.brfnt --karakterler "çğıİöşüÇĞÖŞÜâîû"
"""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "msbt"))
import lz77  # noqa: E402

VARSAYILAN_KARAKTERLER = "çğıİöşüÇĞÖŞÜâîûÂÎÛ"


def brfnt_bul(veri: bytes) -> bytes:
    """LZ/U8 kabuğunu soyup RFNT bloğunu döndürür."""
    if veri[:1] in (b"\x10", b"\x11"):
        veri = lz77.ac(veri)
    o = veri.find(b"RFNT")
    if o < 0:
        raise ValueError("RFNT (BRFNT) imzası bulunamadı")
    boyut = struct.unpack_from(">I", veri, o + 8)[0]
    if o + boyut > len(veri):
        raise ValueError("RFNT boyut alanı dosyayı aşıyor")
    return veri[o : o + boyut]


def bloklar(font: bytes) -> list[tuple[str, int, int]]:
    """[FINF, TGLP, CWDH, CMAP...] blok listesi: (tür, ofset, boyut)."""
    sonuc = []
    p = 0x10
    while p + 8 <= len(font):
        tur = font[p : p + 4].decode("latin1")
        boyut = struct.unpack_from(">I", font, p + 4)[0]
        if boyut < 8 or p + boyut > len(font):
            raise ValueError(f"{p:#x} adresinde geçersiz blok: {tur!r} boyut {boyut}")
        sonuc.append((tur, p, boyut))
        p += boyut
    return sonuc


def cmap_oku(font: bytes, blok_listesi: list[tuple[str, int, int]]) -> dict[int, int]:
    """CMAP bloklarından karakter kodu -> glif kimliği eşlemesi."""
    cmap: dict[int, int] = {}
    for tur, off, boyut in blok_listesi:
        if tur != "CMAP":
            continue
        if boyut < 20: raise ValueError("CMAP block header is truncated")
        ilk, son, yontem, _ = struct.unpack_from(">HHHH", font, off + 8)
        veri = off + 20
        if yontem == 0:  # doğrudan sıralı: glif = başlangıç + (kod - ilk)
            if boyut < 22 or son < ilk: raise ValueError("Invalid direct CMAP")
            bas = struct.unpack_from(">H", font, off + 20)[0]
            for kod in range(ilk, son + 1):
                cmap[kod] = bas + (kod - ilk)
        elif yontem == 1:  # tablo: her kod için u16 glif (0xFFFF = yok)
            if son < ilk or 20 + 2 * (son - ilk + 1) > boyut: raise ValueError("Invalid table CMAP")
            for i in range(son - ilk + 1):
                glif = struct.unpack_from(">H", font, veri + i * 2)[0]
                if glif != 0xFFFF:
                    cmap[ilk + i] = glif
        elif yontem == 2:  # u16 count, then (character code, glyph index) pairs
            if boyut < 22:
                raise ValueError("CMAP scan count is missing")
            adet = struct.unpack_from(">H", font, veri)[0]
            if 22 + 4 * adet > boyut:
                raise ValueError("CMAP scan table exceeds block")
            for i in range(adet):
                kod, glif = struct.unpack_from(">HH", font, veri + 2 + i * 4)
                if glif != 0xFFFF and kod not in cmap:
                    cmap[kod] = glif
        else:
            raise ValueError(f"Bilinmeyen CMAP yöntemi {yontem} @ {off:#x}")
    return cmap


def rapor(girdi: Path, karakterler: str, blok_goster: bool) -> dict:
    ham = girdi.read_bytes()
    try:
        font = brfnt_bul(ham)
    except ValueError as hata:
        return {"dosya": str(girdi), "hata": str(hata)}
    bl = bloklar(font)
    cmap = cmap_oku(font, bl)
    eksik = [k for k in karakterler if ord(k) not in cmap]
    return {
        "dosya": str(girdi),
        "font_boyutu": len(font),
        "bloklar": [f"{t}@{o:#x}:{b:#x}" for t, o, b in bl] if blok_goster else [t for t, _, _ in bl],
        "esleme_sayisi": len(cmap),
        "en_buyuk_glif": max(cmap.values()) if cmap else -1,
        "var": [k for k in karakterler if ord(k) in cmap],
        "eksik": eksik,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="BRFNT yazı tipi karakter kapsaması")
    ap.add_argument("--girdi", required=True, help=".brfnt, .arc veya .lz dosyası")
    ap.add_argument("--karakterler", default=VARSAYILAN_KARAKTERLER)
    ap.add_argument("--bloklar", action="store_true")
    args = ap.parse_args()
    sonuc = rapor(Path(args.girdi), args.karakterler, args.bloklar)
    if "hata" in sonuc:
        print(f"HATA {sonuc['dosya']}: {sonuc['hata']}", file=sys.stderr)
        return 1
    print(f"{sonuc['dosya']}")
    print(f"  bloklar: {', '.join(sonuc['bloklar'])}")
    print(f"  eşleme: {sonuc['esleme_sayisi']}, en büyük glif: {sonuc['en_buyuk_glif']}")
    print(f"  var:   {''.join(sonuc['var']) or '-'}")
    print(f"  eksik: {''.join(sonuc['eksik']) or '-'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
