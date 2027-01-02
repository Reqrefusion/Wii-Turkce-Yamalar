"""Conduit 2 bilek kayışı ekranları (99_90.gcs içindeki Scaleform dokuları).

Her ekran 640x448'dir ve altı CMPR parçaya bölünmüştür; 0x8550'deki işaretçi
listesi ekran başına altı doku tanımlayıcısı verir (+4 en, +8 boy, +0xA0 veri,
+0xA4 bayt). İlk dört ekran İngilizce A/B ve PAL A/B'dir.

Çalıştırma (yalnız 99_90.gcs yamasını ve XML/manifest satırını yeniler):
    python -X utf8 araclar/kayis.py --kaynak <99_90.gcs> [--onizle KLASOR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

from PIL import Image

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME.parent / 'araclar'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gorsel_metin as g  # noqa: E402
from kayis_ciz import ciz, _sablon, _kaydir  # noqa: E402

LISTE = 0x8550  # özgün açılmış verideki işaretçi listesi
YER = {(512, 256): (0, 0), (128, 256): (512, 0), (512, 128): (0, 256), (128, 128): (512, 256),
       (512, 64): (0, 384), (128, 64): (512, 384)}


def uygula(veri: bytearray, liste: int, onizle: Path | None = None) -> None:
    """Yer değiştirmesi tamamlanmış açılmış veride dört İngilizce ekranı yeniden çizer."""
    ozgun = bytes(veri)
    for ekran, tur in enumerate('ABAB'):
        parcalar = []
        for i in range(6):
            t = struct.unpack_from('>I', ozgun, liste + (ekran * 6 + i) * 4)[0]
            w, h = struct.unpack_from('>II', ozgun, t + 4)
            ofs, boy = struct.unpack_from('>II', ozgun, t + 0xA0)
            assert (w, h) in YER and boy == w * h // 2, (ekran, i, w, h, boy)
            parcalar.append((w, h, ofs, boy))
        im = Image.new('RGBA', (640, 448))
        for w, h, ofs, boy in parcalar:
            im.paste(g.ac(ozgun[ofs:ofs + boy], w, h, 14, None), YER[w, h])
        maske = Image.new('L', im.size)
        for kutu in _kaydir(_sablon(tur, True), -16):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        if onizle:
            onizle.mkdir(parents=True, exist_ok=True)
            im.save(onizle / f'SC2E8P_{ekran}.png')
        for w, h, ofs, boy in parcalar:
            x, y = YER[w, h]
            kirp = (x, y, x + w, y + h)
            if maske.crop(kirp).getbbox():
                veri[ofs:ofs + boy] = g.kodla(im.crop(kirp), ozgun[ofs:ofs + boy], 14, None, maske.crop(kirp))


def main() -> None:
    import compact
    import yama_uret as y
    ap = argparse.ArgumentParser()
    ap.add_argument('--kaynak', type=Path, required=True)
    ap.add_argument('--onizle', type=Path)
    a = ap.parse_args()
    assert a.kaynak.name == '99_90.gcs'
    y.KAYIS_ONIZLE = a.onizle
    rows, _ = y.input_rows()
    tam, info = y.patch_one(a.kaynak, rows)
    on = compact.build_prefix(a.kaynak, tam)
    riivo = GAME / 'yama/riivolution'
    (off, data), = compact.spans(a.kaynak, on)
    assert off + len(data) <= a.kaynak.stat().st_size
    rel = 'SC2E8P/files/99_90.gcs.part000'
    y.atomic(riivo / rel, data)
    xml = riivo / 'SC2E8P.xml'
    metin, n = re.subn(rb'(external="SC2E8P/files/99_90\.gcs\.part000" offset="0x84" length=")0x[0-9a-f]+(")',
                       lambda m: m[1] + hex(len(data)).encode() + m[2], xml.read_bytes())
    assert off == 0x84 and n == 1
    xml.write_bytes(metin)
    mp = GAME / 'yama/manifest.json'
    m = json.loads(mp.read_text(encoding='utf8'))
    for kayit in (v for v in m.values() if isinstance(v, list)):
        for i in kayit:
            if isinstance(i, dict) and i.get('name') == '99_90.gcs':
                i.update(info, patch=hashlib.sha256(on).hexdigest(), patch_length=len(tam), resize=False,
                         parts=[dict(file=rel, offset=off, length=len(data),
                                     sha=hashlib.sha256(data).hexdigest(), resize=False)])
    mp.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding='utf8', newline='\n')
    print('99_90.gcs', len(data), 'bayt')


if __name__ == '__main__':
    main()
