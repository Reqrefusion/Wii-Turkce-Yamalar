"""Bilek kayışı: loc_advertise.swtd içindeki 853x480 CMPR dokular (A ve B). yama_uret çağırır.

Oyun açılışta bg_advertise_en.arc'taki 3. ve 4. dokuyu gösterir; aynı ekranların
bir kopyası da bg_advertise_strap_en.arc içindedir.
"""
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'araclar'))
import gorsel_metin as g  # noqa: E402
from kayis_ciz import ciz, _sablon  # noqa: E402
from london_codec import u8  # noqa: E402

# arşiv -> (A dokusunun sırası, B dokusunun sırası)
ARSIVLER = {'SurfRide/advertise/bg_advertise/bg_advertise_en.arc': (3, 4),
            'SurfRide/advertise/bg_advertise_strap/bg_advertise_strap_en.arc': (0, 1)}
TABAN = 64  # SWIF + SWTD başlığı; doku konumları buradan sayılır


def uygula(arsiv: str, original: bytes) -> bytes:
    out = bytearray(original)
    (_, ofs, boy, _), = [m for m in u8(original) if m[0].endswith('.swtd')]
    b = original[ofs:ofs + boy]
    assert b[32:36] == b'SWTD'
    tablo = struct.unpack_from('>I', b, TABAN + 8)[0]
    for tur, sira in zip('AB', ARSIVLER[arsiv]):
        t, _ = struct.unpack_from('>II', b, TABAN + tablo + sira * 8)
        boy_, en, fmt, at = struct.unpack_from('>HHII', b, TABAN + t)
        assert (en, boy_, fmt) == (853, 480, 14)
        at, n = ofs + TABAN + at, 856 * 480 // 2
        veri = original[at:at + n]
        im = g.ac(veri, 856, 480, 14, None).convert('RGBA')
        maske = Image.new('L', im.size)
        for kutu in _sablon(tur, True, k=107):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        out[at:at + n] = g.kodla(im, veri, 14, None, maske)
    assert len(out) == len(original)
    return bytes(out)
