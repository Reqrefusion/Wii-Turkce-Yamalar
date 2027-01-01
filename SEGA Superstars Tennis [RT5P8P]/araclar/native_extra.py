"""Native English Wii safety raster labels + late English legal TEXT copy."""
from format import *
import font,hashlib,collections
from PIL import Image,ImageDraw,ImageFont
# Native physical aliases; English source content hashes proven.
CANON={0x1fcecf41:0x1fcecf41,0x23bff11c:0x1fcecf41,0x33d0de18:0x33d0de18,0x73275fcb:0x33d0de18,0x6fb4f370:0x6fb4f370,0x3e6070bf:0x3e6070bf}
WARN_IDS=set(CANON)
EXTRA_TEXT=0x0bc4f552
SRC_HASH={0x1fcecf41:"5c57ec0694f05a6b6fc8d587f73672db59560578b4414d7a918c78617d4761d5",0x33d0de18:"2aea0073e191a5190453f27267fdd35e10127145bd6b66aced8498c66838727e",0x6fb4f370:"6fff9e747aa86eb54dc29a3fdb8a61daba76d1497d2a5cb23be4a941418b9380",0x3e6070bf:"1094e10abb38e68091629ee4d8e9c856724b3d291704a82807d3802049f7bf80"}
def sha(b):return hashlib.sha256(b).hexdigest()
def csvhash():return sha((GAME/'ceviri/native_warning.csv').read_bytes())
def rows():
 out=collections.defaultdict(list)
 with (GAME/'ceviri/native_warning.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):out[int(r['entry'],16),int(r['texture'],16)].append(r)
 assert len(out)==8 and all(len(v)==2 and {r['style'] for r in v}=={'gray','cyan'} for v in out.values())
 return out
def rgba8(raw,w,h):
 im=Image.new('RGBA',(w,h));p=im.load();pos=0
 for y in range(0,h,4):
  for x in range(0,w,4):
   for k in range(16):
    a,r=raw[pos+2*k:pos+2*k+2];g,b=raw[pos+32+2*k:pos+34+2*k];p[x+k%4,y+k//4]=(r,g,b,a)
   pos+=64
 return im
def region(r):
 return tuple(int(r[k]) for k in ('x0','y0','x1','y1'))
def draw_region(im,r):
 x0,y0,x1,y1=region(r);assert all(v%4==0 for v in (x0,y0,x1,y1))
 old=im.crop((x0,y0,x1,y1));assert all(p[3]==255 and not (p[0]>p[2]+12 and p[0]>p[1]+8) for p in old.getdata())
 dr=ImageDraw.Draw(im);dr.rectangle((x0,y0,x1-1,y1-1),fill=(255,255,255,255))
 cyan=r['style']=='cyan';size=(18 if cyan else 16) if im.height==360 else (22 if cyan else 20)
 fg=(0,164,215,255) if cyan else (100,100,100,255)
 ft=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/'+('arialbd.ttf' if cyan else 'arial.ttf')),size)
 lines=r['TR'].splitlines();leading=(21 if cyan else 19) if im.height==360 else (26 if cyan else 24)
 for i,line in enumerate(lines):
  bbox=ft.getbbox(line);x=x0+3-bbox[0];y=y0+3+i*leading-bbox[1]
  assert x+bbox[2]<=x1-2 and y+bbox[3]<=y1-1,(r,line,bbox)
  dr.text((x,y),line,font=ft,fill=fg)
def patch_warning(h,data,capture=None):
 canonical=CANON[h];assert sha(data)==SRC_HASH[canonical]
 rr=rows();tex=font.parse_tex(data);out=bytearray(data)
 for k,(x,raw) in tex.items():
  assert x[1] in (0,3) and x[4] in (640,) and x[5] in (360,480)
  records=rr[canonical,k];assert all(r['source_sha']==sha(raw) for r in records)
  w,hh=x[4:6];im=font.cmpr_decode(raw,w,hh) if x[1]==0 else rgba8(raw,w,hh)
  for r in records:
   if capture is None:
    from native_varliklari import warning_input
    im.paste(warning_input(canonical,k,raw,x,r),region(r)[:2])
   else:
    draw_region(im,r);capture(canonical,k,raw,x,r,im.crop(region(r)))
  start=16+x[6]
  if x[1]==0:
   compressed=font.cmpr_encode(im)
   # Copy only native DXT1 4x4 blocks wholly in warning text rectangles.
   for r in records:
    x0,y0,x1,y1=region(r)
    for yy in range(y0,y1,4):
     for xx in range(x0,x1,4):
      pos=((yy//8)*(w//8)+xx//8)*32+(yy%8//4*2+xx%8//4)*8
      out[start+pos:start+pos+8]=compressed[pos:pos+8]
  else:
   px=im.load()
   for r in records:
    x0,y0,x1,y1=region(r)
    for yy in range(y0,y1):
     for xx in range(x0,x1):
      pos=((yy//4)*(w//4)+xx//4)*64+((yy%4)*4+xx%4)*2
      red,green,blue,alpha=px[xx,yy]
      out[start+pos:start+pos+2]=bytes((alpha,red))
      out[start+pos+32:start+pos+34]=bytes((green,blue))
 result=bytes(out);assert len(result)==len(data) and result!=data
 return result
def generate(b,rec,lookup,lib,needed):
 h=EXTRA_TEXT;o,s,*_=rec[h];raw=b[o:o+s];cc=list(chunks(raw));dd={m:d for m,p,d in cc}
 canon=rec[0x7544ca86];c0={m:d for m,p,d in chunks(b[canon[0]:canon[0]+canon[1]])}
 assert dd[b'TEXT']==c0[b'TEXT'] and len(texts(dd[b'TEXT']))==10
 rows0=texts(dd[b'TEXT']);nchange=sum(lookup[v]!=v for k,v,p in rows0)
 dd[b'PTEX'],dd[b'FONT'],ng=font.patch(h,dd[b'PTEX'],dd[b'FONT'],lib,needed)
 dd[b'TEXT']=textpack(dd[b'TEXT'],lookup)
 yield h,b"".join(dd[m] for m,p,d in cc),len(rows0),nchange,ng,{'extra_text':True}
 cache={}
 for h in sorted(WARN_IDS):
  o,s,*_=rec[h];raw=b[o:o+s];c=CANON[h]
  assert sha(raw)==SRC_HASH[c]
  if c not in cache:cache[c]=patch_warning(h,raw)
  yield h,cache[c],0,0,0,{'warning':True}
