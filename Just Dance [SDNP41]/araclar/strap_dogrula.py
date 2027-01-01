"""Independent native RGB5A3 verifier and Turkish safety text visual check."""
from pathlib import Path
import hashlib,csv,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SDNP41/strap/DATA/files'
NAMES=('strapA0.tpl','strapA0_16x9.tpl','strapA7.tpl','strapA7_16x9.tpl')
def grid(b):
 assert b[:4]==bytes.fromhex('0020af30')
 table=int.from_bytes(b[8:12],'big');hd,pa=struct.unpack_from('>II',b,table);assert pa==0
 h,w,f,o=struct.unpack_from('>HHII',b,hd);W=(w+3)//4*4;H=(h+3)//4*4
 assert f==5 and len(b)==o+W*H*2
 return np.frombuffer(b[o:],dtype='>u2').reshape(H//4,W//4,4,4).transpose(0,2,1,3).reshape(H,W),w,h,o
def rgb(a):
 rgba=np.empty(a.shape+(4,),dtype=np.uint8);opaque=(a&0x8000)!=0
 for i,(s,t) in enumerate(((10,8),(5,4),(0,0))):rgba[...,i]=np.where(opaque,((a>>s)&31)*255//31,((a>>t)&15)*17)
 rgba[...,3]=np.where(opaque,255,((a>>12)&7)*255//7)
 return rgba
def expected(row,w,h):
 im=Image.new('RGB',(w,h),(255,255,255));grey=row['kind']=='grey';fg=(90,90,90) if grey else (0,172,222)
 fontname='arial.ttf' if grey else 'arialbd.ttf';lines=row['TR'].split('\n')
 top=5 if grey else 1;step=25 if grey else 26
 for sz in range(21 if grey else 24,15,-1):
  f=ImageFont.truetype('C:/Windows/Fonts/'+fontname,sz)
  if all(f.getlength(t)<=w-8 for t in lines) and top+(len(lines)-1)*step+max(f.getbbox(t)[3]-f.getbbox(t)[1] for t in lines)<=h-1:break
 draw=ImageDraw.Draw(im)
 for i,t in enumerate(lines):draw.text((4,top+i*step-f.getbbox(t)[1]),t,fill=fg,font=f)
 rgba=np.asarray(im).astype(np.float64);q=np.rint(rgba*31/255).astype(np.uint16)
 return 0x8000|(q[...,0]<<10)|(q[...,1]<<5)|q[...,2]
def verify_strap(root,source,outputs):
 assert set(outputs)=={'/files/'+n for n in NAMES}
 rows=list(csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')));assert len(rows)==8
 count=0
 for n in NAMES:
  old=(source/n).read_bytes();new=outputs['/files/'+n];A,w,h,o=grid(old);B,W,H,O=grid(new);assert (w,h,o)==(W,H,O) and old[:o]==new[:o] and len(old)==len(new)
  restore=B.copy();mask=np.zeros(A.shape,bool)
  for row in [r for r in rows if r['file']==n]:
   assert hashlib.sha256(old).hexdigest()==row['source_sha256']
   x,y,X,Y=(int(row[k]) for k in ('x0','y0','x1','y1'));assert 0<=x<X<=w and 0<=y<Y<=h and not np.any(mask[y:Y,x:X])
   R=rgb(A[y:Y,x:X]);assert np.all(R[...,3]==255)
   if row['kind']=='grey':assert np.all(R[...,0]==R[...,1]) and np.all(R[...,1]==R[...,2])
   else:assert np.all(R[...,0]<=R[...,1]) and np.all(R[...,1]<=R[...,2])
   assert np.array_equal(B[y:Y,x:X],expected(row,X-x,Y-y))
   assert np.any(A[y:Y,x:X]!=B[y:Y,x:X]);mask[y:Y,x:X]=True;restore[y:Y,x:X]=A[y:Y,x:X]
  assert np.array_equal(restore,A)
  assert np.array_equal(A[~mask],B[~mask])
  count+=int(np.count_nonzero(A!=B))
 assert outputs['/files/strapA0.tpl']==outputs['/files/strapA7.tpl'] and outputs['/files/strapA0_16x9.tpl']==outputs['/files/strapA7_16x9.tpl']
 return dict(text_regions=8,textures=4,changed_native_pixels=count,other_native_pixels_exact=True)
