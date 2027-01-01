#!/usr/bin/env python3
"""Original Pipeworks LOC tables with native ordinal/key identities and locale slots."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,xml.etree.ElementTree as ET
import dogrula as native
ROOT=Path(__file__).resolve().parents[1]
LANGS=('EN','EN_SLOT2','EN_SLOT3','FR','DE','IT','ES','EN_SLOT8','EN_SLOT9')
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(h,r):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(h);w.writerows(r);return b.getvalue().encode('utf8')
def export():
 dst=ROOT/'yama/riivolution';fst=native.inventory((native.SOURCE/'sys/fst.bin').read_bytes())
 paths=sorted({e.get('disc') for e in ET.parse(dst/'RPGE5D.xml').findall('.//file') if not e.get('disc').startswith('/homebutton/')})
 canonical={(r['table'],int(r['index'])):r for r in csv.DictReader((ROOT/'ceviri/loc.csv').open(encoding='utf-8-sig',newline=''))}
 aliases={'Loading':'common','Loading_Controller':'common','VShell':'common','MemoryCard':'memory','Shell':'shell'}
 rows=[];manifest=[];raw_only=0;seen=set()
 for disc in paths:
  source=native.SOURCE/('files'+disc);b=source.read_bytes();assert len(b)==fst[disc]
  for ti,(base,n,off,pts,cols) in enumerate(native.read_tables(b)):
   typ=Path(disc).stem;typ=('common' if n==85 else 'game') if typ=='WorldGui' else aliases.get(typ,typ)
   manifest.append(dict(disc=disc,file_sha256=sha(b),source_base=base,table_index=ti,static_offsets=off,records=n,table_name=typ))
   for i,key in enumerate(cols[0]):
    r=canonical[typ,i];seen.add((typ,i));assert key.decode('ascii')==r['key'] and cols[1][i].decode('cp1252')==r['EN']
    row=[disc,ti,typ,i,r['key'],r['TR']]
    for j,l in enumerate(LANGS,1):
     raw=cols[j][i];pos=pts[j][i];assert b[pos:pos+len(raw)+1]==raw+b'\0'
     try:
      v=raw.decode('cp1252');assert v.encode('cp1252')==raw
      state='TEXT' if v else 'EMPTY'
     except UnicodeError:
      v='';state='RAW_ONLY';raw_only+=1
     row.extend((v,state,pos,raw.hex(),json.dumps(native.SIG(v),ensure_ascii=False)))
    rows.append(row)
 assert len(rows)==758 and len(manifest)==15 and seen==set(canonical)
 header=['DISC','TABLE_INDEX','CANONICAL_TABLE','ORDINAL','KEY','TR']
 for l in LANGS:header.extend((l,l+'_STATE',l+'_OFFSET',l+'_RAW_HEX',l+'_CONTROLS'))
 print('DIL HATA 0',len(rows),'physical native keys',len(rows)*9,'source fields;',raw_only,'undecoded raw-only. Numeric slot variants not assigned region.')
 return {'dil_karsilastirma.csv':csvbytes(header,rows),'dil_kaynaklari.json':(json.dumps(dict(game='RPGE5D',scope='15 native LOC tables, English region slots unassigned; FR/DE/IT/ES lexical source verified',source_tables=manifest),indent=2)+'\n').encode('utf8')}
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
 for name,data in export().items():
  dest=ROOT/'ceviri'/name
  if a.check:
   if dest.suffix=='.csv':assert list(csv.reader(io.StringIO(dest.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf8'),newline='')))
   else:assert json.loads(dest.read_bytes())==json.loads(data)
  else:dest.write_bytes(data)
if __name__=='__main__':main()
