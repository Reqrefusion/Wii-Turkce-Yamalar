"""Source-bound native TPL CI4/IA4 label payloads; no archive repack or palette changes."""
import csv,hashlib,math,struct,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter

def sha(b):return hashlib.sha256(b).hexdigest()
def rows(root):return list(csv.DictReader((root/'ceviri/ss_ui.csv').open(encoding='utf-8-sig',newline='')))
def parse(raw,member,tpl):
 count=struct.unpack_from('>I',raw)[0];off=struct.unpack_from('>I',raw,16+4*member)[0];end=struct.unpack_from('>I',raw,16+4*(member+1))[0] if member+1<count else len(raw)
 kind=raw[16+4*count+4*member:20+4*count+4*member];assert kind in (b'EFF\0',b'UWF\0')
 pos=off+tpl;q=raw[pos:end];assert struct.unpack_from('>III',q)==(0x20af30,1,12)
 hptr,palptr=struct.unpack_from('>II',q,12);h,w,fmt,po=struct.unpack_from('>HHII',q,hptr);assert fmt in (8,2)
 if fmt==8:
  count,_,__,pf,pp=struct.unpack_from('>HBBII',q,palptr);assert count==16 and pf==2;palette=[]
  for j in range(count):
   v=struct.unpack_from('>H',q,pp+2*j)[0]
   if v&0x8000:palette.append(((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255))
   else:palette.append(((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7))
  bw,bh,z=8,8,32
 else:
  assert palptr==0;palette=[((v&15)*17,)*3+((v>>4)*17,) for v in range(256)];bw,bh,z=8,4,32
 pw=(w+bw-1)//bw*bw;ph=(h+bh-1)//bh*bh;length=pw*ph//(bw*bh)*z;absolute=pos+po;assert absolute+length<=end
 return dict(w=w,h=h,fmt=fmt,absolute=absolute,length=length,pw=pw,ph=ph,bw=bw,bh=bh,palette=palette,payload=raw[absolute:absolute+length],header=raw[pos:absolute])
def indices(t):
 w,h,pw,ph,bw,bh,fmt=(t[k] for k in ['w','h','pw','ph','bw','bh','fmt']);b=t['payload'];out=[0]*(pw*ph);o=0
 for y in range(0,ph,bh):
  for x in range(0,pw,bw):
   block=b[o:o+32];o+=32
   for j in range(bw*bh):out[(y+j//bw)*pw+x+j%bw]=(block[j//2]>>4 if j%2==0 else block[j//2]&15) if fmt==8 else block[j]
 return out

def image(t,ix=None):
 ix=indices(t) if ix is None else ix;im=Image.new('RGBA',(t['pw'],t['ph']));im.putdata([t['palette'][v] for v in ix]);return im.crop((0,0,t['w'],t['h']))
def encode(t,ix):
 out=bytearray();pw,ph,bw,bh,fmt=(t[k] for k in ['pw','ph','bw','bh','fmt'])
 for y in range(0,ph,bh):
  for x in range(0,pw,bw):
   block=[ix[(y+j//bw)*pw+x+j%bw] for j in range(bw*bh)]
   out.extend([(block[j]<<4)|block[j+1] for j in range(0,len(block),2)] if fmt==8 else block)
 assert len(out)==t['length'];return bytes(out)
def premul(c):return tuple(c[k]*c[3]/255 for k in range(3))+(c[3],)
def legend(t,text):
 # This atlas contains eight text cells only, at an 18px vertical stride.
 assert (t['w'],t['h'],t['fmt'])==(136,142,8)
 words=text.split('|');assert len(words)==8
 original=indices(t);out=original[:];pal=t['palette'];prem=[premul(c) for c in pal]
 font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts','georgiaz.ttf'),72)
 # Anchor each translated word to the native heading/subheading column.
 for k,(word,xx) in enumerate(zip(words,(0,21,21,21,0,21,21,21))):
  y=k*18;hh=min(18,t['h']-y)
  box=font.getbbox(word);src=Image.new('L',(box[2]-box[0]+20,box[3]-box[1]+20));ImageDraw.Draw(src).text((10-box[0],10-box[1]),word,font=font,fill=255);src=src.crop(src.getbbox())
  right=(45,65,86,106,44,96,136,86)[k]
  nh=hh-5;nw=min(right-xx-2,max(1,round(src.width*nh/src.height)))
  small=src.resize((nw,nh),Image.Resampling.LANCZOS)
  layer=Image.new('L',(t['w'],hh));layer.paste(small,(xx+1,1))
  edge=layer.filter(ImageFilter.MaxFilter(3))
  for j in range(hh):
   for x in range(t['w']):
    a=layer.getpixel((x,j))/255;e=edge.getpixel((x,j))/255
    if e==0:out[(y+j)*t['pw']+x]=3;continue
    target=tuple(pal[15][c]*a+pal[10][c]*max(0,e-a) for c in range(3))+(e*255,)
    out[(y+j)*t['pw']+x]=min(range(16),key=lambda i:sum((prem[i][c]-target[c])**2 for c in range(4)))
 return encode(t,out)
def render(t,text,style):
 from native_assets import raster_apply
 return raster_apply(t,text,style)

def render_procedural(t,text,style):
 if style=='legend':return legend(t,text)

 w,h=t['w'],t['h'];src=image(t);bb=src.getchannel('A').point(lambda a:255 if a>40 else 0).getbbox();assert bb
 left,top,right,bottom=bb;pw=t['pw'];original=indices(t);pal=t['palette'];native=[pal[v] for v in set(original)];ink=[c for c in native if c[3]>140];assert ink
 lum=lambda c:sum(c[:3]);face=max(ink,key=lum);shadow=min(ink,key=lum)
 if style=='highlight':
  red=[c for c in ink if c[0]>1.4*c[1] and c[0]>1.2*c[2]]
  if red:face=max(red,key=lum)
 # Render face/outline at high resolution; preserve native tight bbox and leave padding byte exact.
 font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts','georgiab.ttf' if style!='italic' else 'georgiaz.ttf'),100)
 pad=18;box=font.getbbox(text);mask=Image.new('L',(box[2]-box[0]+2*pad,box[3]-box[1]+2*pad));ImageDraw.Draw(mask).text((pad-box[0],pad-box[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox())
 outline=max(1,round((bottom-top)*.10));target_h=max(5,bottom-top-2*outline);target_w=max(4,right-left-2*outline)
 # Preserve at least the native text height when feasible. Use the full logical
 # width (never padded texels) and modest horizontal compression for long Turkish.
 nh=target_h;natural=round(mask.width*nh/mask.height);nw=min(w-2*outline,max(1,natural))
 if nw<natural*.58:nh=max(5,round(nh*nw/(natural*.58)))
 nw=min(w-2*outline,max(1,round(mask.width*nh/mask.height)))
 small=mask.resize((nw,nh),Image.Resampling.LANCZOS);layer=Image.new('L',(w,h));xx=max(outline,min(w-nw-outline,(left+right-nw)//2));yy=max(outline,min(h-nh-outline,(top+bottom-nh)//2));layer.paste(small,(xx,yy));edge=layer.filter(ImageFilter.MaxFilter(2*outline+1))
 prem=[premul(c) for c in pal];blank=min(range(len(pal)),key=lambda i:pal[i][3]);assert pal[blank][3]==0
 out=original[:]
 for y in range(h):
  for x in range(w):
   a=layer.getpixel((x,y))/255;e=edge.getpixel((x,y))/255
   if e==0:out[y*pw+x]=blank;continue
   fg=a*face[3]/255;bg=max(0,e-a)*shadow[3]/255;target=tuple(face[k]*fg+shadow[k]*bg for k in range(3))+((fg+bg)*255,)
   out[y*pw+x]=min(range(len(pal)),key=lambda i:sum((prem[i][k]-target[k])**2 for k in range(4)))
 return encode(t,out)
def filename(r):return 'ssui_'+r['file']+'.m'+r['member']+'.'+r['tpl_offset']+'.bin'
def build(Y,kay,root):
 patches={};cache={};rendered={};rr=rows(root);assert len(rr)==136
 for r in rr:
  if r['file'] not in cache:cache[r['file']]=(kay/'files/SS/eng'/r['file']).read_bytes()
  b=cache[r['file']];assert sha(b)==r['source_sha256']
  t=parse(b,int(r['member']),int(r['tpl_offset'],16));assert all(int(r[k])==t[k] for k in ('w','h','fmt','absolute','length')) and sha(t['payload'])==r['payload_sha256'] and sha(t['header'])==r['header_sha256']
  key=(r['header_sha256'],r['payload_sha256'],r['TR'],r['style'])
  if key not in rendered:rendered[key]=render(t,r['TR'],r['style'])
  out=rendered[key];assert out!=t['payload'];patches[filename(r)]=out
 for name,b in patches.items():(Y.YAMA/'overlays'/name).write_bytes(b)
 print('SS raster:',len(rr),'native labels',sum(map(len,patches.values())),'bytes')
 return patches
