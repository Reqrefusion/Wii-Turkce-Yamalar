# -*- coding: utf-8 -*-
"""RSBP01 bağımsız doğrulama (msbin, font, XML)."""
import csv, os, re, struct, sys
from pathlib import Path
import xml.etree.ElementTree as ET

OYUN = Path(__file__).resolve().parent.parent
KAY = Path(os.environ.get("RSBP01_SOURCE", str(Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / "RSBP01" / "kaynak" / "DATA" / "files")))
MSG = KAY / 'menu' / 'msg'
FONT_SRC = KAY / 'system' / 'font' / 'font_melee.brfnt'
RI = OYUN / 'yama' / 'riivolution' / 'RSBP01'
FONT_DST = RI / 'files' / 'system' / 'font' / 'font_melee.brfnt'
CSV = OYUN / 'ceviri' / 'mensajes.csv'
XML = OYUN / 'yama' / 'riivolution' / 'RSBP01.xml'
hata = []
def chk(c, m):
    if not c: hata.append(m)

def parse(b):
    first = struct.unpack_from('>I', b, 0)[0]
    n = first // 4
    offs = list(struct.unpack_from('>%dI' % n, b, 0))
    chk(offs[0] == first and offs[-1] == len(b), 'msbin sınır')
    chk(all(offs[i] <= offs[i+1] for i in range(n-1)), 'msbin sıra')
    return [b[offs[i]:offs[i+1]] for i in range(n-1)]
def enc(s):
    out = bytearray(); i = 0
    while i < len(s):
        c = s[i]
        if c == '⟦':
            j = s.index('⟧', i); out += bytes.fromhex(s[i+1:j]); i = j + 1
        else: out += c.encode('utf-8'); i += 1
    return bytes(out)

rows = list(csv.DictReader(CSV.open(encoding='utf-8-sig', newline='')))
by = {}
for r in rows:
    fn, i = r['Dosya'], int(r['Sira'])
    chk(bool(re.fullmatch(r'[A-Za-z0-9_]+_en\.msbin', fn)), f'geçersiz dosya: {fn}')
    chk(i not in by.setdefault(fn, {}), f'tekrarlı kayıt: {fn}[{i}]')
    by[fn][i] = r
chk(set(by) == {x.name for x in MSG.glob('*_en.msbin')}, 'kaynak dosya kümesi')
degisen = 0; toplam_dize = 0
for fn, rs in sorted(by.items()):
    src = (MSG / fn).read_bytes()
    ss = parse(src)
    toplam_dize += len(ss)
    chk(set(rs) == set(range(len(ss))), f'{fn} kaynak satır kümesi')
    for i, raw in enumerate(ss):
        chk(raw == enc(rs[i]['EN']), f'{fn}[{i}] kaynak EN bayt uyuşmazlığı')
    dstp = RI / 'files' / 'menu' / 'msg' / fn
    if dstp.exists():
        degisen += 1
        ds = parse(dstp.read_bytes())
        chk(len(ds) == len(ss), f'{fn} dize sayısı')
        for i, raw in enumerate(ds):
            chk(raw == enc(rs[i]['TR']), f'{fn}[{i}] TR bayt uyuşmazlığı')
        # değişmemiş olsaydı dosya yazılmamalıydı
        rebuilt = struct.pack('>%dI' % (len(ds)+1), *([0]*(len(ds)+1)))
        chk(dstp.read_bytes() != src, f'{fn} değişmeden yazılmış')
    else:
        # yazılmayan dosyada tüm TR == EN olmalı
        for i, raw in enumerate(ss):
            chk(enc(rs[i]['TR']) == raw, f'{fn}[{i}] yazılmayan dosyada TR farklı')

# The bytes immediately following these control prefixes are binary parameters,
# despite appearing as ASCII in disp(). Keep them with the original command.
CONTROL = re.compile(r'⟦[0-9A-F]+⟧(?:NN|333⟦FF⟧|88⟦0C⟧333⟦FF⟧|::|\\\\⟦0C000000FF⟧|"⟦B2E8FF⟧|\)333|\))?|%[sd]|\n')
def signature(s):
    return CONTROL.findall(s), s.startswith('⟦'), s.endswith('⟧'), bool(s)

def validate_translation(en, tr):
    if signature(en) != signature(tr):
        raise ValueError("çeviri kontrol kodu/parametresi, yer tutucu veya satır sonu değişti")
    if re.sub(r'⟦(?:[0-9A-F]{2})+⟧', '', tr).count('⟦') or re.sub(r'⟦(?:[0-9A-F]{2})+⟧', '', tr).count('⟧'):
        raise ValueError("geçersiz kontrol belirteci")

for r in rows:
    try:
        validate_translation(r['EN'], r['TR'])
    except ValueError as exc:
        hata.append(f'{r["Dosya"]}[{r["Sira"]}]: {exc}')

# Independent five-font validation
from font_dogrula import main as verify_fonts
verify_fonts()

# XML
root = ET.parse(XML).getroot()
chk(root.find('.//id').get('game') == 'RSBP', 'XML game id')
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob('*') if p.is_file())
xml_dosyalar = sorted(e.get('external') for e in root.findall('.//file'))
chk(dosyalar == xml_dosyalar, f'XML dosya listesi farkı {len(dosyalar)} {len(xml_dosyalar)}')
disc = sorted(e.get('disc') for e in root.findall('.//file'))
chk(disc == sorted('/' + d.split('/', 2)[2] for d in dosyalar), 'XML disc yolları')

print('msbin dosya:', len(by), 'değişen/yazılan:', degisen, 'toplam dize:', toplam_dize)
print('XML dosya sayısı:', len(xml_dosyalar))
print('HATA', len(hata))
for h in hata[:30]: print(' -', h)
if not hata:
    from arc_dogrula import main as native_arc_verify
    native_arc_verify()
    from home_dogrula import verify_home
    verify_home()
sys.exit(1 if hata else 0)
