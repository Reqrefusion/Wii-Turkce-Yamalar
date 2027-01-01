"""Native GX RGBA8 title text overlay. Preserve nested U8 and original LZH8 tables."""
from pathlib import Path
import csv,struct,hashlib
from collections import defaultdict
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from pac_codec import decode,u8
from strap import encode_partial
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R2TP41/ui_1230/files'
COUNTS={'EXTRA.PAC':2,'MAINMENU.PAC':2,'MISSION.PAC':1,'OPTION.PAC':1,'RESULT_MIS.PAC':1,'RULE.PAC':1,'STAGE.PAC':1}
SECOND_SOURCE=SOURCE.parent.parent/'ui_second/files'
THIRD_SOURCE=SOURCE.parent.parent/'ui_third/files'
THIRD_COUNTS={'STAGE0.PAC':1}
SECOND_COUNTS={'BONUS.PAC': 1, 'COLLECTION2D.PAC': 1, 'CSEL.PAC': 1, 'CUP.PAC': 1, 'CUPRESULT.PAC': 2, 'CUPSELECT.PAC': 2, 'CUPVIEW.PAC': 1, 'HOT.PAC': 1, 'LOBBY.PAC': 2, 'RESULT_BON.PAC': 1, 'RESULT_BR.PAC': 1, 'RESULT_STR.PAC': 1, 'RESULT_SUR.PAC': 1, 'TOURNAMENT.PAC': 1, 'WIN_ENT.PAC': 2, 'WIN_NXT.PAC': 2, 'WIN_SEL.PAC': 2}
FACE='C:/Windows/Fonts/ariblk.ttf'
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(root=ROOT,table="menu_titles.csv",counts=COUNTS):
 d=defaultdict(list)
 with (root/'ceviri'/table).open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):d[r['pac']].append(r)
 assert {k:len(v) for k,v in d.items()}==counts
 return d
def geometry(raw):
 assert struct.unpack_from('>III',raw)==(0x20af30,1,12) and struct.unpack_from('>II',raw,12)==(20,0)
 h,w,fmt,base=struct.unpack_from('>HHII',raw,20);assert fmt==6 and base==64
 assert len(raw)==base+64*((w+3)//4)*((h+3)//4)
 return w,h,base
def offsets(w,o,x,y):
 q=o+64*((y//4)*((w+3)//4)+x//4)+2*((y%4)*4+x%4)
 return q+1,q+32,q+33,q
def texture(raw):
 w,h,o=geometry(raw);p=Image.new('RGBA',(w,h));pix=p.load()
 for y in range(h):
  for x in range(w):pix[x,y]=tuple(raw[k] for k in offsets(w,o,x,y))
 return p
def layer(color,mask):
 a=Image.new('RGBA',mask.size,color);a.putalpha(mask);return a
def metallic(text,w,h):
 # The original uses black outline, light upper bevel and a cool steel lower gradient.
 font=ImageFont.truetype(FACE,120);l,t,r,b=font.getbbox(text)
 mask=Image.new('L',(r-l+56,b-t+56));ImageDraw.Draw(mask).text((28-l,28-t),text,font=font,fill=255)
 outer=mask.filter(ImageFilter.MaxFilter(21))
 shadow=Image.new('L',mask.size);shadow.paste(outer,(3,6));shadow=shadow.filter(ImageFilter.GaussianBlur(4))
 out=layer((0,0,0,255),shadow)
 out.alpha_composite(layer((31,37,44,255),outer))
 edge=mask.filter(ImageFilter.MaxFilter(7));out.alpha_composite(layer((210,219,224,255),edge))
 y0,y1=mask.getbbox()[1::2]
 grad=Image.new('RGBA',mask.size);d=ImageDraw.Draw(grad)
 stops=[(0.0,(250,252,255)),(.18,(219,225,229)),(.44,(161,168,174)),(.52,(217,226,235)),(.76,(156,175,193)),(1.0,(101,119,138))]
 for y in range(mask.height):
  u=max(0,min(1,(y-y0)/max(1,y1-y0-1)))
  for (a,A),(b,B) in zip(stops,stops[1:]):
   if u<=b:
    col=tuple(round(v+(z-v)*(u-a)/(b-a)) for v,z in zip(A,B));break
  d.line((0,y,mask.width-1,y),fill=col+(255,))
 grad.putalpha(mask);out.alpha_composite(grad)
 # Thin native-like bright bevel at the top stroke.
 bevel=ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(7))).point(lambda v:round(v*.42))
 out.alpha_composite(layer((255,255,255,255),bevel))
 out=out.crop(out.getchannel('A').getbbox())
 scale=h/out.height
 nw=max(1,min(w,round(out.width*scale)));nh=h
 return out.resize((nw,nh),Image.Resampling.LANCZOS)
def patch_tpl(raw,row,editable=True):
 assert sha(raw)==row['source_tpl_sha']
 im=texture(raw);w,h,o=geometry(raw);L,T,R,B=map(int,row['roi'].split(','))
 assert im.getchannel('A').getbbox()==(L,T,R,B)
 from varlik_plan import title_image
 t=title_image(raw,row) if editable else metallic(row['TR'],R-L,B-T);assert t.width<=R-L and t.height<=B-T
 target=Image.new('RGBA',(w,h));x0=(L+R-t.width)//2;y0=(T+B-t.height)//2
 target.paste(t,(x0,y0));out=bytearray(raw);changed=0
 for y in range(T,B):
  for x in range(L,R):
   a=im.getpixel((x,y));v=target.getpixel((x,y))
   if a[3]==0 and v[3]==0:continue
   if a!=v:changed+=1
   for k,byte in zip(offsets(w,o,x,y),v):out[k]=byte
 assert changed>0
 return bytes(out),changed
def build_titles(source=SOURCE,table="menu_titles.csv",counts=COUNTS):
 for pac,rs in rows(table=table,counts=counts).items():
  paths=['menu/0/'+pac,'menu/1/'+pac]
  a,b=((source/p).read_bytes() for p in paths);assert a==b and all(sha(a)==r['source_pac_sha'] for r in rs)
  raw=decode(a);out=bytearray(raw);files=u8(raw)
  for r in rs:
   pos,n=files[r['archive']];inn=raw[pos:pos+n];off,size=u8(inn)[r['member']]
   old=inn[off:off+size];new,pixels=patch_tpl(old,r);assert len(old)==len(new)
   out[pos+off:pos+off+size]=new
  packed=encode_partial(bytes(out),a);assert decode(packed)==bytes(out)
  print(pac,len(rs),'native titles',len(a),'->',len(packed),flush=True)
  yield from ((p,packed) for p in paths)
