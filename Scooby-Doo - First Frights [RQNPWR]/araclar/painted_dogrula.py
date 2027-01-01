"""Read-only verification of English native painted labels; all other bytes exact."""
import csv,hashlib,struct
import numpy as np

def decode(raw,w,h):
 image=np.zeros((h,w,4),dtype=np.uint8)
 for y in range(0,h,8):
  for x in range(0,w,8):
   macro=((y//8)*(w//8)+x//8)*32
   for k in range(4):
    q=raw[macro+8*k:macro+8*k+8];a,b,z=struct.unpack('>HHI',q)
    def col(v):return np.array((int(v>>11&31)*255//31,int(v>>5&63)*255//63,int(v&31)*255//31,255))
    A,B=col(a),col(b);palette=[A,B,(2*A+B)//3,(A+2*B)//3] if a>b else [A,B,(A+B)//2,np.zeros(4,dtype=int)]
    yy=y+4*(k//2);xx=x+4*(k%2)
    for j in range(16):image[yy+j//4,xx+j%4]=palette[z>>(30-2*j)&3]
 return image

def resources(raw):
 p=0;members={};name=None
 while p<len(raw):
  n,tag=struct.unpack_from('<II',raw,p);e=p+8+n;assert e<=len(raw)
  q=raw[p+8:e]
  if tag==0x40071:
   kind,name=q[10:].split(b'\0')[:2]
   if kind==b'RenderTextureSet':members[name]=[]
   else:name=None
  elif tag==0x40072:name=None
  elif name is not None:members[name].append((tag,p+8,q))
  p=e
 assert p==len(raw)
 return members

def verify_graphics(root,index,b,c):
 assert len(b)==len(c)
 rows=[r for r in csv.DictReader((root/'ceviri/painted_labels.csv').open(encoding='utf8')) if int(r['chunk'])==index]
 assert rows
 rr=resources(b);ss=resources(c);assert rr.keys()==ss.keys() and len(rr)==1
 a=next(iter(rr.values()));d=next(iter(ss.values()));assert [x[:2] for x in a]==[x[:2] for x in d]
 meta=a[0][2];data=a[2][2];position=a[2][1];assert a[2][0]==0x201035 and d[2][0]==0x201035
 count=struct.unpack_from('>H',meta,4)[0];base=struct.unpack_from('<I',meta,8)[0]
 authorized=np.zeros(len(b),bool);changed=0;checked=0
 for j in sorted({int(r['texture']) for r in rows}):
  assert j<count
  off=base+92*j;w,h=struct.unpack_from('>HH',meta,off+52);assert struct.unpack_from('>H',meta,off+64)[0]==14
  start=position+struct.unpack_from('>I',meta,off+72)[0]
  local=[r for r in rows if int(r['texture'])==j];levels=3 if local[0]['style']=='name' else 1
  for lv in range(levels):
   W,H=w>>lv,h>>lv;L=W*H//2;old=b[start:start+L];new=c[start:start+L];oldpx=decode(old,W,H);newpx=decode(new,W,H);mask=np.zeros((H,W),bool)
   scale=2**lv
   for r in local:
    x,y,X,Y=map(lambda k:int(r[k]),('x','y','X','Y'));x//=scale;X//=scale;y=(y+scale//2)//scale;Y=(Y+scale//2)//scale
    assert not mask[y:Y,x:X].any();mask[y:Y,x:X]=True
    o=oldpx[y:Y,x:X];n=newpx[y:Y,x:X]
    if lv==0:
     assert hashlib.sha256(o.tobytes()).hexdigest()==r['source_sha256']
     if r['style']=='name':assert (n[:,:,3]>0).any() and (n[:,:,3]==0).any()
     else:assert (n[:,:,3]==255).all() and (n[:,:,:3].min(2)<220).any()
     checked+=1
    assert not np.array_equal(o,n),(index,r['EN'],lv)
   assert np.array_equal(oldpx[~mask],newpx[~mask]),(index,lv,'outside pixels')
   for y in range(0,H,4):
    for x in range(0,W,4):
     at=((y//8)*(W//8)+x//8)*32+((y%8)//4*2+x%8//4)*8
     if old[at:at+8]!=new[at:at+8]:
      assert mask[y:y+4,x:x+4].any();authorized[start+at:start+at+8]=True;changed+=1
   start+=L
 diff=np.frombuffer(b,dtype=np.uint8)!=np.frombuffer(c,dtype=np.uint8);assert diff.any() and not(diff&~authorized).any()
 assert checked==len(rows)
 print(f'PAINTED HATA 0: chunk {index}; {checked} native text regions; {changed} changed CMPR blocks; all non-target pixels, texture metadata, lower mip bytes and nontexture resources exact.')
 return checked
