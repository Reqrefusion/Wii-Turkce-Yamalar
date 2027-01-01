"""Independent native RM2E69 LOCL and Riivolution validation (font table audit separate)."""
from pathlib import Path
import csv,collections,struct,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RM2E69/kaynak2/DATA/files'
OUT=ROOT/'yama/riivolution/RM2E69/files'
PATHS=('locale/eng_us.loc','locale/trc/eng_us.loc','netcore/locale/eng_us.loc')
def parse_loc(b,packed=False):
 assert b[0x14:0x18]==b'LOCL' and len(b)>=0x24
 assert struct.unpack_from('<I',b,0x18)[0]==len(b)-0x14,'LOCL chunk length'
 n=struct.unpack_from('<I',b,0x20)[0];table=0x24+4*n
 assert table<=len(b)
 offsets=struct.unpack_from('<'+str(n)+'I',b,0x24)
 txt=[];expected=table
 for off in offsets:
  pos=0x14+off
  assert table<=pos<=len(b)-2 and pos%2==0
  if packed:assert pos==expected and pos%4==0
  e=pos
  while e+2<=len(b) and b[e:e+2]!=b'\0\0':e+=2
  assert e+2<=len(b)
  txt.append(b[pos:e].decode('utf-16-le'))
  if packed:
   expected=(e+2+3)&~3
   assert b[e+2:expected]==bytes(expected-e-2)
 if packed:assert expected==len(b)
 return txt
def verify():
 rr=list(csv.DictReader((ROOT/'ceviri/loc.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rr)==len({r['EN'] for r in rr})==2692
 mapping={r['EN']:r['TR'] for r in rr if r['TR'].strip()}
 missing={r['EN'] for r in rr if r['EN'].strip() and not r['TR'].strip()}
 assert len(missing)==39
 seen=collections.Counter();missing_count=collections.Counter();total=changed=0
 for rel in PATHS:
  a=(SOURCE/rel).read_bytes();b=(OUT/rel).read_bytes()
  s=parse_loc(a);t=parse_loc(b,True)
  assert a[:0x18]==b[:0x18] and a[0x1c:0x24]==b[0x1c:0x24]
  assert len(s)==len(t) and all(mapping.get(x,x)==y for x,y in zip(s,t))
  seen.update(s);missing_count.update(x for x in s if x in missing)
  total+=len(s);changed+=sum(x!=y for x,y in zip(s,t))
  print(rel,len(s),'native records; LOCL HATA 0')
 assert total==3207 and changed==2790 and set(seen)=={r['EN'] for r in rr}
 assert set(missing_count)==missing and sum(missing_count.values())==39
 xml=ET.parse(ROOT/'yama/riivolution/RM2E69.xml');nodes=xml.findall('.//patch/file')
 expected={'/'+p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
 assert len(nodes)==len(expected)==47 and {e.get('disc') for e in nodes}==expected
 assert all(e.get('external')=='RM2E69/files'+e.get('disc') for e in nodes)
 assert all((SOURCE/p.lstrip('/')).is_file() for p in expected)
 print('LOCL/XML HATA 0',total,'physical',changed,'translated changes;',len(missing),'source-exact non-ASCII/numeric/metadata; 47 FST')
 from gfn_dogrula import verify_all
 verify_all(SOURCE,OUT)
 print('HATA 0',len(expected),'FST',sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()),'B')
if __name__=='__main__':verify()
