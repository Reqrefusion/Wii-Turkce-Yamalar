#!/usr/bin/env python3
"""Read only named LOC8 banks from local UbiArt Wii IPKs; lossless locale corpus."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct
TOK=re.compile(r"\[[^\]]*\]|\{[^}]*\}|%[-+0-9.#]*[A-Za-z%]|#(?:NOA|NED)#|\r\n|[\r\n\t]")
NAMES={'english':'EN','french':'FR','german':'DE','italian':'IT','spanish':'ES','dutch':'NL','danish':'DA','norwegian':'NO','swedish':'SV','finnish':'FI','portuguese':'PT','portuguese_br':'PTBR','dev_reference':'DEV_REFERENCE'}
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(h,r):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(h);w.writerows(r);return b.getvalue().encode('utf8')
def banks(src):
 with src.open('rb') as f:
  h=f.read(48);magic,ver,plat,base,count=struct.unpack_from('>5I',h);assert magic==0x50EC12BA
  b=h+f.read(base-48);i=48;records=[]
  for _ in range(count):
   flag,sz,zs,ts,off=struct.unpack_from('>IIIQQ',b,i);i+=28
   if flag==2:i+=8
   n=struct.unpack_from('>I',b,i)[0];i+=4;a=b[i:i+n].decode('utf8');i+=n
   n=struct.unpack_from('>I',b,i)[0];i+=4;c=b[i:i+n].decode('utf8');i+=n+8
   for name,folder in ((a,c),(c,a)):
    m=re.fullmatch(r'localisation\.itf_language_([a-z_]+)\.loc8',name)
    if m:
     assert folder.strip('/')=='enginedata/localisation' and not zs,(name,folder,zs)
     records.append((m[1],folder.strip('/')+'/'+name,sz,base+off))
  assert i==base
  for locale,member,sz,off in records:
   f.seek(off);raw=f.read(sz);assert len(raw)==sz
   yield locale,member,raw,off
def records(raw,locale):
 nl,unk,n=struct.unpack_from('>III',raw);p=12;assert nl==1
 out={};phys=[];rebuilt=bytearray(raw[:12])
 for row in range(n):
  a=p;key,size=struct.unpack_from('>II',raw,p);p+=8
  assert p+size<=len(raw) and key not in out
  text=raw[p:p+size];v=text.decode('utf8');assert v.encode('utf8')==text
  state='TEXT' if size else 'EMPTY';out[key]=(v,state,str(row))
  phys.append((locale,row,key,a,p,size,state,v,json.dumps([[len(v[:m.start()].encode('utf8')),m.group()] for m in TOK.finditer(v)],ensure_ascii=False),sha(text)))
  rebuilt+=struct.pack('>II',key,size)+text;p+=size
 tail=raw[p:];rebuilt+=tail;assert rebuilt==raw
 return out,phys,dict(header_hex=raw[:12].hex(),tail_offset=p,tail_hex=tail.hex(),record_count=n,sha256=sha(raw))
def export(root,game):
 source=Path.home()/'AppData/Local/Temp/opencode/wii'/game/'kaynak/DATA/files'
 ipks=[x for x in source.iterdir() if x.name.lower() in ('bundle_wii.ipk','bundlelogic_wii.ipk')];assert len(ipks)==2
 by={};phys=[];manifest=[]
 for src in sorted(ipks):
  for name,path,raw,off in banks(src):
   locale=NAMES[name];assert locale not in by
   values,rows,info=records(raw,locale);by[locale]=values;phys+=rows
   manifest.append(dict(locale=locale,kind='auxiliary_reference' if locale=='DEV_REFERENCE' else 'source_locale',archive='/files/'+src.name,member=path,absolute_offset=off,**info))
 assert 'EN' in by and len(by)==12
 canon={int(r['ID'],0):r for r in csv.DictReader((root/'ceviri/localisation.csv').open(encoding='utf-8-sig',newline=''))}
 assert set(canon)==set(by['EN'])
 keys=sorted(set().union(*(set(v) for v in by.values())))
 langs=['EN']+sorted(set(by)-{'EN','DEV_REFERENCE'})+['DEV_REFERENCE']
 header=['ID','TR','TR_STATE']
 for l in langs:header.extend((l,l+'_STATE',l+'_INDEX'))
 rows=[]
 for k in keys:
  tr=canon.get(k)
  if tr:assert tr['EN']==by['EN'][k][0]
  r=[k,tr['TR'] if tr else '','CANONICAL' if tr else 'NO_CANONICAL']
  for l in langs:r.extend(by[l].get(k,('','MISSING','')))
  rows.append(r)
 print('DIL HATA 0',game,len(keys),'native IDs',len(phys),'physical records',len(by)-1,'actual named languages + 1 auxiliary reference; all LOC8 bytes exact')
 return {'dil_karsilastirma.csv':csvbytes(header,rows),'dil_karsilastirma_fiziksel.csv':csvbytes(['LOCALE','ROW','ID','RECORD_OFFSET','TEXT_OFFSET','BYTE_LENGTH','STATE','TEXT','CONTROLS_UTF8','SHA256'],phys),'dil_kaynaklari.json':(json.dumps(dict(game=game,sources=manifest,notes='UTF8 TEXT field + exact u32 ID/length, bank header and tail reconstruct source; auxiliary DEV_REFERENCE is not a locale.'),ensure_ascii=False,indent=2)+'\n').encode('utf8')}
def main(root,game):
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
 for name,data in export(root,game).items():
  dest=root/'ceviri'/name
  if args.check:
   if dest.suffix=='.csv':assert list(csv.reader(io.StringIO(dest.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf8'),newline=''))),name
   else:assert json.loads(dest.read_bytes())==json.loads(data)
  else:dest.write_bytes(data)
