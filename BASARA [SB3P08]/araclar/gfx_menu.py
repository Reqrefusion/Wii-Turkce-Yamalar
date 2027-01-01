import numpy as np
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv,json
from collections import defaultdict
FONTS=Path('C:/Windows/Fonts')
F={'serif':'timesbd.ttf','italic':'timesbi.ttf','sans':'arialbd.ttf','brush':'segoeprb.ttf','brush_title':'segoeprb.ttf','italic_dark':'timesbi.ttf','brush_dark_outline':'segoeprb.ttf','sans_dark':'arialbi.ttf'}
def visual_colors(im):
 a=np.asarray(im);v=a[a[:,:,3]>170,:3]
 if not len(v):v=a[a[:,:,3]>30,:3]
 assert len(v)
 c=v.astype(int);sat=c.max(1)-c.min(1);l=c.mean(1)
 colored=sat>36
 if colored.mean()>0.14:
  fill=tuple(np.median(c[colored],axis=0).astype(int))
  pale=(l>186)&(~colored)
  outline=(245,244,237) if pale.mean()>0.09 else tuple(np.percentile(c,10,axis=0).astype(int))
 else:
  fill=tuple(np.percentile(c,85,axis=0).astype(int));outline=tuple(np.percentile(c,10,axis=0).astype(int))
 if np.linalg.norm(np.array(fill)-outline)<38:outline=(20,20,20)
 return fill,outline
def render_rect(src,style,tr):
 a=np.asarray(src);ys,xs=np.where(a[:,:,3]>5);assert len(xs)
 x,y,X,Y=int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)
 w,h=X-x,Y-y
 fill,outline=visual_colors(src)
 # keep old visible cell envelope and preserve relative alignment. Render supersampled for smooth edge.
 S=3;sw=max(1,min(2,round(h/27))) if style.startswith('brush') else 1
 n=round(h*S*1.3);
 if style in ('italic_dark','sans_dark'):fill=outline=(0,0,0);sw=0
 if style=='brush_dark_outline':fill=(0,0,0);outline=(255,255,255)
 lines=tr.replace('\\n','\n')
 safe=(max(2,w-2)*S,max(2,h-2)*S)
 # Fit font to original cell, not alter sprite coordinates or adjacent art.
 while n>4:
  font=ImageFont.truetype(str(FONTS/F[style]),n)
  dummy=ImageDraw.Draw(Image.new('L',(1,1)));bb=dummy.multiline_textbbox((0,0),lines,font=font,stroke_width=sw*S,spacing=-1*S,align='center')
  W,H=round(bb[2]-bb[0]+.5),round(bb[3]-bb[1]+.5)
  if W<=safe[0] and H<=safe[1]:break
  n-=1
 assert n>4
 im=Image.new('RGBA',(W+2*S,H+2*S));d=ImageDraw.Draw(im);d.multiline_text((S-bb[0],S-bb[1]),lines,font=font,fill=(*fill,255),stroke_width=sw*S,stroke_fill=(*outline,255),spacing=-1*S,align='center')
 bb=im.getbbox();assert bb;im=im.crop(bb)
 # If source is elongated stylized, modest resize width only for readable lettering, centered on old sprite.
 tw=min(w,round(im.width/S));th=min(h,round(im.height/S))
 if tw< w*.8 and style.startswith('brush'):tw=min(w,round(tw*1.2))
 if style=='brush_title':th=min(h,round(th*1.35))
 im=im.resize((tw,th),Image.Resampling.LANCZOS)
 out=Image.new('RGBA',src.size);out.alpha_composite(im,(x+(w-tw)//2 if abs(x-(src.width-X))<max(8,src.width//8) else (x if x<src.width-X else X-tw),y+(h-th)//2))
 return out
def render(src,rows):
 out=src.copy()
 for r in rows:
  x,y,X,Y=map(int,r['rect'].split(';'))
  part=src.crop((x,y,X,Y))
  if r['style']=='fold':
   assert part.size==(256,68)
   strip=Image.new('RGBA',(512,34));strip.paste(part.crop((0,0,256,34)),(0,0));strip.paste(part.crop((0,34,256,68)),(256,0))
   translated=render_rect(strip,'italic',r['TR']);fold=Image.new('RGBA',(256,68));fold.paste(translated.crop((0,0,256,34)),(0,0));fold.paste(translated.crop((256,0,512,34)),(0,34));out.paste(fold,(x,y))
  elif r['style'].startswith('panel_'):
   # Text inside a genuine flat, nonopaque panel. Recover the precise source backing
   # from the leftmost clean pixel on each scanline, preserving all panel boundaries.
   a=np.asarray(part).copy();back=np.broadcast_to(a[:,:1,:],a.shape).copy()
   assert np.all(back[:,:,:3].max(2)-back[:,:,:3].min(2)==0)
   stable=(np.all(a==back,axis=2)).mean();assert stable>0.50
   diff=np.any(a!=back,axis=2)
   # Exclude any nontext panel border from the text mask by the source region bounds.
   alpha=np.where(diff,np.clip((a[:,:,:3].max(2).astype(int)-back[:,:,:3].max(2).astype(int))*2,0,255),0).astype('uint8')
   assert alpha.max()>180
   fg=a.copy();fg[:,:,3]=alpha
   if r['style']=='panel_italic':
    # Native label is left-aligned small italic lettering; keep cap height, no bold outline.
    ys,xs=np.where(alpha>12);a0,b0,c0,d0=int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)
    font=ImageFont.truetype(str(FONTS/'timesi.ttf'),128);bb=font.getbbox(r['TR'])
    ink=Image.new('RGBA',(bb[2]-bb[0]+8,bb[3]-bb[1]+8))
    ImageDraw.Draw(ink).text((4-bb[0],4-bb[1]),r['TR'],font=font,fill=(255,255,255,255))
    ink=ink.crop(ink.getbbox());hh=d0-b0;ww=min(part.width-a0-1,max(2,round(ink.width*hh/ink.height)))
    ink=ink.resize((ww,hh),Image.Resampling.LANCZOS)
    translated=Image.new('RGBA',part.size);translated.alpha_composite(ink,(a0,b0))
   else:translated=render_rect(Image.fromarray(fg,'RGBA'),r['style'].removeprefix('panel_'),r['TR'])

   # Restore exact row-by-row backing only where a real text cell differs.
   bg=Image.fromarray(back,'RGBA');bg.alpha_composite(translated)
   p=np.asarray(bg).copy();used=diff| (np.asarray(translated)[:,:,3]>0)
   p[~used]=a[~used];out.paste(Image.fromarray(p,'RGBA'),(x,y))
  elif r['style']=='sans_white':
   # Source is an isolated speech bubble with genuinely uniform white backing.
   a=np.asarray(part).copy();assert a[:,:,3].min()>=252 and np.all(a[:,:,:3].max(2)-a[:,:,:3].min(2)==0)
   fg=a.copy();fg[:,:,3]=(255-a[:,:,:3].min(2)).astype('uint8');fg[:,:,:3]=0
   translated=render_rect(Image.fromarray(fg,'RGBA'),'sans_dark',r['TR'])
   blank=Image.new('RGBA',part.size,(255,255,255,255));blank.alpha_composite(translated)
   out.paste(blank,(x,y))
  else:out.paste(render_rect(part,r['style'],r['TR']),(x,y))
 return out

from format import GAME,item
from texture_codec import sha,decode,encode
PATH=GAME/'ceviri/gfx_labels.csv'

def load():
 groups=defaultdict(list)
 for r in csv.DictReader(PATH.open(encoding='utf-8-sig',newline='')):
  assert r['asset'].startswith('id\\texture\\eng\\') and r['EN']!=r['TR'] and r['TR']
  groups[r['asset']].append(r)
 for k,rr in groups.items():
  assert len({(r['source_sha256'],r['palette_sha256'],r['copies']) for r in rr})==1
 return groups

def patch(raw,pal,rows):
 from native_assets import apply
 return apply(raw,pal,rows)

def patch_procedural(raw,pal,rows):
 assert sha(raw)==rows[0]['source_sha256'] and (sha(pal) if pal else '')==rows[0]['palette_sha256']
 original=decode(raw,pal); image=render(original,rows); mask=np.zeros((original.height,original.width),bool)
 for row in rows:
  x,y,X,Y=map(int,row['rect'].split(';'));assert 0<=x<X<=original.width and 0<=y<Y<=original.height and not mask[y:Y,x:X].any()
  mask[y:Y,x:X]=True
 # Avoid changing transparent color if the source and output both have alpha zero.
 mask &= ((np.asarray(original)[:,:,3]>0)|(np.asarray(image)[:,:,3]>0))
 for row in rows:
  if row['style']=='sans_white' or row['style'].startswith('panel_'):
   x,y,X,Y=map(int,row['rect'].split(';'));mask[y:Y,x:X] &= np.any(np.asarray(original)[y:Y,x:X]!=np.asarray(image)[y:Y,x:X],axis=2)
 out=encode(raw,pal,image,mask);assert out!=raw and len(out)==len(raw)
 return out
