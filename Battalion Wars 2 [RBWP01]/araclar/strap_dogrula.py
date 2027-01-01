"""Independent container/ROI/source-pixel validation for safety text."""
from pathlib import Path
import struct,csv,gzip,hashlib
G=Path(__file__).resolve().parents[1];S=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01/home/files'
def chunks(b):
 assert b[:4]==b'FTBG' and struct.unpack_from('<II',b,4)==(len(b)-8,2)
 p=12;out=[]
 for _ in range(2):
  size=struct.unpack_from('<I',b,p+4)[0]+8;c=b[p:p+size];p+=size
  w,h=struct.unpack_from('>II',c,40);assert c[:4]==b'DXTG' and c[120:124]==b' PIM' and len(c)==128+w*h//2
  out.append((w,h,c))
 assert p==len(b);return out
def verify(xml,fst):
 rows=list(csv.DictReader((G/'ceviri/strap.csv').open(encoding='utf8',newline='')));assert len(rows)==8
 paths={r['path'] for r in rows};assert len(paths)==2
 target={'/'+p for p in paths};nodes=[n for n in xml.findall('.//file') if n.get('disc') in target]
 assert len(nodes)==2 and {n.get('disc') for n in nodes}==target and all(n.get('external')=='RBWP01/files'+n.get('disc') for n in nodes)
 hashes={"Data/Startup/strap_608x456_English.btf.gz":"ed184bce6cc4dc03570de30493e0a666a35602efd5b7f403347b8b39fb9d4763","Data/Startup/strap_16_9_832x456_English.btf.gz":"10dac59005841facf20b37a82caa5fa324bb6ea48ebbe95bd423d1c0eb230756"}
 raw=changes=0
 for path in paths:
  orig=(S/path).read_bytes();data=(G/'yama/riivolution/RBWP01/files'/path).read_bytes();assert len(orig)==fst['/'+path] and hashlib.sha256(orig).hexdigest()==hashes[path];raw+=len(data)
  a,b=chunks(gzip.decompress(orig)),chunks(gzip.decompress(data))
  for k,((w,h,c),(W,H,d)) in enumerate(zip(a,b)):
   assert (w,h)==(W,H) and c[:128]==d[:128]
   specs=[r for r in rows if r['path']==path and int(r['member'])==k];assert len(specs)==2
   rectangles=[tuple(int(r[j]) for j in ('x','y','x2','y2')) for r in specs]
   hits=[0]*2;pos=128
   for y0 in range(0,h,8):
    for x0 in range(0,w,8):
     for dx,dy in ((0,0),(4,0),(0,4),(4,4)):
      x,y=x0+dx,y0+dy
      if c[pos:pos+8]!=d[pos:pos+8]:
       valid=[i for i,(a0,b0,a1,b1) in enumerate(rectangles) if a0<=x and x+4<=a1 and b0<=y and y+4<=b1]
       assert len(valid)==1;hits[valid[0]]+=1;changes+=1
       a,z,idx=struct.unpack_from('>HHI',d,pos);assert a==65535 and z in (0x053a,0x5aeb)
      pos+=8
   assert all(hits) and pos==len(c)
 print('STRAP HATA 0: 4 native texture copies, 8 text regions,',changes,'changed DXT blocks; all bytes outside text rects exact;',raw,'B')
 return target,raw
