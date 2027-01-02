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
import io
import sys
import tempfile
import zlib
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


# Nintendo'nun standart kayış şablonu (640x480 tasarım): ODA = A ekranı, KUMANDA = B ekranı
def _sablon(tur: str, mavi3: bool = False, k: int = 0, sx: float = 1.0, sy: float = 1.0) -> list:
    def r(x0, y0, x1, y1):
        return round((x0 + k) * sx), round(y0 * sy), round((x1 + k) * sx), round(y1 * sy)
    mavi = TUT + ([[('Wii Kumandası kılıfını kullanın.', MAVI)]] if mavi3 else [])
    ust = (r(270, 224, 604, 272), DUZ, ALAN) if tur == 'A' else (r(292, 222, 604, 322), DUZ, KANCA[2])
    return [ust, (r(36, 360 if mavi3 else 383, 606, 440 if mavi3 else 435), KALIN, mavi)]


def _donkey() -> list:  # RDKE01: 32 bayt başlık + RGBA8
    return [(f'/data/system/strap{t}{en}.d4', 32, w, 480, 6, 1.0, _sablon(t, k=k))
            for t in 'AB' for en, w, k in (('640', 640, 0), ('853', 856, 106))]


def _donking() -> list:  # R2KP54: U8 arşivi içinde TPL (RGB565) ve geniş ekran için ayrı TPL
    liste = []
    for ad, ofsA, ofsB in (('English', 0xA40, 0x96A80), ('EnglishUSA', 0xA60, 0x96AA0)):
        disc = f'/StrapReminderData/L_Strap640x480{ad}.arc'
        liste += [(disc, ofsA, 640, 480, 4, 1.0, _sablon('A', True)),
                  (disc, ofsB, 640, 480, 4, 1.0, _sablon('B', True))]
    for ad, ofsA, ofsB in (('English', 0xA40, 0xC8580), ('EnglishUSA', 0xA80, 0xC85C0)):
        disc = f'/StrapReminderData/L_Strap853x480{ad}.arc'
        liste += [(disc, ofsA, 852, 480, 4, 1.0, _sablon('A', True, k=106)),
                  (disc, ofsB, 852, 480, 4, 1.0, _sablon('B', True, k=106))]
    liste += [(f'/StrapReminderData/strap{t}_640x480_English.tpl', 0x40, 640, 480, 4, 1.0, _sablon(t, True))
              for t in 'AB']
    return liste + [(f'/StrapReminderData/strap{t}_16_9_852x480_English.tpl', 0x40, 852, 480, 4, 1.0,
                     _sablon(t, True, k=106)) for t in 'AB']


def _mickey() -> list:  # SERP4Q: NIF içinde 270. bayttan başlayan RGBA8
    return [(f'/Nintendo/Wii_Strap_Reminder/EU/strap{t}_English.nif_wii', 270, 640, 480, 6, 1.0,
             _sablon(t, True)) for t in 'AB']


def _bigbeach() -> list:  # RVVP78: .asset içinde 1024x512 CMPR (640x480 ekrana ölçeklenir)
    return [(f'/overlays/common/wii_strap_reminder/{b}_strapA_640x480_english.asset', 0x170, 1024, 512, 14,
             1.6, _sablon('A', True, sx=1.6, sy=512 / 480)) for b in ('eu', 'us')]


def _zack() -> list:  # RTZP08: 16 bayt başlık + zlib'li CMPR (kendi yerleşimi)
    liste = []
    for ad, w, k in (('608x456', 608, 0), ('16_9_832x456', 832, 112)):
        liste.append((f'/Demo/Strap/strapA_{ad}_English.ppg', 0, w, 456, 14, 1.0,
                      [((k + 254, 211, k + 602, 260), DUZ, ALAN), ((k + 22, 372, k + 602, 424), KALIN, TUT)],
                      'zlib'))
    return liste


OYUNLAR.update({'RDKE01': _donkey(), 'R2KP54': _donking(), 'SERP4Q': _mickey(), 'RVVP78': _bigbeach(),
                'RTZP08': _zack()})


def _lz11_ac(d: bytes) -> bytes:
    n, i = int.from_bytes(d[1:4], 'little'), 4
    if n == 0:
        n, i = int.from_bytes(d[4:8], 'little'), 8
    o = bytearray()
    while len(o) < n:
        bayrak, i = d[i], i + 1
        for bit in range(8):
            if len(o) >= n:
                break
            if not bayrak & (0x80 >> bit):
                o.append(d[i])
                i += 1
                continue
            a = d[i] >> 4
            if a == 0:
                uz, i = ((d[i] & 15) << 4 | d[i + 1] >> 4) + 0x11, i + 1
            elif a == 1:
                uz, i = ((d[i] & 15) << 12 | d[i + 1] << 4 | d[i + 2] >> 4) + 0x111, i + 2
            else:
                uz = a + 1
            geri, i = ((d[i] & 15) << 8 | d[i + 1]) + 1, i + 2
            for _ in range(uz):
                o.append(o[-geri])
    return bytes(o)


def _lz11_sikistir(d: bytes, en_cok: int = 0x10110) -> bytes:
    n, i, zincir = len(d), 0, {}
    o = bytearray([0x11]) + n.to_bytes(3, 'little')

    def ekle(p):
        if p + 3 <= n:
            zincir.setdefault(d[p:p + 3], []).append(p)
    while i < n:
        yer, bayrak = len(o), 0
        o.append(0)
        for bit in range(8):
            if i >= n:
                break
            en, geri, sinir = 0, 0, min(en_cok, n - i)
            for p in reversed(zincir.get(d[i:i + 3], [])[-32:]):
                if i - p > 4096:
                    break
                if i - p < 2:  # oyunun açıcısı 1 uzaklığı kaldırmıyor
                    continue
                u = 3
                while u < sinir and d[p + u] == d[i + u]:
                    u += 1
                if u > en:
                    en, geri = u, i - p
                    if u == sinir:
                        break
            if en < 3:
                o.append(d[i])
                ekle(i)
                i += 1
                continue
            bayrak |= 0x80 >> bit
            g1 = geri - 1
            if en <= 0x10:
                o += bytes([(en - 1) << 4 | g1 >> 8, g1 & 255])
            elif en <= 0x110:
                u = en - 0x11
                o += bytes([u >> 4, (u & 15) << 4 | g1 >> 8, g1 & 255])
            else:
                u = en - 0x111
                o += bytes([0x10 | u >> 12, u >> 4 & 255, (u & 15) << 4 | g1 >> 8, g1 & 255])
            for p in range(i, i + en):
                ekle(p)
            i += en
        o[yer] = bayrak
    return bytes(o)


def _sonic(oku, onizle) -> dict:
    """RSVP8P: LZ11'li .onz içinde A ve B ekranı; her ekran yan yana iki 512x512 RGB565 GVR (854x480)."""
    cikti = {}
    for dil in ('UK', 'US'):
        disc = f'/one_wii/load_etc/strap_{dil}.onz'
        u = bytearray(_lz11_ac(oku(disc)))
        for n, tur in enumerate('AB'):
            yerler = [0x180 + (2 * n + j) * 0x80040 for j in (0, 1)]
            assert all(u[p - 16:p - 12] == b'GVRT' and u[p - 5] == 4 for p in yerler), disc
            parcalar = [bytes(u[p:p + 0x80000]) for p in yerler]
            im = Image.new('RGBA', (1024, 512))
            for j, veri in enumerate(parcalar):
                im.paste(g.ac(veri, 512, 512, 4, None), (j * 512, 0))
            maskeler = Image.new('L', im.size)
            for kutu in _sablon(tur, True, k=106):
                ciz(im, 1.0, kutu)
                maskeler.paste(255, tuple(kutu[0]))
            for j, (p, veri) in enumerate(zip(yerler, parcalar)):
                kes = (j * 512, 0, j * 512 + 512, 512)
                u[p:p + 0x80000] = g.kodla(im.crop(kes), veri, 4, None, maskeler.crop(kes))
            if onizle:
                im.save(onizle / f'RSVP8P_{dil}_{tur}.png')
        # Dosya özgününden küçük olursa oyun ekranı açamıyor (siyah kalıyor); eşleşme boyunu kısıtlayıp büyük tut
        cikti[disc] = _lz11_sikistir(bytes(u), 64)
        assert len(cikti[disc]) >= len(oku(disc)) and _lz11_ac(cikti[disc]) == bytes(u), disc
    return cikti


OZEL = {'RSVP8P': _sonic}


def _sumo() -> list:  # SAVX5G: PTEX kabında CMPR; 4:3 640x480, geniş ekran 640x360 (854x480'in 0,75'i)
    liste = []
    for dil in ('EN', 'US'):
        for ek, h, ikinci, o in (('4_3_', 480, 0x2E880, dict()), ('', 360, 0x25280, dict(k=106, sx=0.75, sy=0.75))):
            disc = f'/Platform/Wii/SumoTool/Wriststrap_screen/wriststrap_screen_{ek}{dil}.dat'
            liste += [(disc, ofs, 640, h, 14, 1.0, _sablon(t, True, **o)) for t, ofs in (('A', 0x80), ('B', ikinci))]
    return liste


OYUNLAR['SAVX5G'] = _sumo()


# Wii Zapper kullanım ekranı (640x480 tasarım)
ZAPPER = [((43, 50, 218, 74), DUZ, [[('Wii Zapper Kullanımı', GRI)]], 'orta'),
          ((392, 290, 598, 368), DUZ, [[('Wii Kumandasını', KIRMIZI)], [("Wii Zapper'a tam olarak", KIRMIZI)],
                                       [('yerleştirin.', KIRMIZI)]]),
          ((30, 404, 610, 434), DUZ, [[("Wii Zapper'ı iki elinizle sıkıca tutun.", MAVI)]], 'orta')]


def _pikmin() -> list:  # R9IP01: 32 bayt başlıklı BTI (CMPR), şablon 13-20 piksel yukarıda
    liste = []
    for ad, w, k in (('608x456', 608, -10), ('16_9_832x456', 832, 102)):
        for t in 'AB':
            ust = ((260 + k, 209, 594 + k, 259), DUZ, ALAN) if t == 'A' else ((282 + k, 209, 594 + k, 309), DUZ, KANCA[2])
            alt = ((26 + k, 340, 596 + k, 420), KALIN, TUT + [[('Wii Kumandası kılıfını kullanın.', MAVI)]])
            liste.append((f'/Wii_Strap_Reminder/eu/bti/strap{t}_{ad}_eng.bti', 32, w, 456, 14, 1.0, [ust, alt]))
    return liste


def _punchout() -> list:  # R7PP01: 512x512 CMPR, 640 genişlik 512'ye sıkıştırılmış
    alt = ((30, 382, 492, 470), KALIN, TUT + [[('Wii Kumandası kılıfını kullanın.', MAVI)]])
    return [(f'/art/fe/streaming/eu_strap{t}_english.data', 0x800, 512, 512, 14, 0.8, [ust, alt], 'mip')
            for t, ust in (('a', ((216, 236, 502, 300), DUZ, ALAN)), ('b', ((232, 236, 502, 350), DUZ, KANCA[2])))]


def _mw_reflex() -> list:  # RJAP52: 28 bayt başlıklı IWI (CMPR)
    liste = [(f'/images/strap{t}_640x480_english{ek}.iwi', 28, 640, 480, 14, 1.0, _sablon(t.upper(), True))
             for t in 'ab' for ek in ('', '_eu')]
    return liste + [('/images/zap_bh_english.iwi', 28, 640, 480, 14, 1.0, ZAPPER)]


OYUNLAR.update({'R9IP01': _pikmin(), 'R7PP01': _punchout(), 'RJAP52': _mw_reflex()})


def _ghost_squad(oku, onizle) -> dict:
    """RGSP8P: her ekran yan yana iki GVR (512x512 + 128x512 CMPR, 32 bayt başlık)."""
    ekranlar = [(f'strap{t}_640x480_English', _sablon(t, True)) for t in 'AB']
    ekranlar += [(f'wii_zapper_640x480_{dil}', ZAPPER) for dil in ('en', 'us')]
    cikti = {}
    for ad, kutular in ekranlar:
        yollar = [f'/strap/{ad}_{j}.gvr' for j in (1, 2)]
        dosyalar = [oku(y) for y in yollar]
        genislik = (512, 128)
        im = Image.new('RGBA', (640, 512))
        for j, (d, w) in enumerate(zip(dosyalar, genislik)):
            assert d[16:20] == b'GVRT' and d[27] == 14, yollar[j]
            im.paste(g.ac(d[32:32 + w * 256], w, 512, 14, None), (512 * j, 0))
        maske = Image.new('L', im.size)
        for kutu in kutular:
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        for j, (yol, d, w) in enumerate(zip(yollar, dosyalar, genislik)):
            kes = (512 * j, 0, 512 * j + w, 512)
            veri = d[32:32 + w * 256]
            cikti[yol] = d[:32] + g.kodla(im.crop(kes), veri, 14, None, maske.crop(kes)) + d[32 + w * 256:]
        if onizle:
            im.save(onizle / f'RGSP8P_{ad}.png')
    return cikti


OZEL['RGSP8P'] = _ghost_squad


# "Reminder: Securely fasten the wrist strap" düzeni (640x480)
HATIRLATMA = [((48, 40, 612, 100), KALIN, [[('Uyarı:', MAVI)], [('Bilek kayışını gösterildiği gibi sıkıca takın.', MAVI)]]),
              ((310, 320, 622, 426), DUZ, KANCA[2])]
OYUNLAR['RODP01'] = [('/Menu/TitleStrap_us.tpx', 0x80, 640, 480, 14, 1.0, HATIRLATMA)]


def _wii_fit(oku, onizle) -> dict:
    """RFPP01: Yaz0'lı düzen arşivinde, dil başına ayrı yazı dokuları (İngilizce = _U)."""
    disc = '/LayoutCommon/RPHealthTitle/common.carc'
    kaynak = oku(disc)
    u = bytearray(s.yaz0_ac(kaynak))
    dokular = [
        (0x1345C0, 608, 112, 5, [((18, 20, 604, 108), KALIN, TUT + [[('Wii Kumandası kılıfını kullanın.', MAVI)]])]),
        (0x19F9C0, 368, 112, 14, [((38, 10, 366, 110), DUZ, KANCA[2])]),
        (0x1E12C0, 368, 112, 14, [((14, 8, 366, 80), DUZ, ALAN)]),
    ]
    for n, (tpl, w, h, fmt, kutular) in enumerate(dokular):
        ofs, boy = s._tpl_dokusu(u, tpl)
        assert boy == s._doku_boyu(w, h, fmt), hex(tpl)
        veri = bytes(u[ofs:ofs + boy])
        im = g.ac(veri, w, h, fmt, None)
        maske = Image.new('L', im.size)
        for kutu in kutular:
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        u[ofs:ofs + boy] = g.kodla(im, veri, fmt, None, maske)
        if onizle:
            g.ac(bytes(u[ofs:ofs + boy]), w, h, fmt, None).save(onizle / f'RFPP01_{n}.png')
    return {disc: s.yaz0_sikistir(bytes(u), kaynak[:16])}


OZEL['RFPP01'] = _wii_fit


# Büyük arşivin içindeki tek dokuyu değiştiren parça yamaları: (disk, ofset, g, y, biçim, yatay ölçek, kutular, ad)
PARCALAR = {
    'R2VP01': [('/texture_eu.arc', 0x283FE0, 512, 512, 4, 0.8, [
        ((34, 64, 173, 90), DUZ, [[('Wii Zapper Kullanımı', GRI)]], 'orta'),
        ((314, 306, 478, 382), DUZ, [[('Wii Kumandasını', KIRMIZI)], [("Wii Zapper'a tam olarak", KIRMIZI)],
                                     [('yerleştirin.', KIRMIZI)]]),
        ((14, 418, 498, 458), DUZ, [[("Wii Zapper'ı iki elinizle sıkıca tutun.", MAVI)]], 'orta')], 'zappereen')],
}


def _parca_yaz(id6: str, parcalar: list) -> int:
    """[(disk yolu, konum, veri, ad)] -> <id>_strap/ dosyaları ve XML'de kısmi <file> satırları."""
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    xml = riivo / f'{id6}.xml'
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    hedef = riivo / f'{id6}_strap'
    hedef.mkdir(exist_ok=True)
    satirlar = []
    for disc, ofs, veri, ad in parcalar:
        assert ofs % 4 == 0, ad
        (hedef / f'{ad}.bin').write_bytes(veri)
        satirlar.append((f'    <file disc="{disc}" external="{id6}_strap/{ad}.bin" offset="0x{ofs:X}" '
                         f'length="0x{len(veri):X}" resize="false" />').encode() + nl)
    metin = b''.join(l for l in metin.splitlines(True) if f'{id6}_strap/'.encode() not in l)
    i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + b''.join(satirlar) + metin[i:])
    return len(satirlar)


def donkey_kong_uret(id6: str, onizle: Path | None = None) -> int:
    """SF8P01: NoNAND.pak'ta CMPD sıkıştırılmış, dikey ters duran 640x480 CMPR TXTR'ler (yerinde)."""
    sys.path.insert(0, str(s.oyun_klasoru(id6) / 'araclar'))
    import cikar
    import yama_uret
    parcalar = []
    with tempfile.TemporaryDirectory() as gecici:
        pak = Path(gecici) / 'NoNAND.pak'
        pak.write_bytes(s._ozgun(id6, '/NoNAND.pak', Path(gecici)))
        _, _, rb, satirlar = cikar.header(pak)
        dosya = pak.read_bytes()
    for sira, tur in ((72, 'A'), (68, 'B')):
        sikisik, tip, _, boy, ofs = satirlar[sira]
        eski = dosya[rb + ofs:rb + ofs + boy]
        ham = cikar.decompress(eski, sikisik)
        assert tip == b'TXTR' and struct.unpack_from('>IHH', ham) == (10, 640, 480) and len(ham) == 12 + 153600
        im = g.ac(ham[12:], 640, 480, 14, None).convert('RGBA').transpose(Image.FLIP_TOP_BOTTOM)
        maske = Image.new('L', im.size)
        for kutu in _sablon(tur, True):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        if onizle:
            onizle.mkdir(parents=True, exist_ok=True)
            im.save(onizle / f'{id6}_{tur}.png')
        ters = Image.FLIP_TOP_BOTTOM
        yeni = ham[:12] + g.kodla(im.transpose(ters), ham[12:], 14, None, maske.transpose(ters))
        paket = yama_uret.texture_cmpd(yeni, eski)
        assert len(paket) <= boy and cikar.decompress(paket, 1) == yeni, (tur, len(paket), boy)
        parcalar.append(('/NoNAND.pak', rb + ofs, paket + eski[len(paket):], f'strap{tur}'))
    return _parca_yaz(id6, parcalar)


def _dol_oku(id6: str) -> bytes:
    with tempfile.TemporaryDirectory() as gecici:
        subprocess.run([str(s.ARAC / 'wit/wit.exe'), 'extract', str(next(s.WBFS.glob(f'*/{id6}.wbfs'))),
                        '--psel', 'data', '--pmode', 'none', '--files', '+/sys/main.dol', '--dest', gecici + '/x'],
                       check=True, capture_output=True)
        return (Path(gecici) / 'x/sys/main.dol').read_bytes()


def _bellek_yaz(id6: str, dol: bytes, yamalar: list) -> int:
    """[(main.dol konumu, yeni bayt, ad)] -> <memory> satırları (özgün bayt denetimli)."""
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    xml = riivo / f'{id6}.xml'
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    off, adr, boy = (struct.unpack_from('>18I', dol, i) for i in (0, 0x48, 0x90))
    (riivo / f'{id6}_strap').mkdir(exist_ok=True)
    satirlar = []
    for ofs, veri, ad in yamalar:
        ram = next(a + ofs - o for o, a, n in zip(off, adr, boy) if o <= ofs < o + n)
        (riivo / f'{id6}_strap' / f'{ad}.bin').write_bytes(veri)
        satirlar.append((f'    <memory offset="0x{ram:08x}" valuefile="{id6}_strap/{ad}.bin" '
                         f'original="{dol[ofs:ofs + len(veri)].hex()}" />').encode() + nl)
    metin = b''.join(l for l in metin.splitlines(True) if f'{id6}_strap/'.encode() not in l)
    i = metin.rindex(b'\n', 0,metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + b''.join(satirlar) + metin[i:])
    return len(satirlar)


def _lz10_ac(d: bytes) -> tuple[bytes, int]:
    """(açılmış veri, tüketilen bayt sayısı)."""
    n, i = int.from_bytes(d[1:4], 'little'), 4
    o = bytearray()
    while len(o) < n:
        bayrak, i = d[i], i + 1
        for bit in range(7, -1, -1):
            if len(o) >= n:
                break
            if bayrak >> bit & 1:
                uz, geri = (d[i] >> 4) + 3, ((d[i] & 15) << 8 | d[i + 1]) + 1
                i += 2
                for _ in range(uz):
                    o.append(o[-geri])
            else:
                o.append(d[i])
                i += 1
    return bytes(o), i


def _lz10_sikistir(d: bytes) -> bytes:
    """En iyi ayrıştırmalı LZ10: özgün yuvaya sığsın diye (eşit 9 bit, eşleşme 17 bit)."""
    n, zincir, eslesme = len(d), {}, []
    for i in range(n):
        en, geri, sinir = 0, 0, min(18, n - i)
        adaylar = zincir.get(d[i:i + 3], [])
        for p in reversed(adaylar[-256:]):
            if i - p > 4096:
                break
            u = 3
            while u < sinir and d[p + u] == d[i + u]:
                u += 1
            if u > en and u <= sinir:
                en, geri = u, i - p
                if u == sinir:
                    break
        eslesme.append((en, geri))
        zincir.setdefault(d[i:i + 3], []).append(i)
    bedel, secim = [0] * (n + 1), [1] * n
    for i in range(n - 1, -1, -1):
        bedel[i] = bedel[i + 1] + 9
        for u in range(3, eslesme[i][0] + 1):
            if bedel[i + u] + 17 < bedel[i]:
                bedel[i], secim[i] = bedel[i + u] + 17, u
    o, i = bytearray([0x10]) + n.to_bytes(3, 'little'), 0
    while i < n:
        yer, bayrak = len(o), 0
        o.append(0)
        for bit in range(7, -1, -1):
            if i >= n:
                break
            u = secim[i]
            if u == 1:
                o.append(d[i])
            else:
                geri = eslesme[i][1] - 1
                o += bytes([(u - 3) << 4 | geri >> 8, geri & 255])
                bayrak |= 1 << bit
            i += u
        o[yer] = bayrak
    return bytes(o)


def paper_mario_uret(id6: str, onizle: Path | None = None) -> int:
    """R8PP01: main.dol içinde LZ10'lu TPL'ler (608x456 ve 832x456 İngilizce), aynı yuvaya."""
    dol = _dol_oku(id6)
    yamalar = []
    for ofs, en, k_, ad in ((0x3D9988, 608, 0, 'strap43'), (0x3E2DF0, 832, 112, 'strap169')):
        duz, yer = _lz10_ac(dol[ofs:])
        bas, boy = s._tpl_dokusu(duz, 0)
        assert boy == en * 456 // 2, ad
        veri = duz[bas:bas + boy]
        im = g.ac(veri, en, 456, 14, None)
        maske = Image.new('L', im.size)
        for kutu in (((256 + k_, 212, 600 + k_, 262), DUZ, ALAN), ((26 + k_, 372, 596 + k_, 424), KALIN, TUT)):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        u = bytearray(duz)
        u[bas:bas + boy] = g.kodla(im, veri, 14, None, maske)
        yeni = _lz10_sikistir(bytes(u))
        assert len(yeni) <= yer and _lz10_ac(yeni)[0] == bytes(u), (ad, len(yeni), yer)
        if onizle:
            onizle.mkdir(parents=True, exist_ok=True)
            g.ac(bytes(u[bas:bas + boy]), en, 456, 14, None).save(onizle / f'{id6}_{ad}.png')
        yamalar.append((ofs, yeni, ad))
    # "yatay tutun" balonu düz metindir; oyunun font kodlamasında ı = 0x83
    eski = b'Hold the Wii Remote sideways.\0\0\0'
    yeni = 'Wii Kumandasını yatay tutun.'.replace('ı', '\x83').encode('latin-1').ljust(len(eski), b'\0')
    assert dol[0x332154:0x332154 + len(eski)] == eski
    yamalar.append((0x332154, yeni, 'yatay'))
    return _bellek_yaz(id6, dol, yamalar)


def tatsunoko_uret(id6: str, onizle: Path | None = None) -> int:
    """STKE08: menu/009 FPK içindeki logo.brtex (TEX0; İngilizce A/B, 640 ve 854)."""
    import fpk_eighting as fpk
    disc = '/fpack/menu/009/0000.fpk'
    with tempfile.TemporaryDirectory() as gecici:
        ham = s._ozgun(id6, disc, Path(gecici))
    ad ='menu/main/logo/0001.brtex'
    _, a, c, u, _ = next(k for k in fpk.dizin(ham) if k[0] == ad)
    duz = bytearray(fpk.ac(ham[a:a + c], u))
    n = 0
    for t, tur, w, k_ in ((0xAF820, 'A', 640, 0), (0xD5060, 'B', 640, 0), (0xFA8A0, 'A', 856, 106), (0x12CB60, 'B', 856, 106)):
        assert duz[t:t + 4] == b'TEX0' and struct.unpack_from('>I', duz, t + 0x20)[0] == 14
        bas, boy = t + struct.unpack_from('>I', duz, t + 0x10)[0], w * 480 // 2
        veri = bytes(duz[bas:bas + boy])
        im = g.ac(veri, w, 480, 14, None)
        maske = Image.new('L', im.size)
        for kutu in _sablon(tur, True, k=k_):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        duz[bas:bas + boy] = g.kodla(im, veri, 14, None, maske)
        n += 1
        if onizle:
            onizle.mkdir(parents=True, exist_ok=True)
            g.ac(bytes(duz[bas:bas + boy]), w, 480, 14, None).save(onizle / f'{id6}_{tur}{w}.png')
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    hedef = riivo / id6 / 'files' / disc.lstrip('/')
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(fpk.degistir(ham, {ad: bytes(duz)}))
    xml = riivo / f'{id6}.xml'
    metin = xml.read_bytes()
    if f'disc="{disc}"'.encode() not in metin:
        nl = b'\r\n' if b'\r\n' in metin else b'\n'
        i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
        xml.write_bytes(metin[:i] + f'    <file disc="{disc}" external="{id6}/files{disc}" />'.encode() + nl + metin[i:])
    return n


def parca_uret(id6: str, onizle: Path | None = None) -> int:
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    xml = riivo / f'{id6}.xml'
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    satirlar = []
    hedef = riivo / f'{id6}_strap'
    hedef.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as gecici:
        kaynaklar = {}
        for disc, ofs, w, h, fmt, sx, kutular, ad in PARCALAR[id6]:
            if disc not in kaynaklar:
                kaynaklar[disc] = s._ozgun(id6, disc, Path(gecici))
            boy = s._doku_boyu(w, h, fmt)
            veri = kaynaklar[disc][ofs:ofs + boy]
            assert len(veri) == boy and ofs % 4 == 0, ad
            im = g.ac(veri, w, h, fmt, None)
            maske = Image.new('L', im.size)
            for kutu in kutular:
                ciz(im, sx, kutu)
                maske.paste(255, tuple(kutu[0]))
            yeni = g.kodla(im, veri, fmt, None, maske)
            if onizle:
                onizle.mkdir(parents=True, exist_ok=True)
                g.ac(yeni, w, h, fmt, None).save(onizle / f'{id6}_{ad}.png')
            (hedef / f'{ad}.bin').write_bytes(yeni)
            satirlar.append((f'    <file disc="{disc}" external="{id6}_strap/{ad}.bin" offset="0x{ofs:X}" '
                             f'length="0x{boy:X}" resize="false" />').encode() + nl)
    metin = b''.join(l for l in metin.splitlines(True) if f'{id6}_strap/'.encode() not in l)
    i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + b''.join(satirlar) + metin[i:])
    return len(satirlar)


def _kaydir(kutular: list, dy: int) -> list:
    return [((x0, y0 + dy, x1, y1 + dy), *kalan) for (x0, y0, x1, y1), *kalan in kutular]


def _hawx() -> list:  # RTAE41: TPL RGB565; geniş ekran için ayrı 856x480
    return [(f'/data/textures/loading_screens/wriststrap/{ad}{g_}.tpl', 64, w, 480, 4, 1.0, _sablon(t, True, k=k_))
            for ad, t in (('wriststrap1_e', 'A'), ('wriststrap_e', 'B')) for g_, w, k_ in (('', 640, 0), ('w', 856, 108))]


OYUNLAR.update({'RTAE41': _hawx(), 'RVYP52': _mw_reflex(),
                  # Dragon Ball Revenge of King Piccolo: U8 içinde başlıksız 640x480 RGB565
                  'R7GPAF': [(f'/B_ENG/MENU/top_0{i}.arc', 1024, 640, 480, 4, 1.0, _sablon(t, True))
                             for i, t in ((0, 'A'), (1, 'B'))],
                  # Black Ops: 32 bayt başlık; kayış ekranları oyunun kendi aracında Türkçe
                  'SC7E52': [('/images/zap_bh_english.iwi', 32, 640, 480, 14, 1.0, ZAPPER)]})


def _lzss_ac(d: bytes) -> bytes:
    """Vanillaware FCMP: 12 bayt başlık + 4 KiB pencereli klasik LZSS."""
    n, i = int.from_bytes(d[4:8], 'little'), 12
    o, pencere, r = bytearray(), bytearray(4096), 0xFEE
    while len(o) < n:
        bayrak, i = d[i], i + 1
        for bit in range(8):
            if len(o) >= n:
                break
            if bayrak >> bit & 1:
                cikan, i = [d[i]], i + 1
            else:
                p, uz = d[i] | (d[i + 1] & 0xF0) << 4, (d[i + 1] & 15) + 3
                i += 2
                cikan = None
            for j in range(uz if cikan is None else 1):
                c = pencere[(p + j) & 4095] if cikan is None else cikan[0]
                o.append(c)
                pencere[r] = c
                r = (r + 1) & 4095
    return bytes(o)


def _lzss_sikistir(d: bytes, baslik: bytes) -> bytes:
    n, i, zincir = len(d), 0, {}
    o = bytearray(baslik[:4]) + n.to_bytes(4, 'little') + baslik[8:12]

    def ekle(p):
        if p + 3 <= n:
            zincir.setdefault(d[p:p + 3], []).append(p)
    while i < n:
        yer, bayrak = len(o), 0
        o.append(0)
        for bit in range(8):
            if i >= n:
                break
            en, bas, sinir = 0, 0, min(18, n - i)
            for p in reversed(zincir.get(d[i:i + 3], [])[-32:]):
                if i - p > 4000:
                    break
                u = 3
                while u < sinir and d[p + u] == d[i + u]:
                    u += 1
                if u > en:
                    en, bas = u, p
                    if u == sinir:
                        break
            if en < 3:
                bayrak |= 1 << bit
                o.append(d[i])
                ekle(i)
                i += 1
                continue
            konum = (0xFEE + bas) & 4095
            o += bytes([konum & 255, konum >> 4 & 0xF0 | en - 3])
            for p in range(i, i + en):
                ekle(p)
            i += en
        o[yer] = bayrak
    return bytes(o)


def muramasa_uret(id6: str, onizle: Path | None = None) -> int:
    """RSFP99: PAL İngilizce kayışı main.dol içine gömülü FCMP bloğu (diskteki strap_en.ftx okunmuyor)."""
    ofs, yer = 0x313960, 0x13560
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    xml = riivo / f'{id6}.xml'
    with tempfile.TemporaryDirectory() as gecici:
        subprocess.run([str(s.ARAC / 'wit/wit.exe'), 'extract', str(next(s.WBFS.glob(f'*/{id6}.wbfs'))),
                        '--psel', 'data', '--pmode', 'none', '--files', '+/sys/main.dol', '--dest', gecici + '/x'],
                       check=True, capture_output=True)
        dol = (Path(gecici) / 'x/sys/main.dol').read_bytes()
    assert dol[ofs:ofs + 4] == b'FCMP' and dol[ofs + yer:ofs + yer + 4] == b'FCMP'
    u = bytearray(_lzss_ac(dol[ofs:ofs + yer]))
    for tur, tpl in (('A', 0xC0), ('B', 0x25980)):
        bas, boy = s._tpl_dokusu(u, tpl)
        assert boy == 640 * 480 // 2, hex(tpl)
        veri = bytes(u[bas:bas + boy])
        im = g.ac(veri, 640, 480, 14, None)
        maske = Image.new('L', im.size)
        for kutu in _sablon(tur, True):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        u[bas:bas + boy] = g.kodla(im, veri, 14, None, maske)
        if onizle:
            onizle.mkdir(parents=True, exist_ok=True)
            g.ac(bytes(u[bas:bas + boy]), 640, 480, 14, None).save(onizle / f'{id6}_{tur}.png')
    yeni = _lzss_sikistir(bytes(u), dol[ofs:ofs + 12])
    assert len(yeni) <= yer and _lzss_ac(yeni) == bytes(u), ('sığmıyor', len(yeni), yer)
    off, adr, boyut = (struct.unpack_from('>18I', dol, i) for i in (0, 0x48, 0x90))
    ram = next(a + ofs - o for o, a, n in zip(off, adr, boyut) if o <= ofs < o + n)
    hedef = riivo / f'{id6}_strap' / 'strap.bin'
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(yeni)
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    metin = b''.join(l for l in metin.splitlines(True)
                     if f'{id6}_strap/'.encode() not in l and b'strap_en.ftx' not in l)
    satir = (f'    <memory offset="0x{ram:08x}" valuefile="{id6}_strap/strap.bin" '
             f'original="{dol[ofs:ofs + len(yeni)].hex()}" />').encode() + nl
    i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + satir + metin[i:])
    return 2


def _power_maths(oku, onizle) -> dict:
    """RZAPTV: 854x528 PNG/JPG (kenar paylı), üç klasörde aynı ekranlar."""
    cikti = {}
    for klasor in ('data_wii/strapreminder', 'data/strapreminder', 'data/backgrounds/strapreminder'):
        for tur in 'AB':
            for uzanti in ('png', 'jpg'):
                disc = f'/plm/{klasor}/strap{tur}_640x480_en.{uzanti}'
                try:
                    kaynak = oku(disc)
                except (OSError, subprocess.CalledProcessError):
                    continue
                ozgun = Image.open(io.BytesIO(kaynak))
                im = ozgun.convert('RGBA')
                assert im.size in ((854, 528), (640, 480)), (disc, im.size)
                genis = im.width == 854
                for kutu in _kaydir(_sablon(tur, True, k=107 if genis else 0), 24 if genis else 0):
                    ciz(im, 1.0, kutu)
                tampon = io.BytesIO()
                im.convert(ozgun.mode).save(tampon, 'PNG' if uzanti == 'png' else 'JPEG',
                                            **({} if uzanti == 'png' else {'quality': 95}))
                cikti[disc] = tampon.getvalue()
                if onizle and klasor.startswith('data_wii') and uzanti == 'png':
                    im.save(onizle / f'RZAPTV_{tur}.png')
    return cikti


OZEL['RZAPTV'] = _power_maths


def _mystery(oku, onizle) -> dict:
    """SFIP01: 640x480 24 bit BMP; Wide kopyaları yatayda 0,75 sıkıştırılmış (x' = 0,75x + 80)."""
    def dar(kutular):
        return [((round(x0 * .75 + 80), y0, round(x1 * .75 + 80), y1), *kalan) for (x0, y0, x1, y1), *kalan in kutular]
    cikti = {}
    for ad, kutular, sx in (('WristStrap', _sablon('A', True), 1.0), ('WristStrapWide', dar(_sablon('A', True)), .75),
                            ('Zap_bh', ZAPPER, 1.0), ('Zap_bhWide', dar(ZAPPER), .75)):
        for ek in ('', '_ENG_EU') if 'Wrist' in ad else ('',):
            disc = f'/System/WristStrap/Screen_{ad}{ek}.bmp'
            kaynak = oku(disc)
            im = Image.open(io.BytesIO(kaynak)).convert('RGBA')
            assert im.size == (640, 480), disc
            for kutu in kutular:
                ciz(im, sx, kutu)
            tampon = io.BytesIO()
            im.convert('RGB').save(tampon, 'BMP')
            veri = tampon.getvalue()
            cikti[disc] = veri + kaynak[len(veri):]
            if onizle:
                im.save(onizle / f'SFIP01_{ad}{ek}.png')
    cikti['/GUI/LoadGUI.san'] = _mystery_san(oku('/GUI/LoadGUI.san'), onizle)
    return cikti


def _mystery_san(san: bytes, onizle) -> bytes:
    """Oyunun gösterdiği ekran: LG_strapA_English, LZ11'li TPL (1024x1024 C8/RGB5A3), ortada 640x480."""
    i = san.index(b'TTPC')
    n = struct.unpack_from('<I', san, i + 4)[0]
    assert san.index(b'LG_strapA_English') < i
    u = bytearray(_lz11_ac(san[i + 12:i + 8 + n]))
    pal = struct.unpack_from('>256H', u, 0x20)
    renkler = [((v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31) if v & 0x8000
               else ((v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17) for v in pal]
    h, w, fmt, ofs = struct.unpack_from('>HHII', u, 0x220)
    assert (w, h, fmt) == (1024, 1024, 9)
    yer = [ofs + ((y // 4) * (w // 8) + x // 8) * 32 + (y % 4) * 8 + x % 8 for y in range(h) for x in range(w)]
    im = Image.frombytes('RGB', (w, h), b''.join(bytes(renkler[u[j]]) for j in yer)).convert('RGBA')
    secilen = {}
    for kutu in _kaydir(_sablon('A', True, k=192), 272):
        ciz(im, 1.0, kutu)
        x0, y0, x1, y1 = kutu[0]
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = im.getpixel((x, y))[:3]
                if c not in secilen:
                    secilen[c] = min(range(256), key=lambda k_: sum((a - b) ** 2 for a, b in zip(c, renkler[k_])))
                u[yer[y * w + x]] = secilen[c]
    yeni = _lz11_sikistir(bytes(u))
    assert len(yeni) <= n - 4 and _lz11_ac(yeni) == bytes(u), (len(yeni), n - 4)
    if onizle:
        im.crop((192, 272, 832, 752)).save(onizle / 'SFIP01_san.png')
    return san[:i + 12] + yeni + bytes(n - 4 - len(yeni)) + san[i + 8 + n:]


OZEL['SFIP01'] = _mystery


def ciz(im: Image.Image, sx: float, kutu) -> None:
    (x0, y0, x1, y1), yazi_tipi, satirlar = kutu[:3]
    orta = "orta" in kutu[3:]
    zemin = im.getpixel((x0, y0))[:3]  # bazı oyunların zemini beyaz değil gri
    zemin = (*zemin, 255)
    satirlar = [[(m, (*(c * z // 255 for c, z in zip(renk[:3], zemin[:3])), 255)) for m, renk in satir]
                for satir in satirlar]
    ImageDraw.Draw(im).rectangle((x0, y0, x1 - 1, y1 - 1), fill=zemin)
    satir_boyu = (y1 - y0) / len(satirlar)
    boyut = int(satir_boyu * 0.86)
    while boyut > 6:
        f = ImageFont.truetype(yazi_tipi, boyut)
        en = max(f.getlength(''.join(m for m, _ in satir)) for satir in satirlar)
        if en * sx <= x1 - x0 - 2:
            break
        boyut -= 1
    for i, satir in enumerate(satirlar):
        tuval = Image.new('RGBA', (int(en) + 4, int(satir_boyu) + 4), zemin)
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
    satirlar, ciktilar = [], {}
    with tempfile.TemporaryDirectory() as gecici:
        if id6 in OZEL:
            if onizle:
                onizle.mkdir(parents=True, exist_ok=True)
            ciktilar = OZEL[id6](lambda disc: s._ozgun(id6, disc, Path(gecici)), onizle)
        for n, (disc, ofs, w, h, fmt, sx, kutular, *sarma) in enumerate(OYUNLAR.get(id6, [])):
            kaynak = ciktilar.get(disc) or s._ozgun(id6, disc, Path(gecici))
            tam = zlib.decompressobj().decompress(kaynak[16:]) if 'zlib' in sarma else kaynak
            boy = s._doku_boyu(w, h, fmt)
            assert len(tam) >= ofs + boy, disc
            veri = tam[ofs:ofs + boy]
            im = g.ac(veri, w, h, fmt, None)
            maske = Image.new('L', im.size)
            for kutu in kutular:
                ciz(im, sx, kutu)
                maske.paste(255, tuple(kutu[0]))
            yeni = g.kodla(im, veri, fmt, None, maske)
            if onizle:
                onizle.mkdir(parents=True, exist_ok=True)
                g.ac(yeni, w, h, fmt, None).save(onizle / f'{id6}_{n}.png')
            tam = tam[:ofs] + yeni + tam[ofs + boy:]
            if 'mip' in sarma:  # küçültülmüş kopyalar da aynı yazıyı taşımalı (yoksa İngilizcesi hayalet gibi görünür)
                konum = ofs + boy
                for bol in (2, 4, 8):
                    wm, hm = w // bol, h // bol
                    bm = s._doku_boyu(wm, hm, fmt)
                    kucuk = im.resize((wm, hm), Image.LANCZOS)
                    tam = tam[:konum] + g.kodla(kucuk, tam[konum:konum + bm], fmt, None,
                                                Image.new('L', (wm, hm), 255)) + tam[konum + bm:]
                    konum += bm
            if 'zlib' in sarma:  # başlıktaki boy = 16 + zlib akışı; sondaki baytlar korunur
                d = zlib.decompressobj()
                d.decompress(kaynak[16:])
                sik = zlib.compress(tam, 6)
                yer = len(kaynak) - 16 - len(d.unused_data)  # özgün akışın yeri; boyut değişmesin
                assert len(sik) <= yer, disc
                tam = kaynak[:16] + sik.ljust(yer, b'\0') + d.unused_data
            ciktilar[disc] = tam
    for disc, tam in ciktilar.items():
        hedef = riivo / id6 / 'files' / disc.lstrip('/')
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(tam)
        if f'disc="{disc}"'.encode() not in metin:
            satirlar.append(f'    <file disc="{disc}" external="{id6}/files{disc}" />'.encode() + nl)
    if satirlar:
        i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
        xml.write_bytes(metin[:i] + b''.join(satirlar) + metin[i:])
    return len(ciktilar)


def angry_birds_uret(id6: str, onizle: Path | None = None) -> int:
    """S7DP52: main.dol içinde zlib'li XGST (32 bayt başlık + 640x480 CMPR); bellek yaması."""
    dol = _dol_oku(id6)
    yamalar = []
    for tur, ofs in (('A', 0x5BCDE6), ('B', 0x5E095B)):
        d = zlib.decompressobj()
        ham = d.decompress(dol[ofs:ofs + 200000])
        uz = 200000 - len(d.unused_data)
        assert ham[:4] == b'XGST' and len(ham) == 32 + 153600
        veri = ham[32:]
        im = g.ac(veri, 640, 480, 14, None).convert('RGBA')
        maske = Image.new('L', im.size)
        for kutu in _sablon(tur, True):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        if onizle:
            im.save(Path(onizle) / f'S7DP52_{tur}.png')
        yeni = zlib.compress(ham[:32] + g.kodla(im, veri, 14, None, maske), 9)
        assert len(yeni) <= uz, (tur, len(yeni), uz)
        yamalar.append((ofs, yeni + bytes(uz - len(yeni)), f'strap{tur}'))
    return _bellek_yaz(id6, dol, yamalar)


def nitro_uret(id6: str, onizle: Path | None = None) -> int:
    """R7XE69: main.dol içinde JDLZ'li TPL (64 bayt başlık + 640x480 CMPR); İngilizce iki A/B çifti."""
    nitro = _jdlz()
    dol = _dol_oku(id6)
    yamalar = []
    for i, (tur, ofs) in enumerate((('A', 0x581F98), ('B', 0x588BA0), ('A', 0x5AFED0), ('B', 0x5B6AD8))):
        uz = struct.unpack_from('<I', dol, ofs + 12)[0]
        ham = nitro.jdlz_ac(dol[ofs:ofs + uz])
        assert len(ham) == 64 + 153600
        veri = ham[64:]
        im = g.ac(veri, 640, 480, 14, None).convert('RGBA')
        maske = Image.new('L', im.size)
        for kutu in _sablon(tur, True):
            ciz(im, 1.0, kutu)
            maske.paste(255, tuple(kutu[0]))
        if onizle:
            im.save(Path(onizle) / f'{id6}_{i}.png')
        duz = ham[:64] + g.kodla(im, veri, 14, None, maske)
        yeni = nitro.jdlz_sik(duz)
        assert nitro.jdlz_ac(yeni) == duz and len(yeni) <= uz, (ofs, len(yeni), uz)
        yamalar.append((ofs, yeni[:12] + struct.pack('<I', uz) + yeni[16:] + bytes(uz - len(yeni)), f'strap{i}'))
    return _bellek_yaz(id6, dol, yamalar)


def cars_uret(id6: str, onizle: Path | None = None) -> int:
    """R6OP78: main.dol içinde başlıksız zlib'li CMPR; İngilizce A/B x (480, 528) x (4:3, sıkışık 16:9)."""
    dol = _dol_oku(id6)
    yamalar = []
    for tur, ofsler in (('A', (0x3EC284, 0x3F1730, 0x3F5F48, 0x3FC5E8)), ('B', (0x45731C, 0x45D71C, 0x462BA0, 0x46A5E8))):
        for i, ofs in enumerate(ofsler):
            # yerleşim x' = (x + k) * gx; 528 satırlık 4:3 sürüm merkezden 1,1 kat büyük
            boy, gx, k, harf = ((480, 1.0, 0, 1.0), (480, 0.75, 107, 0.75),
                                (528, 1.1, -29, 1.0), (528, 0.75, 107, 0.68))[i]
            d = zlib.decompressobj()
            veri = d.decompress(dol[ofs:ofs + 200000])
            uz = 200000 - len(d.unused_data)
            assert len(veri) == 320 * boy
            im = g.ac(veri, 640, boy, 14, None).convert('RGBA')
            maske = Image.new('L', im.size)
            for kutu in _sablon(tur, True, k=k, sx=gx, sy=boy / 480):
                ciz(im, harf, kutu)
                maske.paste(255, tuple(kutu[0]))
            if onizle:
                im.save(Path(onizle) / f'{id6}_{tur}{i}.png')
            yeni = zlib.compress(g.kodla(im, veri, 14, None, maske), 9)
            assert len(yeni) <= uz, (hex(ofs), len(yeni), uz)
            yamalar.append((ofs, yeni + bytes(uz - len(yeni)), f'strap{tur}{i}'))
    return _bellek_yaz(id6, dol, yamalar)


def _jdlz():
    """EA JDLZ aç/sıkıştır (NFS Nitro üreticisindeki uygulama)."""
    import importlib.util
    yol = s.oyun_klasoru('R7XE69') / 'araclar/yama_uret.py'
    spec = importlib.util.spec_from_file_location('nitro_yama', yol)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(yol.parent))
    spec.loader.exec_module(m)
    return m


def jdlz_sik_en_iyi(veri: bytes) -> bytes:
    """En uygun ayrıştırmalı JDLZ: gömülü akışın özgün yerine sığması için (literal 9 bit, eşleşme 18 bit)."""
    n = len(veri)
    son, onceki = {}, [-1] * n                  # 3 baytlık anahtar zinciri
    kisa, uzun = [(0, 0)] * n, [(0, 0)] * n     # (boy, uzaklık)
    for i in range(n - 2):
        anahtar = veri[i:i + 3]
        j = son.get(anahtar, -1)
        onceki[i], son[anahtar] = j, i
        adim = 0
        while j >= 0 and i - j <= 2064 and adim < 400:
            d = i - j
            sinir = min(n - i, 4098 if d <= 16 else 34)
            eldeki = kisa[i] if d <= 16 else uzun[i]
            if eldeki[0] < sinir and veri[j + eldeki[0]] == veri[i + eldeki[0]]:
                u = 3
                while u < sinir and veri[j + u] == veri[i + u]:
                    u += 1
                if u > eldeki[0]:
                    if d <= 16:
                        kisa[i] = (u, d)
                    else:
                        uzun[i] = (u, d)
            if d > 16 and uzun[i][0] >= 34:
                break
            j, adim = onceki[j], adim + 1
    bedel, secim = [0] * (n + 1), [None] * n
    for i in range(n - 1, -1, -1):
        en, sec = bedel[i + 1] + 9, None
        for boy, d in (kisa[i], uzun[i]):
            if boy >= 3:
                alt = bedel[i + 3:i + boy + 1]
                if boy > 64:                    # uzun yinelemelerde yalnız uçlar denenir
                    alt = bedel[i + boy - 40:i + boy + 1]
                ilk = i + boy + 1 - len(alt)
                m = min(alt)
                if m + 18 < en:
                    en, sec = m + 18, (ilk + alt.index(m) - i, d)
        bedel[i], secim[i] = en, sec
    out = bytearray(b'JDLZ\x02\x10\x00\x00' + struct.pack('<II', n, 0))
    i, k1, k2, p1, p2 = 0, 8, 8, 0, 0
    while i < n:
        if k1 == 8:
            p1, k1 = len(out), 0
            out.append(0)
        if k2 == 8:
            p2, k2 = len(out), 0
            out.append(0)
        if secim[i] is None:
            out.append(veri[i])
            i += 1
        else:
            boy, d = secim[i]
            out[p1] |= 1 << k1
            if d <= 16:
                out[p2] |= 1 << k2
                out += bytes(((d - 1) | ((boy - 3) >> 4 & 0xF0), (boy - 3) & 0xFF))
            else:
                out += bytes(((boy - 3) | ((d - 17) >> 3 & 0xE0), (d - 17) & 0xFF))
            i += boy
            k2 += 1
        k1 += 1
    struct.pack_into('<I', out, 12, len(out))
    return bytes(out)


def nfs_ci8_uret(id6: str, onizle: Path | None = None) -> int:
    """RNSE69/RNPE69: main.dol içinde JDLZ'li TPL (CI8, RGB565 palet, 640x480)."""
    ofs = {'RNSE69': 0x58E918, 'RNPE69': 0x58DCA2}[id6]
    nfs, dol = _jdlz(), _dol_oku(id6)
    uz = struct.unpack_from('<I', dol, ofs + 12)[0]
    ham = bytearray(nfs.jdlz_ac(dol[ofs:ofs + uz]))
    tablo = struct.unpack_from('>I', ham, 8)[0]
    ih, ph = struct.unpack_from('>II', ham, tablo)
    boy, en, bicim, veri = struct.unpack_from('>HHII', ham, ih)
    adet, _, _, pbicim, pveri = struct.unpack_from('>HBBII', ham, ph)
    assert (en, boy, bicim, adet, pbicim) == (640, 480, 9, 256, 1)
    pal = [((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31)
           for v in struct.unpack_from('>256H', ham, pveri)]

    def konum(x, y):                                    # CI8: 8x4 karolar
        return veri + (y // 4 * (en // 8) + x // 8) * 32 + y % 4 * 8 + x % 8

    im = Image.new('RGBA', (en, boy))
    px = im.load()
    for y in range(boy):
        for x in range(en):
            px[x, y] = (*pal[ham[konum(x, y)]], 255)
    if id6 == 'RNSE69':
        kutular = [((52, 40, 606, 100), KALIN, [[('Hatırlatma:', MAVI)],
                                                [('Bilek kayışını gösterildiği gibi sıkıca takın.', MAVI)]]),
                   ((312, 326, 620, 424), *_sablon('B')[0][1:])]
    else:
        kutular = _sablon('A')
    onbellek = {}
    for kutu in kutular:
        ciz(im, 1.0, kutu)
        x0, y0, x1, y1 = kutu[0]
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = px[x, y][:3]
                if c not in onbellek:
                    onbellek[c] = min(range(256), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], c)))
                if pal[ham[konum(x, y)]] != c:
                    ham[konum(x, y)] = onbellek[c]
    if onizle:
        im.save(Path(onizle) / f'{id6}.png')

    def yerine(o: int, veri_: bytes, ad: str):
        """o konumundaki EA akışının yerine JDLZ; oyun başlıktaki boyu bekliyor: özgün boy korunur."""
        yer = struct.unpack_from('<I', dol, o + 12)[0]
        yeni = jdlz_sik_en_iyi(veri_)
        assert nfs.jdlz_ac(yeni) == veri_ and len(yeni) <= yer, (ad, len(yeni), yer)
        return o, yeni[:12] + struct.pack('<I', yer) + yeni[16:] + bytes(yer - len(yeni)), ad

    yamalar = [yerine(ofs, bytes(ham), 'strap')]
    if id6 == 'RNSE69':
        # geniş ekran (16:9) kopyası HUFF sıkıştırılmış ayrı bir TPL: aynı görselin yatayda %75'i
        dar = Image.new('RGB', (en, boy), 'white')
        dar.paste(im.convert('RGB').resize((480, boy), Image.LANCZOS), (80, 0))
        pd = dar.load()
        genis = bytearray(ham)
        for y in range(boy):
            for x in range(en):
                c = tuple(min(255, (v + 8) // 16 * 16) for v in pd[x, y])   # sıkıştırılsın diye 16 basamak
                if c not in onbellek:
                    onbellek[c] = min(range(256), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], c)))
                genis[konum(x, y)] = onbellek[c]
        assert dol[0x59CEE4:0x59CEE8] == b'HUFF'
        yamalar.append(yerine(0x59CEE4, bytes(genis), 'strap_genis'))
    return _bellek_yaz(id6, dol, yamalar)


def hotpursuit_uret(id6: str, onizle: Path | None = None) -> int:
    """SNHE69: main.dol içinde zlib'li TWI (32 bayt başlık, 256 renk RGB565, CI8 640x480)."""
    import zlib
    dol = _dol_oku(id6)
    yamalar = []
    for tur, ofs in (('A', 0x2A75A6), ('B', 0x2DABAC)):
        d = zlib.decompressobj()
        ham = bytearray(d.decompress(dol[ofs:ofs + 400000]))
        yer = len(dol[ofs:ofs + 400000]) - len(d.unused_data)
        assert ham[:4] == b'TWI\0' and len(ham) == 32 + 512 + 640 * 480
        pal = [((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31)
               for v in struct.unpack_from('>256H', ham, 32)]

        def konum(x, y):
            return 544 + (y // 4 * 80 + x // 8) * 32 + y % 4 * 8 + x % 8

        im = Image.new('RGBA', (640, 480))
        px = im.load()
        for y in range(480):
            for x in range(640):
                px[x, y] = (*pal[ham[konum(x, y)]], 255)
        onbellek = {}
        for kutu in _sablon(tur, True):
            ciz(im, 1.0, kutu)
            x0, y0, x1, y1 = kutu[0]
            for y in range(y0, y1):
                for x in range(x0, x1):
                    c = px[x, y][:3]
                    if pal[ham[konum(x, y)]] != c:
                        if c not in onbellek:
                            onbellek[c] = min(range(256), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], c)))
                        ham[konum(x, y)] = onbellek[c]
        if onizle:
            im.save(Path(onizle) / f'{id6}_{tur}.png')
        yeni = zlib.compress(bytes(ham), 9)
        assert len(yeni) <= yer, (tur, len(yeni), yer)
        yamalar.append((ofs, yeni + bytes(yer - len(yeni)), f'strap{tur}'))
    return _bellek_yaz(id6, dol, yamalar)


def _lz11_ac(b: bytes) -> bytes:
    assert b[0] == 0x11
    n, o, p = int.from_bytes(b[1:4], 'little'), bytearray(), 4
    while len(o) < n:
        bayrak = b[p]
        p += 1
        for bit in range(7, -1, -1):
            if len(o) >= n:
                break
            if not bayrak >> bit & 1:
                o.append(b[p])
                p += 1
                continue
            t = b[p] >> 4
            if t == 0:
                u = ((b[p] & 15) << 4 | b[p + 1] >> 4) + 0x11
                p += 1
            elif t == 1:
                u = ((b[p] & 15) << 12 | b[p + 1] << 4 | b[p + 2] >> 4) + 0x111
                p += 2
            else:
                u = t + 1
            d = ((b[p] & 15) << 8 | b[p + 1]) + 1
            p += 2
            for _ in range(u):
                o.append(o[-d])
    return bytes(o)


def _lz11_sik(veri: bytes) -> bytes:
    n, son, o, i = len(veri), {}, bytearray(b'\x11' + len(veri).to_bytes(3, 'little')), 0
    while i < n:
        bp, bayrak = len(o), 0
        o.append(0)
        for bit in range(7, -1, -1):
            if i >= n:
                break
            boy, uzak = 0, 0
            for j in reversed(son.get(veri[i:i + 3], ())):
                if i - j > 4096:
                    break
                u, sinir = 0, min(n - i, 4096)
                while u < sinir and veri[j + u] == veri[i + u]:
                    u += 1
                if u > boy:
                    boy, uzak = u, i - j
                    if u == sinir:
                        break
            if boy < 3:
                boy = 1
                o.append(veri[i])
            else:
                bayrak |= 1 << bit
                d = uzak - 1
                if boy <= 16:
                    o += bytes(((boy - 1) << 4 | d >> 8, d & 255))
                elif boy <= 0x110:
                    v = boy - 0x11
                    o += bytes((v >> 4, (v & 15) << 4 | d >> 8, d & 255))
                else:
                    v = boy - 0x111
                    o += bytes((0x10 | v >> 12, v >> 4 & 255, (v & 15) << 4 | d >> 8, d & 255))
            for k in range(i, i + min(boy, 32)):
                z = son.setdefault(veri[k:k + 3], [])
                z.append(k)
                del z[:-24]
            i += boy
        o[bp] = bayrak
    return bytes(o)


def resmi_tr_uret(id6: str, onizle: Path | None = None) -> int:
    """Resmî Türkçeli oyunlar (yaması yok): yalnız açılış kayış ekranı. Wii'de Türkçe sistem dili
    olmadığından bu ekran İngilizce açılıyor. XML yoksa oluşturulur."""
    riivo = s.oyun_klasoru(id6) / 'yama/riivolution'
    ciktilar, asil = {}, {}
    with tempfile.TemporaryDirectory() as gecici:
        if id6 == 'SCYY4Q':                       # TPL: iki 640x480 RGB565 görsel
            disc = '/data_wii/WristStrap/WristStrapEnglish.tpl'
            tam = s._ozgun(id6, disc, Path(gecici))
            assert len(tam) == 1228928
            for tur, ofs in (('A', 0x80), ('B', 0x96080)):
                veri = tam[ofs:ofs + 614400]
                im = g.ac(veri, 640, 480, 4, None).convert('RGBA')
                maske = Image.new('L', im.size)
                for kutu in _sablon(tur, True):
                    ciz(im, 1.0, kutu)
                    maske.paste(255, tuple(kutu[0]))
                if onizle:
                    im.save(Path(onizle) / f'{id6}_{tur}.png')
                tam = tam[:ofs] + g.kodla(im, veri, 4, None, maske) + tam[ofs + 614400:]
            ciktilar[disc] = tam
        else:                                     # NIMG: LZ11 sıkıştırılmış düz RGBA 640x480
            for tur in 'AB':
                disc = f'/title_screen/images/strap/strap{tur}_en.img'
                kaynak = s._ozgun(id6, disc, Path(gecici))
                i = kaynak.index(b'CPXL')
                assert kaynak[:4] == b'NIMG' and struct.unpack_from('<I', kaynak, i + 4)[0] == len(kaynak) - i - 8
                ham = _lz11_ac(kaynak[i + 8:])
                im = Image.frombytes('RGBA', (640, 480), ham)
                for kutu in _sablon(tur, True):
                    ciz(im, 1.0, kutu)
                if onizle:
                    im.save(Path(onizle) / f'{id6}_{tur}.png')
                sik = _lz11_sik(im.tobytes())
                assert _lz11_ac(sik) == im.tobytes() and len(sik) <= len(kaynak) - i - 8, (len(sik), len(kaynak) - i - 8)
                ciktilar[disc] = kaynak[:i + 8] + sik.ljust(len(kaynak) - i - 8, b'\0')
                asil[disc] = kaynak
        yazilacak = []                            # (disk yolu, dış yol, ek öznitelik, veri)
        if asil:                                  # oyun görselleri tek dosyadan değil precache paketinden okuyor
            for paket in ('/precache/startup.pak', '/precache/startup.pakb'):
                tam = s._ozgun(id6, paket, Path(gecici))
                for disc, kaynak in asil.items():
                    o = tam.index(kaynak)
                    assert tam.find(kaynak, o + 1) < 0
                    ad = f'{paket}.{Path(disc).stem}'
                    o0 = o & ~3           # Dolphin hizasız başlangıcı aşağı yuvarlıyor
                    veri = tam[o0:o] + ciktilar[disc]
                    yazilacak.append((paket, ad, f' offset="0x{o0:x}" length="0x{len(veri):x}" resize="false"', veri))
        else:
            yazilacak = [(d, d, '', v) for d, v in ciktilar.items()]
    for _, ad, _, veri in yazilacak:
        hedef = riivo / id6 / 'files' / ad.lstrip('/')
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(veri)
    ad = s.oyun_klasoru(id6).name.rsplit(' [', 1)[0]
    satirlar = ''.join(f'    <file disc="{d}" external="{id6}/files{a}"{ek} />\r\n' for d, a, ek, _ in yazilacak)
    (riivo / f'{id6}.xml').write_bytes(
        ("<?xml version='1.0' encoding='utf-8'?>\r\n<wiidisc version=\"1\" root=\"/riivolution\">\r\n"
         f'  <id game="{id6[:4]}" developer="{id6[4:]}" />\r\n  <options>\r\n    <section name="{ad}">\r\n'
         '      <option name="Türkçe yama" id="tr" default="1">\r\n        <choice name="Açık">\r\n'
         '          <patch id="tr_patch" />\r\n        </choice>\r\n      </option>\r\n    </section>\r\n'
         f'  </options>\r\n  <patch id="tr_patch">\r\n{satirlar}  </patch>\r\n</wiidisc>\r\n').encode('utf-8'))
    return len(ciktilar)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--id', action='append')
    ap.add_argument('--onizle', type=Path)
    a = ap.parse_args()
    for id6 in a.id or [*OYUNLAR, *OZEL, *DOL_OYUNLAR, *VIV_OYUNLAR, *PARCALAR, 'RSFP99', 'SF8P01', 'R8PP01', 'STKE08', 'S7DP52', 'R7XE69', 'R6OP78', 'RNSE69', 'RNPE69', 'SNHE69', 'SCYY4Q', 'SD5PTV', 'SD6PTV', 'SD7PTV']:
        uretici = {'RSFP99': muramasa_uret, 'SF8P01': donkey_kong_uret, 'R8PP01': paper_mario_uret, 'STKE08': tatsunoko_uret, 'S7DP52': angry_birds_uret, 'R7XE69': nitro_uret, 'R6OP78': cars_uret,
                   'RNSE69': nfs_ci8_uret, 'RNPE69': nfs_ci8_uret,
                   'SNHE69': hotpursuit_uret,
                   **dict.fromkeys(('SCYY4Q', 'SD5PTV', 'SD6PTV', 'SD7PTV'), resmi_tr_uret)}.get(id6) or (dol_uret if id6 in DOL_OYUNLAR else viv_uret if id6 in VIV_OYUNLAR else parca_uret if id6 in PARCALAR else uret)
        adet = uretici(id6, a.onizle)
        print(id6, adet, 'ekran/doku yazıldı')


if __name__ == '__main__':
    main()
