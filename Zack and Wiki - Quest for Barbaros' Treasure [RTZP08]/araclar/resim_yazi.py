#!/usr/bin/env python3
"""Zack & Wiki arayüz resimlerindeki İngilizce yazıları özgün stiliyle Türkçe çizer.

    python -X utf8 resim_yazi.py [--onizle sayfa.png]

Görseller araclar/gorsel_resim/zw_*.png olarak yazılır ve araclar/gorsel_metin.json'a
işlenir; ardından: python -X utf8 araclar/gorsel_metin.py --tara --id RTZP08
Dokular, diskteki *_e.arc dosyalarından sabit sırayla numaralanır.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ARAC = Path(__file__).resolve().parents[2] / "araclar"
sys.path.insert(0, str(ARAC))
import gorsel_metin as G  # noqa: E402

ID6 = "RTZP08"
DESEN = ["+*_e.arc"]
K = 4  # üst örnekleme
YAZI = {"gotik": "OLDENGL.TTF", "serif": "GARABD.TTF", "dar": "ARIALNB.TTF", "el": "ITCEDSCR.TTF"}
BEYAZ, SIYAH, KOYU = (255, 255, 255), (0, 0, 0), (30, 16, 8)
ALTIN = [(0, 0, 0), 1.2], [(122, 98, 8), 2.0], [(236, 220, 96), 1.4]

# ad -> (yazı tipi, kalınlaştırma, dış->iç çerçeveler, dikey dolgu geçişi)
STIL = {
    "mavi": ("gotik", .7, [[BEYAZ, 2.0], [(8, 0, 96), 3.0]], [(80, 250, 255), (0, 110, 255)]),
    "pembe": ("gotik", .7, [[(56, 0, 4), 4.0]], [(248, 160, 200), (238, 16, 90)]),
    "turuncu": ("gotik", .6, ALTIN, [(255, 250, 0), (255, 100, 30)]),
    "bmavi": ("gotik", .6, ALTIN, [(80, 250, 220), (0, 60, 255)]),
    "tebrik": ("gotik", .6, ALTIN, [(255, 250, 40), (250, 0, 120)]),
    "sonuc": ("gotik", .6, [[SIYAH, 1.6]], [(255, 236, 150), (196, 150, 30)]),
    "yesil": ("gotik", .7, [[BEYAZ, 2.0], [(0, 96, 32), 3.4]], [(255, 255, 0), (150, 255, 0)]),
    "altin": ("gotik", .6, [[BEYAZ, 2.0], [(100, 68, 32), 3.4]], [(255, 255, 255), (204, 168, 16)]),
    "korsan": ("gotik", .6, [[(20, 24, 0), 2.0]], [(224, 232, 96), (96, 120, 8)]),
    "koyugotik": ("gotik", .6, [], [(72, 24, 32)]),
    "beyazgotik": ("gotik", .4, [[SIYAH, 1.6]], [BEYAZ]),
    "ovgu_mavi": ("serif", .5, [*ALTIN, [BEYAZ, .6]], [(0, 60, 255), (40, 170, 240)]),
    "ovgu_camgobegi": ("serif", .5, [*ALTIN, [BEYAZ, .6]], [(40, 200, 250), (60, 240, 180)]),
    "ovgu_yesil": ("serif", .5, [*ALTIN, [BEYAZ, .6]], [(60, 240, 200), (140, 250, 40)]),
    "ovgu_sari": ("serif", .5, [*ALTIN, [BEYAZ, .6]], [(255, 250, 0), (250, 160, 0)]),
    "ovgu_kirmizi": ("serif", .5, [*ALTIN, [BEYAZ, .6]], [(255, 200, 20), (250, 10, 110)]),
    "gecildi": ("serif", .4, [[(16, 24, 24), 2.0]], [(90, 250, 230), (0, 100, 255)]),
    "yeni": ("serif", .4, [[(30, 14, 0), 2.0]], [(255, 240, 0), (255, 110, 20)]),
    "beyaz": ("serif", .25, [[SIYAH, 1.8]], [BEYAZ]),
    "sira": ("gotik", .4, [[SIYAH, 1.8]], [BEYAZ]),
    "koyu": ("serif", .3, [], [(16, 8, 4)]),
    "jenerik": ("serif", .2, [[SIYAH, 1.2]], [BEYAZ]),
    "uyari_siyah": ("dar", .2, [], [(0, 0, 0)]),
    "uyari": ("dar", .2, [], [(236, 24, 32)]),
    "acele": ("dar", .6, [[(40, 0, 0), 1.6]], [(236, 24, 32)]),
    "damga": ("serif", .6, [[(20, 0, 0), 1.6]], [(255, 8, 16)]),
    "son": ("el", .3, [], [BEYAZ]),
}

# no -> (metin, stil, seçenekler); seçenekler: sol/sag = simge korunur
SAYDAM = {
    48: ("Dikkat et!", "uyari_siyah"), 49: ("Dikkat et!", "uyari"), 68: ("Son", "son"),
    83: (": Geri", "koyu", "sol"), 84: (": Yardımı göster", "koyu", "sol"), 85: (": Yardımı gizle", "koyu", "sol"),
    87: ("Geçildi", "gecildi"), 89: ("Korsan Günlüğü", "korsan"), 125: ("Yeni", "yeni"),
    192: ("İçindekiler", "beyaz"), 208: ("Klasör", "beyaz"), 234: ("Nadirlik", "koyu"),
    235: ("Söylentiler", "koyugotik"), 239: ("İçindekiler", "koyugotik"),
    547: (": İncele", "koyu", "sol"), 548: (": Geri", "koyu", "sol"), 549: (": Kamera", "koyu", "sol"),
    550: (": Yakınlaştır", "koyu", "sol"), 551: (": Kumanda tutuşu", "koyu", "sol"),
    566: ("Olmadı!", "mavi"), 568: ("Oyun Bitti", "pembe"), 678: ("Oyun Bitti", "pembe"),
    569: ("Baştan başla", "beyaz"), 570: ("Başlık ekranına dön", "beyaz"), 571: ("Diril", "beyaz"),
    572: ("Başla!", "turuncu"), 577: ("İleri", "beyaz", "sol"), 578: (": İleri", "beyaz", "sol"),
    580: ("İpucu iste", "koyu"), 581: ("Hatırla", "koyu"), 582: ("Boş ver", "koyu"),
    583: ("Baştan başla", "koyu"), 584: ("Diril", "koyu"), 585: ("Sığınağa dön", "koyu"),
    587: ("Evet", "koyu"), 588: ("Hayır", "koyu"), 592: (": Geç", "beyaz", "sol"), 594: ("Geri", "beyaz"),
    595: ("Mola", "yesil"), 596: ("Ayarlar", "beyaz"),
    606: ("Evet!", "ovgu_mavi"), 607: ("Güzel!", "ovgu_mavi"), 608: ("İyi!", "ovgu_camgobegi"),
    609: ("Zekice!", "ovgu_camgobegi"), 610: ("Harika!", "ovgu_yesil"), 611: ("Dâhice!", "ovgu_yesil"),
    612: ("Şahane!!", "ovgu_sari"), 613: ("Muhteşem!!", "ovgu_sari"), 614: ("Mükemmel!!", "ovgu_kirmizi"),
    615: ("Efsane!!!", "ovgu_kirmizi"),
    625: ("Yükleniyor...", "beyazgotik"), 630: ("Geri", "beyaz", "sol"), 1011: ("Geri", "beyaz", "sol"),
    659: ("İlk Denemede Geçme Oranı", "sonuc"), 661: ("Macera Sonuçları", "sonuc"),
    677: ("Devam", "beyaz", "sag"), 679: ("Oyun Bitti", "beyaz", "sag"), 686: ("Acele et!", "acele"),
    687: ("Bölüm", "beyaz"), 688: ("Başlık ekranına dön", "beyaz", "sol"), 689: ("İleri", "beyaz", "sol"),
    691: ("Oyuna Başla", "beyaz"), 692: ("Alıştırma", "beyaz"), 693: ("Sıralama", "beyaz"),
    694: ("Ayarlar", "beyaz"), 695: ("Yukarı/Aşağı: Seç", "beyaz", "sol"), 696: ("Tamam", "beyaz", "sol"),
    697: ("Sığınağa dön", "beyaz", "sol"), 714: ("Ayarlar", "altin"),
    729: ("Yukarı/Aşağı: Kaydır", "beyaz", "sol"), 730: ("Sığınağa dön", "beyaz", "sol"),
    750: ("Süre Bonusu", "koyu"), 756: ("Toplam", "beyazgotik"), 757: ("Yenilen Düşman..", "beyaz"),
    758: ("En Fazla Kombo .....", "beyaz"), 759: ("Veri Yok", "beyazgotik"),
    944: ("Kullanılan Kâhin Bebek", "jenerik"), 945: ("Kullanılan Platin Bilet", "jenerik"),
    948: ("Toplanan Hazine", "koyu"), 1002: ("Başlat", "koyu"), 1003: ("Sil", "koyu"),
    1067: ("A", "beyaz"), 1068: ("Düğmesine Bas", "beyaz"),
}
for _n, _sira in zip([680, 681, 682, 683, 728, 731, *range(732, 750)], [1, 2, 3, 4, 1, 2, *range(3, 21)]):
    SAYDAM[_n] = (f"{_sira}.", "sira")

# İki dokuya bölünmüş yazılar (yan yana birleştirilip çizilir)
IKILI = {
    (25, 26): ("CAPCOM SUNAR", "jenerik"), (573, 574): ("Bölüm Tamam!", "bmavi"),
    (700, 701): ("Oyuncu Seçimi", "altin"), (724, 725): ("Sıralama", "altin"),
    (853, 854): ("Tebrikler!", "tebrik"), (698, 699): ("Wii Kumandasını resimdeki gibi yan tutun.", "beyaz"),
}
# Kırmızı çerçeveli damgalar: çerçeve kalır, içi yeniden yazılır
DAMGA = {
    (976, 977): "Haydi, düşün!", (978, 979): "Daha iyisi olur", (980, 981): "Sıradan",
    (982, 983): "Zehir gibi!", (984, 985): "İnanılmaz!", (986, 987): "Eşsiz dâhi!",
    (988, 989): "Bilmece ustası!",
}
# Zeminli yazılar: no -> (metin, stil, taranacak bölge (oran), yazı rengi türü)
ORTA = (.14, .14, .86, .86)
ZEMINLI = {
    77: ("Geri", "koyu", (.22, .34, .78, .66), "koyu", 13), 546: ("Geri", "koyu", (.22, .34, .78, .66), "koyu", 13),
    79: ("Kaydet", "koyu", (.22, .3, .78, .71), "koyu", 18), 80: ("Al", "koyu", (.43, .24, .78, .8), "koyu", 18),
    81: ("Al", "koyu", (.43, .24, .78, .8), "koyu", 18), 231: ("Bak", "koyu", (.22, .3, .78, .71), "koyu", 15),
    232: ("Oynat", "koyu", (.22, .3, .78, .71), "koyu", 15), 233: ("Durdur", "koyu", (.22, .3, .78, .71), "koyu", 15),
    878: ("Eşyalar", "koyu", (.2, .3, .8, .71), "koyu", 16), 879: ("Düzenekler", "koyu", (.12, .3, .88, .71), "koyu", 15),
    640: ("Geçme Oranı", "beyaz", ORTA, "acik"), 641: ("İpuçsuz Geçme Oranı", "beyaz", (.03, .12, .97, .88), "acik"),
    642: ("Kusursuz Geçme Oranı", "beyaz", (.03, .12, .97, .88), "acik"),
    643: ("Ortalama Süre", "beyaz", (.03, .16, .97, .84), "acik"),
    644: ("Yaş", "beyaz", (.14, .2, .86, .8), "acik"), 645: ("Kan Grubu", "beyaz", (.12, .2, .88, .8), "acik"),
    646: ("Doğum Günü", "beyaz", (.12, .2, .88, .8), "acik"), 647: ("Genel", "beyaz", (.08, .1, .92, .9), "acik"),
    648: ("Erkek", "beyaz", (.16, .1, .92, .9), "acik"), 649: ("Kadın", "beyaz", (.16, .1, .92, .9), "acik"),
    710: ("Bölüm Seç", "beyaz", (.08, .16, .9, .84), "acik"),
    712: ("Başlık Ekranına Dön", "beyaz", (.04, .14, .96, .86), "acik"),
    713: ("Oyuna Başla", "beyaz", (.06, .14, .94, .86), "acik"),
    723: ("Başlık Ekranına Dön", "beyaz", (.04, .14, .96, .86), "acik"),
    624: (": Kumanda\nTutuşu", "beyaz", (.25, .04, .97, .96), "acik", 14),
    715: ("Can", "beyaz", (.14, .2, .86, .8), "acik"), 716: ("Süre Sınırı", "beyaz", (.1, .22, .9, .78), "acik"),
}
# Jenerik: üstteki görev adı değişir, alttaki kişi adı kalır
GOREV = {
    27: "YAPIMCI", 28: "SANAT YÖNETMENİ", 29: "BAŞ TASARIMCI", 30: "KARAKTER MODELLEME\nYÖNETMENİ",
    31: "ANİMASYON YÖNETMENİ", 32: "BAŞ 3B ARKA PLAN\nTASARIMCISI", 33: "3B ARKA PLAN KONSEPT\nTASARIMCISI",
    34: "BAŞ PROGRAMCI", 35: "SES TASARIMCISI\nVE BESTECİ", 36: "EFEKT YAPIMI", 37: "ARAYÜZ TASARIMCISI",
    38: "SENARİST", 39: "YÖNETMEN",
}
ISARET = {"İ": ("I", ".", True), "Ğ": ("G", "˘", True), "ğ": ("g", "˘", True),
          "Ş": ("S", "¸", False), "ş": ("s", "¸", False)}


def dokular():
    """Numaralı doku listesi (tekil, simge boyutundaki kareler hariç)."""
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(ID6, DESEN, Path(gecici))
        liste, gorulen = [], set()
        for p in sorted(kok.rglob("*_e.arc"), key=lambda p: p.relative_to(kok).as_posix().lower()):
            duz = G.S.coz(p.read_bytes())[0]
            for anahtar, o, z, w, h, fmt, palet in G.dokular(duz):
                if anahtar in gorulen or w < 40 or h < 16 or w > 520 or h > 140 or w == h:
                    continue
                gorulen.add(anahtar)
                liste.append((anahtar, G.ac(duz[o:o + z], w, h, fmt, palet)))
    return liste


def _yazi_tipi(ad: str, boyut: int):
    return ImageFont.truetype(f"C:/Windows/Fonts/{YAZI[ad]}", boyut)


def _maske(metin: str, tip: str, boyut: int, kalinlik: int):
    """Ortalanmış çok satırlı yazı maskesi; yazı tipinde olmayan harfler işaretle birleştirilir."""
    font = _yazi_tipi(tip, boyut)
    isaret = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", int(boyut * .8))
    eksik = ISARET if tip in ("gotik", "el") else {}
    satirlar = metin.split("\n")
    en = int(max(sum(font.getlength(eksik.get(c, (c,))[0]) for c in s) for s in satirlar))
    cap = -font.getbbox("H", anchor="ls")[1]
    adim = int(cap * 1.45)
    pay = boyut + 64
    m = Image.new("L", (en + 2 * pay, adim * len(satirlar) + 2 * pay))
    ciz = ImageDraw.Draw(m)
    for n, satir in enumerate(satirlar):
        taban = pay + cap + n * adim
        x = pay + (en - sum(font.getlength(eksik.get(c, (c,))[0]) for c in satir)) / 2
        for c in satir:
            harf, im_, ustte = eksik.get(c, (c, None, False))
            ciz.text((x, taban), harf, font=font, fill=255, anchor="ls", stroke_width=kalinlik, stroke_fill=255)
            if im_:
                h = font.getbbox(harf, anchor="ls")
                i = isaret.getbbox(im_, anchor="ls")
                ix = x + (h[0] + h[2]) / 2 - (i[0] + i[2]) / 2
                iy = taban + (h[1] - boyut // 20 - i[3] if ustte else -i[1] - boyut // 30)
                ciz.text((ix, iy), im_, font=isaret, fill=255, anchor="ls", stroke_width=kalinlik, stroke_fill=255)
            x += font.getlength(harf)
    return m


def yazi(metin: str, stil: str, cap_px: float, en: int, boy: int) -> Image.Image:
    """Büyük harf yüksekliği `cap_px` hedefiyle, (en, boy) içine sığan RGBA yazı."""
    tip, kalin, cerceve, gecis = STIL[stil]
    toplam = sum(g for _, g in cerceve)
    oran = -_yazi_tipi(tip, 400).getbbox("H", anchor="ls")[1] / 400
    boyut = max(16, int(cap_px * K / oran))
    while True:
        dis = _maske(metin, tip, boyut, round((kalin + toplam) * K))
        kutu = dis.getbbox()
        if (kutu[2] - kutu[0] <= en * K / .78 and kutu[3] - kutu[1] <= boy * K) or boyut <= 20:
            break
        boyut = int(boyut * .96)
    ic = _maske(metin, tip, boyut, round(kalin * K))
    ik = ic.getbbox()
    satir = metin.count("\n") + 1
    renk = Image.new("RGB", ic.size, gecis[-1])
    ciz = ImageDraw.Draw(renk)
    yuk = (ik[3] - ik[1]) / satir
    for y in range(ic.height):
        t = min(.999, max(0, ((y - ik[1]) % yuk) / yuk)) * (len(gecis) - 1)
        i = int(t)
        a, b = gecis[i], gecis[min(i + 1, len(gecis) - 1)]
        ciz.line([(0, y), (ic.width, y)], fill=tuple(round(u + (v - u) * (t - i)) for u, v in zip(a, b)))
    sonuc = Image.new("RGBA", ic.size, (cerceve[0][0] if cerceve else gecis[0]) + (0,))
    kalan = kalin + toplam
    for c, g in cerceve:
        katman = _maske(metin, tip, boyut, round(kalan * K))
        sonuc.paste(c + (255,), (0, 0), katman)
        kalan -= g
    sonuc.paste(renk, (0, 0), ic)
    alfa = dis
    sonuc.putalpha(alfa)
    sonuc = sonuc.crop(kutu)
    boyutlar = (max(1, min(en, round(sonuc.width / K))), max(1, round(sonuc.height / K)))
    return Image.merge("RGBA", [k.resize(boyutlar, Image.LANCZOS) for k in sonuc.split()])


def _sutunlar(im: Image.Image):
    """Mürekkepli sütun öbekleri (en az 3 piksellik boşlukla ayrılan)."""
    a = im.getchannel("A").point(lambda v: 255 if v > 100 else 0)
    dolu = [x for x in range(im.width) if a.crop((x, 0, x + 1, im.height)).getbbox()]
    obek = []
    for x in dolu:
        if obek and x - obek[-1][1] <= 1:
            obek[-1][1] = x
        else:
            obek.append([x, x])
    return obek


def _cap(kutu, stil: str, satir: int = 1) -> float:
    """Özgün mürekkep kutusundan büyük harf yüksekliği tahmini."""
    cerceve = sum(g for _, g in STIL[stil][2]) + STIL[stil][1]
    return max(8, ((kutu[3] - kutu[1]) / satir - 1.5 * cerceve) * .97)


def saydam(im: Image.Image, metin: str, stil: str, koru: str | None = None) -> Image.Image:
    sonuc = Image.new("RGBA", im.size, im.getpixel((0, 0))[:3] + (0,))
    x0, x1, sol_hiza = 0, im.width, None
    calisma = im
    if koru:
        o = _sutunlar(im)
        if koru == "sol":
            kes = o[0][1] + 1
            sonuc.paste(im.crop((0, 0, kes, im.height)), (0, 0))
            x0, sol_hiza = kes + 2, kes + 3
        else:
            kes = o[-1][0]
            sonuc.paste(im.crop((kes, 0, im.width, im.height)), (kes, 0))
            x1 = kes - 2
        calisma = im.crop((x0, 0, x1, im.height))
    kutu = calisma.getchannel("A").point(lambda v: 255 if v > 100 else 0).getbbox()
    satir = metin.count("\n") + 1
    y = yazi(metin, stil, _cap(kutu, stil, satir), x1 - x0 - 1, im.height)
    cx, cy = x0 + (kutu[0] + kutu[2]) / 2, (kutu[1] + kutu[3]) / 2
    sol = sol_hiza if sol_hiza is not None else round(cx - y.width / 2)
    sol = min(max(x0, sol), x1 - y.width)
    tepe = min(max(0, round(cy - y.height / 2)), im.height - y.height)
    sonuc.alpha_composite(y, (max(0, sol), tepe))
    return sonuc


def _doldur(im: Image.Image, maske: Image.Image, kutu) -> Image.Image:
    """Maskeli pikselleri aynı satırdaki komşu zeminden ara değerle doldurur."""
    px, mp = im.load(), maske.load()
    sonuc = im.copy()
    sp = sonuc.load()
    x0, y0, x1, y1 = kutu
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not mp[x, y]:
                continue
            a = next((i for i in range(x - 1, x0 - 3, -1) if i >= 0 and not mp[i, y]), None)
            b = next((i for i in range(x + 1, x1 + 2) if i < im.width and not mp[i, y]), None)
            u = px[a if a is not None else (b if b is not None else x0), y]
            v = px[b if b is not None else (a if a is not None else x1 - 1), y]
            t = (x - (a or x0)) / max(1, (b or x1) - (a or x0))
            sp[x, y] = tuple(round(i + (j - i) * t) for i, j in zip(u, v))
    return sonuc


def zeminli(im: Image.Image, metin: str, stil: str, oran: tuple, tur: str, boy_cap: float = 0) -> Image.Image:
    kutu = (round(oran[0] * im.width), round(oran[1] * im.height), round(oran[2] * im.width), round(oran[3] * im.height))
    maske = Image.new("L", im.size)
    px, mp = im.load(), maske.load()
    for y in range(kutu[1], kutu[3]):
        for x in range(kutu[0], kutu[2]):
            r, g, b, a = px[x, y]
            if (tur == "koyu" and r + g + b < 250) or (tur == "acik" and min(r, g, b) > 140):
                mp[x, y] = 255
    ink = maske.getbbox()
    if not ink:
        raise ValueError(f"yazı bulunamadı: {metin}")
    genis = maske.filter(ImageFilter.MaxFilter(3 if tur == "koyu" else 7))
    alan = genis.getbbox()
    temiz = _doldur(im, genis, alan)
    cerceve = 0 if tur == "koyu" else 2
    cap = boy_cap or max(8, (ink[3] - ink[1]) * (.8 if tur == "koyu" else .9))
    y = yazi(metin, stil, cap, kutu[2] - kutu[0], min(im.height, ink[3] - ink[1] + 10 + cerceve))
    cx, cy = (ink[0] + ink[2]) / 2, (ink[1] + ink[3]) / 2
    sol = min(max(kutu[0], round(cx - y.width / 2)), kutu[2] - y.width)
    temiz.alpha_composite(y, (max(0, sol), min(max(0, round(cy - y.height / 2)), im.height - y.height)))
    return temiz


def gorev(im: Image.Image, metin: str) -> Image.Image:
    """Jenerik kartı: ilk boşluğa kadarki başlık satırları değişir."""
    a = im.getchannel("A").point(lambda v: 255 if v > 60 else 0)
    satirlar = [bool(a.crop((0, y, im.width, y + 1)).getbbox()) for y in range(im.height)]
    bloklar = []
    for y, d in enumerate(satirlar):
        if d and (not bloklar or y - bloklar[-1][1] > 1):
            bloklar.append([y, y])
        elif d:
            bloklar[-1][1] = y
    # En büyük boşluk başlık ile kişi adını ayırır.
    bosluk = max(range(1, len(bloklar)), key=lambda i: bloklar[i][0] - bloklar[i - 1][1])
    ust, alt = bloklar[0][0], bloklar[bosluk - 1][1] + 1
    ad = bloklar[bosluk][0]
    sonuc = im.copy()
    sonuc.paste((0, 0, 0, 0), (0, 0, im.width, ad - 2))
    satir = metin.count("\n") + 1
    y = yazi(metin, "jenerik", 13, im.width - 4, ad - 2)
    tepe = max(0, min(ad - 3 - y.height, round((ust + alt) / 2 - y.height / 2)))
    kutu = a.crop((0, ust, im.width, alt)).getbbox()
    sonuc.alpha_composite(y, (round((kutu[0] + kutu[2]) / 2 - y.width / 2), tepe))
    return sonuc


def damga(im: Image.Image, metin: str) -> Image.Image:
    sonuc = im.copy()
    ic = (17, 17, im.width - 17, im.height - 17)
    sonuc.paste((255, 8, 16, 0), ic)
    y = yazi(metin, "damga", 30, ic[2] - ic[0] - 2, ic[3] - ic[1])
    sonuc.alpha_composite(y, ((im.width - y.width) // 2, (im.height - y.height) // 2))
    return sonuc


def uret() -> list:
    """(no, anahtar, özgün, yeni) listesi."""
    liste = dokular()
    cikti = []

    def ekle(n, yeni):
        cikti.append((n, liste[n][0], liste[n][1], yeni))

    for n, (metin, stil, *koru) in SAYDAM.items():
        ekle(n, saydam(liste[n][1], metin, stil, *koru))
    for n, (metin, stil, oran, tur, *cap) in ZEMINLI.items():
        ekle(n, zeminli(liste[n][1], metin, stil, oran, tur, *cap))
    for n, metin in GOREV.items():
        ekle(n, gorev(liste[n][1], metin))
    for ikili, deger in [*IKILI.items(), *DAMGA.items()]:
        a, b = liste[ikili[0]][1], liste[ikili[1]][1]
        tek = Image.new("RGBA", (a.width + b.width, max(a.height, b.height)), a.getpixel((0, 0))[:3] + (0,))
        tek.paste(a, (0, 0))
        tek.paste(b, (a.width, 0))
        yeni = damga(tek, deger) if ikili in DAMGA else saydam(tek, *deger)
        ekle(ikili[0], yeni.crop((0, 0, a.width, a.height)))
        ekle(ikili[1], yeni.crop((a.width, 0, a.width + b.width, b.height)))
    return sorted(cikti)


def main() -> None:
    cikti = uret()
    if "--onizle" in sys.argv:
        hedef = Path(sys.argv[sys.argv.index("--onizle") + 1])
        sayfalar, x, y, satir = [Image.new("RGB", (1500, 1900), (90, 100, 110))], 0, 0, 0
        for n, _, once, yeni in cikti:
            en, boy = once.width * 2 + 16, once.height + 16
            if x + en > 1500:
                x, y, satir = 0, y + satir, 0
            if y + boy > 1900:
                sayfalar.append(Image.new("RGB", (1500, 1900), (90, 100, 110)))
                x, y, satir = 0, 0, 0
            s = sayfalar[-1]
            ImageDraw.Draw(s).text((x, y), str(n), fill=(255, 255, 0))
            s.paste(once, (x, y + 12), once)
            s.paste(yeni, (x + once.width + 4, y + 12), yeni)
            x, satir = x + en, max(satir, boy)
        for i, s in enumerate(sayfalar):
            s.save(hedef.with_name(f"{hedef.stem}{i}.png"))
    m = G.manifest()
    yazilar = {}
    klasor = ARAC / "gorsel_resim"
    for n, anahtar, _, yeni in cikti:
        yeni.save(klasor / f"zw_{n:04d}.png", optimize=True)
        yazilar[anahtar] = {"resim": f"gorsel_resim/zw_{n:04d}.png"}
    m[ID6] = {"desen": DESEN, "yazilar": yazilar, "dosyalar": m.get(ID6, {}).get("dosyalar", {})}
    G.kaydet(m)
    print(len(cikti), "görsel")


if __name__ == "__main__":
    main()
