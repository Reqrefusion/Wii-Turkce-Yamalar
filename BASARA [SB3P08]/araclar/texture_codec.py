"""Native Capcom TEX0/TLP PLT0 single-mip texture codecs. Keep all non-pixel bytes."""
import struct,hashlib
import numpy as np
from PIL import Image

def sha(b):return hashlib.sha256(b).hexdigest()
def meta(b):
 t=b.index(b'TEX0');n=struct.unpack_from('>I',b,t+4)[0];o=t+struct.unpack_from('>I',b,t+16)[0];w,h,f,mip=struct.unpack_from('>HHII',b,t+28);assert mip==1 and w>0 and h>0
 size={3:2,5:2,6:4,8:.5,9:1}[f];size=int(w*h*size);assert o+size==t+n and o+size<=len(b);return o,w,h,f,size

def rgb5(v):
 v=v.astype('uint32');opaque=(v&0x8000)!=0
 return np.stack([np.where(opaque,((v>>10)&31)*255//31,((v>>8)&15)*17),np.where(opaque,((v>>5)&31)*255//31,((v>>4)&15)*17),np.where(opaque,(v&31)*255//31,(v&15)*17),np.where(opaque,255,((v>>12)&7)*255//7)],axis=-1).astype('uint8')
def ia(v):
 v=v.astype('uint32');i=v&255;a=v>>8;return np.stack((i,i,i,a),axis=-1).astype('uint8')
def rgb565(v):
 v=v.astype('uint32');return np.stack((((v>>11)&31)*255//31,((v>>5)&63)*255//63,(v&31)*255//31,np.full(v.shape,255)),axis=-1).astype('uint8')
def palette(b):
 t=b.index(b'PLT0');o=t+struct.unpack_from('>I',b,t+16)[0];f,n=struct.unpack_from('>IH',b,t+24);assert f in (0,1,2) and 1<=n<=256 and o+2*n<=len(b)
 v=np.frombuffer(b,dtype='>u2',offset=o,count=n);return (ia,rgb565,rgb5)[f](v)
def untile(a,w,h,tw,th):return a.reshape(h//th,w//tw,th,tw).transpose(0,2,1,3).reshape(h,w)
def tile(a,w,h,tw,th):return a.reshape(h//th,th,w//tw,tw).transpose(0,2,1,3).reshape(-1)
def native_pixels(b,pal=None):
 o,w,h,f,s=meta(b);raw=b[o:o+s]
 if f in (3,5):v=untile(np.frombuffer(raw,dtype='>u2'),w,h,4,4);im=(ia if f==3 else rgb5)(v)
 elif f==6:
  z=np.frombuffer(raw,dtype='uint8').reshape(-1,64);ar=z[:,:32].reshape(-1,16,2);gb=z[:,32:].reshape(-1,16,2);v=np.stack((ar[:,:,1],gb[:,:,0],gb[:,:,1],ar[:,:,0]),axis=-1).reshape(h//4,w//4,4,4,4).transpose(0,2,1,3,4).reshape(h,w,4).copy();im=v
 else:
  assert pal is not None;pp=palette(pal);q=np.frombuffer(raw,dtype='uint8')
  if f==8:
   z=np.empty(len(q)*2,dtype='uint8');z[::2]=q>>4;z[1::2]=q&15;v=untile(z,w,h,8,8)
  else:v=untile(q,w,h,8,4)
  assert int(v.max())<len(pp);im=pp[v]
 return v,im

def decode(b,pal=None):return Image.fromarray(native_pixels(b,pal)[1],'RGBA')
def encode(b,pal,image,mask):
 o,w,h,f,s=meta(b);old,orig=native_pixels(b,pal);a=np.asarray(image).astype('uint32');assert a.shape==(h,w,4) and mask.shape==(h,w)
 if f==3:
  R,G,B,A=a.transpose(2,0,1);i=(R*299+G*587+B*114+500)//1000;v=((A<<8)|i).astype('>u2');v=np.where(mask,v,old).astype('>u2');raw=tile(v,w,h,4,4).tobytes()
 elif f==5:
  R,G,B,A=a.transpose(2,0,1);q7=(A*7+127)//255;v=np.where(A>=248,0x8000|((R*31+127)//255<<10)|((G*31+127)//255<<5)|(B*31+127)//255,(q7<<12)|((R+8)//17<<8)|((G+8)//17<<4)|(B+8)//17)
  v=np.where(q7==0,np.where((old&0xf000)==0,old,old&0xfff),v);v=np.where(mask,v,old).astype('>u2');raw=tile(v,w,h,4,4).tobytes()
 elif f==6:
  v=np.where(mask[:,:,None],a,old).astype('uint8');z=v.reshape(h//4,4,w//4,4,4).transpose(0,2,1,3,4).reshape(-1,16,4);ar=z[:,:,[3,0]].reshape(-1,32);gb=z[:,:,[1,2]].reshape(-1,32);raw=np.concatenate((ar,gb),axis=1).tobytes()
 else:
  pp=palette(pal).astype('int32');v=old.copy();desired=a[mask].astype('int32');# Preserve palette exactly. Compare premultiplied RGB plus alpha to avoid transparent-color errors.
  p=pp.copy();p[:,:3]=p[:,:3]*p[:,3,None]//255;desired[:,:3]=desired[:,:3]*desired[:,3,None]//255
  unique,inv=np.unique(desired,axis=0,return_inverse=True);dist=np.square(unique[:,None,:]-p[None,:,:])*np.array([1,1,1,4]);nearest=np.argmin(dist.sum(axis=-1),axis=1).astype('uint8');v[mask]=nearest[inv]
  if f==8:z=tile(v,w,h,8,8);raw=((z[::2]<<4)|z[1::2]).tobytes()
  else:raw=tile(v,w,h,8,4).tobytes()
 assert len(raw)==s;out=b[:o]+raw+b[o+s:];v2,im=native_pixels(out,pal);assert np.array_equal(v2[~mask],old[~mask]);return out
