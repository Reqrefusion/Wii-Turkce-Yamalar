#!/usr/bin/env python3
"""Arşiv ve bölüm dosyalarına gömülü EA "FntG" fontlarına boyut değiştirmeden Türkçe harf ekler.

Her fontta çevirilerde geçmeyen aksanlı harf yuvalarına ğ Ğ ı İ ş Ş yazılır; dosya
büyümez, yalnız değişen baytlar Riivolution parça yaması olarak üretilir. Aynı fontun
bütün kopyaları aynı parça dosyalarını kullanır.
"""
import hashlib
import struct
from pathlib import Path

import numpy as np

HEDEF = dict(zip('ĞŞğşİı', 'GSgsIi'))
ESLEME = dict(zip('ĞğİıŞş', 'ÃãÌìÒò'))  # bütün fontlarda bulunan, Türkçede geçmeyen yuvalar


def _coz(veri, w, h, tip):
    if tip == 0x18:  # I4, 8x8 karo
        t = np.frombuffer(veri, np.uint8).reshape(h // 8, w // 8, 8, 4)
        o = np.empty((h // 8, w // 8, 8, 8), np.uint8)
        o[..., 0::2] = t >> 4
        o[..., 1::2] = t & 15
        return o.transpose(0, 2, 1, 3).reshape(h, w).copy()
    assert tip == 0x19, hex(tip)  # 8 bit, 8x4 karo
    return np.frombuffer(veri, np.uint8).reshape(h // 4, w // 8, 4, 8).transpose(0, 2, 1, 3).reshape(h, w).copy()


def _kodla(p, tip):
    h, w = p.shape
    if tip == 0x18:
        t = p.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3)
        return ((t[..., 0::2] << 4) | t[..., 1::2]).tobytes()
    return p.reshape(h // 4, 4, w // 8, 8).transpose(0, 2, 1, 3).tobytes()


def _kucult(m, w, h):
    H, W = m.shape
    if W > w:
        m = m[:, ((np.arange(w) + 0.5) * W / w).astype(int)]
    if H > h:
        m = m[((np.arange(h) + 0.5) * H / h).astype(int), :]
    return m


def kodla(metin, esleme=ESLEME):
    """Türkçe harfleri oyunun sıra numarasıyla bulduğu Latin-1 yuvalarına çevirir."""
    return metin.translate(str.maketrans(esleme))


def _glif(a, r):
    w, h, x, y = struct.unpack_from('>BBHH', r, 2)
    return a[y:y + h, x:x + w]


def _sekil(a, R, t, new_glyph):
    """ı ve ş/Ş için kontur (gölgeli) fontlarda da çalışan çizim; diğerleri new_glyph."""
    if t == 'ı' and ord('x') in R:
        i, x = R[ord('i')], R[ord('x')]
        kes = i[3] - x[3]
        if kes > 0:
            yb = struct.unpack_from('b', i, 10)[0] + kes
            return _glif(a, i)[kes:].copy(), i[:10] + struct.pack('b', yb) + i[11:]
    if t in 'şŞ':
        harf, c, cc = ('s', 'c', 'ç') if t == 'ş' else ('S', 'C', 'Ç')
        if ord(c) in R and ord(cc) in R:
            govde, sade, kuyruklu = (_glif(a, R[ord(z)]) for z in (harf, c, cc))
            fark = kuyruklu.shape[0] - sade.shape[0]
            if fark > 0:
                ilk = max(0, sade.shape[0] - max(2, round(sade.shape[0] * 0.12)))
                w = kuyruklu.shape[1]
                kuyruk = kuyruklu[ilk:, round(w * 0.25):round(w * 0.75)]
                gh, gw = govde.shape
                sonuc = np.zeros((gh + fark, gw), np.uint8)
                sonuc[:gh] = govde
                ust = max(0, gh - (sade.shape[0] - ilk))
                ky, kx = min(kuyruk.shape[0], gh + fark - ust), min(kuyruk.shape[1], gw)
                sol = (gw - kx) // 2
                alan = sonuc[ust:ust + ky, sol:sol + kx]
                np.maximum(alan, kuyruk[:ky, :kx], out=alan)
                return sonuc, R[ord(harf)]
    return new_glyph(a, R, t, HEDEF[t])


def font_yamala(font, dolu, new_glyph, esleme=ESLEME):
    """(yeni font, eklenen harfler) döndürür; boyut ve glif sırası aynıdır.

    Oyun 255'e kadar olan harfleri tablodaki sıra numarasından bulur; bu yüzden kayıt
    eklenip silinmez. Ã ã Ì ì Ò ò kayıtları Türkçe glifi gösterecek biçimde değiştirilir,
    pikseller ise çevirilerde geçmeyen bir aksanlı harfin alanına yazılır.
    """
    n = struct.unpack_from('>H', font, 10)[0]
    g, k = struct.unpack_from('>II', font, 20)
    at = struct.unpack_from('>I', font, 48)[0]
    # Kayıt 12 bayt; bazı fontlarda 16 bayt (+kerning sayısı ve sırası)
    kodlar12 = [struct.unpack_from('>H', font, g + 12 * j)[0] for j in range(n)]
    # kerning tablosu yoksa: 12 baytlık okumada kodlar artan sırada değilse kayıt 16 bayttır
    boyut = (k - g) // n if k else 12 if all(a < b for a, b in zip(kodlar12, kodlar12[1:])) else 16
    assert boyut in (12, 16) and k in (0, g + boyut * n), 'beklenmeyen glif tablosu'
    sira = [struct.unpack_from('>H', font, g + boyut * j)[0] for j in range(n)]
    R = {c: bytes(font[g + boyut * j:g + boyut * j + boyut]) for j, c in enumerate(sira)}
    # yeni glif kerning çifti kullanmaz; 16 baytlık kayıtta sayı/sıra sıfırlanır
    kuyruk = lambda r: bytes(3) + r[14:] if boyut == 16 else r[11:]
    bas = struct.unpack_from('>12I', font, at)
    tip, w, h = bas[0] >> 24, bas[6], bas[7]
    boy = w * h // (2 if tip == 0x18 else 1)
    a = _coz(font[at + 48:at + 48 + boy], w, h, tip)
    yazilacak, eklenen = {}, ''
    for t, yuva in esleme.items():
        kod = ord(yuva)
        if ord(t) in R:  # büyütülmüş fontta glif zaten var: kaydı oraya çevir
            if kod in R:
                R[kod] = struct.pack('>H', kod) + R[ord(t)][2:11] + kuyruk(R[kod])
            else:
                R[kod] = struct.pack('>H', kod) + R[ord(t)][2:]
                sira[sira.index(ord(t))] = kod
                del R[ord(t)]
            eklenen += t
        elif kod in R and ord(HEDEF[t]) in R:
            yazilacak[t] = _sekil(a, R, t, new_glyph)
    yasak = {ord(c) for c in esleme.values()}
    bos = [c for c, r in R.items() if 0xA0 < c < 0x100 and c not in yasak and chr(c) not in dolu and r[2] and r[3]]
    for t in sorted(yazilacak, key=lambda t: -yazilacak[t][0].size):
        m, r = yazilacak[t]
        mh, mw = m.shape

        def uyum(c):
            ww, hh = R[c][2], R[c][3]
            return max(0, mw - ww) / mw + 4 * max(0, mh - hh) / mh, ww * hh
        assert bos, ('boş alan kalmadı', t)
        alan = min(bos, key=uyum)
        assert uyum(alan)[0] <= 0.8, ('alan çok küçük', t, mw, mh, R[alan][2], R[alan][3])
        bos.remove(alan)
        ww, hh, x, y = struct.unpack_from('>BBHH', R[alan], 2)
        m = _kucult(m, ww, hh)
        a[y:y + hh, x:x + ww] = 0
        a[y:y + m.shape[0], x:x + m.shape[1]] = m
        kod = ord(esleme[t])
        R[kod] = struct.pack('>HBBHH', kod, m.shape[1], m.shape[0], x, y) + r[8:11] + kuyruk(R[kod])
        eklenen += t
    cikti = bytearray(font)
    sirali = sorted(sira)
    tablo = b''.join(R[c] for c in sirali)
    assert len(tablo) == boyut * n
    cikti[g:g + boyut * n] = tablo
    cikti[at + 48:at + 48 + boy] = _kodla(a, tip)
    return bytes(cikti), eklenen


def _parcalar(eski, yeni, bosluk=256):
    """Değişen aralıklar. Riivolution yama ofsetinin son iki bitini yok saydığından
    her parça 4 baytın katından başlar (font başlangıçları da 4'e hizalıdır)."""
    farkli = np.nonzero(np.frombuffer(eski, np.uint8) != np.frombuffer(yeni, np.uint8))[0]
    if not len(farkli):
        return
    bas = onceki = int(farkli[0])
    for j in map(int, farkli[1:]):
        if j - onceki > bosluk:
            yield bas & ~3, yeni[bas & ~3:onceki + 1]
            bas = j
        onceki = j
    yield bas & ~3, yeni[bas & ~3:onceki + 1]


def xml_ekle(kaynak, xml_yolu, cikti, dolu, new_glyph, dis_onek, uzantilar=('.viv', '.str'), disk_on='/data', esleme=ESLEME):
    """kaynak altındaki kapsayıcıları tarar, parça dosyalarını yazar, XML'e <file> satırları ekler."""
    kaynak, cikti = Path(kaynak), Path(cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    bilinen, satirlar, yazilan = {}, [], set()
    for p in sorted(kaynak.rglob('*')):
        if p.suffix.lower() not in uzantilar or not p.is_file():
            continue
        d = p.read_bytes()
        i = d.find(b'FntG')
        while i >= 0:
            boy = int.from_bytes(d[i + 4:i + 8], 'little')
            if 176 < boy <= len(d) - i:
                font = d[i:i + boy]
                ozet = hashlib.sha256(font).hexdigest()[:8]
                if ozet not in bilinen:
                    sonuc, eklenen = font_yamala(font, dolu, new_glyph, esleme)
                    assert i % 4 == 0, ('hizasız font', p.name, i)
                    parcalar = []
                    for no, (ofset, veri) in enumerate(_parcalar(font, sonuc)):
                        ad = f'{ozet}_{no:02d}.bin'
                        (cikti / ad).write_bytes(veri)
                        yazilan.add(ad)
                        parcalar.append((ofset, len(veri), ad))
                    bilinen[ozet] = parcalar, eklenen, p.name
                disk = f'{disk_on}/{p.relative_to(kaynak).as_posix()}'
                for ofset, n, ad in bilinen[ozet][0]:
                    satirlar.append(f'    <file disc="{disk}" external="{dis_onek}/{ad}" offset="0x{i + ofset:X}" '
                                    f'length="0x{n:X}" resize="false" />\n')
            i = d.find(b'FntG', i + 4)
    for eski in cikti.glob('*.bin'):
        if eski.name not in yazilan:
            eski.unlink()
    xml_yolu = Path(xml_yolu)
    metin = xml_yolu.read_text(encoding='utf-8')
    son = metin.rindex('  </patch>')
    xml_yolu.write_text(metin[:son] + ''.join(satirlar) + metin[son:], encoding='utf-8')
    return {o: (v[2], v[1]) for o, v in bilinen.items()}, len(satirlar)
