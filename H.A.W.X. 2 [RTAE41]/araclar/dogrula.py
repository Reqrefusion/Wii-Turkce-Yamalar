# -*- coding: utf-8 -*-
"""RTAE41 bağımsız doğrulama."""
import csv, struct, sys
from pathlib import Path
import xml.etree.ElementTree as ET

import os
OYUN = Path(__file__).resolve().parents[1]
KAY = Path(os.environ.get('TEMP', Path.home() / 'AppData/Local/Temp')) / 'opencode/wii/RTAE41/kaynak/DATA/files/data'
RI = OYUN / 'yama' / 'riivolution' / 'RTAE41'
CSV = OYUN / 'ceviri' / 'strings.csv'
XML = OYUN / 'yama' / 'riivolution' / 'RTAE41.xml'
hata = []
def chk(c, m):
    if not c: hata.append(m)
TR_KOD = {'ğ': 0x81, 'Ğ': 0x8D, 'ı': 0x8F, 'İ': 0x90, 'ş': 0x9D, 'Ş': 0x9E}
def enc(s):
    out = bytearray()
    for ch in s:
        if ch in TR_KOD: out.append(TR_KOD[ch])
        else: out += ch.encode('cp1252')
    return bytes(out)

rows = list(csv.DictReader(CSV.open(encoding='utf-8-sig', newline='')))

# ---- ccd
src = (KAY / 'ini' / 'english.ccd').read_bytes(); dst = (RI / 'files/data/ini/english.ccd').read_bytes()
n = struct.unpack_from('>I', dst, 4)[0]; chk(n == len(rows) == 1375, 'ccd kayıt sayısı')
rs = struct.unpack_from('>I', dst, 0x1c)[0]
chk(rs == 0x1598 and rs + n * 44 <= len(dst), 'ccd kayıt tablosu')
pool = rs + n * 44
arr = struct.unpack_from('>%dI' % n, dst, 0x1c)
chk(all(arr[i] == rs + i * 44 for i in range(n)), 'kayıt işaretçileri')
def gs(b, off):
    chk(off < len(b), 'işaretçi dosya dışı')
    e = b.find(b'\x00', off)
    chk(e >= 0, 'NUL yok')
    return b[off:e]
for i, r in enumerate(rows):
    o = rs + i * 44
    u = struct.unpack_from('>11I', dst, o)
    chk(u[6] == 2, f'rec {i} tip')
    chk(gs(dst, u[0]) == b'string' and gs(dst, u[7]) == b'id' and gs(dst, u[9]) == b'value', f'rec {i} sabitler')
    chk(gs(dst, u[8]).decode('ascii') == r['ID'], f'rec {i} ID')
    chk(gs(dst, u[10]) == enc(r['TR']), f'rec {i} TR bayt uyuşmazlığı')
    chk(u[2] == rs + (i + 1) * 44, f'rec {i} next') if i + 1 < n else None
# her 4 baytlık hizalı işaretçi geçerli dize başına mı
starts = set()
p = pool
while p < len(dst):
    e = dst.find(b'\x00', p); starts.add(p); p = e + 1
for i in range(n):
    o = rs + i * 44
    for j in (0, 7, 8, 9, 10):
        v = struct.unpack_from('>I', dst, o + 4 * j)[0]
        chk(v in starts, f'rec {i} alan {j} dize başı değil')
chk(struct.unpack_from('>I', dst, 0)[0] in starts, 'root dize başı değil')
chk(gs(dst, struct.unpack_from('>I', dst, 0)[0]) == b'strings', 'root strings')

# ---- Fontlar
from font_marker_check import verify_markers, verify_ccd_source, verify_native_font, missing_visual_bytes
marker_exemptions = set()
try:
    verify_ccd_source(rows, src, dst)
    marker_exemptions = verify_markers(rows, src, KAY)
except AssertionError as err:
    chk(False, 'source marker/CCD proof: ' + str(err))
TR_BYTES = set(TR_KOD.values())
def tinfo(b):
    chk(struct.unpack_from('>I', b, 0)[0] == 0x20AF30, 'TPL magic')
    h, w = struct.unpack_from('>HH', b, 0x14)
    fmt, off = struct.unpack_from('>II', b, 0x18)
    return w, h, fmt, off
def pixel(b, w, fmt, off, x, y):
    if fmt == 2:
        tile = (y // 4) * (w // 8) + (x // 8)
        return b[off + tile * 32 + (y % 4) * 8 + (x % 8)] >> 4
    tile = (y // 4) * (w // 4) + (x // 4)
    v = struct.unpack_from('>H', b, off + tile * 32 + (y % 4) * 8 + (x % 4) * 2)[0]
    return 15 if v & 0x8000 else ((v >> 12) & 7) * 15 // 7
def parse_off(b):
    cnt = struct.unpack_from('<I', b, 0)[0]; m = {}
    chk(len(b) == 12 + cnt * 17, 'off boyu')
    for i in range(cnt):
        o = 12 + i * 17; ch = b[o]; recc = struct.unpack_from('<4I', b, o + 1); m[ch] = recc
    return m
for ad in ('tango_charlie_360', 'tango_charlie_menu48px'):
    sb = (KAY / 'textures/fonts' / (ad + '.tpl')).read_bytes(); db = (RI / 'files/data/textures/fonts' / (ad + '.tpl')).read_bytes()
    so = (KAY / 'textures/fonts' / (ad + '.off')).read_bytes(); do = (RI / 'files/data/textures/fonts' / (ad + '.off')).read_bytes()
    w, h, fmt, off = tinfo(db); w0, h0, fmt0, off0 = tinfo(sb)
    chk(w == w0 and h > h0 and fmt == fmt0 and fmt in (2, 5), f'{ad} TPL başlık')
    chk(len(db) == 0x40 + (h // 4) * (w // (8 if fmt == 2 else 4)) * 32, f'{ad} TPL boyut')
    ms, md = parse_off(so), parse_off(do)
    try:
        verify_native_font(ad, sb, db, so, do)
    except AssertionError as err:
        chk(False, f'{ad} independent native font proof: {err}')
    chk(len(md) == len(ms) + 6, f'{ad} off kayıt sayısı')
    for code in TR_BYTES:
        chk(code in md, f'{ad} kod {code:#x} yok')
        if code not in md: continue
        x, y, gw, gh = md[code]; chk(x + gw <= w and y >= h0 and y + gh <= h, f'{ad} yeni glif dikdörtgeni {code:#x}')
        ink = sum(1 for yy in range(y, y + gh) for xx in range(x, x + gw) if pixel(db, w, fmt, off, xx, yy) > 2)
        chk(ink > 5, f'{ad} glif {code:#x} boş {ink}')
    # eski glifler aynı (i bilinçli noktalandı)
    for code, (x, y, gw, gh) in ms.items():
        diff = 0
        for yy in range(gh):
            for xx in range(gw):
                if pixel(sb, w, fmt, off, x + xx, y + yy) != pixel(db, w, fmt, off, x + xx, y + yy): diff += 1
        if code == ord('i'):
            chk(diff > 0, f'{ad} i glifi noktalanmamış')
        else:
            chk(diff == 0, f'{ad} eski glif {code:#x} değişti ({diff} px)')
    # TR metinlerde kullanılan tüm baytlar fontta kodlu mu
    eksik = missing_visual_bytes(rows, enc, md, marker_exemptions)
    chk(not eksik, f'{ad} eksik karakter baytları {[hex(x) for x in eksik[:20]]}')

# ---- XML
root = ET.parse(XML).getroot()
__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
import strap_ortak  # ortak bilek kayışı ekranı ayrı denetlenir
strap_ortak.dogrula("RTAE41")
for yama_dugumu in root.findall("patch"):
    for n in [n for n in yama_dugumu.findall("file") if strap_ortak.strap_mi(n.get("disc"))]:
        yama_dugumu.remove(n)
# Yükleme ekranı resimleri (yukleme_ekranlari.py) ayrı üretilir; burada yalnız varlıkları denetlenir.
ekran = lambda ad: '/loading_screens/controls/' in ad or '/loading_screens/info_e' in ad
for yama_dugumu in root.findall("patch"):
    for n in [n for n in yama_dugumu.findall("file") if ekran(n.get("disc"))]:
        chk((RI.parent / n.get("external")).is_file(), f'eksik ekran {n.get("external")}')
        yama_dugumu.remove(n)
chk(root.find('.//id').get('game') == 'RTAE', 'XML game id')
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob('*') if p.is_file() and not strap_ortak.strap_mi(p) and not ekran(p.as_posix()))
xml_dosyalar = sorted(e.get('external') for e in root.findall('.//file'))
chk(dosyalar == xml_dosyalar, f'XML dosya listesi farkı {len(dosyalar)} {len(xml_dosyalar)}')
disc = sorted(e.get('disc') for e in root.findall('.//file'))
chk(disc == sorted('/' + d.split('/', 2)[2] for d in dosyalar), 'XML disc yolları')
temel = [e for e in xml_dosyalar if e.endswith(('english.ccd', '.off', '.tpl')) and ('/ini/' in e or '/fonts/' in e)]
chk(len(temel) == 5, 'temel 5 dosya (english.ccd + iki font) eksik')  # kalanlar altyazı ve telsiz dosyaları

print('ccd:', len(src), '->', len(dst), 'kayıt', n, 'dize başı', len(starts))
print('fontlar: 2 Tango TPL/OFF, yeni kodlar', [hex(x) for x in sorted(TR_BYTES)])
print('XML dosyalar:', len(xml_dosyalar))
print('HATA', len(hata))
for h in hata[:25]: print(' -', h)
sys.exit(1 if hata else 0)
