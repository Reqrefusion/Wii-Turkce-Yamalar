"""CMPR (GX 8x8 blocks) native COMMON text overlay. Exact neighboring pixels and plus icon."""
import csv,struct,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter

def sha(b):return hashlib.sha256(b).hexdigest()
def rgb(v):return np.array(((v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31),dtype=np.int32)
def pal(a,b):
 c=rgb(a);d=rgb(b);p=np.zeros((4,4),dtype=np.int32);p[0,:3]=c;p[1,:3]=d;p[:3,3]=255
 if a>b:p[2,:3]=(2*c+d)//3;p[3,:3]=(c+2*d)//3;p[3,3]=255
 else:p[2,:3]=(c+d)//2
 return p

def decode_block(b):
 a,z=struct.unpack_from('>HH',b);p=pal(a,z);s=int.from_bytes(b[4:8],'big');idx=np.array([(s>>(30-2*i))&3 for i in range(16)],dtype=np.uint8).reshape(4,4);return p[idx].astype('uint8'),idx

def off(w,x,y):return ((y//8)*(w//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8

def decode_texture(raw,w,h):
 arr=np.zeros((h,w,4),dtype=np.uint8)
 for y in range(0,h,4):
  for x in range(0,w,4):
   n=off(w,x,y);arr[y:y+4,x:x+4]=decode_block(raw[n:n+8])[0]
 return arr

def to565(c):
 r,g,b=map(int,c[:3]);return ((r*31+127)//255<<11)|((g*63+127)//255<<5)|((b*31+127)//255)

def block_encode(old,target,mask):
 src,indices=decode_block(old);assert np.array_equal(src[~mask],target[~mask]);a,b=struct.unpack_from('>HH',old)
 if np.any(src[~mask,3]>0):
  # Original palette required to preserve opaque pixels outside the selected crop.
  pp=pal(a,b);force=True
 else:
  force=False;active=target[target[:,:,3]>=128,:3];vals=sorted(set(to565(c) for c in active))
  if not vals:a=b=0
  else:
   cs=np.stack([rgb(v) for v in vals]);dist=np.square(cs[:,None,:]-cs[None,:,:]).sum(axis=-1);i,j=np.unravel_index(dist.argmax(),dist.shape);a,b=sorted((vals[i],vals[j]))
  pp=pal(a,b)
 out=np.zeros((4,4),dtype=np.uint8)
 for y in range(4):
  for x in range(4):
   if not mask[y,x]:
    if force:out[y,x]=indices[y,x]
    else:assert src[y,x,3]==0;out[y,x]=3
    continue
   q=target[y,x].astype('int32');opaque=q[3]>=128
   if not opaque:
    assert a<=b,'boundary original palette lacks transparent slot';out[y,x]=3
   else:
    ids=[i for i in range(4) if pp[i,3]>0];out[y,x]=min(ids,key=lambda i:int(np.square(pp[i,:3]-q[:3]).sum()))
 p=0
 for v in out.flat:p=(p<<2)|int(v)
 data=struct.pack('>HHI',a,b,p);new,_=decode_block(data);assert np.array_equal(new[~mask],src[~mask]);return data

def ink(src,text,color,fontdir):
 h,w=src.shape[:2];alpha=Image.fromarray(src[:,:,3]);bb=alpha.getbbox();assert bb and w>=8 and h>=8
 font=ImageFont.truetype(str(fontdir/'impact.ttf'),72);L,T,R,B=font.getbbox(text);m=Image.new('L',(R-L+8,B-T+8));ImageDraw.Draw(m).text((4-L,4-T),text,font=font,fill=255);m=m.crop(m.getbbox());H=min(h-2,bb[3]-bb[1]);W=max(1,round(H*m.width/m.height));s=min(1,(w-2)/W);W=max(1,round(W*s));H=max(5,round(H*s));m=m.resize((W,H),Image.Resampling.LANCZOS);full=Image.new('L',(w,h));full.paste(m,(max(1,min(w-W-1,(bb[0]+bb[2]-W)//2)),max(1,min(h-H-1,(bb[1]+bb[3]-H)//2))));a=np.asarray(full);out=np.zeros((h,w,4),dtype=np.uint8);stroke=np.asarray(full.filter(ImageFilter.MaxFilter(3)))>=128;out[stroke]=(0,0,0,255);out[a>=96]=(*color,255);return out

def build_cmpr(root,source,fontdir):
 from cmpr_assets import common
 return common(root,source)

def build_cmpr_procedural(root,source,fontdir):
 p=root/'ceviri/cmpr_labels.csv';rows=list(csv.DictReader(p.open(encoding='utf8')));name='COMMON.gvx';b=(source/'files/spr'/name).read_bytes();out=bytearray(b);n,idx,count,sp=struct.unpack_from('>4I',b);base=idx+4*n;ss=[struct.unpack_from('>IIffffHHHH',b,sp+32*i) for i in range(count)];maps={};seen=set();records=[]
 for row in rows:
  i=int(row['sprite']);t=int(row['texture']);x,y,X,Y=map(lambda k:int(row[k]),('x','y','X','Y'));assert i not in seen and (t,x,y,X,Y)==(ss[i][0],*ss[i][-4:]);seen.add(i)
  assert all(j==i or z[0]!=t or max(x,z[-4])>=min(X,z[-2]) or max(y,z[-3])>=min(Y,z[-1]) for j,z in enumerate(ss))
  start=base+struct.unpack_from('>I',b,idx+4*t)[0];w,h=struct.unpack_from('>HH',b,start+28);assert b[start+27]==14 and 0<=x<X<=w and 0<=y<Y<=h
  if t not in maps:
   raw=b[start+32:start+32+w*h//2];before=decode_texture(raw,w,h);maps[t]=(start,w,h,raw,before,before.copy(),np.zeros((h,w),bool))
  _,_,_,raw,old,new,mask=maps[t];orig=old[y:Y,x:X];assert sha(orig.tobytes())==row['source_sha256'];color=tuple(bytes.fromhex(row['color']));assert len(color)==3
  regions=[(0,X-x,row['TR'])] if row['style']=='plain' else [(0,75,'ŞU TUŞA'),(95,X-x,'BAS')];assert row['style'] in ('plain','plus')
  for l,r,text in regions:
   assert not mask[y:Y,x+l:x+r].any();new[y:Y,x+l:x+r]=ink(orig[:,l:r],text,color,fontdir);mask[y:Y,x+l:x+r]=True
  records.append({'sprite':i,'TR':row['TR'],'source_sha256':row['source_sha256']})
 stats=[]
 for t,(start,w,h,raw,old,new,mask) in maps.items():
  changed=0
  for yy in range(0,h,4):
   for xx in range(0,w,4):
    m=mask[yy:yy+4,xx:xx+4]
    if not m.any():continue
    pos=off(w,xx,yy);q=block_encode(raw[pos:pos+8],new[yy:yy+4,xx:xx+4],m);out[start+32+pos:start+32+pos+8]=q;changed+=q!=raw[pos:pos+8]
  result=decode_texture(out[start+32:start+32+w*h//2],w,h);assert np.array_equal(old[~mask],result[~mask]);stats.append({'texture':t,'changed_blocks':changed,'mask_pixels':int(mask.sum())})
 dest=root/'yama/riivolution/RGSP8P/files/spr'/name;dest.write_bytes(out);return {'file':name,'source_sha256':sha(b),'patched_sha256':sha(out),'csv_sha256':sha(p.read_bytes()),'size':len(b),'records':records,'textures':stats}
