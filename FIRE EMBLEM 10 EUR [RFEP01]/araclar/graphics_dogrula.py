"""Independent native Fire Emblem title/menu graphic verifier."""
import csv,hashlib,struct,collections
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from font_tr import lz10
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RFEP01/gfxsource/files'
def digest(v):return hashlib.sha256(v).hexdigest()
def records(b):
 assert b[:4]==b'\x00\x20\xaf\x30';count,off=struct.unpack_from('>II',b,4)
 result=[]
 for i in range(count):
  header,palette=struct.unpack_from('>II',b,off+i*8)
  height,width,fmt,start=struct.unpack_from('>HHII',b,header)
  result.append((width,height,fmt,start,palette,header))
 return result
def pixels(raw,w,h):
 # Independent addressing directly from position rather than producer's tile walk.
 def get(x,y):
  off=2*((y//4)*(w//4)*16+(x//4)*16+(y%4)*4+x%4)
  v=int.from_bytes(raw[off:off+2],'big')
  if v>>15:return tuple(round(n*255/31) for n in ((v>>10)&31,(v>>5)&31,v&31))+(255,)
  return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,round((v>>12)*255/7))
 return Image.frombytes('RGBA',(w,h),bytes(c for y in range(h) for x in range(w) for c in get(x,y)))
def check_line(old,new,text,rect,kind):
 x,y,X,Y=rect;before=old.crop(rect);after=new.crop(rect)
 a=before.getchannel('A').getbbox();b=after.getchannel('A').getbbox();assert a and b
 assert abs(a[1]-b[1])<=2 and b[3]<=a[3]+2 and b[3]-b[1]>=max(5,(a[3]-a[1])//2)
 # Verify native foreground color and independently compare glyph silhouettes to
 # the requested Turkish text. Quantized shadows are ignored for the silhouette.
 font=ImageFont.truetype('C:/Windows/Fonts/'+('timesbd.ttf' if kind=='chapter' else 'arialbd.ttf'),100)
 l,t,r,k=font.getbbox(text);glyph=Image.new('L',(r-l+40,k-t+40));ImageDraw.Draw(glyph).text((20-l,20-t),text,font=font,fill=255);glyph=glyph.crop(glyph.getbbox())
 sh=2 if kind=='chapter' else 1
 scale=min((X-x-2*sh)/glyph.width,(a[3]-a[1]-sh)/glyph.height)
 W,H=max(1,round(glyph.width*scale)),max(1,round(glyph.height*scale))
 if kind=='menu' and text=='Tamamlandı':H=max(H,a[3]-a[1]-sh);W=min(X-x-sh,W)
 ox=(X-x-W-sh)//2 if kind=='chapter' else a[0]
 ox=min(ox,X-x-W-sh);oy=a[1]+(a[3]-a[1]-H-sh)//2
 expect=Image.new('L',after.size);expect.paste(glyph.resize((W,H),Image.Resampling.LANCZOS),(ox,oy))
 foreground=bytes((255 if A>=146 and max(R,G,B)>70 else 0) for R,G,B,A in after.getdata())
 truth=bytes((255 if v>=146 else 0) for v in expect.tobytes())
 inter=sum(1 for u,v in zip(foreground,truth) if u and v);union=sum(1 for u,v in zip(foreground,truth) if u or v)
 assert union>0 and inter/union>.82,(text,inter,union)
 visible=collections.Counter((R,G,B) for R,G,B,A in after.getdata() if A>=238 and max(R,G,B)>70)
 original=collections.Counter((R,G,B) for R,G,B,A in before.getdata() if A>=238 and max(R,G,B)>70)
 assert visible and original
 assert sum(abs(a-b) for a,b in zip(visible.most_common(1)[0][0],original.most_common(1)[0][0]))<=70
def verify_graphics(root,source,outputs):
 rows=list(csv.DictReader((root/'ceviri/graphics_labels.csv').open(encoding='utf8',newline='')));assert len(rows)==46
 groups=collections.defaultdict(list)
 for q in rows:groups[q['path']].append(q)
 assert len(groups)==44 and set(groups)<=set(outputs)
 chapters=menus=0
 for path,rs in groups.items():
  packed=(source/path).read_bytes();old=lz10(packed);new=lz10(outputs[path]);assert len(old)==len(new)
  oi=records(old);ni=records(new);assert oi==ni
  assert all(digest(packed)==q['source_sha256'] for q in rs)
  expected=bytearray(old)
  for q in rs:
   i=int(q['index']);w,h,fmt,at,pal,head=oi[i];assert fmt==5 and pal==0 and (w,h)==(int(q['width']),int(q['height']))
   a=old[at:at+w*h*2];b=new[at:at+w*h*2];assert a!=b and digest(a)==q['texture_sha256']
   orig=pixels(a,w,h);result=pixels(b,w,h);assert orig.getchannel('A').getbbox() and result.getchannel('A').getbbox()
   if q['kind']=='chapter':
    assert len(oi)==1 and i==0 and (w,h)==(480,160) and path!='window/title/e_ch0000.cms'
    assert q['EN'].count('\n')==q['TR'].count('\n')==1
    z=q['TR'].split('\n')
    check_line(orig,result,z[0],(0,0,w,80),'chapter');check_line(orig,result,z[1],(0,80,w,h),'chapter');chapters+=1
   else:
    assert len(oi)==21 and i in (14,15) and q['EN']=={14:'Time',15:'Clear'}[i] and q['TR'].strip() and '\n' not in q['TR'] and path in ('window/filemenu/filemenu_en.cms','window/filemenu/filemenu_en_w.cms')
    check_line(orig,result,q['TR'],(0,0,w,h),'menu');menus+=1
   expected[at:at+len(b)]=b
  assert bytes(expected)==new,path
 assert (chapters,menus)==(42,4)
 return dict(chapter_textures=chapters,menu_labels=menus,files=len(groups),untouched_filemenu_textures=38)
