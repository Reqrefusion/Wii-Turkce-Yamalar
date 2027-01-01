"""Native FNT4 + MIP/GCT C8 patch with original atlas pixels preserved."""
import struct,math
from PIL import Image,ImageDraw
FONTS=[r'INTERFACE\SKIN\FONTS\FONT01',r'INTERFACE\SKIN\FONTS\FONT02']
W,H=512,256
NEED='ĞğİıŞş'
BASE={'Ğ':'G','ğ':'g','İ':'I','ı':'i','Ş':'S','ş':'s'}
def parse_fnt(b):
 assert b[:4]==b'FNT4'
 n=struct.unpack_from('<I',b,20)[0];assert n==705
 mp=list(struct.unpack_from('<%di'%n,b,24));off=24+4*n
 count=struct.unpack_from('<I',b,off)[0];assert count>=196 and max(mp)==count-1
 st=off+4;end=st+40*count
 rows=[b[st+40*i:st+40*(i+1)] for i in range(count)]
 assert struct.unpack_from('<I',b,end)[0]==2 and b[end+4:].startswith((b'FnFont01\0FnSymbols_wii\0',b'FnFont02\0FnSymbols_wii\0'))
 return mp,rows,b[end:]
def uv(r):return struct.unpack_from('<4f',r)
def rect(r):
 x0,y0,x1,y1=[v*n for v,n in zip(uv(r),(W,H,W,H))]
 return math.floor(x0),math.floor(y0),math.ceil(x1)+1,math.ceil(y1)+1
def unpack_gct(b):
 assert len(b)==131648 and b[:4]==b'MIPh' and b[32:36]==b'GCT '
 assert struct.unpack_from('>HHHH',b,36)==(512,256,9,0)
 assert struct.unpack_from('>II',b,48)==(131072,512)
 d=b[64:64+W*H];pal=b[64+W*H:]
 im=Image.new('L',(W,H));p=im.load()
 for y in range(H):
  for x in range(W):p[x,y]=d[(y//4*(W//8)+x//8)*32+(y%4)*8+x%8]
 return im,pal
def pack_gct(b,im):
 p=im.load();d=bytearray()
 for y in range(0,H,4):
  for x in range(0,W,8):
   for yy in range(4):
    for xx in range(8):d.append(p[x+xx,y+yy])
 return b[:64]+d+b[64+W*H:]
def ink_mask(im,pal):
 p=im.load();res=Image.new('L',im.size);q=res.load()
 for y in range(im.height):
  for x in range(im.width):
   i=p[x,y];q[x,y]=255 if pal[2*i]>40 and pal[2*i+1]>40 else 0
 return res
def add_variant(im,r,letter,pal):
 crop=im.crop(rect(r));w,h=crop.size
 mask=ink_mask(crop,pal);bbox=mask.getbbox();assert bbox
 left,top,right,bottom=bbox;cx=(left+right-1)//2
 colors=crop.get_flattened_data()
 ink=max(set(colors),key=lambda i:pal[2*i]*pal[2*i+1])
 stroke=2;extra=5
 if letter=='ı':
  # erase only the disconnected dot; retain all main stem and source metrics.
  gap=[y for y in range(top+1,bottom-1) if not mask.crop((0,y,w,y+1)).getbbox()]
  assert gap,(letter,bbox)
  g=min(gap);out=crop.copy();ImageDraw.Draw(out).rectangle((0,0,w-1,g),fill=0)
  return out,0
 below=letter in 'Şş';out=Image.new('L',(w,h+extra))
 shift=0 if below else extra;out.paste(crop,(0,shift));draw=ImageDraw.Draw(out)
 if below:
  y=min(h+extra-4,bottom);dx=max(1,w//7)
  draw.line([(cx,y),(cx-dx,y+1),(cx+dx,y+2),(cx,y+3)],fill=ink,width=stroke)
 elif letter=='İ':
  y=max(0,top+extra-4);draw.rectangle((max(0,cx-1),y,min(w-1,cx+1),y+2),fill=ink)
 else:
  y=max(0,top+extra-4);dx=max(2,min(w//4,5))
  draw.line([(cx-dx,y),(cx-dx,y+1),(cx,y+3),(cx+dx,y+1),(cx+dx,y)],fill=ink,width=stroke)
 return out,shift
def modify(fnt,gct,capture=None):
 mp,rows,tail=parse_fnt(fnt);count=len(rows);assert count==196
 im,pal=unpack_gct(gct);mask=im.point(lambda i:255 if i else 0)
 d=ImageDraw.Draw(mask)
 for r in rows:
  if struct.unpack_from('<I',r,36)[0]!=0:continue
  x0,y0,x1,y1=rect(r)
  d.rectangle((max(0,x0-1),max(0,y0-1),min(W-1,x1+1),min(H-1,y1+1)),fill=255)
 for c in NEED:
  code=c.encode('cp1254')[0];donor=BASE[c];assert mp[code]==-1 and mp[ord(c)]==-1
  r=rows[mp[ord(donor)]];old=rect(r)
  from font_varliklari import fnt_input,fnt_record,fnt_check_record
  if capture is None:img,shift=fnt_input(fnt,gct,c)
  else:img,shift=add_variant(im,r,c,pal)
  w,h=img.size
  pos=None
  # require a completely untouched original blank region plus one-pixel sampling border
  for y in range(2,H-h-2):
   for x in range(2,W-w-2):
    if mask.crop((x-1,y-1,x+w+1,y+h+1)).getbbox() is None:
     pos=(x,y);break
   if pos:break
  assert pos,('No safe atlas room',c)
  x,y=pos;im.paste(img,pos);d.rectangle((x-1,y-1,x+w,y+h),fill=255)
  new=bytearray(r)
  u0,v0,u1,v1=uv(r)
  struct.pack_into('<4f',new,0,(x+(u0*W-old[0]))/W,(y+(v0*H-old[1]))/H,(x+(u1*W-old[0]))/W,(y+(v1*H-old[1])+h-(old[3]-old[1]))/H)
  # Metrics height scales by baked native font ratio; top accents rise above the baseline.
  bearing=struct.unpack_from('<f',r,20)[0];height=struct.unpack_from('<f',r,28)[0]
  scale=height/max(.01,(v1-v0)*H)
  struct.pack_into('<f',new,20,bearing-shift*scale)
  struct.pack_into('<f',new,28,height+(h-(old[3]-old[1]))*scale)
  meta=fnt_record(fnt,gct,c,r,bytes(new),len(rows),pos,img.size,shift)
  if capture is not None:capture(meta,img)
  else:fnt_check_record(fnt,gct,meta)
  mp[code]=mp[ord(c)]=len(rows);rows.append(bytes(new))
 header=fnt[:24]+struct.pack('<705i',*mp)+struct.pack('<I',len(rows))
 return header+b''.join(rows)+tail,pack_gct(gct,im)
def build_fonts(arc):
 out={}
 for n in FONTS:
  f,g=n+'.FNT',n+'.GCT'
  out[f],out[g]=modify(arc.read(f),arc.read(g))
 return out

