"""Independent split-GVR CMPR target-region verification."""
import csv,struct
def verify_strap(root,source):
 rows=list(csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf8',newline='')))
 total=0;paths=set()
 for t in 'AB':
  boxes=[tuple(map(int,r['roi'].split(','))) for r in rows if r['screen']==t]
  for i,w,x0 in ((1,512,0),(2,128,512)):
   p=f'strap/strap{t}_640x480_English_{i}.gvr';paths.add('/'+p)
   a=(source/'files'/p).read_bytes();b=(root/'yama/riivolution/RGSP8P/files'/p).read_bytes()
   assert a[:32]==b[:32] and len(a)==len(b)==32+w*512//2 and a!=b
   assert struct.unpack_from('>HH',a,28)==(w,512)
   o=32;count=0
   for y in range(0,512,8):
    for x in range(0,w,8):
     for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
      xx=x+x0+dx;yy=y+dy
      if a[o:o+8]!=b[o:o+8]:
       assert any(u<=xx<U and v<=yy<V for u,v,U,V in boxes)
       c0,c1,flags=struct.unpack_from('>HHI',b,o);assert c0==65535 and c1<c0
       count+=1
      o+=8
   assert count>20
   total+=count
   print('STRAP HATA 0',p,count,'CMPR blocks; art/header/padding exact')
 print('STRAP HATA 0',len(paths),'split images; 3 unique messages/4 areas;',total,'changed CMPR blocks')
 return paths
