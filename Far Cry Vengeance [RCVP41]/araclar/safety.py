"""English LZO native CMPR safety textures only."""
import csv,struct,hashlib,lzo
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
def rows(root):
 with (root/'ceviri/safety.csv').open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
SHA=lambda b:hashlib.sha256(b).hexdigest()
def rgb(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def rgb565(c):return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def offset(x,y,w):return 64+((y//8)*(w//8)+x//8)*32+((y%8)//4*2+x%8//4)*8
def patch(raw,rr):
 from safety_assets import patch as saved_patch
 return saved_patch(raw,rr)

def patch_procedural(raw,rr):
 assert all(SHA(raw)==r['source_sha'] for r in rr)
 n=struct.unpack_from('<I',raw)[0];b=lzo.decompress(raw[4:],False,n);h,w,fmt,o=struct.unpack_from('>HHII',b,20)
 assert (w,h) in ((640,480),(832,456)) and (fmt,o)==(14,64) and len(b)==64+w*h//2
 out=bytearray(b);blank=b[64:72];assert blank==bytes.fromhex('ef9df79eaaaaaaaa')
 for r in rr:
  x,y,X,Y=map(int,r['roi'].split(','));style=r['style'];assert all(v%4==0 for v in (x,y,X,Y))
  im=Image.new('L',(X-x,Y-y));dr=ImageDraw.Draw(im);font=ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf' if style=='cyan' else r'C:\Windows\Fonts\arial.ttf',int(r['size']))
  lines=r['TR'].split('|')
  for j,line in enumerate(lines):
   pos=(2 if style!='gray_center' else round((im.width-dr.textlength(line,font=font))/2),2+j*int(r['spacing']));bb=dr.textbbox(pos,line,font=font,anchor='lt')
   assert 0<=bb[0]<bb[2]<=im.width and 0<=bb[1]<bb[3]<=im.height,(r,bb)
   dr.text(pos,line,font=font,fill=255,anchor='lt')
  for yy in range(y,Y,4):
   for xx in range(x,X,4):
    i=offset(xx,yy,w);z=[im.getpixel((xx-x+j%4,yy-y+j//4)) for j in range(16)]
    if max(z)==0:
     out[i:i+8]=blank;continue
    fg=(0,157,197) if style=='cyan' else (215,12,18) if style=='gray_red' and yy-y>=int(r['spacing'])*(len(lines)-1) else (94,98,94)
    c0,c1=rgb565((242,242,242)),rgb565(fg)
    assert c0>c1
    v=0
    for a in z:v=(v<<2)|min(range(4),key=lambda k:abs((0,255,85,170)[k]-a))
    out[i:i+8]=struct.pack('>HHI',c0,c1,v)
 return struct.pack('<I',n)+lzo.compress(bytes(out),9,False)
def build_safety(root,res):
 groups={}
 for r in rows(root):groups.setdefault(int(r['hash'],16),[]).append(r)
 assert len(groups)==6 and sum(map(len,groups.values()))==10
 return {h:patch(res[h],rr) for h,rr in groups.items()}
