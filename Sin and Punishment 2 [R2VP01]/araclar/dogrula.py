# -*- coding: utf-8 -*-
"""R2VP01 bağımsız doğrulama (kaynak DOL, CSV, font, XML)."""
import csv, re, struct, sys
from pathlib import Path
import xml.etree.ElementTree as ET

from yama_uret import kaynak_bul

OYUN = Path(__file__).resolve().parent.parent
KAY = kaynak_bul()
SRC = KAY / 'sys' / 'main.dol'
DST = OYUN / 'yama' / 'riivolution' / 'R2VP01' / 'sys' / 'main.dol'
FONT_SRC = KAY / 'files' / 'MsgFont_eu.brfnt'
FONT_DST = OYUN / 'yama' / 'riivolution' / 'R2VP01' / 'files' / 'MsgFont_eu.brfnt'
CSV = OYUN / 'ceviri' / 'strings.csv'
XML = OYUN / 'yama' / 'riivolution' / 'R2VP01.xml'
hata = []

def chk(cond, msg):
    if not cond:
        hata.append(msg)

src = SRC.read_bytes(); dst = DST.read_bytes()
chk(len(src) == len(dst), 'DOL boyu değişti')
chk(src[:0x100] == dst[:0x100], 'DOL başlığı değişti')

def secs(b):
    out = []
    for i in range(7):
        o, a, s = struct.unpack_from('>I', b, i*4)[0], struct.unpack_from('>I', b, 0x48+i*4)[0], struct.unpack_from('>I', b, 0x90+i*4)[0]
        if s: out.append((o, a, s))
    for i in range(11):
        o, a, s = struct.unpack_from('>I', b, 0x1c+i*4)[0], struct.unpack_from('>I', b, 0x64+i*4)[0], struct.unpack_from('>I', b, 0xac+i*4)[0]
        if s: out.append((o, a, s))
    return out
S = secs(src)
def va2off(v):
    for o, a, s in S:
        if a <= v < a+s: return o + v - a
    return None
def off2va(f):
    for o, a, s in S:
        if o <= f < o+s: return a + f - o
    raise ValueError(f)

# UTF-16 slogan korunmuş mu
chk(src[0x2e8f04:0x2e8f4c] == dst[0x2e8f04:0x2e8f4c], 'UTF-16 slogan bloğu değişmiş')

rows = list(csv.DictReader(CSV.open(encoding='utf-8-sig', newline='')))
by_id = {int(r['ID'], 16): r for r in rows}
KOD = {'Ç': b'\x84G', 'ç': b'\x84w', 'Ö': b'\x84V', 'ö': b'\x84\x87', 'Ü': b'\x84\\', 'ü': b'\x84\x8d',
       'ğ': b'\x85@', 'Ğ': b'\x85A', 'ı': b'\x85B', 'İ': b'\x85C', 'ş': b'\x85D', 'Ş': b'\x85E'}
def enc(s):
    out = bytearray(); i = 0
    while i < len(s):
        c = s[i]
        if c == '⟦':
            j = s.index('⟧', i); out += bytes.fromhex(s[i+1:j]); i = j + 1; continue
        if c in KOD: out += KOD[c]
        elif ord(c) < 128: out += c.encode('ascii')
        else: raise ValueError(('mapped?', c))
        i += 1
    return bytes(out)

# kaynak isaretçi taraması (bağımsız)
ptrs = []; wide = []
for o in range(0, len(src)-3, 4):
    v = struct.unpack_from('>I', src, o)[0]
    fo = va2off(v)
    if fo is not None and 0x2e6b08 <= fo < 0x2e9bd0:
        if 0x2e8f04 <= fo < 0x2e8f4c:wide.append((o,fo))
        else:ptrs.append((o, fo))
wide_ids={0x2e8f04,0x2e8f20};chk(wide==[(0x311e44,0x2e8f04),(0x311e48,0x2e8f20)],'exact UTF16 pointer identities')
for o,fo in wide:
    chk(fo%2==0 and src[o:o+4]==dst[o:o+4], 'UTF16 pointer changed')
    end=fo
    while end+2<=0x2e8f4c and src[end:end+2]!=bytes(2):end+=2
    chk(end+2<=0x2e8f4c and src[fo:end+2]==dst[fo:end+2], 'UTF16 bytes/terminator changed')
    t=src[fo:end].decode('utf-16-be');r=by_id[fo];chk(r['EN']==r['TR']==t,'UTF16 canonical source mismatch')
chk(src[0x311318:0x311928]==dst[0x311318:0x311928] and src[0x311f38:0x313778]==dst[0x311f38:0x313778], 'foreign native language banks changed')
chk(len(ptrs)==232 and len(wide)==2,'NUL8/wide physical pointer count')
def narrow_end(fo):
    limit=0x2e8f04 if fo<0x2e8f04 else 0x2e9bd0
    return dst.find(b'\0',fo,limit)
cnt = 0
for o, fo in ptrs:
    r = by_id.get(fo)
    chk(r is not None, f'isaretçi hedefi CSV de yok {fo:#x}')
    if r is None: continue
    v_new = struct.unpack_from('>I', dst, o)[0]
    fo_new = va2off(v_new)
    chk(fo_new is not None and (0x2e6b08 <= fo_new < 0x2e8f04 or 0x2e8f4c <= fo_new < 0x2e9bd0), f'isaretçi VA geçersiz/EN havuzu dışında {v_new:#x}')
    if fo_new is None: continue
    e = narrow_end(fo_new)
    chk(e>=fo_new,'NUL8 terminator outside correct pool')
    got = dst[fo_new:e]
    exp = enc(r['TR'])
    chk(got == exp, f'DOL dize uyuşmazlığı {r["ID"]}: {got[:40]!r} != {exp[:40]!r}')
    cnt += 1
# çevrilen tüm benzersiz içerikler en az bir isaretçide var mı
ic = set(enc(r['TR']) for r in rows if int(r['ID'],16) not in wide_ids)
hedefler = set()
for o, fo in ptrs:
    v_new = struct.unpack_from('>I', dst, o)[0]; fo_new = va2off(v_new)
    e = narrow_end(fo_new)
    chk(e>=fo_new,'NUL8 terminator outside correct pool'); hedefler.add(dst[fo_new:e])
chk(ic == hedefler, f'DOL içerik kümesi farkı: {len(ic)} vs {len(hedefler)}')
# İşaretçi ve EN havuzları dışında tüm DOL baytları korunmalıdır.
outside = bytearray(dst)
for lo, hi in [(0x2e6b08, 0x2e8f04), (0x2e8f4c, 0x2e9bd0)]:
    outside[lo:hi] = src[lo:hi]
for offset, _ in ptrs:
    outside[offset:offset+4] = src[offset:offset+4]
chk(outside == src, 'EN havuzu ve işaretçiler dışında DOL değişmiş (diğer diller dahil)')
# token/imza kontrolü
for r in rows:
    ce = re.findall(r'⟦[0-9A-F]+⟧|%[sd%]', r['EN'])
    ct = re.findall(r'⟦[0-9A-F]+⟧|%[sd%]', r['TR'])
    chk(ce == ct, f'token/yer tutucu sırası farkı {r["ID"]}')
    chk(r['EN'].count('\n') == r['TR'].count('\n'), f'satır sonu farkı {r["ID"]}')

# ---- Font
fs = FONT_SRC.read_bytes(); fd = FONT_DST.read_bytes()
from font_integrity import verify as verify_font_integrity
verify_font_integrity(fs,fd)
sys.path.insert(0, str(OYUN.parent / 'araclar'))
import brfnt_kapsama as BK
bl = BK.bloklar(fd)
isim = [t for t, o, s in bl]
chk(isim[:3] == ['FINF', 'TGLP', 'CWDH'] and isim.count('CMAP') == 4, f'font blokları {isim}')
cm = BK.cmap_oku(fd, bl)
old_cm = BK.cmap_oku(fs, BK.bloklar(fs))
expected_cm = dict(old_cm)
for i, code in enumerate(range(0x8540, 0x8546)):
    expected_cm[code] = 165 + i
chk(cm == expected_cm, f'CMAP kaynak+6 farkı: {len(cm)} != {len(expected_cm)}')
chk(len(old_cm) == 165 and len(cm) == 171, f'CMAP gerçek kod sayısı {len(old_cm)} -> {len(cm)}')
for i, code in enumerate([0x8540,0x8541,0x8542,0x8543,0x8544,0x8545]):
    chk(cm.get(code) == 165 + i, f'cmap kod {code:#x} -> {cm.get(code)}')
for code, tr in [(0x8447,'Ç'),(0x8477,'ç'),(0x8456,'Ö'),(0x8487,'ö'),(0x845c,'Ü'),(0x848d,'ü')]:
    chk(code in cm, f'{tr} kodu {code:#x} kaybolmuş')
# FINF işaretçileri gerçek bloklara bakıyor mu
finf = next(o for t,o,s in bl if t=='FINF')
mg = [(t,o,s) for t,o,s in bl if t in ('TGLP','CWDH','CMAP')]
for k,(t,o,s) in enumerate(mg[:3]):
    p = struct.unpack_from('>I', fd, finf + 0x10 + 4*k)[0]
    chk(p == o + 8, f'FINF işaretçisi {t}: {p:#x} != {o+8:#x}')
tg = next((o,s) for t,o,s in bl if t=='TGLP')[0]
chk(struct.unpack_from('>H', fd, tg+16)[0] == 171, 'TGLP sayfa sayısı 171 değil')
# doku sayfaları
import brfnt_tr
f = brfnt_tr.Font(fd)
chk(f.sheets == 171 and f.font_boyutu == len(fd), f'Font parse {f.sheets} {f.font_boyutu}')
for gid in range(165, 171):
    m = f.matris(gid)
    ink = sum(1 for row in m for v in row if v)
    chk(ink > 40, f'glif {gid} boş/az mürekkep {ink}')
# eski glifler değişmedi mi (ASCII i bilinçli olarak noktalandı)
f0 = brfnt_tr.Font(fs)
gi = f0.gid('i')
for gid in range(165):
    if gid == gi:
        continue
    chk(f0.matris(gid) == f.matris(gid), f'eski glif {gid} değişti')
    chk(f0.metrik(gid) == f.metrik(gid), f'eski metrik {gid} değişti')
# ASCII i'ye nokta eklenmiş, ı (gid 167) noktasız olmalı
mi0 = f0.matris(gi); mi1 = f.matris(gi); mi_dotless = f.matris(167)
chk(mi1 != mi0, 'ASCII i glifi değişmedi')
chk(sum(1 for r in mi1 for v in r if v) > sum(1 for r in mi0 for v in r if v), 'ASCII i noktası eklenmemiş')
chk(mi_dotless == mi0, 'ı glifi eski noktasız i ile aynı değil')
chk([f.metrik(g) for g in (165,166,167,168,169,170)] ==
    [f0.metrik(f0.gid(c)) for c in 'gGiIsS'], 'yeni metrikler tabanla aynı değil')
# TR metinlerde kullanılan her karakter fontta kodlu mu
kullanilan = set()
for r in rows:
    kullanilan.update(r['TR'])
for ch in sorted(kullanilan):
    if ch in '\n⟦⟧0123456789ABCDEF': continue
    if ch == '⟦': continue
    if ch in KOD:
        b = KOD[ch]; code = b[0] << 8 | b[1]
        chk(code in cm, f'{ch} kodu {code:#x} cmap te yok')
    elif 32 <= ord(ch) < 127:
        chk(ord(ch) in cm, f'ASCII {ch!r} cmap te yok')
    else:
        hata.append(f'TR beklenmeyen karakter {ch!r}')

# ---- XML
root = ET.parse(XML).getroot()
chk(root.find('.//id').get('game') == 'R2VP', 'XML game id')
dosyalar = sorted(p.relative_to(XML.parent).as_posix() for p in (XML.parent / 'R2VP01').rglob('*') if p.is_file())
xml_dosyalar = sorted(e.get('external') for e in root.findall('.//file'))
expected=['R2VP01/files/MsgFont_eu.brfnt','R2VP01/sys/main.dol']+[f'R2VP01/files/opening_tx0_0_0{i}_en.bin' for i in (1,2,3)]
from stage_dogrula import verify as verify_stage
stage_targets=verify_stage(XML)
from ui_dogrula import verify as verify_ui
ui_targets=verify_ui(XML)
from ui_labels_dogrula import verify as verify_labels
label_targets=verify_labels(XML)
expected+=sorted(stage_targets|ui_targets|label_targets)
chk(dosyalar == xml_dosyalar == sorted(expected), f'XML dosyalar {xml_dosyalar}')
disc = sorted(e.get('disc') for e in root.findall('.//file'))
chk(disc == ['/MsgFont_eu.brfnt']+['/texture_eu.arc']*(3+len(stage_targets)+len(ui_targets)+len(label_targets))+['main.dol'], f'XML disc yolları {disc}')
from opening_dogrula import verify as verify_opening
verify_opening(XML)

print('NUL8 pointer check:', cnt,'; UTF16 source-preserved exact:',len(wide))
print('font boyutu:', len(fs), '->', len(fd), 'cmap:', len(cm), 'bloklar:', isim)
print('glif mürekkep:', {g: sum(1 for row in f.matris(g) for v in row if v) for g in range(165,171)})
print('XML dosyalar:', xml_dosyalar)
if hata:
    print('HATA', len(hata))
    for h in hata[:30]: print(' -', h)
    sys.exit(1)
print('HATA 0')
