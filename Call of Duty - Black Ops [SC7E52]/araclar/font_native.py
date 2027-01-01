"""Native Black Ops gamefont atlas, six shared 182-glyph fonts. I8 512x128, 8x4 tiles."""
from ff_codec import *
from PIL import Image,ImageDraw
W,H=512,128;ATLAS=b'~gamefonts_wii-a\x00';FONTS=('bigFont','smallFont','boldFont','normalFont','extraBigFont','objectiveFont')
# Native EN source does not use these obsolete Latin-1 glyphs; maintain fixed-size record count.
OLD=[0xc0,0xc1,0xcc,0xcd,0xe0,0xd2];TARGET=[0x81,0x8d,0x8f,0x90,0x9d,0x9e];BASE='gGiIsS'

def getatlas(z):
 p=z.index(ATLAS)+len(ATLAS);assert z.count(ATLAS)==1 and p+W*H<=len(z);a=z[p:p+W*H];im=Image.new('L',(W,H));px=im.load()
 for y in range(H):
  for x in range(W):px[x,y]=a[(y//4*(W//8)+x//8)*32+y%4*8+x%8]
 return p,im

def putatlas(im):
 p=im.load();out=bytearray(W*H)
 for y in range(H):
  for x in range(W):out[(y//4*(W//8)+x//8)*32+y%4*8+x%8]=p[x,y]
 return out

def tables(z):
 out={}
 for name in FONTS:
  m=b'fonts/'+name.encode()+b'\0';q=z.index(m)+len(m);assert z.count(m)==1;assert struct.unpack_from('>I',z,q-len(m)-16)[0]==182
  gs=[struct.unpack_from('>H6B4f',z,q+i*24) for i in range(182)];assert gs[0][0]==32 and gs[1][0]==33 and len({r[0] for r in gs})==182
  assert all(0<=g[-4]<=g[-2]<=1 and 0<=g[-3]<=g[-1]<=1 for g in gs)
  out[name]=(q,gs)
 return out

def rect(g):
 x,y=int(g[-4]*W),int(g[-3]*H);w,h=g[4:6];return x,y,x+w,y+h

def make_glyph(c,a,im,gs):
 g=gs[ord(c)];x=im.crop(rect(g));w,h=x.size; top=0
 if c in 'gG':
  y=Image.new('L',(w,h+3));y.paste(x,(0,3));mw=max(5,w//2);xx=(w-mw)//2;pat=['##..##','##..##','.####.']; mark=Image.new('L',(6,3));mark.putdata([255 if c=='#' else 0 for row in pat for c in row]);mark=mark.resize((mw,3),Image.Resampling.NEAREST);y.paste(mark,(xx,0));top=3
 elif c=='i':
  k=1
  while k<h and x.crop((0,k,w,k+1)).getbbox():k+=1
  # first blank row below detached dot, native font contains a one-row blank at top, so find actual split
  first=x.getbbox()[1];k=first
  while k<h and x.crop((0,k,w,k+1)).getbbox():k+=1
  assert k<h; y=x.crop((0,k,w,h));top=-k
 elif c=='I':
  y=Image.new('L',(w,h+3));y.paste(x,(0,3));dot=ImageDraw.Draw(y);dot.rectangle((max(0,w//2-1),0,min(w-1,w//2+1),1),fill=255);top=3
 else:
  y=Image.new('L',(w,h+3));y.paste(x,(0,0));d=ImageDraw.Draw(y);xx=w//2;d.line([(xx,h),(xx,h+1),(xx-2,h+2)],fill=255,width=2)
 return y,top

def patch(z):
 q,im=getatlas(z);ts=tables(z);first=next(iter(ts.values()))[1];gs={g[0]:g for g in first};assert all(all({r[0]:r for r in rows}[k]==gs[k] for k in set(OLD)|set(map(ord,BASE))) for _,rows in ts.values());new=bytearray(z);plans={}
 for old,newcode,c in zip(OLD,TARGET,BASE):
  from native_work import image,fontproof
  proof=fontproof(z,old,newcode,c);g=gs[old];x0,y0,x1,y1=rect(g)
  glyph,meta=image('font',proof);w,h=glyph.size;assert w<=x1-x0 and h<=y1-y0
  plans[old]=bytes.fromhex(meta['record_hex']);m=struct.unpack('>H6B4f',plans[old]);assert m[0]==newcode and list(rect(m))==meta['target_roi'] and m[4:6]==(w,h)
  im.paste(0,(x0,y0,x1,y1));im.paste(glyph,(x0,y0))

 new[q:q+W*H]=putatlas(im)
 for name,(o,rows) in ts.items():
  for i,g in enumerate(rows):
   if g[0] in plans:new[o+i*24:o+i*24+24]=plans[g[0]]
 return bytes(new)

def validate(z,n):
 q,a=getatlas(z);qq,b=getatlas(n);assert q==qq;ts=tables(z);nt=tables(n);allowed=bytearray(len(z));# selected native glyph/table records only
 src={r[0]:r for r in next(iter(ts.values()))[1]};dest={r[0]:r for r in next(iter(nt.values()))[1]};assert set(dest)==(set(src)-set(OLD))|set(TARGET)
 for _,(_,gs) in ts.items():
  for g in gs:
   if g[0] not in OLD and g[4] and g[5]:assert a.crop(rect(g)).tobytes()==b.crop(rect(g)).tobytes(),g[0]
 for c,d,base in zip(OLD,TARGET,BASE):
  from native_work import image,fontproof
  glyph,meta=image('font',fontproof(z,c,d,base));assert struct.pack('>H6B4f',*dest[d]).hex()==meta['record_hex'] and b.crop(rect(dest[d])).tobytes()==glyph.tobytes()
  rr=rect(src[c]);nr=rect(dest[d]);assert rr[:2]==nr[:2] and nr[2]<=rr[2] and nr[3]<=rr[3] and b.crop(nr).getbbox();b.paste(a.crop(rr),rr)
 assert a.tobytes()==b.tobytes()
 for name,(p,gs) in ts.items():
  pp,ng=nt[name];assert p==pp
  for i,(old,new) in enumerate(zip(gs,ng)):
   if old[0] in OLD:assert new==dest[TARGET[OLD.index(old[0])]]
   else:assert old==new
  for c in 'ÇÖÜçöü':assert a.crop(rect(src[ord(c)])).getbbox()
 return len(ts)*12
