"""Independent scalar CMPR decoder: all outside pixels and non-target blocks exact."""
import csv,hashlib,struct

def sha(x):return hashlib.sha256(x).hexdigest()
def read(b,o,k=4):return int.from_bytes(b[o:o+k],'big')
def decode(q):
 a,b=read(q,0,2),read(q,2,2)
 def rgb(v):return ((v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31)
 R=rgb(a);S=rgb(b);p=[R+(255,),S+(255,)]
 if a>b:p.extend((tuple((2*r+s)//3 for r,s in zip(R,S))+(255,),tuple((r+2*s)//3 for r,s in zip(R,S))+(255,)))
 else:p.extend((tuple((r+s)//2 for r,s in zip(R,S))+(255,),(0,0,0,0)))
 v=read(q,4);return [p[(v>>(30-2*i))&3] for i in range(16)]
def pixel_offset(w,x,y):return ((y//8)*(w//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8

def verify_cmpr(root,source,manifest):
 m=manifest['cmpr'];p=root/'ceviri/cmpr_labels.csv';assert sha(p.read_bytes())==m['csv_sha256'];rows=list(csv.DictReader(p.open(encoding='utf8')));name=m['file'];assert name=='COMMON.gvx';before=(source/'files/spr'/name).read_bytes();after=(root/'yama/riivolution/RGSP8P/files/spr'/name).read_bytes();assert len(before)==len(after)==m['size'] and sha(before)==m['source_sha256'] and sha(after)==m['patched_sha256']
 n,idx,c,sp=(read(before,o) for o in (0,4,8,12));base=idx+n*4;targets={};seen=set()
 for r,mr in zip(rows,m['records'],strict=True):
  i,t,x,y,X,Y=[int(r[k]) for k in ('sprite','texture','x','y','X','Y')];assert i not in seen and i==mr['sprite'] and r['TR']==mr['TR'];seen.add(i);off=sp+32*i;assert read(before,off)==t and tuple(read(before,off+k,2) for k in (24,26,28,30))==(x,y,X,Y)
  for j in range(c):
   if j==i:continue
   p2=sp+32*j
   if read(before,p2)==t:
    u,v,U,V=(read(before,p2+k,2) for k in (24,26,28,30));assert max(x,u)>=min(X,U) or max(y,v)>=min(Y,V)
  o=base+read(before,idx+4*t);assert before[o:o+4]==b'GCIX' and before[o+16:o+20]==b'GVRT' and before[o+27]==14;w,h=read(before,o+28,2),read(before,o+30,2);assert 0<=x<X<=w and 0<=y<Y<=h
  if t not in targets:targets[t]=(o,w,h,set())
  mask=targets[t][3];orig=bytearray();changed=0
  for yy in range(y,Y):
   for xx in range(x,X):
    k=o+32+pixel_offset(w,xx,yy);a=decode(before[k:k+8])[(yy%4)*4+xx%4];b=decode(after[k:k+8])[(yy%4)*4+xx%4];orig.extend(a)
    if r['style']=='plus' and 75<=xx-x<95:assert a==b # source icon exactly, including shape and palette
    else:assert (xx,yy) not in mask;mask.add((xx,yy));changed+=a!=b
  assert sha(orig)==r['source_sha256']==mr['source_sha256'] and changed>0
 assert len(seen)==5
 allowed=set();changed_total=0
 for t,(o,w,h,mask) in targets.items():
  stats=next(z for z in m['textures'] if z['texture']==t);assert stats['mask_pixels']==len(mask);total=0
  for y in range(0,h,4):
   for x in range(0,w,4):
    k=o+32+pixel_offset(w,x,y);a=before[k:k+8];b=after[k:k+8]
    group={(x+dx,y+dy) for dy in range(4) for dx in range(4)}
    if not (group&mask):assert a==b;continue
    allowed.update(range(k,k+8));old=decode(a);new=decode(b)
    for dy in range(4):
     for dx in range(4):
      if (x+dx,y+dy) not in mask:assert old[dy*4+dx]==new[dy*4+dx]
    total+=a!=b
  assert total==stats['changed_blocks'];changed_total+=total
 assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,after)))
 print('CMPR HATA 0:',len(seen),'labels,',changed_total,'changed native 4x4 blocks; every non-target block and outside pixel including plus icon exact.')
