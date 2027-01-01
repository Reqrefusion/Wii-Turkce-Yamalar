"""Only English source strap warnings, flat white text rectangles; no illustration edits."""
import csv,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from format import BASE,GAME,arc,item
from texture_codec import decode,encode,meta,sha
PATH='rom/id/strap_world.arc';SOURCE=BASE/'gfxsource/files/nativeWii'
def rows():return list(csv.DictReader((GAME/'ceviri/strap_labels.csv').open(encoding='utf8',newline='')))
def render(raw,listrows):
 from native_assets import apply
 return apply(raw,None,listrows)

def render_procedural(raw,listrows):
 im=decode(raw);o,w,h,f,s=meta(raw);assert (w,h,f)==(640,480,6);out=im.copy();mask=np.zeros((h,w),bool)
 for r in listrows:
  assert sha(raw)==r['source_sha256'];x,y,X,Y=map(int,r['rect'].split(';'));assert not mask[y:Y,x:X].any();mask[y:Y,x:X]=True;src=np.array(im)[y:Y,x:X];assert (src[:,:,3]==255).all() and all((v[:,:,:3]>=245).all() for v in [src[:1],src[-1:],src[:,:1],src[:,-1:]])
  out.paste((255,255,255,255),(x,y,X,Y));draw=ImageDraw.Draw(out);fontfile='arialbd.ttf' if r['style']=='blue' else 'arial.ttf';color=(0,170,215,255) if r['style']=='blue' else (90,90,90,255);fontsize=int(r['size']);lines=r['TR'].splitlines();assert len(lines)==len(r['EN'].splitlines())
  font=ImageFont.truetype('C:/Windows/Fonts/'+fontfile,fontsize)
  while max(font.getlength(z) for z in lines)>X-x-8:fontsize-=1;assert fontsize>=17;font=ImageFont.truetype('C:/Windows/Fonts/'+fontfile,fontsize)
  x0=x+4;y0=y+2;step=(Y-y-3)//len(lines)
  for i,t in enumerate(lines):draw.text((x0,y0+i*step),t,font=font,fill=color,anchor='lt')
 return encode(raw,None,out,mask)
def build(pack_arc):
 b=(SOURCE/PATH).read_bytes();rs=rows();repl={};seen=set()
 for e in arc(b):
  a=[r for r in rs if r['asset']==e[0]]
  if not a:continue
  assert e[1]==0x241f5deb and '\\eng\\' in e[0];repl[e[5]]=render(item(b,e),a);seen.add(e[0])
 assert seen=={r['asset'] for r in rs} and len(repl)==2;return b,pack_arc(b,repl)
