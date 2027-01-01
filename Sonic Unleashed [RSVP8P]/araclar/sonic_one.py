"""Sonic Unleashed native ONZ (LZ11), ONE, FCO, FTE and GVR codecs."""
import struct,math,collections
from pathlib import Path
from PIL import Image
B=Path(__file__).resolve().parents[1]
DEFAULT=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RSVP8P\english\DATA\files\one_wii_lUS')
def align(n,a):return (n+a-1)//a*a
def be(b,o,n=4):return int.from_bytes(b[o:o+n],'big')
def lz11dec(b):
 assert b[0]==17
 n=int.from_bytes(b[1:4],'little');i=4
 if n==0:n=int.from_bytes(b[4:8],'little');i=8
 out=bytearray()
 while len(out)<n:
  flag=b[i];i+=1
  for k in range(7,-1,-1):
   if len(out)>=n:break
   if not flag>>k&1:out.append(b[i]);i+=1;continue
   a=b[i];i+=1;c=a>>4
   if c==0:x=b[i];y=b[i+1];i+=2;l=((a&15)<<4|x>>4)+0x11;d=((x&15)<<8|y)+1
   elif c==1:x,y,z=b[i:i+3];i+=3;l=((a&15)<<12|x<<4|y>>4)+0x111;d=((y&15)<<8|z)+1
   else:x=b[i];i+=1;l=c+1;d=((a&15)<<8|x)+1
   assert 0<d<=len(out) and len(out)+l<=n
   # Reproduce overlapping LZ runs by repeating the existing period.
   prev=out[-d:];out.extend((prev*((l+d-1)//d))[:l])
 assert len(out)==n
 return bytes(out)
def lz11enc(d):
 n=len(d);out=bytearray(b'\x11'+n.to_bytes(3,'little')) if n<0x1000000 else bytearray(b'\x11\0\0\0'+n.to_bytes(4,'little'))
 last={};i=0
 while i<n:
  fi=len(out);out.append(0);flags=0
  for j in range(8):
   if i>=n:break
   best=0;dist=0
   if i+3<=n:
    key=d[i:i+3];p=last.get(key,-100000);dist=i-p
    if 0<dist<=4096:
     lim=min(n-i,0x10110);k=3
     while k<lim and d[i+k]==d[i+k-dist]:k+=1
     best=k
   if best>=3:
    flags|=1<<(7-j);v=dist-1
    if best<=0x10:out.extend(bytes(((best-1)<<4|(v>>8),v&255)))
    elif best<=0x110:
     l=best-0x11;out.extend(bytes((l>>4,(l&15)<<4|(v>>8),v&255)))
    else:
     l=best-0x111;out.extend(bytes((0x10|(l>>12),(l>>4)&255,(l&15)<<4|v>>8,v&255)))
    take=best
   else:out.append(d[i]);take=1
   for k in range(i,min(i+take,n-2)):last[d[k:k+3]]=k
   i+=take
  out[fi]=flags
 assert lz11dec(out)==d
 return bytes(out)
def one(b):
 assert b[:4]==b'one.'
 n=struct.unpack_from('<I',b,4)[0];assert n<10000
 out=[]
 for i in range(n):
  j=8+i*64;name=b[j:j+56].split(b'\0')[0].decode('ascii');o,l=struct.unpack_from('<2I',b,j+56)
  assert o+l<=len(b) and o>=8+n*64
  out.append((name,b[o:o+l]))
 return out
def pack_one(items):
 head=bytearray(b'one.'+struct.pack('<I',len(items))+bytes(64*len(items)));head.extend(bytes((-len(head))%32))
 for i,(name,d) in enumerate(items):
  n=name.encode('ascii');assert len(n)<56
  j=8+i*64;head[j:j+len(n)]=n;struct.pack_into('<2I',head,j+56,len(head),len(d))
  head.extend(d);head.extend(bytes((-len(head))%32))
 return bytes(head)
def fco(b):
 o=0
 def u():
  nonlocal o
  v=be(b,o);o+=4;assert o<=len(b);return v
 def string():
  nonlocal o
  n=u();assert n<256 and o+n<=len(b)
  s=b[o:o+n].decode('ascii');o+=align(n,4);return s
 assert u()==4 and u()==0;n=u()
 groups=[]
 for i in range(n):
  g=string();c=u();assert c<10000;cells=[]
  for j in range(c):
   name=string();ng=u();assert ng<100000 and o+4*ng<len(b)
   ids=[u() for _ in range(ng)];ns=u();assert ns<10000
   st=[[u() for _ in range(4)] for _ in range(ns)]
   # Advanced extra tables are intentionally excluded pending format work.
   x=u();y=u();assert x==y==0,(g,name,x,y)
   cells.append([name,ids,st])
  groups.append([g,cells])
 assert o==len(b),(o,len(b))
 return groups
def pack_fco(groups):
 out=bytearray(struct.pack('>3I',4,0,len(groups)))
 def u(v):out.extend(struct.pack('>I',v))
 def st(s):
  d=s.encode('ascii');u(len(d));out.extend(d);out.extend(b'@'*((-len(d))%4))
 for g,cells in groups:
  st(g);u(len(cells))
  for name,ids,styles in cells:
   st(name);u(len(ids))
   for v in ids:u(v)
   u(len(styles))
   for stl in styles:
    for v in stl:u(v)
   u(0);u(0)
 return bytes(out)
def fte(b):
 assert be(b,0)==4 and be(b,4)==0
 n=be(b,8);o=12;tex=[]
 for _ in range(n):
  l=be(b,o);o+=4;name=b[o:o+l].decode('ascii');o+=align(l,4)
  w,h=struct.unpack_from('>2I',b,o);o+=8;tex.append((name,w,h))
 count=be(b,o);o+=4
 assert o+count*20==len(b)
 rows=[struct.unpack_from('>I4f',b,o+i*20) for i in range(count)]
 assert all(0<=r[0]<n and all(-0.001<=x<=1.001 for x in r[1:]) for r in rows)
 return tex,rows
def pack_fte(tex,rows):
 out=bytearray(struct.pack('>3I',4,0,len(tex)))
 for name,w,h in tex:
  s=name.encode('ascii');out.extend(struct.pack('>I',len(s))+s+b'@'*((-len(s))%4)+struct.pack('>2I',w,h))
 out.extend(struct.pack('>I',len(rows)))
 for r in rows:out.extend(struct.pack('>I4f',*r))
 return bytes(out)
def gvr_alpha(b):
 assert b[:4]==b'GCIX' and b[16:20]==b'GVRT' and b[27]==2
 w,h=struct.unpack_from('>2H',b,28);data=b[32:]
 assert w%8==h%4==0 and len(data)==w*h
 im=Image.new('L',(w,h));pixels=im.load()
 for y in range(h):
  for x in range(w):pixels[x,y]=(data[(y//4*(w//8)+x//8)*32+(y%4)*8+x%8]>>4)*17
 return im
def pack_gvr(im):
 w,h=im.size;assert w%8==h%4==0
 out=bytearray(w*h);pix=im.load()
 for y in range(h):
  for x in range(w):out[(y//4*(w//8)+x//8)*32+(y%4)*8+x%8]=round(pix[x,y]/17)*16+15
 return b'GCIX'+struct.pack('<I',8)+bytes(8)+b'GVRT'+struct.pack('<I',8+len(out))+b'\0\0\0\x02'+struct.pack('>HH',w,h)+out
def walk_sheets(d,prefix=()):
 items=one(d)
 for i,(n,q) in enumerate(items):
  if q[:4]==b'one.':yield from walk_sheets(q,prefix+(n,))
  elif n.endswith('.fco'):
   fn=n[:-4];ft=next((v for k,v in items if k==fn+'.fte'),None)
   if ft is None:continue
   yield prefix,n,q,ft,items
def glyph_images(tex,rows,items):
 lookup={n.lower():d for n,d in items};images=[]
 for name,w,h in tex:
  im=gvr_alpha(lookup[(name+'.gvr').lower()]);assert im.size==(w,h);images.append(im)
 out=[]
 for idx,u0,v0,u1,v1 in rows:
  w,h=images[idx].size
  if v0==v1:out.append(None);continue
  # Texture packer uses fractional horizontal widths; crop to actual ink.
  patch=images[idx].crop((math.floor(u0*w+1e-5),math.floor(v0*h+1e-5),math.ceil(u1*w-1e-5),math.ceil(v1*h-1e-5)))
  box=patch.point(lambda x:255 if x>=51 else 0).getbbox()
  out.append(patch.crop(box) if box else None)
 return out
