#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WarioWare: Smooth Moves [RODP01] program içi (main.dol) metinleri -> Riivolution RAM yaması.

Hikâye anlatısı, karakter konuşmaları, menüler, oyun adları ve komutları .msg dosyalarında değil
main.dol içindedir. Her metin yedi işaretçili bir tablodadır:
[Japonca, İngilizce, Fransızca, Almanca, İtalyanca, İspanyolca, İngilizce (ABD)].
Çeviri ceviri/program_metni.csv (EN, TR) dosyasından alınır; Türkçe metinler İngilizce ve diğer
Batı dillerinin kapladığı yere yerleştirilir, tabloların 1-6. işaretçileri oraya çevrilir (konsol
dili ne olursa olsun Türkçe görünür). Koddan doğrudan kullanılan metinlerin yerine yazılmaz.

Kullanım: python program_metni.py [main.dol]
"""
import collections
import csv
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
ID6 = 'RODP01'
CSV = OYUN / 'ceviri' / 'program_metni.csv'
RIIVO = OYUN / 'yama' / 'riivolution'
KLASOR = f'{ID6}_metin'

CIFT = {'“': b'\x81h', '\u3000': b'\x81@', '【': b'\x81y', '】': b'\x81z', '・': b'\x81E',
        '～': b'\x81`', '★': b'\x81\x9a', '’': b'\x81\x8c'}
TERS = {v[1]: k for k, v in CIFT.items()}
TR = {'Ç': 0xc0, 'Ö': 0xc1, 'Ü': 0xc2, 'ğ': 0xc3, 'ç': 0xc4, 'Ğ': 0xc5, 'ı': 0xc6, 'İ': 0xc7,
      'ş': 0xc8, 'Ş': 0xc9, 'ö': 0xd1, 'ü': 0xd5}
YEDEK = {'â': 'a', 'î': 'i', 'û': 'u', 'Â': 'A'}


def gorunur(s: bytes) -> str:
    """Diskteki baytlar -> CSV'deki yazım."""
    o = re.sub(rb'\x81(.)', lambda m: ('\x00%02x\x00' % m[1][0]).encode(), s, flags=re.S).decode('latin-1')
    o = re.sub('\x00([0-9a-f]{2})\x00', lambda m: TERS.get(int(m[1], 16), '{81}{%s}' % m[1]), o)
    o = o.replace('\n', '\\n')
    return re.sub('[\x00-\x1f]', lambda m: '{%02x}' % ord(m[0]), o)


def bayt(s: str) -> bytes:
    """CSV'deki Türkçe yazım -> oyunun baytları."""
    o = bytearray()
    for parca in re.split(r'(\\n|\{[0-9a-f]{2}\})', s):
        if parca == '\\n':
            o.append(10)
        elif re.fullmatch(r'\{[0-9a-f]{2}\}', parca):
            o.append(int(parca[1:3], 16))
        else:
            for c in parca:
                if c in CIFT:
                    o += CIFT[c]
                elif c in TR:
                    o.append(TR[c])
                else:
                    c = YEDEK.get(c, c)
                    assert ord(c) < 128, (c, s)
                    o.append(ord(c))
    return bytes(o)


def denetle(en: str, tr: str) -> None:
    """printf belirteçleri aynı sırada, etiketler (<br> dışında) aynı sayıda olmalı."""
    bicim = lambda s: re.findall(r'%0?\d*[sdx]', s)
    etiket = lambda s: collections.Counter(t for t in re.findall(r'<[^<>]*>', s) if t != '<br>')
    assert bicim(en) == bicim(tr), ('biçim', en, tr)
    fark = (etiket(en) - etiket(tr)) + (etiket(tr) - etiket(en))
    # cümle yapısı değişince koşullu eklerin yeri değişebilir
    assert all(t.startswith(('<if', '</if', '<else')) for t in fark), ('etiket', en, tr, fark)


class Dol:
    def __init__(self, veri: bytes):
        self.d = veri
        self.bolum = list(zip(*(struct.unpack_from('>18I', veri, i) for i in (0, 0x48, 0x90))))

    def dosya(self, r):
        return next((o + r - a for o, a, n in self.bolum if a <= r < a + n), None)

    def ram(self, k):
        return next(a + k - o for o, a, n in self.bolum if o <= k < o + n)

    def metin(self, r):
        o = self.dosya(r)
        return self.d[o:self.d.index(b'\0', o)]

    def tablolar(self):
        """Hizayı, komşu yedililerde Japonca ilk sütun ve İngilizce == ABD İngilizcesi sayısı belirler."""
        aday = {}
        for o, a, n in self.bolum[7:]:
            for p in range(o, o + n - 27, 4):
                v = struct.unpack_from('>7I', self.d, p)
                if all(i >= 0x80000000 and self.dosya(i) is not None for i in v):
                    aday[p] = v

        def kana(s):
            return re.search(rb'[\x82\x83][\x40-\xfc]', s) is not None

        def puan1(p):
            v = aday[p]
            jp, en, us = (self.metin(v[i]) for i in (0, 1, 6))
            return 2 * (kana(jp) and not kana(en) and not kana(us)) + (v[1] == v[6] and not kana(en))

        puan = {p: puan1(p) for p in aday}
        komsu = {p: sum(puan.get(p + 28 * k, 0) for k in range(-3, 4)) for p in aday}
        dolu, sonuc = set(), []
        for p in sorted(aday, key=lambda q: (-komsu[q], -puan[q], q)):
            alan = set(range(p, p + 28, 4))
            if (puan[p] == 0 and komsu[p] < 4) or alan & dolu:
                continue
            v = aday[p]
            if not self.metin(v[1]) or any(kana(self.metin(v[i])) for i in (1, 2, 6)):
                continue
            dolu |= alan
            sonuc.append((p, v))
        return sorted(sonuc)

    def kod_adresleri(self):
        """Kodun lis+addi/ori ya da r2/r13 göreli ürettiği adresler."""
        adres, taban = set(), {}
        komutlar = []
        for o, a, n in self.bolum[:7]:
            if n:
                komutlar.append(struct.unpack_from(f'>{n // 4}I', self.d, o))
        for k in komutlar:
            for i, x in enumerate(k):
                if x >> 26 == 15 and (x >> 16) & 31 == 0 and (x >> 21) & 31 in (2, 13):
                    r = (x >> 21) & 31
                    for y in k[i + 1:i + 3]:
                        if y >> 26 == 24 and (y >> 16) & 31 == r:
                            taban.setdefault(r, ((x & 0xffff) << 16) | (y & 0xffff))
        assert set(taban) == {2, 13}, taban
        for k in komutlar:
            for i, x in enumerate(k):
                op, rd, ra, s = x >> 26, (x >> 21) & 31, (x >> 16) & 31, x & 0xffff
                isaretli = s - 0x10000 if s & 0x8000 else s
                if op == 14 and ra in taban:
                    adres.add(taban[ra] + isaretli)
                if op == 15 and ra == 0:
                    for y in k[i + 1:i + 12]:
                        oy, dy, ay, sy = y >> 26, (y >> 21) & 31, (y >> 16) & 31, y & 0xffff
                        if oy == 14 and ay == rd:
                            adres.add((s << 16) + (sy - 0x10000 if sy & 0x8000 else sy))
                        elif oy == 24 and dy == rd:
                            adres.add((s << 16) | sy)
        return adres


def yamala(ham: bytes):
    d = Dol(ham)
    with CSV.open(encoding='utf-8-sig', newline='') as f:
        ceviri = {r['EN']: r['TR'] for r in csv.DictReader(f)}
    for en, tr in ceviri.items():
        denetle(en, tr)
    secilen = []
    for p, v in d.tablolar():
        en = gorunur(d.metin(v[1]))
        if en in ceviri:
            secilen.append((p, v, bayt(ceviri[en]) + b'\0'))
    assert secilen, 'hiç tablo eşleşmedi'

    yuvalar = {p + 4 * i for p, _, _ in secilen for i in range(1, 7)}
    adaylar = sorted({v[i] for _, v, _ in secilen for i in range(1, 7)})
    basvuru = d.kod_adresleri()
    for o, a, n in d.bolum[7:]:
        for p in range(o, o + n - 3, 4):
            if p not in yuvalar:
                basvuru.add(struct.unpack_from('>I', ham, p)[0])
    alanlar = []
    for r in adaylar:
        k = d.dosya(r)
        son = ham.index(b'\0', k) + 1
        if not any(d.ram(x) in basvuru for x in range(k, son)):
            if alanlar and k <= alanlar[-1][1]:
                alanlar[-1][1] = max(alanlar[-1][1], son)
            else:
                alanlar.append([k, son])
    havuz = sum(b - a for a, b in alanlar)

    yeni = bytearray(ham)
    yer = {}
    sigmayan = []
    for m in sorted({m for _, _, m in secilen}, key=lambda m: (-len(m), m)):
        uygun = [a for a in alanlar if a[1] - a[0] >= len(m)]
        if not uygun:
            sigmayan.append(m)
            continue
        a = min(uygun, key=lambda a: a[1] - a[0])
        yer[m] = d.ram(a[0])
        yeni[a[0]:a[0] + len(m)] = m
        a[0] += len(m)
    # bir tablo bile sığmazsa eski işaretçiler üzerine yazılmış metni gösterir
    assert not sigmayan, f'{len(sigmayan)} metin sığmadı (havuz {havuz})'
    for p, _, m in secilen:
        struct.pack_into('>6I', yeni, p + 4, *[yer[m]] * 6)
    bulunan = {gorunur(d.metin(v[1])) for _, v, _ in secilen}
    assert bulunan == set(ceviri), ('tabloda olmayan', list(set(ceviri) - bulunan)[:5])
    print(f'{len(ceviri)} metin, {len(secilen)} tablo, havuz {havuz} bayt, '
          f'kullanılan {sum(map(len, yer))}')
    return d, bytes(yeni)


def yaz(d: Dol, yeni: bytes) -> None:
    araliklar = []
    for o, a, n in d.bolum[7:]:
        i = o
        while i < o + n:
            if d.d[i] != yeni[i]:
                if araliklar and i - araliklar[-1][1] <= 32 and araliklar[-1][0] >= o:
                    araliklar[-1][1] = i + 1
                else:
                    araliklar.append([i, i + 1])
            i += 1
    klasor = RIIVO / KLASOR
    klasor.mkdir(parents=True, exist_ok=True)
    for eski in klasor.glob('*.bin'):
        eski.unlink()
    xml = RIIVO / f'{ID6}.xml'
    metin = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    satirlar = []
    for a, b in araliklar:
        ad = f'{d.ram(a):08x}.bin'
        (klasor / ad).write_bytes(yeni[a:b])
        satirlar.append((f'    <memory offset="0x{d.ram(a):08x}" valuefile="{KLASOR}/{ad}" '
                         f'original="{d.d[a:b].hex()}" />').encode() + nl)
    metin = b''.join(l for l in metin.splitlines(True) if f'{KLASOR}/'.encode() not in l)
    i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + b''.join(satirlar) + metin[i:])
    print(len(araliklar), 'RAM yaması ->', xml.name)


def dol_bul() -> bytes:
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).read_bytes()
    hedef = Path(os.environ['TEMP']) / 'opencode' / 'wii' / ID6 / 'dol'
    if not (hedef / 'sys' / 'main.dol').is_file():
        imaj = next(Path('E:/wbfs').glob(f'*/{ID6}.wbfs'))
        subprocess.run([str(REPO / 'araclar/wit/wit.exe'), 'extract', str(imaj), '--psel', 'data', '--pmode', 'none',
                        '-q', '-o', '--files', '+/sys/main.dol', '--dest', str(hedef)], check=True)
    return (hedef / 'sys' / 'main.dol').read_bytes()


def main(ham: bytes | None = None):
    yaz(*yamala(ham or dol_bul()))


if __name__ == '__main__':
    main()
