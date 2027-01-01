"""Independent LZ11, FST, U8 and TPL native source checks."""
import csv,struct,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/S72E01/native_ui'
PATH='files/lyt/strap/Main.US_ENG.arc.cmp'
def sha(b):return hashlib.sha256(b).hexdigest()
def lz(b):
 assert b[0]==17
 size=int.from_bytes(b[1:4],'little');out=bytearray();p=4
 while len(out)<size:
  mask=b[p];p+=1
  for bit in (128,64,32,16,8,4,2,1):
   if len(out)==size:break
   if not mask&bit:out.append(b[p]);p+=1;continue
   high=b[p]>>4
   if high>=2:n=high+1;k=2
   elif high==0:n=((b[p]&15)<<4|b[p+1]>>4)+17;k=3
   else:n=((b[p]&15)<<12|b[p+1]<<4|b[p+2]>>4)+273;k=4
   d=((b[p+k-2]&15)<<8|b[p+k-1])+1;p+=k;assert d<=len(out) and len(out)+n<=size
   q=out[-d:];out.extend((q*((n+d-1)//d))[:n])
 assert not any(b[p:]);return bytes(out)
def verify(O):
 from native_home_dogrula import unpack
 z=(SOURCE/PATH).read_bytes();target=(O/PATH).read_bytes()
 assert sha(z)=='ed42a1f334073a57dadd15de00bb52a84865656c7875379bd2561d7f33d821ef'
 fst=(SOURCE/'sys/fst.bin').read_bytes();assert unpack(fst,True)[PATH[6:]]==len(z)
 a,b=lz(z),lz(target);assert len(a)==len(b) and sha(a)=='07ffe6ec0addef624daef2d7db605633104d6435534a1521c22b5c081004b4e9'
 x,y=unpack(a),unpack(b);assert x.keys()==y.keys()
 spec=list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8',newline='')))
 found=set();blocks=pixels=0
 before=bytearray(b)
 for name,aa in x.items():
  bb=y[name];short=name.rsplit('/',1)[-1];rs=[r for r in spec if r['member']==short]
  if not rs:assert aa==bb;continue
  found.add(short);assert aa!=bb and len(aa)==len(bb) and all(sha(aa)==r['sha'] for r in rs)
  h,w,fmt,off=struct.unpack_from('>HHII',aa,20);assert aa[:off]==bb[:off]
  if fmt==14:
   assert len(aa)-off==w*h//2
   rr=[tuple(int(r[k]) for k in ('x0','y0','x1','y1')) for r in rs]
   changed=[0]*len(rr)
   for i in range((len(aa)-off)//8):
    macro,j=divmod(i,4);my,mx=divmod(macro,w//8);x0=mx*8+(j%2)*4;y0=my*8+(j//2)*4
    p=off+i*8
    if aa[p:p+8]==bb[p:p+8]:continue
    hit=[j for j,(l,t,r,d) in enumerate(rr) if l<=x0 and x0+4<=r and t<=y0 and y0+4<=d]
    assert len(hit)==1;changed[hit[0]]+=1;blocks+=1
   assert all(changed)
  elif fmt==2:
   assert len(aa)-off==w*h and w==512 and h==64 and len(rs)==1
   pixels+=sum(u!=v for u,v in zip(aa[off:],bb[off:]));assert pixels and any(v>>4 for v in bb[off:])
  else:raise ValueError(fmt)
  # Native member's offsets and all bytes outside the four payloads remain exact.
  offset=b.find(bb);assert offset>=0 and b.find(bb,offset+1)<0 and a[offset:offset+len(aa)]==aa;before[offset:offset+len(aa)]=aa
 assert bytes(before)==a and found=={r['member'] for r in spec}
 print(f'STRAP HATA 0; {len(found)} images, {len(spec)} regions, {blocks} CMPR blocks, {pixels} IA4 pixels, {len(x)-len(found)} exact U8 members; {len(target)} B')
 return 1
