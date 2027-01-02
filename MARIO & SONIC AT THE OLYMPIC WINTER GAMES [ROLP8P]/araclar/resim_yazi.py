#!/usr/bin/env python3
"""Mario & Sonic Kış Olimpiyatları: us.tls dokularında İngilizce kalan düz menü ve talimat yazıları.

    python -X utf8 resim_yazi.py [--onizle dosya.png]

Her doku hücrelere bölünür; hücredeki özgün yazının rengi, kenarlığı ve yeri ölçülüp Türkçesi Arial
Bold Italic ile (önceki TLS çevirileriyle aynı yazı tipi) yeniden çizilir. Var olan yamalı dosya temel
alınır. Oyunun kendi dogrula.py denetimi bu dokuları kapsamaz.
"""
from __future__ import annotations

import sys
import tempfile
from collections import Counter
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OYUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OYUN.parent / "araclar"))
import gorsel_metin as G  # noqa: E402

ID6 = "ROLP8P"
FONT = "C:/Windows/Fonts/arialbi.ttf"


def izgara(w, h, metinler, hiza="c", sutun=1):
    """Eşit aralıklı hücreler; metinler satır satır, None = dokunma."""
    satir = (len(metinler) + sutun - 1) // sutun
    return [((i % sutun) * w // sutun, (i // sutun) * h // satir, (i % sutun + 1) * w // sutun,
             (i // sutun + 1) * h // satir, m, hiza) for i, m in enumerate(metinler) if m]


TAKIM = [(0, 0, 116, 24, "Takım seç", "c"), (0, 24, 116, 48, "Rastgele", "c"),
         (116, 0, 256, 24, "Hız Tipi", "l"), (116, 24, 256, 48, "Güç Tipi", "l"),
         (112, 48, 256, 70, "Dengeli Tip", "l"), (116, 70, 256, 96, "Teknik Tip", "r"),
         (0, 69, 64, 87, "Hız", "l"), (0, 87, 64, 103, "Güç", "l"), (0, 103, 68, 119, "İvme", "r"),
         (68, 103, 120, 119, "Hız", "l"), (0, 119, 64, 136, "Teknik", "r"), (64, 119, 120, 136, "Güç", "l"),
         (136, 103, 256, 119, "İvme", "l"), (136, 119, 256, 136, "Teknik", "l"), (0, 136, 128, 160, "Karakter", "c")]
DENEME = "A tuşuna basmadan\nWii Kumandasını sallarsan\ndeneme vuruşu\nyapabilirsin."

# doku anahtarı (SHA başı): hücreler (x0, y0, x1, y1, metin, hiza)
IS = {
    "f2ef439cc718": [(0, 0, 480, 40, "Eklenmek için Wii Kumandasında 1 + 2 tuşlarına bas.", "c")],
    "b009beb4c1d7": [(84, 40, 232, 66, "KAYIT YOK", "c", ((255, 255, 255), None))],
    "75cc5d97e271": izgara(152, 72, ["Takımlı Rekabet", "Rekabet", "İş Birliği"]),
    "015612d65ecb": [(0, 0, 400, 40, "Mola zamanı!", "c")],
    "eaec97c6b42d": [(0, 0, 224, 84, "Duraklatmak için oyun\nsırasında + tuşuna bas.", "c")],
    "d19b73a9f693": izgara(416, 288, ["Rüya Alp Disiplini", "Rüya Kayakla Atlama", "Rüya Kayak Krosu",
                             "Rüya Snowboard Krosu", "Rüya Sürat Pateni", "Rüya Kısa Kulvar",
                             "Rüya Artistik Patinaj", "Rüya Bobsled", "Rüya Buz Hokeyi", "Rüya Curling",
                             "Rüya Kartopu Savaşı", "Rüya Süzülüşü"]),
    "25c0527b894d": [(0, 0, 104, 27, "Antrenman", "c")],
    "1c78b0490afe": izgara(280, 64, ["Yeni Oyun", "Devam Et"]),
    "5113d02f55e2": [((i // 4) * 176, [0, 31, 65, 99][i % 4], (i // 4 + 1) * 176,
                                         [31, 65, 99, 133][i % 4], f"Atış {i + 1}", "c") for i in range(8)]
    + [(0, 133, 352, 168, "UZATMA BAŞLIYOR!", "c", ((232, 72, 8), (255, 232, 72))), (0, 168, 352, 206, "Son taş", "c", ((232, 72, 8), (255, 232, 72)))],
    "34be52d63f62": [(0, 62, 480, 100, "Hedefini belirle", "c"), (0, 166, 480, 206, "Taşı at", "c")],
    "518bb30487c7": izgara(128, 48, ["Yakınlaştır", "Uzaklaştır"], "l"),
    "2be0f6584eeb": [(0, 0, 288, 88, DENEME, "l")],
    "de2e7cbf1193": [((s * 160), [0, 31, 65, 99, 133, 167][i], (s + 1) * 160, [31, 65, 99, 133, 167, 208][i],
              f"{ad} {i + 1}", "c") for s, ad in enumerate(("Atış", "Kare")) for i in range(6)],
    "04b272bbd266": [(0, 0, 288, 88, DENEME, "l")],
    "ab2c80e197a4": izgara(512, 192, ["Kırmızı Kabuk: Lobutları takip eder",
                              "Mega Mantar: Taşı/karakteri büyütür", "Bomba: Taşı bombaya dönüştürür",
                              "Hız Ayakkabısı: Atış hızını artırır"]),
    "0cabbd3bc079": [(0, 18, 70, 37, "1.", "c"), (70, 18, 150, 37, "UZATMA", "c"), (0, 37, 70, 56, "2.", "c"),
             (70, 37, 150, 56, "3.", "c")],
    "72732ed756ad": [(0, 0, 156, 28, "Oyun Tarzı", "c")],
    "066cad8c4ed5": [(0, 0, 104, 32, "Puan", "c")],
    "4f5bc506f506": [(0, 0, 288, 32, "Takım kurulumu", "c")],
    "ae8d77bce599": izgara(176, 96, ["Atlayış 1", "Atlayış 2", "Atlayış 3"]),
    "571cc1c7628f": [(0, 0, 120, 32, "Seçenekler", "c")],
    "a88da08249f4": TAKIM,
    "8c2175529575": TAKIM,
    "f4751e660fca": izgara(512, 192, ["Kuğu Gölü", "Patencilerin Valsi", None, None, "\"İlkbahar\" (Dört Mevsim)",
                              "\"Çiçeklerin Valsi\" (Fındıkkıran)"], "l"),
    "fd8580172f76": izgara(320, 80, ["Mario Dünyası", "Sonic Dünyası"]),
    "13bf39a41a80": izgara(144, 48, ["Sıralamalarım", "İlk 30"], "l"),
    "99f5e2cda08a": izgara(354, 72, ["Olimpik rekorları kabul et", "Olimpik rekorları reddet"]),
    "a1910305c530": izgara(354, 216, ["Profili Değiştir", "Dil Ayarı", "Hava Durumu Kanalı Ayarları",
                              "Olimpik Rekor Güncellemesi", "Yıldız Jetonu Ver", "Wii Denge Tahtası Kontrolü"]),
    "4ca7a4bb09e7": izgara(354, 72, ["Adı Değiştir", "Bayrağı Değiştir"]),
    "bd37b8a41efa": izgara(354, 144, ["Vancouver Havası", "Evdeki Hava", "Rastgele", "Hep Güneşli"]),
    "875ab2c861a2": [(160, 0, 480, 40, "Wii Kumandası ekle", "l")],
    "647883232ab6": izgara(128, 60, ["TUR", "UZATMA TURU", "SON TUR"]),
    "83059c0203c4": izgara(192, 64, ["Kurallar", "Oyuna Başla"]),
    "533e5abac8f2": izgara(256, 80, ["Çark Mücadelesi", "Balon Saldırısı", "Panel Çevirme"]),
    "f1d8d682516d": [(0, 0, 200, 24, "Hareket Etme", "c")],
    "13c71e859d13": izgara(256, 120, ["Oyuncuları seç", "Oyunu seç", "Karakteri seç", "Oyun sayısı", "Uygun mu?"], "l"),
    "c6a994495c96": izgara(160, 64, ["Balon Saldırısı", "Çark Mücadelesi", "Panel Çevirme"]),
    "503fb5c9be2b": izgara(288, 72, ["Olimpik Etkinlikler", "Rüya Etkinlikleri", "Toplam puan"]),
    "ef794e948d60": izgara(168, 96, ["Afrika", "Amerika", "Asya", "Avrupa 1", "Avrupa 2", "Okyanusya"]),
    "1edfea15d481": izgara(208, 120, ["Butik", "Spor Mağazası", "Müzik Mağazası", "Kütüphane", "Gizli Mağaza"]),
    "a14e9ffe6e98": izgara(120, 48, ["Stil Rengi", "Ana Renk"]),
    "32711d87a162": izgara(184, 72, ["Boya katmanını sil", "Çıkartmaları sil", "Kamerayı sıfırla"], "l"),
    "a0f5d7b48bf9": izgara(344, 120, ["Butik", "Spor Mağazası", "Müzik Mağazası", "Gizli Mağaza", "Kütüphane"], "l"),
    "dafc0d006fd7": izgara(344, 144, ["Satılık", "Koleksiyon", "Değiştir", "Mii Seç", "Ekipman Seç", "Özelleştir"], "l"),
    "aff32cdc86f7": [(0, 0, 368, 48, "Stokta yok", "c")],
    "fc7528a21365": izgara(176, 48, ["Eşyaları kaldır", "Mii konumunu sıfırla"], "l"),
    "eb93086f8312": izgara(128, 32, ["Hız", "İvme", "Güç", "Teknik"], "c", 2),
    "75df2d125759": izgara(544, 384, [
        "Büyük Slalom", "Halfpipe", "Skeleton", "Serbest\nStil Kayak",
        "İniş", "Snowboard\nKrosu", "Bobsled", "Snowboard",
        "Bireysel\nBüyük Tepe", "Sürat Pateni\n500 m", "Buz Hokeyi", "Sürat Pateni",
        "Takım\nBüyük Tepe", "Kısa Kulvar\n1.000 m", "Curling", "Artistik Patinaj",
        "Mogul", "Kısa Kulvar\nBayrak", "Alp Disiplini", "Bobsled",
        "Kayak Krosu", "Artistik Patinaj", "Kayakla Atlama", None], "r", 4),
    "ee33e182a890": [(0, 0, 208, 24, "Yükleniyor", "c")],
    "9315121e09d2": izgara(128, 56, ["Sol Önde", "Sağ Önde"]),
    "a3887f6606f2": izgara(216, 64, ["Tek Maç", "Festival"]),
    "daf28fa31adc": izgara(160, 96, ["Antrenman", "Rekabet", "Wii Denge Tahtası"]),
    "c26e17c60610": [(0, 0, 144, 24, "Arkadaş Listesi", "c")],
    "9f18fd0e0bf4": [(0, 0, 336, 56, "Diğer oyuncular bekleniyor", "c")],
}


def uzaklik(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def renkler(im):
    """(dolgu, kenarlık veya None)"""
    a = im.getchannel("A")
    opak = a.point(lambda v: 255 if v > 200 else 0)
    ic = opak.filter(ImageFilter.MinFilter(3))
    say = lambda m: Counter(tuple(c // 16 * 16 + 8 for c in p[:3]) for p, k in zip(im.get_flattened_data(), m.get_flattened_data()) if k)
    dis, hepsi = say(ImageChops.subtract(opak, ic)), say(opak)
    if not hepsi:
        yari = say(a.point(lambda v: 255 if v > 60 else 0))
        return yari.most_common(1)[0][0], None
    kenar = (dis or hepsi).most_common(1)[0][0]
    farkli = [(c, n) for c, n in hepsi.items() if uzaklik(c, kenar) > 180]
    if sum(n for _, n in farkli) < sum(hepsi.values()) * .12:
        return kenar, None
    return max(farkli, key=lambda x: x[1])[0], kenar


def satir(metin, font, dolgu, kenar, sw, hiza):
    sw = sw if kenar else 0
    ara = {"l": "left", "c": "center", "r": "right"}[hiza]
    bos = ImageDraw.Draw(Image.new("L", (1, 1)))
    L, T, R, B = map(round, bos.multiline_textbbox((0, 0), metin, font=font, spacing=2, stroke_width=sw, align=ara))
    z = Image.new("RGBA", (R - L + 8, B - T + 8), (kenar or dolgu) + (0,))
    ImageDraw.Draw(z).multiline_text((4 - L, 4 - T), metin, font=font, fill=dolgu + (255,), spacing=2, align=ara,
                                     stroke_width=sw, stroke_fill=(kenar + (255,)) if kenar else None)
    return z.crop(z.getchannel("A").getbbox())


def ciz(im, hucreler):
    yeni = im.copy()
    olculer, isler = [], []
    for x0, y0, x1, y1, metin, hiza, *ozel in hucreler:
        h = im.crop((x0, y0, x1, y1))
        kutu = h.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox()
        if not kutu:
            continue
        isler.append((x0, y0, x1, y1, metin, hiza, h, kutu, ozel))
        olculer.append((kutu[3] - kutu[1]) / (metin.count("\n") + 1))
    if not isler:
        return yeni
    boy = sorted(olculer)[len(olculer) // 2]  # dokudaki ortanca satır yüksekliği
    for x0, y0, x1, y1, metin, hiza, h, kutu, ozel in isler:
        dolgu, kenar = ozel[0] if ozel else renkler(h.crop(kutu))
        sw = 10
        font = ImageFont.truetype(FONT, 100)
        ref = satir("Hg", font, dolgu, kenar, sw, "c").height
        z = satir(metin, font, dolgu, kenar, sw, hiza)
        o = boy * 1.12 / ref
        en, yuk = x1 - x0, y1 - y0
        gen, yks = max(1, round(z.width * o)), max(1, round(z.height * o))
        gen, yks = min(gen, en - 2), min(yks, yuk)
        z = z.resize((gen, yks), Image.Resampling.LANCZOS)
        sol = {"l": kutu[0], "c": (kutu[0] + kutu[2] - gen) // 2, "r": kutu[2] - gen}[hiza]
        sol = max(1, min(en - gen - 1, sol))
        tepe = max(0, min(yuk - yks, (kutu[1] + kutu[3] - yks) // 2))
        hucre = Image.new("RGBA", (en, yuk), (kenar or dolgu) + (0,))
        hucre.paste(z, (sol, tepe))
        yeni.paste(hucre, (x0, y0))
    return yeni


def main() -> None:
    onizle = sys.argv[sys.argv.index("--onizle") + 1] if "--onizle" in sys.argv else None
    yama = OYUN / "yama/riivolution"
    xml = yama / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    ciftler, kodlar, yazilan = [], {}, 0
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(ID6, ["+/files/csd/textures/*us.tls"], Path(gecici))
        for yol in sorted(kok.rglob("*.tls")):
            disk = yol.relative_to(kok).as_posix()
            hedef = yama / ID6 / "files" / disk
            ozgun, _ = G.S.coz(yol.read_bytes())
            temel, paketle = G.S.coz((hedef if hedef.exists() else yol).read_bytes())
            duz = bytearray(temel)
            for a, o, z, w, h, f, pl in G.dokular(ozgun):
                hucreler = IS.get(a[:12])
                eski = ozgun[o:o + z]
                if not hucreler or duz[o:o + z] != eski:
                    continue
                if a not in kodlar:
                    im = G.ac(eski, w, h, f, pl)
                    yeni = ciz(im, hucreler)
                    degisen = ImageChops.difference(im, yeni).convert("RGB").convert("L")
                    degisen = ImageChops.lighter(degisen, ImageChops.difference(im.getchannel("A"), yeni.getchannel("A")))
                    kodlar[a] = G.kodla(yeni, eski, f, pl, degisen.point(lambda v: 255 if v else 0))
                    ciftler.append((a[:12], im, G.ac(kodlar[a], w, h, f, pl)))
                duz[o:o + z] = kodlar[a]
            if duz == temel:
                continue
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(paketle(bytes(duz)))
            assert G.S.coz(hedef.read_bytes())[0] == bytes(duz)
            yazilan += 1
            if f'disc="/{disk}"' not in s:
                i = s.rindex("\n", 0, s.index("</patch>")) + 1
                s = s[:i] + f'    <file disc="/{disk}" external="{ID6}/files/{disk}" />{nl}' + s[i:]
    xml.write_bytes(s.encode())
    print(len(ciftler), "doku,", yazilan, "dosya yazıldı")
    if onizle:
        sayfa, x, y, sat, n = Image.new("RGB", (1500, 1600), (90, 70, 110)), 0, 0, 0, 0
        for a, once, sonra in ciftler:
            en, boy = once.width * 2 + 24, once.height + 16
            if x + en > 1500:
                x, y, sat = 0, y + sat, 0
            if y + boy > 1600:
                sayfa.save(onizle.replace(".png", f"{n}.png"))
                sayfa, x, y, sat, n = Image.new("RGB", (1500, 1600), (90, 70, 110)), 0, 0, 0, n + 1
            sayfa.paste(once, (x, y + 8), once)
            sayfa.paste(sonra, (x + once.width + 8, y + 8), sonra)
            x, sat = x + en, max(sat, boy)
        sayfa.save(onizle.replace(".png", f"{n}.png"))


if __name__ == "__main__":
    main()
