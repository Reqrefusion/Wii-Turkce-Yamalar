"""Native painted English menu atlas labels; BPE child capacity and parent geometry remain fixed."""
import csv,struct,hashlib,collections,functools
import native_editable as E
from PIL import Image,ImageFont,ImageDraw,ImageFilter
from gfx_native import descriptor,index,setindex,masks
from gfx_boot import pak
from bpe_native import blocks,compress
def decompress(b):return b''.join(r for _,r,_,_ in blocks(b))
def read_rows(root):
 for r in csv.DictReader((root/'ceviri/grafik_menu.csv').open(encoding='utf-8-sig',newline='')):
  yield [int(r[k]) if k in ('member','child','slot','texture','x0','y0','x1','y1') else r[k] for k in ('member','child','slot','texture','x0','y0','x1','y1','EN','TR','style','sha256')]
def build_menu(root,source):
 g=collections.defaultdict(list)
 for r in read_rows(root):g[r[0]].append(r)
 result={}
 with source.open('rb') as f:
  assert f.read(4)==b'AFS\0'
  for m,rs in g.items():
   f.seek(8+8*m);a,z=struct.unpack('<II',f.read(8));f.seek(a);raw=f.read(z);assert 450<=m<=480 and len(raw)==z
   new=make(raw,rs);assert len(new)==z
   pad=(-z)%32
   if pad:
    f.seek(8+8*(m+1));nxt=struct.unpack('<I',f.read(4))[0];assert a+z+pad<=nxt
    f.seek(a+z);new+=f.read(pad);assert len(new)==z+pad
   result[m]=(a,new)
 return result
def paint(b,r):
 _,c,s,k,x0,y0,x1,y1,en,tr,style,sha=r;po,sz,w,h,fmt,pal=descriptor(b,k);N=len(pal)//2
 W=x1-x0;H=y1-y0;ct=collections.Counter(index(b,po,w,fmt,x,y) for y in range(y0,y1) for x in range(x0,x1));active=sorted(ct)
 meta={'row':r,'texture':[w,h,fmt],'palette_sha256':E.sha(bytes(v for pair in pal for v in pair)),'source_active':active}
 if style.startswith('shadow:'):
  E.shadow(meta)
  # The source secondary texture is exclusively a blur shadow of its neighboring label.
  # Read the already-translated primary's visible secondary alpha; retain shadow palettes.
  src=int(style.split(':')[1]);so,_,sw,sh,sfmt,sp=descriptor(b,src);sn=len(sp)//2
  assert (sw,sh)==(w,h) and all(pal[j+N][0]==0 or pal[j+N][1]==0 for j in active)
  mask=Image.frombytes('L',(w,h),bytes(min(255,sp[index(b,so,w,sfmt,x,y)+sn][1]*2) for y in range(h) for x in range(w)))
  mask=mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.0))
  # The source label shadow is wholly contained in the source rectangle. Outside bytes unchanged.
  lut=[min(active,key=lambda j:abs(pal[j+N][1]-v/2)+(0.001 if pal[j+N][1]==0 and pal[j][1]<255 else 0)) for v in range(256)]
  for y in range(y0,y1):
   for x in range(x0,x1):
    old=index(b,po,w,fmt,x,y);v=mask.getpixel((x,y))
    if v<=1 and pal[old+N][1]==0:continue
    setindex(b,po,w,fmt,x,y,lut[v])
  return

 if style.startswith('white') or style=='tilt':
  bg=min(range(N),key=lambda i:(pal[i][0]-255)**2+(pal[i][1]-255)**2+(pal[i+N][0]-255)**2+pal[i+N][1]**2-0.00001*ct[i]);active=sorted(set(active)|{bg})
 elif 'panel' in style:
  bg=max(active,key=lambda i:ct[i])
 elif style.startswith('flat'):
  bg=index(b,po,w,fmt,w-1,(y0+y1)//2);active=sorted(set(active)|{bg})
 else:bg=min(active,key=lambda i:pal[i][1]+pal[i+N][1]+pal[i][0]+pal[i+N][0])
 # Native selected/unselected palettes encode different intensity and alpha in both banks.
 fg=max(active,key=lambda i:pal[i][0]*pal[i][1]+pal[i+N][0]*pal[i+N][1] if pal[i+N][1]>0 else -1)
 edge=max((i for i in active if i!=bg and pal[i+N][1]>=min(80,pal[fg+N][1]) and pal[i][0]<pal[fg][0]//2),key=lambda i:ct[i],default=fg)
 if style.startswith('white') or style=='tilt':
  vis=lambda i:255-(255-pal[i][0])*pal[i][1]/255
  candidates=[i for i in active if i!=bg and pal[i][1]>=32 and pal[i+N][1]>=16] or [i for i in active if i!=bg]
  edge=min(candidates,key=lambda i:vis(i)+0.10*(255-pal[i+N][1]))
  # Fill remains a visible source gray rather than fully white; same palette pair.
  target=max(150,min(218,vis(edge)+65))
  fg=min(candidates,key=lambda i:abs(vis(i)-target)+0.08*(127-pal[i+N][1]))

 if style.endswith('header'):
  fg=max(active,key=lambda i:(pal[i+N][1],-pal[i+N][0],pal[i][1]));edge=fg
 fore=(*pal[fg],*pal[fg+N]);border=(*pal[edge],*pal[edge+N]);back=(*pal[bg],*pal[bg+N]);vector={i:(*pal[i],*pal[i+N]) for i in active}
 def render():
  if style=='tilt':
   a,o=masks(tr,max(2,W-8),max(2,round(H*0.60)),'metal')
   a=a.rotate(12,expand=True,resample=Image.Resampling.BICUBIC);o=o.rotate(12,expand=True,resample=Image.Resampling.BICUBIC)
   wh=(min(W,a.width),min(H,a.height));a=a.resize(wh,Image.Resampling.LANCZOS);o=o.resize(wh,Image.Resampling.LANCZOS)
   A=Image.new('L',(W,H));O=Image.new('L',(W,H));xy=((W-wh[0])//2,(H-wh[1])//2);A.paste(a,xy);O.paste(o,xy);a,o=A,O
  elif style.startswith('compact'):
   f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',192);bb=f.getbbox(tr,stroke_width=8)
   a=Image.new('L',(bb[2]-bb[0],bb[3]-bb[1]));o=Image.new('L',a.size);xy=(-bb[0],-bb[1]);ImageDraw.Draw(a).text(xy,tr,font=f,fill=255);ImageDraw.Draw(o).text(xy,tr,font=f,fill=255,stroke_width=8,stroke_fill=255)
   wh=(min(W-1,max(1,round(a.width*(H-2)/a.height))),max(1,H-2));a=a.resize(wh,Image.Resampling.LANCZOS);o=o.resize(wh,Image.Resampling.LANCZOS)
   A=Image.new('L',(W,H));O=Image.new('L',(W,H));xy=((W-wh[0])//2,1);A.paste(a,xy);O.paste(o,xy);a,o=A,O
  else:a,o=masks(tr,W,H,'bold')
  if style.endswith('left') or style.endswith('right'):
   box=o.getbbox()
   if box:
    a1=Image.new('L',(W,H));o1=Image.new('L',(W,H));xx=W-(box[2]-box[0]) if style.endswith('right') else 0;a1.paste(a.crop(box),(xx,box[1]));o1.paste(o.crop(box),(xx,box[1]));a,o=a1,o1
  return a,o
 a,o=E.get('menu',meta,render)
 a=a.load();o=o.load()
 @functools.lru_cache(None)
 def choose(A,O):
  if not O:return bg
  q=tuple((A*f+(O-A)*e+(255-O)*b)/255 for f,e,b in zip(fore,border,back))
  return min(active,key=lambda i:sum((x-y)**2 for x,y in zip(q,vector[i])))
 for y in range(H):
  for x in range(W):
   A=a[x,y];O=max(A,o[x,y])
   if style.startswith('compact'):
    A=min(255,round(A/85)*85);O=min(255,round(O/85)*85)
   setindex(b,po,w,fmt,x+x0,y+y0,choose(A,O))
def make(raw,rows):
 if all(r[1]==-1 for r in rows):
  prefix=struct.pack('>II',1,8)
  return make(prefix+raw,[[r[0],0,*r[2:]] for r in rows])[8:]
 out=bytearray(raw);g=collections.defaultdict(lambda:collections.defaultdict(list))
 for r in rows:g[r[1]][r[2]].append(r)
 for c,childoff,child in pak(raw):
  if c not in g:continue
  bank=decompress(child);new=bytearray(bank)
  for s,a,q in pak(bank):
   if s not in g[c]:continue
   b=bytearray(q);assert all(r[-1]==hashlib.sha256(q).hexdigest() for r in g[c][s])
   for r in g[c][s]:paint(b,r)
   new[a:a+len(q)]=b
  encoded=compress(child,bytes(new));assert len(encoded)<=len(child),(c,len(encoded),len(child));out[childoff:childoff+len(child)]=encoded.ljust(len(child),b'\0')
 return bytes(out)
