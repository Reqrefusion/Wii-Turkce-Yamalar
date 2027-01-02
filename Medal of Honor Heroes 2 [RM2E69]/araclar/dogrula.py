"""Independent native RM2E69 LOCL and Riivolution validation (font table audit separate)."""
from pathlib import Path
import csv,collections,struct,sys,xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'araclar'));import gfn_yerinde
from gfn_native import make_target,ESLEME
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
 mapping={r['EN']:r['TR'].replace('ñ','n') for r in rr if r['TR'].strip()}
 missing={r['EN'] for r in rr if r['EN'].strip() and not r['TR'].strip()}
 assert len(missing)==39
 seen=collections.Counter();missing_count=collections.Counter();total=changed=0
 for rel in PATHS:
  a=(SOURCE/rel).read_bytes();b=(OUT/rel).read_bytes()
  s=parse_loc(a);t=parse_loc(b,True)
  assert a[:0x18]==b[:0x18] and a[0x1c:0x24]==b[0x1c:0x24]
  assert len(s)==len(t) and all((gfn_yerinde.kodla(mapping[x],ESLEME) if x in mapping else x)==y for x,y in zip(s,t))
  seen.update(s);missing_count.update(x for x in s if x in missing)
  total+=len(s);changed+=sum(x!=y for x,y in zip(s,t))
  print(rel,len(s),'native records; LOCL HATA 0')
 print('değişen kayıt',changed)
 assert total==3207 and 2790<=changed<=2800 and set(seen)=={r['EN'] for r in rr}
 assert set(missing_count)==missing and sum(missing_count.values())==39
 # fontlar: boyut değişmez, içerik yerinde üreticiyle birebir
 dolu=set(''.join(mapping.values()))
 assert not dolu&set(ESLEME.values()),'çeviride yuva harfi var'
 fonts=sorted(SOURCE.rglob('*.gfn'));harfli=0
 for p in fonts:
  kaynak=p.read_bytes();yeni,eklenen=gfn_yerinde.font_yamala(kaynak,dolu,make_target,ESLEME)
  cikti=(OUT/p.relative_to(SOURCE)).read_bytes()
  assert cikti==yeni and len(cikti)==len(kaynak)
  assert not eklenen or len(eklenen)==6,(p.name,eklenen)
  harfli+=bool(eklenen)
 nodes=ET.parse(ROOT/'yama/riivolution/RM2E69.xml').findall('.//patch/file')
 tam=[e for e in nodes if e.get('offset') is None];parca=[e for e in nodes if e.get('offset') and '_strap/' not in e.get('external')]
 expected={'/'+p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
 assert len(tam)==len(expected) and {e.get('disc') for e in tam}==expected
 gomulu=SOURCE.parents[2]/'gomulu/files'
 sonuc={}
 for e in parca:
  yol=gomulu/e.get('disc').lstrip('/');ofs=int(e.get('offset'),16);boy=int(e.get('length'),16)
  veri=(ROOT/'yama/riivolution'/e.get('external')).read_bytes()
  assert ofs%4==0 and len(veri)==boy
  if yol not in sonuc:sonuc[yol]=bytearray(yol.read_bytes())
  assert ofs+boy<=len(sonuc[yol])
  sonuc[yol][ofs:ofs+boy]=veri
 # yamalanmış her gömülü font, üreticinin tam çıktısına eşit olmalı
 kopya=0
 for yol,yeni_dosya in sonuc.items():
  d=yol.read_bytes();i=d.find(b'FntG')
  while i>=0:
   n=int.from_bytes(d[i+4:i+8],'little')
   if 176<n<=len(d)-i:
    beklenen,eklenen=gfn_yerinde.font_yamala(d[i:i+n],dolu,make_target,ESLEME)
    assert bytes(yeni_dosya[i:i+n])==beklenen,(yol.name,hex(i))
    kopya+=bool(eklenen)
   i=d.find(b'FntG',i+4)
 print('HATA 0:',len(fonts),'ayrı font (',harfli,'harfli );',kopya,'gömülü kopya;',len(parca),'parça yaması (4 bayta hizalı);',len(tam),'tam dosya')
if __name__=='__main__':verify()
