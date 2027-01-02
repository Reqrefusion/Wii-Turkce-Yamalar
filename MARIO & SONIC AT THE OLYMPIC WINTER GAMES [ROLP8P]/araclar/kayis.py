"""Bilek kayışı: pretitle*.tls (TPL) içindeki ilk iki 853x480 CMPR doku (A ve B).

yama_uret bu çıktıyı manifest'e 'strap' türüyle koyar; dogrula yeniden üretip karşılaştırır.
"""
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'araclar'))
import gorsel_metin as g  # noqa: E402
from kayis_ciz import ciz, _sablon  # noqa: E402
from tls_ui import SOURCE  # noqa: E402

YOLLAR = ['csd/textures/pretitle.tls', 'csd/textures/pretitleus.tls']


def uygula(ham: bytes) -> bytes:
    out = bytearray(ham)
    tablo = struct.unpack_from('>I', ham, 8)[0]
    for i, tur in enumerate('AB'):
        ih = struct.unpack_from('>I', ham, tablo + i * 8)[0]
        boy, en, fmt, ofs = struct.unpack_from('>HHII', ham, ih)
        assert (en, boy, fmt) == (853, 480, 14)
        n = 856 * 480 // 2
        veri = ham[ofs:ofs + n]
        im = g.ac(veri, 856, 480, 14, None).convert('RGBA')
        maske = Image.new('L', im.size)
        for kutu in _sablon(tur, True, k=107):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        out[ofs:ofs + n] = g.kodla(im, veri, 14, None, maske)
    assert len(out) == len(ham)
    return bytes(out)


def patches(source=SOURCE):
    for yol in YOLLAR:
        ham = (source / yol).read_bytes()
        yield yol, ham, uygula(ham)
