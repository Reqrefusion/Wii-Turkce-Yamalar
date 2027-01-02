"""Pikmin bölge adı resimlerini (intro/eng_tex/map0…4.bti) Türkçeleştirir.

    python -X utf8 -B araclar/bolge_adlari.py [--onizleme sayfa.png]

Resimler IA4'tür: renk beyaz, biçim saydamlıkta (parlak kenar, yarı saydam iç). Yazı tipi
özgüne çok benzeyen Kristen ITC'dir; onda bulunmayan ğ ve ı gövde harflerden kurulur.
Adlar oyun içi metin çevirisiyle aynıdır.
"""
from __future__ import annotations

import argparse
import os
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

OYUN = Path(__file__).resolve().parents[1]
DEPO = OYUN.parent
sys.path.insert(0, str(DEPO / 'araclar'))
import gorsel_metin as g  # noqa: E402

ID = 'R9IP01'
IMAJ = Path(r'E:\wbfs') / OYUN.name / f'{ID}.wbfs'
KOK = 'pikmin1/EU/dataDir/intro/eng_tex'
KAYNAK = Path(os.environ['TEMP']) / 'opencode/wii/ks' / ID
YAZI_TIPI = r'C:\Windows\Fonts\ITCKRIST.TTF'
ADLAR = ['Çarpma Alanı', 'Umut Ormanı', 'Ormanın Göbeği', 'Uzak Pınar', 'Son Sınav']
K, BUYUK, TABAN = 4, 29, 42  # üst örnekleme, büyük harf yüksekliği, taban çizgisi


def kaynak_cikar() -> Path:
    hedef = KAYNAK / 'files' / KOK
    if not (hedef / 'map4.bti').is_file():
        arg = [x for n in range(5) for x in ('--files', f'+/files/{KOK}/map{n}.bti')]
        subprocess.run([str(DEPO / 'araclar/wit/wit.exe'), 'extract', str(IMAJ), '--psel', 'data', '--pmode', 'none',
                        '-q', '-o', *arg, '--dest', str(KAYNAK)], check=True)
    return hedef


def maske(metin: str, w: int, h: int) -> np.ndarray:
    f = ImageFont.truetype(YAZI_TIPI, 100)
    f = ImageFont.truetype(YAZI_TIPI, round(100 * BUYUK * K / -f.getbbox('H', anchor='ls')[1]))
    temel = {'ğ': 'g', 'ı': 'i'}
    kalin = K * 3 // 4  # özgün çizgi kalınlığına yaklaştırmak için
    genislik = sum(f.getlength(temel.get(c, c)) for c in metin)
    m = Image.new('L', (int(genislik) + 20 * K, h * K), 0)
    c = ImageDraw.Draw(m)
    x, taban = 10 * K, TABAN * K
    x_ust = f.getbbox('o', anchor='ls')[1]  # küçük harf tepesi (negatif)
    for ch in metin:
        cizilen = temel.get(ch, ch)
        gen = f.getlength(cizilen)
        harf = Image.new('L', m.size, 0)
        ImageDraw.Draw(harf).text((x, taban), cizilen, font=f, fill=255, anchor='ls', stroke_width=kalin,
                                  stroke_fill=255)
        if ch == 'ı':  # i'nin noktası en üstteki ayrı parçadır
            parca, adet = ndimage.label(np.asarray(harf) > 127)
            assert adet == 2, 'i noktası ayrılamadı'
            ust = min(range(1, 3), key=lambda k: np.nonzero(parca == k)[0].min())
            harf = Image.fromarray(np.where(parca == ust, 0, np.asarray(harf)).astype(np.uint8))
        m.paste(255, (0, 0), harf)
        if ch == 'ğ':  # kısa işareti
            orta, ust = x + gen / 2, taban + x_ust - 10 * K
            c.arc((orta - 7 * K, ust - 6 * K, orta + 7 * K, ust + 7 * K), 25, 155, fill=255, width=4 * K)
        x += gen
    kutu = m.getbbox()
    m = m.crop((kutu[0], 0, kutu[2], h * K))
    gen = min(m.width, (w - 16) * K)
    m = m.resize((gen, h * K), Image.Resampling.LANCZOS)
    tam = Image.new('L', (w * K, h * K), 0)
    tam.paste(m, ((w * K - gen) // 2, 0))
    return np.asarray(tam) > 127


def ciz(metin: str, w: int, h: int) -> Image.Image:
    ic = maske(metin, w, h)
    uzak = ndimage.distance_transform_edt(ic) / K
    alfa = np.where(ic, np.interp(uzak, [0, 0.8, 1.6, 2.6, 4], [200, 255, 210, 110, 70]), 0)
    alfa = Image.fromarray(alfa.astype(np.uint8)).resize((w, h), Image.Resampling.BOX)
    im = Image.new('RGBA', (w, h), (255, 255, 255, 0))
    im.putalpha(alfa)
    return im


def uret(onizleme: str | None = None) -> None:
    klasor = kaynak_cikar()
    cikti = OYUN / 'yama/riivolution' / ID / 'files' / KOK
    xml = OYUN / 'yama/riivolution' / f'{ID}.xml'
    sayfa = []
    satirlar = []
    b = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in b else b'\n'
    for n, ad in enumerate(ADLAR):
        d = (klasor / f'map{n}.bti').read_bytes()
        w, h = struct.unpack_from('>HH', d, 2)
        ofs = struct.unpack_from('>I', d, 0x1C)[0]
        assert d[0] == 2 and len(d) >= ofs + w * h, 'IA4 bekleniyordu'
        im = ciz(ad, w, h)
        veri = g.kodla(im, d[ofs:ofs + w * h], 2, None, Image.new('L', (w, h), 255))
        cikti.mkdir(parents=True, exist_ok=True)
        (cikti / f'map{n}.bti').write_bytes(d[:ofs] + veri + d[ofs + w * h:])
        sayfa.append((g.ac(d[ofs:], w, h, 2, None), g.ac(veri, w, h, 2, None)))
        disc = f'/{KOK}/map{n}.bti'
        if f'disc="{disc}"'.encode() not in b:
            satirlar.append(f'    <file disc="{disc}" external="{ID}/files{disc}" />'.encode() + nl)
    if satirlar:
        i = b.rindex(b'\n', 0, b.rindex(b'</patch>')) + 1
        xml.write_bytes(b[:i] + b''.join(satirlar) + b[i:])
    if onizleme:
        w, h = sayfa[0][0].size
        o = Image.new('RGBA', (w * 2 + 10, h * len(sayfa)), (90, 30, 90, 255))
        for n, (a, y) in enumerate(sayfa):
            o.alpha_composite(a, (0, n * h))
            o.alpha_composite(y, (w + 10, n * h))
        o.resize((o.width * 2, o.height * 2)).save(onizleme)
    print(len(sayfa), 'bölge adı yazıldı')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--onizleme')
    uret(ap.parse_args().onizleme)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
