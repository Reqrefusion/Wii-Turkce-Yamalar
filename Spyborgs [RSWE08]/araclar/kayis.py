"""Bilek kayışı: dil WAD'ındaki WIISTRAPA/B dokuları (32 bayt başlık + 1024x512 CMPR)."""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'araclar'))
import gorsel_metin as g  # noqa: E402
from kayis_ciz import ciz, _sablon  # noqa: E402
from wad_codec import read_wad  # noqa: E402

KUTULAR = {'A': [(472, 238, 806, 290), (240, 374, 806, 456)],
           'B': [(495, 238, 812, 340), (240, 374, 806, 456)]}


def _doku(veri: bytes, tur: str) -> bytes:
    assert len(veri) == 32 + 1024 * 512 // 2
    ham = veri[32:]
    im = g.ac(ham, 1024, 512, 14, None).convert('RGBA')
    maske = Image.new('L', im.size)
    for (_, *kalan), kutu in zip(_sablon(tur, True), KUTULAR[tur]):
        x0, y0, x1, y1 = kutu
        im.paste((255, 255, 255, 255), (x0 - 12, y0, x0, y1))  # özgün ilk harflerin artığı
        ciz(im, 1.0, (kutu, *kalan))
        maske.paste(255, (x0 - 12, y0, x1, y1))
    return veri[:32] + g.kodla(im, ham, 14, None, maske)


def uygula(raw: bytes) -> dict:
    """WAD için {özet: yeni veri}."""
    rec, _, _, ad = read_wad(raw)
    sonuc = {}
    for h, uz, o in rec:
        for tur in 'AB':
            if ad[h].startswith(b'WIISTRAP' + tur.encode() + b'@'):
                sonuc[h] = _doku(raw[o:o + uz], tur)
    assert len(sonuc) == 2
    return sonuc
