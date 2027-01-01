#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ara video altyazıları (Movie/Caption/e_s*.cms): her satır TPL içinde bir IA4 resimdir.

ceviri/altyazi.csv'deki Türkçe satırlar yeniden çizilir; doku genişliği yazıya göre
ayarlanır, yükseklik ve TPL başlığının geri kalanı aynı kalır.

    python -X utf8 araclar/altyazi.py <çıkarılmış files dizini> [--onizleme dosya.png]
"""
import csv, struct, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OYUN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OYUN.parent / "araclar"))
import strap_ortak as S  # noqa: E402

CSV = OYUN / "ceviri" / "altyazi.csv"
XML = OYUN / "yama" / "riivolution" / "RFEP01.xml"
CIKTI = OYUN / "yama" / "riivolution" / "RFEP01" / "files" / "Movie" / "Caption"
FONT, OLCEK, AZAMI = "C:/Windows/Fonts/arial.ttf", 4, 608


def coz(b, w, h):
    I, A = Image.new("L", (w, h)), Image.new("L", (w, h))
    pi, pa, n = I.load(), A.load(), 0
    for ty in range(0, h, 4):
        for tx in range(0, w, 8):
            for y in range(ty, ty + 4):
                for x in range(tx, tx + 8):
                    if x < w and y < h:
                        pi[x, y], pa[x, y] = (b[n] & 15) * 17, (b[n] >> 4) * 17
                    n += 1
    return I, A


def kodla(I, A):
    w, h = I.size
    pi, pa = I.load(), A.load()
    out = bytearray()
    for ty in range(0, h, 4):
        for tx in range(0, w, 8):
            for y in range(ty, ty + 4):
                for x in range(tx, tx + 8):
                    v, a = (pi[x, y], pa[x, y]) if x < w and y < h else (0, 0)
                    out.append((a * 15 + 127) // 255 << 4 | (v * 15 + 127) // 255)
    return bytes(out)


def ciz(metin, h):
    """(genişlik, parlaklık, alfa): beyaz dolgu, siyah dış çizgi; taban çizgisi özgününki."""
    f = ImageFont.truetype(FONT, 20 * OLCEK)
    gen = f.getlength(metin) / OLCEK
    w = min(AZAMI, (int(gen) + 12 + 7) // 8 * 8)
    genis = max(w * OLCEK, int(f.getlength(metin)) + 12 * OLCEK)
    dolgu = Image.new("L", (genis, h * OLCEK))
    ImageDraw.Draw(dolgu).text((5 * OLCEK, 22 * OLCEK), metin, font=f, fill=255, anchor="ls")
    cizgi = Image.new("L", dolgu.size)
    ImageDraw.Draw(cizgi).text((5 * OLCEK, 22 * OLCEK), metin, font=f, fill=255, anchor="ls",
                               stroke_width=2 * OLCEK, stroke_fill=255)
    return w, dolgu.resize((w, h), Image.LANCZOS), cizgi.resize((w, h), Image.LANCZOS)


def tpl_yaz(d, satirlar):
    n, tablo = struct.unpack_from(">II", d, 4)
    if n != len(satirlar):
        raise ValueError(f"satır sayısı tutmuyor: {n} doku, {len(satirlar)} çeviri")
    basliklar = [struct.unpack_from(">I", d, tablo + 8 * i)[0] for i in range(n)]
    yeni = bytearray(d[:min(struct.unpack_from(">I", d, o + 8)[0] for o in basliklar)])
    onizleme = []
    for o, metin in zip(basliklar, satirlar):
        h, w, fmt, veri = struct.unpack_from(">HHII", d, o)
        if fmt != 2:
            raise ValueError("IA4 bekleniyordu")
        yw, I, A = ciz(metin, h)
        struct.pack_into(">H", yeni, o + 2, yw)
        struct.pack_into(">I", yeni, o + 8, len(yeni))
        yeni += kodla(I, A)
        yeni += bytes(-len(yeni) % 32)
        onizleme.append((I, A))
    return bytes(yeni), onizleme


def uret(kaynak):
    """{dosya adı: sıkıştırılmış bayt} ve önizleme çiftleri."""
    satir = {}
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            satir.setdefault(r["dosya"], []).append(r["tr"])
    cikti, onizleme = {}, []
    for ad, satirlar in satir.items():
        duz, paketle = S.coz((Path(kaynak) / "Movie" / "Caption" / f"{ad}.cms").read_bytes())
        yeni, o = tpl_yaz(duz, satirlar)
        cikti[f"{ad}.cms"] = paketle(yeni)
        assert S.coz(cikti[f"{ad}.cms"])[0] == yeni
        onizleme += o
    return cikti, onizleme


def xml_ekle(adlar):
    s = XML.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    ek = "".join(f'    <file disc="/Movie/Caption/{a}" external="RFEP01/files/Movie/Caption/{a}" />{nl}'
                 for a in sorted(adlar) if f'disc="/Movie/Caption/{a}"' not in s)
    if ek:
        i = s.rindex("</patch>")
        i = s.rfind("\n", 0, i) + 1
        XML.write_bytes((s[:i] + ek + s[i:]).encode("utf-8"))


def main():
    cikti, onizleme = uret(sys.argv[1])
    CIKTI.mkdir(parents=True, exist_ok=True)
    for ad, b in cikti.items():
        (CIKTI / ad).write_bytes(b)
    xml_ekle(cikti)
    if "--onizleme" in sys.argv:
        sh = Image.new("RGB", (1300, 33 * ((len(onizleme) + 1) // 2)), (60, 70, 100))
        for i, (I, A) in enumerate(onizleme):
            sh.paste(Image.merge("RGB", (I, I, I)), (650 * (i % 2), 33 * (i // 2)), A)
        sh.save(sys.argv[sys.argv.index("--onizleme") + 1])
    print(f"{len(cikti)} altyazı dosyası, {len(onizleme)} satır, en geniş {max(I.width for I, _ in onizleme)}")


if __name__ == "__main__":
    main()