"""Açılış resim yazıları: bilek kayışı (CiResource) ve başlık ekranı (TitleResource).

yama_uret çağırır; dogrula aynı çıktıyı kaynaktan yeniden üretip karşılaştırır.
Başlık yazıları iki dokudur: CMPR renk + I4 saydamlık maskesi (kalın kontur).
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'araclar'))
import gorsel_metin as g  # noqa: E402
from kayis_ciz import ciz, _sablon  # noqa: E402
import bmg_gfac as B  # noqa: E402

PAKETLER = ['env/English_EUR/CiResource/__PACK__.gfa', 'env/English_EUR/TitleResource/__PACK__.gfa']
FONT = 'C:/Windows/Fonts/ARLRDBD.TTF'


def _doku(t: bytes):
    ih = struct.unpack_from('>I', t, struct.unpack_from('>I', t, 8)[0])[0]
    boy, en, fmt, ofs = struct.unpack_from('>HHII', t, ih)
    gen, yuk = (en + 7) // 8 * 8, (boy + 7) // 8 * 8
    return en, boy, fmt, ofs, gen * yuk // 2


def _coz(t: bytes):
    en, boy, fmt, ofs, uz = _doku(t)
    return g.ac(t[ofs:ofs + uz], en, boy, fmt, None).convert('RGBA')


def _koy(t: bytes, im: Image.Image, maske=None) -> bytes:
    en, boy, fmt, ofs, uz = _doku(t)
    yeni = g.kodla(im, t[ofs:ofs + uz], fmt, None, maske or Image.new('L', im.size, 255))
    assert len(yeni) == uz
    return t[:ofs] + yeni + t[ofs + uz:]


def _kayis(t: bytes, k: int) -> bytes:
    im = _coz(t)
    maske = Image.new('L', im.size)
    for kutu in _sablon('A', True, k=k):
        ciz(im, 1.0, kutu)
        maske.paste(255, tuple(kutu[0]))
    return _koy(t, im, maske)


def _dugme(maske: Image.Image) -> tuple[int, int]:
    """"Press ②!" maskesinde ② simgesinin x aralığı (sondan ikinci dolu öbek)."""
    sutun = [maske.crop((x, 0, x + 1, maske.height)).getextrema()[1] > 127 for x in range(maske.width)]
    obek, x = [], 0
    while x < maske.width:
        if sutun[x]:
            bas = x
            while x < maske.width and sutun[x]:
                x += 1
            obek.append((bas, x))
        x += 1
    return obek[-2]


def _yazi(renk_t: bytes, maske_t: bytes, metin: str, zemin: int, dugmeli: bool = False):
    """Renk dokusu (zemin üstüne ters tonda yazı) ve konturlu saydamlık maskesi."""
    renk0, maske0 = _coz(renk_t).convert('L'), _coz(maske_t).convert('L')
    en, boy = renk0.size
    parca = None
    if dugmeli:
        x0, x1 = _dugme(maske0)
        parca = (renk0.crop((x0, 0, x1, boy)), maske0.crop((x0, 0, x1, boy)))
    bosluk = parca[0].width + 6 if parca else 0
    boyut = 24
    while True:
        f = ImageFont.truetype(FONT, boyut)
        genislik = f.getlength(metin) + bosluk
        if genislik <= en - 6:
            break
        boyut -= 1
    x = round((en - genislik) / 2)
    renk, maske = Image.new('L', (en, boy), zemin), Image.new('L', (en, boy), 0)
    if parca:
        renk.paste(parca[0], (x, 0))
        maske.paste(parca[1], (x, 0))
    at = (x + bosluk, boy / 2)
    ImageDraw.Draw(renk).text(at, metin, font=f, fill=255 - zemin, anchor='lm')
    ImageDraw.Draw(maske).text(at, metin, font=f, fill=255, anchor='lm', stroke_width=2, stroke_fill=255)
    return _koy(renk_t, renk.convert('RGBA')), _koy(maske_t, Image.merge('RGBA', (maske,) * 4))


def uygula(ham: bytes) -> bytes:
    """Özgün GFAC paketi -> Türkçe paket."""
    gfa = B.gfa_oku(ham)
    yeni = {}
    for e in gfa['entries']:
        veri = e['data']
        if veri[:4] != b'U\xaa8-':
            continue
        uyeler = {ad.split('/')[-1]: (ad, off, n) for ad, (_, off, n) in B.u8_members(veri).items()}
        al = lambda k: veri[uyeler[k][1]:uyeler[k][1] + uyeler[k][2]]
        degisen = {}
        for ad, k in (('strapA_640x480.tpl', 0), ('strapA_16_9_853x480.tpl', 106)):
            if ad in uyeler:
                degisen[ad] = _kayis(al(ad), k)
        for kok, metin, zemin, dugmeli in (('tittle_info_02', 'Wii Kumandasını yatay tutun.', 255, False),
                                           ('tittle_startbutton', 'tuşuna basın!', 0, True)):
            r, m = kok + '.tpl', kok + '_a.tpl'
            if r in uyeler:
                degisen[r], degisen[m] = _yazi(al(r), al(m), metin, zemin, dugmeli)
        if degisen:
            yeni[e['name']] = B.u8_replace(veri, {uyeler[k][0]: v for k, v in degisen.items()})
    assert yeni
    return B.gfa_yaz(gfa, yeni)
