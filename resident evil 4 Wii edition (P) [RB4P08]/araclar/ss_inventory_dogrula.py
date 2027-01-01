"""Reconstruct exact selected whole-member pixels independently; all other DAT validation remains strict."""
import csv,hashlib,struct,xml.etree.ElementTree as ET
from pathlib import Path
import ss_raster as S
TARGETS={('ss_cmmn.dat',2):12,('ss_item.dat',1):2}

def sha(x):return hashlib.sha256(x).hexdigest()
def read_rows(root):
 rr=list(csv.DictReader((root/'ceviri/ss_inventory.csv').open(encoding='utf-8-sig',newline='')));assert len(rr)==14 and set((r['file'],int(r['member'])) for r in rr)==set(TARGETS);return rr

def location(b,member,r):
 n=int.from_bytes(b[:4],'big');a=struct.unpack_from('>'+str(n)+'I',b,16);assert member<n
 base=a[member];end=a[member+1] if member+1<n else len(b);o=base+int(r['tpl_offset'],16)
 assert b[o:o+12]==bytes.fromhex('0020af30000000010000000c');hptr=o+int.from_bytes(b[o+12:o+16],'big');h,w,fmt,rel=struct.unpack_from('>HHII',b,hptr);assert fmt==8
 p=o+rel;size=((w+7)//8)*((h+7)//8)*32;assert p+size<=end and (w,h,fmt,size)==tuple(int(r[k]) for k in ('w','h','fmt','length')) and sha(b[o:p])==r['header_sha256']
 return base,end,o,p,size

def verify_member(src,dst,name,i,root):
 rr=[r for r in read_rows(root) if r['file']==name and int(r['member'])==i];assert len(rr)==TARGETS[name,i]
 expected=None;spans=[];changed=0;payload=0
 for r in rr:
  assert sha(src)==r['source_sha256'] and r['EN']!=r['TR'] and r['TR'];a,b,o,p,z=location(src,i,r);c,d,no,np,nz=location(dst,i,r)
  assert p==int(r['absolute']) and z==nz and b-a==d-c and (o-a,p-a)==(no-c,np-c) and sha(src[p:p+z])==r['payload_sha256'] and src[o:p]==dst[no:np]
  t=S.parse(src,i,int(r['tpl_offset'],16));new=dst[np:np+z];assert new==S.render(t,r['TR'],r['style']) and new!=t['payload'];oldix=S.indices(t);newix=S.indices(dict(t,payload=new));assert all(oldix[y*t['pw']+x]==newix[y*t['pw']+x] for y in range(t['ph']) for x in range(t['pw']) if x>=t['w'] or y>=t['h'])
  assert S.image(dict(t,payload=new)).getchannel('A').getbbox()
  if expected is None:expected=bytearray(src[a:b])
  start=p-a;end=start+z;spans.append((start,end));expected[start:end]=new;changed+=sum(x!=y for x,y in zip(src[p:p+z],new));payload+=z
 assert expected is not None and bytes(expected)==dst[c:d]
 for u,v in zip(sorted(spans),sorted(spans)[1:]):assert u[1]<=v[0]
 print('Inventory HATA 0',name,i,len(rr),'labels, exact all other member bytes',payload,'payload',changed,'changed')
 return True

def verify_xml(Y):
 nodes=list(ET.parse(Y.YAMA.parent/(Y.ID6+'.xml')).iter('file'))
 for name,_ in TARGETS:
  matches=[n for n in nodes if n.get('disc')=='/SS/eng/'+name];assert len(matches)==1 and matches[0].get('offset') is None
