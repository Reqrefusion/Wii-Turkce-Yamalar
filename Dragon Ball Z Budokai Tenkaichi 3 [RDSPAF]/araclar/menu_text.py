"""Native direct BPE menu/tutorial/name text banks, fixed UTF16LE slots and original metadata."""
import csv,struct,re,collections,hashlib
from pathlib import Path
from bpe_native import blocks,compress
from gfx_boot import pak
CTRL=re.compile(r'<PAD=[^>]*>|[\r\n\t⇒\[\]]')
BANKS={477:[13],478:[9],480:list(range(23))}
def decode(b):return b''.join(r for _,r,_,_ in blocks(b))
def source_records(source):
 out={};meta=collections.OrderedDict()
 with source.open('rb') as f:
  assert f.read(4)==b'AFS\0'
  for m,bankids in BANKS.items():
   f.seek(8+8*m);o,z=struct.unpack('<II',f.read(8));f.seek(o);raw=f.read(z);bank=decode(raw);out[m]=(o,z,raw,bank)
   for s,a,q in pak(bank):
    if s not in bankids:continue
    for j,b,slot in pak(q):
     if not slot:continue
     assert len(slot)%2==0 and slot[:2]==b'\xff\xfe'
     en=slot[2:].decode('utf-16le').rstrip('\0');assert '\0' not in en
     if not en:continue
     limit=len(slot)//2-2;assert len(en.encode('utf-16le'))//2<=limit
     r=meta.setdefault(en,{'id':len(meta),'member':m,'bank':s,'record':j,'count':0,'max_chars':limit,'EN':en,'TR':''})
     r['count']+=1;r['max_chars']=min(r['max_chars'],limit)
 assert len(meta)==1810 and sum(r['count'] for r in meta.values())==1882
 return out,list(meta.values())
def translations(root,meta,reviewed_only=False):
 rows=[]
 for path in sorted((root/'ceviri').glob('menu_text.csv')):
  rows.extend(csv.DictReader(path.open(encoding='utf-8-sig',newline='')))
 assert len(rows)==len(meta)
 for r,v in zip(rows,meta):
  assert all(r[k]==str(x) for k,x in v.items() if k!='TR') and (reviewed_only or r['TR'])
  tr=r['TR'] or v['EN'];assert '\0' not in tr and len(tr.encode('utf-16le'))//2<=int(r['max_chars']) and CTRL.findall(tr)==CTRL.findall(v['EN']),(r['id'],v['EN'],tr)
 return {r['EN']:r['TR'] or r['EN'] for r in rows},sum(bool(r['TR']) for r in rows)
def patch_bank(m,bank,tr):
 out=bytearray(bank);num=changed=0
 for s,a,q in pak(bank):
  if s not in BANKS[m]:continue
  for j,b,slot in pak(q):
   if not slot:continue
   en=slot[2:].decode('utf-16le').rstrip('\0')
   if not en:continue
   num+=1;v=tr[en];encoded=b'\xff\xfe'+v.encode('utf-16le')+b'\0\0';assert len(encoded)<=len(slot)
   if en!=v:changed+=1
   out[a+b:a+b+len(slot)]=encoded.ljust(len(slot),b'\0')
 return bytes(out),num,changed
def prepare(source,root,reviewed_only=False):
 records,meta=source_records(source);tr,reviewed=translations(root,meta,reviewed_only);out={};physical=changed=0
 for m,(o,z,raw,bank) in records.items():
  q,n,c=patch_bank(m,bank,tr);physical+=n;changed+=c
  if not c:continue
  encoded=compress(raw,q);size=max(z,(len(encoded)+15)//16*16)
  pad=(-size)%32
  with source.open('rb') as f:
   f.seek(8+8*(m+1));nxt=struct.unpack('<I',f.read(4))[0];assert o+size+pad<=nxt,(m,len(encoded),z,nxt-o)
   f.seek(o+z);gap=f.read(size+pad-z);assert not any(gap)
  data=encoded.ljust(size,b'\0')+(gap[-pad:] if pad else b'')
  assert len(data)==size+pad
  out[m]=(o,size,data)
 print('MENU TEXT',reviewed,'reviewed',physical,'physical',changed,'changed',sum(k!=v for k,v in tr.items()),'unique changed')
 return out
if __name__=='__main__':
 import argparse
 from afs_text import ROOT,SOURCE
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--reviewed-only',action='store_true');x=p.parse_args();prepare(x.source,ROOT,x.reviewed_only)
