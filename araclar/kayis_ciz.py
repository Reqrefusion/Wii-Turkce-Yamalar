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
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
import gorsel_metin as g
import refpack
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


# Kayış ekranı main.dol içinde Yaz0'lu strap.arc olan oyunlar: ID6 -> (dosya konumu, {doku: kutular})
DOL_OYUNLAR = {
    'RSPP01': (0x332de0, {
        'ht_example_00_E': [((30, 0, 606, 72), KALIN, BASLIK[2])],
        'ht_example_01_E': [((0, 2, 312, 104), DUZ, KANCA[2])],
    }),
    'RHAP01': (0x2e6060, {
        'ht_example_00_E': [((24, 22, 600, 106), KALIN, TUT + [[('Wii Kumandası kılıfını kullanın.', MAVI)]])],
        'ht_example_01_E': [((36, 6, 366, 110), DUZ, KANCA[2])],
        'ht_example_02_E': [((14, 10, 366, 70), DUZ, ALAN)],
    }),
}


def dol_uret(id6: str, onizle: Path | None = None) -> int:
    """Gömülü strap.arc açılır, yazı dokuları yenilenir, aynı yere <memory> yaması yazılır."""
    ofs, dokular = DOL_OYUNLAR[id6]
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    xml = riivo / f'{id6}.xml'
    with tempfile.TemporaryDirectory() as gecici:
        subprocess.run([str(s.ARAC / 'wit/wit.exe'), 'extract', str(next(s.WBFS.glob(f'*/{id6}.wbfs'))),
                        '--psel', 'data', '--pmode', 'none', '--files', '+/sys/main.dol', '--dest', gecici + '/x'],
                       check=True, capture_output=True)
        dol = (Path(gecici) / 'x/sys/main.dol').read_bytes()
    assert dol[ofs:ofs + 4] == b'Yaz0'
    duz = s.yaz0_ac(dol[ofs:])
    yeni = bytearray(duz)
    bulunan = set()
    for ad, _, k, z in s.yapraklar(duz):
        kok = ad.rsplit('/', 1)[-1].removesuffix('.tpl')
        if kok not in dokular:
            continue
        w, h, fmt = s._gorsel_bilgisi(duz, k)
        im = g.ac(duz[k:k + z], w, h, fmt, None)
        maske = Image.new('L', im.size)
        for kutu in dokular[kok]:
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        yeni[k:k + z] = g.kodla(im, duz[k:k + z], fmt, None, maske)
        bulunan.add(kok)
        if onizle:
            onizle.mkdir(parents=True, exist_ok=True)
            g.ac(bytes(yeni[k:k + z]), w, h, fmt, None).save(onizle / f'{id6}_{kok}.png')
    assert bulunan == set(dokular), bulunan
    # özgün sıkıştırılmış yerin sınırı: akışın tükettiği bayt sayısı
    yer = _yaz0_boyu(dol[ofs:])
    sikisik = s.yaz0_sikistir(bytes(yeni), dol[ofs:ofs + 16])
    assert len(sikisik) <= yer, ('sığmıyor', len(sikisik), yer)
    assert s.yaz0_ac(sikisik) == bytes(yeni)
    off, adr, boy = (struct.unpack_from('>18I', dol, i) for i in (0, 0x48, 0x90))
    ram = next(a + ofs - o for o, a, n in zip(off, adr, boy) if o <= ofs < o + n)
    hedef = riivo / f'{id6}_strap' / 'strap.bin'
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(sikisik)
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    metin = b''.join(l for l in metin.splitlines(True) if f'{id6}_strap/'.encode() not in l)
    satir = (f'    <memory offset="0x{ram:08x}" valuefile="{id6}_strap/strap.bin" '
             f'original="{dol[ofs:ofs + len(sikisik)].hex()}" />').encode() + nl
    i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + satir + metin[i:])
    return len(bulunan)


def _yaz0_boyu(b: bytes) -> int:
    n, i, o = int.from_bytes(b[4:8], 'big'), 16, 0
    while o < n:
        kod = b[i]
        i += 1
        for bit in range(7, -1, -1):
            if o >= n:
                break
            if kod >> bit & 1:
                i, o = i + 1, o + 1
                continue
            uz = b[i] >> 4
            i += 2
            if uz == 0:
                uz, i = b[i] + 0x12, i + 1
            else:
                uz += 2
            o += uz
    return i


# EA BIGF arşivinde RefPack'li .gsh (64 bayt başlık + RGBA8): ID6 -> {arşiv: (genişlik, {ad: kutular})}
def _heroes2(en: int) -> dict:
    k = (en - 640) // 2  # geniş ekranda düzen ortalı
    alt = ((k + 36, 383, k + 606, 435), KALIN, TUT)
    ek = '16_9_853x480' if k else '640x480'
    return {
        f'strapA_{ek}_English.gsh': [((k + 270, 224, k + 604, 272), DUZ, ALAN), alt],
        f'strapB_{ek}_English.gsh': [((k + 292, 222, k + 604, 322), DUZ, KANCA[2]), alt],
        f'strapC_{ek}_English.gsh': [
            ((k + 42, 47, k + 218, 75), DUZ, [[('Wii Zapper', GRI)]], 'orta'),
            ((k + 394, 290, k + 590, 368), DUZ, [[('Wii Kumandasını', KIRMIZI)], [("Wii Zapper'a", KIRMIZI)],
                                                   [('tam oturtun.', KIRMIZI)]]),
            ((k + 36, 405, k + 600, 434), DUZ, [[("Wii Zapper'ı iki elinizle sıkıca tutun.", MAVI)]], 'orta'),
        ],
    }


VIV_OYUNLAR = {
    'RM2E69': {'/data/trc/trc_strap_s.viv': (640, _heroes2(640)), '/data/trc/trc_strap_w.viv': (856, _heroes2(853))},
}


def viv_uret(id6: str, onizle: Path | None = None) -> int:
    """Her ekran yeniden sıkıştırılıp arşivdeki yerine parça yaması olarak yazılır (dosya büyümez)."""
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    xml = riivo / f'{id6}.xml'
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    satirlar = []
    hedef = riivo / f'{id6}_strap'
    hedef.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as gecici:
        for disc, (w, ekranlar) in VIV_OYUNLAR[id6].items():
            d = s._ozgun(id6, disc, Path(gecici))
            assert d[:4] == b'BIGF'
            girdiler, p = {}, 16
            for _ in range(struct.unpack_from('>I', d, 8)[0]):
                ofs, boy = struct.unpack_from('>II', d, p)
                son = d.index(b'\0', p + 8)
                girdiler[d[p + 8:son].decode()] = ofs, boy
                p = son + 1
            for ad, kutular in ekranlar.items():
                ofs, boy = girdiler[ad]
                yer = min([o for o, _ in girdiler.values() if o > ofs] + [len(d)]) - ofs
                duz = refpack.ac(d[ofs:ofs + boy])
                uz = w * 480 * 4
                assert duz[:4] == b'SHPG' and len(duz) >= 64 + uz and ofs % 4 == 0, ad
                veri = duz[64:64 + uz]
                im = g.ac(veri, w, 480, 6, None)
                maske = Image.new('L', im.size)
                for kutu in kutular:
                    ciz(im, 1.0, kutu)
                    maske.paste(255, tuple(kutu[0]))
                yeni = g.kodla(im, veri, 6, None, maske)
                if onizle:
                    onizle.mkdir(parents=True, exist_ok=True)
                    g.ac(yeni, w, 480, 6, None).save(onizle / f'{id6}_{ad[:-4]}.png')
                sik = refpack.sikistir(duz[:64] + yeni + duz[64 + uz:])
                assert len(sik) <= yer, ('sığmıyor', ad, len(sik), yer)
                bin_ad = ad.replace('.gsh', '.bin')
                veri_yaz = sik.ljust(min(boy, yer), b'\0')
                (hedef / bin_ad).write_bytes(veri_yaz)
                satirlar.append((f'    <file disc="{disc}" external="{id6}_strap/{bin_ad}" offset="0x{ofs:X}" '
                                 f'length="0x{len(veri_yaz):X}" resize="false" />').encode() + nl)
    metin = b''.join(l for l in metin.splitlines(True) if f'{id6}_strap/'.encode() not in l)
    i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + b''.join(satirlar) + metin[i:])
    return len(satirlar)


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
    for id6 in a.id or [*OYUNLAR, *DOL_OYUNLAR, *VIV_OYUNLAR]:
        uretici = dol_uret if id6 in DOL_OYUNLAR else viv_uret if id6 in VIV_OYUNLAR else uret
        adet = uretici(id6, a.onizle)
        print(id6, adet, 'ekran/doku yazıldı')


if __name__ == '__main__':
    main()
