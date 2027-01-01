"""Independent check of legal screen text, native DXT1 changed blocks and all untouched bytes."""
import csv,hashlib,io,struct
from PIL import Image,ImageDraw,ImageFont,ImageOps
from rcf_codec import G
SOURCE_HASHES={'LEGAL_screen_English.tga': '74be4ec047054948fbe941bf40a2e303713929fed223314ba8bbec81c708f7b9', 'LEGAL_screen_English_UK.tga': '930141515e57e8ac747f680f89af4a78090698e30ea1c7ac2ea79d141c881165'}
def name(b,p,s):
 n=b[p+12];return bytes(b[p+13:p+13+n]).split(b'\0',1)[0].decode('ascii')
def native_tiles(data):
 cid,head,size=struct.unpack_from('<III',data,0);assert cid==0x19005 and size==len(data)
 at=head;entries=[]
 while at<size:
  tag,h,n=struct.unpack_from('<III',data,at);assert tag==0x19001
  j=at+h;k,v,w=struct.unpack_from('<III',data,j);assert k==0x19002 and v==w and j+w==at+n
  length=struct.unpack_from('<I',data,j+12)[0];assert length==v-16
  entries.append((j+16,length));at+=n
 assert at==size and len(entries)==8;return entries
def verify(original,patched):
 head=struct.unpack_from('<I',original,4)[0];nm=name(original,0,head);sourcehash=SOURCE_HASHES[nm]
 assert hashlib.sha256(original).hexdigest()==sourcehash and len(original)==len(patched)
 rr=[r for r in csv.DictReader((G/'ceviri/legal.csv').open(encoding='utf-8-sig',newline='')) if r['texture']==nm]
 assert len(rr)==2 and all(r['source_sha256']==sourcehash for r in rr)
 bounds=[tuple(map(int,[r['x0'],r['y0'],r['x1'],r['y1']])) for r in rr]
 assert bounds==[(136,140,312,156),(72,160,384,180)]
 a=native_tiles(original);assert a==native_tiles(patched)
 im=Image.new('RGBA',(448,256));x=0;tiles=[]
 for pos,n in a[:3]:
  raw=original[pos:pos+n];assert raw[84:88]==b'DXT1'
  tile=Image.open(io.BytesIO(raw));tile.load();w,h=tile.size;assert h==256 and w in (64,128,256)
  im.paste(ImageOps.flip(tile),(x,0));tiles.append((pos,n,x,w));x+=w
 assert x==448
 # Source first line is outside both boxes (starts at y=120), other tiles intact.
 from native_work import legal_apply
 im=legal_apply(original,im,rr)
 mutable=set();changed=0
 for start,n,x,w in tiles:
  f=io.BytesIO();ImageOps.flip(im.crop((x,0,x+w,256))).save(f,format='DDS',pixel_format='DXT1');ref=f.getvalue();assert len(ref)==n
  for by in range(256//4):
   for bx in range(w//4):
    gx=x+4*bx;gy=256-4*(by+1)
    if not any(L<=gx and gx+4<=R and T<=gy and gy+4<=B for L,T,R,B in bounds):continue
    off=128+8*(by*(w//4)+bx);pos=start+off
    assert patched[pos:pos+8]==ref[off:off+8]
    mutable.update(range(pos,pos+8));changed+=original[pos:pos+8]!=patched[pos:pos+8]
 assert all(i in mutable or a==b for i,(a,b) in enumerate(zip(original,patched))) and changed>0
 return changed
