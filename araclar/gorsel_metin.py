#!/usr/bin/env python3
"""Görsele gömülü İngilizce yazıları, özgün dokunun stiliyle Türkçe olarak yeniden çizer.

    python -X utf8 araclar/gorsel_metin.py --tara [--id ID6]     # imajdan hedef dosyaları bul (E:\\wbfs)
    python -X utf8 araclar/gorsel_metin.py [--id ID6]            # yamayı üret
    python -X utf8 araclar/gorsel_metin.py --dogrula [--id ID6]  # salt okunur, imaj gerekmez
    ... --onizle DIZIN                                           # üretirken önce/sonra görselleri yaz

Yapılandırma `gorsel_metin.json`: oyun başına `desen` (taranacak wit dosya desenleri),
`yazilar` (özgün doku özeti -> metin), `metinler` (yerleşim içindeki metin -> Türkçesi) ve `--tara` ile doldurulan `dosyalar`.
Yazı kaydı: {"tr": "SATIR\\nSATIR", "kutu": [x0, y0, x1, y1]?} ya da parçalar için {"bolumler": [[x0, x1, "METİN"]]}; hazır görsel için {"resim": "gorsel_resim/ad.png"}. `kutu` yoksa doku saydam zeminli
yazı sayılır ve baştan çizilir; varsa kutudaki eski yazı zeminden silinip yenisi oraya yazılır.
"""
from __future__ import annotations

import argparse
import json
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import strap_ortak as S

ARAC = Path(__file__).resolve().parent
MANIFEST = ARAC / "gorsel_metin.json"
FONT = Path("C:/Windows/Fonts/ROCKEB.TTF")
BOYANABILIR = (0, 2, 3, 4, 5, 6, 8, 9, 14)


# --- GX dokuları -------------------------------------------------------------
def _565(v):
    return ((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31, 255)


def _5a3(v):
    if v & 0x8000:
        return ((v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31, 255)
    return ((v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17, (v >> 12 & 7) * 255 // 7)


def _to5a3(c) -> int:
    r, g, b, a = c
    if a >= 0xE0:
        return 0x8000 | (r >> 3) << 10 | (g >> 3) << 5 | b >> 3
    return (a >> 5) << 12 | (r >> 4) << 8 | (g >> 4) << 4 | b >> 4


def paletler(duz: bytes) -> dict:
    """Düz verideki TPL'ler: görsel veri konumu -> RGBA palet."""
    sonuc, i = {}, 0
    while (i := duz.find(b"\x00\x20\xaf\x30", i)) >= 0:
        n, tablo = struct.unpack_from(">II", duz, i + 4)
        if 0 < n < 512:
            for k in range(n):
                img, pal = struct.unpack_from(">II", duz, i + tablo + 8 * k)
                if not pal:
                    continue
                say, _, _, fmt, veri = struct.unpack_from(">HBBII", duz, i + pal)
                ham = struct.unpack_from(f">{say}H", duz, i + veri)
                if fmt == 0:
                    renk = [((v & 255),) * 3 + (v >> 8,) for v in ham]
                else:
                    renk = [(_565 if fmt == 1 else _5a3)(v) for v in ham]
                sonuc[i + int.from_bytes(duz[i + img + 8:i + img + 12], "big")] = renk
        i += 4
    return sonuc


def _karolar(w: int, h: int, fmt: int):
    """Doku veri sırasındaki (x, y) koordinatları; CMPR için 4×4 blok köşeleri."""
    bw, bh = (8, 8) if fmt in (0, 8, 14) else (8, 4) if fmt in (2, 9) else (4, 4)
    for by in range(0, h, bh):
        for bx in range(0, w, bw):
            if fmt == 14:
                for sy, sx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                    yield bx + sx, by + sy
            else:
                for k in range(bw * bh):
                    yield bx + k % bw, by + k // bw


def ac(veri: bytes, w: int, h: int, fmt: int, palet: list | None) -> Image.Image:
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for n, (x, y) in enumerate(_karolar(w, h, fmt)):
        if fmt == 14:
            c0, c1, bit = struct.unpack_from(">HHI", veri, 8 * n)
            a, b = _565(c0), _565(c1)
            if c0 > c1:
                p = [a, b, tuple((2 * i + j) // 3 for i, j in zip(a, b)),
                     tuple((i + 2 * j) // 3 for i, j in zip(a, b))]
            else:
                p = [a, b, tuple((i + j) // 2 for i, j in zip(a, b)), (0, 0, 0, 0)]
            for k in range(16):
                if x + k % 4 < w and y + k // 4 < h:
                    px[x + k % 4, y + k // 4] = p[bit >> (30 - 2 * k) & 3]
            continue
        if x >= w or y >= h:
            continue
        if fmt == 0:  # I4: tek kanal hem renk hem saydamlık
            v = (veri[n // 2] >> (4 if n % 2 == 0 else 0) & 15) * 17
            px[x, y] = (v, v, v, v)
        elif fmt == 8:
            i = veri[n // 2] >> (4 if n % 2 == 0 else 0) & 15
            px[x, y] = palet[i] if i < len(palet) else (0, 0, 0, 0)
        elif fmt == 9:
            px[x, y] = palet[veri[n]] if veri[n] < len(palet) else (0, 0, 0, 0)
        elif fmt == 2:  # IA4
            a, i = (veri[n] >> 4) * 17, (veri[n] & 15) * 17
            px[x, y] = (i, i, i, a)
        elif fmt == 3:
            a, i = veri[2 * n], veri[2 * n + 1]
            px[x, y] = (i, i, i, a)
        elif fmt == 6:
            o, k = n // 16 * 64, n % 16
            px[x, y] = (veri[o + 2 * k + 1], veri[o + 32 + 2 * k], veri[o + 33 + 2 * k], veri[o + 2 * k])
        else:
            v = veri[2 * n] << 8 | veri[2 * n + 1]
            px[x, y] = (_565 if fmt == 4 else _5a3)(v)
    return im


def kodla(im: Image.Image, eski: bytes, fmt: int, palet: list | None, degisen: Image.Image) -> bytes:
    """`degisen` maskesindeki pikselleri yazar; diğer baytlar aynen kalır."""
    yeni = bytearray(eski)
    px, dp = im.load(), degisen.load()
    w, h = im.size
    onbellek: dict = {}

    def yakin(c):
        if c not in onbellek:
            a = c[3] / 255
            onbellek[c] = min(range(len(palet)), key=lambda i: (
                (c[3] - palet[i][3]) ** 2 * 3
                + sum(((u - v) * a) ** 2 for u, v in zip(c[:3], palet[i][:3]))))
        return onbellek[c]

    for n, (x, y) in enumerate(_karolar(w, h, fmt)):
        if fmt == 14:
            if x >= w or y >= h or not any(
                    dp[x + i, y + j] for i in range(4) for j in range(4) if x + i < w and y + j < h):
                continue
            blok = [px[min(x + i, w - 1), min(y + j, h - 1)] for j in range(4) for i in range(4)]
            opak = [p[:3] for p in blok if p[3] >= 128]
            if len(opak) == 16:
                yeni[8 * n:8 * n + 8] = S.cmpr_blok(opak)
                continue
            if not opak:
                yeni[8 * n:8 * n + 8] = struct.pack(">HHI", 0, 0, 0xFFFFFFFF)
                continue
            uclar = max(opak, key=sum), min(opak, key=sum)
            c0, c1 = sorted((r >> 3) << 11 | (g >> 2) << 5 | b >> 3 for r, g, b in uclar)
            p = [_565(c0), _565(c1)]
            p.append(tuple((i + j) // 2 for i, j in zip(*p)))
            bit = 0
            for q in blok:
                bit = bit << 2 | (3 if q[3] < 128 else
                                  min(range(3), key=lambda i: sum((a - b) ** 2 for a, b in zip(p[i], q))))
            yeni[8 * n:8 * n + 8] = struct.pack(">HHI", c0, c1, bit)
            continue
        if x >= w or y >= h or not dp[x, y]:
            continue
        c = px[x, y]
        if fmt == 0:
            kay = 4 if n % 2 == 0 else 0
            yeni[n // 2] = yeni[n // 2] & ~(15 << kay) & 255 | round(c[3] / 17) << kay
        elif fmt == 8:
            kay = 4 if n % 2 == 0 else 0
            yeni[n // 2] = yeni[n // 2] & ~(15 << kay) & 255 | yakin(c) << kay
        elif fmt == 9:
            yeni[n] = yakin(c)
        elif fmt == 2:
            yeni[n] = round(c[3] / 17) << 4 | round(sum(c[:3]) / 51)
        elif fmt == 3:
            yeni[2 * n], yeni[2 * n + 1] = c[3], sum(c[:3]) // 3
        elif fmt == 6:
            o, k = n // 16 * 64, n % 16
            yeni[o + 2 * k], yeni[o + 2 * k + 1] = c[3], c[0]
            yeni[o + 32 + 2 * k], yeni[o + 33 + 2 * k] = c[1], c[2]
        elif fmt == 4:
            yeni[2 * n:2 * n + 2] = struct.pack(">H", (c[0] >> 3) << 11 | (c[1] >> 2) << 5 | c[2] >> 3)
        else:
            yeni[2 * n:2 * n + 2] = struct.pack(">H", _to5a3(c))
    return bytes(yeni)


# --- Stil ve çizim -----------------------------------------------------------
def _uzaklik(c, d) -> int:
    return sum(abs(a - b) for a, b in zip(c[:3], d[:3]))


def _ortanca(renkler: list) -> tuple:
    return tuple(sorted(c[i] for c in renkler)[len(renkler) // 2] for i in range(3))


def stil(im: Image.Image) -> dict:
    """Saydam zeminli yazının dış çizgi rengi/kalınlığı, dolgu geçişi ve mürekkep kutusu."""
    alfa = im.getchannel("A").point(lambda v: 255 if v > 127 else 0)
    kutu = alfa.getbbox()
    px = im.load()
    katmanlar, kalan = [], alfa
    for _ in range(16):
        ic = kalan.filter(ImageFilter.MinFilter(3))
        halka = ImageChops.subtract(kalan, ic)
        noktalar = [px[x, y] for y in range(kutu[1], kutu[3]) for x in range(kutu[0], kutu[2])
                    if halka.getpixel((x, y))]
        if not noktalar:
            break
        katmanlar.append((noktalar, halka))
        kalan = ic
    cizgi = _ortanca(katmanlar[min(1, len(katmanlar) - 1)][0])
    kalinlik = 0
    for noktalar, _ in katmanlar:
        if sum(_uzaklik(c, cizgi) > 120 for c in noktalar) > len(noktalar) * 0.5:
            break
        kalinlik += 1
    if kalinlik >= len(katmanlar):  # dış çizgisiz düz yazı
        kalinlik = 0
    ic = alfa
    for _ in range(kalinlik + 1 if kalinlik else 0):
        ic = ic.filter(ImageFilter.MinFilter(3))
    satirlar, adet = {}, {}
    ip = ic.load()
    for y in range(kutu[1], kutu[3]):
        renk = [px[x, y] for x in range(kutu[0], kutu[2])
                if ip[x, y] and (not kalinlik or _uzaklik(px[x, y], cizgi) > 120)]
        if renk:
            satirlar[y], adet[y] = _ortanca(renk), len(renk)
    # Seyrek satırlar (kenar yumuşatma artıkları) geçişin uçlarını bozar.
    satirlar = {y: c for y, c in satirlar.items() if adet[y] >= max(adet.values()) * 0.25}
    if not satirlar:
        satirlar = {kutu[1]: cizgi}
    ys = sorted(satirlar)
    return {"kutu": kutu, "cizgi": cizgi, "kalinlik": kalinlik, "gecis": [satirlar[y] for y in ys],
            "dolgu_yuksekligi": ys[-1] - ys[0] + 1}


ISARET_FONT = Path("C:/Windows/Fonts/ariblk.ttf")
# Rockwell'de olmayan harfler: (taban harf, Arial Black'ten işaret, işaret üstte mi)
BIRLESIK = {"İ": ("I", ".", True), "Ğ": ("G", "\u02d8", True), "ğ": ("g", "\u02d8", True),
            "Ş": ("S", "\u00b8", False), "ş": ("s", "\u00b8", False)}


def _murekkep(harf: str, font) -> tuple:
    """Harfin taban çizgisi başlangıcına göre sıkı mürekkep kutusu."""
    n = int(font.size)
    m = Image.new("L", (4 * n, 4 * n))
    ImageDraw.Draw(m).text((n, 2 * n), harf, font=font, fill=255, anchor="ls")
    x0, y0, x1, y1 = m.getbbox()
    return x0 - n, y0 - 2 * n, x1 - n, y1 - 2 * n


def _metin_maskesi(metin: str, boyut: int, kalinlik: int):
    """(dolgu maskesi, dış çizgi maskesi, satırların (üst, taban çizgisi) bantları); ortalı çok satır."""
    font = ImageFont.truetype(str(FONT), boyut)
    isaret = ImageFont.truetype(str(ISARET_FONT), boyut)
    satirlar = metin.split("\n")
    enler = [sum(font.getlength(BIRLESIK.get(c, (c,))[0]) for c in s) for s in satirlar]
    cap = -font.getbbox("H", anchor="ls")[1]
    adim = int(cap * 1.75)
    pay = kalinlik + boyut
    en = int(max(enler)) + 2 * pay
    boy = adim * len(satirlar) + 2 * pay
    maskeler = [Image.new("L", (en, boy)), Image.new("L", (en, boy))]
    bantlar = []
    for n, satir in enumerate(satirlar):
        taban = pay + cap + n * adim
        bantlar.append((taban - cap, taban))
        for maske, k in zip(maskeler, (0, kalinlik)):
            ciz = ImageDraw.Draw(maske)
            x = (en - enler[n]) / 2
            for c in satir:
                harf, im_, ustte = BIRLESIK.get(c, (c, None, False))
                ciz.text((x, taban), harf, font=font, fill=255, anchor="ls", stroke_width=k, stroke_fill=255)
                if im_:
                    h = _murekkep(harf, font)
                    i = _murekkep(im_, isaret)
                    ix = x + (h[0] + h[2]) / 2 - (i[0] + i[2]) / 2
                    iy = taban + (h[1] - boyut // 14 - i[3] if ustte else -i[1] - boyut // 40)
                    if ustte and harf == "g":  # kulağı x yüksekliğini aşar; kavis o harflerin hizasına
                        iy = taban + _murekkep("o", font)[1] - boyut // 14 - i[3]
                    ciz.text((ix, iy), im_, font=isaret, fill=255, anchor="ls", stroke_width=k, stroke_fill=255)
                x += font.getlength(harf)
    kutu = maskeler[1].getbbox() or (0, 0, 1, 1)
    kutu = (max(0, kutu[0] - 1), max(0, kutu[1] - 1), min(en, kutu[2] + 1), min(boy, kutu[3] + 1))
    dolgu, dis = (x.crop(kutu) for x in maskeler)
    return dolgu, dis, [(a - kutu[1], b - kutu[1]) for a, b in bantlar]


def yazi_ciz(metin: str, alan: tuple, st: dict) -> Image.Image:
    """`alan` (en, boy) içine sığan, stile uygun RGBA yazı (4 kat çizilip küçültülür)."""
    en, boy = alan
    satir = metin.count("\n") + 1
    alt, ust = 8, max(9, boy * 4)
    while alt < ust:
        orta = (alt + ust + 1) // 2
        m = _metin_maskesi(metin, orta, st["kalinlik"] * 4)[1]
        if m.width <= en * 4 and m.height <= boy * 4:
            alt = orta
        else:
            ust = orta - 1
    tavan = st.get("azami_punto")
    if tavan:
        alt = min(alt, max(8, int(tavan * 4 * 1.15 / satir)))
    dolgu, dis, bantlar = _metin_maskesi(metin, alt, st["kalinlik"] * 4)
    gecis = st["gecis"]
    renk = Image.new("RGB", dolgu.size, gecis[-1])
    ciz = ImageDraw.Draw(renk)
    ust = 0
    for a, b in bantlar:  # her satır kendi dikey renk geçişini alır
        for y in range(ust, min(dolgu.height, b + (b - a) // 2)):
            oran = min(0.999, max(0.0, (y - a) / max(1, b - a)))
            ciz.line([(0, y), (dolgu.width, y)], fill=gecis[int(oran * len(gecis))])
        ust = b + (b - a) // 2
    taban = Image.new("RGB", dolgu.size, st["cizgi"])
    taban.paste(renk, (0, 0), dolgu)
    sonuc = taban.convert("RGBA")
    sonuc.putalpha(dis if st["kalinlik"] else dolgu)
    if st.get("ici_bos"):  # yalnız dış çizgisi olan harfler
        sonuc.putalpha(ImageChops.subtract(dis, dolgu))
    if st.get("golge"):  # [r, g, b, kayma]: yazının sağ altına düz gölge
        *g, k = st["golge"]
        k *= 4
        alt = Image.new("RGBA", (sonuc.width + k, sonuc.height + k), tuple(g) + (0,))
        alt.paste(tuple(g) + (255,), (k, k), dis)
        alt.alpha_composite(sonuc)
        sonuc = alt
    # RGB saydam pikselde de renkli kalsın diye kanallar ayrı küçültülür.
    boyut = (max(1, sonuc.width // 4), max(1, sonuc.height // 4))
    return Image.merge("RGBA", [k.resize(boyut, Image.LANCZOS) for k in sonuc.split()])


def _saydam_yazi(im: Image.Image, kayit: dict) -> Image.Image:
    st = stil(im)
    st.update({k: tuple(v) if k == "cizgi" else v for k, v in kayit.items() if k in ("kalinlik", "cizgi", "gecis", "ici_bos", "golge")})
    st["gecis"] = [tuple(c) for c in st["gecis"]]  # JSON'dan liste gelir
    x0, y0, x1, y1 = st["kutu"]
    if "bolumler" in kayit:  # araya sayı/tuş simgesi giren yazılar: her parça kendi yatay aralığında
        sonuc = Image.new("RGBA", im.size, st["cizgi"] + (0,))
        pay = max(2, (y1 - y0) // 6)
        ust, alt = max(0, y0 - pay), min(im.height, y1 + pay)
        for sol, sag, parca in kayit["bolumler"]:
            yazi = yazi_ciz(parca, (sag - sol, alt - ust), st)
            sonuc.paste(yazi, ((sol + sag - yazi.width) // 2, ust + (alt - ust - yazi.height) // 2), None)
        return sonuc
    satir = kayit["tr"].count("\n") + 1
    # İşaretli büyük harfler için kutu dikeyde biraz genişler; yatayda dokunun tamamı kullanılabilir.
    pay = max(2, (y1 - y0) // (6 * satir))
    ust, alt = max(0, y0 - pay), min(im.height, y1 + pay)
    yazi = yazi_ciz(kayit["tr"], (im.width - 2, alt - ust), st)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    sol = min(max(0, cx - yazi.width // 2), im.width - yazi.width)
    tepe = min(max(ust, cy - yazi.height // 2), alt - yazi.height)
    sonuc = Image.new("RGBA", im.size, st["cizgi"] + (0,))
    sonuc.paste(yazi, (sol, tepe), None)
    return sonuc


def _satir_zeminli_yazi(im: Image.Image, kayit: dict) -> Image.Image:
    """Düz renkli düğmeler: kutunun her satırını o satırın zemin rengiyle doldurup yazar."""
    x0, y0, x1, y1 = kayit["kutu"]
    renk, cizgi = tuple(kayit["renk"]), tuple(kayit["cizgi"])
    px = im.load()
    sonuc = im.copy()
    ciz = ImageDraw.Draw(sonuc)
    onceki = None
    for y in range(y0, y1):
        zemin = [px[x, y] for x in range(x0, x1)
                 if _uzaklik(px[x, y], renk) > 150 and _uzaklik(px[x, y], cizgi) > 60]
        if zemin:
            onceki = _ortanca(zemin) + (255,)
        if onceki:
            ciz.line([(x0, y), (x1 - 1, y)], fill=onceki)
    st = {"kalinlik": kayit.get("kalinlik", 2), "cizgi": cizgi, "gecis": [renk]}
    yazi = yazi_ciz(kayit["tr"], (x1 - x0, y1 - y0), st)
    sonuc.alpha_composite(yazi, ((x0 + x1 - yazi.width) // 2, (y0 + y1 - yazi.height) // 2))
    return sonuc


def _zeminli_yazi(im: Image.Image, kayit: dict) -> Image.Image:
    """Kutudaki yazıyı satır satır kenar renkleriyle doldurup Türkçesini aynı renkle yazar."""
    if kayit.get("zemin") == "satir":
        return _satir_zeminli_yazi(im, kayit)
    x0, y0, x1, y1 = kayit["kutu"]
    px = im.load()
    sonuc = im.copy()
    sp = sonuc.load()
    yazi_renkleri, maske = [], Image.new("L", im.size)
    mp = maske.load()
    for y in range(y0, y1):
        sol, sag = px[x0, y], px[x1 - 1, y]
        for x in range(x0, x1):
            t = (x - x0) / max(1, x1 - 1 - x0)
            zemin = tuple(round(a + (b - a) * t) for a, b in zip(sol, sag))
            if _uzaklik(px[x, y], zemin) > kayit.get("esik", 60):
                mp[x, y] = 255
    maske = maske.filter(ImageFilter.MaxFilter(5))
    mp = maske.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not mp[x, y]:
                continue
            a = next((i for i in range(x - 1, x0 - 1, -1) if not mp[i, y]), None)
            b = next((i for i in range(x + 1, x1) if not mp[i, y]), None)
            u = px[a, y] if a is not None else px[x0, y]
            v = px[b, y] if b is not None else px[x1 - 1, y]
            t = (x - (a if a is not None else x0)) / max(1, (b if b is not None else x1 - 1) - (a if a is not None else x0))
            sp[x, y] = tuple(round(i + (j - i) * t) for i, j in zip(u, v))
    for y in range(y0, y1):
        for x in range(x0, x1):
            if mp[x, y] and _uzaklik(px[x, y], sp[x, y]) > 90:
                yazi_renkleri.append(px[x, y])
    if not yazi_renkleri:
        raise ValueError("Kutuda yazı bulunamadı")
    # En sık görülen belirgin renk dolgu, ondan en uzak yaygın renk gölge/çizgi sayılır.
    sayac: dict = {}
    for c in yazi_renkleri:
        k = tuple(v // 24 for v in c[:3])
        sayac.setdefault(k, []).append(c)
    gruplar = sorted(sayac.values(), key=len, reverse=True)
    dolgu = tuple(kayit.get("renk") or _ortanca(gruplar[0]))
    digerleri = [g for g in gruplar[1:6] if _uzaklik(_ortanca(g), dolgu) > 150]
    golge = tuple(kayit.get("cizgi") or (_ortanca(digerleri[0]) if digerleri else dolgu))
    kalinlik = kayit.get("kalinlik", 2 if golge != dolgu else 0)
    st = {"kalinlik": kalinlik, "cizgi": golge, "gecis": [dolgu]}
    yazi = yazi_ciz(kayit["tr"], (x1 - x0, y1 - y0), st)
    sonuc.alpha_composite(yazi, ((x0 + x1 - yazi.width) // 2, (y0 + y1 - yazi.height) // 2))
    return sonuc


def doku_boya(veri: bytes, w: int, h: int, fmt: int, palet, kayit: dict):
    """(yeni doku baytları, önceki görsel, sonraki görsel)."""
    im = ac(veri, w, h, fmt, palet)
    if "resim" in kayit:  # önceden hazırlanmış görsel (örn. başka yazı tipiyle dizilmiş başlık)
        yeni = Image.open(ARAC / kayit["resim"]).convert("RGBA")
        if yeni.size != im.size:
            raise ValueError(f"{kayit['resim']}: boyut {yeni.size}, doku {im.size}")
        degisen = Image.new("L", im.size, 255)
    elif "kutu" in kayit:
        yeni = _zeminli_yazi(im, kayit)
        x0, y0, x1, y1 = kayit["kutu"]
        degisen = Image.new("L", im.size)
        degisen.paste(255, (x0, y0, x1, y1))
    else:
        yeni = _saydam_yazi(im, kayit)
        degisen = Image.new("L", im.size, 255)
    if "koru" in kayit:  # bu sütundan sağı (tuş simgesi) özgün kalır
        k = kayit["koru"]
        yeni.paste(im.crop((k, 0, w, h)), (k, 0))
        degisen.paste(0, (k, 0, w, h))
    cikti = kodla(yeni, veri, fmt, palet, degisen)
    return cikti, im, ac(cikti, w, h, fmt, palet)


def dokular(duz: bytes):
    """(anahtar, başlangıç, uzunluk, en, boy, biçim, palet) — boyanabilir her doku."""
    palet = paletler(duz)
    for _, _, o, z in S.yapraklar(duz):
        try:
            w, h, fmt = S._gorsel_bilgisi(duz, o)
        except (ValueError, struct.error, IndexError, KeyError):  # rastlantısal TPL imzası
            continue
        if fmt not in BOYANABILIR or (fmt in (8, 9) and o not in palet):
            continue
        ek = repr(palet[o]).encode() if fmt in (8, 9) else b""
        yield S.sha(duz[o:o + z] + ek), o, z, w, h, fmt, palet.get(o)


def boya(kaynak: bytes, yazilar: dict, onizleme: list | None = None, metinler: dict | None = None):
    """(yeni dosya baytları, boyanan doku anahtarları ve değişen metinler)."""
    duz, paketle = S.coz(kaynak)
    yeni, anahtarlar = bytearray(duz), []
    for anahtar, o, z, w, h, fmt, palet in dokular(duz):
        kayit = yazilar.get(anahtar)
        if kayit:
            veri, once, sonra = doku_boya(duz[o:o + z], w, h, fmt, palet, kayit)
            yeni[o:o + z] = veri
            anahtarlar.append(anahtar)
            if onizleme is not None:
                onizleme.append((anahtar, once, sonra))
    bulunan: set = set()
    yeni = metin_degistir(bytes(yeni), metinler or {}, bulunan)
    anahtarlar += sorted(bulunan)
    if not anahtarlar:
        return kaynak, []
    cikti = paketle(bytes(yeni))
    if S.coz(cikti)[0] != S.coz(paketle(S.coz(cikti)[0]))[0] or not S.coz(cikti)[0]:
        raise ValueError("Yeniden paketlenen dosya geri açılamadı")
    return cikti, anahtarlar


# --- Yerleşim (brlyt) içine gömülü metinler ------------------------------------
def _brlyt(b: bytes, metinler: dict, bulunan: set) -> bytes:
    """`txt1` bölümlerindeki metinleri değiştirir; sığmayan metin için bölüm büyütülür."""
    p = int.from_bytes(b[12:14], "big")
    govde, degisti = [], False
    for _ in range(int.from_bytes(b[14:16], "big")):
        boy = int.from_bytes(b[p + 4:p + 8], "big")
        bolum = b[p:p + boy]
        if bolum[:4] == b"txt1":
            uzun = int.from_bytes(bolum[0x4E:0x50], "big")
            of = int.from_bytes(bolum[0x58:0x5C], "big")
            eski = bolum[of:of + uzun].decode("utf-16-be", "replace").rstrip("\0")
            if eski in metinler:
                ham = (metinler[eski] + "\0").encode("utf-16-be")
                yeni = bytearray(bolum[:of]) + ham
                yeni += bytes(max(-len(yeni) % 4, boy - len(yeni)))
                struct.pack_into(">HH", yeni, 0x4C, max(len(ham), int.from_bytes(bolum[0x4C:0x4E], "big")), len(ham))
                struct.pack_into(">I", yeni, 4, len(yeni))
                bolum, degisti = bytes(yeni), True
                bulunan.add(eski)
        govde.append(bolum)
        p += boy
    if not degisti:
        return b
    sonuc = bytearray(b[:int.from_bytes(b[12:14], "big")] + b"".join(govde))
    struct.pack_into(">I", sonuc, 8, len(sonuc))
    return bytes(sonuc)


def metin_degistir(duz: bytes, metinler: dict, bulunan: set) -> bytes:
    """U8 arşivindeki tüm brlyt üyelerine `metinler` eşlemesini uygular."""
    if duz[:4] != b"\x55\xaa\x38\x2d" or not metinler:
        return duz
    kok = int.from_bytes(duz[4:8], "big")
    say = int.from_bytes(duz[kok + 8:kok + 12], "big")
    uyeler, degisti = [], False
    for i in range(1, say):
        e = kok + 12 * i
        t, o, z = struct.unpack_from(">III", duz, e)
        if t >> 24:
            continue
        veri = duz[o:o + z]
        yeni = _brlyt(veri, metinler, bulunan) if veri[:4] == b"RLYT" else veri
        degisti |= yeni != veri
        uyeler.append((e, yeni))
    if not degisti:
        return duz
    sonuc = bytearray(duz[:int.from_bytes(duz[12:16], "big")])
    for e, veri in uyeler:
        sonuc += bytes(-len(sonuc) % 32)
        struct.pack_into(">II", sonuc, e + 4, len(sonuc), len(veri))
        sonuc += veri
    return bytes(sonuc)


# --- Dosya ve XML ------------------------------------------------------------
def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def kaydet(m: dict) -> None:
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _cikar(id6: str, desenler: list, hedef: Path) -> Path:
    imaj = next(S.WBFS.glob(f"*/{id6}.wbfs"))
    komut = [str(ARAC / "wit/wit.exe"), "extract", str(imaj), "--psel", "data", "--pmode", "none", "--overwrite"]
    for d in desenler:
        komut += ["--files", d]
    subprocess.run(komut + ["--dest", str(hedef)], check=True, capture_output=True)
    return next(p for p in hedef.rglob("files") if p.is_dir())


def uret(id6: str, tara: bool = False, onizleme: list | None = None) -> int:
    m = manifest()
    oyun = m[id6]
    riivo = S.oyun_klasoru(id6) / "yama/riivolution"
    with tempfile.TemporaryDirectory() as gecici:
        if tara:
            kok = _cikar(id6, oyun["desen"], Path(gecici))
            adaylar = ["/" + p.relative_to(kok).as_posix() for p in sorted(kok.rglob("*")) if p.is_file()]
        else:
            adaylar = sorted(oyun["dosyalar"])
            kok = _cikar(id6, [f"+/files{d}" for d in adaylar], Path(gecici))
        dosyalar, kullanilan = {}, set()
        for disc in adaylar:
            kaynak = (kok / disc.lstrip("/")).read_bytes()
            beklenen = oyun.get("dosyalar", {}).get(disc)
            if not tara and S.sha(kaynak) != beklenen["kaynak"]:
                raise ValueError(f"{id6}: özgün dosya farklı: {disc}")
            cikti, anahtarlar = boya(kaynak, oyun["yazilar"], onizleme, oyun.get("metinler"))
            if not anahtarlar:
                continue
            kullanilan.update(anahtarlar)
            hedef = riivo / id6 / "files" / disc.lstrip("/")
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(cikti)
            dosyalar[disc] = {"kaynak": S.sha(kaynak), "cikti": S.sha(cikti)}
    eksik = (set(oyun["yazilar"]) | set(oyun.get("metinler", {}))) - kullanilan
    if eksik:
        raise ValueError(f"{id6}: {len(eksik)} yazı/metin kaydı hiçbir dosyada bulunamadı: {sorted(eksik)[:3]}")
    oyun["dosyalar"] = dosyalar
    kaydet(m)
    xml = riivo / f"{id6}.xml"
    metin = xml.read_bytes()
    nl = b"\r\n" if b"\r\n" in metin else b"\n"
    satirlar = [f'    <file disc="{d}" external="{id6}/files{d}" />'.encode() + nl
                for d in dosyalar if f'disc="{d}"'.encode() not in metin]
    if satirlar:
        if metin.count(b"</patch>") != 1:
            raise ValueError(f"{id6}: XML'de tek </patch> bekleniyor")
        i = metin.rindex(b"\n", 0, metin.index(b"</patch>")) + 1
        xml.write_bytes(metin[:i] + b"".join(satirlar) + metin[i:])
    return len(dosyalar)


def dogrula(id6: str) -> int:
    oyun = manifest()[id6]
    riivo = S.oyun_klasoru(id6) / "yama/riivolution"
    eslemeler = {n.get("disc"): n.get("external")
                 for n in ET.parse(riivo / f"{id6}.xml").getroot().iter("file")}
    for disc, h in oyun["dosyalar"].items():
        if eslemeler.get(disc) != f"{id6}/files{disc}":
            raise ValueError(f"{id6}: XML eşlemesi yok: {disc}")
        if S.sha((riivo / id6 / "files" / disc.lstrip("/")).read_bytes()) != h["cikti"]:
            raise ValueError(f"{id6}: çıktı değişmiş: {disc}")
    return len(oyun["dosyalar"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--id", action="append")
    ap.add_argument("--tara", action="store_true")
    ap.add_argument("--dogrula", action="store_true")
    ap.add_argument("--onizle", type=Path)
    args = ap.parse_args()
    for id6 in args.id or manifest():
        if args.dogrula:
            print(id6, dogrula(id6), "görsel yazı dosyası doğrulandı")
            continue
        onizleme = [] if args.onizle else None
        print(id6, uret(id6, args.tara, onizleme), "görsel yazı dosyası yazıldı")
        if args.onizle:
            args.onizle.mkdir(parents=True, exist_ok=True)
            gorulen = set()
            for anahtar, once, sonra in onizleme:
                if anahtar in gorulen:
                    continue
                gorulen.add(anahtar)
                cift = Image.new("RGBA", (once.width * 2 + 8, once.height), (90, 110, 90, 255))
                cift.alpha_composite(once, (0, 0))
                cift.alpha_composite(sonra, (once.width + 8, 0))
                cift.save(args.onizle / f"{id6}_{anahtar[:12]}.png")


if __name__ == "__main__":
    main()
