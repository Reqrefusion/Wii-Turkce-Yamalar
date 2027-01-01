"""Native GX C4/C8 painted battle labels. Original dual palette banks stay byte exact."""
import csv,struct,hashlib,functools,collections
import native_editable as E
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
def rows(root):return list(csv.DictReader((root/'ceviri/grafik_battle.csv').open(encoding='utf-8-sig',newline='')))
def slots(b):
 n=struct.unpack_from('<I',b)[0];return list(struct.unpack_from('<'+'I'*n,b,4))+[len(b)]
def descriptor(b,j):
 n,t=struct.unpack_from('>II',b);assert t==8 and j<n
 a=32+j*96;po,pa,sz,pz=struct.unpack_from('>IIII',b,a);h,w,pf,fmt=b[a+40:a+44];po*=4;pa*=4;w=1<<w;h=1<<h
 assert fmt in (8,9) and pf==0 and sz==w*h//(2 if fmt==8 else 1)
 N=16 if fmt==8 else 256;assert pz>=4*N
 pal=[(b[i+1],b[i]) for i in range(pa,pa+4*N,2)]
 return po,sz,w,h,fmt,pal
def pos(w,fmt,x,y):
 if fmt==8:return 64*((y//8)*(w//8)+x//8)+(y%8)*8+x%8
 return 32*((y//4)*(w//8)+x//8)+(y%4)*8+x%8
def index(b,po,w,fmt,x,y):
 i=pos(w,fmt,x,y);return (b[po+i//2]>>(4 if i%2==0 else 0))&15 if fmt==8 else b[po+i]
def setindex(b,po,w,fmt,x,y,v):
 i=pos(w,fmt,x,y)
 if fmt==8:
  k=po+i//2;s=4 if i%2==0 else 0;b[k]=(b[k]&~(15<<s))|(v<<s)
 else:b[po+i]=v
def masks(text,W,H,style):
 # Font masks retain original label extents; only fit horizontally to native texture area.
 font=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/'+('arialbd.ttf' if style=='bold' else 'arialbi.ttf')),192)
 bb=font.getbbox(text,stroke_width=12)
 im=Image.new('L',(bb[2]-bb[0],bb[3]-bb[1]));d=ImageDraw.Draw(im);pt=(-bb[0],-bb[1]);d.text(pt,text,font=font,fill=255)
 ol=Image.new('L',im.size);ImageDraw.Draw(ol).text(pt,text,font=font,fill=255,stroke_width=12,stroke_fill=255)
 scale=min((H-1)/im.height,(W-1)/im.width)
 # use original height with horizontal compression, maximum width constrained.
 wh=(max(1,min(W-1,round(im.width*(H-1)/im.height))),H-1)
 fg=Image.new('L',(W,H));st=Image.new('L',(W,H));xy=((W-wh[0])//2,(H-wh[1])//2);fg.paste(im.resize(wh,Image.Resampling.LANCZOS),xy);st.paste(ol.resize(wh,Image.Resampling.LANCZOS),xy)
 return fg,st
def label(b,r):
 j=int(r['texture']);po,sz,w,h,fmt,pal=descriptor(b,j);x0,y0,x1,y1=[int(r[k]) for k in ('x0','y0','x1','y1')];W=x1-x0;H=y1-y0;assert 0<=x0<x1<=w and 0<=y0<y1<=h
 old=[index(b,po,w,fmt,x,y) for y in range(y0,y1) for x in range(x0,x1)]
 N=len(pal)//2;active=sorted(set(old)|{0});assert len(active)>2;fg,st=E.get('battle',{'row':r,'texture':[w,h,fmt],'palette_sha256':E.sha(bytes(v for pair in pal for v in pair)),'active':active},lambda:masks(r['TR'],W,H,r['style']));fg=fg.load();st=st.load()
 # Primary and secondary bank values jointly determine alpha/shadow. Restrict to source-used indices.
 bg=min(active,key=lambda i:pal[i][1]+pal[i+N][1]+pal[i][0]+pal[i+N][0])
 @functools.lru_cache(None)
 def choose(a,o,shade):
  if not o:return bg
  # Match grayscale fill gradient and dark outline; both palette banks contain associated coverage.
  lum=(shade*a+28*(o-a))//255;opacity=o;shad=max(o,a)
  return min(active,key=lambda i: 2*(pal[i][0]-lum)**2+(pal[i][1]-opacity)**2+0.55*(pal[i+N][1]-shad)**2)
 for yy in range(H):
  shade=235 if r['style']!='metal' else int(238-105*yy/max(1,H-1))
  for xx in range(W):
   a=fg[xx,yy];o=max(a,st[xx,yy]);v=choose(a,o,shade);setindex(b,po,w,fmt,x0+xx,y0+yy,v)
def patch_battle(raw,root):
 b=bytearray(raw);off=slots(b);groups=collections.defaultdict(list)
 for r in rows(root):groups[int(r['slot'])].append(r)
 for j,rs in groups.items():
  a,z=off[j:j+2];q=bytearray(raw[a:z]);digest=hashlib.sha256(q).hexdigest();assert all(r['sha256']==digest for r in rs)
  for r in rs:label(q,r)
  b[a:z]=q
 return bytes(b)
