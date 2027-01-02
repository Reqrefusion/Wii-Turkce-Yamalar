#!/usr/bin/env python3
"""Wii Sports serisi ve Wii Fit Plus: Static local.carc içindeki İngilizce resim yazıları.

    python -X utf8 araclar/home_menu_resim.py [ID6 ...] [--onizle dosya.png]

HOME menüsü ile bowling, golf ve maç sonucu bildirimleri. Dokular Wii Sports Resort'takilerle bire bir
aynı olduğundan anahtarları oradan alınır. Strike ve Spare metin çevirisinde de aynı kaldığı için
değiştirilmez. Var olan yamalı dosya temel alınır. Yazı tipi: M PLUS Rounded 1c (OFL).
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

DEPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEPO / "araclar"))
import gorsel_metin as G  # noqa: E402

KAYNAK = ("RZTP01", "EN/Static/local.carc")
HEDEF = {"RZTP01": "EN/Static/local.carc", "RSPP01": "EN/SportsStatic/local.carc",
         "RHAP01": "EN/PartyStatic/local.carc", "RFPP01": "EN/HealthStatic/local.carc"}


def oyun(id6: str) -> Path:
    return next(p for p in DEPO.iterdir() if p.name.endswith(f"[{id6}]"))


FONT = str(oyun("RZTP01") / "varliklar/font/MPLUSRounded1c-ExtraBold.ttf")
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


def anahtarlar() -> dict:
    """Resort'un özgün dokuları: anahtar -> (numara, veri, w, h, biçim, palet)."""
    id6, disk = KAYNAK
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(id6, [f"+/files/{disk}"], Path(gecici))
        ozgun, _ = G.S.coz((kok / disk).read_bytes())
    gorulen, n, sonuc = set(), 0, {}
    for a, o, z, w, h, f, pl in G.dokular(ozgun):
        if a in gorulen or w < 64 or h < 24:
            continue
        gorulen.add(a)
        if n in HOME or n in SPOR:
            sonuc[a] = (n, ozgun[o:o + z], w, h, f, pl)
        n += 1
    return sonuc


def uygula(id6: str, kaynak: dict) -> list:
    disk = HEDEF[id6]
    yama = oyun(id6) / "yama/riivolution"
    hedef = yama / id6 / "files" / disk
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(id6, [f"+/files/{disk}"], Path(gecici))
        ham = (hedef if hedef.exists() else kok / disk).read_bytes()
    temel, paketle = G.S.coz(ham)
    duz, ciftler = bytearray(temel), []
    for a, (n, eski, w, h, f, pl) in kaynak.items():
        yer = duz.find(eski)
        if yer < 0:
            continue
        im = G.ac(eski, w, h, f, pl)
        kod = G.kodla(ciz(im, n), eski, f, pl, Image.new("L", im.size, 255))
        while yer >= 0:
            duz[yer:yer + len(eski)] = kod
            yer = duz.find(eski, yer + len(eski))
        ciftler.append((n, im, G.ac(kod, w, h, f, pl)))
    if not ciftler:
        return ciftler
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(paketle(bytes(duz)))
    assert G.S.coz(hedef.read_bytes())[0] == bytes(duz)
    xml = yama / f"{id6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    if f'disc="/{disk}"' not in s:
        i = s.rindex("\n", 0, s.index("</patch>")) + 1
        xml.write_bytes((s[:i] + f'    <file disc="/{disk}" external="{id6}/files/{disk}" />{nl}' + s[i:]).encode())
    return ciftler


def main() -> None:
    argv = sys.argv[1:]
    onizle = argv.pop(argv.index("--onizle") + 1) if "--onizle" in argv else None
    idler = [a for a in argv if a != "--onizle"] or list(HEDEF)
    kaynak = anahtarlar()
    for id6 in idler:
        ciftler = uygula(id6, kaynak)
        print(id6, len(ciftler), "doku yazıldı")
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
