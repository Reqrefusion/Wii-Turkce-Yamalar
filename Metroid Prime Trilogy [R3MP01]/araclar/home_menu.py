"""R3MP01 four identical English HOME archives, including bitmap messages.
No external message CSV or RFNT exists: all native prompts are tiled I4 TPL.
Preserve original title, button icons, padding, and all untargeted members.
"""
import csv,hashlib,struct
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
def sha(x):return hashlib.sha256(x).hexdigest()
def u8_entries(raw):
 tab,head,data=struct.unpack_from('>III',raw,4);n=struct.unpack_from('>I',raw,tab+8)[0];s=tab+12*n
 dirs=[(n,'')];result={}
 for j in range(1,n):
  while j>=dirs[-1][0]:dirs.pop()
  t,o,l=struct.unpack_from('>III',raw,tab+j*12);name=raw[s+(t&0xffffff):].split(b'\0',1)[0].decode('ascii')
  path=dirs[-1][1]+'/'+name
  if t>>24:dirs.append((l,path))
  else:result[path]=(tab+j*12,o,l)
 return result
def tpl_mask(q):
 assert q[:4]==bytes.fromhex('0020af30') and struct.unpack_from('>I',q,4)[0]==1
 table=struct.unpack_from('>I',q,8)[0];hdr,pal=struct.unpack_from('>II',q,table);assert pal==0
 h,w,fmt,off=struct.unpack_from('>HHII',q,hdr);assert fmt==0 and w%8==h%8==0 and off+w*h//2==len(q)
 im=Image.new('L',(w,h));pix=im.load();i=off
 for y in range(0,h,8):
  for x in range(0,w,8):
   for yy in range(y,y+8):
    for xx in range(x,x+8,2):v=q[i];i+=1;pix[xx,yy]=(v>>4)*17;pix[xx+1,yy]=(v&15)*17
 return im,off

def render_label(q,text):
 src,off=tpl_mask(q);w,h=src.size;bb=src.point(lambda v:255 if v>32 else 0).getbbox();assert bb
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',100);z=font.getbbox(text);mask=Image.new('L',(z[2]-z[0]+4,z[3]-z[1]+4));ImageDraw.Draw(mask).text((2-z[0],2-z[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox());assert mask.getbbox()
 x,y,x2,y2=bb;scale=min((w-4)/mask.width,(y2-y)/mask.height);nw,nh=max(1,round(mask.width*scale)),max(1,round(mask.height*scale));im=Image.new('L',(w,h));xx=0 if x<2 else max(0,min(w-nw,(x+x2-nw)//2));im.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(xx,y+(y2-y-nh)//2));out=bytearray()
 for yy in range(0,h,8):
  for x in range(0,w,8):
   for a in range(yy,yy+8):
    for b in range(x,x+8,2):out.append(((im.getpixel((b,a))+8)//17)<<4|((im.getpixel((b+1,a))+8)//17))
 assert len(out)==len(q)-off
 return q[:off]+out




ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R3MP01/home/DATA/files'
PATHS=tuple(p+'/rhbm/homeBtn_ENG.arc' for p in ('fe','MP1','MP2','MP3'))
SOURCE_SHA='a07095250b0957e8f9bdaf84f9202f8b7b3152ea906cc4602768bf24b7e32001'
def padded(q):
 assert q[:4]==bytes.fromhex('0020af30')
 table=int.from_bytes(q[8:12],'big');hd,pal=struct.unpack_from('>II',q,table);assert pal==0
 h,w,fmt,off=struct.unpack_from('>HHII',q,hd);W=(w+7)//8*8;H=(h+7)//8*8
 assert fmt==0 and off+W*H//2==len(q)
 im=Image.new('L',(W,H));pix=im.load();p=off
 for y in range(0,H,8):
  for x in range(0,W,8):
   for yy in range(y,y+8):
    for xx in range(x,x+8,2):
     v=q[p];p+=1;pix[xx,yy]=(v>>4)*17;pix[xx+1,yy]=(v&15)*17
 return im,off,w,h
def serif_mask(text,sz):
 font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',sz);bb=font.getbbox(text)
 im=Image.new('L',(bb[2]-bb[0]+8,bb[3]-bb[1]+8));ImageDraw.Draw(im).text((4-bb[0],4-bb[1]),text,font=font,fill=255)
 return im.crop(im.getbbox())
def message(q,text):
 src,off,w,h=padded(q);visible=src.crop((0,0,w,h));bb=visible.getbbox();assert bb
 canvas=Image.new('L',(w,h))
 if '①' in text:
  assert text=='Aynı anda ① ve ②' and w==406 and h==29
  icons=[visible.crop((284,0,308,h)),visible.crop((380,0,404,h))]
  masks=[serif_mask('Aynı anda',26),serif_mask('ve',26)]
  chunks=[masks[0],icons[0],masks[1],icons[1]]
  width=sum(im.width for im in chunks)+3*12;x=(w-width)//2
  for im in chunks:
   y=0 if im.height==h else (h-im.height)//2;canvas.paste(im,(x,y));x+=im.width+12
 else:
  for size in range(29,9,-1):
   mask=serif_mask(text,size)
   if mask.width<=w-4 and mask.height<=h-2:break
  assert mask.width<=w-4 and mask.height<=h-2
  canvas.paste(mask,((w-mask.width)//2,(h-mask.height)//2))
 src.paste(canvas,(0,0));W,H=src.size;out=bytearray(q[:off])
 for y in range(0,H,8):
  for x in range(0,W,8):
   for yy in range(y,y+8):
    for xx in range(x,x+8,2):out.append(((src.getpixel((xx,yy))+8)//17)<<4|((src.getpixel((xx+1,yy))+8)//17))
 assert len(out)==len(q)
 return bytes(out)
def build_home(root=ROOT,source=SOURCE):
 raws=[(source/p).read_bytes() for p in PATHS];assert all(sha(a)==SOURCE_SHA and a==raws[0] for a in raws)
 a=raws[0];ent=u8_entries(a);result=bytearray(a)
 rows=list(csv.DictReader((root/'ceviri/home_labels.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rows)==28
 for row in rows:
  assert row['archive']==PATHS[0]
  idx,o,n=ent[row['member']];old=a[o:o+n];assert sha(old)==row['source_sha256']
  if row['EN']==row['TR']:continue
  import os
  if os.environ.get('R3MP01_GRAPHICS_MODE')=='generated':
   new=message(old,row['TR']) if '/msgs/' in row['member'] else render_label(old,row['TR'])
  else:
   from graphics_work import apply_home
   new=apply_home(old,row['TR'])
  assert new!=old and len(new)==n
  result[o:o+n]=new
 return {p:bytes(result) for p in PATHS}
