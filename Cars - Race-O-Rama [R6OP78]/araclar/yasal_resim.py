"""Açılıştaki yasal metin resmini (Res/Data/E/UI/Tex/load_legal*.gcn.res) Türkçe çizer.

    python -X utf8 yasal_resim.py [--onizle klasor]

Dosya yapısı: 0x14'te parça başına sıkışık boy (u16 LE), 0x800'den itibaren her biri
24576 bayta açılan zlib parçaları, her parçanın ardından 0xFF. Açılmış veri: 0x24 baytlık
başlık + 640x480 CMPR. Alttaki Bink logosu korunur. E.arc içindeki .gct kopyası kullanılmaz.
yama_uret.py XML'i yeniden yazdığında bu aracı tekrar çalıştırmaya gerek yoktur
(dosyalar yama klasöründe durur ve XML'e girer).
"""
from __future__ import annotations

import os
import struct
import sys
import tempfile
import zlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "araclar"))
import gorsel_metin as G  # noqa: E402

PARCA, VERI, BOY = 24576, 0x24, 640 * 480 // 2
ID6 = "R6OP78"
DOSYALAR = [f"Res/Data/E/UI/Tex/{a}.gcn.res" for a in ("load_legal", "load_legal_w")]
METIN = (
    "Cars © 2009 Disney/Pixar. THQ Inc. lisansıyla. Incinerator Studios tarafından geliştirilmiştir. "
    "Incinerator Studios ve logosu, Incinerator Studios LLC'nin ticari markalarıdır. Bink Video kullanır. "
    "Telif hakkı ©1997-2009 RAD Game Tools, Inc. THQ ve THQ logosu, THQ Inc.'in ticari ve/veya tescilli "
    "ticari markalarıdır. Tüm hakları saklıdır. Diğer tüm ticari markalar, logolar ve telif hakları "
    "sahiplerine aittir.",
    "Disney/Pixar unsurları © 2009 Disney/Pixar; üçüncü taraflara ait temel araçlar dahil değildir. "
    "Hudson Hornet, Chrysler LLC'nin ticari markasıdır; Volkswagen ticari markaları, tasarım patentleri ve "
    "telif hakları, sahibi Volkswagen AG'nin onayıyla kullanılır; Fiat, Fiat S.p.A.'nın ticari markasıdır; "
    "Mazda Miata, Mazda Motor Corporation'ın tescilli ticari markasıdır; Chevrolet Impala, General "
    "Motors'un ticari markasıdır; Jeep®, Chrysler LLC'nin tescilli ticari markasıdır; Mercury, Ford Motor "
    "Company'nin tescilli ticari markasıdır; Mack ®. Sarge'ın rütbe işareti tasarımı ABD Ordusu'nun "
    "onayıyla kullanılmıştır. Cadillac Range arka planı, Ant Farm'ın (Lord, Michels ve Marquez) © 1974 "
    "tarihli Cadillac Ranch eserinden esinlenmiştir.",
)


def satirlar(f, en: int) -> list[str | None]:
    cikti: list[str | None] = []
    for paragraf in METIN:
        satir = ""
        for k in paragraf.split():
            if satir and f.getlength(f"{satir} {k}") > en:
                cikti.append(satir)
                satir = k
            else:
                satir = f"{satir} {k}".strip()
        cikti += [satir, None]
    return cikti[:-1]


def ciz(im: Image.Image) -> tuple[Image.Image, Image.Image]:
    parlak = im.convert("L").point(lambda v: 255 if v > 90 else 0)
    x0, y0, x1, y1 = parlak.crop((0, 0, im.width, 393)).getbbox()  # altındaki Bink logosu kalır
    yol = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/FRADMCN.TTF"
    for punto in range(18, 10, -1):
        f = ImageFont.truetype(str(yol), punto)
        dizi = satirlar(f, x1 - x0)
        adim = punto + 1
        yukseklik = sum(adim if s else adim // 2 for s in dizi)
        if yukseklik <= 394 - y0:
            break
    else:
        raise ValueError("yasal metin sığmıyor")
    yeni = im.copy()
    yeni.paste((0, 0, 0, 255), (x0 - 4, y0 - 4, x1 + 4, 394))
    d, y = ImageDraw.Draw(yeni), y0 - 2
    for s in dizi:
        if s:
            d.text((x0, y), s, font=f, fill=(255, 255, 255, 255))
        y += adim if s else adim // 2
    maske = Image.new("L", im.size)
    maske.paste(255, (x0 - 4, y0 - 4, x1 + 4, 394))
    return yeni, maske


def ac(res: bytes) -> bytes:
    duz, k = bytearray(), 0x800
    while k < len(res):
        z = zlib.decompressobj()
        parca = z.decompress(res[k:])
        k = len(res) - len(z.unused_data)
        assert len(parca) == PARCA and res[k] == 0xFF
        duz, k = duz + parca, k + 1
    return bytes(duz)


def paketle(res: bytes, duz: bytes) -> bytes:
    bas, govde = bytearray(res[:0x800]), bytearray()
    for i in range(len(duz) // PARCA):
        z = zlib.compress(duz[i * PARCA:(i + 1) * PARCA], 9)
        assert len(z) < 0x10000
        struct.pack_into("<H", bas, 0x14 + 2 * i, len(z))
        govde += z + b"\xff"
    return bytes(bas + govde)


def yamala(res: bytes, onizle: Path | None = None) -> bytes:
    duz = ac(res)
    eski = duz[VERI:VERI + BOY]
    yeni, maske = ciz(G.ac(eski, 640, 480, 14, None).convert("RGBA"))
    kod = G.kodla(yeni, eski, 14, None, maske)
    sonuc = paketle(res, duz[:VERI] + kod + duz[VERI + BOY:])
    assert ac(sonuc)[VERI:VERI + BOY] == kod
    if onizle:
        G.ac(kod, 640, 480, 14, None).save(onizle)
    return sonuc


def main() -> None:
    onizle = Path(sys.argv[sys.argv.index("--onizle") + 1]) if "--onizle" in sys.argv else None
    yama = Path(__file__).resolve().parents[1] / "yama/riivolution"
    xml = yama / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    with tempfile.TemporaryDirectory() as t:
        kok = G._cikar(ID6, [f"+/files/{d}" for d in DOSYALAR], Path(t))
        for disk in DOSYALAR:
            hedef = yama / ID6 / "files" / disk
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(yamala((kok / disk).read_bytes(),
                                     onizle / (Path(disk).stem + ".png") if onizle else None))
            if f'disc="/{disk}"' not in s:
                i = s.index("<memory")
                i = s.rindex("\n", 0, i) + 1
                s = s[:i] + f'    <file disc="/{disk}" external="{ID6}/files/{disk}" resize="true" />{nl}' + s[i:]
            print(disk, hedef.stat().st_size)
    xml.write_bytes(s.encode("utf-8"))


if __name__ == "__main__":
    main()
