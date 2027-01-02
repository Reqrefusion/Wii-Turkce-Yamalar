# -*- coding: utf-8 -*-
"""R7GPAF bağımsız doğrulama."""
import csv, struct, sys, re
from pathlib import Path
import xml.etree.ElementTree as ET

from yama_uret import kaynak_bul

OYUN = Path(__file__).resolve().parent.parent
KAY = kaynak_bul()
RI = OYUN / 'yama' / 'riivolution' / 'R7GPAF'
CSV = OYUN / 'ceviri' / 'strings.csv'
XML = OYUN / 'yama' / 'riivolution' / 'R7GPAF.xml'
hata = []
def chk(c, m):
    if not c: hata.append(m)
sys.path.insert(0, str(OYUN.parent / 'araclar'))
import brfnt_kapsama as BK

rows = list(csv.DictReader(CSV.open(encoding='utf-8-sig', newline='')))
by = {}
for r in rows:
    i = int(r['Sira'])
    chk(i not in by.setdefault(r['Dosya'], {}), f'Yinelenen sıra {r["Dosya"]}[{i}]')
    by[r['Dosya']][i] = r
chk(set(by) == {'Resident.bin', 'SubResident.bin'}, 'CSV dosya kümesi')

def msg_oku(b):
    hdr = struct.unpack_from('<I', b, 0)[0]
    n = (hdr - 8) // 4
    offs = list(struct.unpack_from('<%dI' % n, b, 8))
    chk(b[hdr:hdr + 2] == b'\x00\x00' and offs == sorted(offs) and offs[0] == 2, 'mesaj başlık')
    out = []
    for o in offs:
        p = hdr + o; e = p
        while e + 2 <= len(b) and b[e:e + 2] != b'\x00\x00': e += 2
        if e + 2 > len(b): raise ValueError('NUL sonlandırıcı eksik')
        out.append(b[p:e].decode('utf-16-be'))
    return out

for fn in ('Resident.bin', 'SubResident.bin'):
    src = (KAY / 'EVNT' / fn).read_bytes(); dst = (RI / 'files/B_ENG/EVNT' / fn).read_bytes()
    ss = msg_oku(src); ds = msg_oku(dst)
    chk(len(ss) == len(ds) == len(by[fn]), fn + ' dize sayısı')
    for i, (a, b) in enumerate(zip(ss, ds)):
        chk(a == by[fn][i]['EN'], f'{fn}[{i}] EN')
        chk(b == by[fn][i]['TR'], f'{fn}[{i}] TR')
        chk(b.encode('utf-16-be') == by[fn][i]['TR'].encode('utf-16-be'), f'{fn}[{i}] kodlama')
        chk(bool(a) == bool(b), f'{fn}[{i}] boş kaynak/dize farkı')
        chk(re.findall(r'[\x0e\x10][0-9]{2}|%[sd%]', a) == re.findall(r'[\x0e\x10][0-9]{2}|%[sd%]', b), f'{fn}[{i}] kontrol kodları')
        chk(a.count('\n') == b.count('\n'), f'{fn}[{i}] satır sonu farkı')
        rest = re.sub(r'[\x0e\x10][0-9]{2}', '', b)
        chk(not any(ord(c)<32 and c!='\n' for c in rest), f'{fn}[{i}] geçersiz kontrol kodu')

# Font
def huff_ac(comp, out_size):
    def tree(pos, maxpos):
        x = comp[pos]; off = x & 0x3F; e0 = x & 0x80; e1 = x & 0x40
        base = (pos & ~1) + off * 2 + 2
        node = {}
        for bit, ef, cp in ((0, e0, base), (1, e1, base + 1)):
            if cp < maxpos:
                if ef: node[bit] = ('d', comp[cp])
                else: node[bit] = ('n', tree(cp, maxpos))
        return node
    ts = comp[4]; maxpos = 4 + (ts + 1) * 2; root = tree(5, maxpos)
    stream = comp[maxpos:]
    bits = []
    for w in range(0, len(stream) - 3, 4):
        for byt in stream[w:w + 4][::-1]:
            for k in range(7, -1, -1): bits.append((byt >> k) & 1)
    out = bytearray(); node = root
    for bit in bits:
        if bit not in node: continue
        kind, val = node[bit]
        if kind == 'd':
            out.append(val); node = root
            if len(out) >= out_size: break
        else: node = val
    return bytes(out)

fs = (KAY / 'Font/Resident.brfna').read_bytes(); fd = (RI / 'files/B_ENG/Font/Resident.brfna').read_bytes()
bl = BK.bloklar(fd); cm = BK.cmap_oku(fd, bl); cm0 = BK.cmap_oku(fs, BK.bloklar(fs))
for code in (0x011E, 0x011F, 0x0130, 0x0131, 0x015E, 0x015F):
    chk(code in cm, f'yeni cmap {code:#x}')
for code, gid in cm0.items():
    chk(cm.get(code) == (237 if code == 0x69 else gid), f'eski cmap {code:#x} değişti')
finf = next(o for t, o, s in bl if t == 'FINF')
tglp = next(o for t, o, s in bl if t == 'TGLP')
cwdh = next(o for t, o, s in bl if t == 'CWDH')
cmaps = [(o, s) for t, o, s in bl if t == 'CMAP']
for k, o in enumerate((tglp, cwdh, cmaps[0][0])):
    p = struct.unpack_from('>I', fd, finf + 0x10 + 4 * k)[0]
    chk(p == o + 8, f'FINF işaretçi {k}: {p:#x} != {o+8:#x}')
for i in range(len(cmaps) - 1):
    nxt = struct.unpack_from('>I', fd, cmaps[i][0] + 16)[0]
    chk(nxt == cmaps[i+1][0] + 8, f'CMAP next {i}')
chk(struct.unpack_from('>I', fd, cmaps[-1][0] + 16)[0] == 0, 'son CMAP next')
chk(struct.unpack_from('>H', fd, tglp + 16)[0] == 8, 'sheet sayısı 8')
# sayfaları çöz
t_size = struct.unpack_from('>I', fd, tglp + 4)[0]
ptr = struct.unpack_from('>I', fd, tglp + 28)[0]
pos = ptr; decs = []
for i in range(8):
    csz = struct.unpack_from('>I', fd, pos)[0]; comp = fd[pos+4:pos+4+csz]; pos += 4 + csz
    decs.append(huff_ac(comp, 0x4000))
chk(pos == tglp + t_size == cwdh, 'TGLP sayfa sonu')
# eski 7 sayfa kaynakla aynı mı
tglp0 = next(o for t,o,s in BK.bloklar(fs) if t=='TGLP')
pos0 = struct.unpack_from('>I', fs, tglp0 + 28)[0]
chk(struct.unpack_from('>H',fd,32)[0]==8,'GLGR sayfa sayısı')
chk(list(struct.unpack_from('>4I',fd,88))==[s for t,o,s in bl if t in ('CWDH','CMAP')],'GLGR blok boyutları')
for k in range(9):
    p = struct.unpack_from('>H',fd,38+k*2)[0]+16
    q = struct.unpack_from('>H',fs,38+k*2)[0]+16
    chk(fd[p:].split(b'\0',1)[0]==fs[q:].split(b'\0',1)[0],'GLGR grup adı')
for i in range(7):
    csz0 = struct.unpack_from('>I', fs, pos0)[0]; comp0 = fs[pos0+4:pos0+4+csz0]; pos0 += 4 + csz0
    chk(comp0 == fd[ptr+4:ptr+4+csz0] and decs[i] == huff_ac(comp0, 0x4000), f'eski sayfa {i} değişti')
    ptr += 4 + csz0
w, h = struct.unpack_from('>HH', fd, tglp + 24)
cw, chh = fd[tglp + 8], fd[tglp + 9]
rows_, cols_ = struct.unpack_from('>HH', fd, tglp + 20)
per = rows_ * cols_
for code, tr in [(0x011F,'ğ'),(0x011E,'Ğ'),(0x0131,'ı'),(0x0130,'İ'),(0x015F,'ş'),(0x015E,'Ş')]:
    gid = cm[code]; sh, rem = divmod(gid, per)
    col, row = rem % rows_, rem // rows_
    x0, y0 = 1 + col * (cw + 1), 1 + row * (chh + 1)
    ink = 0
    for y in range(chh):
        for x in range(cw):
            addr = (((y0 + y) // 4) * (w // 8) + (x0 + x) // 8) * 32 + ((y0 + y) % 4) * 8 + ((x0 + x) % 8)
            if decs[sh][addr]: ink += 1
    chk(sh == 7 and ink > 10, f'{tr} glifi {gid} boş/yanlış sayfa {sh} ink {ink}')
# Kaynakla aynı 3 blok; gerçek font eşlemesinde noktalı i ve Türkçe glifler.
chk(len(cmaps)==3 and struct.unpack_from('>H',fd,14)[0]==len(bl), 'RFNA blok sayısı')
chk(cm.get(0x69)==237 and len(cm)==len(cm0)+6, 'RFNA gerçek eşleme')
cwdh0 = next(o for t,o,s in BK.bloklar(fs) if t=='CWDH')
oldmax = struct.unpack_from('>I',fs,cwdh0+8)[0]
newmax = struct.unpack_from('>I',fd,cwdh+8)[0]
oldmet = fs[cwdh0+16:cwdh0+16+3*(oldmax+1)]
newmet = fd[cwdh+16:cwdh+16+3*(newmax+1)]
chk(newmax==237 and newmet[:len(oldmet)]==oldmet,'orijinal CWDH metrikleri')
for ch,base in [('ğ','g'),('Ğ','G'),('ı','i'),('İ','I'),('ş','s'),('Ş','S'),('i','i')]:
    gid=cm[ord(ch)]; bg=cm0[ord(base)]
    chk(newmet[gid*3:gid*3+3]==oldmet[bg*3:bg*3+3],f'{ch} metrik')
# Orijinal son scan tablosu bağlantı dışında değişmemelidir.
c0=[(o,s) for t,o,s in BK.bloklar(fs) if t=='CMAP'][-1]
c1=cmaps[-1]
chk(fs[c0[0]:c0[0]+c0[1]]==fd[c1[0]:c1[0]+c1[1]],'orijinal scan CMAP')
gid = 237; sh, rem = divmod(gid, per); col, row = rem % rows_, rem // rows_
x0, y0 = 1 + col * (cw + 1), 1 + row * (chh + 1)
ink = 0
for y in range(chh):
    for x in range(cw):
        addr = (((y0 + y) // 4) * (w // 8) + (x0 + x) // 8) * 32 + ((y0 + y) % 4) * 8 + ((x0 + x) % 8)
        if decs[sh][addr]: ink += 1
chk(sh == 7 and ink > 10, f'noktalı i glifi boş {ink}')
# Independent native saved-crop validation (all pixels outside target cells remain blank).
from native_font_inputs import verify as verify_native_inputs
try:
    verify_native_inputs(fs,fd,cm0,cm,decs,huff_ac)
except (AssertionError, ValueError, OSError) as exc:
    chk(False, f'Native editable RFNA: {exc!r}')
# TR dizelerindeki tüm karakterler cmap'te var mı
chars = set(ch for r in rows for ch in r['TR'])
eksik = sorted(ch for ch in chars if ord(ch) not in cm and ord(ch) >= 32)
chk(not eksik, f'fontta olmayan TR karakterleri {eksik[:20]}')

# XML
root = ET.parse(XML).getroot()
chk(root.find('.//id').get('game') == 'R7GP', 'XML game id')
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob('*') if p.is_file())
xml_dosyalar = sorted(e.get('external') for e in root.findall('.//file'))
chk(dosyalar == xml_dosyalar, 'XML dosya listesi')
disc = sorted(e.get('disc') for e in root.findall('.//file'))
chk(disc == sorted('/' + d.split('/', 2)[2] for d in dosyalar), 'XML disc yolları')
chk(len(xml_dosyalar) == 5, 'XML 5 dosya')  # mesajlar, font, MessageFunc.cnut, HOME menüsü

print('mesaj dosyaları: 2, toplam dize:', sum(len(v) for v in by.values()))
print('font:', len(fs), '->', len(fd), 'cmap:', len(cm0), '->', len(cm), 'sayfa:', 8)
print('XML dosyalar:', xml_dosyalar)
print('HATA', len(hata))
for h in hata[:20]: print(' -', h)
sys.exit(1 if hata else 0)
