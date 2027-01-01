# -*- coding: utf-8 -*-
"""SE3P41 bağımsız doğrulama."""
import collections, csv, re, struct, sys, zlib
from pathlib import Path
import xml.etree.ElementTree as ET

OYUN = Path(__file__).resolve().parent.parent
import os
SRC = Path(os.environ.get("TEMP", Path.home() / "AppData/Local/Temp")) / "opencode/wii/SE3P41/kaynak/DATA/files/Bundle_WII.ipk"
LOGIC = SRC.with_name('BundleLogic_WII.ipk')
RI = OYUN / 'yama' / 'riivolution' / 'SE3P41'
DST = RI / 'files' / 'Bundle_WII.ipk'
CSV = OYUN / 'ceviri' / 'localisation.csv'
XML = OYUN / 'yama' / 'riivolution' / 'SE3P41.xml'
hata = []
def chk(c, m):
    if not c: hata.append(m)

def ipk_oku(b):
    magic, ver, plat, base, n = struct.unpack_from('>5I', b, 0)
    chk(magic == 0x50EC12BA, 'IPK magic')
    p = 0x30; ents = []
    for _ in range(n):
        flag, size, zsize, ts, off = struct.unpack_from('>IIIQQ', b, p); p += 28
        extra = b[p:p+8] if flag == 2 else b""
        if flag == 2: p += 8
        nlen = struct.unpack_from('>I', b, p)[0]; p += 4; s1 = b[p:p+nlen]; p += nlen
        plen = struct.unpack_from('>I', b, p)[0]; p += 4; s2 = b[p:p+plen]; p += plen
        crc, u2 = struct.unpack_from('>II', b, p); p += 8
        ents.append((s1.decode('utf-8','replace'), s2.decode('utf-8','replace'), size, zsize, off, flag, ts, extra, crc, u2))
    chk(p == base, 'IPK tablo sonu')
    chk(all(base + e[4] + (e[3] or e[2]) <= len(b) for e in ents), 'IPK payload bounds')
    return base, ents

sb = SRC.read_bytes(); db = DST.read_bytes()
b0, e0 = ipk_oku(sb); b1, e1 = ipk_oku(db)
chk(sb[:0x30] == db[:0x30], "IPK header")
chk(len(e0) == len(e1), 'IPK girdi sayısı')
n_changed = 0
for a, c in zip(e0, e1):
    chk(a[:2] == c[:2] and a[5:] == c[5:], f'IPK girdi kimliği/metadata {a[0]}')
    if a[0] != 'localisation.itf_language_english.loc8':
        chk(a[2] == c[2] and a[3] == c[3], f'IPK girdi boyu {a[0]}')
    la = a[3] or a[2]; lc = c[3] or c[2]
    da = sb[b0 + a[4]: b0 + a[4] + la]
    dc = db[b1 + c[4]: b1 + c[4] + lc]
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
chk((nl0, n0, len(se)) == (nl1, n1, len(de)) == (1, 5493, 5493), 'loc8 başlık')
chk(tail0 == tail1, 'loc8 kuyruk')
chk(len(rows) == 5493, 'CSV satır')
TOK = re.compile(r'\[[^\]]*\]|\{[^}]*\}|%[0-9.]*[a-zA-Z]')
for (eid0, s0), (eid1, s1), r in zip(se, de, rows):
    chk(eid0 == eid1 == int(r['ID']), f'loc8 ID {eid0}')
    chk(s0.decode('utf-8') == r['EN'], f'loc8 EN {eid0}')
    chk(s1.decode('utf-8') == r['TR'], f'loc8 TR {eid0}')
    chk(collections.Counter(TOK.findall(r['EN'])) == collections.Counter(TOK.findall(r['TR'])), f'token {eid0}')

# TFN font kapsaması
logic=LOGIC.read_bytes();logic_base,logic_entries=ipk_oku(logic)
def font_bytes(name):
    e=next(e for e in logic_entries if e[0]==name)
    raw=logic[logic_base+e[4]:logic_base+e[4]+(e[3] or e[2])]
    t=zlib.decompress(raw) if e[3] else raw
    chk(len(t)==e[2], f'TFN native member size {name}')
    return t

def tfn_codes(t):
    st = t.find(b'\x00\x00\x0f\x00\x00\x00\x28\x00')
    chk(st >= 0, "TFN glyph offset")
    s = set(); k = 0
    while st + 44 * k + 44 <= len(t):
        s.add(struct.unpack_from('>I', t, st + 44 * k + 8)[0] // 256); k += 1
    return s
codes = tfn_codes(font_bytes("ui_font_regular.tfn.ckd"))
codes2 = tfn_codes(font_bytes("ui_font_fat.tfn.ckd"))
kullanilan = set(ch for r in rows for ch in r['TR']) - {'\n', '\r', '\t', ' '}
eksik = sorted(ch for ch in kullanilan if ord(ch) not in codes)
chk(not eksik, f'TFN font kapsaması dışı: {"".join(eksik[:30])}')
chk(all(ord(c) in codes for c in 'ğĞıİşŞçÇöÖüÜ'), 'Türkçe harfler regular TFN içinde değil')
eksik2 = sorted(ch for ch in kullanilan if ord(ch) not in codes2)
chk(not eksik2, f'fat TFN kapsaması dışı: {"".join(eksik2[:30])}')

root = ET.parse(XML).getroot()
chk(root.find('.//id').get('game') == 'SE3P', 'XML game id')
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob('*') if p.is_file())
xml_dosyalar = sorted(e.get('external') for e in root.findall('.//file'))
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
import jd_strap
chk(jd_strap.dogrula('SE3P41') > 0, 'strap TPL')
dosyalar = [p for p in dosyalar if not jd_strap.strap_mi(p)]
xml_dosyalar = [p for p in xml_dosyalar if not jd_strap.strap_mi(p)]
chk(dosyalar == xml_dosyalar == ['SE3P41/files/Bundle_WII.ipk'], f'XML dosyalar {xml_dosyalar}')
chk(sorted(e.get('disc') for e in root.findall('.//file') if not jd_strap.strap_mi(e.get('disc'))) == ['/Bundle_WII.ipk'], 'XML disc')

print('IPK girdi:', len(e1), 'değişen:', n_changed, f'boyut {len(sb)} -> {len(db)}')
print('loc8:', len(loc_src), '->', len(loc_dst), 'dize', n1, 'kuyruk', len(tail1))
print('TFN kod sayısı: regular', len(codes), 'fat', len(codes2), 'TR metin karakter sayısı:', len(kullanilan), 'eksik:', ''.join(eksik))
print('XML dosyalar:', xml_dosyalar)
print('HATA', len(hata))
for h in hata[:20]: print(' -', h)
sys.exit(1 if hata else 0)
