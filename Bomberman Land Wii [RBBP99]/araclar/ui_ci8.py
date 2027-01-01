"""Source palette-preserving CI8 menu texture overlays; no mixed art or glyph map edits."""
import csv,math,collections
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import atlas_incele as atlas
from ui_raster import check_region
ROOT=Path(__file__).resolve().parent.parent
NAMES=('cddata.dig','cddata1.dig','cddata2.dig')
STYLES={'redmenu':((180,65,65),(255,224,224),(246,123,123)),
        'gray':((32,41,41),(230,230,230),(172,172,172)),
        'blue':((16,24,41),(156,213,255),(74,123,238)),
         'red':((16,8,8),(255,213,213),(238,139,148)),
 'scoreblue':((49,41,106),(222,222,246),(123,131,246)),
 'scoreviolet':((49,41,106),(230,205,246),(189,82,246)),
 'scorepink':((49,41,106),(246,222,222),(238,131,172)),
 'scoreblue2':((24,24,49),(238,230,246),(74,123,246)),
 'scoreviolet2':((24,24,49),(246,213,246),(213,74,246)),
 'scorepink2':((24,24,49),(246,246,246),(230,106,172)),
 'press':((24,24,49),(246,246,246),(246,156,238)),
 'results1':((0,49,98),(156,230,255),(65,172,255)),
 'results2':((49,49,98),(189,238,246),(115,205,246)),
 'soundgold':((57,106,164),(246,238,172),(238,222,74)),
 'onpink':((139,49,98),(255,213,255),(246,156,246)),
 'offblue':((41,98,172),(205,238,255),(148,213,246)),
 'playergreen':((74,123,49),(238,255,205),(213,255,139)),
 'readygreen':((0,41,32),(255,255,255),(16,172,139)),
 'gopink':((65,8,41),(255,189,230),(246,82,164)),
 'missedcyan':((0,90,90),(24,230,213),(0,148,148)),
 'lapgold':((0,0,98),(255,255,98),(255,180,74)),
 'hudgold':((16,16,8),(246,222,16),(246,156,16)),
 'hudpink':((32,16,24),(246,213,246),(255,123,255)),
 'hudcream':((16,16,8),(246,230,205),(238,222,164)),
 'combo':((49,0,0),(246,230,189),(246,123,65)),
 'speed':((82,32,41),(180,246,82),(90,230,41)),
 'totalcyan':((32,90,131),(90,246,238),(65,246,189)),
 'totalmint':((32,49,82),(197,246,205),(164,246,189)),
 'totalpurple':((65,32,98),(90,255,222),(74,246,189)),
 'skipgray':((74,82,57),(246,238,246),(189,197,189)),
 'rankpink':((90,41,32),(238,197,213),(246,106,205)),
 'optiongold':((65,49,8),(246,238,205),(230,213,49)),
 'optionred':((90,24,24),(246,222,222),(230,106,98)),
 'optionblue':((0,8,65),(106,189,230),(24,98,164)),
 'optiongray':((49,49,49),(213,213,205),(172,172,172)),
 'windowgreen':((205,205,213),(131,197,164),(82,189,131)),
 'simplewhite':((41,32,24),(255,255,246),(222,213,213)),
 'misscool':((24,106,106),(148,255,255),(32,156,164)),
 'champblue':((24,106,180),(222,246,255),(172,230,255))}
def rows():
 with (ROOT/'ceviri/ui_ci8.csv').open(encoding='utf-8-sig',newline='') as f:rr=list(csv.DictReader(f))
 assert rr and all(r['archive'] in NAMES and r['format']=='9' and r['TR'] and r['style'] in STYLES for r in rr)
 groups=collections.defaultdict(list)
 for r in rr:groups[NAMES.index(r['archive']),(int(r['group']),int(r['item']))].append(r)
 return groups
def key(r):return int(r['tpl_offset']),int(r['texture'])
def rect(r):return tuple(map(int,r['rect'].split(',')))
def pos(w,x,y):return ((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8
def palette(t):
 assert t[4]==9 and t[8]==2 and len(t[7])==512
 return [atlas.rgb5a3(int.from_bytes(t[7][i:i+2],'big')) for i in range(0,512,2)]
def image_mask(t,r):
 im=atlas.decode(t);x,y,X,Y=check_region(im,rect(r));w,h=X-x,Y-y
 import native_editable as E
 if E.use_saved():
  e,img=E.ui_img(r,'ci8');assert e['target_texture_sha256']==atlas.identity(t) and e['palette_sha256']==E.sha(t[7]) and e['source_rect']==list(rect(r))
  ox,oy=e['origin'];assert rect(r)[0]<=ox<=ox+img.width<=rect(r)[2] and rect(r)[1]<=oy<=oy+img.height<=rect(r)[3]
  return ox,oy,img
 font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',64)
 if r['EN']=='OK':h=min(h,15)
 draw=ImageDraw.Draw(Image.new('L',(1,1)));sz=4 if h<25 else 5
 z=draw.textbbox((0,0),r['TR'],font=font,stroke_width=sz);tw,th=z[2]-z[0],z[3]-z[1];assert tw>0 and th>0
 ww=max(1,min(w,round(tw*h/th)));assert ww>=round(tw*h/th*.43),(r['TR'],w,h,ww,tw*h/th)
 masks=[]
 for s in (sz,0):
  m=Image.new('L',(tw,th));ImageDraw.Draw(m).text((-z[0],-z[1]),r['TR'],font=font,fill=255,stroke_width=s,stroke_fill=255)
  masks.append(m.resize((ww,h),Image.Resampling.LANCZOS))
 outline,top,bot=STYLES[r['style']];out=Image.new('RGBA',(ww,h));px=out.load()
 for yy in range(h):
  f=yy/max(1,h-1);fg=tuple(round(u*(1-f)+v*f) for u,v in zip(top,bot))
  for xx in range(ww):
   alpha=masks[0].getpixel((xx,yy));fill=min(alpha,masks[1].getpixel((xx,yy)));mix=fill/alpha if alpha else 0
   color=tuple(round(a*(1-mix)+b*mix) for a,b in zip(outline,fg))
   px[xx,yy]=(*color,alpha)
 return (x+X-ww)//2,(y+Y-h)//2,out
def indices(t,r):
 p=palette(t);w=t[2];data=t[6];x,y,X,Y=rect(r)
 # Reuse only palette colors actually present in this source label region;
 # source transparent indices remain untouched when still transparent.
 allowed=sorted({data[pos(w,xx,yy)] for xx in range(x,X) for yy in range(y,Y)})
 empty=next(i for i in allowed if p[i][3]==0)
 ox,oy,render=image_mask(t,r)
 def pm(c):
  R,G,B,A=c
  return (R*A//255,G*A//255,B*A//255,A)
 colors={i:pm(p[i]) for i in allowed}
 @lru_cache(None)
 def nearest(c):
  v=pm(c);return min(allowed,key=lambda i:sum((a-b)**2 for a,b in zip(v,colors[i])) )
 out={}
 for yy in range(y,Y):
  for xx in range(x,X):
   old=data[pos(w,xx,yy)];new=render.getpixel((xx-ox,yy-oy)) if ox<=xx<ox+render.width and oy<=yy<oy+render.height else (0,0,0,0)
   if not new[3]:idx=old if p[old][3]==0 else empty
   else:idx=nearest(new)
   out[(xx,yy)]=idx
 return out
def patch(original,composed,rr):
 assert len(original)==len(composed)
 src={t[:2]:t for t in atlas.tpl(original)};current={t[:2]:t for t in atlas.tpl(composed)}
 out=bytearray(composed)
 for r in rr:
  t=src[key(r)];assert current[key(r)]==t and atlas.identity(t)==r['sha'] and t[2:5]==(int(r['width']),int(r['height']),9)
  for (x,y),idx in indices(t,r).items():out[t[5]+pos(t[2],x,y)]=idx
 return bytes(out)
