"""Açılışta gösterilen bilek kayışı: cddata.dig 17. grup, 0 (EU) ve 3 (US) numaralı İngilizce TPL'ler.

16. gruptaki kopya strap.py ile çevrilir ama açılış ekranı bu gruptan okunur.
metin_yama_uret çağırır (etiket g17).
"""
import struct
import sys
from pathlib import Path

from PIL import Image

OYUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OYUN.parent / 'araclar'))
import gorsel_metin as g  # noqa: E402
from kayis_ciz import ciz, _sablon  # noqa: E402

GRUP = 0xAA11000
BOY = 0x12C800

def yamala(veri: bytes) -> bytes:
    """17. grubun özgün baytları -> aynı boyda Türkçe hali."""
    out = bytearray(veri)
    for sira in (0, 3):
        _, n, o, _ = struct.unpack_from('>4I', veri, sira * 16)
        p = veri.index(bytes.fromhex('0020af30'), o, o + n)
        tablo = struct.unpack_from('>I', veri, p + 8)[0]
        for i, tur in enumerate('AB'):
            ih = p + struct.unpack_from('>I', veri, p + tablo + i * 8)[0]
            boy, en, fmt, ofs = struct.unpack_from('>HHII', veri, ih)
            assert (en, boy, fmt) == (640, 480, 14)
            bas, uz = p + ofs, en * boy // 2
            ham = veri[bas:bas + uz]
            im = g.ac(ham, en, boy, 14, None).convert('RGBA')
            maske = Image.new('L', im.size)
            for kutu in _sablon(tur, True):
                ciz(im, 1.0, kutu)
                maske.paste(255, tuple(kutu[0]))
            out[bas:bas + uz] = g.kodla(im, ham, 14, None, maske)
    assert len(out) == len(veri)
    return bytes(out)

