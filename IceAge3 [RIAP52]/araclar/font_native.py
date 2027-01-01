"""Ice Age 3 GEOM native IA8 font glyphs; digit-only faces unchanged."""
import struct,math
from edb_codec import u32
FACES=((0xb7c,0x10c60),(0x3504,0x70dc0))
NEW="ğĞıİşŞ"
EXIST="çÇöÖüÜ"
BASE=dict(zip(NEW,"gGiIsS"))
W,H=512,256
def put(d,o,v):struct.pack_into('>I',d,o,v)
def table(d,base):
 out={}
 for page in range(256):
  p=base+4+4*page;off=u32(d,p)
  if not off:continue
  start=p+off
  assert 0<=start<start+1024<=len(d)
  for c in range(256):
   ent=start+c*4;r=u32(d,ent)
   if not r:continue
   pos=ent+r;u,v,U,V,w,h,flag=struct.unpack_from('>4f2HI',d,pos)
   x,y=round(u*511),round(v*255)
   assert 0<=x<x+w<=W and 0<=y<y+h<=H and abs(U-(x+w)/511)<1e-6 and abs(V-(y+h)/255)<1e-6
   out[page*256+c]=(ent,pos,x,y,w,h,flag)
 return out
def address(atlas,x,y):return atlas+((y//4)*128+x//4)*32+((y%4)*4+x%4)*2
def pixel(d,atlas,x,y):
 p=address(atlas,x,y);return tuple(d[p:p+2])
def glyph(d,atlas,r):
 _,_,x,y,w,h,_=r
 return [[pixel(d,atlas,X,Y) for X in range(x,x+w)] for Y in range(y,y+h)]
def box(g):
 pts=[(x,y) for y,row in enumerate(g) for x,p in enumerate(row) if p[0]]
 return min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts)+1,max(y for x,y in pts)+1
def add(g,x,y,a):
 if 0<=y<len(g) and 0<=x<len(g[0]) and a>g[y][x][0]:g[y][x]=(a,255)
def make(c,d,atlas,r,base):
 get=lambda c:glyph(d,atlas,r[ord(c)])
 g=get(BASE[c]);w,h=len(g[0]),len(g)
 if c in "ğĞ":
  _,top,_,_=box(g);bw=max(5,round(w*.45));bh=min(4,top-1)
  x0=(w-bw)//2;y0=top-bh-1
  for y in range(bh):
   for x in range(bw):
    ink=0
    for sy in range(8):
     for sx in range(8):
      X=x+(sx+.5)/8;Y=y+(sy+.5)/8;u=2*(X-.5)/(bw-1)-1
      curve=.6+(bh-1.2)*(1-u*u)
      if abs(u)<=1.08 and abs(Y-curve)<.75:ink+=1
    if ink:add(g,x0+x,y0+y,round(255*ink/64))
 elif c=="ı":
  if base==0x3504:
   for y in range(13):g[y]=[(0,128)]*w
  # Display face natively capitalizes all letters, including i. Keep its I-shaped dotless glyph.
 elif c=="İ":
  _,top,_,_=box(g)
  dot=get("i")
  if base==0x3504:
   x,_,X,_=box(dot[6:10]);dx=(w-(X-x))//2-x
   for y in range(6,10):
    for xx,p in enumerate(dot[y]):
     if p[0]:add(g,xx+dx,top-5+y-6,p[0])
  else:
   for y in range(top-5,top-1):
    for x in range((w-4)//2,(w-4)//2+4):add(g,x,y,255)
 elif c in "şŞ":
  plain=get("c" if c=="ş" else "C");ced=get("ç" if c=="ş" else "Ç")
  cut=max(box(plain)[3],box(g)[3])-1
  x,_,X,_=box(ced[cut:]);dx=(w-(X-x))//2-x
  for yy in range(cut,h):
   for xx,p in enumerate(ced[yy]):
    if p[0]:add(g,xx+dx,yy,p[0])
 return g
def overlaps(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def patch_font(d):
 assert len(d)==0xd0ea0 and d[:4]==b'GEOM'
 out=bytearray(d);records=[]
 for base,atlas in FACES:
  assert struct.unpack_from('>HHII',d,atlas-44)==(256,512,3,64)
  r=table(d,base);assert len(r)==133
  assert all(ord(c) in r for c in EXIST) and all(ord(c) not in r for c in NEW)
  used=[(x,y,x+w,y+h) for _,_,x,y,w,h,_ in r.values()]
  for c in NEW:
   g=make(c,d,atlas,r,base);w,h=len(g[0]),len(g)
   # native cells have at least 1px gutters; maintain them
   candidates=((x,y,x+w,y+h) for y in range(1,H-h) for x in range(1,W-w))
   b=next(b for b in candidates if not any(overlaps((b[0]-1,b[1]-1,b[2]+1,b[3]+1),v) for v in used)
          and all(pixel(d,atlas,x,y)[0]==0 for y in range(b[1],b[3]) for x in range(b[0],b[2])))
   used.append(b);x,y,X,Y=b
   for yy,row in enumerate(g):
    for xx,p in enumerate(row):
     p0=address(atlas,x+xx,y+yy);out[p0:p0+2]=bytes(p)
   cp=ord(c);page=base+4+4*(cp>>8);ent=page+u32(d,page)+4*(cp&255)
   assert u32(d,ent)==0
   pos=len(d)+24*len(records);put(out,ent,pos-ent)
   records.append(struct.pack('>4f2HI',x/511,y/255,X/511,Y/255,w,h,r[ord(BASE[c])][-1]))
 extension=b''.join(records);assert len(extension)==288
 out.extend(extension)
 for off in (0x14,0x18,0x20,0x24,0x250,0x260):put(out,off,u32(d,off)+len(extension))
 return bytes(out)
def verify_font(old,new):
 assert len(new)==len(old)+288
 allowed=set()
 for off in (0x14,0x18,0x20,0x24,0x250,0x260):
  assert u32(new,off)==u32(old,off)+288
  allowed.update(range(off,off+4))
 count=0
 for base,atlas in FACES:
  a=table(old,base);b=table(new,base)
  assert set(b)-set(a)==set(map(ord,NEW))
  assert all(b[k]==v for k,v in a.items())
  for c in EXIST:
   assert glyph(old,atlas,a[ord(c)])==glyph(new,atlas,b[ord(c)])
   count+=1
  boxes=[]
  for c in NEW:
   ent,pos,x,y,w,h,flag=b[ord(c)];allowed.update(range(ent,ent+4))
   assert len(old)<=pos<=len(new)-24
   rect=(x,y,x+w,y+h)
   assert not any(overlaps(rect,(X,Y,X+W0,Y+H0)) for _,_,X,Y,W0,H0,_ in a.values())
   assert not any(overlaps(rect,v) for v in boxes);boxes.append(rect)
   assert all(pixel(old,atlas,X,Y)[0]==0 for Y in range(y,y+h) for X in range(x,x+w))
   ng=glyph(new,atlas,b[ord(c)])
   assert ng==make(c,old,atlas,a,base) and box(ng)
   for yy in range(y,y+h):
    for xx in range(x,x+w):
     o=address(atlas,xx,yy);allowed.update((o,o+1))
   count+=1
 assert all(x==y or i in allowed for i,(x,y) in enumerate(zip(old,new)))
 return count
if __name__=='__main__':
 from edb_codec import source,FONT_OFF,FONT_SIZE
 d=source(FONT_OFF,FONT_SIZE);p=patch_font(d);print('HATA 0',verify_font(d,p),'glyphs')

