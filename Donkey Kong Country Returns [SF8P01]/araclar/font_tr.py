"""Native Retro FONT v5 / TXTR C8 Turkish glyphs. Original channel masks preserved."""
import struct,math,collections
from cikar import u32
TR='ÇĞİÖŞÜçğıöşü'
def font_parse(raw):
 assert raw[:8]==b'FONT\0\0\0\5';q=raw.index(b'\0',34)+1;tex,fmt,n=struct.unpack_from('>QII',raw,q);x=q+16;end=x+n*27
 glyphs={};last=-1
 for i in range(n):
  a=struct.unpack_from('>H4f7bH',raw,x+i*27);assert a[0]>last;last=a[0];glyphs[chr(a[0])]=a
 k=u32(raw,end);assert len(raw)==end+4+8*k
 return q,tex,fmt,glyphs,raw[end:]
def tex_parse(raw):
 fmt,w,h,mips,pf,pw,ph=struct.unpack_from('>IHHIIHH',raw);assert fmt==5 and mips==1 and pf==2 and pw==256 and ph==1 and w%8==0 and h%4==0
 p=raw[532:];assert len(p)==w*h and max(p)<16
 px=[bytearray(p[((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8] for x in range(w)) for y in range(h)]
 return w,h,px
def tex_make(raw,px):
 w=len(px[0]);h=len(px);assert w%8==0 and h%4==0
 hdr=bytearray(raw[:532]);struct.pack_into('>HH',hdr,4,w,h)
 return bytes(hdr)+bytes(px[y+dy][x+dx] for y in range(0,h,4) for x in range(0,w,8) for dy in range(4) for dx in range(8))
def rect(g,w,h):return tuple(round(a*v) for a,v in zip(g[1:5],(w,h,w,h)))
def channel(fmt,layer):
 bits=fmt//2;assert bits in (1,2,4) and layer*bits<4
 return bits*layer,(1<<bits)-1
def crop(g,w,h,px,fmt):
 x,y,xx,yy=rect(g,w,h);s,m=channel(fmt,g[5]);return [bytearray((v>>s)&m for v in row[x:xx]) for row in px[y:yy]]
def ink(a):return any(any(row) for row in a)
def clean(a):
 if not ink(a):return []
 y0=next(i for i,r in enumerate(a) if any(r));y1=len(a)-next(i for i,r in enumerate(reversed(a)) if any(r))
 x0=min(i for r in a[y0:y1] for i,v in enumerate(r) if v);x1=max(i for r in a[y0:y1] for i,v in enumerate(r) if v)+1
 return [r[x0:x1] for r in a[y0:y1]]
def stamp(width,accent,maxval):
 out=[];aw=len(accent[0]);ox=max(0,(width-aw)//2)
 for row in accent:
  d=bytearray(width)
  for j,v in enumerate(row[:width-ox]):d[ox+j]=min(v,maxval)
  out.append(d)
 return out
def natural_marks(base,accent,m,h):
 w=len(base[0]);s=max(1,min(3,h//8));a=[]
 if accent=='breve':
  aw=min(w,max(3,h//3));ah=max(2,h//6);a=[bytearray(aw) for _ in range(ah)]
  for x in range(aw):
   y=round((ah-1)*(1-((2*x-(aw-1))/max(1,aw-1))**2));a[y][x]=m
   if y>0 and s>1 and ah>3:a[y-1][x]=m
 elif accent in ('dot','diaeresis'):
  aw=min(w,s if accent=='dot' else 2*s+1);a=[bytearray(aw) for _ in range(s)]
  for row in a:
   for x in range(aw):
    if accent=='dot' or x<s or x>=aw-s:row[x]=m
 else:
  aw=min(w,max(2,h//3));ah=max(2,h//5);a=[bytearray(aw) for _ in range(ah)]
  for y in range(ah):
   x=round((aw-1)*(1-abs(2*y/max(1,ah-1)-1)));a[y][x]=m
   if x>0 and s>1:a[y][x-1]=m
 return a
def extend(font,tex):
 q,tid,fmt,gs,tail=font_parse(font);w,h,px=tex_parse(tex);need=[c for c in TR if c not in gs or not ink(crop(gs[c],w,h,px,fmt))]
 if not any(c in gs for c in 'GISgis'):return font,tex,0 # number-only font
 old={c:crop(g,w,h,px,fmt) for c,g in gs.items()}
 source={'Ç':('C','cedilla'),'ç':('c','cedilla'),'Ğ':('G','breve'),'ğ':('g','breve'),'İ':('I','dot'),'ı':('i','dotless'),'Ş':('S','cedilla'),'ş':('s','cedilla'),'Ö':('O','diaeresis'),'ö':('o','diaeresis'),'Ü':('U','diaeresis'),'ü':('u','diaeresis')}
 new={}
 for c in need:
  base,mark=source[c];g=list(gs[base]);mask=[bytearray(r) for r in old[base]];assert ink(mask)
  _,m=channel(fmt,g[5]);bh=len(mask);bw=len(mask[0]);above=below=0
  if mark=='dotless':
   # For all-cap glyphs i and I share the image. Otherwise omit a separated dot.
   if rect(gs['i'],w,h)!=rect(gs['I'],w,h) or gs['i'][5]!=gs['I'][5]:
    active=[bool(any(r)) for r in mask]
    spans=[];start=None
    for i,v in enumerate(active+[False]):
     if v and start is None:start=i
     elif not v and start is not None:spans.append((start,i));start=None
    if len(spans)>1:
     cut=max(spans[0][1],spans[1][0]);mask=mask[cut:];above=-cut
    else:
     # A genuine dotless stem can be derived from the uppercase I, scaled to lowercase height.
     gm=old['I'];stem=clean(gm);target=max(1,min(bh,gs['n'][11] if 'n' in gs else bh));width=min(bw,len(stem[0]));mask=[bytearray(stem[min(len(stem)-1,y*len(stem)//target)][min(len(stem[0])-1,x*len(stem[0])//width)] for x in range(width)) for y in range(target)];above=target-bh
  else:
   accent=None
   if mark=='cedilla':
    candidate='Ç' if c.isupper() else 'ç'
    if candidate in gs and ink(old[candidate]):
     src=old[candidate];baseline=gs[candidate][11];accent=clean(src[min(len(src),baseline):]); 
     if accent:
      _,am=channel(fmt,gs[candidate][5]);accent=[bytearray(round(v*m/am) for v in r) for r in accent]
   if not accent:accent=natural_marks(mask,mark,m,bh)
   if mark=='cedilla':
    lower=stamp(bw,accent,m);mask+=lower;below=len(lower)
   else:
    upper=stamp(bw,accent,m)+[bytearray(bw)];mask=upper+mask;above=len(upper)
  assert ink(mask)
  g[0]=ord(c);g[5]=0;g[7]=len(mask[0]);g[10]=len(mask);g[11]=max(0,g[11]+above);g[12]=u32(tail,0)
  new[c]=(g,mask)
 # Append a row or rows to the native atlas. Existing coordinates in texels unchanged.
 x=1;y=h+1;rowheight=0;coords={}
 for c,(g,mask) in new.items():
  bw=len(mask[0]);bh=len(mask)
  if x+bw+1>w:x=1;y+=rowheight+2;rowheight=0
  coords[c]=(x,y,x+bw,y+bh);x+=bw+2;rowheight=max(rowheight,bh)
 nh=((y+rowheight+1+3)//4)*4
 px += [bytearray(w) for _ in range(nh-h)]
 for c,(g,mask) in new.items():
  xx,yy,x2,y2=coords[c]
  for iy,row in enumerate(mask):px[yy+iy][xx:x2]=row
  gs[c]=tuple(g)
 for c,g in list(gs.items()):
  xy=coords[c] if c in coords else rect(g,w,h)
  g=list(g);g[1:5]=[xy[0]/w,xy[1]/nh,xy[2]/w,xy[3]/nh];gs[c]=tuple(g)
 head=bytearray(font[:q+16]);struct.pack_into('>I',head,q+12,len(gs))
 result=bytes(head)+b''.join(struct.pack('>H4f7bH',*gs[c]) for c in sorted(gs))+tail
 out=tex_make(tex,px);assert font_parse(result)[1:3]==(tid,fmt)
 import os
 if os.environ.get("SF8P01_RENDER_GENERATED")!="1":
  from font_varliklari import apply
  result,out=apply(font,tex,result,out)
 return result,out,len(new)

