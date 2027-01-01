"""Native split GVR CMPR Wii safety notices, leaving other game data unchanged."""
import csv,struct,hashlib
from PIL import Image,ImageDraw,ImageFont
SHA={
 ('A',1):'a0d17e6bd4306f542f59428a9401b1fc5046d9b621633702b317a6bee437f6d4',
 ('A',2):'4ae6510a7db61ccbdd5a59ed27b326a026199e37c372856651a8d958fe2858e7',
 ('B',1):'5afda92df2de9347f8f98321ff5746f6b68dfe8867a92d5a2a4e538086cb1f2f',
 ('B',2):'9f0684809f71cbe3c9edc910c04652a1a2ccafd2ed2769fdb6be08210acc4919'}
def name(t,i):return f'strap/strap{t}_640x480_English_{i}.gvr'
def rows(root):
 with (root/'ceviri/strap.csv').open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def offset(x,y,w):return 32+((y//8)*(w//8)+x//8)*32+((y%8)//4*2+x%8//4)*8
def rgb565(c):return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def build_strap(root,source,font_dir):
 from cmpr_assets import safety
 return safety(root,source)

def build_strap_procedural(root,source,font_dir):
 rr=rows(root);assert len(rr)==4;result={}
 for t in 'AB':
  chunks=[]
  for i in (1,2):
   b=(source/'files'/name(t,i)).read_bytes()
   assert hashlib.sha256(b).hexdigest()==SHA[t,i] and b[:4]==b'GCIX' and b[16:20]==b'GVRT' and b[27]==14
   w,h=struct.unpack_from('>HH',b,28);assert (w,h)==((512,512) if i==1 else (128,512)) and len(b)==32+w*h//2
   chunks.append(bytearray(b))
  for r in rr:
   if r['screen']!=t:continue
   x,y,X,Y=map(int,r['roi'].split(','));assert all(v%4==0 for v in (x,y,X,Y))
   im=Image.new('L',(X-x,Y-y));dr=ImageDraw.Draw(im)
   font=ImageFont.truetype(str(font_dir/('arialbd.ttf' if r['font']=='bold' else 'arial.ttf')),int(r['size']))
   for j,line in enumerate(r['TR'].split('|')):
    pos=(2,2+j*int(r['spacing']));bb=dr.textbbox(pos,line,font=font,anchor='lt')
    assert 0<=bb[0]<bb[2]<=im.width and 0<=bb[1]<bb[3]<=im.height,bb
    dr.text(pos,line,font=font,fill=255,anchor='lt')
   fg=rgb565(tuple(bytes.fromhex(r['rgb'])))
   for yy in range(y,Y,4):
    for xx in range(x,X,4):
     n,w,local=(0,512,xx) if xx<512 else (1,128,xx-512);i=offset(local,yy,w);v=0
     for j in range(16):
      a=im.getpixel((xx-x+j%4,yy-y+j//4));code=min(range(4),key=lambda k:abs((0,255,85,170)[k]-a));v=(v<<2)|code
     c0,c1,old=struct.unpack_from('>HHI',chunks[n],i)
     if v==0 and ((c0==65535 and old==0) or (c1==65535 and old==0x55555555) or (c0==c1==65535)):continue
     chunks[n][i:i+8]=struct.pack('>HHI',65535,fg,v)
  for i,b in enumerate(chunks,1):
   p=root/'yama/riivolution/RGSP8P/files'/name(t,i);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);result[name(t,i)]=bytes(b)
 return result
