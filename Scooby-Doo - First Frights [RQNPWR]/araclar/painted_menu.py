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


from pathlib import Path
FONTDIR=Path('C:/Windows/Fonts')
def rows(root,index):
 return [z for z in csv.DictReader((root/'ceviri/painted_labels.csv').open(encoding='utf8')) if int(z['chunk'])==index]

def find_texture(raw,index):
 # Native RenderTextureSet directory identifies data/palette/format and all image levels.
 from yama_uret import native_resources,u16,u32,be
 targets=[]
 for (tag,name),parts in native_resources(raw):
  if tag!=b'RenderTextureSet':continue
  assert len(parts)==5 and [t for t,v in parts]==[0x40071,0x41033,0x201034,0x201035,0x40002]
  meta=parts[1][1];n=u16(meta,4);m=u32(meta,8);names=meta[24:m].split(b'\0')[:n];d=parts[3][1]
  data_pos=raw.find(d);assert data_pos>=0 and raw[data_pos-4:data_pos]==bytes.fromhex('35102000')
  for j,tex in enumerate(names):
   q=m+j*92;w,h=struct.unpack_from('>2H',meta,q+52);fmt=u16(meta,q+64);start=be(meta,q+72);end=be(meta,q+92+72) if j+1<n else len(d)
   assert 0<=start<end<=len(d)
   targets.append((j,tex,fmt,w,h,data_pos+start,end-start))
 return targets

def render_name(src,text):
 h,w=src.shape[:2];m=Image.fromarray(src[:,:,3]);bb=m.getbbox();assert bb
 f=ImageFont.truetype(str(FONTDIR/'comicbd.ttf'),100);l,t,R,B=f.getbbox(text)
 glyph=Image.new('L',(R-l+8,B-t+8));ImageDraw.Draw(glyph).text((4-l,4-t),text,font=f,fill=255);glyph=glyph.crop(glyph.getbbox())
 H=min(h-4,bb[3]-bb[1]-3);W=max(1,round(H*glyph.width/glyph.height));s=min(1,(w-8)/W,(bb[2]-bb[0]-4)/W);W=max(1,round(W*s));H=max(5,round(H*s))
 m=Image.new('L',(w,h));x=max(2,min(w-W-2,(bb[0]+bb[2]-W)//2));y=max(2,min(h-H-2,(bb[1]+bb[3]-H)//2));m.paste(glyph.resize((W,H),Image.Resampling.LANCZOS),(x,y))
 mask=np.asarray(m);outline=np.asarray(m.filter(ImageFilter.MaxFilter(5)))>=96
 result=np.zeros((h,w,4),dtype=np.uint8);result[outline]=(0,0,0,255);result[mask>=96]=(255,255,255,255)
 return result

def render_strap(src,text,style):
 h,w=src.shape[:2];assert np.all(src[:,:,3]==255)
 # Native screenshots show pure white background, separated from hands/controller/logo.
 # In annotated rectangle everything nonwhite is original typography or its CMPR fringe.
 lines=text.splitlines();ink=(src[:,:,:3].min(2)<220)
 yy,xx=np.where(ink);assert len(xx)>10
 font=ImageFont.truetype(str(FONTDIR/'arial.ttf'),72)
 top=max(1,int(yy.min()));left=max(1,int(xx.min()));bottom=min(h-1,int(yy.max()+1))
 pitch=(bottom-top)/len(lines);H=round(pitch*0.78);out=Image.new('RGBA',(w,h),'white');color=(110,110,110,255) if style=='gray' else (0,174,222,255)
 for j,t in enumerate(lines):
  l,v,R,B=font.getbbox(t);g=Image.new('L',(R-l+8,B-v+8));ImageDraw.Draw(g).text((4-l,4-v),t,font=font,fill=255);g=g.crop(g.getbbox());W=min(w-left-2,max(1,round(H*g.width/g.height*0.83)));y=max(0,min(h-H,round(top+j*pitch)))
  g=g.resize((W,H),Image.Resampling.LANCZOS);out.paste(color,(left,y,left+W,y+H),g)
 return np.asarray(out)

def region_level(row,level):
 x,y,X,Y=map(lambda k:int(row[k]),('x','y','X','Y'))
 scale=1<<level
 # Three detailed mip levels retain separate source lines. Lower 64x32/32x16/16x8
 # alpha support overlaps adjacent labels; leave those exact native bytes.
 return (x//scale,(y+scale//2)//scale,X//scale,(Y+scale//2)//scale)

def apply_graphics(root,index,raw,preview=None,use_assets=True):
 rs=rows(root,index)
 if not rs:return raw
 targets={t[0]:t for t in find_texture(raw,index)};out=bytearray(raw)
 for j in sorted({int(z['texture']) for z in rs}):
  _,tex,fmt,w,h,start,size=targets[j];assert fmt==14
  rr=[z for z in rs if int(z['texture'])==j];style=rr[0]['style'];levels=3 if style=='name' else 1
  assert (w,h,size)==((512,256,87360) if style=='name' else (640,480,153600))
  top=decode_texture(raw[start:start+w*h//2],w,h);rendered={}
  for r in rr:
   x,y,X,Y=region_level(r,0);src=top[y:Y,x:X];assert sha(src.tobytes())==r['source_sha256']
   if use_assets:
    from painted_assets import render
    rendered[r['EN']]=render(r,src)
   else:rendered[r['EN']]=render_name(src,r['TR']) if r['style']=='name' else render_strap(src,r['TR'],r['style'])
  pos=start
  for lv in range(levels):
   W,H=w>>lv,h>>lv;length=W*H//2;data=raw[pos:pos+length];source=decode_texture(data,W,H);target=source.copy();mask=np.zeros((H,W),bool)
   for r in rr:
    x,y,X,Y=region_level(r,lv);assert not mask[y:Y,x:X].any();mask[y:Y,x:X]=True
    a=rendered[r['EN']]
    if lv:a=np.asarray(Image.fromarray(a).resize((X-x,Y-y),Image.Resampling.BOX))
    target[y:Y,x:X]=a
   for y in range(0,H,4):
    for x in range(0,W,4):
     m=mask[y:y+4,x:x+4]
     if not m.any():continue
     o=off(W,x,y);v=block_encode(data[o:o+8],target[y:y+4,x:x+4],m);out[pos+o:pos+o+8]=v
   actual=decode_texture(out[pos:pos+length],W,H);assert np.array_equal(actual[~mask],source[~mask])
   if preview and lv==0:
    preview.mkdir(exist_ok=True,parents=True);im=Image.fromarray(actual);bg=Image.new('RGBA',im.size,'#454545');bg.alpha_composite(im);bg.convert('RGB').save(preview/f'{index}_{j}_TR.png')
   pos+=length
 return bytes(out)
