"""Spyborgs WMT two-level Unicode map and native I8/RGBA8 CTX atlases."""
import struct,hashlib
from PIL import Image,ImageDraw
import numpy as np
from wad_codec import read_wad,repack
LETTERS='ÇĞİÖŞÜçğıöşü'
BASE='CGIOSUcgiosu'
FONTS=((1,266,1),(2,265,1),(3,240,6))
def sha(b):return hashlib.sha256(b).hexdigest()
def metrics(q):
 count=struct.unpack_from('>H',q,2)[0];width,height=struct.unpack_from('>HH',q,4);off=struct.unpack_from('>I',q,12)[0]
 assert (width,height)==(256,512) and off>=0x410 and (off-0x410)%1024==0
 return count,off,[struct.unpack_from('>8h',q,off+16*i) for i in range(count)]
def map_offset(q,c):
 cp=ord(c);p=struct.unpack_from('>I',q,16+4*(cp>>8))[0];off=struct.unpack_from('>I',q,12)[0];j=0x410+p*1024+4*(cp&255);assert j+4<=off
 return j
def gid(q,c):return struct.unpack_from('>I',q,map_offset(q,c))[0]
def decode(q,fmt):
 if fmt==1:return np.frombuffer(q,dtype='uint8').reshape(128,32,4,8).transpose(0,2,1,3).reshape(512,256).copy()
 v=np.frombuffer(q,dtype='uint8').reshape(128,64,2,4,4,2)
 return np.stack([v[:,:,0,:,:,1],v[:,:,1,:,:,0],v[:,:,1,:,:,1],v[:,:,0,:,:,0]],axis=-1).transpose(0,2,1,3,4).reshape(512,256,4).copy()
def encode(v,fmt):
 if fmt==1:return v.reshape(128,4,32,8).transpose(0,2,1,3).tobytes()
 a=v.reshape(128,4,64,4,4).transpose(0,2,1,3,4);q=np.empty((128,64,2,4,4,2),dtype='uint8');q[:,:,0,:,:,0]=a[:,:,:,:,3];q[:,:,0,:,:,1]=a[:,:,:,:,0];q[:,:,1,:,:,0]=a[:,:,:,:,1];q[:,:,1,:,:,1]=a[:,:,:,:,2];return q.tobytes()
def alpha(a):return a if a.ndim==2 else a[:,:,3]
def glyph(v,g):_,_,x,y,w,h,_,_=g;return v[y:y+h,x:x+w].copy()
def mark_breve(w,h):
 s=6;im=Image.new('L',(w*s,h*s));d=ImageDraw.Draw(im);d.arc((s//2,-h*s+1,w*s-s//2-1,h*s-1),0,180,fill=255,width=max(s,h*s//3));return np.asarray(im.resize((w,h),Image.Resampling.LANCZOS))
def accent(dst,mask,x,y):
 h,w=mask.shape;assert 0<=x<=dst.shape[1]-w and 0<=y<=dst.shape[0]-h
 if dst.ndim==2:dst[y:y+h,x:x+w]=np.maximum(dst[y:y+h,x:x+w],mask)
 else:
  reg=dst[y:y+h,x:x+w];m=mask>reg[:,:,3];reg[m,:3]=255;reg[:,:,3]=np.maximum(reg[:,:,3],mask)
def make_font(raw,v,fmt):
 from native_work import record,mask
 saved=record("game",raw);assert saved["format"]==fmt and saved["atlas_sha256"]==sha(encode(v,fmt))
 count,off,gg=metrics(raw);buf=bytearray(raw[:off]);new=list(gg);source=v.copy()
 # All original valid glyph rectangles are retained; use empty bottom atlas rows.
 bottom=max(g[3]+g[5] for g in gg);x=2;y=bottom+4;lineh=0;proof=[]
 def old(c):return glyph(source,gg[gid(raw,c)])
 for c,base in zip(LETTERS,BASE):
  j=map_offset(raw,c);found=gid(raw,c)
  if found<count and gg[found][4]>0 and np.any(alpha(glyph(source,gg[found]))):continue
  bg=gg[gid(raw,base)];im=old(base);a=alpha(im);hh,ww=a.shape;ys,xs=np.where(a>0);top=int(ys.min());bottomink=int(ys.max()+1)
  z=next(z for z in saved['glyphs'] if z['char']==c)
  assert z['source_gid']==found and z['donor_gid']==gid(raw,base) and z['donor_metric']==list(bg) and z['donor_pixel_sha256']==sha(im.tobytes()) and z['map_offset']==j
  im=np.array(mask(z));assert im.shape==old(base).shape
  assert np.any(alpha(im)) and (fmt==6 or not np.array_equal(im,old(base)))
  if x+ww+2>256:x=2;y+=lineh+3;lineh=0
  assert y+hh+2<=512 and not np.any(alpha(v[y:y+hh,x:x+ww]))
  v[y:y+hh,x:x+ww]=im
  if found>=count:found=len(new);new.append(bg);struct.pack_into('>I',buf,j,found)
  assert found < len(new);new[found]=(*bg[:2],x,y,ww,hh,*bg[6:])
  assert z['gid']==found and z['metric']==list(new[found]) and z['box']==[x,y,ww,hh]
  proof.append({'char':c,'base':base,'gid':found,'box':[x,y,ww,hh],'pixels_sha256':sha(im.tobytes())})
  x+=ww+4;lineh=max(lineh,hh)
 # Preserve original padding after metric records.
 buf+=b''.join(struct.pack('>8h',*g) for g in new)+raw[off+count*16:]
 struct.pack_into('>H',buf,2,len(new))
 return bytes(buf),proof
def build_fonts(mem1,mem2,preview=None):
 r1,_,_,names=read_wad(mem1);r2,_,_,_=read_wad(mem2);h2,ls,off=r2[25];assert h2==0xf3800e5c
 ctx=mem2[off:off+ls];out2=bytearray(mem2);rep={};proof={}
 for i,tex,fmt in FONTS:
  h,l,o=r1[i];raw=mem1[o:o+l];th,to=struct.unpack_from('>II',ctx,4+8*tex);size=256*512*(1 if fmt==1 else 4)
  q=ctx[to:to+size];v=decode(q,fmt);assert encode(v,fmt)==q
  nw,recs=make_font(raw,v,fmt);rep[h]=nw;out2[off+to:off+to+size]=encode(v,fmt)
  proof[names[h].decode()]={'tex':tex,'hash':th,'format':fmt,'member':i,'glyphs':recs,'old_count':metrics(raw)[0],'new_count':metrics(nw)[0]}
  if preview:
   preview.mkdir(exist_ok=True,parents=True);im=Image.fromarray(v,'L' if fmt==1 else 'RGBA');im.save(preview/f'font_{i}.png')
 return repack(mem1,rep),bytes(out2),proof
