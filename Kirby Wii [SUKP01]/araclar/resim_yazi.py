#!/usr/bin/env python3
"""Kirby's Adventure Wii: EU_ENG arşivlerindeki İngilizce resim yazılarını Türkçe çizer.

    python -X utf8 resim_yazi.py [--onizle dosya.png]

Oyun logoları (Kirby's Adventure Wii, Scope Shot; Ninja Dojo Türkçede de aynıdır) değiştirilmez.
Adlar metin çevirisindekilerle aynıdır. Yazı tipi: varliklar/font/Grandstander.ttf (OFL).
"""
from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OYUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OYUN.parent / "araclar"))
import gorsel_metin as G  # noqa: E402

ID6 = "SUKP01"
YAMA = OYUN / "yama/riivolution"
FONT = str(OYUN / "varliklar/font/Grandstander.ttf")
K = 4
BEYAZ, SIYAH, KOYU = (255, 255, 255), (0, 0, 0), (70, 25, 10)


def _font(boy):
    f = ImageFont.truetype(FONT, max(8, round(boy * K)))
    f.set_variation_by_axes([900])
    return f


def yazi(metin, boy, gecis=(BEYAZ,), cizgiler=(), aralik=0.0) -> Image.Image:
    """Ortalanmış yazı. gecis: üstten alta dolgu renkleri; cizgiler: dıştan içe (renk, kalınlık)."""
    f = _font(boy)
    satirlar = metin.split("\n")
    dis = sum(k for _, k in cizgiler) * K
    adim = round(boy * K * 1.02)
    bosluk = round(aralik * boy * K)
    genislik = [round(sum(f.getlength(c) for c in s) + bosluk * (len(s) - 1)) if aralik else
                round(f.getlength(s)) for s in satirlar]
    en = max(genislik) + 2 * dis + 4 * K
    yuk = adim * len(satirlar) + round(boy * K * .6) + 2 * dis

    def maske(kalin):
        m = Image.new("L", (en, yuk))
        d = ImageDraw.Draw(m)
        for i, s in enumerate(satirlar):
            y = dis + round(boy * K) + i * adim
            if aralik:
                x = (en - genislik[i]) / 2
                for c in s:
                    d.text((x, y), c, font=f, fill=255, anchor="ls", stroke_width=kalin, stroke_fill=255)
                    x += f.getlength(c) + bosluk
            else:
                d.text((en / 2, y), s, font=f, fill=255, anchor="ms", stroke_width=kalin, stroke_fill=255)
        return m

    im = Image.new("RGBA", (en, yuk), (cizgiler[0][0] if cizgiler else gecis[0]) + (0,))
    kalan = dis
    for renk, k in cizgiler:
        im.paste(Image.new("RGBA", im.size, renk + (255,)), (0, 0), maske(kalan))
        kalan -= k * K
    ic = maske(0)
    govde = Image.new("RGBA", im.size, gecis[0] + (255,))
    if len(gecis) > 1:
        d = ImageDraw.Draw(govde)
        for i in range(len(satirlar)):  # her satırda geçiş yeniden başlar
            ust = dis + round(boy * K * .28) + i * adim
            alt = dis + round(boy * K) + i * adim
            for y in range(ust - round(boy * K * .25), alt + round(boy * K * .3)):
                t = min(1, max(0, (y - ust) / (alt - ust))) * (len(gecis) - 1)
                a = min(int(t), len(gecis) - 2)
                d.line((0, y, en, y), fill=tuple(
                    round(u + (v - u) * (t - a)) for u, v in zip(gecis[a], gecis[a + 1])) + (255,))
    im.paste(govde, (0, 0), ic)
    im = im.crop(im.getchannel("A").getbbox())
    return im.resize((max(1, round(im.width / K)), max(1, round(im.height / K))), Image.LANCZOS)


def sigdir(en, yuk, metin, boy, **k) -> Image.Image:
    while True:
        y = yazi(metin, boy, **k)
        if (y.width <= en * 1.2 and y.height <= yuk) or boy <= 7:
            break
        boy -= .5
    return y.resize((en, y.height), Image.LANCZOS) if y.width > en else y


def koy(zemin: Image.Image, y: Image.Image, cx: float, cy: float) -> None:
    sol = min(max(0, round(cx - y.width / 2)), zemin.width - y.width)
    tepe = min(max(0, round(cy - y.height / 2)), zemin.height - y.height)
    zemin.alpha_composite(y, (sol, tepe))


def saydam(metin, oran=1.12, **k):
    def ciz(im):
        kutu = im.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox()
        satir = metin.count("\n") + 1
        boy = (kutu[3] - kutu[1]) / satir * oran
        y = sigdir(im.width - 2, min(im.height, kutu[3] - kutu[1] + 8), metin, boy, **k)
        renk = k.get("cizgiler") or ((k.get("gecis", (BEYAZ,))[0], 0),)
        yeni = Image.new("RGBA", im.size, renk[0][0] + (0,))
        koy(yeni, y, (kutu[0] + kutu[2]) / 2, (kutu[1] + kutu[3]) / 2)
        return yeni
    return ciz


def satirdan(metin, kutu, orta=False, **k):
    """Geçişli plaka: kutuyu her satırda sol kenar rengiyle doldurup yazar (kutu: oran)."""
    def ciz(im):
        x0, y0, x1, y1 = (round(kutu[i] * (im.width, im.height)[i % 2]) for i in range(4))
        yeni = im.copy()
        px, sp = im.load(), yeni.load()
        onceki = px[x0, y0]
        for y in range(y0, y1):
            zemin = px[x0, y]
            if orta:  # gümüş plaka: satırın harf olmayan (orta tonlu) piksellerinin ortancası
                ara = sorted((px[x, y] for x in range(x0, x1) if 130 < sum(px[x, y][:3]) / 3 < 222), key=sum)
                zemin = ara[len(ara) // 2] if ara else onceki
                onceki = zemin
            for x in range(x0, x1):
                sp[x, y] = zemin
        y = sigdir(x1 - x0, y1 - y0 + 6, metin, (y1 - y0) / (metin.count("\n") + 1) * 1.05, **k)
        koy(yeni, y, (x0 + x1) / 2, (y0 + y1) / 2)
        return yeni
    return ciz


def kabartma(metin, kutu):
    """Taş levhadaki oyma ARENA yazısı: harf bölgesi çevre taşıyla doldurulur."""
    def ciz(im):
        x0, y0, x1, y1 = (round(kutu[i] * (im.width, im.height)[i % 2]) for i in range(4))
        dolgu = im.crop((x0, y0, x1, y1))
        # levhanın yazısız üst ve alt şeritlerinden taş dokusu geçişi
        px = im.load()
        yeni = im.copy()
        sp = yeni.load()
        for x in range(x0, x1):
            u, v = px[x, y0 - 2], px[x, y1 + 1]
            for y in range(y0, y1):
                t = (y - y0) / (y1 - y0)
                sp[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(u, v))
        yumusak = yeni.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(3))
        yeni.paste(yumusak, (x0, y0))
        del dolgu
        y = sigdir(x1 - x0, y1 - y0 + 12, metin, (y1 - y0) * 1.0, gecis=((255, 255, 255), (235, 245, 255)),
                   cizgiler=(((140, 170, 200), 3),))
        koy(yeni, y, (x0 + x1) / 2, (y0 + y1) / 2)
        return yeni
    return ciz


def kurdele(metin, boy, kavis, **k):
    """Yay biçiminde yazı: düz çizilip sütun sütun aşağı/yukarı kaydırılır."""
    def ciz(im, zemin=None):
        maske = im.getchannel("A").point(lambda v: 255 if v > 60 else 0)
        kutu = maske.getbbox()
        y = sigdir(kutu[2] - kutu[0], 80, metin, boy, **k)
        egri = Image.new("RGBA", (y.width, y.height + kavis), (0, 0, 0, 0))
        for x in range(y.width):
            t = (x - y.width / 2) / (y.width / 2)
            egri.paste(y.crop((x, 0, x + 1, y.height)), (x, round(kavis * t * t)))
        yeni = Image.new("RGBA", im.size, (0, 0, 0, 0))
        koy(yeni, egri, (kutu[0] + kutu[2]) / 2, (kutu[1] + kutu[3]) / 2)
        return yeni
    return ciz


def bayrakta(metin, bos):
    """Kurdeleli YENİ REKOR: yazısız kurdele dokusunun (156) üstüne yay biçiminde yazılır."""
    y = sigdir(190, 60, metin, 28, gecis=((255, 250, 80), (255, 150, 0)), cizgiler=((KOYU, 3),))
    egri = Image.new("RGBA", (y.width, y.height + 10), (0, 0, 0, 0))
    for x in range(y.width):
        t = (x - y.width / 2) / (y.width / 2)
        egri.paste(y.crop((x, 0, x + 1, y.height)), (x, round(10 * t * t)))
    kutu = bos.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox()
    yeni = bos.copy()
    koy(yeni, egri, (kutu[0] + kutu[2]) / 2, (kutu[1] + kutu[3]) / 2)
    return yeni


def ici_bos(metin):
    """Yalnız dış çizgiden oluşan yazı."""
    def ciz(im):
        dis = saydam(metin, gecis=(BEYAZ,), cizgiler=((BEYAZ, 3),))(im)
        ic = saydam(metin, gecis=(BEYAZ,), cizgiler=())(im)
        kutu_d, kutu_i = dis.getchannel("A").getbbox(), ic.getchannel("A").getbbox()
        icerik = ic.crop(kutu_i).resize((kutu_d[2] - kutu_d[0] - 6, kutu_d[3] - kutu_d[1] - 6), Image.LANCZOS)
        delik = Image.new("L", im.size)
        delik.paste(icerik.getchannel("A"), (kutu_d[0] + 3, kutu_d[1] + 3))
        dis.putalpha(ImageChops.subtract(dis.getchannel("A"), delik))
        return dis
    return ciz


def sallan(im):
    """182: beyaz zeminli örnek resimdeki BULL'S-EYE!"""
    yeni = im.copy()
    ImageDraw.Draw(yeni).rectangle((103, 5, 297, 50), fill=(255, 255, 255, 255))
    y = sigdir(185, 44, "TAM İSABET!", 34, gecis=((255, 240, 60), (255, 60, 0)), cizgiler=((KOYU, 2),))
    koy(yeni, y, 200, 28)
    return yeni


SARI = ((255, 245, 90), (255, 150, 0))
ATES = ((255, 250, 110), (255, 150, 0), (235, 30, 0))
KIRMIZI = ((255, 120, 110), (215, 20, 20))
ISABET = saydam("TAM İSABET!", gecis=ATES, cizgiler=((BEYAZ, 1), (KOYU, 3)))
REKOR = ((255, 245, 120), (200, 140, 10))
ARENA_KIRMIZI = saydam("ARENA", gecis=((235, 80, 20), (150, 10, 0)), cizgiler=(((255, 190, 60), 2), ((90, 0, 0), 2)))
CIZIM = {
    0: saydam("TAKIM BONUSU!", gecis=((255, 200, 215), (240, 80, 140)), cizgiler=((BEYAZ, 2), ((170, 10, 70), 2))),
    1: saydam("BAS", cizgiler=((SIYAH, 6),), oran=.92),
    11: saydam("ÖZEL\nBONUS!", gecis=((255, 250, 170), (255, 190, 0)), cizgiler=(((20, 60, 200), 4),)),
    24: kabartma("GERÇEK ARENA", (.07, .18, .93, .82)),
    27: kabartma("ARENA", (.07, .18, .93, .82)),
    25: saydam("GERÇEK ARENA", gecis=((235, 80, 20), (150, 10, 0)), cizgiler=(((255, 190, 60), 2), ((90, 0, 0), 2))),
    28: ARENA_KIRMIZI,
    26: saydam("Bayıldığın Tur", gecis=((235, 245, 255), (140, 170, 220)), cizgiler=(((40, 50, 100), 4),)),
    31: saydam("ZAFER!", gecis=((255, 230, 60), (240, 60, 0)), cizgiler=(((110, 20, 0), 4),)),
    46: saydam("SKOR DÖKÜMÜ", gecis=SARI, cizgiler=((BEYAZ, 2), ((120, 60, 0), 2))),
    54: saydam("YENİ REKOR!", gecis=REKOR, cizgiler=((KOYU, 1),)),
    58: saydam("UZMAN İPUÇLARI", gecis=((255, 255, 255), (255, 180, 180)), cizgiler=((BEYAZ, 2), ((200, 20, 30), 4))),
    59: saydam("REHBER", gecis=((255, 255, 255), (170, 220, 255)), cizgiler=((BEYAZ, 2), ((20, 80, 210), 4))),
    62: saydam("Tebrikler!", gecis=KIRMIZI, cizgiler=((BEYAZ, 1), ((120, 10, 0), 2))),
    64: saydam("Ekstra Mod %100 Tamam", gecis=((255, 190, 60), (220, 50, 0)), cizgiler=((BEYAZ, 2),)),
    65: saydam("HER AN DÖRT OYUNCU!", gecis=SARI, cizgiler=((BEYAZ, 1), ((120, 70, 0), 2))),
    68: saydam("Ana Mod %100 Tamam", gecis=((245, 240, 230), (150, 130, 120)), cizgiler=((BEYAZ, 2),)),
    69: saydam("SON MU?", gecis=((255, 250, 180), (255, 190, 40)), cizgiler=(((200, 120, 0), 2), (BEYAZ, 6))),
    72: saydam("SON", gecis=((200, 250, 255), (40, 170, 230)), cizgiler=(((0, 90, 170), 2), (BEYAZ, 4))),
    103: saydam("BAŞLA!", gecis=((255, 235, 80), (245, 120, 0)), cizgiler=(((190, 80, 0), 2), (BEYAZ, 5))),
    106: saydam("SÜRE DOLDU", gecis=((255, 150, 110), (220, 20, 0)), cizgiler=(((180, 70, 0), 2), (BEYAZ, 4))),
    141: saydam("Wii Kumandasını yatay tutun.", cizgiler=((SIYAH, 2),)),
    147: ici_bos("TAMAM"),
    148: saydam("TAMAM", gecis=((255, 255, 255), (150, 150, 150)), cizgiler=(((80, 80, 80), 3),)),
    149: saydam("SÜRE DOLDU", gecis=((170, 90, 50), (70, 35, 20)), cizgiler=((BEYAZ, 4),)),
    153: ISABET, 165: ISABET, 167: ISABET, 169: ISABET,
    154: saydam("ISKA", cizgiler=((SIYAH, 4),)),
    157: kurdele("YENİ REKOR!", 30, 10, gecis=SARI, cizgiler=(((200, 60, 220), 3), (KOYU, 2))),
    161: saydam("SONUÇ", cizgiler=((SIYAH, 5),), aralik=.55),
    164: saydam("HEP TAM İSABET!", gecis=ATES, cizgiler=((BEYAZ, 1), (KOYU, 4))),
    168: saydam("HEP", gecis=((255, 90, 80), (190, 0, 0)), cizgiler=(((255, 220, 150), 2), (KOYU, 3))),
    170: saydam("TEK\nVURUŞ!", gecis=((20, 20, 20),), cizgiler=((BEYAZ, 3),)),
    171: saydam("ÜST ÜSTE!", gecis=((255, 150, 60), (250, 90, 0)), cizgiler=((KOYU, 3),)),
    172: saydam("ÜST ÜSTE!", gecis=((255, 150, 60), (250, 90, 0)), cizgiler=((KOYU, 3),)),
    173: saydam("OLMADI...", gecis=((100, 100, 100), (0, 0, 0)), cizgiler=((BEYAZ, 2), ((80, 80, 80), 2))),
    182: sallan,
    238: satirdan("ARENA", (.08, .5, .92, .86), orta=True, cizgiler=(((70, 80, 90), 3),)),
    239: satirdan("ARENA", (.08, .46, .92, .82), orta=True, cizgiler=(((70, 80, 90), 3),)),
    245: satirdan("GERÇEK ARENA", (.06, .49, .94, .86), cizgiler=(((100, 60, 0), 3),)),
}
BOLUNMUS = (116, 115, "Bir Enerji Küresi buldun!")  # tek cümle iki dokuya bölünmüş (sol, sağ)


def dokular(kok: Path):
    """Numaralar: ada göre .cmp dosyaları, tekil yatay dokular."""
    gorulen, n = set(), 0
    for p in sorted(kok.rglob("*.cmp")):
        d, _ = G.S.coz(p.read_bytes())
        for a, o, z, w, h, f, pl in G.dokular(d):
            if a not in gorulen and w >= 64 and 20 <= h <= 400 and w >= h * 1.4:
                gorulen.add(a)
                yield n, d[o:o + z], w, h, f, pl
                n += 1


def main() -> None:
    onizle = sys.argv[sys.argv.index("--onizle") + 1] if "--onizle" in sys.argv else None
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar(ID6, ["+*EU_ENG*"], Path(gecici))
        hepsi = {n: (veri, w, h, f, pl) for n, veri, w, h, f, pl in dokular(kok)}
        ac = {n: G.ac(*hepsi[n]) for n in [*CIZIM, *BOLUNMUS[:2], 155, 156]}
        sonuclar = {n: ciz(ac[n]) for n, ciz in CIZIM.items()}
        sonuclar[155] = bayrakta("YENİ REKOR!", ac[156])
        sol, sag, metin = BOLUNMUS
        genis = Image.new("RGBA", (ac[sol].width + ac[sag].width, ac[sol].height))
        genis.paste(ac[sol], (0, 0))
        genis.paste(ac[sag], (ac[sol].width, 0))
        cumle = saydam(metin, oran=1.0, gecis=((255, 235, 80), (255, 170, 0)),
                       cizgiler=(((255, 245, 200), 3), ((110, 60, 0), 3)))(genis)
        sonuclar[sol] = cumle.crop((0, 0, ac[sol].width, cumle.height))
        sonuclar[sag] = cumle.crop((ac[sol].width, 0, cumle.width, cumle.height))
        yeni, ciftler = {}, []
        for n, son in sorted(sonuclar.items()):
            veri, w, h, f, pl = hepsi[n]
            fark = ImageChops.difference(ac[n], son).split()
            maske = fark[0]
            for k in fark[1:]:
                maske = ImageChops.lighter(maske, k)
            yeni[veri] = G.kodla(son, veri, f, pl, maske.point(lambda v: 255 if v > 6 else 0))
            ciftler.append((n, ac[n], G.ac(yeni[veri], w, h, f, pl)))
        yazilan = []
        for p in sorted(kok.rglob("*.cmp")):
            ozgun, paketle = G.S.coz(p.read_bytes())
            if not any(v in ozgun for v in yeni):
                continue
            rel = p.relative_to(kok).as_posix()
            hedef = YAMA / ID6 / "files" / rel
            # daha önce yamalanmış arşiv (ör. kayış ekranı) varsa onun üstüne yazılır
            if hedef.is_file():
                ozgun, paketle = G.S.coz(hedef.read_bytes())
            duz = bytearray(ozgun)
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
        s = Image.new("RGB", (1600, 5200), (90, 70, 110))
        x = y = sat = 0
        for n, once, sonra in ciftler:
            en, boy = once.width * 2 + 20, once.height + 16
            if x + en > 1600:
                x, y, sat = 0, y + sat, 0
            ImageDraw.Draw(s).text((x, y), str(n), fill=(255, 255, 0))
            s.paste(once, (x, y + 12), once)
            s.paste(sonra, (x + once.width + 6, y + 12), sonra)
            x, sat = x + en, max(sat, boy)
        s.crop((0, 0, 1600, y + sat + 4)).save(onizle)


if __name__ == "__main__":
    main()
