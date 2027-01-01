# -*- coding: utf-8 -*-
"""S2UP41 bağımsız doğrulama."""
import collections, csv, re, struct, sys, zlib
from pathlib import Path
import xml.etree.ElementTree as ET

OYUN = Path(__file__).resolve().parent.parent
import os
SRC = Path(os.environ.get("TEMP", Path.home() / "AppData/Local/Temp")) / "opencode/wii/S2UP41/kaynak/DATA/files/bundle_wii.ipk"
LOGIC = SRC.with_name('bundlelogic_wii.ipk')
RI = OYUN / 'yama' / 'riivolution' / 'S2UP41'
DST = RI / 'files' / 'bundle_wii.ipk'
CSV = OYUN / 'ceviri' / 'localisation.csv'
XML = OYUN / 'yama' / 'riivolution' / 'S2UP41.xml'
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
    chk(all(base+e[4]+(e[3] or e[2])<=len(b) for e in ents),'IPK payload bounds')
    return base, ents

sb = SRC.read_bytes(); db = DST.read_bytes()
b0, e0 = ipk_oku(sb); b1, e1 = ipk_oku(db)
chk(sb[:0x30]==db[:0x30], 'IPK header')
chk(len(e0) == len(e1), 'IPK girdi sayısı')
n_changed = 0
for a, c in zip(e0, e1):
    chk(a[:2] == c[:2] and a[5:] == c[5:], f'IPK girdi adı {a[0]}')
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
chk((nl0, n0, len(se)) == (nl1, n1, len(de)) == (1, 7762, 7762), 'loc8 başlık')
chk(tail0 == tail1, 'loc8 kuyruk')
chk(len(rows) == 7762, 'CSV satır')
TOK = re.compile(r'\[[^\]]*\]|\{[^}]*\}|%[sdif]|%[0-9.]+[sdif]')
for (eid0, s0), (eid1, s1), r in zip(se, de, rows):
    chk(eid0 == eid1 == int(r['ID']), f'loc8 ID {eid0}')
    chk(s0.decode('utf-8') == r['EN'], f'loc8 EN {eid0}')
    chk(s1.decode('utf-8') == r['TR'], f'loc8 TR {eid0}')
    chk(collections.Counter(TOK.findall(r['EN'])) == collections.Counter(TOK.findall(r['TR'])), f'token {eid0}')

# Kaynakta bütün gerçek locale bankalarında aynı olan özel adlar.
protected = {7,4225,6785,9033,8852,9624,9821,9846,9995,10291,10389,11325,11976,11984,12050,12431,12438,12674,12675,12676,12677,12678,12679,13046,13159,14002,14003,14004,14117,14329,14591,14592,14593,14647,14648,15307,20000746,20001982}
dest_by_id=dict(de)
for eid,raw in se:
    if eid in protected:
        chk(dest_by_id[eid]==raw, f'özgün özel ad {eid}')
print('kaynak özel ad korunmuş:',len(protected))
# TFN font kapsaması
logic=LOGIC.read_bytes();base,ents=ipk_oku(logic)
def tfn_codes(name,count,offset):
    e=next(e for e in ents if e[0]==name)
    raw=logic[base+e[4]:base+e[4]+(e[3] or e[2])]
    t=zlib.decompress(raw) if e[3] else raw
    chk(len(t)==e[2] and offset+44*count<=len(t)<offset+44*(count+1),'TFN native member '+name)
    return {struct.unpack_from('>I',t,offset+44*k+8)[0]//256 for k in range(count)}
codes=tfn_codes('ui_font_regular.tfn.ckd',322,236)
codes2=tfn_codes('fat.tfn.ckd',443,264)
kullanilan = set(ch for r in rows for ch in r['TR']) - {'\n', '\r', '\t', ' '}
eksik = sorted(ch for ch in kullanilan if ord(ch) not in codes)
chk(not eksik, f'TFN font kapsaması dışı: {"".join(eksik[:30])}')
fat_eksik = {ch for ch in kullanilan if ord(ch) not in codes2}
chk(fat_eksik <= set('•‰√≈') and all(all(ch in r['EN'] for ch in r['TR'] if ch in fat_eksik) for r in rows),'fat TFN yeni/özgün olmayan karakter')
print('fat kaynak sembolleri istisnası:', ''.join(sorted(fat_eksik)))
chk(all(ord(c) in codes and ord(c) in codes2 for c in 'ğĞıİşŞçÇöÖüÜ'), 'Türkçe harfler TFN içinde değil')

root = ET.parse(XML).getroot()
chk(root.find('.//id').get('game') == 'S2UP', 'XML game id')
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob('*') if p.is_file())
xml_dosyalar = sorted(e.get('external') for e in root.findall('.//file'))
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
import jd_strap
chk(jd_strap.dogrula('S2UP41') > 0, 'strap TPL')
dosyalar = [p for p in dosyalar if not jd_strap.strap_mi(p)]
xml_dosyalar = [p for p in xml_dosyalar if not jd_strap.strap_mi(p)]
chk(dosyalar == xml_dosyalar == ['S2UP41/files/bundle_wii.ipk'], f'XML dosyalar {xml_dosyalar}')
chk(sorted(e.get('disc') for e in root.findall('.//file') if not jd_strap.strap_mi(e.get('disc'))) == ['/bundle_wii.ipk'], 'XML disc')

print('IPK girdi:', len(e1), 'değişen:', n_changed, f'boyut {len(sb)} -> {len(db)}')
print('loc8:', len(loc_src), '->', len(loc_dst), 'dize', n1, 'kuyruk', len(tail1))
print('TFN kod sayısı:', len(codes), 'fat:',len(codes2), 'TR metin karakter sayısı:', len(kullanilan), 'eksik:', ''.join(eksik))
print('XML dosyalar:', xml_dosyalar)
print('HATA', len(hata))
for h in hata[:20]: print(' -', h)
sys.exit(1 if hata else 0)
