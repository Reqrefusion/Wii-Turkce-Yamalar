#!/usr/bin/env python3
"""Mario & Sonic Kış Olimpiyatları: Mario tarzı harflerle yazılmış İngilizce başlıklar.

    python -X utf8 mario_yazi.py [--onizle dosya.png]

Özgün yazının kenarlık rengi, kalınlığı ve dolgu geçişi dokudan ölçülür; Türkçesi "New Super Mario
Font U" (dafont, 100% Free) ile yeniden çizilir. Yazı tipinde olmayan Ç, Ş, Ğ harfleri işaret
eklenerek oluşturulur. Arşiv ve XML işleri resim_yazi.py ile ortaktır.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import resim_yazi as R

FONT = str(Path(__file__).resolve().parents[1] / "varliklar/font/NewSuperMarioFontU.ttf")
K = 200  # çizim boyu


def harf(c, f):
    """Tek harfin maskesi ve ilerleme genişliği. Taban çizgisi y = 300."""
    taban = {"İ": "i", "ı": "i", "Ç": "C", "ç": "c", "Ş": "S", "ş": "s", "Ğ": "G", "ğ": "g"}.get(c, c)
    en = round(f.getlength(taban))
    m = Image.new("L", (en + 80, 440))
    d = ImageDraw.Draw(m)
    d.text((40, 300), taban, font=f, fill=255, anchor="ls")
    if c == "ı":  # noktayı sil: ilk boş satıra kadar
        ust = m.getbbox()[1]
        bos = next(y for y in range(ust, 300) if not m.crop((0, y, m.width, y + 1)).getbbox())
        m.paste(0, (0, 0, m.width, bos))
    kutu = m.getbbox()
    if c in "ÇçŞş":
        x, y = (kutu[0] + kutu[2]) // 2, 300
        d.polygon([(x - 14, y - 4), (x + 20, y - 4), (x + 24, y + 22), (x - 4, y + 44), (x - 22, y + 30),
                   (x, y + 18)], fill=255)
    if c in "Ğğ":
        x, y = (kutu[0] + kutu[2]) // 2, kutu[1]
        d.arc((x - 38, y - 58, x + 38, y - 10), 10, 170, fill=255, width=18)
    return m, en


def maske(metin, f, ara=0):
    x, parcalar = 0, []
    for c in metin:
        m, en = harf(c, f)
        parcalar.append((m, x))
        x += en + ara
    tam = Image.new("L", (x + 80 + abs(ara), 440))
    for m, sol in parcalar:
        bol = Image.new("L", tam.size)
        bol.paste(m, (sol, 0))
        tam = ImageChops.lighter(tam, bol)
    return tam.crop(tam.getbbox())


def uzak(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def stil(h, yatay):
    """(kenarlık rengi|None, kalınlık, dolgu renk dizisi)"""
    a = h.getchannel("A").point(lambda v: 255 if v > 128 else 0)
    veri = list(h.get_flattened_data())
    halkalar, simdi = [], a
    for _ in range(8):
        ic = simdi.filter(ImageFilter.MinFilter(3))
        halkalar.append([i for i, v in enumerate(ImageChops.subtract(simdi, ic).get_flattened_data()) if v])
        simdi = ic
    tum = [i for i, v in enumerate(a.get_flattened_data()) if v]
    kenar = Counter(tuple(c // 16 * 16 + 8 for c in veri[i][:3]) for i in halkalar[0]).most_common(1)[0][0]
    ayri = [i for i in tum if uzak(veri[i][:3], kenar) > 150]
    kalin = 0
    if len(ayri) > len(tum) * .35:
        for halka in halkalar[:6]:
            if not halka or sum(uzak(veri[i][:3], kenar) <= 150 for i in halka) < len(halka) * .5:
                break
            kalin += 1
    icler = ayri if kalin else tum
    w = h.width
    eksen = (lambda i: i % w) if yatay else (lambda i: i // w)
    dizi = {}
    for i in icler:
        dizi.setdefault(eksen(i), []).append(veri[i][:3])
    renk = [tuple(sorted(p[k] for p in dizi[n])[len(dizi[n]) // 2] for k in range(3)) for n in sorted(dizi)]
    return (kenar if kalin else None), kalin, renk


def gecis(boyut, renk, yatay):
    n = boyut[0] if yatay else boyut[1]
    serit = Image.new("RGB", (len(renk), 1))
    serit.putdata(renk)
    serit = serit.resize((n, 1), Image.Resampling.BILINEAR)
    if not yatay:
        serit = serit.transpose(Image.Transpose.ROTATE_270)
    return serit.resize(boyut, Image.Resampling.NEAREST)


def ciz(im, hucreler):
    yeni = im.copy()
    for x0, y0, x1, y1, metin, secenek in hucreler:
        h = im.crop((x0, y0, x1, y1))
        kutu = h.getchannel("A").point(lambda v: 255 if v > 100 else 0).getbbox()
        if not kutu:
            continue
        aci = -14 if "d" in secenek else 0
        kenar, t, renk = stil(h.crop(kutu), "y" in secenek)
        en, yuk = x1 - x0, y1 - y0
        boy = (kutu[3] - kutu[1]) - 2 * t
        gen = (kutu[2] - kutu[0]) - 2 * t
        if aci:
            boy, gen = round(yuk * .38), round(en * .88)
        f = ImageFont.truetype(FONT, K)
        oran = boy / maske("H", f).height  # büyük harf yüksekliği = özgün satır
        m = maske(metin, f)
        if "a" in secenek and m.width * oran < gen * .92 and len(metin) > 1:  # aralıklı harfler
            m = maske(metin, f, round((gen / oran - m.width) / (len(metin) - 1)))
        yks = min(round(m.height * oran), yuk - 2 * t)
        gns = min(round(m.width * oran), en - 2 * t - 2)
        s = m.resize((gns * 4, yks * 4), Image.Resampling.LANCZOS).point(lambda v: 255 if v > 127 else 0)
        dolgu = Image.new("L", (s.width + 8 * t, s.height + 8 * t))
        dolgu.paste(s, (4 * t, 4 * t))
        dis = dolgu
        for _ in range(t * 4):
            dis = dis.filter(ImageFilter.MaxFilter(3))
        boyut = (gns + 2 * t, yks + 2 * t)
        dolgu, dis = (z.resize(boyut, Image.Resampling.LANCZOS) for z in (dolgu, dis))
        z = Image.new("RGBA", boyut, (kenar or renk[len(renk) // 2]) + (0,))
        z.putalpha(dis if kenar else dolgu)
        ic = gecis(boyut, renk, "y" in secenek).convert("RGBA")
        if kenar:
            ic.putalpha(dolgu)
            z = Image.alpha_composite(z, ic)
        else:
            ic.putalpha(dolgu)
            z = ic
        if aci:
            z = z.rotate(aci, Image.Resampling.BICUBIC, expand=True)
            z.thumbnail((en, yuk), Image.Resampling.LANCZOS)
        sol = max(0, min(en - z.width, (kutu[0] + kutu[2] - z.width) // 2))
        tepe = max(0, min(yuk - z.height, (kutu[1] + kutu[3] - z.height) // 2))
        hucre = Image.new("RGBA", (en, yuk), (kenar or renk[len(renk) // 2]) + (0,))
        hucre.paste(z, (sol, tepe))
        yeni.paste(hucre, (x0, y0))
    return yeni


def tek(w, h, metin, secenek=""):
    return [(0, 0, w, h, metin, secenek)]


def satirlar(w, h, metinler, secenek=""):
    n = len(metinler)
    return [(0, i * h // n, w, (i + 1) * h // n, m, secenek) for i, m in enumerate(metinler) if m]


def dortlu(w, h):
    return [((i % 2) * w // 2, (i // 2) * h // 2, (i % 2 + 1) * w // 2, (i // 2 + 1) * h // 2, m, "")
            for i, m in enumerate(("1.", "3.", "2.", "4."))]


IS = {
    "d3f209bf1783": tek(640, 40, "TEBRİKLER!", "a"), "ea7e88efec5d": tek(320, 20, "TEBRİKLER!", "a"),
    "39d520b798e6": tek(320, 20, "TEBRİKLER!", "a"),
    "3e8f465430e1": dortlu(248, 136), "e1d8f1a46433": dortlu(160, 80),
    "7a6a4a4e254f": [(i * 48, 0, i * 48 + 48, 32, f"{i + 1}.", "") for i in range(4)],
    "cab62ee83c2c": [(40, 0, 200, 40, "MOLA", "")],
    "e7b33819010a": [(40, 0, 200, 40, "MOLA", ""), (40, 40, 200, 80, "MOLA", "")],
    "6a5b614e4957": [(50, 0, 246, 40, "Kontroller", "")], "502a8099b9f9": [(50, 0, 246, 40, "Kontroller", "")],
    "4b932c116709": [(50, 0, 246, 40, "Antrenman", "")], "dd911054e613": [(50, 0, 246, 40, "Antrenman", "")],
    "5c2a4b12bf51": tek(520, 88, "1. MADALYA", "y"), "c5e9d91e806f": tek(260, 44, "1. MADALYA"),
    "19130d58996f": tek(520, 88, "2. MADALYA", "y"), "c9c06e43d941": tek(260, 44, "2. MADALYA"),
    "30f8b19bafa4": tek(520, 88, "3. MADALYA", "y"), "1210f7917a86": tek(260, 44, "3. MADALYA"),
    "d7f5dda6e36c": [(0, 0, 320, 32, "Rakip belirdi", ""), (0, 32, 320, 80, "TAMAM!", "")],
    "5bf40d408bc3": tek(176, 24, "Festival Modu"),
    "cfc1e5f3102f": tek(520, 88, "Ödül Töreni"), "0679783ea3ab": tek(260, 44, "Ödül Töreni"),
    "44c994eb1379": tek(560, 56, "YENİ REKOR!", "ay"), "e74834bbba21": tek(280, 28, "YENİ REKOR!", "a"),
    "daaa5806e57b": tek(280, 28, "YENİ REKOR!", "a"),
    "2af8dac3bcf8": tek(720, 72, "KAYBETTİN!", "a"), "ca2c550a5f14": tek(360, 36, "KAYBETTİN!", "a"),
    "e5f0f63dec6e": tek(360, 36, "KAYBETTİN!", "a"), "72154d04cdb2": tek(720, 72, "KAZANDIN!", "a"),
    "90cec304d975": tek(360, 36, "KAZANDIN!", "a"), "1927b68e1a32": tek(360, 36, "KAZANDIN!", "a"),
    "8d8624711865": tek(384, 48, "KÖTÜ", "a"), "93a53c67a998": tek(192, 24, "KÖTÜ", "a"), "f6d83de21b77": tek(192, 24, "KÖTÜ", "a"),
    "99fd7e8b6f2f": tek(384, 48, "İYİ!", "a"), "1ec38dc6feb5": tek(192, 24, "İYİ!", "a"), "da246b18b2bd": tek(192, 24, "İYİ!", "a"),
    "35be59452d09": tek(384, 48, "HARİKA!", "a"), "6ce335674436": tek(192, 24, "HARİKA!", "a"), "2752723f9868": tek(192, 24, "HARİKA!", "a"),
    "d1e2b55fc635": tek(384, 48, "GÜZEL!", "a"), "21bd477d549a": tek(192, 24, "GÜZEL!", "a"), "e6ee0eec25eb": tek(192, 24, "GÜZEL!", "a"),
    "795078a461a5": satirlar(192, 120, ["1. BONUS", "2. BONUS", "3. BONUS"]),
    "c6d988ec0967": satirlar(192, 120, ["1. Bonus", "2. Bonus", "3. Bonus"]),
    "c212fc325912": [(0, 0, 512, 72, "PES ETTİN!", ""), (0, 72, 512, 112, "DIŞARI!", "")],
    "34be52d63f62": [(0, 0, 480, 58, "STRATEJİ SIRASI", ""), (0, 104, 480, 160, "ATIŞ SIRASI", "")],
    "c1f86a86d037": tek(400, 56, "SON TUR"), "c3eb221fe6fc": tek(280, 56, "2. TUR"), "f3dee6e1818d": tek(512, 64, "SON TUR"),
    "d9398a21a8ad": [(0, 0, 256, 34, "İYİ!", ""), (0, 34, 256, 68, "HARİKA!", ""), (0, 68, 256, 102, "MÜKEMMEL!", "y"),
             (0, 102, 256, 136, "KAÇTI", "")],
    "e3524fd19831": tek(512, 64, "OYUN BİTTİ!"), "83d0bbb9433e": tek(512, 70, "OYUN BİTTİ!"),
    "8f344870361d": satirlar(512, 128, ["UZATMA DEVRESİ", "BAŞLIYOR!"]),
    "151029a91946": tek(512, 64, "3. DEVRE"), "d323fa37664f": satirlar(512, 192, ["1. DEVRE", "2. DEVRE", "3. DEVRE"]),
    "fb177112255e": tek(448, 64, "FAUL"),
    "f18c1b9d6958": tek(288, 40, "HIZ KİLİTLENDİ"), "70f21806f869": tek(216, 40, "HIZ KİLİTLENDİ"),
    "32d311fd3d66": tek(256, 40, "SON DEPAR!"), "59e17ca5c375": tek(288, 40, "Kaç!"),
    "75445a850bfb": [(38, 0, 282, 40, "Yer değiştirin", "")],
    "a548c4608dac": [(0, 56, 224, 96, "PUAN x2", "")],
    "e75c3e4534d8": satirlar(432, 96, ["Çark Mücadelesi!", "Lider belli!"]),
    "86dad624e574": satirlar(216, 80, ["Çift Puan!", "İkiye katla!"]),
    "143bf781a10c": tek(128, 40, "KAZANDIN!"), "185107a6505d": tek(360, 48, "SONUÇLAR"), "3ccaead97d8e": tek(180, 32, "Parti Oyunları"),
    "28538848e5b2": tek(416, 48, "UZATMA TURU"), "b3bf502537f8": tek(208, 48, "TUR"), "479b0851f1fb": tek(416, 48, "SON TUR"),
    "21a3c336ddea": tek(120, 56, "Tamamlandı!", "d"), "714a02d80951": tek(368, 48, "Tüm eşyalar alındı."),
    "7073c4b4de96": tek(216, 32, "Yıldız Jetonu"),
    "bc397e22f6fd": tek(520, 88, "ALTIN MADALYA", "y"), "e391073cbd90": tek(260, 44, "ALTIN MADALYA"),
    "b7ccf9229513": tek(520, 88, "GÜMÜŞ MADALYA", "y"), "22f46f84779c": tek(260, 44, "GÜMÜŞ MADALYA"),
    "ccfc85f69520": tek(520, 88, "BRONZ MADALYA", "y"), "d3b43333b5ca": tek(260, 44, "BRONZ MADALYA"),
}


if __name__ == "__main__":
    R.IS, R.ciz = IS, ciz
    R.main()
