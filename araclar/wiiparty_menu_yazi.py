#!/usr/bin/env python3
"""Wii Party menü adı şeritlerini oyunun kendi (Türkçe harfli) yazı tipiyle dizer.

Çıktı gorsel_resim/wiiparty_*.png; gorsel_metin.json bunları "resim" kaydıyla dokuya yazar.
Adlar yamadaki mess.bin'de kullanılan Türkçe adlarla aynıdır.
"""
import struct
from pathlib import Path

from PIL import Image, ImageFilter

import brfnt_tr as B
import strap_ortak as S

ARAC = Path(__file__).resolve().parent
PEMBE, BEYAZ, GOLGE = (250, 20, 146), (255, 255, 255), (90, 90, 90)

# (üst, alt, metin): özgün şeritteki satır bantları
SERITLER = {
    "wiiparty_mod": (240, 400, [
        (11, 38, "Serbest Oyun"), (59, 70, "-"), (91, 118, "Mücadele"), (134, 158, "Kapışma"),
        (171, 195, "Tek Oyuncu"), (219, 230, "-"), (259, 270, "-"), (299, 310, "-"),
        (339, 350, "-"), (379, 390, "-")]),
    "wiiparty_mod5": (216, 400, [
        (8, 39, "Sıralamalar"), (52, 75, "Arkadaşlık Testi"), (81, 120, "Denge Teknesi\nİkiye Katlama"),
        (122, 160, "Denge Teknesi\nZamana Karşı"), (167, 194, "Tek Oyuncu"), (207, 238, "Mücadele"),
        (247, 278, "Mini Oyunlar")]),
    "wiiparty_kural": (216, 800, [
        (a, b, m) for (a, b), m in zip(
            [(12, 36), (51, 78), (94, 118), (131, 155), (171, 195), (214, 238), (254, 281), (294, 321),
             (339, 350), (371, 395), (411, 438), (454, 478), (491, 515), (531, 557), (571, 595),
             (612, 639), (652, 679), (691, 715), (731, 758), (771, 798)],
            ["Oyun Adası", "Çark Yarışı", "Dünya Turu", "Mii Eşleştirme", "Denge Teknesi",
             "Arkadaşlık Testi", "Kart Eşleştirme", "Arkadaş Yarışması", "-", "Saatli Bomba",
             "Sıralamalar", "Kelime Bombası", "Hayvan Bulmaca", "Hızlı Kart Kapma", "Sakla ve Bul",
             "Bingo", "Bingo", "Ters Kurallar", "Öneriler", "Mini Oyunlar"])]),
}


def satir_maskesi(f: B.Font, metin: str) -> Image.Image:
    cikti = Image.new("L", (len(metin) * f.cw + 8, f.ch))
    x = 2
    for c in metin:
        g = f.cmap[ord(c)]
        sol, _, ilerle = struct.unpack_from(">bBb", f.f, f.cwdh_veri + 3 * g)
        harf = Image.new("L", (f.cw, f.ch))
        harf.putdata([v * 17 for satir in f.matris(g) for v in satir])
        cikti.paste(255, (x + sol, 0), harf)
        x += ilerle
    return cikti.crop((0, 0, x + 2, f.ch))


def yazi(f: B.Font, metin: str, en: int, boy: int) -> Image.Image:
    """Beyaz çerçeveli, alttan gölgeli pembe yazı; en×boy içine sığar (4 kat çizilip küçültülür)."""
    satirlar = [satir_maskesi(f, s) for s in metin.split("\n")]
    referans = satir_maskesi(f, "Hg").getbbox()  # her satırda aynı harf boyu
    ust = min([referans[1]] + [m.getbbox()[1] for m in satirlar])
    alt = max([referans[3]] + [m.getbbox()[3] for m in satirlar])
    adim = int((alt - ust) * 0.92)
    maske = Image.new("L", (max(m.width for m in satirlar), adim * (len(satirlar) - 1) + alt - ust))
    for n, m in enumerate(satirlar):
        maske.paste(255, ((maske.width - m.width) // 2, n * adim), m.crop((0, ust, m.width, alt)))
    x0, _, x1, _ = maske.getbbox()
    maske = maske.crop((x0, 0, x1, maske.height))
    k = 4
    cerceve, golge = 2 * k + 2, 3 * k
    hedef_boy = boy * k - 2 * cerceve - golge
    olcek = hedef_boy / maske.height
    genislik = min(int(maske.width * olcek), en * k - 2 * cerceve - 2 * k)
    maske = maske.resize((genislik, hedef_boy), Image.LANCZOS)
    tuval = Image.new("L", (genislik + 2 * cerceve, boy * k))
    tuval.paste(maske, (cerceve, cerceve))
    dolgu = tuval.filter(ImageFilter.MaxFilter(5))  # özgün harfler daha kalın
    dis = dolgu.filter(ImageFilter.MaxFilter(2 * cerceve - 3))
    sonuc = Image.new("RGBA", tuval.size, GOLGE + (0,))
    golge_maske = Image.new("L", tuval.size)
    golge_maske.paste(dis, (0, golge))
    sonuc.paste(GOLGE + (255,), (0, 0), golge_maske)
    sonuc.paste(BEYAZ + (255,), (0, 0), dis)
    sonuc.paste(PEMBE + (255,), (0, 0), dolgu)
    return sonuc.resize((tuval.width // k, boy), Image.LANCZOS)


def uret() -> None:
    arsiv = S.oyun_klasoru("SUPP01") / "yama/riivolution/SUPP01/files/system/window/text_box.arc.lz"
    f = B.Font(S.coz(arsiv.read_bytes())[0])
    for ad, (en, boy, satirlar) in SERITLER.items():
        serit = Image.new("RGBA", (en, boy), BEYAZ + (0,))
        for a, b, metin in satirlar:
            if metin == "-":
                p = yazi(f, "-", en, 14).resize((12, 10), Image.LANCZOS)
            else:
                p = yazi(f, metin, en, b - a + 3)
            serit.alpha_composite(p, ((en - p.width) // 2, max(0, min(boy - p.height, (a + b - p.height) // 2))))
        serit.save(ARAC / "gorsel_resim" / f"{ad}.png")


if __name__ == "__main__":
    uret()
