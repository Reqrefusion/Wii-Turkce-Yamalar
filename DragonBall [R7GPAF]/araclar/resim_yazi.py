#!/usr/bin/env python3
"""Dragon Ball menü ve dövüş resimlerindeki İngilizce yazıları özgün stiliyle Türkçe çizer.

    python -X utf8 resim_yazi.py [--onizle sayfa.png]

Görseller araclar/gorsel_resim/db_*.png olarak yazılır ve araclar/gorsel_metin.json'a
işlenir; ardından: python -X utf8 araclar/gorsel_metin.py --tara --id R7GPAF
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OYUN = Path(__file__).resolve().parents[1]
ARAC = OYUN.parent / "araclar"
sys.path.insert(0, str(ARAC))
import gorsel_metin as G  # noqa: E402

ID6 = "R7GPAF"
DESEN = ["+/files/B_ENG/MENU/*.arc"]
K = 4
EGIK = "C:/Windows/Fonts/arialbi.ttf"
KALIN = "C:/Windows/Fonts/arialbd.ttf"
CIZGI = str(OYUN / "varliklar/font/LuckiestGuy-Regular.ttf")
BEYAZ, SIYAH = (255, 255, 255), (0, 0, 0)
SARI, KIRMIZI_TURUNCU = (255, 204, 0), (255, 85, 0)
KOYU = (36, 10, 0)

# stil -> (yazı tipi, kalınlaştırma, dış->iç çerçeveler (renk, px oranı: büyük harf yüksekliğine göre), dolgu, gölge)
# dolgu None ise satır renkleri özgün resimden örneklenir.
STIL = {
    "menu": (EGIK, .015, [(SIYAH, .14)], [BEYAZ], 0),
    "dugme": (KALIN, .01, [(SIYAH, .14)], [BEYAZ], 0),
    "baslik": (KALIN, .025, [(SIYAH, .15)], [SARI], .03),
    "liste": (KALIN, .01, [(SIYAH, .14)], [BEYAZ], 0),
    "turuncu": (KALIN, .02, [((90, 20, 0), .07), (BEYAZ, .12)], None, 0),
    "hadi": (EGIK, .03, [((60, 10, 0), .12)], None, 0),
    "yesil": (CIZGI, 0, [((10, 60, 0), .09)], None, 0),
    "bas": (CIZGI, 0, [((70, 20, 0), .08), (BEYAZ, .12)], None, 0),
    "dovus": (CIZGI, 0, [(KOYU, .11)], None, .07),
    "dovus_beyaz": (CIZGI, 0, [(KOYU, .07), (BEYAZ, .08)], None, .07),
}

# no -> (metin, stil, özgün İngilizce). *...* vurgulu renk.
YAZILAR = {
    0: ("Devam", "menu", "Continue"), 1: ("Bölüm Seç", "menu", "Stage Select"),
    2: ("Başlık Ekranı", "menu", "Title Screen"), 4: ("OYUN BİTTİ", "menu_aralikli", "GAME OVER"),
    5: ("~BÖLÜM", "yesil", "~STAGE"),
    7: ("*Kızıl* Kurdele Ordusu", "baslik", "y"), 9: ("Kas Kulesi *Kuşatması*", "baslik", "g"),
    11: ("Korsanların *Tuzağı*", "baslik", "p"), 13: ("Korin *Tapınağı*", "baslik", "y"),
    15: ("*Kızıl Kurdele'nin* Düşüşü", "baslik", "a"), 17: ("Falcının *Labirenti*", "baslik", "a"),
    19: ("*Pilaf'ın* Yükselişi", "baslik", "f"), 21: ("*Turnuvada* Kargaşa", "baslik", "a"),
    23: ("İblis Kral *Saldırıyor*", "baslik", "g"),
    25: ("Hadi!", "hadi", "Go!"), 29: ("BİR DÜĞMEYE BAS", "bas", "PRESS"),
    35: ("Sil", "dugme", "Delete"), 36: ("Kayıt Seç", "menu", "Select Data"), 37: ("Ana Menü", "menu", "Main Menu"),
    38: ("Macera", "menu", "Adventure"), 39: ("Dünya Turnuvası", "menu", "World Tournament"),
    40: ("Dükkân", "menu", "Shop"), 41: ("Ayarlar", "menu", "Options"), 42: ("Galeri", "menu", "Gallery"),
    43: ("Geri", "dugme", "Back"), 51: ("Bölüm Seç", "turuncu", "Stage"),
    93: ("Dünya Turnuvası", "turuncu", "World"), 94: ("1P Dövüş", "menu", "1P Battle"),
    95: ("2P Dövüş", "menu", "2P Battle"), 103: ("Karakter Seç", "turuncu", "Character"),
    109: ("1. Tur", "menu", "1st Round"), 110: ("2. Tur", "menu", "2nd Round"), 111: ("3. Tur", "menu", "3rd Round"),
    112: ("Yarı Final", "menu", "Semifinal"), 113: ("Final", "menu", "Final"),
    133: ("Dükkân", "menu", "Shop"), 139: ("Galeri", "menu", "Gallery"),
    140: ("Eşya Koleksiyonu", "menu", "Item"), 141: ("Müzik", "menu", "Music"), 142: ("Sesler", "menu", "Voices"),
    143: ("Ara Sahneler", "menu", "Event"), 144: ("Karakterler", "menu", "Characters"),
    146: ("BÖLÜM", "dugme", "STAGE"), 149: ("Ayarlar", "menu", "Options"),
    150: ("Ekran Oranı", "menu", "Screen Ratio"), 151: ("Titreşim", "menu", "Rumble"),
    152: ("Ses Düzeyi", "menu", "Volume"), 153: ("Altyazı", "menu", "Subtitles"),
    154: ("Düğme Ayarı", "menu", "Button Config"),
    166: ("DÖVÜŞ!", "dovus", "FIGHT!"), 167: ("RAUNT", "dovus", "ROUND"), 169: ("KAZANAN", "dovus_beyaz", "WINNER"),
    176: ("OYUNCU", "dovus", "YOU"), 177: ("KAZANDI!", "dovus", "WIN!"), 178: ("KAYBETTİ", "dovus", "LOSE"),
    179: ("FİNAL", "dovus", "FINAL"), 180: ("BERABERE", "dovus", "DRAW"),
    181: ("KUSURSUZ!", "dovus_beyaz", "PERFECT!"), 182: ("SÜRE  DOLDU", "dovus", "TIME UP"),
    189: ("TEBRİKLER!", "dovus", "CONGRATULATIONS!"),
}
LISTE = {  # no -> (bölüm, ad): iki satırlık bölüm listesi
    84: (1, "Kızıl Kurdele Ordusu"), 85: (2, "Kas Kulesi Kuşatması"), 86: (3, "Korsanların Tuzağı"),
    87: (4, "Korin Tapınağı"), 88: (5, "Kızıl Kurdele'nin Düşüşü"), 89: (6, "Falcının Labirenti"),
    90: (7, "Pilaf'ın Yükselişi"), 91: (8, "Turnuvada Kargaşa"), 92: (9, "İblis Kral Saldırıyor"),
}


def dokular():
    """Numaralı tekil doku listesi."""
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(ID6, DESEN, Path(gecici))
        liste, buyuk, gorulen = [], [], set()
        for p in sorted(kok.rglob("*.arc"), key=lambda p: p.as_posix().lower()):
            duz = G.S.coz(p.read_bytes())[0]
            for anahtar, o, z, w, h, fmt, palet in G.dokular(duz):
                tebrik = (w, h) == (624, 88)  # CONGRATULATIONS: numaralar kaymasın diye sona eklenir
                if anahtar in gorulen or w < 40 or h < 16 or w == h or (w > 600 and not tebrik) or h > 200:
                    continue
                gorulen.add(anahtar)
                (buyuk if tebrik else liste).append((anahtar, G.ac(duz[o:o + z], w, h, fmt, palet)))
    return liste + buyuk


def _renkler(im: Image.Image, kutu):
    """Özgün yazının dolgu renklerini yukarıdan aşağı örnekler."""
    px = im.load()
    sonuc = []
    for y in range(kutu[1], kutu[3]):
        r = [px[x, y][:3] for x in range(kutu[0], kutu[2])
             if px[x, y][3] > 220 and max(px[x, y][:3]) > 120 and min(px[x, y][:3]) < 150]
        if len(r) > (kutu[2] - kutu[0]) * .06:
            sonuc.append(tuple(sorted(c[i] for c in r)[len(r) // 2] for i in range(3)))
    return sonuc or [BEYAZ]


def ciz(metin: str, stil: str, cap: int, gecis=None, aralik: float = 0):
    """(RGBA yazı, taban çizgisi, çerçeve kalınlığı) — büyük harf yüksekliği `cap` piksel."""
    tip, kalin, cerceve, dolgu, golge = STIL[stil]
    dolgu = dolgu or gecis
    ref = ImageFont.truetype(tip, 400)
    boyut = round(cap * K * 400 / -ref.getbbox("H", anchor="ls")[1])
    font = ImageFont.truetype(tip, boyut)
    parcalar = [(p, i % 2 == 1) for i, p in enumerate(metin.split("*")) if p]
    harfler = [(c, v) for p, v in parcalar for c in p]
    c_px = cap * K
    toplam = sum(g for _, g in cerceve)
    pay = round((kalin + toplam + golge + .6) * c_px)
    bosluk = aralik * c_px
    en = round(font.getlength("".join(c for c, _ in harfler)) + bosluk * len(harfler)) + 2 * pay
    boy = round(cap * K * 2.2) + 2 * pay
    taban = pay + round(cap * K * 1.4)

    def yerler():
        x = pay
        for n, (c, v) in enumerate(harfler):
            if aralik:
                yield c, v, x
                x += font.getlength(c) + bosluk
            else:
                yield c, v, pay + font.getlength("".join(h for h, _ in harfler[:n]))

    def maske(kalinlik, sec=None):
        m = Image.new("L", (en, boy))
        d = ImageDraw.Draw(m)
        for c, v, x in yerler():
            if sec is None or v == sec:
                d.text((x, taban), c, font=font, fill=255, anchor="ls", stroke_width=kalinlik, stroke_fill=255)
        return m

    k_ic = round(kalin * c_px)
    sonuc = Image.new("RGBA", (en, boy), (cerceve[0][0]) + (0,))
    dis = maske(round((kalin + toplam) * c_px))
    if golge:
        g = round(golge * c_px)
        sonuc.paste((20, 5, 0, 235), (g, g), dis)
    kalan = kalin + toplam
    for renk, genislik in cerceve:
        katman = Image.new("RGBA", (en, boy), renk + (255,))
        sonuc.paste(katman, (0, 0), maske(round(kalan * c_px)))
        kalan -= genislik
    zemin = Image.new("RGB", (en, boy), dolgu[-1])
    d = ImageDraw.Draw(zemin)
    ust = taban - cap * K
    for y in range(boy):
        t = min(.999, max(0, (y - ust) / (cap * K))) * (len(dolgu) - 1)
        i = int(t)
        a, b = dolgu[i], dolgu[min(i + 1, len(dolgu) - 1)]
        d.line([(0, y), (en, y)], fill=tuple(round(u + (v - u) * (t - i)) for u, v in zip(a, b)))
    sonuc.paste(zemin, (0, 0), maske(k_ic, False))
    sonuc.paste(Image.new("RGB", (en, boy), KIRMIZI_TURUNCU), (0, 0), maske(k_ic, True))
    kutu = sonuc.getchannel("A").getbbox()
    sonuc = sonuc.crop(kutu)
    boyutlar = (max(1, round(sonuc.width / K)), max(1, round(sonuc.height / K)))
    kucuk = Image.merge("RGBA", [k.resize(boyutlar, Image.LANCZOS) for k in sonuc.split()])
    return kucuk, round((taban - kutu[1]) / K), round((toplam + kalin) * cap)


def _kutu(im):
    return im.getchannel("A").point(lambda v: 255 if v > 100 else 0).getbbox()


def yaz(im: Image.Image, metin: str, stil: str, ozgun: str, kutu=None, cap: int = 0) -> Image.Image:
    kutu = kutu or _kutu(im)
    aralikli = stil.endswith("_aralikli")
    stil = stil.removesuffix("_aralikli")
    _, kalin, cerceve, dolgu, golge = STIL[stil]
    toplam = kalin + sum(g for _, g in cerceve)
    kuyruk = .24 if set(ozgun) & set("gjpqy,") else 0
    yuk = kutu[3] - kutu[1]
    cap = cap or max(7, round(yuk / (1 + 2 * toplam + golge + kuyruk)))
    taban0 = kutu[3] - round((toplam + golge + kuyruk) * cap)
    gecis = None if dolgu else _renkler(im, kutu)
    aralik = .55 if aralikli else 0
    while True:
        y, taban, _ = ciz(metin, stil, cap, gecis, aralik)
        # önce yatay sıkıştır (en fazla %22), sonra küçült
        if y.width * .78 <= im.width and y.height <= im.height:
            break
        cap -= 1
        if aralik:
            aralik *= .9
    if y.width > im.width:
        y = y.resize((im.width, y.height), Image.LANCZOS)
    sonuc = Image.new("RGBA", im.size, y.getpixel((0, 0))[:3] + (0,))
    sol = min(max(0, round((kutu[0] + kutu[2] - y.width) / 2)), im.width - y.width)
    tepe = min(max(0, taban0 - taban), im.height - y.height)
    sonuc.alpha_composite(y, (sol, tepe))
    return sonuc


def liste(im: Image.Image, bolum: int, ad: str) -> Image.Image:
    ust = yaz(im, f"~{bolum}. BÖLÜM~", "liste", "A", (0, 4, im.width, 22), 12)
    alt = yaz(im, ad, "liste", "A", (0, 24, im.width, 52), 17)
    ust.alpha_composite(alt)
    return ust


def uret() -> list:
    L = dokular()
    cikti = [(n, L[n][0], L[n][1], yaz(L[n][1], *v)) for n, v in YAZILAR.items()]
    cikti += [(n, L[n][0], L[n][1], liste(L[n][1], *v)) for n, v in LISTE.items()]
    return sorted(cikti, key=lambda c: c[0])


def main() -> None:
    cikti = uret()
    if "--onizle" in sys.argv:
        hedef = Path(sys.argv[sys.argv.index("--onizle") + 1])
        sayfalar, x, y, sat = [Image.new("RGB", (1500, 1600), (90, 70, 110))], 0, 0, 0
        for n, _, once, yeni in cikti:
            en, boy = once.width * 2 + 16, once.height + 16
            if x + en > 1500:
                x, y, sat = 0, y + sat, 0
            if y + boy > 1600:
                sayfalar.append(Image.new("RGB", (1500, 1600), (90, 70, 110)))
                x = y = sat = 0
            s = sayfalar[-1]
            ImageDraw.Draw(s).text((x, y), str(n), fill=(255, 255, 0))
            s.paste(once, (x, y + 12), once)
            s.paste(yeni, (x + once.width + 6, y + 12), yeni)
            x, sat = x + en, max(sat, boy)
        for i, s in enumerate(sayfalar):
            s.save(hedef.with_name(f"{hedef.stem}{i}.png"))
    m = G.manifest()
    yazilar = {}
    for n, anahtar, _, yeni in cikti:
        yeni.save(ARAC / "gorsel_resim" / f"db_{n:03d}.png", optimize=True)
        yazilar[anahtar] = {"resim": f"gorsel_resim/db_{n:03d}.png"}
    m[ID6] = {"desen": DESEN, "yazilar": yazilar, "dosyalar": m.get(ID6, {}).get("dosyalar", {})}
    G.kaydet(m)
    print(len(cikti), "görsel")


if __name__ == "__main__":
    main()
