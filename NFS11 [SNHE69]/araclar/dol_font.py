"""main.dol içine sıkıştırılmış gömülü ProLamina fontuna Türkçe harfler ekler.

Açılış kutuları diskteki FE/Fonts yerine bu gömülü kopyayı kullanır (zlib). Sıkıştırılmış
yerler büyümediği için kayıt sayısı korunur: Türkçede kullanılmayan altı CJK kaydının yerine
Ğ ğ İ ı Ş ş yazılır, CJK piksellerinin silinmesi sıkıştırmada yer açar.
Yama <memory> satırlarıyla uygulanır.
"""
import hashlib, struct, zlib
import numpy as np
import yama_uret as y

FNT_OFS, SAYFA_OFS = 0x286485, 0x29d2f7
TURKCE = (0x011E, 0x011F, 0x0130, 0x0131, 0x015E, 0x015F)


def _ac(dol, ofs):
    akis = zlib.decompressobj()
    veri = akis.decompress(dol[ofs:ofs + 600000])
    assert akis.eof
    return veri, len(dol[ofs:ofs + 600000]) - len(akis.unused_data)


def _ram(dol, ofs):
    off, adr, boy = (struct.unpack_from('>18I', dol, k) for k in (0, 0x48, 0x90))
    return next(a + ofs - o for o, a, s in zip(off, adr, boy) if o <= ofs < o + s)


def _sikistir(veri, sinir):
    s = zlib.compress(veri, 9)
    assert len(s) <= sinir, ('sığmıyor', len(s), sinir)
    assert zlib.decompress(s) == veri
    return s


def dol_font_yamalari(dol_yolu, disk_fnt, disk_twi, cikti):
    """(ram adresi, özgün bayt, yeni bayt) listesi döndürür; parçaları cikti/ altına yazar.

    disk_fnt / disk_twi: üreticinin yazdığı yamalı ProLamina.FNT ve ProLamina_02.twi yolları
    (harf resimleri oradan alınır).
    """
    dol = dol_yolu.read_bytes()
    fnt, fnt_yer = _ac(dol, FNT_OFS)
    sayfa, sayfa_yer = _ac(dol, SAYFA_OFS)
    assert fnt[:4] == b'XGSF' and sayfa[:4] == b'TWI\0'
    n = struct.unpack_from('<I', fnt, 8)[0]
    assert len(fnt) == 16 + 12 * n
    kayit = [list(struct.unpack_from('<6H', fnt, 16 + 12 * i)) for i in range(n)]
    assert not {r[1] for r in kayit} & set(TURKCE)

    # harf resimleri: üreticinin diskteki fontta çizdikleri
    b = disk_fnt.read_bytes()
    disk = {r[1]: r for r in (struct.unpack_from('<6H', b, 16 + 12 * i)
                              for i in range(struct.unpack_from('<I', b, 8)[0]))}
    disk_pix = y.twi_idx(disk_twi)[0]

    gecici = cikti / 'sayfa.tmp'
    cikti.mkdir(parents=True, exist_ok=True)
    gecici.write_bytes(sayfa)
    pix, ham, w, h, veri_ofs = y.twi_idx(gecici)
    gecici.unlink()
    for pg, kod, x, yy, gw, gh in kayit:
        if pg == 2 and kod >= 0x3000:
            pix[yy:yy + gh, x:x + gw] = 0
    dolu = np.zeros((h, w), bool)
    for pg, kod, x, yy, gw, gh in kayit:
        if pg == 2 and kod < 0x3000:
            dolu[max(0, yy - 2):yy + gh + 2, max(0, x - 2):x + gw + 2] = True

    yeni = []
    for kod in TURKCE:
        _, _, sx, sy, gw, gh = disk[kod]
        resim = disk_pix[sy:sy + gh, sx:sx + gw]
        yer = next(((x, yy) for yy in range(2, h - gh - 1) for x in range(2, w - gw - 1)
                    if not dolu[yy:yy + gh, x:x + gw].any()), None)
        assert yer, ('atlasta yer yok', hex(kod))
        x, yy = yer
        pix[yy:yy + gh, x:x + gw] = resim
        dolu[max(0, yy - 2):yy + gh + 2, max(0, x - 2):x + gw + 2] = True
        yeni.append([2, kod, x, yy, gw, gh])

    # ilk sıralı bölümde altı CJK kaydını çıkar, Türkçe kayıtları sırasına koy
    son = next(i for i in range(1, n) if kayit[i][1] <= kayit[i - 1][1])
    kurban = [i for i in range(son) if 0x4E00 <= kayit[i][1] <= 0x9FFF][-len(yeni):]
    assert len(kurban) == len(yeni)
    ilk = sorted([r for i, r in enumerate(kayit[:son]) if i not in kurban] + yeni, key=lambda r: r[1])
    # pikselleri silinen CJK kayıtları boşaltılır: kayıt listesi daha iyi sıkışır
    for r in ilk + kayit[son:]:
        if r[0] == 2 and r[1] >= 0x3000:
            r[2:] = [0, 0, 0, 0]
    yeni_fnt = fnt[:16] + b''.join(struct.pack('<6H', *r) for r in ilk + kayit[son:])
    assert len(yeni_fnt) == len(fnt)
    yeni_sayfa = y.twi_yaz(pix, ham, w, h, veri_ofs)
    assert len(yeni_sayfa) == len(sayfa)

    sonuc = []
    for ad, ofs, veri, yer in (('fnt', FNT_OFS, yeni_fnt, fnt_yer), ('sayfa', SAYFA_OFS, yeni_sayfa, sayfa_yer)):
        s = _sikistir(veri, yer)
        (cikti / f'dolfont_{ad}.bin').write_bytes(s)
        sonuc.append((_ram(dol, ofs), dol[ofs:ofs + len(s)], s, f'dolfont_{ad}.bin'))
    return sonuc


def xml_ekle(xml, sonuc, dis_onek):
    metin = xml.read_text(encoding='utf-8')
    satir = ''.join(f'    <memory offset="0x{adr:08x}" valuefile="{dis_onek}/{ad}" original="{eski.hex()}" />\n'
                    for adr, eski, _, ad in sonuc)
    i = metin.rindex('  </patch>')
    xml.write_text(metin[:i] + satir + metin[i:], encoding='utf-8', newline='\n')
