"""Independent source-to-patch structural and CMPR rectangle proof."""
import csv,json,hashlib,struct,zlib,xml.etree.ElementTree as ET
from avatar_codec import GAME,SOURCE
ROOT=GAME/'yama/riivolution';ID='RV9P78'
BASE=json.loads((GAME/'araclar/strap_baseline.json').read_text(encoding='utf8'))
def sig(d):return [len(d),hashlib.sha256(d).hexdigest()]
def rel(n,s):return f'{ID}/files/Data/{n}_{s}.bin'
def parse(d):
 magic,v,base,hs,ts,n=struct.unpack_from('>4s5I',d);assert (magic,v,base,ts)==(b'pack',2,2048,24*n)
 out={}
 for i in range(n):
  at=base+24*i;off,raw,c,k,tm,codec=struct.unpack_from('>5I4s',d,at);pos=base+ts+k;name=d[pos:d.index(0,pos)].decode('ascii')
  assert name not in out and off%2048==0 and off+c<=len(d)
  out[name]=(at,off,raw,c,k,tm,codec)
 return out
def payload(d,r):
 at,off,raw,c,k,tm,codec=r;b=d[off:off+c]
 if codec==b'zlib':b=zlib.decompress(b)
 assert len(b)==raw
 return b
def validate(recover=False):
 orig=ET.fromstring(bytes.fromhex(BASE['xml']));new=ET.parse(ROOT/(ID+'.xml')).getroot()
 oa={x.get('external'):dict(x.attrib) for x in orig.findall('./patch/file')};na={x.get('external'):dict(x.attrib) for x in new.findall('./patch/file')}
 assert len(oa)==63 and len(na)==65
 assert set(na)-set(oa)=={rel('boot','index'),rel('boot','append')}
 for k,a in oa.items():
  b=dict(na[k])
  if k in (rel('boot_en_normal','append'),rel('boot_en_wide','append')):b['length']=a['length']
  assert a==b
 for tag in ('id','options'):assert ET.tostring(orig.find(tag))==ET.tostring(new.find(tag))
 files={x.relative_to(ROOT).as_posix() for x in (ROOT/ID/'files').rglob('*') if x.is_file()}
 assert files==set(na)
 rs={}
 for r in csv.DictReader((GAME/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')):
  box=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));assert r['TR'] and r['TR']!=r['EN'] and all(v%8==0 for v in box)
  rs.setdefault(r['member'],[]).append((r['source_sha'],box))
 assert len(rs)==4 and all(len(v)==2 for v in rs.values())
 touched=set();recovered={};unique={};blocks=0
 for n,sh in BASE['sources'].items():
  d=(SOURCE/'Data'/f'{n}.pak').read_bytes();assert sig(d)==sh
  h=(ROOT/rel(n,'index')).read_bytes();a=(ROOT/rel(n,'append')).read_bytes()
  for label,blob,off,res in [('index',h,0,'false'),('append',a,len(d),'true')]:
   k=rel(n,label);x=na[k];assert x['disc']==f'/Data/{n}.pak' and int(x['offset'],0)==off and int(x['length'],0)==len(blob) and x['resize']==res;touched.add(k)
  oldh=bytearray(h);src=parse(d);assert len(h)==min(r[1] for r in src.values())
  prevlen=0 if n=='boot' else BASE['files'][rel(n,'append')][0]
  olda=a[:prevlen]
  for name in rs:
   r=src[name];oldh[r[0]:r[0]+12]=d[r[0]:r[0]+12]
  if n=='boot':assert oldh==d[:len(h)]
  else:
   assert sig(oldh)==BASE['files'][rel(n,'index')] and sig(olda)==BASE['files'][rel(n,'append')]
   recovered[f'/Data/{n}.pak']=[(0,bytes(oldh),'false'),(len(d),olda,'true')]
  old=bytes(oldh)+d[len(h):]+olda;final=h+d[len(h):]+a
  before,after=parse(old),parse(final);assert before.keys()==after.keys()
  ranges=[]
  for name,x in before.items():
   y=after[name]
   if name not in rs:assert x==y and old[x[1]:x[1]+x[3]]==final[y[1]:y[1]+y[3]];continue
   assert x==src[name] and x[0]==y[0] and x[4:]==y[4:] and y[1]>=len(d)+prevlen and y[1]%2048==0
   ranges.append((y[1],y[1]+y[3]));u,v=payload(old,x),payload(final,y)
   assert len(u)==len(v)==262224 and u[:80]==v[:80] and u!=v
   assert all(hashlib.sha256(u).hexdigest()==hh for hh,b in rs[name])
   if name in unique:assert unique[name]==sig(v)
   else:unique[name]=sig(v)
   counts=[0,0]
   for j in range(8192):
    xx=(j%128)*8;yy=(j//128)*8;s=80+j*32
    if u[s:s+32]==v[s:s+32]:continue
    allowed=[i for i,(_,b) in enumerate(rs[name]) if b[0]<=xx<b[2] and b[1]<=yy<b[3]]
    assert len(allowed)==1,(name,xx,yy);counts[allowed[0]]+=1
   assert all(counts);blocks+=sum(counts)
  assert len(ranges)==4
  pos=len(d)+prevlen
  for lo,hi in sorted(ranges):
   assert lo==(pos+2047)//2048*2048 and not any(final[pos:lo]);pos=hi
  assert len(final)==(pos+2047)//2048*2048 and not any(final[pos:])
 for k,v in BASE['files'].items():
  if k not in touched:assert sig((ROOT/k).read_bytes())==v,k
 assert len(unique)==4
 print(f'HATA 0; 4 unique / 12 physical CMPR, 8 text areas, {blocks} changed macroblocks; previous 63 parts recovered exactly; 65 parts / {sum((ROOT/k).stat().st_size for k in files)} bytes')
 return recovered
if __name__=='__main__':validate()
