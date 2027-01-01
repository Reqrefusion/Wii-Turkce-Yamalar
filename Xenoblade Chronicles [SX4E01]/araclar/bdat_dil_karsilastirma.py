#!/usr/bin/env python3
"""Six real BDAT source locales; native physical row/column identity archive."""
from pathlib import Path
import argparse,csv,hashlib,io,json
import bdat_codec as c
ROOT=Path(__file__).resolve().parents[1]
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/SX4E01/locale_bdat/files'
MAP={'EN':'en','DE':'de','FR':'fr','IT':'it','ES':'sp','JP':'jp'}
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(h,r):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(h);w.writerows(r);return b.getvalue().encode('utf8')
def read_tables(raw,f,lang):
 b=c.archive(raw,f);tables={};manifest=[]
 for pk,(pos,total,tt) in enumerate(c.bundles(b)):
  for j,(off,end,t) in enumerate(tt):
   assert t.encode(bytearray(t.dec))==t.raw,(f,lang,pk,j)
   shape=(t.name,t.nr,t.bid,t.cols)
   rows={}
   for ptr,refs in t.refs.items():
    text=t.text[ptr];s=text.encode('utf8');assert t.dec[ptr:ptr+len(s)+1]==s+b'\0'
    for slot,rid,col in refs:
     key=(rid,col);assert key not in rows
     rows[key]=(text,slot,ptr,json.dumps(c.controls(text),ensure_ascii=False,separators=(',',':')))
   tables[pk,j]=(shape,rows)
   manifest.append(dict(pack=pk,table=j,name=t.name,row_count=t.nr,base_id=t.bid,columns=t.cols,source_offset=pos+off,source_length=t.length,sha256=sha(t.raw),reference_count=len(rows),unique_strings=len(t.text)))
 return tables,manifest
def export():
 fst=(ROOT.parent/'raporlar/dosya-listeleri/SX4E01.txt').read_text(encoding='utf8').splitlines()
 expected={x.removeprefix('./files/') for x in fst if x.startswith('./files/') and x.endswith(('/static.arc','/common.pkb','/mapbdat.pkb'))}
 seen=set();meta=[];aligned=[];separate=[]
 trans=c.selected(ROOT,c.SOURCE)
 for f in c.FILES:
  bank={}
  for lang,folder in MAP.items():
   path=f.replace('/en/',f'/{folder}/');seen.add(path)
   raw=(SRC/path).read_bytes()
   if lang=='EN':assert raw==(c.SOURCE/f).read_bytes()
   tables,m=read_tables(raw,f,lang);bank[lang]=tables
   meta.append(dict(locale=lang,disc='/files/'+path,sha256=sha(raw),size=len(raw),tables=m))
  en=bank['EN'];assert all(set(t)==set(en) for t in bank.values())
  for (pk,j),(shape,erows) in en.items():
   other={l:bank[l][pk,j] for l in MAP}
   matches={l:(p[0]==shape) and set(p[1])==set(erows) for l,p in other.items()}
   for l,p in other.items():
    if not matches[l]:
     for (rid,col),(v,slot,ptr,controls) in p[1].items():
      separate.append((f,pk,j,p[0][0],l,rid,col,slot,ptr,v,controls,'TABLE_SHAPE_UNALIGNED'))
   for (rid,col),e in erows.items():
    v,slot,ptr,controls=e
    row=[f,pk,j,shape[0],rid,col,trans.get((f,pk,j),{}).get(ptr,v)]
    for l in MAP:
     if not matches[l]:row.extend(('','','','','UNALIGNED_TABLE'))
     else:
      a,b,q,z=other[l][1][rid,col];row.extend((a,b,q,z,'EMPTY' if not a else 'TEXT'))
    aligned.append(row)
 assert seen==expected
 header=['SOURCE_FAMILY','PACK','TABLE','NAME','NATIVE_ROW_ID','COLUMN','TR_EFFECTIVE']
 for l in MAP:header.extend((l,l+'_SLOT',l+'_POINTER',l+'_CONTROLS',l+'_STATE'))
 print('DIL HATA 0',len(aligned),'EN native row/column identity records',len(separate),'unaligned source-only fields',len(meta),'archives; encryption exact')
 return {'dil_karsilastirma_bdat.csv':csvbytes(header,aligned),'dil_bdat_kaynak_corpus.csv':csvbytes(['SOURCE_FAMILY','PACK','TABLE','NAME','LOCALE','NATIVE_ROW_ID','COLUMN','SLOT','POINTER','TEXT','CONTROLS','STATE'],separate),'dil_bdat_kaynaklari.json':(json.dumps(dict(game='SX4E01',scope='BDAT only, script source comparison separate',source_archives=meta),ensure_ascii=False,indent=2)+'\n').encode('utf8')}
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
 for name,data in export().items():
  dest=ROOT/'ceviri'/name
  if a.check:
   if dest.suffix=='.csv':assert list(csv.reader(io.StringIO(dest.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf8'),newline='')))
   else:assert json.loads(dest.read_bytes())==json.loads(data)
  else:dest.write_bytes(data)
if __name__=='__main__':main()
