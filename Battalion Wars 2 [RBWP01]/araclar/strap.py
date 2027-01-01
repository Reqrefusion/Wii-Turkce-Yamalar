"""English safety screens, native 4x4 DXTG blocks only in text regions."""
from pathlib import Path
import csv,gzip,hashlib,struct
from PIL import Image,ImageDraw,ImageFont
G=Path(__file__).resolve().parents[1];S=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01/home/files'
HASHES={'Data/Startup/strap_608x456_English.btf.gz':'ed184bce6cc4dc03570de30493e0a666a35602efd5b7f403347b8b39fb9d4763','Data/Startup/strap_16_9_832x456_English.btf.gz':'10dac59005841facf20b37a82caa5fa324bb6ea48ebbe95bd423d1c0eb230756'}
def rgb(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def blockoff(w,x,y):
 return 128+32*((y//8)*(w//8)+x//8)+8*((y%8)//4*2+(x%8)//4)
def encode(vals,fg):
 a=65535;b=fg
 A,B=rgb(a),rgb(b);pal=[A,B,tuple((2*i+j)//3 for i,j in zip(A,B)),tuple((i+2*j)//3 for i,j in zip(A,B))]
 sel=0
 for v in vals:
  want=tuple((255*(255-v)+c*v)//255 for c in B)
  k=min(range(4),key=lambda i:sum((p-q)**2 for p,q in zip(pal[i],want)))
  sel=(sel<<2)|k
 return struct.pack('>HHI',a,b,sel)
def build_strap():
 rows=list(csv.DictReader((G/'ceviri/strap.csv').open(encoding='utf8',newline='')));assert len(rows)==8
 out={}
 for path,digest in HASHES.items():
  zipped=(S/path).read_bytes();assert hashlib.sha256(zipped).hexdigest()==digest
  b=gzip.decompress(zipped);assert b[:4]==b'FTBG' and struct.unpack_from('<I',b,8)[0]==2
  p=12;output=bytearray(b[:12])
  for k in range(2):
   n=struct.unpack_from('<I',b,p+4)[0]+8;src=b[p:p+n];p+=n;c=bytearray(src);w,h=struct.unpack_from('>II',src,40)
   assert src[:4]==b'DXTG' and h==456 and w in (608,832) and len(src)==128+w*h//2
   for r in [r for r in rows if r['path']==path and int(r['member'])==k]:
    from native_system_inputs import strap_apply
    strap_apply(src,c,r)
   output+=c
  assert p==len(b) and len(output)==len(b)
  out[path]=gzip.compress(bytes(output),mtime=0)
 return out
