"""Native MTD font atlas expansion; original glyph IDs/pixel indices and metrics preserved."""
from madworld_codec import *
TURKISH='çÇğĞıİöÖşŞüÜ'
TUPPER=str.maketrans('ıiğüşöç','IİĞÜŞÖÇ')
def style_list(m):
 bold=styles(m);return [int(i>=bold) for i in range(len(m))]
def template_bank():
 bank={}
 for name,ms,mt,db,fb,p in packs():
  r,m,im,c,meta=mtd(fb)
  if not r:continue
  chars=MAPS[name];pal=meta[4];ss=style_list(m)
  for i,g,rect in c:
   ch=chars[i];st=ss[i];gray=g.point([pal[v] if v<16 else 0 for v in range(256)])
   bank.setdefault((st,ch),(gray,m[i][2:]))
 return bank
def base_glyph(bank,st,c):
 if (st,c) in bank:
  g,metric=bank[st,c];return g.copy(),metric
 if st==1:
  up=c.translate(TUPPER).upper()
  if (1,up) in bank:
   g,metric=bank[1,up];return g.copy(),metric
 if (0,c) in bank:
  g,metric=bank[0,c];return g.copy(),metric
 raise KeyError((st,c))
def dot(im,x,y):
 # Hand-drawn 3px antialiased mark matched to the native mask.
 for yy,row in enumerate(((80,210,80),(210,255,210),(80,210,80))):
  for xx,val in enumerate(row):
   if 0<=x+xx<im.width and 0<=y+yy<im.height:
    im.putpixel((x+xx,y+yy),max(im.getpixel((x+xx,y+yy)),val))
def make_glyph(bank,st,c):
 # Existing native characters from any English MTD take precedence.
 if (st,c) in bank:return base_glyph(bank,st,c)
 if c in TURKISH or c in 'âÂîÎûÛ':
  bases=dict(zip('çÇğĞıİöÖşŞüÜâÂîÎûÛ','cCgGiIoOsSuUaAiIuU'))
  g,metric=base_glyph(bank,st,'I' if c=='ı' and st==1 else bases[c]);w,h=g.size
  if c=='ı':
   if st==0:
    # Native lowercase i includes a detached dot above the x-height.
    ImageDraw.Draw(g).rectangle((0,0,w,10),fill=0)
   return g,(float(w),float(h))
  box=g.point(lambda v:255 if v>64 else 0).getbbox();assert box
  if c in 'çÇşŞ':
   # Append a small cedilla beneath body; baseline of the native descender stays aligned.
   ext=max(h,box[3]+5);out=Image.new('L',(w,ext));out.paste(g,(0,0))
   cx=(box[0]+box[2])//2;yy=box[3]-1
   pattern=((0,180,255,0,0),(0,80,240,0,0),(0,0,180,245,0),(0,80,130,240,0),(0,245,255,110,0))
   for a,row in enumerate(pattern):
    for b,v in enumerate(row):
     xx=cx-2+b;y=yy+a
     if 0<=xx<w and y<ext:out.putpixel((xx,y),max(out.getpixel((xx,y)),v))
   g=out
  elif c in 'öÖüÜ':
   y=max(0,box[1]-5);mid=(box[0]+box[2])//2
   dot(g,mid-5,y);dot(g,mid+2,y)
  elif c=='İ':
   y=max(0,box[1]-5);dot(g,(box[0]+box[2])//2-1,y)
  elif c in 'ğĞ':
   y=max(0,box[1]-5);x=(box[0]+box[2])//2-3
   pat=((230,0,0,0,0,230),(220,120,0,0,120,220),(70,230,200,200,230,70))
   for a,row in enumerate(pat):
    for b,v in enumerate(row):
     xx=x+b;yy=y+a
     if 0<=xx<g.width and 0<=yy<g.height:g.putpixel((xx,yy),max(g.getpixel((xx,yy)),v))
  else:
   y=max(0,box[1]-5);mid=(box[0]+box[2])//2
   for a,b in [(0,0),(1,-1),(1,1),(2,-2),(2,2)]:
    x=mid+b;yy=y+a
    if 0<=x<g.width and 0<=yy<g.height:g.putpixel((x,yy),255)
  assert g.getbbox()
  return g,(float(g.width),float(g.height))
 # Sound-alike typographic punctuation copies the native shape if present.
 alias={'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-','‑':'-','…':'.'}
 if c in alias:
  try:return base_glyph(bank,st,alias[c])
  except KeyError:pass
 try:return base_glyph(bank,st,c)
 except KeyError:pass
 # Non-native symbols still receive actual raster glyphs in the matching height.
 fontpath='C:/Windows/Fonts/arialbi.ttf' if st else 'C:/Windows/Fonts/comic.ttf'
 if not Path(fontpath).exists():fontpath='C:/Windows/Fonts/arial.ttf'
 font=ImageFont.truetype(fontpath,21 if st==0 else 20);bbox=font.getbbox(c,anchor='ls')
 left,top,right,bottom=bbox;w=max(4,right-left+4);h=max(24 if st else 27,bottom-top+6)
 from fontTools.ttLib import TTFont
 assert ord(c) in TTFont(fontpath).getBestCmap(),repr(c)
 g=Image.new('L',(w,h));ImageDraw.Draw(g).text((2-left,(h-3)-bottom),c,font=font,fill=255,anchor='ls')
 assert g.getbbox(),repr(c)
 return g,(float(w),float(h))
def requested(text):
 st=None;at=0;out=set()
 for m in CTR.finditer(text):
  for ch in text[at:m.start()]:
   if ch==' ':continue
   assert st in (0,1),(repr(ch),text);out.add((st,ch))
  tag=m.group()
  if tag.startswith('[[F'):st=int(tag[3])
  at=m.end()
 for ch in text[at:]:
  if ch!=' ':assert st in (0,1);out.add((st,ch))
 return out
def expand(name,d,texts,bank,generated=False):
 rows,met,im,crops,meta=mtd(d);tex,hpos,palpos,off,palette,texture_end=meta
 oldchars=MAPS[name];ss=style_list(met);oldn=len(rows);w,h=im.size
 want=set().union(*(requested(t) for t in texts))
 for st in {st for st,c in want}:want.update((st,c) for c in TURKISH)
 lookup={}
 for i,(st,ch) in enumerate(zip(ss,oldchars)):lookup.setdefault((st,ch),i)
 missing=sorted(want-set(lookup))
 if not missing:return d,list(oldchars),ss,lookup
 # Lay new glyphs in blank rows appended to the native texture; preserve old indices exactly.
 saved=None
 if not generated:
  from mtd_assets import glyph_inputs
  saved=glyph_inputs(name,d,missing)
 alloc=[];x=2;y=h+2;rowh=0
 for st,ch in missing:
  g,metric=make_glyph(bank,st,ch) if saved is None else saved[st,ch];gw,gh=g.size;assert gw+4<w
  if x+gw+2>w:x=2;y+=rowh+4;rowh=0
  alloc.append((st,ch,g,metric,x,y));x+=gw+4;rowh=max(rowh,gh)
 nh=1
 while nh<y+rowh+2:nh*=2
 assert nh<=1024 and nh>=h
 canvas=Image.new('L',(w,nh));canvas.paste(im,(0,0))
 nrows=[];nmet=list(met);nchars=list(oldchars);ns=list(ss)
 for i,_,u,v,U,V in rows:nrows.append((i,rows[i][1],u,v*h/nh,U,V*h/nh))
 for st,ch,g,metric,x,y in alloc:
  gid=len(nrows);assert gid<0x1000
  quant=[min(range(16),key=lambda k:abs(palette[k]-v)) for v in range(256)]
  indices=g.point(quant) if saved is None else g;assert indices.getbbox() and indices.getextrema()[1]<=15
  canvas.paste(indices,(x,y));gw,gh=g.size
  nrows.append((gid,0,x/w,y/nh,(x+gw)/w,(y+gh)/nh));nmet.append((gid,0,*metric))
  nchars.append(ch);ns.append(st);lookup[(st,ch)]=gid
 n=len(nrows);uvend=12+20*n
 old_uvend=u32(d,0);old_end=old_uvend+12+12*oldn
 assert not any(d[old_end:tex])
 outtex=max(tex,((uvend+12+12*n+4095)//4096)*4096)
 out=bytearray(struct.pack('>3I',uvend,outtex,n))
 out+=b''.join(struct.pack('>HH4f',*r) for r in nrows)
 out+=struct.pack('>I',n)+d[old_uvend+4:old_uvend+12]
 out+=b''.join(struct.pack('>HH2f',*r) for r in nmet);assert len(out)<=outtex
 out+=bytes(outtex-len(out))
 tpl=bytearray(d[tex:tex+off]);struct.pack_into('>H',tpl,hpos,nh);out+=tpl
 pix=canvas.tobytes()
 for yy in range(0,nh,8):
  for xx in range(0,w,8):
   for j in range(8):
    for k in range(0,8,2):
     a=(yy+j)*w+xx+k;out.append((pix[a]<<4)|pix[a+1])
 out+=d[tex+texture_end:]
 newrows,newmet,newim,newc,newmeta=mtd(out)
 assert newmet[:oldn]==met and newim.crop((0,0,w,h)).tobytes()==im.tobytes()
 assert all(newc[i][2]==crops[i][2] and newc[i][1].tobytes()==crops[i][1].tobytes() for i in range(oldn))
 assert all(newc[i][1].getbbox() for i in range(oldn,n))
 return bytes(out),nchars,ns,lookup

