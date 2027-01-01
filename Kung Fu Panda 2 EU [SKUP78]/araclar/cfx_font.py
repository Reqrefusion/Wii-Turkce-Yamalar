"""DefineFont3 vector glyph parser and writer for Scaleform CFX."""
import struct,zlib
from collections import OrderedDict
TR='ÇĞİÖŞÜçğıöşüâîÂ'
BASE='CGIOSUcgiosuaiA'
class Bits:
 def __init__(self,b):self.b=b;self.p=0
 def get(self,n):
  v=0
  for i in range(n):v=(v<<1)|((self.b[self.p//8]>>(7-self.p%8))&1);self.p+=1
  return v
 def signed(self,n):
  v=self.get(n);return v-(1<<n) if n and v&(1<<(n-1)) else v
class Writer:
 def __init__(self):self.bits=[]
 def add(self,v,n):
  assert 0<=v<(1<<n)
  self.bits.extend((v>>i)&1 for i in range(n-1,-1,-1))
 def signed(self,v,n):
  assert -(1<<(n-1))<=v<(1<<(n-1))
  self.add(v&((1<<n)-1),n)
 def bytes(self):
  self.bits.extend([0]*(-len(self.bits)%8))
  return bytes(sum(self.bits[i+j]<<(7-j) for j in range(8)) for i in range(0,len(self.bits),8))
def nbits(*values):
 return max(1,max((v.bit_length()+1 if v>=0 else (~v).bit_length()+1) for v in values))
def shape_read(b):
 s=Bits(b);nf,nl=s.get(4),s.get(4);assert nf==1 and nl==0
 paths=[];p=None;x=y=0;fill0=fill1=0;end=None
 while True:
  start=s.p
  if not s.get(1):
   flags=s.get(5)
   if not flags:end=start;break
   assert not flags&16
   if flags&1:
    n=s.get(5);x,y=s.signed(n),s.signed(n);p=[(x,y),[],None];paths.append(p)
   if flags&2:fill0=s.get(nf)
   if flags&4:fill1=s.get(nf)
   if flags&8:assert not nl
   if p is not None:p[2]=(fill0,fill1)
  else:
   assert p is not None
   straight=s.get(1);n=s.get(4)+2
   if straight:
    if s.get(1):dx,dy=s.signed(n),s.signed(n)
    elif s.get(1):dx,dy=0,s.signed(n)
    else:dx,dy=s.signed(n),0
    p[1].append(('L',dx,dy));x+=dx;y+=dy
   else:
    a,c,d,e=[s.signed(n) for _ in range(4)];p[1].append(('Q',a,c,d,e));x+=a+d;y+=c+e
 assert all(p[2] is not None for p in paths)
 return paths,end
def shape_write(paths):
 w=Writer();w.add(1,4);w.add(0,4)
 for (x,y),edges,(f0,f1) in paths:
  w.add(0,1);w.add(7,5);n=nbits(x,y);w.add(n,5);w.signed(x,n);w.signed(y,n);w.add(f0,1);w.add(f1,1)
  for e in edges:
   if e[0]=='L':
    dx,dy=e[1:];n=max(2,nbits(dx,dy));assert n<=17
    w.add(1,1);w.add(1,1);w.add(n-2,4);w.add(1,1);w.signed(dx,n);w.signed(dy,n)
   else:
    n=max(2,nbits(*e[1:]));assert n<=17;w.add(1,1);w.add(0,1);w.add(n-2,4)
    for v in e[1:]:w.signed(v,n)
 w.add(0,6);return w.bytes()
def points(path):
 (x,y),edges,_=path;out=[(x,y)]
 for e in edges:
  if e[0]=='L':x+=e[1];y+=e[2];out.append((x,y))
  else:x+=e[1];y+=e[2];out.append((x,y));x+=e[3];y+=e[4];out.append((x,y))
 return out
def limits(paths):
 pts=[a for p in paths for a in points(p)]
 return min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts)
def contour(poly,fill):
 # y down, clockwise outer contour for fillStyle1 (same orientation as native).
 x,y=poly[0];edges=[];prev=(x,y)
 for a,b in poly[1:]+[poly[0]]:edges.append(('L',a-prev[0],b-prev[1]));prev=(a,b)
 return [(x,y),edges,fill]
def rectraw(q,p):
 n=q[p]>>3;size=(5+4*n+7)//8
 return q[p:p+size]
def parse_font(q):
 fid,flags,lang,nlen=struct.unpack_from('<HBBB',q);name=q[5:5+nlen];n=struct.unpack_from('<H',q,5+nlen)[0];base=7+nlen;wide=4 if flags&8 else 2;fmt='<I' if wide==4 else '<H';offsets=[struct.unpack_from(fmt,q,base+wide*i)[0] for i in range(n+1)]
 assert flags&0x80 and flags&4 and offsets[0]==wide*(n+1)
 pos=base+offsets[-1];codes=struct.unpack_from('<'+'H'*n,q,pos);p=pos+2*n;metric=q[p:p+6];p+=6;adv=struct.unpack_from('<'+'h'*n,q,p);p+=2*n
 bounds=[]
 for i in range(n):r=rectraw(q,p);bounds.append(r);p+=len(r)
 k=struct.unpack_from('<H',q,p)[0];assert len(q)-p==2+6*k;kerning=q[p:]
 glyphs={c:(q[base+offsets[i]:base+offsets[i+1]],adv[i],bounds[i]) for i,c in enumerate(codes)}
 assert len(glyphs)==n and list(glyphs)==sorted(glyphs)
 return (fid,flags,lang,name,metric,glyphs,kerning)
def pack_font(f):
 fid,flags,lang,name,metric,glyphs,kerning=f;codes=sorted(glyphs);n=len(codes);wide=4 if flags&8 else 2
 total=wide*(n+1)+sum(len(glyphs[c][0]) for c in codes)
 if total>65535 and wide==2:wide=4;flags|=8
 fmt='<I' if wide==4 else '<H';start=wide*(n+1);idx=bytearray();shapes=bytearray()
 for c in codes:idx+=struct.pack(fmt,start+len(shapes));shapes+=glyphs[c][0]
 idx+=struct.pack(fmt,start+len(shapes))
 return struct.pack('<HBBB',fid,flags,lang,len(name))+name+struct.pack('<H',n)+idx+shapes+struct.pack('<'+'H'*n,*codes)+metric+struct.pack('<'+'h'*n,*(glyphs[c][1] for c in codes))+b''.join(glyphs[c][2] for c in codes)+kerning
def read_cfx(b):
 assert b[:3]==b'CFX';d=zlib.decompress(b[8:]);assert len(d)+8==struct.unpack_from('<I',b,4)[0];p=((d[0]>>3)*4+5+7)//8+4;head=d[:p];out=[]
 while p<len(d):
  h=struct.unpack_from('<H',d,p)[0];p+=2;t=h>>6;n=h&63
  if n==63:n=struct.unpack_from('<I',d,p)[0];p+=4
  out.append((t,d[p:p+n]));p+=n
 assert p==len(d) and out[-1]==(0,b'')
 return head,out
def write_cfx(old,head,tags):
 d=bytearray(head)
 for t,q in tags:
  if len(q)<63:d+=struct.pack('<H',(t<<6)|len(q))
  else:d+=struct.pack('<HI',(t<<6)|63,len(q))
  d+=q
 return old[:4]+struct.pack('<I',len(d)+8)+zlib.compress(d,9)

def sample(path):
 (x,y),edges,_=path;out=[(x,y)]
 for e in edges:
  if e[0]=='L':x+=e[1];y+=e[2];out.append((x,y))
  else:
   sx,sy=x,y;cx,cy=x+e[1],y+e[2];x,y=cx+e[3],cy+e[4]
   out.extend(((1-t)**2*sx+2*(1-t)*t*cx+t*t*x,(1-t)**2*sy+2*(1-t)*t*cy+t*t*y) for t in (i/8 for i in range(1,9)))
 return out
def area(poly):return sum(x*Y-y*X for (x,y),(X,Y) in zip(poly,poly[1:]+poly[:1]))
def oriented(poly,fill,sign):
 if area(poly)*sign<0:poly=poly[::-1]
 return contour(poly,fill)
def synth(f,ch,base):
 glyphs=f[5];base_shape,adv,bounds=glyphs[ord(base)];paths,end=shape_read(base_shape);x0,y0,x1,y1=limits(paths);w=x1-x0;center=(x0+x1)//2;fill=paths[0][2];sign=1 if area(sample(paths[0]))>0 else -1
 serif=b'Trajan' in f[3]
 if ch=='ı':
  # Native Trajan lowercase is small-cap I (already dotless); Impact has separate dot contour.
  if serif:return base_shape,adv,bounds
  keep=[p for p in paths if limits([p])[3]>-14000];assert 0<len(keep)<len(paths);return shape_write(keep),adv,bounds
 if ch=='î' and not serif:
  paths=[p for p in paths if limits([p])[3]>-14000];assert paths
  x0,y0,x1,y1=limits(paths);w=x1-x0;center=(x0+x1)//2
 marks=[]
 def dot(cx,top,ww,hh):
  if serif:
   # Serif full stop is a native circular/diamond contour, preserve its design.
   period=shape_read(glyphs[ord('.')][0])[0];px,py,PX,PY=limits(period);poly=[(round(cx-ww/2+(x-px)*ww/(PX-px)),round(top+(y-py)*hh/(PY-py))) for x,y in sample(period[0])];marks.append(oriented(poly,fill,sign))
  else:marks.append(oriented([(cx-ww//2,top),(cx+ww//2,top),(cx+ww//2,top+hh),(cx-ww//2,top+hh)],fill,sign))
 if ch in 'ÖÜöü':
  ww=min(3000,w//4);hh=2200 if serif else 2600;sep=min(2600,w//4);top=y0-hh-900
  dot(center-sep,top,ww,hh);dot(center+sep,top,ww,hh)
 elif ch=='İ':
  ww=min(3000,w//2);hh=2200 if serif else 2600;dot(center,y0-hh-900,ww,hh)
 elif ch in 'âîÂ':
  ww=min(6500,max(3900,int(w*.70)));hh=3000;th=850 if serif else 1600;top=y0-hh-900
  marks.append(oriented([(center-ww//2,top+hh),(center,top),(center+ww//2,top+hh),(center+ww//2-th,top+hh),(center,top+th),(center-ww//2+th,top+hh)],fill,sign))
 elif ch in 'Ğğ':
  # smooth bowl-shaped breve, narrow upper stroke and rounded inner/outer curves.
  ww=min(6800,int(w*.67));hh=2800;th=800 if serif else 1250;top=y0-hh-900;l=center-ww//2;R=center+ww//2
  poly=[(l,top),(l+th,top),(l+th*2,top+hh//3),(center,top+hh-th),(R-th*2,top+hh//3),(R-th,top),(R,top),(R-th//2,top+hh//2),(R-th*2,top+hh),(center,top+hh+th//3),(l+th*2,top+hh),(l+th//2,top+hh//2)]
  marks.append(oriented(poly,fill,sign))
 elif ch in 'ÇŞçş':
  # A hooked cedilla attached underneath the original baseline.
  ww=min(4000,int(w*.4));hh=3200;th=800 if serif else 1300;top=y1-150
  poly=[(center+th//2,top),(center-th,top),(center-th-ww//5,top+hh//3),(center+ww//5,top+hh//2),(center+ww//3,top+hh*2//3),(center+ww//7,top+hh*4//5),(center-ww//3,top+hh*3//4),(center-ww//2,top+hh),(center+ww//4,top+hh),(center+ww//2,top+hh*3//4),(center+ww//2,top+hh//2),(center+th//3,top+hh//3)]
  marks.append(oriented(poly,fill,sign))
 else:raise ValueError(ch)
 assert marks
 new=shape_write(paths+marks)
 assert shape_read(new)[0][:len(paths)]==paths
 return new,adv,bounds
def render_glyph(raw,size=72):
 from PIL import Image,ImageDraw
 import numpy as np
 paths,_=shape_read(raw);poly=[sample(p) for p in paths];sign=1 if area(max(poly,key=lambda q:abs(area(q))))>0 else -1
 x0,y0,x1,y1=limits(paths);sc=min((size-6)/max(1,x1-x0),(size-6)/max(1,y1-y0));acc=np.zeros((size,size),dtype='int16')
 for shape in poly:
  m=Image.new('L',(size,size));ImageDraw.Draw(m).polygon([(3+(x-x0)*sc,3+(y-y0)*sc) for x,y in shape],fill=255);acc+=(np.asarray(m)>0).astype('int16')*(1 if area(shape)*sign>0 else -1)
 return Image.fromarray((acc>0).astype('uint8')*255,'L')
def build_cfx(source,preview=None):
 from PIL import Image,ImageDraw
 import hashlib
 sha=lambda b:hashlib.sha256(b).hexdigest()
 names=['fonts_eng_p.gfx','fonts_eng_ptemp.gfx','gfxfontlib.gfx']
 full={}
 _,tags=read_cfx((source/'scaleform'/names[0]).read_bytes())
 for t,q in tags:
  if t==75:
   f=parse_font(q);assert all(ord(c) in f[5] and len(f[5][ord(c)][0])>2 for c in TR);full[f[3]]=f
 outputs={};proof={}
 for name in names:
  original=(source/'scaleform'/name).read_bytes();head,tags=read_cfx(original);newtags=[];fontproof=[]
  for t,q in tags:
   if t!=75:newtags.append((t,q));continue
   f=parse_font(q);g=f[5];missing=[c for c in TR if ord(c) not in g];records=[]
   for c,base in zip(TR,BASE):
    if c not in missing:continue
    from native_varliklar import vector
    value=vector(q,c)
    if f[3] in full:
     donor=full[f[3]];assert f[4]==donor[4] and all(g[k]==donor[5][k] for k in g if k in donor[5])
    g[ord(c)]=value;records.append({'char':c,'base':base,'shape_sha256':sha(value[0]),'advance':value[1]})
   result=pack_font(f) if missing else q
   assert parse_font(result)[5]==g
   newtags.append((t,result));fontproof.append({'id':f[0],'name':f[3].decode('ascii').rstrip(chr(0)),'flags':f[1],'added':records,'coverage':len(TR)})
   if preview:
    preview.mkdir(parents=True,exist_ok=True);sheet=Image.new('RGB',(len(TR)*76,92),'#222222');d=ImageDraw.Draw(sheet)
    for j,c in enumerate(TR):
     im=render_glyph(g[ord(c)][0]);sheet.paste('white',(j*76,16),im);d.text((j*76,0),c,fill='white')
    sheet.save(preview/f'{name}_{f[0]}.png')
  outputs['scaleform/'+name]=write_cfx(original,head,newtags) if any(v['added'] for v in fontproof) else original
  proof['scaleform/'+name]=fontproof
 return outputs,proof
