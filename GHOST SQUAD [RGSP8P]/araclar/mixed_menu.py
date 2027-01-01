"""Localize only optically isolated text rectangles. Native solid backing sampled, never recreate art."""
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter

SOLID={'solid_g':(0,34,17,109),'solid_m':(0,34,17,145),'solid_r':(0,17,0,109)}

def regions(style):
 assert style.startswith('mixed@')
 result=[]
 for field in style[6:].split(';'):
  x,y,X,Y,kind=field.split(',');result.append((int(x),int(y),int(X),int(Y),kind))
 return result

def render(im, text, style, fontdir):
 out=im.copy(); rr=regions(style); lines=text.splitlines();assert len(rr)==len(lines)
 mask=np.zeros((im.height,im.width),bool)
 for (x,y,X,Y,kind),s in zip(rr,lines):
  assert 0<=x<X<=im.width and 0<=y<Y<=im.height and not mask[y:Y,x:X].any();mask[y:Y,x:X]=True
  src=im.crop((x,y,X,Y));a=np.asarray(src);w,h=src.size
  if kind in SOLID:
   bg=SOLID[kind];blank=np.all(a==bg,axis=2);assert blank.sum()>=max(8,blank.size//8),'native solid backing absent';
   ink=~blank;pane=Image.new('RGBA',src.size,bg)
  else:
   ink=a[:,:,3]>0;pane=Image.new('RGBA',src.size)
  yy,xx=np.where(ink);assert len(xx)>4
  # Measure actual bright source letter rather than the low-alpha fringe.
  bright=ink&(a[:,:,0]>100)&(a[:,:,1]>90)
  if bright.any(): yy,xx=np.where(bright)
  x0,x1,y0,y1=int(xx.min()),int(xx.max()+1),int(yy.min()),int(yy.max()+1)
  serif=False
  if kind in ('time_blue','time_yellow'):
   # Native digital display: only the suffix rectangle is replaced. The clock digits and colon remain packed-byte exact.
   assert s in ('ÖÖ','ÖS')
   c=(164,230,255) if kind=='time_blue' else (255,255,172)
   # The panel's glyphs are small segment strokes, in the native digit colour.
   q=Image.new('L',(w*4,h*4));d=ImageDraw.Draw(q)
   origin_y=max(0,min(h-20,y0-1))
   for j,ch in enumerate(s):
    u=(3+j*14)*4;v=(origin_y+4)*4
    A=(u+4,v,u+28,v);B=(u+32,v+4,u+32,v+24);C=(u+32,v+32,u+32,v+52)
    D=(u+28,v+56,u+4,v+56);E=(u,v+52,u,v+32);F=(u,v+24,u,v+4);G=(u+4,v+28,u+28,v+28)
    for seg in ((A,B,C,D,E,F) if ch=='Ö' else (A,F,G,C,D)):d.line(seg,fill=255,width=8)
    if ch=='Ö':
     for dx in (8,21):d.rectangle((u+dx,v-12,u+dx+7,v-5),fill=255)
   m=q.resize((w,h),Image.Resampling.LANCZOS)
   halo=Image.new('RGBA',src.size,(0,0,0));halo.putalpha(m.filter(ImageFilter.MaxFilter(5)).point(lambda a:a*5//7));pane.alpha_composite(halo)
   glyph=Image.new('RGBA',src.size,c);glyph.putalpha(m);pane.alpha_composite(glyph)
   out.paste(pane,(x,y));continue
  if kind in ('gold','ordinal','badge_y','badge_r','badge_b','white','solid_m'):name='impact.ttf'
  elif kind=='solid_g':name='arialbd.ttf'
  else:name='arial.ttf'
  ft=ImageFont.truetype(str(fontdir/name),72)
  f=s.split('~');m=Image.new('L',src.size);glyphs=[]
  height=max(6,min(h-2,y1-y0));cell=height/len(f)
  for i,t in enumerate(f):
   L,T,R,B=ft.getbbox(t);g=Image.new('L',(R-L+8,B-T+8));ImageDraw.Draw(g).text((4-L,4-T),t,font=ft,fill=255);g=g.crop(g.getbbox());assert g.width and g.height
   H=max(5,round(cell-1));W=max(1,round(H*g.width/g.height));scale=min(1,(w-2)/W);W=max(1,round(W*scale));H=max(5,round(H*scale));H=min(H,h-2)
   left=kind in ('gold','solid_g','solid_r','ordinal') and len(f)==1
   u=max(1,min(w-W-1,x0 if left else round((x0+x1-W)/2)));v=max(1,min(h-H-1,round((y0+y1-height)/2+i*cell+(cell-H)/2)))
   m.paste(g.resize((W,H),Image.Resampling.LANCZOS),(u,v))
  def layer(rgb,alpha):
   q=Image.new('RGBA',src.size,rgb);q.putalpha(alpha);pane.alpha_composite(q)
  if kind=='gold':layer((112,15,0),m.filter(ImageFilter.MaxFilter(5)));layer((0,0,0),m.filter(ImageFilter.MaxFilter(3)));layer((255,230,160),m)
  elif kind.startswith('badge_'):
   layer((0,0,0),m.filter(ImageFilter.MaxFilter(5)));layer((255,255,255),m.filter(ImageFilter.MaxFilter(3)));layer({'badge_y':(255,220,0),'badge_r':(230,30,20),'badge_b':(20,175,255)}[kind],m)
  elif kind in ('solid_g','solid_r'):
   layer((0,0,0),m.filter(ImageFilter.MaxFilter(3)));layer((245,229,170),m)
  elif kind=='solid_m':
   q=Image.new('RGBA',src.size,(170,187,170,218));pane.paste(q,(0,0),m)
  elif kind in ('white','ordinal'):
   layer((0,0,0),m.filter(ImageFilter.MaxFilter(3)));layer((255,255,255) if kind=='white' else (255,222,145),m)
  else:
   assert kind=='plain';layer((255,255,255),m)
  out.paste(pane,(x,y))
 return out,mask
