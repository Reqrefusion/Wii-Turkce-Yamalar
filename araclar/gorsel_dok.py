#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bir oyunun İngilizce dosyalarındaki yazı olabilecek dokuları numaralı sayfalara döker.

    python -X utf8 araclar/gorsel_dok.py <çıkarılmış dizin> <çıktı dizini> [--hepsi] [--sayfa N]

Varsayılan: yolunda İngilizce dil işareti olan dosyalar (en, eng, us, uk ...); böyle dosya
yoksa ya da --hepsi verilirse bütün dosyalar. Çıktı: sayfaNN.png ve dizin.json
(numara -> dosya, arşiv içi yol, boyut, biçim, doku SHA-256).
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import strap_ortak as S  # noqa: E402
import gorsel_metin as G  # noqa: E402

DIL = re.compile(r"(?i)(^|[/_.\- ])(en|eng|english|eng[a-z]{2}|us|usa|uk|ue|enus|engb|en_us|en_gb)([/_.\- ]|$)")
GRI = {0: (8, 8), 1: (8, 4), 2: (8, 4), 3: (4, 4)}
ZEMIN = (70, 40, 90)
ATLA = {".thp", ".brsar", ".brstm", ".ogg", ".adp", ".bik", ".mth", ".dsp", ".ast", ".wav"}


def coz_gri(b, w, h, fmt):
    """I4/I8/IA4/IA8 -> RGBA (G.ac bu biçimlerin hepsini açmaz)."""
    bw, bh = GRI[fmt]
    I, A = bytearray(w * h), bytearray(w * h)
    n = 0
    for ty in range(0, h, bh):
        for tx in range(0, w, bw):
            for y in range(ty, ty + bh):
                for x in range(tx, tx + bw):
                    if fmt == 0:
                        v = a = (b[n // 2] >> 4 if n % 2 == 0 else b[n // 2] & 15) * 17
                    elif fmt == 1:
                        v = a = b[n]
                    elif fmt == 2:
                        a, v = (b[n] >> 4) * 17, (b[n] & 15) * 17
                    else:
                        a, v = b[2 * n], b[2 * n + 1]
                    n += 1
                    if x < w and y < h:
                        I[y * w + x], A[y * w + x] = v, a
    i = Image.frombytes("L", (w, h), bytes(I))
    return Image.merge("RGBA", (i, i, i, Image.frombytes("L", (w, h), bytes(A))))


def dokular(veri: bytes):
    duz = S.coz(veri)[0]
    palet = None
    for yol, _, o, z in S.yapraklar(duz):
        try:
            w, h, fmt = S._gorsel_bilgisi(duz, o)
        except Exception:  # rastlantısal imza
            continue
        if not (48 <= w <= 1024 and 14 <= h <= 1024):
            continue
        yield "/".join(map(str, yol)) if isinstance(yol, (list, tuple)) else str(yol), duz, o, z, w, h, fmt


def main():
    kok, cikti = Path(sys.argv[1]), Path(sys.argv[2])
    azami = int(sys.argv[sys.argv.index("--sayfa") + 1]) if "--sayfa" in sys.argv else 12
    dosyalar = [p for p in sorted(kok.rglob("*")) if p.is_file() and p.suffix.lower() not in ATLA
                and p.stat().st_size < 40 * 1024 * 1024]
    secili = [p for p in dosyalar if DIL.search(p.relative_to(kok).as_posix())]
    if "--hepsi" in sys.argv or not secili:
        secili = dosyalar
    cikti.mkdir(parents=True, exist_ok=True)
    gorulen, dizin, hata = set(), {}, collections.Counter()
    sayfa, x, y, sat = 0, 0, 0, 0
    img = Image.new("RGB", (1600, 1500), ZEMIN)
    ciz = ImageDraw.Draw(img)
    for p in secili:
        try:
            liste = list(dokular(p.read_bytes()))
        except Exception as e:
            hata[type(e).__name__] += 1
            continue
        paletler = None
        for yol, duz, o, z, w, h, fmt in liste:
            ham = duz[o:o + z]
            anahtar = hashlib.sha256(ham).hexdigest()
            if anahtar in gorulen or sayfa >= azami:
                continue
            gorulen.add(anahtar)
            try:
                if fmt in GRI:
                    im = coz_gri(ham, w, h, fmt)
                else:
                    if fmt in (8, 9) and paletler is None:
                        paletler = G.paletler(duz)
                    im = G.ac(ham, w, h, fmt, paletler.get(o) if fmt in (8, 9) else None).convert("RGBA")
            except Exception as e:
                hata[f"doku-{fmt}-{type(e).__name__}"] += 1
                continue
            # tek renk dokularda yazı olmaz
            if all(lo == hi for lo, hi in im.getextrema()):
                continue
            k = min(1.0, 390 / w, 300 / h)
            kucuk = Image.new("RGBA", (w, h), ZEMIN + (255,))
            kucuk.alpha_composite(im)
            kucuk = kucuk.resize((max(1, int(w * k)), max(1, int(h * k))))
            en = max(kucuk.width, 60)
            if x + en > 1600:
                x, y, sat = 0, y + sat + 14, 0
            if y + kucuk.height + 12 > 1500:
                img.save(cikti / f"sayfa{sayfa:02d}.png")
                sayfa += 1
                img = Image.new("RGB", (1600, 1500), ZEMIN)
                ciz = ImageDraw.Draw(img)
                x = y = sat = 0
                if sayfa >= azami:
                    continue
            numara = len(dizin)
            ciz.text((x, y), str(numara), fill=(255, 255, 0))
            img.paste(kucuk.convert("RGB"), (x, y + 11))
            x += en + 6
            sat = max(sat, kucuk.height)
            dizin[numara] = [p.relative_to(kok).as_posix(), yol, w, h, fmt, anahtar]
    if dizin and sayfa < azami:
        img.save(cikti / f"sayfa{sayfa:02d}.png")
        sayfa += 1
    (cikti / "dizin.json").write_text(json.dumps(dizin, ensure_ascii=False), encoding="utf-8")
    print(f"{len(secili)}/{len(dosyalar)} dosya, {len(dizin)} doku, {sayfa} sayfa, hata {dict(hata)}")


if __name__ == "__main__":
    main()
