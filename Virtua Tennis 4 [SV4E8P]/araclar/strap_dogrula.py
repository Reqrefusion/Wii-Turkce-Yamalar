'''Independent AFP/AFR table, TPL header and CMPR block verification.'''
import struct,hashlib,csv
import strap_native as S
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(path,old,new,root=S.ROOT):
 assert sha(old)==S.SOURCE_SHA[path] and len(old)==len(new)
 # Native container table determines texture spans independently of builder.
 if path.endswith('.afr'):
  count=struct.unpack_from('>I',old)[0];assert count==3
  table=[struct.unpack_from('>III',old,4+i*12) for i in range(count)]
  spans=[(o,n) for typ,o,n in table[1:]];assert all(n==131136 for o,n in spans)
 else:
  count=struct.unpack_from('>I',old)[0];assert count==3
  table=[struct.unpack_from('>III',old,4+i*12) for i in range(count)]
  typ,o,n=table[1];assert n==262432
  inner=old[o:o+n];assert struct.unpack_from('>I',inner)[0]==3
  records=[struct.unpack_from('>III',inner,4+i*12) for i in range(3)]
  spans=[(o+p,z) for typ,p,z in records[1:]];assert all(n==131136 for o,n in spans)
 assert len(spans)==2
 rr=list(csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')));assert len(rr)==4
 expected=bytearray(old);total=0
 for i,(p,n) in enumerate(spans):
  assert struct.unpack_from('>III',old,p)==(0x0020af30,1,12)
  h,w,fmt,z=struct.unpack_from('>HHII',old,p+20);assert (h,w,fmt,z)==(512,512,14,64)
  start=p+z;end=p+n;assert old[p:start]==new[p:start]
  a=old[start:end];b=new[start:end];assert len(a)==len(b)==131072 and sha(a)==S.TEXTURE_SHA[i]
  rows=[r for r in rr if int(r['texture'])==i];assert len(rows)==2 and all(r['EN']!=r['TR'] and r['TR'] for r in rows)
  # Separate tile-to-subblock geometry and containment checks for every block.
  count=0;source=S.decode(a);revised=S.decode(b)
  for k in range(0,len(a),8):
   if a[k:k+8]==b[k:k+8]:continue
   tile=(k//8)//4;sub=(k//8)%4;x=tile%64*8+(sub%2)*4;y=tile//64*8+(sub//2)*4
   assert any(int(r['x0'])<=x<x+4<=int(r['x1']) and int(r['y0'])<=y<y+4<=int(r['y1']) for r in rows)
   assert not any(R>g+5 and R>bl+5 for R,g,bl in source.crop((x,y,x+4,y+4)).getdata()), 'controller artwork block changed'
   assert source.crop((x,y,x+4,y+4)).tobytes()!=revised.crop((x,y,x+4,y+4)).tobytes()
   count+=1
  assert count>0 and b==S.patch_texture(a,rows)
  expected[start:end]=b;total+=count
 assert bytes(expected)==new
 print('STRAP HATA 0',path,'2 textures /',total,'changed 4x4 CMPR blocks; outside exact')
 return total
