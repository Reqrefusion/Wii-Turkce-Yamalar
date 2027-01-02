"""Red Steel 2 yükleme ipucu resimlerini (Tips_en_0…12) Türkçeleştirir.

    python -X utf8 -B araclar/ipucu_ekranlari.py --onizleme klasör

Zemin beş dil kopyasının piksel piksel en koyusudur (yazı zeminden açıktır); İngilizce
kopyadaki yazı pikselleri bu zeminle silinip Türkçesi aynı satırlara yazılır. Satır içi
düğme simgeleri özgün resimden taşınır. "THE END" çizimi (Tips_en_13) sanat yazısıdır.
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

ID = 'RD2X41'
IMAJ = Path(r'E:\wbfs') / OYUN.name / f'{ID}.wbfs'
KOK = 'logos/Splash'
KAYNAK = Path(os.environ['TEMP']) / 'opencode/wii/ks' / ID
YAZI_TIPI = r'C:\Windows\Fonts\consola.ttf'

# Resim no -> (başlık, gövde satırları). {S}: özgün satırdaki düğme simgesi.
METIN = {
    0: ('Diz Çökme', ['Diz çöktürmek için', 'düşmanı bacağından vur.']),
    1: ('Diz Çökene Son Darbe', ['Diz çökmüş düşmanı bitirmek', 'için yatay savur!']),
    2: ('Sersemletme', ['Düşmanı başından vurmak', 'onu sersemletir.']),
    3: ('Sersemleyene Son Darbe', ['Sersemlemiş düşmanı bitirmek', 'için kılıcını sapla!']),
    4: ('Yere Devirme', ['Art arda sert darbeler', 'düşmanı yere devirir.']),
    5: ('Yerdekine Son Darbe', ['Yerdeki düşmanı bitirmek', 'için aşağı savur!']),
    6: ('Arkanda!', ['Düşman arkadan saldırırken', 'ona dönmek için {S}', 'tuşuna bas.']),
    7: ('Dikey Savuşturma', ['Kırmızı parlayan saldırıları', 'doğru yönde savuştur.']),
    8: ('Yatay Savuşturma', ['Kırmızı parlayan saldırıları', 'doğru yönde savuştur.']),
    9: ('Mermi Engelleme', ['{S} basılı tutmak', 'mermileri de engeller.']),
    10: ('Yönlü Düşman Savunması', ['Savunmasını kırmak için', 'yatay saldır!']),
    11: ('Yönlü Düşman Savunması', ['Savunmasını kırmak için', 'dikey saldır!']),
    12: ('Mermi Sektirme', ['Kaplan, mermileri düşmanlarına', 'geri sektirebilir.']),
}


def baslik(d: bytes) -> tuple:
    tablo = struct.unpack_from('>I', d, 8)[0]
    ib = struct.unpack_from('>I', d, tablo)[0]
    h, w, bicim, veri = struct.unpack_from('>HHII', d, ib)
    assert bicim == 14, 'CMPR bekleniyordu'
    return w, h, veri


def ac(yol: Path) -> Image.Image:
    d = yol.read_bytes()
    w, h, veri = baslik(d)
    return g.ac(d[veri:], w, h, 14, None).convert('RGB')


def kaynak_cikar() -> Path:
    hedef = KAYNAK / 'files' / KOK
    if not (hedef / 'Tips_fr_0.tpl').is_file():
        adlar = [f'Tips_{dil}_{n}.tpl' for dil in ('en', 'fr', 'de', 'es', 'it') for n in METIN]
        arg = [x for ad in adlar for x in ('--files', f'+/files/{KOK}/{ad}')]
        subprocess.run([str(DEPO / 'araclar/wit/wit.exe'), 'extract', str(IMAJ), '--psel', 'data', '--pmode', 'none',
                        '-q', '-o', *arg, '--dest', str(KAYNAK)], check=True)
    return hedef


# Özgün düzen: eş aralıklı küçük büyük harf. (başlık x, gövde x, gövde ilk taban çizgisi)
DUZEN = {n: (475, 316, 114) for n in METIN}
DUZEN.update({6: (580, 319, 111), 7: (475, 316, 115), 8: (475, 312, 118), 9: (475, 423, 115),
              10: (475, 350, 114), 11: (475, 350, 114), 12: (475, 329, 115)})
SIMGE = {6: (580, 119, 620, 151), 9: (520, 91, 556, 125)}  # satır içi düğme simgesi kutusu
ADIM, SATIR = 12.4, 30


def temizle(en: Image.Image, klasor: Path, n: int) -> Image.Image:
    """Siyah fırça darbesi üstündeki beyaz yazıyı, beş dil kopyasının en koyu pikseliyle siler."""
    a = np.asarray(en).astype(int)
    yigin = np.stack([a] + [np.asarray(ac(klasor / f'Tips_{dil}_{n}.tpl')).astype(int) for dil in ('fr', 'de', 'es', 'it')])
    sira = yigin.sum(axis=3).argmin(axis=0)
    zemin = np.take_along_axis(yigin, sira[None, :, :, None], axis=0)[0]
    karanlik = ndimage.percentile_filter(zemin.sum(axis=2), 30, size=11) < 190
    bant = np.zeros(karanlik.shape, bool)
    bant[30:62, 300:768] = True
    bant[88:178, 300:768] = True
    maske = bant & karanlik & ((a - zemin).sum(axis=2) > 45)
    kalan = bant & karanlik & (a.sum(axis=2) > 200)  # beş dilde de yazı olan pikseller
    maske = ndimage.binary_dilation(maske | kalan, iterations=1) & bant & karanlik
    sonuc = np.where(zemin.sum(axis=2)[:, :, None] > 150, np.array([12, 10, 7]), zemin)
    return Image.fromarray(np.where(maske[:, :, None], sonuc, a).astype(np.uint8))


def satir_ciz(im: Image.Image, x: float, taban: int, metin: str, buyuk: int, adim: float, simge=None) -> None:
    """Eş aralıklı küçük büyük harf: büyük harfler `buyuk` piksel, küçükler onun 0,78'i yüksekliğinde."""
    K = 4
    kat = Image.new('L', (im.width * K, 40 * K), 0)
    c = ImageDraw.Draw(kat)
    ornek = ImageFont.truetype(YAZI_TIPI, 100)
    oran = -ornek.getbbox('H', anchor='ls')[1] / 100
    fontlar = {b: ImageFont.truetype(YAZI_TIPI, round(b * K / oran)) for b in (buyuk, round(buyuk * 0.78))}
    tb = 30 * K
    konum = x
    for parca in metin.replace('{S}', '\x00'):
        if parca == '\x00':
            im.paste(simge, (round(konum), taban - simge.height + 5))
            konum += simge.width + adim / 3
            continue
        kucuk = parca.islower()
        harf = {'i': 'İ', 'ı': 'I'}.get(parca, parca.upper())
        f = fontlar[round(buyuk * 0.78) if kucuk else buyuk]
        gen = f.getlength(harf)
        c.text((konum * K + (adim * K - gen) / 2, tb), harf, font=f, fill=255, anchor='ls',
               stroke_width=1, stroke_fill=255)
        konum += adim
    m = kat.resize((im.width, 40), Image.Resampling.LANCZOS)
    im.paste(Image.new('RGB', m.size, (244, 242, 236)), (0, taban - 30), m)


def ciz(klasor: Path, n: int) -> Image.Image:
    en = ac(klasor / f'Tips_en_{n}.tpl')
    simge = en.crop(SIMGE[n]) if n in SIMGE else None
    im = temizle(en, klasor, n)
    if n == 6:
        # Son iki satır Fransızca gibi kısa kopyalarla örtüşmeyebilir; simgenin eski yeri de silinir.
        ImageDraw.Draw(im).rectangle(SIMGE[6], fill=(12, 10, 7))
    baslik_x, x, taban = DUZEN[n]
    ad, satirlar = METIN[n]
    satir_ciz(im, baslik_x, 55, ad, 17, min(ADIM, (762 - baslik_x) / len(ad)))
    for i, satir in enumerate(satirlar):
        satir_ciz(im, x, taban + i * SATIR, satir, 16, min(ADIM, (764 - x) / len(satir)), simge)
    return im


def payloads(onizleme: str | None = None) -> dict:
    """{diskteki ad: yeni dosya}; yama_uret.py tarafından yamaya eklenir."""
    klasor = kaynak_cikar()
    sonuc = {}
    for n in METIN:
        p = klasor / f'Tips_en_{n}.tpl'
        im = ciz(klasor, n)
        d = p.read_bytes()
        w, h, veri = baslik(d)
        eski = np.asarray(ac(p)).astype(int)
        degisen = Image.fromarray(((np.asarray(im).astype(int) != eski).any(axis=2) * 255).astype(np.uint8))
        boy = (w + 7) // 8 * ((h + 7) // 8) * 32
        yeni = d[:veri] + g.kodla(im.convert('RGBA'), d[veri:veri + boy], 14, None, degisen) + d[veri + boy:]
        sonuc[f'{KOK}/{p.name}'] = yeni
        if onizleme:
            g.ac(yeni[veri:], w, h, 14, None).convert('RGB').save(Path(onizleme) / f'{n}.png')
    return sonuc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--onizleme', help='üretilen ekranların PNG kopyaları (yamaya yazmaz)')
    a = ap.parse_args()
    print(len(payloads(a.onizleme)), 'ipucu ekranı üretildi')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
