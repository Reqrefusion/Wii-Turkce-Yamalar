#!/usr/bin/env python3
"""Wario Land: env/English_EUR paketlerindeki İngilizce resim yazılarını Türkçe çizer.

    python -X utf8 resim_yazi.py [--onizle onek]

Kaynak paketler diskten seçilerek çıkarılır; yamada zaten olan paketin üstüne yazılır.
Bölüm adları oyunun metin çevirisindeki (dil_karsilastirma.csv) adlardır.
Yazı tipi: varliklar/font/MPLUSRounded1c-ExtraBold.ttf (OFL).
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OYUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OYUN / "araclar"))
sys.path.insert(0, str(OYUN.parent / "araclar"))
import bmg_gfac as B  # noqa: E402
import gorsel_metin as G  # noqa: E402

ID6 = "RWLP01"
YAMA = OYUN / "yama/riivolution"
FONT = str(OYUN / "varliklar/font/MPLUSRounded1c-ExtraBold.ttf")
K = 4
BEYAZ, SIYAH = (255, 255, 255), (0, 0, 0)

ADLAR = [
    "Tatlı Hazine'nin Güvertesi", "Tatlı Hazine'deki Oda", "Korsan Dükkânı", "Taş İşçiliği Şehri", "Köhne Piramit",
    "Fırlatma Rampası Labirenti", "Ürkütücü Mezar", "Guruldayan Vadi", "Dalgalı Sular", "Hurda Tren",
    "Rollanratl Savaşı", "Hot Roderick Yarışı", "Sıradan Ovalar", "Savan Vadisi", "Baş Döndüren Derinlikler",
    "Gizli Zirve", "Sakarlık Çölü", "Lav Lav Dağı", "Chortlebot Mücadelesi", "Pis Su Şelalesi",
    "Taş Diş Mağarası", "Hepsi Benim", "Parıltılı Kasaba", "Raydan Çıkan Ekspres", "Neon Şehir",
    "Scumflower Çarpışması", "Halatlı Orman", "Rüzgâr Kıran Körfezi", "Islak Bataklık Nehri", "Prizma Hapishanesi",
    "Taşkın Nehir", "Hava Masalı Kalesi", "Large Fry Kapışması", "Büyük Tepe Dağı", "Ürkütücü Mavi Deniz",
    "Kaygan Yamaçlar", "Uğursuz Malikâne", "Bambu Köyü", "Dondurucu Alanlar", "Dans Konağı", "Sarsıntı Kralı",
]
BUYUK = dict(zip(range(29, 70), ADLAR))
# Küçük kartlarda bazı adların iki görseli var (patron amblemli).
_KART_SIRA = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 11, 11, 12, 13, 14, 15, 16, 17, 18, 18, 19, 20, 21, 22, 23, 24,
              25, 25, 26, 27, 28, 29, 30, 31, 32, 32, 33, 34, 35, 36, 37, 38, 39, 40, 40]
KUCUK = {159 + i: ADLAR[j] for i, j in enumerate(_KART_SIRA)}

# Parlama dokuları (I4): yalnız beyaz biçim. no -> metin
PARLAK = {3: "Yükleniyor...", 12: "Hayır", 15: "Evet", 71: "Geçildi!", 80: "Kontroller", 83: "Vazgeç",
          86: "Tekrar Dene", 91: "Uyarı!", 95: "Gizli Harita", 98: "Yeni!", 102: "Görevler", 104: "Yeni Rekor!",
          107: "Para", 109: "Süre", 111: "Hazine", 116: "Bölüm Seç", 119: "Hazine Listesi", 125: "Medya Odası",
          128: "Bölge Seç", 130: "Korsan\nDükkânı", 132: "Ratl Harabeleri", 134: "Kıpır Kıpır Yaban",
          136: "Sallanan Dağlar", 138: "Kıpırdayan Orman", 140: "Titrek Kayalıklar", 142: "Sarsıntı Yelkenlisi",
          144: "Tatlı Hazine", 148: "Bölge", 150: "En Yüksek Puan", 152: "Hazine", 154: "Gizli Harita",
          156: "Görevler", 158: "Başla", 209: "Patron Amblemleri", 210: "Patron Amblemleri", 214: "Hazine",
          215: "Hazine", 226: "Wii Kumandasını yatay tutun.", 228: "② Düğmesine Bas!"}
# Düz zeminli dokular: no -> (metin, bölge (oran), seçenekler)
T = (0, 0, 1, 1)
HAP = (.07, .1, .93, .9)
IKON = (.2, 0, .99, 1)
DUZ = {
    2: ("Yükleniyor...", T), 4: ("Seç", IKON, "sol"), 5: ("Tamam", IKON, "sol"), 6: ("Geri", IKON, "sol"),
    7: ("Mola", IKON, "sol"), 8: ("Görevler", IKON, "sol"), 9: ("Devam", IKON, "sol"),
    10: ("Hayır", T), 11: ("Hayır", T), 13: ("Evet", T), 14: ("Evet", T),
    16: ("Kayıt 1", (.02, .02, .6, .155), "sol"), 17: ("Kayıt 2", (.02, .02, .6, .155), "sol"),
    18: ("Kayıt 3", (.02, .02, .6, .155), "sol"), 19: ("Kayıt 4", (.02, .02, .6, .155), "sol"),
    20: ("Kaydı\nSil", HAP), 21: ("Kaydı\nSil", HAP), 22: ("Kaydı\nSil", HAP),
    23: ("Kaydı\nKopyala", HAP), 24: ("Kaydı\nKopyala", HAP), 25: ("Kaydı\nKopyala", HAP),
    70: ("Geçildi!", T, "sol"), 78: ("Kontroller", T, "sol"), 79: ("Kontroller", T, "sol"),
    81: ("Vazgeç", T, "sol"), 82: ("Vazgeç", T, "sol"), 84: ("Tekrar Dene", T, "sol"), 85: ("Tekrar Dene", T, "sol"),
    89: ("Görevler", (.0, .05, .5, .75), "sol"), 90: ("Uyarı!", (.03, .05, .97, .95)),
    92: ("Davetsiz Misafir!", (.03, .05, .97, .95)), 93: ("En Yüksek Puan", (.02, .02, .6, .35), "sol"),
    94: ("Gizli Harita", T), 97: ("Yeni!", T), 101: ("Görevler", T, "sol"), 103: ("Yeni Rekor!", T),
    106: ("Para", T, "sol"), 108: ("Süre", T, "sol"), 110: ("Hazine", T, "sol"),
    114: ("Bölüm Seç", T, "sol"), 115: ("Bölüm Seç", T, "sol"), 117: ("Hazine Listesi", T, "sol"),
    118: ("Hazine Listesi", T, "sol"), 123: ("Medya Odası", T, "sol"), 124: ("Medya Odası", T, "sol"),
    126: ("Bölge Seç", T, "sol"), 127: ("Bölge Seç", T, "sol"), 129: ("Korsan\nDükkânı", T, "sol"),
    131: ("Ratl Harabeleri", T), 133: ("Kıpır Kıpır Yaban", T), 135: ("Sallanan Dağlar", T),
    137: ("Kıpırdayan Orman", T), 139: ("Titrek Kayalıklar", T), 141: ("Sarsıntı Yelkenlisi", T),
    143: ("Tatlı Hazine", T), 147: ("Bölge", T), 149: ("En Yüksek Puan", T), 151: ("Hazine", T),
    153: ("Gizli Harita", T), 155: ("Görevler", T), 157: ("Başla", T), 206: ("Patron Amblemleri", T),
    208: ("Patron Amblemleri", T), 211: ("Hazine", T), 213: ("Hazine", T), 216: ("Satın Al", HAP),
    217: ("Satın Al", HAP), 218: ("Satın Al", HAP), 219: ("İptal", HAP), 220: ("İptal", HAP), 221: ("İptal", HAP),
    222: ("Dükkândan Çık", (.17, 0, .97, 1), "sol"), 225: ("Wii Kumandasını yatay tutun.", T),
    227: ("② Düğmesine Bas!", T),
}


# no -> (dolgu, dış çizgi rengi, kalınlık): özgününden okunamayan renkler
RENK = {90: ((255, 196, 0), SIYAH, 3), 92: ((255, 196, 0), SIYAH, 3), 97: ((50, 220, 40), BEYAZ, 2),
        **{n: (SIYAH, SIYAH, 0) for n in [*range(20, 26), *range(216, 222), 225]}}


def yazi(metin: str, boy: float, dis: int, renk=BEYAZ, cerceve=SIYAH) -> Image.Image:
    """Çok satırlı, ortalanmış, dış çizgili yazı (K kat büyük çizilip küçültülür)."""
    font = ImageFont.truetype(FONT, max(8, round(boy * K)))
    satirlar = metin.split("\n")
    d = dis * K
    adim = round(boy * K * 1.12)
    en = round(max(font.getlength(s) for s in satirlar)) + 2 * d + 2 * K
    im = Image.new("RGBA", (en, adim * len(satirlar) + round(boy * K * .5) + 2 * d), cerceve + (0,))
    ciz = ImageDraw.Draw(im)
    for i, s in enumerate(satirlar):
        ciz.text((en / 2, d + round(boy * K) + i * adim), s, font=font, fill=renk + (255,), anchor="ms",
                 stroke_width=d, stroke_fill=cerceve + (255,))
    im = im.crop(im.getchannel("A").getbbox())
    return im.resize((max(1, round(im.width / K)), max(1, round(im.height / K))), Image.LANCZOS)


def sigan(metin, boy, dis, en, yuk, renk=BEYAZ, cerceve=SIYAH) -> Image.Image:
    while True:
        y = yazi(metin, boy, dis, renk, cerceve)
        if (y.width <= en * 1.2 and y.height <= yuk) or boy <= 8:
            break
        boy -= .5
    if y.width > en:
        y = y.resize((en, y.height), Image.LANCZOS)
    return y


def parlak(im: Image.Image, metin: str) -> Image.Image:
    kutu = im.getchannel("A").point(lambda v: 255 if v > 90 else 0).getbbox()
    satir = metin.count("\n") + 1
    boy = (kutu[3] - kutu[1]) / satir * 1.02
    y = sigan(metin, boy, 2, im.width, min(im.height, kutu[3] - kutu[1] + 6), cerceve=BEYAZ)
    sonuc = Image.new("RGBA", im.size, (255, 255, 255, 0))
    sol = min(max(0, round((kutu[0] + kutu[2] - y.width) / 2)), im.width - y.width)
    tepe = min(max(0, round((kutu[1] + kutu[3] - y.height) / 2)), im.height - y.height)
    sonuc.alpha_composite(y, (sol, tepe))
    return sonuc


def _uzak(a, b) -> int:
    return sum(abs(u - v) for u, v in zip(a[:3], b[:3]))


def duz(im: Image.Image, metin: str, oran, hiza: str = "orta", sabit=None) -> Image.Image:
    x0, y0 = round(oran[0] * im.width), round(oran[1] * im.height)
    x1, y1 = round(oran[2] * im.width), round(oran[3] * im.height)
    px = im.load()
    # satır zemini: bölge satırında en sık görülen renk kümesi
    zemin = []
    for y in range(y0, y1):
        say = {}
        for x in range(x0, x1):
            k = tuple(c >> 4 for c in px[x, y][:3])
            say.setdefault(k, []).append(px[x, y])
        zemin.append(max(say.values(), key=len)[0])
    # yazının baskın olduğu satırlarda komşu satırların zeminine dön
    genel = max(set(zemin), key=zemin.count)
    murekkep = [(x, y) for y in range(y0, y1) for x in range(x0, x1)
                if _uzak(px[x, y], zemin[y - y0]) > 90 and _uzak(px[x, y], genel) > 90]
    if not murekkep:
        raise ValueError(f"yazı bulunamadı: {metin}")
    kx0, ky0 = min(p[0] for p in murekkep), min(p[1] for p in murekkep)
    kx1, ky1 = max(p[0] for p in murekkep) + 1, max(p[1] for p in murekkep) + 1
    uzak = sorted((px[p] for p in murekkep), key=lambda c: -_uzak(c, genel))
    koyu = [c for c in (px[p] for p in murekkep) if sum(c[:3]) < 150]
    cizgili = len(koyu) > len(murekkep) * .2 and sum(genel[:3]) > 150
    if cizgili:  # renkli dolgu + koyu dış çizgi
        dolgu = [c for c in (px[p] for p in murekkep) if sum(c[:3]) >= 250]
        renk = sorted(dolgu or uzak)[len(dolgu or uzak) // 2][:3]
        cerceve, dis = SIYAH, 2
    else:
        renk = uzak[len(uzak) // 8][:3]
        cerceve, dis = renk, 0
    sonuc = im.copy()
    sp = sonuc.load()
    for y in range(max(y0, ky0 - 2), min(y1, ky1 + 2)):
        a, b = px[max(x0, kx0 - 3), y], px[min(x1 - 1, kx1 + 2), y]
        if _uzak(a, genel) > 90:
            a = genel
        if _uzak(b, genel) > 90:
            b = a
        for x in range(max(x0, kx0 - 2), min(x1, kx1 + 2)):
            t = (x - kx0 + 2) / max(1, kx1 - kx0 + 3)
            sp[x, y] = tuple(round(u + (v - u) * t) for u, v in zip(a, b))
    satir = metin.count("\n") + 1
    boy = (ky1 - ky0) / satir * (1.1 if satir > 1 else 1.16)
    if sabit:
        renk, cerceve, dis = sabit
    y = sigan(metin, boy, dis, x1 - x0 - 2, min(y1 - y0, ky1 - ky0 + 8), renk, cerceve)
    sol = kx0 if hiza == "sol" else round((kx0 + kx1 - y.width) / 2)
    sol = min(max(x0, sol), x1 - y.width)
    tepe = min(max(0, round((ky0 + ky1 - y.height) / 2)), im.height - y.height)
    sonuc.alpha_composite(y, (sol, tepe))
    return sonuc


def _harfler(harf: Image.Image, beyaz: Image.Image) -> Image.Image:
    """Yalnız harf boyutundaki beyaz parçaları tutar (bulut gibi geniş beyazlar silinmesin)."""
    w, h = harf.size
    hp, bp = harf.load(), beyaz.load()
    sonuc = Image.new("L", harf.size)
    sp, gorulen = sonuc.load(), set()
    for y in range(h):
        for x in range(w):
            if not hp[x, y] or (x, y) in gorulen:
                continue
            parca, sira = [], [(x, y)]
            gorulen.add((x, y))
            while sira:
                a, b = sira.pop()
                parca.append((a, b))
                for c, d in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)):
                    if 0 <= c < w and 0 <= d < h and (c, d) not in gorulen and bp[c, d]:
                        gorulen.add((c, d))
                        sira.append((c, d))
            en = max(a for a, _ in parca) - min(a for a, _ in parca)
            boy = max(b for _, b in parca) - min(b for _, b in parca)
            if en <= 60 and boy <= 34 and sum(1 for q in parca if hp[q]) > .6 * len(parca):
                for q in parca:
                    sp[q] = 255
    return sonuc


def kart(im: Image.Image, metin: str, buyuk: bool) -> Image.Image:
    """Resimli bölüm kartı: eski yazıyı zeminden doldurup yenisini yazar."""
    w, h = im.size
    bolge = (int(w * .18), 2, w - 2, int(h * .62)) if buyuk else (2, 2, w - 2, min(h - 2, 60))
    rgb = im.convert("RGB")
    beyaz = rgb.point(lambda v: 255 if v > 205 else 0).convert("L").point(lambda v: 255 if v > 250 else 0)
    koyu = rgb.convert("L").point(lambda v: 255 if v < 55 else 0).filter(ImageFilter.MaxFilter(7))
    secim = Image.new("L", im.size)
    ImageDraw.Draw(secim).rectangle(bolge, fill=255)
    harf = ImageChops.multiply(ImageChops.multiply(beyaz, koyu), secim)
    harf = _harfler(harf, beyaz)
    kutu = harf.getbbox()
    if not kutu:
        raise ValueError(f"kart yazısı bulunamadı: {metin}")
    maske = harf.filter(ImageFilter.MaxFilter(11))
    yeni = im.copy()
    px, mp = yeni.load(), maske.load()
    kalan = {(x, y) for y in range(h) for x in range(w) if mp[x, y]}
    while kalan:
        tur = {}
        for x, y in kalan:
            komsu = [px[a, b] for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                     if 0 <= a < w and 0 <= b < h and (a, b) not in kalan]
            if komsu:
                tur[x, y] = tuple(sum(c[i] for c in komsu) // len(komsu) for i in range(4))
        if not tur:
            break
        for p, c in tur.items():
            px[p] = c
        kalan -= set(tur)
    yumusak = yeni.filter(ImageFilter.GaussianBlur(2.2))
    yeni.paste(yumusak, (0, 0), maske)
    boy = 24 if buyuk else 23
    en = int(w * (.9 if buyuk else .94))
    if yazi(metin, boy, 3).width > en * 1.08 and " " in metin:
        s = metin.split(" ")
        i = min(range(1, len(s)), key=lambda i: max(len(" ".join(s[:i])), len(" ".join(s[i:]))))
        metin = " ".join(s[:i]) + "\n" + " ".join(s[i:])
    y = sigan(metin, boy, 3, en, h - 8)
    if buyuk:
        sag, tepe = min(w - 5, kutu[2] + 3), max(3, kutu[1] - 4)
        yeni.alpha_composite(y, (max(0, sag - y.width), min(tepe, h - y.height)))
    else:
        orta = (kutu[1] + kutu[3]) // 2
        yeni.alpha_composite(y, ((w - y.width) // 2, min(max(2, orta - y.height // 2), h - y.height)))
    return yeni


def cizim(n: int, im: Image.Image):
    if n in BUYUK:
        return kart(im, BUYUK[n], True)
    if n in KUCUK:
        return kart(im, KUCUK[n], False)
    if n in PARLAK:
        return parlak(im, PARLAK[n])
    if n in DUZ:
        metin, oran, *secenek = DUZ[n]
        hiza = secenek[0] if secenek else "orta"
        sabit = RENK.get(n)
        return duz(im, metin, oran, hiza, sabit)
    return None


def main() -> None:
    onizle = sys.argv[sys.argv.index("--onizle") + 1] if "--onizle" in sys.argv else None
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(ID6, ["+/files/env/English_EUR/"], Path(gecici))
        dosyalar = sorted(kok.rglob("*.gfa"))
        yeni_doku, gorulen, n, ciftler = {}, set(), 0, []
        for p in dosyalar:  # önce tüm tekil dokular numaralanır ve çizilir
            g = B.gfa_oku(p)
            for a, o, z, w, h, f, pl in G.dokular(g["dec"]):
                if a in gorulen or not (48 <= w <= 640 and 16 <= h <= 200 and w != h):
                    continue
                gorulen.add(a)
                im = G.ac(g["dec"][o:o + z], w, h, f, pl)
                yeni = cizim(n, im)
                if yeni is not None:
                    fark = ImageChops.difference(im, yeni).split()
                    maske = fark[0]
                    for k in fark[1:]:
                        maske = ImageChops.lighter(maske, k)
                    yeni_doku[a] = G.kodla(yeni, g["dec"][o:o + z], f, pl, maske.point(lambda v: 255 if v > 6 else 0))
                    ciftler.append((n, im, G.ac(yeni_doku[a], w, h, f, pl)))
                n += 1
        yazilan = []
        for p in dosyalar:
            g = B.gfa_oku(p)
            bulunan = [(o, z, a) for a, o, z, *_ in G.dokular(g["dec"]) if a in yeni_doku]
            if not bulunan:
                continue
            rel = p.relative_to(kok / "files" if (kok / "files").is_dir() else kok).as_posix()
            hedef = YAMA / ID6 / "files" / rel
            taban = B.gfa_oku(hedef) if hedef.is_file() else g
            dec = bytearray(taban["dec"])
            for o, z, a in bulunan:
                # yamadaki paket yeniden boyutlanmış olabilir: özgün doku baytları aranır
                eski = g["dec"][o:o + z]
                yer = dec.find(eski)
                if yer < 0:
                    print("atlandı (yamada zaten değişik):", rel, a[:8])
                    continue
                dec[yer:yer + z] = yeni_doku[a]
            veriler = {e["name"]: bytes(dec[e["rel"]:e["rel"] + e["size"]]) for e in taban["entries"]}
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(B.gfa_yaz(taban, veriler))
            assert B.gfa_oku(hedef)["dec"] == bytes(dec), rel
            yazilan.append(rel)
    xml = YAMA / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    ekle = "".join(f'    <file disc="/{r}" external="{ID6}/files/{r}" />{nl}'
                   for r in yazilan if f'disc="/{r}"' not in s)
    i = s.rindex(nl, 0, s.index('disc="/env/')) + len(nl)
    xml.write_bytes((s[:i] + ekle + s[i:]).encode("utf-8"))
    print(len(yeni_doku), "doku,", len(yazilan), "paket,", ekle.count("<file"), "yeni XML satırı")
    if onizle:
        sayfa = x = y = sat = 0
        s = Image.new("RGB", (1600, 1600), (90, 70, 110))
        for n, once, sonra in ciftler:
            en, boy = once.width * 2 + 20, once.height + 16
            if x + en > 1600:
                x, y, sat = 0, y + sat, 0
            if y + boy > 1600:
                s.save(f"{onizle}{sayfa}.png")
                sayfa += 1
                s = Image.new("RGB", (1600, 1600), (90, 70, 110))
                x = y = sat = 0
            ImageDraw.Draw(s).text((x, y), str(n), fill=(255, 255, 0))
            s.paste(once, (x, y + 12), once)
            s.paste(sonra, (x + once.width + 6, y + 12), sonra)
            x, sat = x + en, max(sat, boy)
        s.save(f"{onizle}{sayfa}.png")


if __name__ == "__main__":
    main()
