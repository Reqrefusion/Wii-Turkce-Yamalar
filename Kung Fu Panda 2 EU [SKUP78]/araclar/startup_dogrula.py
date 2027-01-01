'''Independent Wii startup RES index/CI8 address and text-boundary verifier.'''
import struct,hashlib,csv,collections
import numpy as np
import startup_native as S
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(new,source=S.SOURCE):
 old=source.read_bytes();assert sha(old)==S.SHA and len(new)==len(old)
 base,stop,directory=struct.unpack_from('>III',old,12);assert (base,stop,directory)==struct.unpack_from('>III',new,12)
 n=struct.unpack_from('>I',old,directory)[0];assert n==46 and old[directory:]==new[directory:]
 entries=[struct.unpack_from('>4s5I',old,directory+8+24*i) for i in range(n)]
 assert collections.Counter(r[0] for r in entries)=={b'strg':1,b'indx':1,b'surf':44}
 rr=list(csv.DictReader((S.ROOT/'ceviri/startup.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rr)==12;grp=collections.defaultdict(list)
 for r in rr:grp[int(r['member'])].append(r)
 assert set(grp)==S.MEMBERS
 expected=bytearray(old);changed=0;unique=[];results={}
 for i,(tag,o,l,*_) in enumerate(entries):
  p=base+o;q=p+l;a=old[p:q];b=new[p:q]
  if i not in grp:assert a==b;continue
  assert tag==b'surf' and len(a)==len(b)
  nameptr=p+4+struct.unpack_from('>i',a,4)[0];name=old[nameptr:old.index(b'\0',nameptr)].decode('ascii')
  w,h=struct.unpack_from('>HH',a,16);pad=(w+7)//8*8;pc=struct.unpack_from('>H',a,40)[0];start=l-pad*h
  assert a[:start]==b[:start] and max(a[start:])<pc and max(b[start:])<pc
  rows=grp[i];assert len(rows)==2 and all(r['name']==name and r['source_sha256']==sha(a) and r['EN']!=r['TR'] and r['TR'] for r in rows)
  # Native byte-to-texture coordinate independent of producer reshape/transposition.
  raw=np.frombuffer(a[start:],dtype=np.uint8);out=np.frombuffer(b[start:],dtype=np.uint8);offsets=np.flatnonzero(raw!=out);tile=offsets//32;local=offsets%32
  x=tile%(pad//8)*8+local%8;y=h-1-(tile//(pad//8)*4+local//8)
  seen=np.zeros(len(offsets),dtype=bool);counts=[]
  for r in rows:
   X,Y,XX,YY=tuple(int(r[k]) for k in ('x0','y0','x1','y1'))
   here=(x>=X)&(x<XX)&(y>=Y)&(y<YY);assert not np.any(seen&here) and np.any(here);seen|=here;counts.append(int(here.sum()))
  assert seen.all() and b==S.render(a,rows)
  expected[p:q]=b;changed+=len(offsets);results[i]=(sha(a[start:]),sha(b[start:]),len(offsets))
  print('STARTUP HATA 0',i,name,w,h,counts,'changed indices')
 assert bytes(expected)==new
 for x,y in ((5,12),(19,26)):assert results[x]==results[y]
 assert len(set(grp))==6
 print('STARTUP SUMMARY HATA 0',len(grp),'physical surfaces / 12 ROIs /',changed,'physical changed native pixel indices; all 38 other surfaces and nontexture bytes exact')
 return changed
