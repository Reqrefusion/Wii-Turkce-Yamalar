from rcf_codec import *
from PIL import Image,ImageDraw
import io
TARGETS='ÇĞİÖŞÜçğıöşü'
NEW='ĞİŞğış'
def packchunk(cid,payload,children=b''):
 return struct.pack('<III',cid,12+len(payload),12+len(payload)+len(children))+payload+children

def glyphs(font):
 _,s,t=struct.unpack_from('<III',font,0); atlas=[]; gl=None; children=list(chunks(font,s,t))
 for ci,p,ss,tt in children:
  if ci==0x19000:
   for ii,q,ms,mt in walk(font,p+ss,p+tt):
    if ii==0x19002:
     assert U(font,q+12)==ms-16; atlas.append((p,ss,tt,q,ms,Image.open(io.BytesIO(font[q+16:q+ms]))))
  if ci==0x22001:
   n=U(font,p+12);assert ss==16+40*n
   gl=(p,ss,[struct.unpack_from('<I8fI',font,p+16+j*40) for j in range(n)])
 assert gl and len(atlas)==U(font,s-4)
 return children,atlas,gl

def rect(g,im):
 w,h=im.size;x0,y0,x1,y1=[round(x) for x in (g[1]*w,g[2]*h,g[3]*w,g[4]*h)]; return x0,h-y1,x1,h-y0

def font_patch(font):
 child,at,(gp,gs,records)=glyphs(font); by={g[-1]:g for g in records}; assert all(ord(c) in by for c in 'ÇÖÜçöü')
 def crop(c):
  g=by[ord(c)];im=at[g[0]][-1];return im.convert('RGBA').getchannel('A').crop(rect(g,im))
 page=4
 texture,ts,tt,dp,ds,old=at[page]; w,h=old.size; newh=h*2; dest=Image.new('P',(w,newh),0);dest.paste(old,(0,0));dest.palette=old.palette.copy()
 # Choose palette index by alpha for white glyphs. Preserve original palette indices exactly.
 raw=font[dp+16:dp+ds];assert raw[:3]==b'\x00\x01\x01' and raw[16:18]==b'\x08\x20';pal=raw[18:18+1024];assert len(pal)==1024;al=list(pal[3::4]); ix=[min(range(256),key=lambda j:abs(al[j]-v)) for v in range(256)]
 from native_assets import font_cells
 nr=font_cells(font,dest,raw,by)
 # Original pixel positions and metrics remain: scaled V coordinates only if atlas height grew.
 if newh!=h:records=[(g[0],g[1],(g[2]*h+newh-h)/newh,g[3],(g[4]*h+newh-h)/newh,*g[5:]) if g[0]==page else g for g in records]
 records=sorted(records+nr,key=lambda g:g[-1]); assert len({g[-1] for g in records})==len(records)
 header=bytearray(raw[:18]);struct.pack_into('<H',header,14,newh);assert len(raw)>=18+1024+w*h;tail=raw[18+1024+w*h:];assert len(tail) in (0,26);png=bytes(header)+pal+dest.tobytes()+tail
 def tex_rebuild(p,ss,tt):
  ci=U(font,p); payload=bytearray(font[p+12:p+ss]);ch=b''
  if ci==0x19002:return packchunk(ci,struct.pack('<I',len(png))+png)
  if ci in (0x19000,0x19001):
   po=1+payload[0]+8; assert U(payload,po)==h; struct.pack_into('<I',payload,po,newh)
  for sub,q,cs,ct in chunks(font,p+ss,p+tt):ch+=tex_rebuild(q,cs,ct)
  return packchunk(ci,payload,ch)
 ch=b''
 for ci,p,ss,tt in child:
  if p==texture:ch+=tex_rebuild(p,ss,tt)
  elif p==gp:ch+=packchunk(ci,struct.pack('<I',len(records))+b''.join(struct.pack('<I8fI',*g) for g in records))
  else:ch+=font[p:p+tt]
 return packchunk(U(font,0),font[12:U(font,4)],ch)

def validate_font(old,new):
 _,a,(_,_,g)=glyphs(old);_,b,(_,_,ng)=glyphs(new); m={x[-1]:x for x in g}; n={x[-1]:x for x in ng}; assert set(n)==set(m)|set(map(ord,NEW))
 for j,(p,q) in enumerate(zip(a,b)):
  x,y=p[-1],q[-1];assert y.size[0]==x.size[0] and y.size[1]>=x.size[1]
  ox=x.convert('RGBA'); ny=y.convert('RGBA').crop((0,0,*x.size))
  for c in NEW:
   v=n[ord(c)]
   if v[0]!=j:continue
   r=rect(v,y); assert not ox.getchannel('A').crop(r).getbbox();ny.paste(ox.crop(r),r)
  assert ox.tobytes()==ny.tobytes()
 for k,v in m.items():
  w=n[k];assert v[0]==w[0] and v[5:]==w[5:]
  if v[0]&0x80000000:assert v==w;continue
  im=a[v[0]][-1];nm=b[w[0]][-1];assert rect(v,im)==rect(w,nm)
 for c in TARGETS:
  z=n[ord(c)];im=b[z[0]][-1].convert('RGBA').getchannel('A');assert im.crop(rect(z,im)).getbbox()
 return len(TARGETS)
