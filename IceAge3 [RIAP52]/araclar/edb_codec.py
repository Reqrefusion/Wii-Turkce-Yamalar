import struct,csv,re,collections,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/RIAP52/kaynak/files'
TEXT_OFF=469331968
TEXT_SIZE=0x18cdc0
FONT_OFF=156045312
FONT_SIZE=0xd0ea0
LANGS=(0x0801,0x0803)
CTR=re.compile(r'\([^()]{1,22}\)|%(?:\d+\$)?[-+#0]*\d*(?:\.\d+)?[A-Za-z%]|\\+[nrt]|[\r\n\t]|[\ue000-\uf8ff]')
def u32(d,o):return struct.unpack_from('>I',d,o)[0]
def source(off,size):
 p=S/'Filelist.000'
 if p.exists():
  with p.open('rb') as f:f.seek(off);d=f.read(size)
 else:
  d=(S.parent/'parts'/f'{off:08x}_{size:08x}.bin').read_bytes()
 assert len(d)==size
 return d
def sections(d):
 count,_,rel=struct.unpack_from('>hhi',d,0x40);start=0x44+rel
 arr=[struct.unpack_from('>4I',d,start+i*16) for i in range(count)]
 assert arr[0][0]==0x08000000 and arr[-1][2]==len(d)
 assert all(a[2]==b[1] for a,b in zip(arr,arr[1:]))
 assert all(u32(d,s)==e and z==0 for _,s,e,z in arr)
 return start,arr
def sec_items(d,s,e):
 n=u32(d,s+20);end=s+24+16*n;items=[]
 for i in range(n):
  p=s+24+i*16;h,r,t,tag=struct.unpack_from('>IiiI',d,p);a=p+4+r;b=p+8+t
  assert end<=a<b<=e and a%4==0 and b%4==0
  q=a
  while q+1<b and d[q:q+2]!=b'\0\0':q+=2
  assert q+1<b and not any(d[q:b])
  items.append((h,d[a:q].decode('utf-16be'),tag))
  end=b
 assert not any(d[end:e])
 return items
def rows(d):
 out=collections.OrderedDict()
 for h,s,e,z in sections(d)[1]:
  if h>>16 in LANGS:
   for k,stri,tag in sec_items(d,s,e):
    row=out.setdefault(stri,{'sec':f'{h:08x}','key':f'{k:08x}','occ':0,'EN':stri,'TR':''})
    row['occ']+=1
 return [{'id':i,**r} for i,r in enumerate(out.values())]
def export():
 r=rows(source(TEXT_OFF,TEXT_SIZE));folder=ROOT/'ceviri';folder.mkdir(exist_ok=True)
 p=folder/'metin.csv';assert not p.exists()
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=r[0]);w.writeheader();w.writerows(r)
 print(len(r),sum(x['occ'] for x in r),len(set(x['EN'] for x in r)))
if __name__=='__main__':export()

