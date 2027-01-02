#!/usr/bin/env python3
"""Beyaz zeminli güvenlik ekranlarında yalnız yazıları silip Türkçesini yazar.

Görseller (el, kumanda, simgeler) özgün kalır. Her oyun için doku konumu ve yazı
kutuları `OYUNLAR` içindedir. Çıktı `yama/riivolution/<ID6>/files/...` altına yazılır
ve XML'e tam dosya eşlemesi eklenir.

    python -X utf8 araclar/kayis_ciz.py --id RM4P41            # üret (E:\\wbfs gerekir)
    python -X utf8 araclar/kayis_ciz.py --id RM4P41 --onizle X  # X klasörüne önizleme PNG'si
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
import gorsel_metin as g
import strap_ortak as s

MAVI, GRI, KIRMIZI = (0, 172, 222, 255), (96, 96, 96, 255), (228, 30, 60, 255)
KALIN, DUZ = 'C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/arial.ttf'

# Kutu: (x0, y0, x1, y1), yazı tipi, satırlar; satır = [(metin, renk), ...]
BASLIK = ((150, 36, 760, 100), KALIN, [[('Uyarı:', MAVI)],
                                       [('Bilek kayışını gösterildiği gibi sıkıca takın.', MAVI)]])
KANCA = ((428, 318, 760, 440), DUZ, [[('Wii kumandasına başka bir', GRI)],
                                     [('kumanda bağlarken bilek', GRI)],
                                     [('kayışını ', GRI), ('bağlantı', KIRMIZI)],
                                     [('kancasından', KIRMIZI), (' geçirin.', GRI)]])
ALAN = [[('Oynarken etrafınızda yeterli', GRI)], [('boş alan bırakın.', GRI)]]
TUT = [[('Bilek kayışını takıp sıkın.', MAVI)],
       [('Wii Kumandasını sıkıca tutun ve bırakmayın.', MAVI)]]

def _ea(ek: str, en: int) -> list:
    """EA .gsh güvenlik ekranları (RGBA8, 456 satır); geniş ekranda düzen ortalanır."""
    k = (en - 608) // 2
    kanca = ((k + 294, 312, k + 604, 414), DUZ, KANCA[2])
    return [
        (f'/data/strap/strap_us{ek}.gsh', 64, en, 456, 6, 1.0,
         [((k + 38, 30, k + 600, 92), KALIN, BASLIK[2]), kanca]),
        (f'/data/strap/nunchuck_us{ek}.gsh', 64, en, 456, 6, 1.0,
         [((k + 60, 30, k + 550, 98), KALIN, [[('Bu oyunu oynamak için', MAVI)], [('Nunchuk gereklidir.', MAVI)]], 'orta'),
          kanca]),
    ]


OYUNLAR = {
    'RMVE69': _ea('', 608) + _ea('_ws', 832),
    # ID6: [(disk yolu, doku başlangıcı, en, boy, TPL biçimi, yatay ölçek, kutular)]
    'RM4P41': [(f'/logos/strap_169_{i}.tpl', 64, 853, 480, 14, 1.0, [BASLIK, KANCA]) for i in range(6)],
    # Oyun hem eu/ hem us/ klasöründeki ekranları kullanabiliyor.
    'RLGP64': [(f'/Wii/StrapScreens/{bolge}/ENGLISH_STRAP{ad}.CTX', 64, en, 512, 14, sx, kutular)
               for bolge in ('eu', 'us') for ad, en, sx, kutular in (
                   ('A', 512, 0.75, [((214, 234, 500, 300), DUZ, ALAN), ((30, 402, 500, 472), KALIN, TUT)]),
                   ('A_WS', 1024, 1.12, [((452, 234, 860, 300), DUZ, ALAN), ((170, 402, 900, 472), KALIN, TUT)]),
                   ('B', 512, 0.75, [((226, 236, 506, 348), DUZ, KANCA[2]), ((30, 402, 500, 472), KALIN, TUT)]),
                   ('B_WS', 1024, 1.12, [((452, 236, 872, 348), DUZ, KANCA[2]), ((170, 402, 900, 472), KALIN, TUT)]))],
}


def ciz(im: Image.Image, sx: float, kutu) -> None:
    (x0, y0, x1, y1), yazi_tipi, satirlar = kutu[:3]
    orta = "orta" in kutu[3:]
    ImageDraw.Draw(im).rectangle((x0, y0, x1 - 1, y1 - 1), fill=(255, 255, 255, 255))
    satir_boyu = (y1 - y0) / len(satirlar)
    boyut = int(satir_boyu * 0.86)
    while boyut > 6:
        f = ImageFont.truetype(yazi_tipi, boyut)
        en = max(f.getlength(''.join(m for m, _ in satir)) for satir in satirlar)
        if en * sx <= x1 - x0 - 2:
            break
        boyut -= 1
    for i, satir in enumerate(satirlar):
        tuval = Image.new('RGBA', (int(en) + 4, int(satir_boyu) + 4), (255, 255, 255, 255))
        d, x = ImageDraw.Draw(tuval), 0.0
        for metin, renk in satir:
            d.text((x, satir_boyu / 2), metin, font=f, fill=renk, anchor='lm')
            x += f.getlength(metin)
        tuval = tuval.resize((max(1, round(tuval.width * sx)), tuval.height), Image.LANCZOS)
        tuval = tuval.crop((0, 0, min(tuval.width, x1 - x0), int(satir_boyu)))
        x = x0
        if orta:
            x += max(0, (x1 - x0 - round(sum(f.getlength(m) for m, _ in satir) * sx)) // 2)
            tuval = tuval.crop((0, 0, min(tuval.width, x1 - x), tuval.height))
        im.paste(tuval, (x, round(y0 + i * satir_boyu)))


def uret(id6: str, onizle: Path | None = None) -> int:
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    xml = riivo / f'{id6}.xml'
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    satirlar = []
    with tempfile.TemporaryDirectory() as gecici:
        for n, (disc, ofs, w, h, fmt, sx, kutular) in enumerate(OYUNLAR[id6]):
            kaynak = s._ozgun(id6, disc, Path(gecici))
            boy = s._doku_boyu(w, h, fmt)
            assert len(kaynak) >= ofs + boy, disc
            veri = kaynak[ofs:ofs + boy]
            im = g.ac(veri, w, h, fmt, None)
            maske = Image.new('L', im.size)
            for kutu in kutular:
                ciz(im, sx, kutu)
                x0, y0, x1, y1 = kutu[0]
                maske.paste(255, (x0, y0, x1, y1))
            yeni = g.kodla(im, veri, fmt, None, maske)
            if onizle:
                onizle.mkdir(parents=True, exist_ok=True)
                g.ac(yeni, w, h, fmt, None).save(onizle / f'{id6}_{n}.png')
            hedef = riivo / id6 / 'files' / disc.lstrip('/')
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(kaynak[:ofs] + yeni + kaynak[ofs + boy:])
            if f'disc="{disc}"'.encode() not in metin:
                satirlar.append(f'    <file disc="{disc}" external="{id6}/files{disc}" />'.encode() + nl)
    if satirlar:
        i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
        xml.write_bytes(metin[:i] + b''.join(satirlar) + metin[i:])
    return len(OYUNLAR[id6])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--id', action='append')
    ap.add_argument('--onizle', type=Path)
    a = ap.parse_args()
    for id6 in a.id or OYUNLAR:
        print(id6, uret(id6, a.onizle), 'ekran yazıldı')


if __name__ == '__main__':
    main()
