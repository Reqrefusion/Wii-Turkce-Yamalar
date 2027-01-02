#!/usr/bin/env python3
"""main.dol içine gömülü kayıt ekranı metni ve yazı tipini Türkçeleştirir (bellek yaması).

Açılıştaki "kayıt verisi oluştur" ve otomatik kayıt ekranları diskteki dosyaları değil,
programdaki font_embedded.fnt/.xgt ile text_eu_wii_embedded.xlc'yi kullanır.
Kullanım: gomulu.py <main.dol>
yama_uret.py XML'i yeniden yazdığında bu araç (ve kayis_ciz.py) yeniden çalıştırılmalıdır.
"""
import csv
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yama_uret as y  # noqa: E402

FNT, XGT, XLC = 0x5AA923, 0x5AACE0, 0x60192A       # zlib akışları
USIZE = {FNT: 0x5AA5F8, XLC: 0x5AA7D8}             # arşiv dizinindeki açık boylar (LE)


def ac(dol, ofs):
    d = zlib.decompressobj()
    ham = d.decompress(dol[ofs:ofs + 200000])
    return ham, len(dol[ofs:ofs + 200000]) - len(d.unused_data)


def _satirlar(gi):
    """i hücresinde (noktanın ilk satırı, nokta-gövde arasındaki satır).

    Dış çizgili yazı tipinde aradaki boşluk sıfır değil: en parlak değer satırlarından bulunur.
    """
    parlak = (gi >> 8).max(axis=1).astype(int)
    ara = max(s for s in range(len(parlak)) if parlak[s] >= 0xE0)    # gövdenin alt ucu
    while parlak[ara] >= 0xE0:                                       # yukarı çıkıp ilk boşlukta dur
        ara -= 1
    return next(s for s in range(len(parlak)) if gi[s].any()), ara


def noktasiz(gi):
    _, ara = _satirlar(gi)
    son = max(s for s in range(len(gi)) if gi[s].any())
    govde = gi.copy()
    govde[:ara + 1] = 0
    govde[ara], govde[ara - 1] = gi[son - 1], gi[son]     # gövdenin üstüne alttaki dış çizgi
    return govde


def noktali(gI, gi):
    r0, ara = _satirlar(gi)
    nokta = gi[r0:ara]
    ust = next(s for s in range(len(gI)) if (gI[s] >> 8).max() >= 0xC0)
    bas = max(0, ust - len(nokta))
    nokta = nokta[len(nokta) - (ust - bas):]
    orta = lambda a: int(round(float(np.where((a >> 8) >= 0xC0)[1].mean())))
    kay = orta(gI[ust:]) - orta(gi[r0:ara])
    out = gI.copy()
    for s in range(len(nokta)):
        for x in range(nokta.shape[1]):
            if 0 <= x + kay < out.shape[1] and (nokta[s, x] >> 8) > (out[bas + s, x + kay] >> 8):
                out[bas + s, x + kay] = nokta[s, x]
    return out


def main():
    dol = Path(sys.argv[1]).read_bytes()
    (fnt, fnt_yer), (xgt, xgt_yer), (xlc, xlc_yer) = (ac(dol, o) for o in (FNT, XGT, XLC))

    # metin: sekiz dil sütununun hepsi Türkçe (yama_uret ile aynı kural)
    n, keys, diller = y.xgsl_oku(xlc)
    rows = list(csv.DictReader((y.OYUN / 'ceviri/text_embedded.csv').open(encoding='utf-8-sig', newline='')))
    tr = {r['KEY']: r['TR'] for r in rows if r['TR'].strip()}
    cikti = [[tr[k] if k in tr and k != 'REQUIRED_GLYPHS' else d[i] for i, k in enumerate(keys)] for d in diller]
    yeni_xlc, _ = y.xgsl_yaz(xlc, keys, cikti)

    # yazı tipi: kullanılmayan glifler atılır (yer açmak için), altı Türkçe glif eklenir
    _, _, _, recs = y.fnt_oku(fnt)
    atlas, hdr = y.xgt_oku(xgt)
    assert {r[0] for r in recs} == {0}
    by = {r[1]: r for r in recs}
    kullanilan = set(range(32, 127))
    for sutun in cikti:
        for s in sutun:
            kullanilan |= {ord(c) for c in s} | {ord(c) for c in s.upper()}

    def hucre(c):
        _, _, x, yy, w, h = by[ord(c)]
        return atlas[yy:yy + h, x:x + w].copy()

    gi, gI, gg, gG, gs, gS = (hucre(c) for c in 'iIgGsS')
    govde, i_noktali = noktasiz(gi), noktali(gI, gi)
    ham = {'ğ': y.breve_ekle(gg, True), 'Ğ': y.breve_ekle(gG, False), 'ı': govde,
           'İ': i_noktali, 'ş': y.cedilla_ekle(gs), 'Ş': y.cedilla_ekle(gS)}
    kalan = [r for r in recs if r[1] in kullanilan]
    for r in recs:
        if r[1] not in kullanilan:
            _, _, x, yy, w, h = r
            atlas[yy:yy + h, x:x + w] = 0
    dolu = np.zeros(atlas.shape, dtype=bool)
    for _, _, x, yy, w, h in kalan:
        dolu[max(0, yy - 1):yy + h + 1, max(0, x - 1):x + w + 1] = True
    for c, m in ham.items():
        h, w = m.shape
        x, yy = next((x, yy) for yy in range(1, atlas.shape[0] - h - 1) for x in range(1, atlas.shape[1] - w - 1)
                     if not dolu[yy - 1:yy + h + 1, x - 1:x + w + 1].any())
        atlas[yy:yy + h, x:x + w] = m
        dolu[yy - 1:yy + h + 1, x - 1:x + w + 1] = True
        kalan.append((0, y.TR_KOD[c], x, yy, w, h))
    yeni_fnt = y.fnt_yaz(fnt, kalan)
    yeni_xgt = y.xgt_yaz(atlas, hdr)
    assert len(yeni_xgt) == len(xgt)

    yamalar = []
    for ad, ofs, yer, veri in (('font_fnt', FNT, fnt_yer, yeni_fnt), ('font_xgt', XGT, xgt_yer, yeni_xgt),
                               ('metin', XLC, xlc_yer, yeni_xlc)):
        sik = zlib.compress(veri, 9)
        assert len(sik) <= yer, (ad, len(sik), yer)
        yamalar.append((ofs, sik + bytes(yer - len(sik)), ad))
        if ofs in USIZE:
            eski = len(fnt if ofs == FNT else xlc)
            assert struct.unpack_from('<I', dol, USIZE[ofs])[0] == eski
            yamalar.append((USIZE[ofs], struct.pack('<I', len(veri)), ad + '_boy'))

    riivo = y.YAMA / 'riivolution'
    xml = riivo / f'{y.ID6}.xml'
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    off, adr, boy = (struct.unpack_from('>18I', dol, i) for i in (0, 0x48, 0x90))
    (riivo / f'{y.ID6}_gomulu').mkdir(exist_ok=True)
    satirlar = []
    for ofs, veri, ad in yamalar:
        ram = next(a + ofs - o for o, a, k in zip(off, adr, boy) if o <= ofs < o + k)
        (riivo / f'{y.ID6}_gomulu' / f'{ad}.bin').write_bytes(veri)
        satirlar.append((f'    <memory offset="0x{ram:08x}" valuefile="{y.ID6}_gomulu/{ad}.bin" '
                         f'original="{dol[ofs:ofs + len(veri)].hex()}" />').encode() + nl)
    metin = b''.join(s for s in metin.splitlines(True) if f'{y.ID6}_gomulu/'.encode() not in s)
    i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + b''.join(satirlar) + metin[i:])
    print('glif', len(recs), '->', len(kalan), 'yama', len(yamalar))


if __name__ == '__main__':
    main()
