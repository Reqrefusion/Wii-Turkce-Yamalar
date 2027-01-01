# -*- coding: utf-8 -*-
"""S5EP41 bağımsız doğrulama."""
import collections, csv, re, struct, sys
from pathlib import Path
import xml.etree.ElementTree as ET

OYUN = Path(__file__).resolve().parent.parent
import os
SRC = Path(os.environ.get("TEMP", Path.home() / "AppData/Local/Temp")) / "opencode/wii/S5EP41/kaynak/DATA/files/bundlelogic_wii.ipk"

RI = OYUN / 'yama' / 'riivolution' / 'S5EP41'
DST = RI / 'files' / 'bundlelogic_wii.ipk'
CSV = OYUN / 'ceviri' / 'localisation.csv'
XML = OYUN / 'yama' / 'riivolution' / 'S5EP41.xml'
hata = []
def chk(c, m):
    if not c: hata.append(m)

def ipk_oku(b):
    magic, ver, plat, base, n = struct.unpack_from('>5I', b, 0)
    chk(magic == 0x50EC12BA, 'IPK magic')
    p = 0x30; ents = []
    for _ in range(n):
        flag, size, zsize, ts, off = struct.unpack_from('>IIIQQ', b, p); p += 28
        if flag == 2: p += 8
        nlen = struct.unpack_from('>I', b, p)[0]; p += 4; s1 = b[p:p+nlen]; p += nlen
        plen = struct.unpack_from('>I', b, p)[0]; p += 4; s2 = b[p:p+plen]; p += plen
        crc, u2 = struct.unpack_from('>II', b, p); p += 8
        ents.append((s1.decode('utf-8','replace'), s2.decode('utf-8','replace'), size, zsize, off))
    chk(p == base, 'IPK tablo sonu')
    return base, ents

sb = SRC.read_bytes(); db = DST.read_bytes()
b0, e0 = ipk_oku(sb); b1, e1 = ipk_oku(db)
chk(len(e0) == len(e1), 'IPK girdi sayısı')
n_changed = 0
for a, c in zip(e0, e1):
    chk(a[0] == c[0] and a[1] == c[1], f'IPK girdi adı {a[0]}')
    if a[0] != 'localisation.itf_language_english.loc8': chk(a[2] == c[2], f'IPK girdi boyu {a[0]}')
    da = sb[b0 + a[4]: b0 + a[4] + a[2]]
    dc = db[b1 + c[4]: b1 + c[4] + c[2]]
    if a[0] == 'localisation.itf_language_english.loc8':
        n_changed += 1; loc_src, loc_dst = da, dc
    else:
        chk(da == dc, f'IPK değişmeyen girdi farkı {a[0]}')
chk(n_changed == 1, 'loc8 girdisi')

rows = list(csv.DictReader(CSV.open(encoding='utf-8-sig', newline='')))
def loc_oku(b):
    nlang, unk, nent = struct.unpack_from('>3I', b, 0)
    p = 12; ents = []
    for i in range(nent):
        eid, ln = struct.unpack_from('>II', b, p); p += 8
        s = b[p:p+ln]; p += ln; ents.append((eid, s))
    return nlang, nent, ents, b[p:]
nl0, n0, se, tail0 = loc_oku(loc_src)
nl1, n1, de, tail1 = loc_oku(loc_dst)
chk((nl0, n0, len(se)) == (nl1, n1, len(de)) == (1, 6766, 6766), 'loc8 başlık')
chk(tail0 == tail1, 'loc8 kuyruk')
chk(len(rows) == 6766, 'CSV satır')
TOK = re.compile('\\[[^\\]]*\\]|\\{[^}]*\\}|%[-+0-9.#]*[A-Za-z%]|%[1-3](?![0-9])|\\||[‰½¤π§√Þ]|//')
for (eid0, s0), (eid1, s1), r in zip(se, de, rows):
    chk(eid0 == eid1 == int(r['ID']), f'loc8 ID {eid0}')
    chk(s0.decode('utf-8') == r['EN'], f'loc8 EN {eid0}')
    chk(s1.decode('utf-8') == r['TR'], f'loc8 TR {eid0}')
    chk(collections.Counter(TOK.findall(r['EN'])) == collections.Counter(TOK.findall(r['TR'])), f'token {eid0}')

# TFN font kapsaması
import zlib
def regular_font():
    for archive in (SRC, SRC.with_name("bundle_wii.ipk")):
        if not archive.is_file():
            continue
        raw = archive.read_bytes()
        base, members = ipk_oku(raw)
        for name, path, size, packed, off in members:
            if name.lower() == 'ui_font_regular.tfn.ckd':
                data = raw[base+off:base+off+(packed or size)]
                data = zlib.decompress(data) if packed else data
                chk(len(data) == size, 'TFN boyutu')
                return data
    raise FileNotFoundError('ui_font_regular.tfn.ckd')
tfn = regular_font()
codes = set()
for k in range(322):
    o = 236 + 44 * k
    codes.add(struct.unpack_from('>I', tfn, o + 8)[0] // 256)
kullanilan = set(ch for r in rows for ch in r['TR']) - {'\n', '\r', '\t', ' '}
eksik = sorted(ch for ch in kullanilan if ord(ch) not in codes)
chk(not eksik, f'TFN font kapsaması dışı: {"".join(eksik[:30])}')
chk(all(ord(c) in codes for c in 'ğĞıİşŞçÇöÖüÜ'), 'Türkçe harfler TFN içinde değil')

root = ET.parse(XML).getroot()
chk(root.find('.//id').get('game') == 'S5EP', 'XML game id')
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob('*') if p.is_file())
xml_dosyalar = sorted(e.get('external') for e in root.findall('.//file'))
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
import jd_strap
chk(jd_strap.dogrula('S5EP41') > 0, 'strap TPL')
dosyalar = [p for p in dosyalar if not jd_strap.strap_mi(p)]
xml_dosyalar = [p for p in xml_dosyalar if not jd_strap.strap_mi(p)]
chk(dosyalar == xml_dosyalar == ['S5EP41/files/bundlelogic_wii.ipk'], f'XML dosyalar {xml_dosyalar}')
chk(sorted(e.get('disc') for e in root.findall('.//file') if not jd_strap.strap_mi(e.get('disc'))) == ['/bundlelogic_wii.ipk'], 'XML disc')

print('IPK girdi:', len(e1), 'değişen:', n_changed, f'boyut {len(sb)} -> {len(db)}')
print('loc8:', len(loc_src), '->', len(loc_dst), 'dize', n1, 'kuyruk', len(tail1))
print('TFN kod sayısı:', len(codes), 'TR metin karakter sayısı:', len(kullanilan), 'eksik:', ''.join(eksik))
print('XML dosyalar:', xml_dosyalar)
print('HATA', len(hata))
for h in hata[:20]: print(' -', h)
sys.exit(1 if hata else 0)
