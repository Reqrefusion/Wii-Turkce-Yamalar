"""Same-length indexed IDD menu labels; preserve palette, geometry and all unrelated source pixels."""
import csv,hashlib,struct,os
from collections import defaultdict,Counter
from PIL import Image,ImageDraw,ImageFont
def sha(b):return hashlib.sha256(b).hexdigest()
def load(root):
 by=defaultdict(list)
 for r in csv.DictReader((root/'ceviri/idd_ui.csv').open(encoding='utf-8-sig',newline='')):by[r['file']].append(r)
 return by
def atlas(b,i):
 t=4096;assert b[t:t+4]==bytes.fromhex('0020af30')
 n,ptr=struct.unpack_from('>II',b,t+4);assert i<n and ptr==12
 h,p=struct.unpack_from('>II',b,t+ptr+i*8)
 ht,w,fmt,off=struct.unpack_from('>HHII',b,t+h)
 np,_,pf,pp=struct.unpack_from('>HHII',b,t+p)
 assert (w,ht,fmt,np,pf)==(512,512,9,256,2)
 pal=[]
 for j in range(np):
  v=struct.unpack_from('>H',b,t+pp+2*j)[0]
  if v&32768:pal.append((((v>>10)&31)*255//31,((v>>5)&31)*255//31,(v&31)*255//31,255))
  else:pal.append((((v>>8)&15)*17,((v>>4)&15)*17,(v&15)*17,((v>>12)&7)*255//7))
 return t+off,pal
def loc(off,x,y):return off+((y//4)*64+x//8)*32+(y%4)*8+x%8
def rgba(b,i):
 off,pal=atlas(b,i)
 return Image.frombytes('RGBA',(512,512),bytes(v for y in range(512) for x in range(512) for v in pal[b[loc(off,x,y)]]))
def patch(raw,rows,root=None,generated=False):
 if not generated:
  from ui_assets import idd_apply
  return idd_apply(raw,rows,root)
 out=bytearray(raw);seen=set()
 for r in rows:
  i=int(r['texture']);off,pal=atlas(raw,i);x,y,X,Y=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
  assert 0<=x<X<=512 and 0<=y<Y<=512
  assert not any((i,a,b) in seen for a in range(x,X) for b in range(y,Y))
  seen.update((i,a,b) for a in range(x,X) for b in range(y,Y))
  src=Image.frombytes('L',(X-x,Y-y),bytes(pal[raw[loc(off,a,b)]][3] for b in range(y,Y) for a in range(x,X)))
  box=src.getbbox();assert box
  # Keep source extents, even where a narrower translation leaves transparent margins.
  a,b,c,d=box;w,h=c-a,d-b
  assert 7<=h<=24 and w>=10
  text=r['TR'];assert text and text!=r['EN']
  font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts','arialbi.ttf' if r['style']=='bold' else 'arial.ttf'),80)
  tb=font.getbbox(text);mask=Image.new('L',(tb[2]-tb[0]+8,tb[3]-tb[1]+8))
  ImageDraw.Draw(mask).text((4-tb[0],4-tb[1]),text,font=font,fill=255)
  mask=mask.crop(mask.getbbox())
  # Use same source letter height and fit the established native UV width.
  ww=min(w,max(1,round(mask.width*h/mask.height)))
  mask=mask.resize((ww,h),Image.Resampling.LANCZOS)
  canvas=Image.new('L',(w,h));canvas.paste(mask,((w-ww)//2,0))
  white=[j for j,p in enumerate(pal) if p[:3]==(255,255,255)]
  lut=[min(white,key=lambda j:abs(pal[j][3]-k)) for k in range(256)]
  transparent=Counter(raw[loc(off,xx,yy)] for yy in range(y,Y) for xx in range(x,X) if pal[raw[loc(off,xx,yy)]][3]==0).most_common(1)[0][0]
  for yy in range(h):
   for xx in range(w):
    k=loc(off,x+a+xx,y+b+yy);v=canvas.getpixel((xx,yy))
    if v<18:out[k]=raw[k] if pal[raw[k]][3]==0 else transparent
    else:out[k]=lut[v]
 return bytes(out)
def build_idd(root,source):
 result={}
 for f,rs in load(root).items():
  rel='files/subscr/'+f;raw=(source/rel).read_bytes()
  assert all(sha(raw)==r['sha'] for r in rs)
  result[rel]=patch(raw,rs,root=root)
 return result
