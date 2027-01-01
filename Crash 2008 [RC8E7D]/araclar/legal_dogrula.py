"""Independent check of legal screen text, native DXT1 changed blocks and all untouched bytes."""
import csv,hashlib,io,struct
from PIL import Image,ImageDraw,ImageFont,ImageOps
from rcf_codec import G
TEXTURE='LEGAL_screen_English.tga'
SOURCE_SHA='bbc68938fc42bd2f22130ccc35c6e60b19f08bb93e1ff2c552b211cadf82f77b'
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
 assert at==size and len(entries)==6;return entries
def verify(original,patched):
 assert hashlib.sha256(original).hexdigest()==SOURCE_SHA and len(original)==len(patched)
 rr=list(csv.DictReader((G/'ceviri/legal.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rr)==2 and all(r['texture']==TEXTURE and r['source_sha256']==SOURCE_SHA for r in rr)
 bounds=[tuple(map(int,[r['x0'],r['y0'],r['x1'],r['y1']])) for r in rr]
 assert bounds==[(92,52,296,76),(16,76,384,96)]
 a=native_tiles(original);assert a==native_tiles(patched)
 im=Image.new('RGBA',(384,128));x=0;tiles=[]
 for pos,n in a[:2]:
  raw=original[pos:pos+n];assert raw[84:88]==b'DXT1'
  tile=Image.open(io.BytesIO(raw));tile.load();w,h=tile.size;assert h==128 and w in (128,256)
  im.paste(ImageOps.flip(tile),(x,0));tiles.append((pos,n,x,w));x+=w
 assert x==384
 # Source first line is outside both boxes (starts at y=33), other tiles intact.
 for box,row in zip(bounds,rr):
  l,t,r,b=box;q=Image.new('RGBA',(r-l,b-t),(0,0,0,255));d=ImageDraw.Draw(q)
  face=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',20 if t==52 else 19)
  x0,y0,x1,y1=face.getbbox(row['TR']);W=x1-x0;H=y1-y0
  assert W<=q.width-4 and H<=q.height-2
  d.text(((q.width-W)//2-x0,(q.height-H)//2-y0),row['TR'],font=face,fill='white');assert q.getbbox()
  im.paste(q,(l,t))
 mutable=set();changed=0
 for start,n,x,w in tiles:
  f=io.BytesIO();ImageOps.flip(im.crop((x,0,x+w,128))).save(f,format='DDS',pixel_format='DXT1');ref=f.getvalue();assert len(ref)==n
  for by in range(128//4):
   for bx in range(w//4):
    gx=x+4*bx;gy=128-4*(by+1)
    if not any(L<=gx and gx+4<=R and T<=gy and gy+4<=B for L,T,R,B in bounds):continue
    off=128+8*(by*(w//4)+bx);pos=start+off
    assert patched[pos:pos+8]==ref[off:off+8]
    mutable.update(range(pos,pos+8));changed+=original[pos:pos+8]!=patched[pos:pos+8]
 assert all(i in mutable or a==b for i,(a,b) in enumerate(zip(original,patched))) and changed>0
 return changed
