"""Independent decoded native texture scope checks, with source hashes."""
import csv,struct,hashlib,lzo
def verify_safety(root,old,new):
 groups={}
 for r in csv.DictReader((root/'ceviri/safety.csv').open(encoding='utf8',newline='')):groups.setdefault(int(r['hash'],16),[]).append(r)
 total=0
 for h,rr in groups.items():
  a0,b0=old[h][2],new[h][2];assert all(hashlib.sha256(a0).hexdigest()==r['source_sha'] for r in rr)
  n=struct.unpack_from('<I',a0)[0];assert struct.unpack_from('<I',b0)[0]==n
  a=lzo.decompress(a0[4:],False,n);b=lzo.decompress(b0[4:],False,n)
  assert a[:64]==b[:64] and a!=b and len(a)==len(b)==n
  H,W,fmt,o=struct.unpack_from('>HHII',a,20);assert fmt==14 and o==64
  boxes=[tuple(map(int,r['roi'].split(','))) for r in rr];counts=[0]*len(boxes);ink=[0]*len(boxes)
  i=64
  for y in range(0,H,8):
   for x in range(0,W,8):
    for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
     xx,yy=x+dx,y+dy
     k=next((j for j,(u,v,U,V) in enumerate(boxes) if u<=xx<U and v<=yy<V),None)
     if a[i:i+8]!=b[i:i+8]:
      assert k is not None;counts[k]+=1
      if b[i:i+8]!=a[64:72]:ink[k]+=1
     i+=8
  assert i==n and all(c>30 for c in counts) and all(c>20 for c in ink)
  total+=sum(counts)
  print('SAFETY HATA 0',f'{h:08x}',W,H,len(rr),'text areas',sum(counts),'blocks; art exact')
 print('SAFETY HATA 0',len(groups),'native LZO TPLs',sum(map(len,groups.values())),'physical text areas',total,'blocks')
 return set(groups)
