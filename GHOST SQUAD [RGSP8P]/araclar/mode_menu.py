"""Render locale-specific MODE GVX RGB5A3 sprite labels without relocating any bytes."""
import csv,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
REL='spr/MODE.gvx'
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(v):
 opaque=(v&0x8000)!=0
 return Image.fromarray(np.stack([np.where(opaque,((v>>10)&31)*255//31,((v>>8)&15)*17),np.where(opaque,((v>>5)&31)*255//31,((v>>4)&15)*17),np.where(opaque,(v&31)*255//31,(v&15)*17),np.where(opaque,255,((v>>12)&7)*255//7)],axis=-1).astype('uint8'),'RGBA')
def encode(im,orig):
 a=np.asarray(im).astype('uint16');r,g,b,alpha=a.transpose(2,0,1);q7=(alpha*7+127)//255
 v=np.where(alpha>=248,0x8000|((r*31+127)//255<<10)|((g*31+127)//255<<5)|(b*31+127)//255,(q7<<12)|((r+8)//17<<8)|((g+8)//17<<4)|(b+8)//17)
 transparent=(orig&0xf000)==0
 v=np.where(q7==0,np.where(transparent,orig,orig&0x0fff),v)
 return v.astype('>u2')
def paint(im,txt,style,fontdir):
 w,h=im.size;arr=np.asarray(im);r,g,b,a=arr.transpose(2,0,1)
 flip=style.endswith('_flip');style=style.removesuffix('_flip')
 if flip:im=im.transpose(Image.Transpose.ROTATE_180); arr=np.asarray(im);r,g,b,a=arr.transpose(2,0,1)
 if style in ('difficulty','green_small'): mask=(a>150)&(g>np.maximum(r,b).astype('int16')+25)&(g>55)
 elif style in ('warm','gold','type'):mask=(a>170)&(r>180)&(g>50)
 else:mask=(a>190)&(r>180)&(g>150)&(b>100)
 if not mask.any():mask=a>100
 ys,xs=np.where(mask);x0,x1,y0,y1=int(xs.min()),int(xs.max()+1),int(ys.min()),int(ys.max()+1)
 bold=style in ('header','gold','type','white','green_small','warm');name='impact.ttf' if style in ('gold','type','white','green_small') else 'arialbd.ttf' if bold else 'arial.ttf'
 font=ImageFont.truetype(str(fontdir/name),72);l,t,R,B=font.getbbox(txt);glyph=Image.new('L',(R-l+8,B-t+8));ImageDraw.Draw(glyph).text((4-l,4-t),txt,font=font,fill=255);glyph=glyph.crop(glyph.getbbox())
 pad=5 if style in ('red','header','green','difficulty') else 3 if style in ('black','gold','warm','type') else 1
 H=min(y1-y0,h-2*pad);W=min(w-2*pad,max(1,round(glyph.width*H/glyph.height)))
 assert W>=3 and H>=8,(txt,W,H)
 glyph=glyph.resize((W,H),Image.Resampling.LANCZOS);x=min(w-W-pad,max(pad,round((x0+x1-W)/2)));y=min(h-H-pad,max(pad,round((y0+y1-H)/2)));m=Image.new('L',im.size);m.paste(glyph,(x,y))
 out=Image.new('RGBA',im.size)
 def layer(color,alpha):
  q=Image.new('RGBA',im.size,color);q.putalpha(alpha);out.alpha_composite(q)
 if style in ('red','warm','black','green','header','gold','type','difficulty','green_small'):
  if style=='red':
   layer((255,0,0),m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(3)))
   layer((255,0,0),m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1)))
  elif style in ('green','header','gold','difficulty'):
   layer((0,125,0),m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1))) if style=='difficulty' else layer((0,205,0),m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(2)))
   if style!='difficulty':layer((0,0,0),m.filter(ImageFilter.MaxFilter(3)))
  elif style=='green_small':layer((0,0,0),m.filter(ImageFilter.MaxFilter(3)))
  else:
   if style=='black':layer((240,0,0),m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)))
   elif style in ('warm','type'):layer((220,20,0),m.filter(ImageFilter.MaxFilter(3)))
   layer((0,0,0),m.filter(ImageFilter.MaxFilter(3)))
 if style in ('gold','warm','type','difficulty','green_small'):
  vals={'gold':((255,255,255),(255,184,0)),'warm':((255,255,255),(255,160,0)),'type':((255,255,255),(255,85,0)),'difficulty':((125,255,0),(65,255,0)),'green_small':((30,160,0),(0,45,0))}
  top,bottom=vals[style];f=np.clip((np.arange(h)-y)/max(1,H-1),0,1)[:,None];rgb=(np.array(top)*(1-f)+np.array(bottom)*f).astype('uint8');q=Image.fromarray(np.repeat(rgb[:,None,:],w,axis=1),'RGB').convert('RGBA');q.putalpha(m);out.alpha_composite(q)
 else:layer((255,255,255),m)
 return out.transpose(Image.Transpose.ROTATE_180) if flip else out
def build_mode(root,source,fontdir,preview=None):
 p=source/'files'/REL;b=p.read_bytes();out=bytearray(b);n,idx,count,sp=struct.unpack_from('>4I',b);base=idx+4*n
 sprites=[struct.unpack_from('>IIffffHHHH',b,sp+32*i) for i in range(count)];rows=list(csv.DictReader((root/'ceviri/mode_labels.csv').open(encoding='utf-8')))
 records=[];pics=[]
 for row in rows:
  i,t,x,y,X,Y=[int(row[k]) for k in ('sprite','texture','x','y','X','Y')]
  s=sprites[i];assert (t,x,y,X,Y)==(s[0],*s[-4:])
  for j,z in enumerate(sprites):
   if j!=i and z[0]==t:
    u,v,U,V=z[-4:];assert max(x,u)>=min(X,U) or max(y,v)>=min(Y,V),(i,j)
  o=base+struct.unpack_from('>I',b,idx+4*t)[0];w,h=struct.unpack_from('>HH',b,o+28);assert b[o+27]==5 and 0<=x<X<=w and 0<=y<Y<=h
  vals=np.frombuffer(b,dtype='>u2',offset=o+32,count=w*h).reshape(h//4,w//4,4,4).transpose(0,2,1,3).reshape(h,w)
  before=vals[y:Y,x:X].copy();im=decode(before)
  from rgb_assets import apply
  packed=apply('MODE.gvx',row,before);assert (before!=packed).any()
  for yy in range(y,Y):
   for xx in range(x,X):
    j=o+32+2*((yy//4)*(w//4)*16+(xx//4)*16+(yy%4)*4+xx%4);out[j:j+2]=int(packed[yy-y,xx-x]).to_bytes(2,'big')
  records.append({'sprite':i,'before_sha256':sha(before.astype('>u2').tobytes()),'after_sha256':sha(packed.tobytes()),'TR':row['TR']})
  pics.append((i,im,decode(packed)))
 dest=root/'yama/riivolution/RGSP8P/files'/REL;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(out)
 if preview:
  preview.mkdir(parents=True,exist_ok=True)
  for j in range(0,len(pics),16):
   sheet=Image.new('RGB',(1040,16*65),'#222222');d=ImageDraw.Draw(sheet)
   for k,(i,a,c) in enumerate(pics[j:j+16]):
    d.text((2,k*65),str(i),fill='white')
    for x,v in ((42,a),(550,c)):sheet.paste(v,(x,k*65+5),v)
   sheet.save(preview/f'mode_{j:03}.png')
 return {'source_sha256':sha(b),'patched_sha256':sha(out),'csv_sha256':sha((root/'ceviri/mode_labels.csv').read_bytes()),'size':len(b),'records':records}
