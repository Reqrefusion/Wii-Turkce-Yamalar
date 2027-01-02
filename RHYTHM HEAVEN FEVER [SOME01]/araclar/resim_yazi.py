#!/usr/bin/env python3
"""Rhythm Heaven Fever: yerleşim (brlyt) arşivlerindeki İngilizce resim yazılarını Türkçe çizer.

    python -X utf8 resim_yazi.py [--onizle dosya.png]

Özel çizim mini oyun logoları (benzer yazı tipi olmadığından) değiştirilmez.
Adlar metin çevirisiyle (ceviri/msbt/SOME01.csv) aynıdır.
Yazı tipleri: varliklar/font/ (Russo One, M PLUS 1p; OFL).
"""
from __future__ import annotations

import math
import random
import sys
import tempfile
from collections import Counter
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OYUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OYUN.parent / "araclar"))
import gorsel_metin as G  # noqa: E402

ID6 = "SOME01"
YAMA = OYUN / "yama/riivolution"
R = str(OYUN / "varliklar/font/RussoOne-Regular.ttf")
M = str(OYUN / "varliklar/font/MPLUS1p-ExtraBold.ttf")
K = 4
BEYAZ, SIYAH = (255, 255, 255), (0, 0, 0)


def yazi(metin, font, boy, dolgu=BEYAZ, cizgiler=(), egim=0.0, gecis=None, puruz=False) -> Image.Image:
    """Ortalanmış yazı. cizgiler: dıştan içe (renk, kalınlık)."""
    f = ImageFont.truetype(font, max(8, round(boy * K)))
    satirlar = metin.split("\n")
    dis = sum(k for _, k in cizgiler) * K
    adim = round(boy * K * 1.18)
    en = round(max(f.getlength(s) for s in satirlar)) + 2 * dis + 4 * K
    yuk = adim * len(satirlar) + round(boy * K * .6) + 2 * dis

    def maske(kalin):
        m = Image.new("L", (en, yuk))
        d = ImageDraw.Draw(m)
        for i, s in enumerate(satirlar):
            d.text((en / 2, dis + round(boy * K) + i * adim), s, font=f, fill=255, anchor="ms",
                   stroke_width=kalin, stroke_fill=255)
        if puruz:  # pastel boya kenarı
            rnd = random.Random(7)
            gur = Image.new("L", (en // 6 + 1, yuk // 6 + 1))
            gur.putdata([rnd.randrange(256) for _ in range(gur.width * gur.height)])
            gur = gur.resize((en, yuk), Image.BILINEAR)
            m = ImageChops.lighter(ImageChops.multiply(m.filter(ImageFilter.MaxFilter(9)), gur.point(
                lambda v: 255 if v > 150 else 0)), m.filter(ImageFilter.MinFilter(3)))
        return m

    im = Image.new("RGBA", (en, yuk), (cizgiler[0][0] if cizgiler else dolgu) + (0,))
    kalan = dis
    for renk, k in cizgiler:
        im.paste(Image.new("RGBA", im.size, renk + (255,)), (0, 0), maske(kalan))
        kalan -= k * K
    govde = Image.new("RGBA", im.size, dolgu + (255,))
    ic = maske(0)
    if gecis:
        kutu = ic.getbbox()
        d = ImageDraw.Draw(govde)
        for y in range(kutu[1], kutu[3]):
            t = (y - kutu[1]) / (kutu[3] - kutu[1])
            d.line((0, y, en, y), fill=tuple(round(a + (b - a) * t) for a, b in zip(*gecis)) + (255,))
    im.paste(govde, (0, 0), ic)
    if egim:
        ek = round(yuk * egim)
        im = im.transform((en + ek, yuk), Image.AFFINE, (1, egim, -ek, 0, 1, 0), Image.BICUBIC)
    im = im.crop(im.getchannel("A").getbbox())
    return im.resize((max(1, round(im.width / K)), max(1, round(im.height / K))), Image.LANCZOS)


def sigdir(en, yuk, metin, font, boy, **k) -> Image.Image:
    while True:
        y = yazi(metin, font, boy, **k)
        if (y.width <= en * 1.18 and y.height <= yuk) or boy <= 7:
            break
        boy -= .5
    return y.resize((en, y.height), Image.LANCZOS) if y.width > en else y


def koy(zemin: Image.Image, y: Image.Image, cx: float, cy: float) -> None:
    sol = min(max(0, round(cx - y.width / 2)), zemin.width - y.width)
    tepe = min(max(0, round(cy - y.height / 2)), zemin.height - y.height)
    zemin.alpha_composite(y, (sol, tepe))


def saydam(im, metin, font=R, **k) -> Image.Image:
    """Saydam zeminli yazı: özgün yazı kutusunun yerine, aynı boyda."""
    kutu = im.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox()
    satir = metin.count("\n") + 1
    boy = (kutu[3] - kutu[1]) / satir * k.pop("oran", 1.12)
    y = sigdir(im.width - 2, min(im.height, kutu[3] - kutu[1] + 8), metin, font, boy, **k)
    renk = k.get("cizgiler", ((k.get("dolgu", BEYAZ), 0),))[0][0]
    yeni = Image.new("RGBA", im.size, renk + (0,))
    koy(yeni, y, (kutu[0] + kutu[2]) / 2, (kutu[1] + kutu[3]) / 2)
    return yeni


def zeminli(im, metin, kutu, font=R, boy=None, sil=90, sutun=False, **k) -> Image.Image:
    """Düz zemindeki yazıyı satır rengiyle doldurup kutunun ortasına yenisini yazar (kutu: piksel)."""
    x0, y0, x1, y1 = kutu
    px, yeni = im.load(), im.copy()
    sp = yeni.load()
    for y in range(y0, y1):
        # zemin: kutunun sol kenarı (düz zeminde orta satırdan, geçişli zeminde her satırdan)
        zemin = px[x0, y if sutun else (y0 + y1) // 2]
        for x in range(x0, x1):
            if sum(abs(a - b) for a, b in zip(px[x, y], zemin)) > sil // 3:
                sp[x, y] = zemin
    if metin:
        y = sigdir(x1 - x0, y1 - y0 + 4, metin, font, boy or (y1 - y0) * .8, **k)
        koy(yeni, y, (x0 + x1) / 2, (y0 + y1) / 2)
    return yeni


def hedef_dikey(im) -> Image.Image:
    yeni = Image.new("RGBA", im.size, (0, 0, 0, 255))
    for metin, cx in (("Hedef:", 13), ("Kusursuz!", im.width - 13)):
        y = sigdir(im.height - 4, 22, metin, R, 14).rotate(90, expand=True)
        koy(yeni, y, cx, im.height / 2)
    return yeni


def kurdele(im) -> Image.Image:
    """Nal biçimli kurdelede yay üstündeki PERFECT yazısı."""
    w, h = im.size
    px, yeni = im.load(), im.copy()
    sp = yeni.load()
    cx, cy, yari = w / 2, 73, 57.2  # halka merkezi ve şerit ortası
    dolgu = Counter(px[x, y] for y in range(h // 3) for x in range(w)
                    if px[x, y][3] == 255 and px[x, y][0] > 200).most_common(1)[0][0]
    for y in range(h):
        for x in range(w):
            uzak = math.hypot(x - cx, y - cy)
            if 50.5 <= uzak <= 64 and y < cy and abs(math.atan2(x - cx, cy - y)) < 1.05:
                sp[x, y] = dolgu
    metin = "KUSURSUZ"
    f = ImageFont.truetype(R, 12 * K)
    toplam = sum(f.getlength(c) + K for c in metin)
    aci = -toplam / 2
    for c in metin:
        en = f.getlength(c) + K
        t = (aci + en / 2) / (yari * K)
        aci += en
        harf = Image.new("RGBA", (24 * K, 24 * K), (80, 0, 0, 0))
        ImageDraw.Draw(harf).text((12 * K, 12 * K), c, font=f, fill=(80, 0, 0, 255), anchor="mm")
        harf = harf.rotate(-math.degrees(t), resample=Image.BICUBIC).resize((24, 24), Image.LANCZOS)
        yeni.alpha_composite(harf, (round(cx + yari * math.sin(t)) - 12, round(cy - yari * math.cos(t)) - 12))
    return yeni


def levha(im) -> Image.Image:
    """Board Meeting kapı levhası."""
    w, h = im.size
    return zeminli(im, "Kurul Toplantısı", (int(w * .235), int(h * .33), int(w * .765), int(h * .62)),
                   font=str(Path("C:/Windows/Fonts/timesbd.ttf")), boy=44, dolgu=(20, 20, 20), sutun=True, sil=60)


def tam(oran=(0, 0, 1, 1)):
    return lambda im: (int(oran[0] * im.width), int(oran[1] * im.height),
                       int(oran[2] * im.width), int(oran[3] * im.height))


def _hap(metin, oran, **k):
    return lambda im: zeminli(im, metin, tam(oran)(im), **k)


def _s(metin, **k):
    return lambda im: saydam(im, metin, **k)


SC = ((SIYAH, 3),)
TEKRAR = _s("Tekrar Dene", cizgiler=((BEYAZ, 3),), dolgu=(40, 60, 230), puruz=True)
HARIKA = {"egim": .25, "oran": 1.0}
CIZIM = {
    0: _s("Ekstra Oyunlar"), 1: _s("— İki Oyunculu Sonsuz Oyunlar —"), 2: _s("Sonsuz Oyunlar"),
    9: _s("— Ritim Oyuncakları —"), 12: _s("Bir Şeyler Oku"), 14: _s("Müzik Dinle"),
    21: _s("Mola", cizgiler=SC),
    23: _hap("Madalya", (.04, .12, .6, .88), dolgu=SIYAH), 24: _hap("Akış", (.14, .12, .7, .88), dolgu=SIYAH),
    25: _s("YENİ OYUN", cizgiler=(((40, 30, 50), 2),)), 26: _s("Başla", font=M),
    27: lambda im: zeminli(zeminli(im, "Akış", (66, 20, 135, 50), dolgu=SIYAH), "Madalya", (185, 20, 282, 50),
                           dolgu=SIYAH),
    28: _hap("İkili Madalya", (.1, .2, .9, .8), dolgu=SIYAH),
    29: _s("YENİ!", cizgiler=((SIYAH, 2),)),
    31: _s("Harika", cizgiler=((BEYAZ, 2), (SIYAH, 2)), dolgu=BEYAZ, **HARIKA),
    32: _s("İYİ", cizgiler=((BEYAZ, 2), (SIYAH, 2))),
    33: hedef_dikey,
    36: _s("...ama yine de...", font=M),
    37: _hap("Gayet iyiydin!\nDenemeye devam!", (.07, .3, .93, .74), font=M, boy=20, sil=40),
    38: _s("Harika", cizgiler=((BEYAZ, 0),), dolgu=(255, 170, 170), gecis=((255, 200, 200), (240, 0, 0)), **HARIKA),
    39: _s("Harika", cizgiler=((BEYAZ, 4),), **HARIKA),
    40: _hap("Madalya kazandın!", (.06, .16, .94, .84), dolgu=(120, 30, 0), cizgiler=(((255, 240, 170), 1),), sutun=True),
    42: TEKRAR, 43: TEKRAR,
    44: _s("İYİ", cizgiler=((BEYAZ, 8), ((0, 120, 40), 3)), dolgu=(0, 224, 90), oran=.8),
    46: _hap("İkili Madalya kazandın!", (.04, .16, .96, .84), dolgu=(120, 30, 0),
             cizgiler=(((255, 240, 170), 1),), sutun=True),
    52: _s("Tebrikler! Kusursuz yaptın!", font=M, cizgiler=(((50, 50, 50), 2),), oran=.9),
    53: kurdele,
    65: _hap("Gösteri Maçı", (.08, .3, .92, .72), dolgu=(92, 65, 104), sil=110),
    82: _s("Günün Avı"), 95: _s("Figür Dövüşçüsü", cizgiler=SC),
    122: _s("Vida Robot Fabrikası", cizgiler=SC), 124: _s("Vida Robot Fabrikası", cizgiler=SC),
    126: levha,
}


def dokular(kok: Path):
    """Sayfa numarası rh_say sıralamasıyla aynıdır: ada göre dosyalar, tekil yatay dokular."""
    gorulen, n = set(), 0
    for p in sorted(kok.rglob("*.szs")):
        if "cellanim" in p.name:
            continue
        d, _ = G.S.coz(p.read_bytes())
        for a, o, z, w, h, f, pl in G.dokular(d):
            if a not in gorulen and w >= 32 and 12 <= h <= 400 and w >= h * 1.3:
                gorulen.add(a)
                yield n, a, p, d[o:o + z], w, h, f, pl
                n += 1


def main() -> None:
    onizle = sys.argv[sys.argv.index("--onizle") + 1] if "--onizle" in sys.argv else None
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(ID6, ["+/files/EN/content2/"], Path(gecici))
        yeni, ciftler = {}, []
        for n, a, p, veri, w, h, f, pl in dokular(kok):
            if n not in CIZIM:
                continue
            im = G.ac(veri, w, h, f, pl)
            son = CIZIM[n](im)
            fark = ImageChops.difference(im, son).split()
            maske = fark[0]
            for k in fark[1:]:
                maske = ImageChops.lighter(maske, k)
            kod = G.kodla(son, veri, f, pl, maske.point(lambda v: 255 if v > 6 else 0))
            yeni[veri] = kod
            ciftler.append((n, im, G.ac(kod, w, h, f, pl)))
        yazilan = []
        for p in sorted(kok.rglob("*.szs")):
            if "cellanim" in p.name:
                continue
            ozgun, paketle = G.S.coz(p.read_bytes())
            if not any(v in ozgun for v in yeni):
                continue
            rel = p.relative_to(kok).as_posix()
            hedef = YAMA / ID6 / "files" / rel
            if hedef.is_file():
                duz, paketle = G.S.coz(hedef.read_bytes())
            else:
                duz = ozgun
            duz = bytearray(duz)
            for eski, kod in yeni.items():
                yer = duz.find(eski)
                while yer >= 0:
                    duz[yer:yer + len(eski)] = kod
                    yer = duz.find(eski, yer + len(eski))
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(paketle(bytes(duz)))
            assert G.S.coz(hedef.read_bytes())[0] == bytes(duz), rel
            yazilan.append(rel)
    xml = YAMA / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    ekle = "".join(f'    <file disc="/{r}" external="{ID6}/files/{r}" />{nl}'
                   for r in yazilan if f'disc="/{r}"' not in s)
    i = s.rindex("\n", 0, s.index("</patch>")) + 1
    xml.write_bytes((s[:i] + ekle + s[i:]).encode("utf-8"))
    print(len(yeni), "doku,", len(yazilan), "arşiv,", ekle.count("<file"), "yeni XML satırı")
    if onizle:
        s = Image.new("RGB", (1500, 2400), (90, 70, 110))
        x = y = sat = 0
        for n, once, sonra in ciftler:
            en, boy = once.width * 2 + 20, once.height + 16
            if x + en > 1500:
                x, y, sat = 0, y + sat, 0
            ImageDraw.Draw(s).text((x, y), str(n), fill=(255, 255, 0))
            s.paste(once, (x, y + 12), once)
            s.paste(sonra, (x + once.width + 6, y + 12), sonra)
            x, sat = x + en, max(sat, boy)
        s.crop((0, 0, 1500, y + sat + 4)).save(onizle)


if __name__ == "__main__":
    main()
