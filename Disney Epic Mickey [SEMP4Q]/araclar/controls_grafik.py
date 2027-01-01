"""Native BC1 controller labels. Only selected 4x4 blocks; other artwork payload exact."""
import csv,io,hashlib,struct
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,binary_dilation,distance_transform_edt
from PIL import Image,ImageFont,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SEMP4Q/extra/files'
def specs():return list(csv.DictReader((ROOT/'ceviri/controls_grafik.csv').open(encoding='utf8',newline='')))
def sha(b):return hashlib.sha256(b).hexdigest()
def box(row):return tuple(int(row[x]) for x in ('x0','y0','x1','y1'))
def decode(b):
 assert b[:4]==b'DDS ' and b[84:88]==b'DXT1' and len(b)==153728
 im=Image.open(io.BytesIO(b)).convert('RGB');assert im.size==(640,480)
 return im
def backdrop(im,row):
 x,y,X,Y=box(row)
 # Native backgrounds are nearly flat here. Erase only textual pixels plus their shadow
 # by locally estimating surrounding background, retaining the original image elsewhere.
 a=np.asarray(im.crop((x,y,X,Y))).astype('float32');h,w=a.shape[:2]
 if row['style']=='title':
  # Text is light white with a dark shadow on a chromatic ochre strip.
  mask=((a[:,:,2]>170)&(a[:,:,0]>210)&(a[:,:,1]>195))|(a[:,:,0]<135)
  mask=binary_dilation(mask,iterations=3)
  # All retained pixels are from source. Fill around the glyphs, preserve the strip.
  if mask.any():
   coords=distance_transform_edt(mask,return_distances=False,return_indices=True)
   near=a[coords[0],coords[1]]
   smooth=np.stack([gaussian_filter(near[:,:,i],1.4) for i in range(3)],axis=-1)
   a[mask]=smooth[mask]
 else:
  # Recover cream color from source samples along each edge; harmonic fill avoids seams.
  ex=np.asarray(im.crop((x-1,y-1,X+1,Y+1))).astype('float32');v=ex.copy()
  t=np.linspace(0,1,h+2)[:,None,None];v=(ex[0:1]*(1-t)+ex[-1:] * t)
  v[:,0]=ex[:,0];v[:,-1]=ex[:,-1];v[0]=ex[0];v[-1]=ex[-1]
  for _ in range(350):v[1:-1,1:-1]=(v[:-2,1:-1]+v[2:,1:-1]+v[1:-1,:-2]+v[1:-1,2:])*.25
  a=v[1:-1,1:-1]
 return Image.fromarray(np.clip(a,0,255).astype('uint8'),'RGB')
def render_label(im,row):
 x,y,X,Y=box(row);patch=backdrop(im,row);w,h=patch.size;style=row['style'];text=row['TR'];lines=text.split('\n');title=style=='title'
 for size in range(34 if title else 16,8,-1):
  f=ImageFont.truetype(Path.home().drive+'/Windows/Fonts/bahnschrift.ttf',size);f.set_variation_by_axes([600 if title else 500,85 if title else 85])
  bb=[f.getbbox(s,stroke_width=1) for s in lines];width=max(b[2]-b[0] for b in bb);height=sum(b[3]-b[1] for b in bb)+max(0,len(lines)-1)*1
  if width<=w-5 and height<=h-2:break
 else:raise ValueError(('text too large',row))
 dr=ImageDraw.Draw(patch);py=(h-height)//2
 for line,b in zip(lines,bb):
  ww,hh=b[2]-b[0],b[3]-b[1];px=3 if style=='left' else (w-ww)//2
  pos=(px-b[0],py-b[1])
  if title:
   dr.text((pos[0]+2,pos[1]+2),line,font=f,fill=(120,83,40),stroke_width=1,stroke_fill=(120,83,40))
   dr.text(pos,line,font=f,fill=(255,252,240),stroke_width=1,stroke_fill=(242,223,182))
  else:dr.text(pos,line,font=f,fill=(64,58,43),stroke_width=1,stroke_fill=(236,213,158))
  py+=hh+1
 im.paste(patch,(x,y))
def build_dds(b,rows):
 assert len(rows)==13 and {int(x['id']) for x in rows}==set(range(13)) and all(sha(b)==x['sha256'] for x in rows)
 from native_inputs import generated,control_image,control_blocks,blocks
 im=decode(b);saved=[]
 if generated():
  for row in rows:render_label(im,row)
 else:
  for row in rows:
   region,r=control_image(b,row);assert sha(blocks(b,row))==r['source_blocks_sha256']
   im.paste(region,box(row)[:2]);saved.append((region,r))
 candidate=None
 if generated() or any(sha(region.tobytes())!=r['baseline_render_sha256'] for region,r in saved):
  mem=io.BytesIO();im.save(mem,format='DDS',pixel_format='DXT1');candidate=mem.getvalue();assert len(candidate)==len(b) and candidate[84:88]==b'DXT1'
 out=bytearray(b)
 for i,row in enumerate(rows):
  x,y,X,Y=box(row);assert all(v%4==0 for v in (x,y,X,Y))
  raw=blocks(candidate,row) if generated() else control_blocks(row,candidate,*saved[i])
  cursor=0
  for yy in range(y,Y,4):
   for xx in range(x,X,4):
    at=128+((yy//4)*160+xx//4)*8;out[at:at+8]=raw[cursor:cursor+8];cursor+=8
  assert cursor==len(raw)
 return bytes(out)
def build_controls(source=SOURCE):
 rr=specs();paths=sorted({row['path'] for row in rr});assert len(paths)==4
 return {p:build_dds((source/p).read_bytes(),[r for r in rr if r['path']==p]) for p in paths}
