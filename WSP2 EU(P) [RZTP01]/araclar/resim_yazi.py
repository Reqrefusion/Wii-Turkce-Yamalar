#!/usr/bin/env python3
"""Wii Sports Resort: EN/Static/local.carc içindeki İngilizce resim yazıları.

    python -X utf8 resim_yazi.py [--onizle dosya.png]

HOME menüsü ile bowling, golf ve maç sonucu bildirimleri. Strike ve Spare metin çevirisinde de
aynı kaldığı için değiştirilmez. Yazı tipi: varliklar/font/MPLUSRounded1c-ExtraBold.ttf (OFL).
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OYUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OYUN.parent / "araclar"))
import gorsel_metin as G  # noqa: E402

ID6 = "RZTP01"
DISK = "EN/Static/local.carc"
FONT = str(OYUN / "varliklar/font/MPLUSRounded1c-ExtraBold.ttf")
HOME = {12: "Kapat", 13: "Wii Menüsü", 14: "Sıfırla", 15: "Wii Kumandası Ayarları",
        16: "Kumanda Ayarlarını Kapat", 17: "Evet", 18: "Hayır", 19: "Açık", 20: "Kapalı", 21: "Yeniden Bağlan",
        22: "Ses", 23: "Titreşim", 24: "Bağlantı", 25: "HOME Menüsü"}
SPOR = {39: "KAYBETTİN", 40: "Berabere", 42: "KAZANDIN", 46: "Delikte!", 47: "Güzel Delik",
        48: "Güzel Delik", 49: "Güzel Atış", 50: "Güzel Atış"}


def yazi(metin: str, boy: int) -> Image.Image:
    """Beyaz yazının alfa maskesi (4 kat çizilip küçültülür)."""
    f = ImageFont.truetype(FONT, boy * 4)
    kutu = f.getbbox(metin)
    m = Image.new("L", (kutu[2] - kutu[0] + 8, kutu[3] - kutu[1] + 8))
    ImageDraw.Draw(m).text((4 - kutu[0], 4 - kutu[1]), metin, font=f, fill=255)
    m = m.crop(m.getbbox())
    return m.resize((max(1, m.width // 4), max(1, m.height // 4)), Image.LANCZOS)


def ciz(im: Image.Image, n: int) -> Image.Image:
    metin = HOME.get(n) or SPOR[n]
    a = im.getchannel("A")
    ters = a.getpixel((0, 0)) > 128  # zemin dolu, harfler oyuk/koyu
    if ters and a.getextrema()[0] < 128:
        harf = a.point(lambda v: 255 - v)
    elif ters:
        harf = im.convert("L").point(lambda v: 255 if v < 200 else 0)
    else:
        harf = a
    kutu = harf.point(lambda v: 255 if v > 90 else 0).getbbox()
    yuk = kutu[3] - kutu[1]
    if n in HOME:  # satır yüksekliği özgün harf boyundan, genişlik dokuya kadar
        boy = 28 if im.height >= 40 else 22
        m = yazi(metin, boy)
        en = min(m.width, im.width - 4)
        if m.width > en:
            m = m.resize((en, m.height), Image.LANCZOS)
    else:
        m = yazi(metin, round(yuk * 1.05))
        m = m.resize((min(im.width - 2, max(kutu[2] - kutu[0], m.width * 3 // 4)), min(yuk, m.height)),
                     Image.LANCZOS)
    sol = max(0, min(im.width - m.width, (kutu[0] + kutu[2] - m.width) // 2))
    tepe = max(0, min(im.height - m.height, (kutu[1] + kutu[3] - m.height) // 2))
    tam = Image.new("L", im.size)
    tam.paste(m, (sol, tepe))
    if n in (48, 50):  # parlama katmanı: kalın biçim
        tam = tam.filter(ImageFilter.MaxFilter(7))
    if ters and a.getextrema()[0] < 128:  # alfa maskesi ters
        yeni = Image.new("RGBA", im.size, (255, 255, 255, 255))
        yeni.putalpha(tam.point(lambda v: 255 - v))
    elif ters:  # beyaz zemine renkli yazı
        renk = next(c for c in im.convert("RGB").getdata() if sum(c) < 450)
        yeni = Image.new("RGBA", im.size, (255, 255, 255, 255))
        yeni.paste(Image.new("RGBA", im.size, renk + (255,)), (0, 0), tam)
    else:
        yeni = Image.new("RGBA", im.size, (255, 255, 255, 0))
        yeni.putalpha(tam)
    return yeni


def main() -> None:
    onizle = sys.argv[sys.argv.index("--onizle") + 1] if "--onizle" in sys.argv else None
    yama = OYUN / "yama/riivolution"
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(ID6, [f"+/files/{DISK}"], Path(gecici))
        ozgun, paketle = G.S.coz((kok / DISK).read_bytes())
        duz = bytearray(ozgun)
        gorulen, n, ciftler = set(), 0, []
        for a, o, z, w, h, f, pl in G.dokular(ozgun):
            if a in gorulen or w < 64 or h < 24:
                continue
            gorulen.add(a)
            if n in HOME or n in SPOR:
                eski = ozgun[o:o + z]
                im = G.ac(eski, w, h, f, pl)
                kod = G.kodla(ciz(im, n), eski, f, pl, Image.new("L", im.size, 255))
                yer = duz.find(eski)
                while yer >= 0:
                    duz[yer:yer + z] = kod
                    yer = duz.find(eski, yer + z)
                ciftler.append((n, im, G.ac(kod, w, h, f, pl)))
            n += 1
    hedef = yama / ID6 / "files" / DISK
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(paketle(bytes(duz)))
    assert G.S.coz(hedef.read_bytes())[0] == bytes(duz)
    xml = yama / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    if f'disc="/{DISK}"' not in s:
        i = s.rindex("\n", 0, s.index("</patch>")) + 1
        xml.write_bytes((s[:i] + f'    <file disc="/{DISK}" external="{ID6}/files/{DISK}" />{nl}' + s[i:]).encode())
    print(len(ciftler), "doku yazıldı")
    if onizle:
        s = Image.new("RGB", (1200, 1400), (90, 70, 110))
        x = y = sat = 0
        for n, once, sonra in ciftler:
            en, boy = once.width * 2 + 16, once.height + 16
            if x + en > 1200:
                x, y, sat = 0, y + sat, 0
            ImageDraw.Draw(s).text((x, y), str(n), fill=(255, 255, 0))
            s.paste(once, (x, y + 12), once)
            s.paste(sonra, (x + once.width + 6, y + 12), sonra)
            x, sat = x + en, max(sat, boy)
        s.crop((0, 0, 1200, y + sat + 4)).save(onizle)


if __name__ == "__main__":
    main()
