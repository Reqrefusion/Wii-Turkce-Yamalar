from pathlib import Path
import csv,re,struct
from ssf_codec import ROOT,S,CTRL
D=S.parent/'mk7.dol'
def source(d):
 offsets=struct.unpack_from('>18I',d,0)
 addrs=struct.unpack_from('>18I',d,0x48)
 sizes=struct.unpack_from('>18I',d,0x90)
 def offset(a):
  return next(o+a-b for o,b,n in zip(offsets,addrs,sizes) if n and b<=a<b+n)
 groups=list(struct.iter_unpack('>6I',d[0x4c67e8:0x4c7058]))
 other=set(a for g in groups for a in g[1:5])
 seen={}
 for i,g in enumerate(groups):
  for j in (0,5):
   a=g[j]
   if a in other or a in seen:continue
   try:o=offset(a); raw=d[o:d.index(0,o)];s=raw.decode('cp1252')
   except (StopIteration,ValueError,UnicodeError):continue
   if not s:continue
   refs={m.start() for m in re.finditer(re.escape(struct.pack('>I',a)),d)}
   expected={0x4c67e8+k*24+h*4 for k,group in enumerate(groups) for h in (0,5) if group[h]==a}
   assert refs==expected,(s,refs,expected)
   seen[a]=(o,len(raw),s)
 return [{'id':i,'address':a,'offset':o,'max':n,'EN':s,'TR':s} for i,(a,(o,n,s)) in enumerate(seen.items())]
def read(d):
 rows=source(d)
 with (ROOT/'ceviri/dol.csv').open(encoding='utf-8',newline='') as f:r=list(csv.DictReader(f))
 assert len(r)==len(rows)
 for a,b in zip(rows,r):
  assert all(str(a[k])==b[k] for k in a if k!='TR')
  assert CTRL.findall(a['EN'])==CTRL.findall(b['TR'])
  assert len(b['TR'].encode('cp1254'))<=a['max']
 return r
def patch(d):
 out=bytearray(d)
 for r in read(d):
  o=int(r['offset']);n=int(r['max']);s=r['TR'].encode('cp1254')
  out[o:o+n]=s.ljust(n,b'\0')
 return bytes(out)
def verify(old,new):
 rows=read(old);assert len(old)==len(new);copy=bytearray(new)
 for r in rows:
  o=int(r['offset']);n=int(r['max'])
  assert new[o:o+n]==r['TR'].encode('cp1254').ljust(n,b'\0')
  copy[o:o+n]=old[o:o+n]
 assert bytes(copy)==old
 return len(rows)
if __name__=='__main__':
 d=D.read_bytes()
 for r in source(d):print(r['id'],r['max'],repr(r['EN']))

