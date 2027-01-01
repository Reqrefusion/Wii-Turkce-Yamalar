#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sınıf tanıtım ekranındaki resim yazılar (intro/*.cms): sınıf adları ve "Weapon".

TPL sırası: 0 Japonca, 1 İngilizce gölge (IA8), 2 İngilizce, 3 Almanca, 4 Fransızca,
5 İspanyolca, 6 İtalyanca, 7 İngilizce (PAL). 1, 2 ve 7 Türkçe çizilir; boyutlar aynı kalır.

    python -X utf8 araclar/sinif_adlari.py <çıkarılmış files dizini> [--onizleme dosya.png]
"""
import collections, csv, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

OYUN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OYUN.parent / "araclar"))
import strap_ortak as S  # noqa: E402
import gorsel_metin as G  # noqa: E402

CSV = OYUN / "ceviri" / "sinif_adlari.csv"
YAMA = OYUN / "yama" / "riivolution"
FONT, OLCEK = "C:/Windows/Fonts/georgiai.ttf", 4


def ciz(metin, w, h, boy, renk, golge, taban, sol=None):
    """Ortalanmış yazı ve 2 piksel sağ-alt gölge."""
    boy *= OLCEK
    while (f := ImageFont.truetype(FONT, boy)).getlength(metin) > (w - 6) * OLCEK:
        boy -= 1
    im = Image.new("RGBA", (w * OLCEK, h * OLCEK), golge[:3] + (0,))
    d = ImageDraw.Draw(im)
    x = (w * OLCEK - f.getlength(metin)) / 2 if sol is None else sol * OLCEK
    if golge != renk:
        d.text((x + 2 * OLCEK, (taban + 2) * OLCEK), metin, font=f, fill=golge, anchor="ls")
    d.text((x, taban * OLCEK), metin, font=f, fill=renk, anchor="ls")
    return im.resize((w, h), Image.LANCZOS)


def ia8(b, w, h, yeni=None):
    """IA8 karo sırası: çöz ya da kodla."""
    n, I, A = 0, Image.new("L", (w, h)), Image.new("L", (w, h))
    out = bytearray(len(b))
    pi, pa = (yeni.convert("L").load(), yeni.getchannel("A").load()) if yeni else (I.load(), A.load())
    for ty in range(0, h, 4):
        for tx in range(0, w, 4):
            for y in range(ty, ty + 4):
                for x in range(tx, tx + 4):
                    if x < w and y < h:
                        if yeni:
                            out[2 * n], out[2 * n + 1] = pa[x, y], pi[x, y]
                        else:
                            pa[x, y], pi[x, y] = b[2 * n], b[2 * n + 1]
                    n += 1
    return bytes(out) if yeni else Image.merge("RGBA", (I, I, I, A))


def boya(b, w, h, fmt, metin):
    eski = ia8(b, w, h) if fmt == 3 else G.ac(b, w, h, fmt, None).convert("RGBA")
    opak = [p for p in eski.get_flattened_data() if p[3] > 200]
    say = collections.Counter(opak).most_common()
    parlak = [c for c, _ in say if sum(c[:3]) > 300]
    renk = parlak[0] if parlak else say[0][0]
    koyu = [c for c, _ in say if sum(c[:3]) < 200]
    golge = koyu[0] if koyu else renk
    boy, taban = (36, 41) if h == 56 else (26, 28)  # punto ve taban çizgisi sabit
    sol = eski.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()[0] if metin == "Silah" else None  # yanında simge var
    yeni = ciz(metin, w, h, boy, renk, golge, taban, sol)
    if fmt == 3:
        return ia8(b, w, h, yeni), yeni
    return G.kodla(yeni, b, fmt, None, Image.new("L", (w, h), 255)), yeni


def uret(kaynak):
    """{göreli yol: sıkıştırılmış bayt} ve önizleme görselleri."""
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        isler = [(f"intro/{r['dosya']}.cms", {1: r["tr"], 2: r["tr"], 7: r["tr"]}) for r in csv.DictReader(f)]
    isler += [(f"intro/{ad}.cms", {4: "Silah"}) for ad in ("intro", "intro_e")]
    cikti, onizleme = {}, []
    for rel, hedefler in isler:
        duz, paketle = S.coz((Path(kaynak) / rel).read_bytes())
        yeni = bytearray(duz)
        for i, (_, _, o, z) in enumerate(S.yapraklar(duz)):
            if i not in hedefler:
                continue
            w, h, fmt = S._gorsel_bilgisi(duz, o)
            yeni[o:o + z], gorsel = boya(duz[o:o + z], w, h, fmt, hedefler[i])
            if i != 7:
                onizleme.append(gorsel)
        cikti[rel] = paketle(bytes(yeni))
        assert S.coz(cikti[rel])[0] == bytes(yeni)
    return cikti, onizleme


def main():
    cikti, onizleme = uret(sys.argv[1])
    xml = YAMA / "RFEP01.xml"
    s = xml.read_bytes().decode("utf-8")
    nl, ek = "\r\n" if "\r\n" in s else "\n", ""
    for rel, b in cikti.items():
        hedef = YAMA / "RFEP01" / "files" / rel
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(b)
        if f'disc="/{rel}"' not in s:
            ek += f'    <file disc="/{rel}" external="RFEP01/files/{rel}" />{nl}'
    if ek:
        i = s.rfind("\n", 0, s.rindex("</patch>")) + 1
        xml.write_bytes((s[:i] + ek + s[i:]).encode("utf-8"))
    if "--onizleme" in sys.argv:
        sh = Image.new("RGB", (1500, 60 * ((len(onizleme) + 4) // 5)), (90, 40, 90))
        for i, im in enumerate(onizleme):
            sh.paste(im, (300 * (i % 5), 60 * (i // 5)), im)
        sh.save(sys.argv[sys.argv.index("--onizleme") + 1])
    print(f"{len(cikti)} dosya, {len(onizleme)} görsel")


if __name__ == "__main__":
    main()