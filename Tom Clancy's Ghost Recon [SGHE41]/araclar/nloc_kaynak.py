"""SGHE41 exact source locale archive; native hash/id/ordinal and UTF16BE roundtrip."""
from pathlib import Path
import csv,struct,hashlib,json,argparse,re
ROOT=Path(__file__).resolve().parents[1];SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SGHE41/kaynak/DATA/files/art/FE';DEST=ROOT/'ceviri/kaynak_diller';FST=ROOT.parent/'raporlar/dosya-listeleri/SGHE41.txt'
LOCALES={'EN':'english.loc','FR':'french.loc','DE':'german.loc','IT':'italian.loc','ES':'spanish.loc','ID':'id.loc'}
FIELDS=['ordinal','hash']+[k for lang in LOCALES for k in (lang,lang+'_offset')]
def sha(b):return hashlib.sha256(b).hexdigest()
def prior():
 return {p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in sorted([x for x in (ROOT/'ceviri').glob('*') if x.is_file()]+[x for x in (ROOT/'yama').rglob('*') if x.is_file()])}
def parse(b):
 assert b[:4]==b'NLOC' and b[4:8]==b'\0\0\0\1' and b[16:20]==b'\0\0\0\1';n=struct.unpack_from('>I',b,12)[0];assert n==771;base=20+8*n
 tab=[struct.unpack_from('>II',b,20+i*8) for i in range(n)];assert len({h for h,o in tab})==n and len({o for h,o in tab})==n
 values={};cursor=base
 for o in sorted(o for h,o in tab):
  a=base+o*2;assert a==cursor;z=a
  while z+2<=len(b) and b[z:z+2]!=bytes(2):z+=2
  assert z+2<=len(b);v=b[a:z].decode('utf-16-be');assert v.encode('utf-16-be')==b[a:z];values[o]=v;cursor=z+2
 assert cursor==len(b);return [(h,o,values[o]) for h,o in tab]
def collect(src):
 fst=FST.read_text(encoding='utf-8-sig').splitlines();paths={p.strip() for p in fst};rows=[];banks={};tables={}
 for lang,name in LOCALES.items():
  disc='DATA/files/art/FE/'+name;assert disc in paths;b=(src/name).read_bytes();t=parse(b);tables[lang]=t;banks[lang]={'disc':disc,'header_hex':b[:20].hex(),'sha256':sha(b),'count':len(t)}
  assert [x[0] for x in t]==[x[0] for x in tables['EN']]
 with (ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='') as f:c=list(csv.DictReader(f))
 assert [x['EN'] for x in c]==[x[2] for x in tables['EN']]
 ids=[x[2] for x in tables['ID']];assert len(set(ids))==771 and all(re.fullmatch('[A-Za-z0-9_.:-]+',v) for v in ids)
 for i,(h,o,t) in enumerate(tables['EN']):
  r={'ordinal':str(i),'hash':f'{h:08x}'}
  for lang,tab in tables.items():r[lang]=tab[i][2];r[lang+'_offset']=str(tab[i][1])
  rows.append(r)
 return rows,banks

def reconstruct(rows,banks,src):
 for lang,bank in banks.items():
  assert [int(r['ordinal']) for r in rows]==list(range(bank['count']))
  head=bytes.fromhex(bank['header_hex']);tab=b''.join(struct.pack('>II',int(r['hash'],16),int(r[lang+'_offset'])) for r in rows);pool=bytearray()
  for r in sorted(rows,key=lambda r:int(r[lang+'_offset'])):
   assert len(pool)//2==int(r[lang+'_offset']);pool+=r[lang].encode('utf-16-be')+bytes(2)
  b=head+tab+pool;assert sha(b)==bank['sha256'] and b==(src/LOCALES[lang]).read_bytes()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--export',action='store_true');a=ap.parse_args();rows,banks=collect(a.source)
 if a.export:
  DEST.mkdir(exist_ok=True);old=prior()
  with (DEST/'dil_karsilastirma.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
  (DEST/'nloc_manifest.json').write_text(json.dumps({'banks':banks,'unchanged':old},indent=2)+'\n',encoding='utf8')
 m=json.loads((DEST/'nloc_manifest.json').read_text(encoding='utf8'));assert banks==m['banks'] and prior()==m['unchanged']
 with (DEST/'dil_karsilastirma.csv').open(encoding='utf-8-sig',newline='') as f:actual=list(csv.DictReader(f))
 assert actual==rows;reconstruct(actual,banks,a.source)
 print('HATA 0:',len(rows),'native IDs, FR/DE/IT/ES',len(rows)*4,'additional values,',len(rows),'ID metadata; 6 original NLOC byte exact; unchanged',len(m['unchanged']),'SHA')
if __name__=='__main__':main()
