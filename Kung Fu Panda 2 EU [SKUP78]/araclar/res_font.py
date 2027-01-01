"""Native RES font range table, palette-indexed CI4 atlas in inverted Y coordinates."""
import struct,hashlib
import numpy as np
from PIL import Image,ImageDraw
TR='ÇĞİÖŞÜçğıöşü'
def sha(b):return hashlib.sha256(b).hexdigest()
def parse_res(b):
 base,stop,dr=struct.unpack_from('>III',b,12);n,align=struct.unpack_from('>II',b,dr)
 assert n==6 and base==96 and dr%32==0 and dr==struct.unpack_from('>I',b,44)[0]
 items=[]
 for i in range(n):
  p=dr+8+24*i;tag=b[p:p+4];off,l,a,rel,c=struct.unpack_from('>5I',b,p+4);items.append((tag,off,l,a,rel,c,b[base+off:base+off+l]))
 assert base+stop==base+items[-1][1]+items[-1][2]
 return base,dr,items
def glyphs(q):
 n=struct.unpack_from('>I',q,24)[0];result={};end=32+12*n
 for i in range(n):
  o=32+12*i;cp,pad,ct,rel=struct.unpack_from('>HHII',q,o);pos=o+8+rel;assert pad==0 and pos==end
  for j in range(ct):result[cp+j]=q[pos+32*j:pos+32*(j+1)]
  end=pos+ct*32
 assert end==len(q)
 return result
def box(g):
 u,v,U,V=struct.unpack_from('>4f',g)
 return round(u*256),round((1-V)*256),round(U*256),round((1-v)*256)
def decode(q):
 raw=np.frombuffer(q[96:],dtype='uint8');assert len(raw)==32768
 v=np.stack((raw>>4,raw&15),axis=-1).reshape(32,32,8,8).transpose(0,2,1,3).reshape(256,256)[::-1].copy()
 assert v.max() in (1,5)
 return v
def encode(q,v):
 a=v[::-1].reshape(32,8,32,8).transpose(0,2,1,3).reshape(-1,2)
 return q[:96]+((a[:,0]<<4)|a[:,1]).astype('uint8').tobytes()
def build_font(q,s):
 m=glyphs(q);v=decode(s);old=v.copy();x=2;y=232;new={}
 def image(c):
  X,Y,Z,W=box(m[ord(c)]);return old[Y:W,X:Z].copy()
 for c,b in zip('ĞİŞğış','GISgis'):
  assert ord(c) not in m
  from native_varliklar import bitmap
  g=m[ord(b)];im,record=bitmap(q,s,c);h,w=im.shape
  assert record['donor_record_hex']==g.hex() and record['box']==[x,y,x+w,y+h]
  assert np.any(im) and not np.array_equal(im,image(b)) and y+h<=256 and not np.any(v[y:y+h,x:x+w]);v[y:y+h,x:x+w]=im
  m[ord(c)]=struct.pack('>4f',x/256,(256-y-h)/256,(x+w)/256,(256-y)/256)+g[16:]
  assert m[ord(c)].hex()==record['native_record_hex']
  new[c]={'box':[x,y,x+w,y+h],'pixels_sha256':sha(im.tobytes()),'base':b};x+=w+2
 ranges=[]
 for cp in sorted(m):
  if ranges and cp==ranges[-1][0]+len(ranges[-1][1]):ranges[-1][1].append(m[cp])
  else:ranges.append((cp,[m[cp]]))
 out=bytearray(q[:32]);struct.pack_into('>I',out,24,len(ranges));pos=32+12*len(ranges)
 for i,(cp,gs) in enumerate(ranges):
  off=32+12*i;out+=struct.pack('>HHII',cp,0,len(gs),pos-(off+8));pos+=len(gs)*32
 out+=b''.join(g for cp,gs in ranges for g in gs)
 assert glyphs(bytes(out))==m
 return bytes(out),encode(s,v),new,v
def patch_res(b,preview=None):
 base,dr,items=parse_res(b);datas=[v[-1] for v in items];proof=[]
 for j in (0,1):
  fi=3+2*j;si=fi-1;datas[fi],datas[si],m,v=build_font(datas[fi],datas[si]);proof.append(m)
  if preview:preview.mkdir(parents=True,exist_ok=True);Image.fromarray(v*51,'L').save(preview/f'resfont_{j}.png')
 offsets=[];pos=0
 for i,d in enumerate(datas):
  pos=(pos+31)//32*32;offsets.append(pos);pos+=len(d)
 stop=pos;newdr=(base+stop+31)//32*32
 # Relocations: index points at fonts, surface names point backwards into unchanged string table.
 idx=bytearray(datas[1])
 for j in (0,1):
  fi=3+2*j;si=fi-1;field=16+12*j;struct.pack_into('>i',idx,field,offsets[fi]-(offsets[1]+field))
  s=bytearray(datas[si]);old=items[si][1];ptr=struct.unpack_from('>i',s,4)[0];struct.pack_into('>i',s,4,old+ptr-offsets[si]);datas[si]=bytes(s)
  f=bytearray(datas[fi]);struct.pack_into('>i',f,0,offsets[si]-offsets[fi]);datas[fi]=bytes(f)
 datas[1]=bytes(idx)
 out=bytearray(b[:base]);struct.pack_into('>III',out,12,base,stop,newdr);struct.pack_into('>I',out,44,newdr)
 for i,d in enumerate(datas):
  out+=b'\0'*(base+offsets[i]-len(out));out+=d
 out+=b'\0'*(newdr-len(out));out+=b[dr:dr+8]
 for i,(tag,off,l,a,rel,c,old) in enumerate(items):out+=tag+struct.pack('>5I',offsets[i],len(datas[i]),a,rel,c)
 out+=b[dr+8+24*len(items):]
 parse_res(bytes(out))
 return bytes(out),proof

def parse_generic(b):
 base,stop,dr=struct.unpack_from('>III',b,12);n,align=struct.unpack_from('>II',b,dr);assert dr==struct.unpack_from('>I',b,44)[0]
 items=[]
 for i in range(n):
  j=dr+8+24*i;tag=b[j:j+4];off,l,a,rel,c=struct.unpack_from('>5I',b,j+4);fixes=struct.unpack_from('>'+'I'*rel,b,j+20+c) if rel else []
  items.append((tag,off,l,a,rel,c,b[base+off:base+off+l],fixes))
 assert stop==items[-1][1]+items[-1][2]
 return base,dr,items
def repack_generic(b,replacements):
 import bisect
 base,dr,items=parse_generic(b);datas=[bytearray(replacements.get(i,v[6])) for i,v in enumerate(items)];starts=[v[1] for v in items];offsets=[];pos=0
 for i,d in enumerate(datas):
  a=items[i][3];pos=(pos+a-1)//a*a;offsets.append(pos);pos+=len(d)
 stop=pos;nd=(base+stop+31)//32*32
 for i,item in enumerate(items):
  for f in item[7]:
   slot=f&~3;kind=f&3;assert kind in (0,2)
   oldaddr=item[1]+slot;delta=struct.unpack_from('>i',item[6],slot)[0];target=oldaddr+delta
   j=bisect.bisect_right(starts,target)-1;assert j>=0 and starts[j]<=target<starts[j]+items[j][2];inside=target-starts[j]
   assert j not in replacements or inside==0
   if i in replacements:assert (slot,item[0]) in ((0,b'font'),(4,b'surf'))
   newaddr=offsets[i]+slot;newtarget=offsets[j]+inside
   struct.pack_into('>i',datas[i],slot,newtarget-newaddr)
 out=bytearray(b[:base]);struct.pack_into('>III',out,12,base,stop,nd);struct.pack_into('>I',out,44,nd)
 for i,d in enumerate(datas):out+=b'\0'*(base+offsets[i]-len(out));out+=d
 out+=b'\0'*(nd-len(out));out+=b[dr:dr+8]
 for i,(tag,off,l,a,rel,c,old,fixes) in enumerate(items):out+=tag+struct.pack('>5I',offsets[i],len(datas[i]),a,rel,c)
 out+=b[dr+8+24*len(items):]
 parse_generic(bytes(out))
 return bytes(out)
def patch_interface(b,preview=None):
 _,_,items=parse_generic(b);assert len(items)==88 and items[3][0]==b'surf' and items[4][0]==b'font'
 f,s,proof,v=build_font(items[4][6],items[3][6])
 if preview:preview.mkdir(exist_ok=True,parents=True);Image.fromarray((v*255).astype('uint8'),'L').save(preview/'interface_font.png')
 return repack_generic(b,{3:s,4:f}),proof
