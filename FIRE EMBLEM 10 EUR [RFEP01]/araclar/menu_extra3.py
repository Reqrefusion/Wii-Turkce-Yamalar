'''Compose four faction labels in the already patched Jyokyo archives.'''
import csv,collections,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import menu_extra2 as N
import native_graphics_inputs as NI

ROOT=N.ROOT;SOURCE=N.SOURCE
def rows(root=ROOT):
 from menu_rows import read_menu
 return read_menu(root,'extra3')

def draw(src,text):
 w,h=src.size;bb=src.getchannel('A').getbbox();assert bb; x,y,X,Y=bb
 # Dominant source ink, excluding black shadow/outline; preserve faction hue.
 ink=collections.Counter((r,g,b) for r,g,b,a in src.getdata() if a>=128 and max(r,g,b)-min(r,g,b)>=16)
 base=ink.most_common(1)[0][0]
 font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf'),100)
 box=font.getbbox(text);mask=Image.new('L',(box[2]-box[0]+20,box[3]-box[1]+20));ImageDraw.Draw(mask).text((10-box[0],10-box[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox())
 nh=min(h-2,max(6,Y-y-2));nw=min(w-2,max(1,round(mask.width*nh/mask.height)))
 if nw<round(mask.width*nh/mask.height)*.74:
  nh=max(6,round(nh*nw/(mask.width*nh/mask.height*.74)));nw=min(w-2,max(1,round(mask.width*nh/mask.height)))
 layer=Image.new('L',(w,h));xx=max(1,min(w-nw-1,x+1));yy=max(1,min(h-nh-1,y+1))
 layer.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(xx,yy));shadow=layer.filter(ImageFilter.MaxFilter(3))
 fg=layer.load();edge=shadow.load();out=Image.new('RGBA',(w,h));px=out.load()
 for yy in range(h):
  for xx in range(w):
   a=fg[xx,yy];s=edge[xx,yy]
   if s:px[xx,yy]=tuple(round(c*a/s) for c in base)+(s,)
 return out

def apply(base,root=ROOT,source=SOURCE):
 rr=rows(root);assert len(rr)==8;groups=collections.defaultdict(list)
 for r in rr:groups[r['path']].append(r)
 assert len(groups)==2
 result=dict(base)
 for path,rs in groups.items():
  packed=(source/path).read_bytes();old=N.lz10(packed);first=N.lz10(base[path]);assert len(old)==len(first);out=bytearray(first);spans=[]
  for r in rs:
   assert N.sha(packed)==r['source_sha256'];w,h,f,o,z=N.tex(old,int(r['index']));assert f==14 and (w,h,f,o,z)==tuple(int(r[k]) for k in ('width','height','format','offset','length'))
   src=old[o:o+z];assert N.sha(src)==r['texture_sha256'] and first[o:o+z]==src
   b=N.encode(NI.expected('extra3',r,src,lambda:draw(N.decode(src,w,h,f),r['TR'])),src,f);assert b!=src and len(b)==z
   out[o:o+z]=b;spans.append((o,o+z))
  assert all(a[1]<=b[0] for a,b in zip(sorted(spans),sorted(spans)[1:]))
  result[path]=N.compress(bytes(out));assert N.lz10(result[path])==bytes(out)
 return result
