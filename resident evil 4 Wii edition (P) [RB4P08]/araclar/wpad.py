"""Fixed CMPR subblocks in the Wii Nunchuk reminder; original illustration unchanged."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,struct,os,csv
PATH='Wii/wpad_eng.tpl'
SOURCE_SHA='b4afccd9bf0e05658303646aba349fcaf8bdd67f5ae1b575fe10753411b38366'
def text_row():
 rows=list(csv.DictReader((Path(__file__).resolve().parent.parent/'ceviri/wpad.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rows)==1 and rows[0]['source_sha256']==SOURCE_SHA and rows[0]['EN']=='Connect the Nunchuk to the Wii Remote.' and rows[0]['TR']
 return rows[0]

def rgb(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def rgb565(v):return round(v[0]*31/255)<<11|round(v[1]*63/255)<<5|round(v[2]*31/255)
def blockpos(x,y):return 64+32*((y//8)*64+x//8)+8*((y%8)//4*2+(x%8)//4)
def decode(q):
 a,c,z=struct.unpack('>HHI',q);r,s=rgb(a),rgb(c);m=lambda n,d:tuple((n*r[k]+(d-n)*s[k])//d for k in range(3));cs=[r,s,m(2,3),m(1,3)] if a>c else [r,s,m(1,2),(0,0,0)]
 return [cs[(z>>(30-2*j))&3] for j in range(16)]
def encode(p):
 # Flat pale background and blue text, use a four-color block palette.
 a,c=rgb565((234,234,234)),rgb565((24,113,230));assert a>c
 r,s=rgb(a),rgb(c);cs=[r,s,tuple((2*r[k]+s[k])//3 for k in range(3)),tuple((r[k]+2*s[k])//3 for k in range(3))]
 z=0
 for v in p:z=(z<<2)|min(range(4),key=lambda j:sum((v[k]-cs[j][k])**2 for k in range(3)))
 return struct.pack('>HHI',a,c,z)
def render():
 TR=text_row()['TR'];im=Image.new('RGB',(512,24),(234,234,234));d=ImageDraw.Draw(im);font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts','georgiab.ttf'),23);box=d.textbbox((0,0),TR,font=font);x=(512-box[2]+box[0])//2;y=(24-box[3]+box[1])//2-box[1];d.text((x,y),TR,font=font,fill=(24,113,230));return im
def build(raw):
 from sdk_assets import wpad_apply
 return wpad_apply(raw)

def build_procedural(raw):
 assert hashlib.sha256(raw).hexdigest()==SOURCE_SHA and len(raw)==86080 and struct.unpack_from('>HHII',raw,20)==(336,512,14,64)
 im=render();out=bytearray(raw);bg=raw[blockpos(0,312):blockpos(0,312)+8];assert all(max(v)-min(v)<8 and min(v)>225 for v in decode(bg))
 for y in range(284,308,4):
  for x in range(0,512,4):
   pos=blockpos(x,y);old=decode(raw[pos:pos+8]);new=list(im.crop((x,y-284,x+4,y-280)).getdata());ink=any(max(v)-min(v)>18 for v in new);oldink=any(max(v)-min(v)>18 for v in old)
   if oldink or ink:out[pos:pos+8]=encode(new) if ink else bg
 return bytes(out)
