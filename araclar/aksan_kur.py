"""BRFNT aksanlı harflerini oyunun kendi harflerinden kurar (ç Ç ö Ö ü Ü İ ğ Ğ ş Ş).

brfnt_tr'deki ilk yönteme göre:
- iki nokta temel harfin genişliği içinde kalır (gerekirse dış çizgileri üst üste biner),
- işarete yer açmak için harf aşağı itilmez, satır çizgisinde durup üstten basılır,
- çengel, fontun kendi virgülünden yapılır (dış çizgili fontlarda dış çizgisi korunur).
"""
from __future__ import annotations

import brfnt_tr as BT
from PIL import Image

KAYNAK = BT.TAM_KAYNAK


def _boyutla(planes, en, boy):
    sonuc = []
    for p in planes:
        im = Image.new("L", (len(p[0]), len(p)))
        im.putdata([v * 17 for r in p for v in r])
        im = im.resize((en, boy), Image.Resampling.BOX)
        v = [(x + 8) // 17 for x in im.getdata()]
        sonuc.append([v[i * en:(i + 1) * en] for i in range(boy)])
    return sonuc


def _kirp(planes, kutu):
    return [BT.kirp(p, kutu) for p in planes]


def _bos(f, adet):
    return [[[0] * f.cw for _ in range(f.ch)] for _ in range(adet)]


def _bas(hedef, parca, sol, ust):
    """Parçayı üste bas: saydamlığı (ilk düzlem) büyük olan piksel kazanır."""
    for y in range(len(parca[0])):
        for x in range(len(parca[0][0])):
            yy, xx = ust + y, sol + x
            if not (0 <= yy < len(hedef[0]) and 0 <= xx < len(hedef[0][0])):
                continue
            yeni = tuple(p[y][x] for p in parca)
            if yeni[0] and yeni > tuple(p[yy][xx] for p in hedef):
                for p, v in zip(hedef, yeni):
                    p[yy][xx] = v


def kur(f: BT.Font, hedef: str):
    """Hedef harfin düzlemlerini döndürür; ı gibi işaretsiz olanlar için None."""
    kaynak = KAYNAK[hedef]
    if hedef == "ı":
        return None
    taban = BT.glyph_planes(f, f.gid(kaynak))
    x0, y0, x1, y1 = BT.bbox(taban[0])
    en, boy = x1 - x0 + 1, y1 - y0 + 1
    altta = hedef in "çÇşŞ"
    if altta:
        if "," in "".join(map(chr, f.cmap)):
            virgul = BT.glyph_planes(f, f.gid(","))
            kutu = BT.bbox(virgul[0])
        else:
            virgul = [BT.cengel_maskesi(f)] * len(taban)
            kutu = BT.bbox(virgul[0])
        isaret = _kirp(virgul, kutu)
        ib, ie = len(isaret[0]), len(isaret[0][0])
        yeni_boy = max(3, min(ib, round(f.ch * 0.2)))
        isaret = _boyutla(isaret, max(3, round(ie * yeni_boy / ib)), yeni_boy)
    elif hedef in "ğĞ":
        maske = BT.breve(max(5, round(en * .5)), max(3, round(f.ch * .11)))
        isaret = [maske] * len(taban)
    else:
        nokta, _ = BT.dot_split(f)
        ne, nb = len(nokta[0][0]), len(nokta[0])
        if hedef == "İ":
            isaret = nokta
        else:
            if ne > en * .55:
                yeni = max(3, round(en * .55))
                nokta = _boyutla(nokta, yeni, max(3, round(nb * yeni / ne)))
                ne, nb = len(nokta[0][0]), len(nokta[0])
            toplam = max(ne + 2, min(en, round(ne * 2.3)))
            isaret = [[[0] * toplam for _ in range(nb)] for _ in taban]
            _bas(isaret, nokta, 0, 0)
            _bas(isaret, nokta, toplam - ne, 0)
    ib, ie = len(isaret[0]), len(isaret[0][0])
    sol = max(0, min(f.cw - ie, (x0 + x1 + 1 - ie) // 2))
    govde = _kirp(taban, (x0, y0, x1, y1))
    sonuc = _bos(f, len(taban))
    if altta:
        ust = y1  # dış çizgiler bir sıra üst üste biner
        tasma = max(0, ust + ib - f.ch)
        if tasma:
            govde = _boyutla(govde, en, boy - tasma)
            ust -= tasma
        _bas(sonuc, govde, x0, y0)
        _bas(sonuc, isaret, sol, ust)
        return sonuc
    ust = y0 - ib
    if ust < 0:
        yeni_ust = ib
        govde = _boyutla(govde, en, y1 - yeni_ust + 1)
        y0, ust = yeni_ust, 0
    _bas(sonuc, govde, x0, y0)
    _bas(sonuc, isaret, sol, ust)
    return sonuc
