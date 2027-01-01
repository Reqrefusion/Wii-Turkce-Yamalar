"""Native English GX CI8 label replacements in existing SEC archives.
Palette, descriptor, alpha-free exterior, text-only ROI and locale identities are guards.
English controller screen is deliberately not patched: several locale labels overlap the detailed artwork.
"""
from pathlib import Path
import csv,hashlib,struct,collections
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from ssf_codec import ROOT,entries
from font_native import rgba,pal,address
FONT=Path('C:/Windows/Fonts')
STYLES={
 'redgold':('arialbi.ttf',(255,47,20),(140,0,0),(230,164,45),2.0,(0,0,0),1.0,255),
 'silver':('arialbi.ttf',(255,255,255),(137,137,145),(0,0,0),3.0,(0,0,0),1.0,255),
 'white':('arialbi.ttf',(255,255,255),(255,255,255),(255,255,255),0,(0,0,0),0,182),
 'green':('arialbi.ttf',(185,255,159),(36,194,25),(45,238,30),3.5,(62,210,55),8.0,255),
 'gold':('impact.ttf',(255,238,0),(255,170,0),(0,0,0),2.0,(0,0,0),1,255),
 'fire':('arialbi.ttf',(255,235,167),(255,141,30),(255,78,0),1.6,(205,30,0),4.0,255),
 'red':('timesbd.ttf',(230,32,32),(197,24,24),(0,0,0),1.1,(0,0,0),0,255),
}
def rows():
 with (ROOT/'ceviri/raster.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def rect(r):return tuple(int(r[k]) for k in ('x0','y0','x1','y1'))
def dims(t):
 w,h=struct.unpack_from('>HH',t,0x80);assert (w%8,h%4)==(0,0) and len(t)==0x300+w*h
 return w,h
def indices(t,w,h):
 return np.frombuffer(t[0xa0:0xa0+w*h],dtype=np.uint8).reshape(h//4,w//8,4,8).transpose(0,2,1,3).reshape(h,w).copy()
def encode(pix):
 h,w=pix.shape
 return pix.reshape(h//4,4,w//8,8).transpose(0,2,1,3).tobytes()
def mask_text(text,w,h,style):
 font,hi,lo,outline,st,glow,gr,ma=STYLES[style];scale=4
 f=ImageFont.truetype(str(FONT/font),160)
 bb=f.getbbox(text);assert len(text)>0 and bb[2]>bb[0] and bb[3]>bb[1]
 raw=Image.new('L',(bb[2]-bb[0]+8,bb[3]-bb[1]+8),0);ImageDraw.Draw(raw).text((4-bb[0],4-bb[1]),text,font=f,fill=255)
 raw=raw.crop(raw.getbbox());assert raw.width and raw.height
 # Fit within the old ink bounds, allowing stroke and glow.
 margin=max(1,int(st+gr*1.4+1.5))
 iw=max(1,w-2*margin);ih=max(1,h-2*margin)
 fac=ih*scale/raw.height;tw=min(iw*scale,max(1,round(raw.width*fac)));th=ih*scale
 raw=raw.resize((tw,th),Image.Resampling.LANCZOS)
 m=Image.new('L',(w*scale,h*scale));m.paste(raw,((w*scale-tw)//2,(h*scale-th)//2))
 def layer(color,alpha):
  lay=Image.new('RGBA',m.size,tuple(color)+(0,));lay.putalpha(alpha);return lay
 def scaled(alpha,opacity):return alpha.point(lambda x:round(x*opacity))
 out=Image.new('RGBA',m.size)
 if gr:
  gm=m.filter(ImageFilter.MaxFilter(2*max(1,round(gr*scale*.65))+1)).filter(ImageFilter.GaussianBlur(gr*scale*.65))
  out=Image.alpha_composite(out,layer(glow,scaled(gm,.90)))
 if st:
  sm=m.filter(ImageFilter.MaxFilter(2*max(1,round(st*scale))+1))
  out=Image.alpha_composite(out,layer(outline,sm))
 yy=np.arange(h*scale,dtype=np.float32)/(h*scale-1 if h*scale>1 else 1)
 c=(np.array(hi)[None,:]*(1-yy[:,None])+np.array(lo)[None,:]*yy[:,None]).astype(np.uint8)
 im=np.broadcast_to(c[:,None,:],(h*scale,w*scale,3)).copy()
 face=Image.fromarray(im,'RGB').convert('RGBA');face.putalpha(scaled(m,ma/255))
 out=Image.alpha_composite(out,face).resize((w,h),Image.Resampling.LANCZOS)
 return np.array(out)
def quantize(rgba_img,P):
 # RGB weighted by coverage: retain source palette including 0-alpha and natural native alpha steps.
 C=rgba_img.astype(np.int32).reshape(-1,4);palv=P.astype(np.int32)
 dst=np.empty(len(C),dtype=np.uint8)
 for i in range(0,len(C),512):
  v=C[i:i+512];d=v[:,None,:]-palv[None,:,:]
  weight=np.minimum(v[:,None,3],palv[None,:,3])/255
  dist=(d[:,:,:3]**2).sum(axis=2)*weight+3*d[:,:,3]**2
  dst[i:i+512]=dist.argmin(axis=1)
 return dst.reshape(rgba_img.shape[:2])
def patch_texture(t,r):
 from native_assets import raster_apply
 return raster_apply(t,r)

def patch_texture_procedural(t,r):
 assert hashlib.sha256(t).hexdigest()==r['sha256']
 w,h=dims(t);p=indices(t,w,h);P=np.array([rgba(x) for x in pal(t,w,h)],dtype=np.uint8)
 l,u,R,B=rect(r);assert 0<=l<R<=w and 0<=u<B<=h
 alpha=P[p,3];text_only=r['style']!='red'
 target=alpha.copy()
 if not text_only:
  assert not alpha[:,23:26].any();target[:,:26]=0
 y,x=np.where(target);assert (x.min(),y.min(),x.max()+1,y.max()+1)==(l,u,R,B)
 old=p[u:B,l:R].copy();new=quantize(mask_text(r['TR'],R-l,B-u,r['style']),P)
 oldalpha=P[old,3];newalpha=P[new,3]
 new[(oldalpha==0)&(newalpha==0)]=old[(oldalpha==0)&(newalpha==0)]
 assert (newalpha>0).sum()>50 and np.any(old!=new)
 p[u:B,l:R]=new
 out=t[:0xa0]+encode(p)+t[0xa0+w*h:]
 assert len(out)==len(t) and out[:0xa0]==t[:0xa0] and out[0xa0+w*h:]==t[0xa0+w*h:]
 return out
def target_rows(name,outer):
 return [r for r in rows() if r['file']==name and int(r['outer'])==outer]
def patch_member(name,outer,src):
 rr=target_rows(name,outer)
 assert rr;ee=entries(src);out=bytearray(src)
 for r in rr:
  i=int(r['inner']);typ,o,l,meta=ee[i];assert typ==2
  out[o:o+l]=patch_texture(src[o:o+l],r)
 assert len(out)==len(src)
 return bytes(out)
def patch_outer(name,data):
 groups=collections.defaultdict(list)
 for r in rows():
  if r['file']==name:groups[int(r['outer'])].append(r)
 out={};ee=entries(data)
 for i in groups:
  t,o,l,m=ee[i];assert t==1
  out[i]=patch_member(name,i,data[o:o+l])
 return out

