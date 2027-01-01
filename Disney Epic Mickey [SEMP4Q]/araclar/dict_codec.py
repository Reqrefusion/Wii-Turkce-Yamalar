"""Epic Mickey PACK/DICT UTF8 rel-pointer dictionary codec."""
from pathlib import Path
import struct,csv,collections,re,hashlib
ROOT=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/SEMP4Q/kaynak/files'
TARGETS=('packfiles/English_PAL.pak','packfiles/English_NTSC.pak','English_NTSC.pak_wii')
CTRL=re.compile(r'%(?:[0-9]+\$)?[-+0# .\d]*[sdifuxXc%]|[{}\[\]<>|\\~@^$#]|[\r\n\t]|\xa0')
def u(d,o,e='<'):return struct.unpack_from(e+'I',d,o)[0]
def put(d,o,v,e='<'):struct.pack_into(e+'I',d,o,v)
def parse(d,name):
 if d[:4]==b' KAP':
  assert u(d,4,'>')==2 and u(d,32,'>')==1
  start=96;size=u(d,36,'>');fields=(36,40,44);endian='<';align=32
  assert u(d,40,'>')==size
 elif d[:4]==b'PACK':
  assert u(d,4,'>')==1 and u(d,64,'>')==1
  start=32768;size=u(d,68,'>');fields=(68,72,76);endian='>';align=32
  assert u(d,72,'>')==size
 else:raise ValueError(name)
 # Dictionary payload itself is LE on v2 and v1 Wii DCT read in LE despite pack BE.
 endian='<'
 assert u(d,fields[2],'>')==(size+align-1)//align*align
 assert len(d)==start+u(d,fields[2],'>') and not any(d[start+size:])
 a=d[start:start+size];assert a[:4]==b'DICT'
 count=u(a,16);rows=[]
 for i in range(count):
  pos=20+12*i;h,o,m=struct.unpack_from('<III',a,pos)
  if h and o and m==0:
   q=pos+4+o+1;assert a[q-1]==0;qend=a.index(0,q)
   text=a[q:qend].decode('utf8');rows.append((i,h,q,text))
 return start,size,fields,a,rows
def source_rows():
 all={}
 for name in TARGETS:
  p=S/name;rows=parse(p.read_bytes(),name)[4]
  for i,h,q,s in rows:
   r=all.setdefault(s,{'file':name,'index':i,'key':f'{h:08x}','occ':0,'EN':s,'TR':''});r['occ']+=1
 return [{'id':i,**r} for i,r in enumerate(all.values())]
def export():
 folder=ROOT/'ceviri';folder.mkdir(exist_ok=True);rows=source_rows()
 p=folder/'metin.csv';assert not p.exists()
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 print('unique',len(rows),'physical',sum(a['occ'] for a in rows),'empty',sum(not a['EN'] for a in rows))
def translations():
 rows=source_rows();data=[]
 for p in sorted((ROOT/'ceviri').glob('metin.csv')):
  with p.open(encoding='utf-8-sig',newline='') as f:data.extend(csv.DictReader(f))
 assert len(rows)==len(data)
 m={}
 for a,b in zip(rows,data):
  assert all(str(a[k])==b[k] for k in a if k!='TR'),a
  s=b['TR'] or a['EN'];assert CTRL.findall(s)==CTRL.findall(a['EN']),(a,s)
  assert '\x00' not in s;m[a['EN']]=s
 return m,data
def patch(d,name,m):
 start,size,fields,a,rows=parse(d,name);out=bytearray(a);new={}
 for i,h,q,s in rows:
  t=m[s]
  if t==s:continue
  if t not in new:
   new[t]=len(out);out.extend(t.encode('utf8')+b'\0')
  pos=24+12*i;put(out,pos,new[t]-pos-1)
 hdr=bytearray(d[:start]);n=len(out);al=(n+31)//32*32
 for p,v in zip(fields,(n,n,al)):put(hdr,p,v,'>')
 out.extend(b'\0'*(al-n))
 return bytes(hdr)+out
if __name__=='__main__':export()

