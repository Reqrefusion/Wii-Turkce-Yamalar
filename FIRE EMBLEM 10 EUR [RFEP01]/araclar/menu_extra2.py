"""Pure IA4/IA8/CMPR labels, preserving native block layout and nontext pixels."""
import csv,hashlib,struct,collections,os
import native_graphics_inputs as NI
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from font_tr import lz10,compress
import menu_extra as M
ROOT=M.ROOT;SOURCE=M.SOURCE
sha=M.sha

def tex(b,i):
 assert b[:4]==bytes.fromhex('0020af30');n,t=struct.unpack_from('>II',b,4);assert 0<=i<n
 hdr,pal=struct.unpack_from('>II',b,t+i*8);h,w,fmt,o=struct.unpack_from('>HHII',b,hdr); assert fmt in (2,3,14) and pal==0
 bw,bh={2:(8,4),3:(4,4),14:(8,8)}[fmt];assert w%bw==h%bh==0;z=w//bw*h//bh*32;assert o+z<=len(b);return w,h,fmt,o,z

def rgb(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31,255)
def colors(a,b):
 r,s=rgb(a),rgb(b);m=lambda n,d:tuple((n*r[k]+(d-n)*s[k])//d for k in range(4));return [r,s,m(2,3),m(1,3)] if a>b else [r,s,m(1,2),(0,0,0,0)]
def decblock(q):
 a,b,z=struct.unpack('>HHI',q);c=colors(a,b);return [c[(z>>(30-2*j))&3] for j in range(16)]
def decode(q,w,h,fmt):
 im=Image.new('RGBA',(w,h));px=im.load();pos=0;bw,bh={2:(8,4),3:(4,4),14:(8,8)}[fmt]
 for y in range(0,h,bh):
  for x in range(0,w,bw):
   if fmt==14:
    for dx,dy in ((0,0),(4,0),(0,4),(4,4)):
     for j,c in enumerate(decblock(q[pos:pos+8])):px[x+dx+j%4,y+dy+j//4]=c
     pos+=8
   else:
    z=q[pos:pos+32];pos+=32
    for j in range(bw*bh):
     v,a=((z[j]&15)*17,(z[j]>>4)*17) if fmt==2 else (z[2*j+1],z[2*j]);px[x+j%bw,y+j//bw]=(v,v,v,a)
 assert pos==len(q);return im

def rgb565(c):return round(c[0]*31/255)<<11|round(c[1]*63/255)<<5|round(c[2]*31/255)
def cmpr_block(px):
 opaque=[c for c in px if c[3]>=90]
 if not opaque:return struct.pack('>HHI',0,0,0xffffffff)
 dark=min(opaque,key=lambda c:sum(c[:3]));light=max(opaque,key=lambda c:sum(c[:3]));a,b=sorted((rgb565(dark),rgb565(light)))
 if len(opaque)==16 and a!=b:a,b=b,a
 c=colors(a,b);limit=4 if a>b else 3;indices=0
 for v in px:
  j=3 if v[3]<90 else min(range(limit),key=lambda q:sum((v[k]-c[q][k])**2 for k in range(3)))
  indices=(indices<<2)|j
 return struct.pack('>HHI',a,b,indices)
def encode(im,old,fmt):
 w,h=im.size;px=im.load();src=decode(old,w,h,fmt);ox=src.load();out=bytearray(old);pos=0;bw,bh={2:(8,4),3:(4,4),14:(8,8)}[fmt]
 for y in range(0,h,bh):
  for x in range(0,w,bw):
   if fmt==14:
    for dx,dy in ((0,0),(4,0),(0,4),(4,4)):
     coords=[(x+dx+j%4,y+dy+j//4) for j in range(16)];new=[px[v] for v in coords]
     if any(ox[v][3] for v in coords) or any(c[3]>=90 for c in new):out[pos:pos+8]=cmpr_block(new)
     pos+=8
   else:
    for j in range(bw*bh):
     xx=x+j%bw;yy=y+j//bw;R,g,b,a=px[xx,yy];v=round((R+g+b)/3);qa=round(a/17) if fmt==2 else a
     if qa==0 and ox[xx,yy][3]==0:continue
     if fmt==2:out[pos+j]=(qa<<4)|round(v/17)
     else:out[pos+j*2:pos+j*2+2]=bytes((qa,v))
    pos+=32
 assert pos==len(old);return bytes(out)

def draw(src,text,style):
 w,h=src.size;maximum=max(src.getchannel('A').getdata());assert maximum>0
 bb=src.getchannel('A').point(lambda a:255 if a>=max(1,round(maximum*.25)) else 0).getbbox();assert bb
 x,y,X,Y=bb;cols=collections.Counter((r,g,b) for r,g,b,a in src.getdata() if a>=round(maximum*.8));assert cols
 base=cols.most_common(1)[0][0];fontname='timesbi.ttf' if style in ('base','speech') else 'arialbd.ttf';stroke=1 if style in ('result','record') else 0
 if style=='result':
  base=max((c for c,n in cols.items() if n>=2),key=lambda c:sum(c),default=base);fontname='timesbd.ttf';stroke=1
  tint=next((c for c,n in cols.most_common() if max(c)-min(c)>=20 and sum(c)>100), (40,40,40))
 if style=='expglow':fontname='times.ttf';stroke=1
 font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts',fontname),100);box=font.getbbox(text);mask=Image.new('L',(box[2]-box[0]+20,box[3]-box[1]+20));ImageDraw.Draw(mask).text((10-box[0],10-box[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox())
 nh=max(5,Y-y-2*stroke);natural=round(mask.width*nh/mask.height);nw=min(w-2*stroke,max(1,natural))
 if nw<natural*.55:nh=max(5,round(nh*nw/(natural*.55)))
 nw=min(w-2*stroke,max(1,round(mask.width*nh/mask.height)))
 layer=Image.new('L',(w,h));xx=max(stroke,min(w-nw-stroke,(x+X-nw)//2));yy=max(stroke,min(h-nh-stroke,(y+Y-nh)//2));layer.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(xx,yy));edge=layer.filter(ImageFilter.MaxFilter(2*stroke+1)) if stroke else layer
 canvas=Image.new('RGBA',(w,h));ip=canvas.load();mp=layer.load();sp=edge.load()
 if style=='expglow':
  glow=edge.filter(ImageFilter.GaussianBlur(1.6));gp=glow.load()
  for yy in range(h):
   for xx in range(w):
    a=mp[xx,yy]/255;g=gp[xx,yy]/255
    if a>.65:ip[xx,yy]=(13,13,13,round(255*a))
    elif g:ip[xx,yy]=(199,199,199,round(180*g))
  return canvas
 for yy in range(h):
  for xx in range(w):
   a=mp[xx,yy]/255;s=sp[xx,yy]/255
   if s==0:continue
   c=tuple(round(base[k]*a/s+tint[k]*(1-a/s)) for k in range(3)) if style=='result' else tuple(round(v*a/s) for v in base) if stroke else base;ip[xx,yy]=c+(round(s*maximum),)
 return canvas

def rows(root):return list(csv.DictReader((root/'ceviri/menu_extra2.csv').open(encoding='utf-8-sig',newline='')))
def build(root=ROOT,source=SOURCE):
 rr=rows(root);assert len(rr)==16;groups=collections.defaultdict(list)
 for r in rr:groups[r['path']].append(r)
 assert len(groups)==7;out={};cache={}
 for path,rs in groups.items():
  packed=(source/path).read_bytes();raw=lz10(packed);new=bytearray(raw);spans=[]
  for r in rs:
   assert sha(packed)==r['source_sha256'];w,h,fmt,o,z=tex(raw,int(r['index']));assert (w,h,fmt,o,z)==tuple(int(r[k]) for k in ('width','height','format','offset','length'));a=raw[o:o+z];assert sha(a)==r['texture_sha256']
   key=(path,r['index']);b=cache.get(key)
   if b is None:b=encode(NI.expected('extra2',r,a,lambda:draw(decode(a,w,h,fmt),r['TR'],r['style'])),a,fmt);cache[key]=b
   assert len(b)==len(a) and a!=b;new[o:o+z]=b;spans.append((o,o+z))
  assert all(a[1]<=b[0] for a,b in zip(sorted(spans),sorted(spans)[1:]));out[path]=compress(bytes(new));assert lz10(out[path])==bytes(new)
 return out
