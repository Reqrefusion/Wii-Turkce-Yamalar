from pod_codec import *
from PIL import Image,ImageDraw
CHARS='ÇĞİÖŞÜçğıöşü';NEW='ĞİŞğış'
FONTS=['CONSOLE_DEBUG','HUD','MEDIUM','SMALL','TITLE']

def parse_fnt(b):
 lines=b.decode('ascii').splitlines();assert lines[0]=='// .FNT version' and lines[1]=='1';lo,hi=map(int,lines[5].split(','));glyphs=[tuple(float(i) for i in x.split(',')) for x in lines[6:] if x.strip()];assert len(glyphs)==hi-lo+1 and all(len(g)==9 for g in glyphs);return lines,lo,glyphs

def decode_tex(b):
 ver,fmt,w,h,palbits=struct.unpack_from('<5I',b);assert (ver,fmt,w,palbits)==(4,19,256,8) and len(b)==544+w*h and h in (256,512)
 pal=struct.unpack_from('>256H',b,32);alpha=[255 if v&0x8000 else ((v>>12)&7)*255//7 for v in pal];a=b[544:];im=Image.new('L',(w,h));px=im.load()
 for y in range(h):
  for x in range(w):px[x,y]=a[(y//4*(w//8)+x//8)*32+(y%4)*8+x%8]
 return im,alpha

def encode_tex(b,im):
 w,h=im.size; p=im.load();out=bytearray(im.width*im.height)
 for y in range(h):
  for x in range(w):out[(y//4*(w//8)+x//8)*32+(y%4)*8+x%8]=p[x,y]
 hd=bytearray(b[:544]);struct.pack_into('<I',hd,12,h);return bytes(hd)+out

def rect(g):
 x,y,w,h=map(int,g[:4]);return x,y,x+w,y+h

def patch_font(fnt,tex):
 from native_assets import font
 return font(fnt,tex)

def validate(fnt,tex,nf,nt):
 l,lo,gs=parse_fnt(fnt);nl,nlo,ng=parse_fnt(nf);assert l[:6]==nl[:6] and lo==nlo and len(gs)==len(ng);a,alpha=decode_tex(tex);b,na=decode_tex(nt);assert alpha==na and a.size==(256,256) and b.size==(256,512) and a.tobytes()==b.crop((0,0,256,256)).tobytes()
 assert tex[:12]==nt[:12] and tex[16:544]==nt[16:544];assert tex[544:]==nt[544:544+65536]
 changed=[]
 for i,(x,y) in enumerate(zip(gs,ng),lo):
  if i in CHARS.encode('cp1254') and y[1]>=256:changed.append(i);assert b.crop(rect(y)).point(alpha).getbbox();continue
  assert x[:6]==y[:6] or all(abs(j-k)<1e-6 for j,k in zip(x[:6],y[:6]));assert abs(x[6]/2-y[6])<1e-6 and abs(x[7]-y[7])<1e-6 and abs(x[8]/2-y[8])<1e-6
  assert rect(x)==rect(y)
 for c in CHARS.encode('cp1254'):
  assert b.crop(rect(ng[c-lo])).point(alpha).getbbox(),c
 return len(changed),len(CHARS)
