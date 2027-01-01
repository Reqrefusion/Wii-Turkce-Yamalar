"""RJAP52 English native 512x256 I4 gamefont alpha, CMPR color; six genuine Turkish visual aliases.
The C1 control/icon glyphs remain untouched. Only unused Latin-1 aliases in the English FF are changed."""
from ff_codec import *
from PIL import Image,ImageDraw
W,H=512,256
ATLAS=b'~gamefonts_wii-a\0'; RGB=b'~gamefonts_wii-rgb\0'
FONTS=('bigFont','smallFont','boldFont','normalFont','extraBigFont','objectiveFont')
OLD=list(TRC.values()); BASE='gGiIsS'; LATIN='ÇÖÜçöü'; ATLAS_BYTES=W*H//2

def getatlas(z):
 p=z.index(ATLAS)+len(ATLAS);assert z.count(ATLAS)==1 and p+ATLAS_BYTES<z.index(RGB)
 a=z[p:p+ATLAS_BYTES];im=Image.new('L',(W,H));px=im.load()
 for y in range(H):
  for x in range(W):
   i=((y//8*(W//8)+x//8)*64+y%8*8+x%8);v=a[i//2];px[x,y]=(v>>4 if i%2==0 else v&15)*17
 return p,im

def putatlas(im):
 p=im.load();out=bytearray(ATLAS_BYTES)
 for y in range(H):
  for x in range(W):
   i=((y//8*(W//8)+x//8)*64+y%8*8+x%8);v=p[x,y];assert v%17==0
   out[i//2]|=(v//17)<< (4 if i%2==0 else 0)
 return bytes(out)

def rgb_original(z):
 q=z.index(RGB)+len(RGB); assert z.count(RGB)==1;d=z[q:q+ATLAS_BYTES]; im=Image.new('RGB',(W,H));o=im.load()
 col=lambda c:((c>>11)*255//31,((c>>5)&63)*255//63,(c&31)*255//31)
 for y0 in range(0,H,8):
  for x0 in range(0,W,8):
   for j in range(4):
    off=((y0//8*(W//8)+x0//8)*4+j)*8;c0,c1,bits=struct.unpack_from('>HHI',d,off);a,b=col(c0),col(c1)
    pal=[a,b,tuple((2*x+y)//3 for x,y in zip(a,b)),tuple((x+2*y)//3 for x,y in zip(a,b))] if c0>c1 else [a,b,tuple((x+y)//2 for x,y in zip(a,b)),(0,0,0)]
    for k in range(16):o[x0+(j%2)*4+k%4,y0+(j//2)*4+k//4]=pal[(bits>>(30-2*k))&3]
 return q,d,im

def tables(z):
 out={}
 for name in FONTS:
  m=b'fonts/'+name.encode()+b'\0';q=z.index(m)+len(m); assert z.count(m)==1
  n=struct.unpack_from('>I',z,q-len(m)-16)[0];assert n in (180,181,211)
  gs=[struct.unpack_from('>H6B4f',z,q+i*24) for i in range(n)]
  assert gs[0][0]==32 and gs[1][0]==33 and len({r[0] for r in gs})==n
  assert all(0<=g[-4]<=g[-2]<=1 and 0<=g[-3]<=g[-1]<=1 for g in gs)
  assert all(abs((g[-2]-g[-4])*W-g[4])<.02 and abs((g[-1]-g[-3])*H-g[5])<.02 for g in gs)
  out[name]=(q,gs)
 return out

def rect(g):
 x,y=int(g[-4]*W),int(g[-3]*H);return x,y,x+g[4],y+g[5]

def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]

def make(c,img):
 w,h=img.size;dy=0
 if c in 'gG':
  out=Image.new('L',(w,h+3));out.paste(img,(0,3));pat=['##..##','##..##','.####.'];mark=Image.new('L',(6,3));mark.putdata([255 if a=='#' else 0 for b in pat for a in b]);mw=max(4,round(w*.62));out.paste(mark.resize((mw,3),Image.Resampling.NEAREST),((w-mw)//2,0));dy=3
 elif c=='i':
  k=img.getbbox()[1]
  while k<h and img.crop((0,k,w,k+1)).getbbox():k+=1
  assert k<h and k>0 and img.crop((0,k,w,h)).getbbox();out=img.crop((0,k,w,h));dy=-k
 elif c=='I':
  out=Image.new('L',(w,h+3));out.paste(img,(0,3));d=ImageDraw.Draw(out);bx=(img.getbbox()[0]+img.getbbox()[2]-1)//2;d.rectangle((max(0,bx-1),0,min(w-1,bx+1),1),fill=255);dy=3
 else:
  out=Image.new('L',(w,h+3));out.paste(img,(0,0));d=ImageDraw.Draw(out);xx=w//2;d.line([(xx,h),(xx,h+1),(max(0,xx-2),h+2)],fill=255,width=2)
 return out,dy

def patch(z):
 p,src=getatlas(z);_,_,color=rgb_original(z);out=src.copy();ts=tables(z);new=bytearray(z);writes={}
 for name,(off,rows) in ts.items():
  gs={g[0]:g for g in rows}
  for i,g in enumerate(rows):
   if g[0] not in OLD:continue
   c=BASE[OLD.index(g[0])];ag=gs[ord(c)];r=rect(g);x0,y0,x1,y1=r
   from font_strap_work import font_mask
   glyph,dy,proof=font_mask(z[p:p+ATLAS_BYTES],name,g,ag);w,h=glyph.size
   assert proof['donor_roi']==list(rect(ag)) and proof['donor_mask_sha256']==hashlib.sha256(src.crop(rect(ag)).tobytes()).hexdigest()
   assert proof['source_rgb_sha256']==hashlib.sha256(z[z.index(RGB)+len(RGB):z.index(RGB)+len(RGB)+ATLAS_BYTES]).hexdigest()
   assert w<=x1-x0 and h<=y1-y0,(name,c,r,w,h)
   for _,(_,other) in ts.items():
    assert not any(overlap(r,rect(v)) for v in other if v[0]!=g[0] and v[4] and v[5]),(name,c,r)
   assert all(v==(255,255,255) for v,px in zip(color.crop((x0,y0,x0+w,y0+h)).getdata(),glyph.getdata()) if px),(name,c,'color donor')
   if r in writes:assert writes[r]==glyph.tobytes()
   else:out.paste(0,r);out.paste(glyph,(x0,y0));writes[r]=glyph.tobytes()
   new[off+i*24:off+i*24+24]=struct.pack('>H6B4f',g[0],ag[1],(ag[2]-dy)&255,ag[3],w,h,ag[6],(x0+.5)/W,(y0+.5)/H,(x0+w+.5)/W,(y0+h+.5)/H)
 new[p:p+ATLAS_BYTES]=putatlas(out);return bytes(new)

def validate(z,n):
 p,a=getatlas(z);q,b=getatlas(n);assert p==q;ts=tables(z);nt=tables(n);assert rgb_original(z)[:2]==rgb_original(n)[:2];proof=b.copy();seen=set()
 for name,(off,old) in ts.items():
  noff,new=nt[name];assert off==noff and len(old)==len(new);old_by={r[0]:r for r in old};new_by={r[0]:r for r in new};assert old_by.keys()==new_by.keys()
  for g,ng in zip(old,new):
   assert g[0]==ng[0]
   if g[0] not in OLD:
    assert g==ng
    if g[4] and g[5]:assert a.crop(rect(g)).tobytes()==b.crop(rect(g)).tobytes(),(name,g[0])
   else:
    c=BASE[OLD.index(g[0])];r=rect(g);rr=rect(ng);base=old_by[ord(c)];assert rr[:2]==r[:2] and rr[2]<=r[2] and rr[3]<=r[3] and b.crop(rr).getbbox();assert ng[1]==base[1] and ng[3]==base[3] and ng[6]==base[6]
    # Validate new bitmap directly against original component, not generated output file.
    orig=a.crop(rect(base));v=b.crop(rr);delta=v.height-orig.height
    if c in 'gGI':assert delta==3 and v.crop((0,3,v.width,v.height)).tobytes()==orig.tobytes() and v.crop((0,0,v.width,3)).getbbox()
    elif c in 'sS':assert delta==3 and v.crop((0,0,v.width,orig.height)).tobytes()==orig.tobytes() and v.crop((0,orig.height,v.width,v.height)).getbbox()
    else:assert delta<0 and v.tobytes()==orig.crop((0,-delta,orig.width,orig.height)).tobytes()
    assert v.tobytes()!=a.crop(r).tobytes();proof.paste(a.crop(r),r);seen.add(r)
  for c in LATIN:assert a.crop(rect(old_by[ord(c)])).getbbox()
 assert proof.tobytes()==a.tobytes() and len(seen)>=18
 return len(ts)*12
