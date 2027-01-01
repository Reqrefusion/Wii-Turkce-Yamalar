"""Source-proven standalone ordinary score/replay labels, CMPR + I4 alpha."""
from format import GAME,chunks
import csv,hashlib,collections
from PIL import Image,ImageFont,ImageDraw
import font
IDS={0x37c4721b,0x8956964d}
SOURCE_HASH={0x37c4721b:'c8df2df255d983930e2f9403dd5b0b0384ee8b3c688cf617ffdf8f735d681a1e',0x8956964d:'c9c91d7ca5bdcd55d41ede9d58747248593c29f7a4485bff527201e2a595e418'}
def sha(b):return hashlib.sha256(b).hexdigest()
def csvhash():return sha((GAME/'ceviri/scene_ui.csv').read_bytes())
def specs():
 d=collections.defaultdict(dict)
 with (GAME/'ceviri/scene_ui.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):d[int(r['entry'],16)][int(r['texture'],16)]=r
 assert set(d)==IDS and sum(map(len,d.values()))==3
 return d

def render(x,raw,r,capture=None):
 if capture is None:
  from native_varliklari import scene_input
  q=scene_input(x,raw,r)
  w,h,sw,sh=x[2:6];out=Image.new("RGBA",(sw,sh));out.paste(q,(0,0))
  if sw>w:out.paste(q.crop((w-1,0,w,h)).resize((sw-w,h)),(w,0))
  if sh>h:out.paste(out.crop((0,h-1,sw,h)).resize((sw,sh-h)),(0,h))
  return font.encode_atlas(out)
 w,h,sw,sh=x[2:6];assert x[1]==2 and (w,h)==(int(r['width']),int(r['height'])) and sha(raw)==r['source_sha256'];scale=4;style=r['style'];text=r['TR']
 target=Image.new('RGBA',(w*scale,h*scale));nice=style=='nice';assert nice or style=='badge'
 ft=ImageFont.truetype('C:/Windows/Fonts/'+('arialbi.ttf' if nice else 'arialbd.ttf'),(h if nice else h-4)*scale)
 stroke=1 if nice else 3*scale
 bb=ft.getbbox(text,stroke_width=stroke);label=Image.new('RGBA',(bb[2]-bb[0],bb[3]-bb[1]));d=ImageDraw.Draw(label)
 origin=(-bb[0],-bb[1]);fill=(255,255,255,255) if nice else (232,238,254,255)
 if nice:d.text(origin,text,font=ft,fill=fill,stroke_width=stroke,stroke_fill=fill)
 else:
  d.text(origin,text,font=ft,fill=fill,stroke_width=stroke,stroke_fill=(225,234,251,255))
  d.text(origin,text,font=ft,fill=fill,stroke_width=2*scale,stroke_fill=(16,42,126,255))
 mx=0 if nice else scale;my=0 if nice else scale
 label=label.resize((w*scale-2*mx,h*scale-2*my),Image.Resampling.LANCZOS);target.alpha_composite(label,(mx,my));q=target.resize((w,h),Image.Resampling.LANCZOS);capture(x,raw,r,q)
 out=Image.new('RGBA',(sw,sh));out.paste(q,(0,0))
 # Native GX logical dimensions remain unchanged; emulate source edge extension in padding.
 if sw>w:out.paste(q.crop((w-1,0,w,h)).resize((sw-w,h)),(w,0))
 if sh>h:out.paste(out.crop((0,h-1,sw,h)).resize((sw,sh-h)),(0,h))
 cooked=font.encode_atlas(out);assert len(cooked)==len(raw) and cooked!=raw
 assert font.decode_atlas(x,cooked).crop((0,0,w,h)).getchannel('A').getbbox()
 return cooked

def patch(h,raw,capture=None):
 assert sha(raw)==SOURCE_HASH[h];spec=specs()[h];out=bytearray(raw);found=set()
 for tag,pos,d in chunks(raw):
  if tag!=b'PTEX':continue
  for k,(x,data) in font.parse_tex(d).items():
   if k not in spec:continue
   start=pos+16+x[6];assert raw[start:start+len(data)]==data
   out[start:start+len(data)]=render(x,data,spec[k],capture);found.add(k)
 assert found==set(spec) and len(out)==len(raw)
 return bytes(out)
def generate(b,rec):
 for h in sorted(IDS):
  o,s,*_=rec[h];yield h,patch(h,b[o:o+s]),0,0,0,{'scene_ui':True}
