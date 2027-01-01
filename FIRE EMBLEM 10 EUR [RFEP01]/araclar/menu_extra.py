"""Source-proven pure RGB5A3/RGBA8 text labels in the normal and wide menus."""
import csv,hashlib,struct,collections,os
import native_graphics_inputs as NI
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from font_tr import lz10,compress
import graphics_menu as G
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RFEP01/menugfx/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def tex(b,i):
 assert b[:4]==bytes.fromhex('0020af30');n,t=struct.unpack_from('>II',b,4);assert 0<=i<n
 hdr,pal=struct.unpack_from('>II',b,t+i*8);h,w,fmt,o=struct.unpack_from('>HHII',b,hdr);assert fmt in (5,6) and pal==0 and w%4==h%4==0
 z=w*h*(2 if fmt==5 else 4);assert o+z<=len(b);return w,h,fmt,o,z

def decode(q,w,h,fmt):
 if fmt==5:return G.decode(q,w,h)
 im=Image.new('RGBA',(w,h));p=im.load();o=0
 for y in range(0,h,4):
  for x in range(0,w,4):
   b=q[o:o+64];o+=64
   for j in range(16):p[x+j%4,y+j//4]=(b[2*j+1],b[32+2*j],b[33+2*j],b[2*j])
 assert o==len(q);return im

def encode(im,old,fmt):
 w,h=im.size;p=im.load();out=bytearray(old);oldim=decode(old,w,h,fmt);a=oldim.load();o=0
 for y in range(0,h,4):
  for x in range(0,w,4):
   for j in range(16):
    xx=x+j%4;yy=y+j//4;R,g,b,A=p[xx,yy]
    if (A==0 or (fmt==5 and round(A*7/255)==0)) and a[xx,yy][3]==0:continue
    if fmt==5:out[o+2*j:o+2*j+2]=G.rgb5a3_encode(R,g,b,A).to_bytes(2,'big')
    else:out[o+2*j:o+2*j+2]=bytes((A,R));out[o+32+2*j:o+34+2*j]=bytes((g,b))
   o+=32 if fmt==5 else 64
 return bytes(out)

def draw(src,text,style):
 w,h=src.size;alpha=src.getchannel('A');maximum=max(alpha.getdata());assert maximum>80
 # Source-proven pure transparent label; preserve transparent background, hue and placement.
 bb=alpha.point(lambda a:255 if a>=max(32,round(maximum*.22)) else 0).getbbox();assert bb
 x,y,X,Y=bb;data=list(src.getdata());cols=collections.Counter((r,g,b) for r,g,b,a in data if a>=round(maximum*.85));assert cols
 base=cols.most_common(1)[0][0]
 if style=='ordinal':fontname='georgiaz.ttf';outline=1;edge=(110,65,37)
 elif style=='record':fontname='arialbd.ttf';outline=1;edge=(0,0,0)
 elif style=='status':fontname='arialbd.ttf';outline=1;edge=(146,126,99)
 elif style=='detail':fontname='arialbd.ttf';outline=1;edge=(57,82,90)
 elif style=='experience':fontname='arial.ttf';outline=3;edge=(202,202,194)
 else:fontname='arialbd.ttf';outline=0;edge=base
 font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts',fontname),100);box=font.getbbox(text);mask=Image.new('L',(box[2]-box[0]+20,box[3]-box[1]+20));ImageDraw.Draw(mask).text((10-box[0],10-box[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox())
 nh=max(6,Y-y-2*outline);natural=round(mask.width*nh/mask.height);nw=min(w-2*outline,max(1,natural))
 if nw<natural*.58:nh=max(6,round(nh*nw/(natural*.58)))
 nw=min(w-2*outline,max(1,round(mask.width*nh/mask.height)))
 glyph=mask.resize((nw,nh),Image.Resampling.LANCZOS);layer=Image.new('L',(w,h));xx=max(outline,min(w-nw-outline,(x+X-nw)//2 if style=='ordinal' else x));yy=max(outline,min(h-nh-outline,(y+Y-nh)//2));layer.paste(glyph,(xx,yy));shadow=layer.filter(ImageFilter.MaxFilter(2*outline+1)) if outline else layer
 canvas=Image.new('RGBA',(w,h));ip=canvas.load();mp=layer.load();sp=shadow.load()
 if style=='experience':
  # The original dark glyphs have alpha around52 and a pale translucent glow.
  glow=shadow.filter(ImageFilter.GaussianBlur(1.8));gp=glow.load()
  for yy in range(h):
   for xx in range(w):
    a=mp[xx,yy]/255;g=gp[xx,yy]/255
    if a>0.65:ip[xx,yy]=(15,14,11,52)
    elif g>0:ip[xx,yy]=(202,202,194,round(125*g))
  return canvas
 for yy in range(h):
  for xx in range(w):
   a=mp[xx,yy]/255;s=sp[xx,yy]/255;oa=s*maximum
   if s==0:continue
   fg=base
   if style=='ordinal':
    # retain the gold-to-copper vertical source color gradient, sampled from source ink.
    colors=[(r,g,b) for r,g,b,A in src.crop((0,yy,w,yy+1)).getdata() if A>=round(maximum*.85) and r>g and g>b]
    if colors:fg=tuple(round(sum(c[k] for c in colors)/len(colors)) for k in range(3))
   ratio=a/s;rgb=tuple(round(fg[k]*ratio+edge[k]*(1-ratio)) for k in range(3));ip[xx,yy]=rgb+(round(oa),)
 return canvas

def rows(root):
 from menu_rows import read_menu
 return read_menu(root,'extra1')
def build(root=ROOT,source=SOURCE):
 rr=rows(root);assert len(rr)==40;groups=collections.defaultdict(list)
 for r in rr:groups[r['path']].append(r)
 assert len(groups)==10;out={};cache={}
 for path,rs in groups.items():
  packed=(source/path).read_bytes();raw=lz10(packed);new=bytearray(raw);spans=[]
  for r in rs:
   assert sha(packed)==r['source_sha256'];w,h,fmt,o,z=tex(raw,int(r['index']));assert (w,h,fmt,o,z)==tuple(int(r[k]) for k in ('width','height','format','offset','length'));a=raw[o:o+z];assert sha(a)==r['texture_sha256']
   key=(path,r['index']);b=cache.get(key)
   if b is None:b=encode(NI.expected('extra1',r,a,lambda:draw(decode(a,w,h,fmt),r['TR'],r['style'])),a,fmt);cache[key]=b
   assert len(b)==len(a) and a!=b;new[o:o+z]=b;spans.append((o,o+z))
  assert all(a[1]<=b[0] for a,b in zip(sorted(spans),sorted(spans)[1:]));out[path]=compress(bytes(new));assert lz10(out[path])==bytes(new)
 return out
