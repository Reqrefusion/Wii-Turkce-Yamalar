"""English boot safety screen assets: BPE + DBT dual-palette C4/C8 texture tiles."""
import struct,hashlib,csv,functools
import native_editable as E
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from gfx_native import descriptor,setindex
from bpe_native import blocks,compress
def pak(b):
 n=struct.unpack_from('>I',b)[0];o=list(struct.unpack_from('>'+'I'*n,b,4))+[len(b)];assert 4+4*n<=o[0] and all(a<=z for a,z in zip(o,o[1:]))
 return [(i,a,b[a:z]) for i,(a,z) in enumerate(zip(o,o[1:]))]
def input_rows(root):
 for r in csv.DictReader((root/'ceviri/grafik_boot.csv').open(encoding='utf-8-sig',newline='')):
  yield tuple(int(r[k]) if k in ('screen','x0','y0','x1','y1','pt','step') else r[k] for k in ('screen','x0','y0','x1','y1','EN','TR','style','pt','step','sha256'))
def build_boot(root,source):
 with source.open('rb') as f:
  h=f.read(8+5*8);assert h[:4]==b'AFS\0';a,z=struct.unpack_from('<II',h,8+4*8);f.seek(a);old=f.read(z)
 raw=b''.join(r for _,r,_,_ in blocks(old));rows=list(input_rows(root));parts={j:d for j,a,d in pak(raw)}
 assert all(hashlib.sha256(parts[r[0]]).hexdigest()==r[-1] for r in rows)
 out=compress(old,make(raw,[r[:-1] for r in rows]));assert len(out)<=z
 return a,out.ljust(z,b'\0')
def render_mask(r):
 j,x,y,X,Y,en,tr,sty,pt,step=r;W=X-x;H=Y-y
 font=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if sty=='black' else 'arial.ttf'),pt*4)
 out=Image.new('L',(W,H));dr=ImageDraw.Draw(out)
 for k,line in enumerate(tr.split('\n')):
  if not line:continue
  bb=font.getbbox(line);im=Image.new('L',(bb[2]-bb[0],bb[3]-bb[1]));ImageDraw.Draw(im).text((-bb[0],-bb[1]),line,font=font,fill=255)
  im=im.resize((min(W,round(im.width/4)),min(H-k*step,round(im.height/4))),Image.Resampling.LANCZOS);out.paste(im,(0,k*step+2))
 return out
def mask(r):
 return E.get('boot',E.boot_meta(r),lambda:render_mask(r))
def make(raw,rows):
 out=bytearray(raw)
 for j,a,d in pak(raw):
  q=bytearray(d)
  for rr in [r for r in rows if r[0]==j]:
   _,x0,y0,x1,y1,en,tr,sty,pt,step=rr;im=mask(rr);pix=im.load()
   for k in range(8):
    po,sz,w,h,fmt,pal=descriptor(q,k);xx=k%4*128;yy=k//4*256;N=len(pal)//2
    @functools.lru_cache(None)
    def choose(a):
     if sty=='white':lum=round(a*230/255);alpha=lum
     elif sty=='grey':lum=255-round(a*170/255);alpha=255
     else:lum=255-round(a*255/255);alpha=255
     return min(range(N),key=lambda i:(pal[i][0]-lum)**2+(pal[i][1]-alpha)**2)
    for y in range(max(y0,yy),min(y1,yy+h)):
     for x in range(max(x0,xx),min(x1,xx+w)):setindex(q,po,w,fmt,x-xx,y-yy,choose(pix[x-x0,y-y0]))
  out[a:a+len(d)]=q
 return bytes(out)

def build_duplicate_boot(source,patched_boot):
 """AFS1 English control-help screens are byte-identical to the localized AFS0 warnings."""
 def unpack(raw):return b''.join(r for _,r,_,_ in blocks(raw))
 with source.with_name('wzs3eu0.afs').open('rb') as f:
  f.seek(8+4*8);o,z=struct.unpack('<II',f.read(8));f.seek(o);original=f.read(z)
 old=pak(unpack(original));new=pak(unpack(patched_boot))
 with source.open('rb') as f:
  f.seek(8+475*8);o,z=struct.unpack('<II',f.read(8));f.seek(o);raw=f.read(z)
 c,a,child=pak(raw)[0];assert c==0
 bank=unpack(child);slots=pak(bank);q=bytearray(bank)
 for i in range(3):
  j,u,b=slots[i+1];assert j==i+1 and b==old[i][2] and len(new[i][2])==len(b)
  q[u:u+len(b)]=new[i][2]
 encoded=compress(child,bytes(q));assert len(encoded)<=len(child)
 out=bytearray(raw);out[a:a+len(child)]=encoded.ljust(len(child),b'\0')
 return o,bytes(out)
