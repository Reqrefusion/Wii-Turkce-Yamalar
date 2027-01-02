"""Bilek kayışı: strap/strap_e.arc içindeki iki BRRES (TEX0, 640x480 CMPR). yama_uret ve dogrula çağırır."""
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'araclar'))
import gorsel_metin as g  # noqa: E402
from kayis_ciz import ciz, _sablon  # noqa: E402
from colours_codec import u8  # noqa: E402

ARSIV = 'strap_e.arc'


def uygula(original: bytes) -> bytes:
    out = bytearray(original)
    uyeler = {ad: (o, n) for ad, o, n, *_ in u8(original)}
    for tur in 'AB':
        o, n = uyeler[f'/arc/strap{tur}.brres']
        t = original.index(b'TEX0', o, o + n)
        bas = t + struct.unpack_from('>I', original, t + 0x10)[0]
        en, boy = struct.unpack_from('>HH', original, t + 0x1C)
        assert (en, boy) == (640, 480) and struct.unpack_from('>I', original, t + 0x20)[0] == 14
        uz = en * boy // 2
        veri = original[bas:bas + uz]
        im = g.ac(veri, en, boy, 14, None).convert('RGBA')
        maske = Image.new('L', im.size)
        for kutu in _sablon(tur, True):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        out[bas:bas + uz] = g.kodla(im, veri, 14, None, maske)
    assert len(out) == len(original)
    return bytes(out)
