"""Independent CI8 native index/palette, locale geometry and raster oracle."""
import csv,struct,hashlib
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
WORK=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P'
SOURCE=WORK/'tls_1230/DATA/files'
ALT=WORK/'grade_locale/DATA/files/csd/textures'
def rows(root):
 with (root/'ceviri/grade_ci8.csv').open(encoding='utf-8-sig',newline='') as f:ds=list(csv.DictReader(f))
 assert len(ds)==1 and ds[0]['path']=='csd/textures/GradeCeremonyus.tls' and ds[0]['texture']=='8'
 return {ds[0]['path']:ds}
def layout(src):
 magic,num,tab=struct.unpack_from('>III',src);assert (magic,num,tab)==(0x20af30,9,12)
 h,p=struct.unpack_from('>II',src,tab+64);height,width,fmt,base=struct.unpack_from('>HHII',src,h);assert (height,width,fmt)==(40,542,9)
 count,_,_,kind,pos=struct.unpack_from('>HBBII',src,p);assert (count,kind)==(256,2)
 colors=[]
 for j in range(256):
  a=int.from_bytes(src[pos+j*2:pos+j*2+2],'big')
  if a>=32768:colors.append(((a//1024%32)*255//31,(a//32%32)*255//31,(a%32)*255//31,255))
  else:colors.append(((a//256%16)*17,(a//16%16)*17,(a%16)*17,(a//4096%8)*255//7))
 coords={}
 for i in range(68*10):
  bx,by=i%68*8,i//68*4
  for t in range(32):
   x,y=bx+t%8,by+t//8
   if x<542:coords[x,y]=base+i*32+t
 return colors,coords
def bounds(raw,palette,coords):
 xy=[xy for xy,pos in coords.items() if palette[raw[pos]][3]]
 return min(x for x,y in xy),min(y for x,y in xy),max(x for x,y in xy)+1,max(y for x,y in xy)+1
def verify(path,src,new,rs):
 assert len(src)==len(new) and len(rs)==1
 r=rs[0];assert r['path']==path and r['source_sha']==hashlib.sha256(src).hexdigest() and r['EN']!=r['TR']
 pal,coords=layout(src);x0,y0,x1,y1=bounds(src,pal,coords);assert (x0,y0,x1,y1)==tuple(map(int,r['box'].split(',')))
 for lng in ('fr','ge','it'):
  orig=(ALT/f'GradeCeremony{lng}.tls').read_bytes();assert hashlib.sha256(orig).hexdigest()==r[lng+'_sha'];p,c=layout(orig);assert bounds(orig,p,c)==tuple(map(int,r[lng+'_box'].split(',')))
 f=ImageFont.truetype('C:/Windows/Fonts/arialbi.ttf',120);txt=r['TR'];L,T,R,B=f.getbbox(txt,stroke_width=12)
 im=Image.new('RGBA',(R-L+80,B-T+80));ImageDraw.Draw(im).text((40-L,40-T),txt,font=f,fill='white',stroke_width=12,stroke_fill=(8,41,98,255))
 im=im.crop(im.getchannel('A').getbbox());w,h=x1-x0,y1-y0;s=min(w/im.width,h/im.height)
 im=im.resize((min(w,max(1,round(s*im.width))),min(h,max(1,round(s*im.height)))),Image.Resampling.LANCZOS);left,top=(w-im.width)//2,(h-im.height)//2
 @lru_cache(None)
 def pick(c):
  if c[3]==0:return 72
  target=[c[j]*c[3] for j in range(3)]+[c[3]*255]
  ds=[]
  for q in pal:
   qv=[q[j]*q[3] for j in range(3)]+[q[3]*255];ds.append(sum((a-b)**2 for a,b in zip(target,qv)))
  return ds.index(min(ds))
 allowed=set();changed=0
 for y in range(y0,y1):
  for x in range(x0,x1):
   pos=coords[x,y];allowed.add(pos)
   px,py=x-x0-left,y-y0-top
   c=im.getpixel((px,py)) if 0<=px<im.width and 0<=py<im.height else (0,0,0,0)
   want=src[pos] if not c[3] and not pal[src[pos]][3] else pick(c)
   assert new[pos]==want,(x,y,new[pos],want)
   changed+=want!=src[pos]
 assert changed and all(a==b or i in allowed for i,(a,b) in enumerate(zip(src,new)))
 q=bounds(new,pal,coords);assert x0<=q[0]<q[2]<=x1 and y0<=q[1]<q[3]<=y1
 return 1,changed
