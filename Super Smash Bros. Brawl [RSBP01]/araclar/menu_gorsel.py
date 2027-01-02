#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Brawl menü dokularındaki (TEX0, I4/I8/IA4/IA8) İngilizce yazıları Türkçe çizer.

Doku, özgün piksel baytlarının SHA-256'sı ile tanınır (ceviri/menu_gorsel.json); aynı
doku hangi arşivde geçiyorsa değişir. Boyut ve biçim aynı kalır.

Tablo sözdizimi: "/" satır, "|" yatayda ayrı parçalar (arada simge boşluğu olan yazılar),
"=" o parçayı özgün bırak.

Kullanım:
    python -X utf8 araclar/menu_gorsel.py KAYNAK_files [--onizleme dizin] [--dogrula]
"""
from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OYUN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OYUN.parent / "araclar"))
import strap_ortak as S  # noqa: E402

TABLO = OYUN / "ceviri" / "menu_gorsel.json"
CIKTI = OYUN / "yama" / "riivolution" / "RSBP01" / "files"
DOSYALAR = ("menu2/*_en.pac", "info2/*_en.pac",
            "menu/main/*_en.brres", "menu/collection/*_en.brres",
            "menu/result/*_en.brres", "menu/adventure/*_en.brres")
FONTLAR = {False: "C:/Windows/Fonts/arialbd.ttf", True: "C:/Windows/Fonts/timesbd.ttf"}
KARO = {0: (8, 8), 1: (8, 4), 2: (8, 4), 3: (4, 4)}
OLCEK = 4


# ------------------------------------------------------------ doku kodlama
def _sira(w, h, fmt):
    bw, bh = KARO[fmt]
    for ty in range(0, h, bh):
        for tx in range(0, w, bw):
            for y in range(ty, ty + bh):
                for x in range(tx, tx + bw):
                    yield x, y


def coz(b, w, h, fmt):
    """(parlaklık, alfa) düzlemleri."""
    I, A = Image.new("L", (w, h)), Image.new("L", (w, h))
    pi, pa = I.load(), A.load()
    for n, (x, y) in enumerate(_sira(w, h, fmt)):
        if x >= w or y >= h:
            continue
        if fmt == 0:
            v = a = (b[n // 2] >> 4 if n % 2 == 0 else b[n // 2] & 15) * 17
        elif fmt == 1:
            v = a = b[n]
        elif fmt == 2:
            a, v = (b[n] >> 4) * 17, (b[n] & 15) * 17
        else:
            a, v = b[2 * n], b[2 * n + 1]
        pi[x, y], pa[x, y] = v, a
    return I, A


def kodla(eski, I, A, fmt, degisen):
    """Yalnız `degisen` maskesindeki pikselleri yeniden yazar."""
    yeni = bytearray(eski)
    w, h = I.size
    pi, pa, dp = I.load(), A.load(), degisen.load()
    q = lambda v: (v * 15 + 127) // 255
    for n, (x, y) in enumerate(_sira(w, h, fmt)):
        if x >= w or y >= h or not dp[x, y]:
            continue
        v, a = pi[x, y], pa[x, y]
        if fmt == 0:
            k = n // 2
            yeni[k] = (yeni[k] & 0x0F) | q(v) << 4 if n % 2 == 0 else (yeni[k] & 0xF0) | q(v)
        elif fmt == 1:
            yeni[n] = v
        elif fmt == 2:
            yeni[n] = q(a) << 4 | q(v)
        else:
            yeni[2 * n], yeni[2 * n + 1] = a, v
    return bytes(yeni)


# ------------------------------------------------------------ yazı çizimi
def _bantlar(m, yatay):
    """Maskede dolu satır (yatay=True) ya da sütun aralıkları."""
    w, h = m.size
    n = h if yatay else w
    dolu = [m.crop((0, i, w, i + 1) if yatay else (i, 0, i + 1, h)).getextrema()[1] > 96 for i in range(n)]
    out, bas = [], None
    for i, d in enumerate(dolu + [False]):
        if d and bas is None:
            bas = i
        elif not d and bas is not None:
            out.append([bas, i])
            bas = None
    return out


def _satirlar(m):
    b = _bantlar(m, True)
    if not b:
        return b
    en = max(y1 - y0 for y0, y1 in b)
    i = 0
    while i < len(b) and len(b) > 1:  # nokta/aksan gibi ince bantları komşuya kat
        if b[i][1] - b[i][0] < 0.45 * en:
            j = i + 1 if i + 1 < len(b) else i - 1
            a, c = sorted((i, j))
            b[a:c + 1] = [[b[a][0], b[c][1]]]
        else:
            i += 1
    return b


def _metin_maskesi(metin, serif, cap):
    """`cap` yüksekliğinde (piksel) büyük harfli, sıkı kırpılmış maske ve büyük harf üstü payı."""
    boy = 100
    metin = metin.replace("∕", "/")
    f = ImageFont.truetype(FONTLAR[serif], boy)
    ch = -f.getbbox("H", anchor="ls")[1]
    gen = int(f.getlength(metin)) + 40
    m = Image.new("L", (gen, 200))
    ImageDraw.Draw(m).text((20, 140), metin, font=f, fill=255, anchor="ls")
    kutu = m.getbbox()
    k = cap * OLCEK / ch
    m = m.crop(kutu)
    return m.resize((max(1, round(m.width * k)), max(1, round(m.height * k))), Image.LANCZOS), (140 - ch - kutu[1]) * k, cap * OLCEK


def _yaz(hedef, metin, serif, alan, kutu, hiza):
    """`metin`i `kutu` (özgün yazı) yüksekliğinde, `alan` sınırları içinde çizer."""
    ax0, ay0, ax1, ay1 = alan
    x0, y0, x1, y1 = kutu
    cap = y1 - y0
    m, ust, cp = _metin_maskesi(metin, serif, cap)
    # aksan ve kuyruklarla birlikte alana sığdır
    azami_h, azami_w = (ay1 - ay0) * OLCEK, (ax1 - ax0) * OLCEK
    k = min(1.0, azami_h / m.height)
    if k < 1:
        m = m.resize((max(1, round(m.width * k)), max(1, round(m.height * k))), Image.LANCZOS)
        ust, cp = ust * k, cp * k
    if m.width > azami_w:
        kx = azami_w / m.width
        ky = min(1.0, kx / 0.62)  # yatayda en çok 0,62'ye kadar sıkıştır, gerisini birlikte küçült
        m = m.resize((max(1, int(azami_w)), max(1, round(m.height * ky))), Image.LANCZOS)
        ust, cp = ust * ky, cp * ky
    py = (y0 + y1) / 2 * OLCEK - (ust + cp / 2)
    py = max(ay0 * OLCEK, min(py, ay1 * OLCEK - m.height))
    if hiza == "sol":
        px = x0 * OLCEK
    elif hiza == "sag":
        px = x1 * OLCEK - m.width
    else:
        px = (x0 + x1) / 2 * OLCEK - m.width / 2
    px = max(ax0 * OLCEK, min(px, ax1 * OLCEK - m.width))
    hedef.paste(255, (round(px), round(py)), m)


def _maske(metin, eski, serif):
    """Özgün yazı maskesinin yerleşimine göre yeni maske."""
    W, H = eski.size
    buyuk = Image.new("L", (W * OLCEK, H * OLCEK))
    koru = []
    tum = eski.point(lambda v: 255 if v > 96 else 0).getbbox()
    if not tum:
        raise ValueError("dokuda yazı yok")
    satirlar = _satirlar(eski)
    tr = metin.split("/")
    if len(satirlar) == len(tr):
        bolumler = [((0, (satirlar[i - 1][1] + y0) // 2 if i else 0, W,
                      (y1 + satirlar[i + 1][0]) // 2 if i + 1 < len(satirlar) else H), t)
                    for i, ((y0, y1), t) in enumerate(zip(satirlar, tr))]
    else:
        yuk = (tum[3] - tum[1]) / len(tr)
        bolumler = [((0, int(i * H / len(tr)), W, int((i + 1) * H / len(tr))), t) for i, t in enumerate(tr)]
    for (sx0, sy0, sx1, sy1), satir in bolumler:
        parcalar = satir.split("|")
        bolge = eski.crop((sx0, sy0, sx1, sy1))
        kutu = bolge.point(lambda v: 255 if v > 96 else 0).getbbox()
        if len(satirlar) != len(tr):
            yuk = (tum[3] - tum[1]) / len(tr)
            i = bolumler.index(((sx0, sy0, sx1, sy1), satir))
            kutu = (tum[0], int(tum[1] + i * yuk) - sy0, tum[2], int(tum[1] + (i + 0.85) * yuk) - sy0)
        sut = _bantlar(bolge, False)
        bosluk = sorted(range(len(sut) - 1), key=lambda i: sut[i][1] - sut[i + 1][0])[:len(parcalar) - 1]
        bosluk.sort()
        if len(bosluk) != len(parcalar) - 1:
            raise ValueError(f"parça sayısı tutmuyor: {metin}")
        uc = [0] + [i + 1 for i in bosluk] + [len(sut)]
        gruplar = [(sut[a][0], sut[b - 1][1]) for a, b in zip(uc, uc[1:])]
        for n, ((gx0, gx1), t) in enumerate(zip(gruplar, parcalar)):
            a0 = (gruplar[n - 1][1] + gx0) // 2 if n else 0
            a1 = (gx1 + gruplar[n + 1][0]) // 2 if n + 1 < len(gruplar) else W
            if t == "=":
                koru.append((a0, sy0, a1, sy1))
                continue
            if t.startswith("^"):  # baştaki simgeyi koru
                ic = [c for c in sut if gx0 <= c[0] < gx1]
                koru.append((a0, sy0, ic[0][1] + 1, sy1))
                t, gx0, a0 = t[1:], ic[1][0], ic[0][1] + 2
            elif len(parcalar) > 1:
                a0, a1 = a0 + (2 if n else 0), a1 - (2 if n + 1 < len(gruplar) else 0)
            parca = bolge.crop((gx0, 0, gx1, bolge.height)).point(lambda v: 255 if v > 96 else 0).getbbox()
            ky0, ky1 = (parca[1], parca[3]) if len(parcalar) > 1 else (kutu[1], kutu[3])
            if len(parcalar) > 1:
                hiza = "orta"
            elif gx0 <= 3 and W - gx1 > 8:
                hiza = "sol"
            elif W - gx1 <= 3 and gx0 > 8:
                hiza = "sag"
            else:
                hiza = "orta"
            _yaz(buyuk, t, serif, (a0, sy0, a1, sy1), (gx0, sy0 + ky0, gx1, sy0 + ky1), hiza)
    yeni = buyuk.resize((W, H), Image.LANCZOS)
    for k in koru:
        yeni.paste(eski.crop(k), k[:2])
    return yeni


def boya(veri, w, h, fmt, metin, serif=False):
    I, A = coz(veri, w, h, fmt)
    tam = Image.new("L", (w, h), 255)
    if fmt in (0, 1):
        yeni = _maske(metin, I, serif)
        return kodla(veri, yeni, yeni, fmt, tam)
    saydam = [i for i, a in zip(I.tobytes(), A.tobytes()) if a < 16]
    zemin = sorted(saydam)[len(saydam) // 2] if saydam else I.getpixel((0, 0))
    ters = zemin > 127
    # yazı pikselleri: saydam olmayan yerde zeminin tersi parlaklık
    yazi = ImageChops.multiply(ImageChops.invert(I) if ters else I, A.point(lambda v: 255 if v > 64 else 0))
    yeni = _maske(metin, yazi, serif)
    tb = yazi.point(lambda v: 255 if v > 128 else 0).getbbox()
    ab = A.point(lambda v: 255 if v > 64 else 0).getbbox()
    r = round(max(0, tb[0] - ab[0], tb[1] - ab[1], ab[2] - tb[2], ab[3] - tb[3])) if tb and ab else 0
    r = min(r, 5)
    if r:
        alfa = yeni.point(lambda v: min(255, v * 2))
        for _ in range(r - 1 if r > 1 else 1):
            alfa = alfa.filter(ImageFilter.MaxFilter(3))
        alfa = alfa.filter(ImageFilter.GaussianBlur(0.7))
        tepe = A.getextrema()[1]
        alfa = ImageChops.lighter(alfa, yeni).point(lambda v: v * tepe // 255)
    else:
        alfa = yeni
    par = ImageChops.invert(yeni) if ters else yeni
    return kodla(veri, par, alfa, fmt, tam)


# ------------------------------------------------------------ arşivler
def tex0(d):
    """Arşivdeki TEX0 dokuları: (veri konumu, boyut, en, boy, biçim)."""
    i = 0
    while (i := d.find(b"TEX0", i)) >= 0:
        if int.from_bytes(d[i + 8:i + 12], "big") in (1, 3):
            o = i + int.from_bytes(d[i + 16:i + 20], "big")
            w, h, f = struct.unpack_from(">HHI", d, i + 28)
            if f in KARO and 0 < w <= 1024 and 0 < h <= 1024:
                yield o, S._doku_boyu(w, h, f), w, h, f
        i += 4


def uygula(ozgun: bytes, taban: bytes, tablo: dict, onbellek: dict) -> bytes:
    """`taban` (metin yaması uygulanmış olabilir) arşivine görselleri yazar."""
    o_duz = S.coz(ozgun)[0]
    t_duz, paketle = S.coz(taban)
    o_doku, t_doku = list(tex0(o_duz)), list(tex0(t_duz))
    if [x[1:] for x in o_doku] != [x[1:] for x in t_doku]:
        raise ValueError("özgün ve taban doku listesi farklı")
    yeni = bytearray(t_duz)
    for (oo, z, w, h, f), (to, *_) in zip(o_doku, t_doku):
        anahtar = hashlib.sha256(o_duz[oo:oo + z]).hexdigest()
        k = tablo.get(anahtar)
        if not k:
            continue
        if (anahtar, w, h, f) not in onbellek:
            onbellek[anahtar, w, h, f] = boya(o_duz[oo:oo + z], w, h, f, k["tr"], k.get("serif", False))
        yeni[to:to + z] = onbellek[anahtar, w, h, f]
    if bytes(yeni) == t_duz:
        return taban
    return paketle(bytes(yeni))


def uygula_ciktilar(ciktilar: dict, kaynak: Path) -> None:
    """Üreticinin `{göreli yol: bayt}` çıktısına görselleri ekler."""
    tablo, onbellek = json.loads(TABLO.read_text(encoding="utf-8")), {}
    for desen in DOSYALAR:
        for p in sorted(kaynak.glob(desen)):
            rel = p.relative_to(kaynak).as_posix()
            anahtar = next((k for k in ciktilar if Path(k).as_posix() == rel), rel)
            ozgun = p.read_bytes()
            taban = ciktilar.get(anahtar, ozgun)
            yeni = uygula(ozgun, taban, tablo, onbellek)
            if yeni != ozgun:
                ciktilar[anahtar] = yeni


def main():
    kaynak = Path(sys.argv[1])
    tablo, onbellek = json.loads(TABLO.read_text(encoding="utf-8")), {}
    degisen, hatalar = 0, []
    for desen in DOSYALAR:
        for p in sorted(kaynak.glob(desen)):
            rel = p.relative_to(kaynak)
            hedef = CIKTI / rel
            ozgun = p.read_bytes()
            taban = hedef.read_bytes() if hedef.is_file() else ozgun
            try:
                yeni = uygula(ozgun, taban, tablo, onbellek)
            except Exception as e:  # tüm hataları birlikte raporla
                hatalar.append(f"{rel.as_posix()}: {e}")
                continue
            if yeni == taban:
                continue
            if S.coz(yeni)[0] == S.coz(taban)[0]:
                continue
            degisen += 1
            if "--dogrula" not in sys.argv:
                hedef.parent.mkdir(parents=True, exist_ok=True)
                hedef.write_bytes(yeni)
    if "--onizleme" in sys.argv:
        _onizleme(kaynak, tablo, onbellek, Path(sys.argv[sys.argv.index("--onizleme") + 1]))
    for h in hatalar:
        print("HATA", h)
    print(f"{len(onbellek)}/{len(tablo)} doku, {degisen} arşiv {'farklı' if '--dogrula' in sys.argv else 'yazıldı'}, hata {len(hatalar)}")
    return 1 if hatalar else 0


def _onizleme(kaynak, tablo, onbellek, dizin):
    img = Image.new("RGB", (1600, 1400), (40, 60, 120))
    x = y = sat = sayfa = 0
    for (anahtar, w, h, f), b in onbellek.items():
        I, A = coz(b, w, h, f)
        k = Image.new("RGB", (w, h), (40, 60, 120))
        k.paste(Image.merge("RGB", (I, I, I)), (0, 0), A)
        s = min(1, 300 / w)
        k = k.resize((int(w * s), int(h * s)))
        if x + k.width > 1600:
            x, y, sat = 0, y + sat + 8, 0
        if y + k.height > 1400:
            img.save(dizin / f"mg{sayfa}.png")
            sayfa += 1
            img = Image.new("RGB", (1600, 1400), (40, 60, 120))
            x = y = sat = 0
        img.paste(k, (x, y))
        x += k.width + 10
        sat = max(sat, k.height)
    img.save(dizin / f"mg{sayfa}.png")


if __name__ == "__main__":
    sys.exit(main())
