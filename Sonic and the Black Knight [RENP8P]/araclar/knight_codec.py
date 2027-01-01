"""Sonic and the Black Knight native big-endian ONE / Sega PRS codecs."""
import struct,math,collections
from pathlib import Path
from PIL import Image
B=Path(__file__).resolve().parents[1]
DEFAULT=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RENP8P\english\DATA\files')
def be(b,o,n=4):return int.from_bytes(b[o:o+n],'big')
def align(n,a):return (n+a-1)//a*a
def prsdec(d,n):
 i=0;flag=bits=0;out=bytearray()
 def byte():
  nonlocal i
  b=d[i];i+=1;return b
 def bit():
  nonlocal flag,bits
  if not bits:flag=byte();bits=8
  v=flag&1;flag>>=1;bits-=1;return v
 while len(out)<n:
  if bit():out.append(byte());continue
  if bit():
   lo=byte();hi=byte();v=lo|(hi<<8)
   if v==0:break
   off=(v>>3)-8192;l=v&7;l=l+2 if l else byte()+1
  else:l=(bit()<<1|bit())+2;off=byte()-256
  assert off<0 and -off<=len(out) and len(out)+l<=n
  for _ in range(l):out.append(out[off])
 assert len(out)==n
 return bytes(out)
def prsenc(d):
 out=bytearray();flagidx=0;bits=8
 def bit(v):
  nonlocal flagidx,bits
  if bits==8:flagidx=len(out);out.append(0);bits=0
  out[flagidx]|=v<<bits;bits+=1
 def byte(v):out.append(v)
 last={};i=0;n=len(d)
 while i<n:
  l=0;dist=0
  if i+2<=n:
   k=d[i:i+2];j=last.get(k,-100000);dist=i-j
   if 0<dist<=8191:
    l=2;mx=min(n-i,256)
    while l<mx and d[i+l]==d[i+l-dist]:l+=1
  if 2<=l<=5 and dist<=256:
   bit(0);bit(0);bit((l-2)>>1);bit((l-2)&1);byte((-dist)&255)
  elif l>=3:
   bit(0);bit(1)
   v=((8192-dist)<<3)|((l-2) if l<=9 else 0)
   byte(v&255);byte(v>>8)
   if l>9:byte(l-1)
  else:bit(1);byte(d[i]);l=1
  for k in range(i,min(i+l,n-1)):last[d[k:k+2]]=k
  i+=l
 bit(0);bit(1);byte(0);byte(0)
 while len(out)%4:out.append(0)
 assert prsdec(out,len(d))==d
 return bytes(out)
def parse_one(d):
 count,off,head,flag=struct.unpack_from('>4I',d);assert off==16 and head==16+48*count and flag==0xffffffff
 out=[]
 for i in range(count):
  o=16+48*i;name=d[o:o+32].split(b'\0')[0].decode('ascii');idx,a,l,n=struct.unpack_from('>4I',d,o+32)
  assert idx==i and a+l<=len(d) and a>=head
  out.append((name,d[a:a+l],n))
 return out
def pack_one(entries):
 header=bytearray(struct.pack('>4I',len(entries),16,16+48*len(entries),0xffffffff)+bytes(48*len(entries)))
 for i,(name,d,n) in enumerate(entries):
  enc=name.encode('ascii');assert len(enc)<32
  o=16+i*48;header[o:o+len(enc)]=enc;struct.pack_into('>4I',header,o+32,i,len(header),len(d),n);header.extend(d)
 return bytes(header)
def parse_text(p):
 entries=parse_one(p.read_bytes());data={name.lower():prsdec(d,n) for name,d,n in entries if name.lower().endswith(('.fco','.fte','.gvr','.evs'))}
 return entries,data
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
def fco_full(b):
 o=0
 def u():
  nonlocal o
  v=be(b,o);o+=4;assert o<=len(b);return v
 def string():
  nonlocal o
  n=u();assert n<256 and o+n<=len(b)
  s=b[o:o+n].decode('ascii');o+=align(n,4);return s
 assert (u(),u())==(4,0)
 groups=[]
 for _ in range(u()):
  g=string();cells=[]
  for _ in range(u()):
   name=string();ids=[u() for _ in range(u())];st=[[u() for _ in range(4)] for _ in range(u())]
   aux=[[u() for _ in range(4)] for _ in range(u())]
   ruby=[]
   for _ in range(u()):
    a,z,count=u(),u(),u();ruby.append([a,z,[u() for _ in range(count)]])
   cells.append([name,ids,st,aux,ruby])
  groups.append([g,cells])
 assert o==len(b),(o,len(b))
 return groups
def pack_full(groups):
 out=bytearray(struct.pack('>3I',4,0,len(groups)))
 def u(v):out.extend(struct.pack('>I',v))
 def st(s):
  z=s.encode('ascii');u(len(z));out.extend(z+b'@'*((-len(z))%4))
 for g,cells in groups:
  st(g);u(len(cells))
  for name,ids,styles,aux,ruby in cells:
   st(name);u(len(ids))
   for i in ids:u(i)
   for table in [styles,aux]:
    u(len(table))
    for row in table:
     for i in row:u(i)
   u(len(ruby))
   for a,z,ids in ruby:
    u(a);u(z);u(len(ids))
    for i in ids:u(i)
 return bytes(out)


def gvr_i4(b):
 assert b[:4]==b'GCIX' and b[16:20]==b'GVRT' and b[27]==0
 w,h=struct.unpack_from('>HH',b,28);d=b[32:]
 assert w%8==h%8==0 and len(d)==w*h//2
 im=Image.new('L',(w,h));pix=im.load()
 for y in range(h):
  for x in range(w):
   v=d[(y//8*(w//8)+x//8)*32+(y%8)*4+(x%8)//2]
   pix[x,y]=(v>>4 if x%2==0 else v&15)*17
 return im
def pack_i4(im):
 w,h=im.size;assert w%8==h%8==0
 d=bytearray(w*h//2);px=im.load()
 for y in range(h):
  for x in range(w):
   i=(y//8*(w//8)+x//8)*32+(y%8)*4+(x%8)//2
   d[i]|=round(px[x,y]/17)<<(4 if x%2==0 else 0)
 return b'GCIX'+struct.pack('<I',8)+bytes(8)+b'GVRT'+struct.pack('<I',8+len(d))+bytes(4)+struct.pack('>HH',w,h)+d
def glyph_images(tex,rows,items):
 ims=[]
 for name,w,h in tex:
  im=gvr_i4(items[(name+'.gvr').lower()]);assert im.size==(w,h);ims.append(im)
 out=[]
 for k,x0,y0,x1,y1 in rows:
  if y0==y1:out.append(None);continue
  w,h=ims[k].size
  a=ims[k].crop((math.floor(x0*w+1e-5),math.floor(y0*h+1e-5),math.ceil(x1*w-1e-5),math.ceil(y1*h-1e-5)))
  box=a.point(lambda p:255 if p>=51 else 0).getbbox()
  out.append(a.crop(box) if box else None)
 return out
