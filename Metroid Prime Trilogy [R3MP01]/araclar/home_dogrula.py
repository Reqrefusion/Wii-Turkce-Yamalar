"""Independent read-only checks for the native HOME menu, English columns and RFNT/TPL assets."""
from pathlib import Path
import csv,io,hashlib,struct
from PIL import Image,ImageFont,ImageDraw

def digest(x):return hashlib.sha256(x).hexdigest()
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def u8(b):
 assert b[:4]==bytes.fromhex('55aa382d');base=int.from_bytes(b[4:8],'big');n=int.from_bytes(b[base+8:base+12],'big');s=base+n*12;parents=[(n,'')];entries={}
 for i in range(1,n):
  pos=base+12*i;v,o,z=struct.unpack_from('>III',b,pos)
  while i>=parents[-1][0]:parents.pop()
  off=s+(v&0xffffff);path=parents[-1][1]+'/'+b[off:b.index(0,off)].decode('ascii')
  if v>>24:parents.append((z,path))
  else:assert o+z<=len(b) and path not in entries;entries[path]=(pos,o,z)
 return entries

def read_i4(b):
 assert b[:4]==bytes.fromhex('0020af30');table=int.from_bytes(b[8:12],'big');hdr=int.from_bytes(b[table:table+4],'big');h,w,fmt,off=struct.unpack_from('>HHII',b,hdr);assert fmt==0
 px=bytes((((b[off+((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2]&15) if x%2 else (b[off+((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2]>>4))*17) for y in range(h) for x in range(w));return Image.frombytes('L',(w,h),px),off

def verify_label(orig,new,text):
 a,off=read_i4(orig);b,no=read_i4(new);assert off==no and orig[:off]==new[:off] and a.size==b.size
 import os
 if os.environ.get('R3MP01_GRAPHICS_MODE')!='generated':
  from graphics_work import mask_for
  assert b.tobytes()==mask_for(orig,text).tobytes()
  return
 x,y,X,Y=a.point(lambda v:255 if v>32 else 0).getbbox();w,h=a.size;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',100);z=font.getbbox(text);mask=Image.new('L',(z[2]-z[0]+40,z[3]-z[1]+40));ImageDraw.Draw(mask).text((20-z[0],20-z[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox());scale=min((w-4)/mask.width,(Y-y)/mask.height);nw,nh=max(1,round(mask.width*scale)),max(1,round(mask.height*scale));left=0 if x<2 else max(0,min(w-nw,(x+X-nw)//2));expected=Image.new('L',(w,h));expected.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(left,y+(Y-y-nh)//2));assert bytes(((v+8)//17)*17 for v in expected.tobytes())==b.tobytes()




ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R3MP01/home/DATA/files'
PATHS=('fe/rhbm/homeBtn_ENG.arc','MP1/rhbm/homeBtn_ENG.arc','MP2/rhbm/homeBtn_ENG.arc','MP3/rhbm/homeBtn_ENG.arc')
SHA='a07095250b0957e8f9bdaf84f9202f8b7b3152ea906cc4602768bf24b7e32001'
def odd_i4(b):
 assert b[:4]==bytes.fromhex('0020af30');t=int.from_bytes(b[8:12],'big');p=int.from_bytes(b[t:t+4],'big')
 h,w,fmt,o=struct.unpack_from('>HHII',b,p);assert fmt==0;W=(w+7)&~7;H=(h+7)&~7
 assert o+W*H//2==len(b)
 pixels=bytearray(W*H)
 for y in range(H):
  for x in range(W):
   v=b[o+((y//8)*(W//8)+x//8)*32+(y%8)*4+(x%8)//2]
   pixels[y*W+x]=17*(v&15 if x%2 else v>>4)
 return Image.frombytes('L',(W,H),bytes(pixels)),w,h,o
def raster(text,sz):
 f=ImageFont.truetype('C:/Windows/Fonts/times.ttf',sz);l,t,r,b=f.getbbox(text)
 c=Image.new('L',(r-l+40,b-t+40));ImageDraw.Draw(c).text((20-l,20-t),text,font=f,fill=255)
 return c.crop(c.getbbox())
def check_message(old,new,text):
 A,w,h,o=odd_i4(old);B,ww,hh,oo=odd_i4(new);assert (w,h,o)==(ww,hh,oo) and old[:o]==new[:o]
 assert A.crop((w,0,A.width,A.height)).tobytes()==B.crop((w,0,B.width,B.height)).tobytes()
 assert A.crop((0,h,w,A.height)).tobytes()==B.crop((0,h,w,B.height)).tobytes()
 import os
 if os.environ.get('R3MP01_GRAPHICS_MODE')!='generated':
  from graphics_work import mask_for,plan
  assert B.crop((0,0,w,h)).tobytes()==mask_for(old,text).tobytes()
  for x,y,n in plan()['home'][digest(old)+'|'+text]['icons']:
   assert A.crop((x,0,x+n,h)).tobytes()==B.crop((y,0,y+n,h)).tobytes()
  return
 expected=Image.new('L',(w,h))
 if text=='Aynı anda ① ve ②':
  q0=A.crop((284,0,308,h));q1=A.crop((380,0,404,h))
  t0=raster('Aynı anda',26);t1=raster('ve',26);left=(w-t0.width-q0.width-t1.width-q1.width-36)//2
  expected.paste(t0,(left,(h-t0.height)//2));i0=left+t0.width+12;expected.paste(q0,(i0,0))
  i1=i0+q0.width+12;expected.paste(t1,(i1,(h-t1.height)//2));i2=i1+t1.width+12;expected.paste(q1,(i2,0))
  assert B.crop((i0,0,i0+24,h)).tobytes()==q0.tobytes() and B.crop((i2,0,i2+24,h)).tobytes()==q1.tobytes()
 else:
  for size in range(29,9,-1):
   c=raster(text,size)
   if c.width<=w-4 and c.height<=h-2:break
  assert c.width<=w-4 and c.height<=h-2
  expected.paste(c,((w-c.width)//2,(h-c.height)//2))
 assert bytes(((v+8)//17)*17 for v in expected.tobytes())==B.crop((0,0,w,h)).tobytes()
def verify_home(root,source,outputs):
 assert set(outputs)==set(PATHS);catalog=rows(root/'ceviri/home_labels.csv');assert len(catalog)==28
 targets={row['member']:row for row in catalog};changed=icons=msg=0
 for path in PATHS:
  a=(source/path).read_bytes();b=outputs[path];assert digest(a)==SHA and len(a)==len(b)
  oi=u8(a);ni=u8(b);assert oi==ni and len(oi)==67;expected=bytearray(a);c=i=m=0
  for k,(idx,o,n) in oi.items():
   orig=a[o:o+n];new=b[o:o+n]
   if k not in targets:assert orig==new;continue
   row=targets[k];assert digest(orig)==row['source_sha256']
   if row['EN']==row['TR']:assert orig==new;i+=1;continue
   assert orig!=new
   if '/msgs/' in k:check_message(orig,new,row['TR']);m+=1
   else:verify_label(orig,new,row['TR']);c+=1
   expected[o:o+n]=new
  assert expected==b and (c,i,m)==(14,4,10)
  changed+=c;icons+=i;msg+=m
 assert len(set(outputs.values()))==1
 return dict(archives=4,menu_labels=changed,prompts=msg,player_icons=icons,button_icons=8,other_members=4*(67-28))
