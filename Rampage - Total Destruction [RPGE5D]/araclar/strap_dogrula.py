"""Independent CMPR safety proof. All unselected macroblocks exact."""
import csv,hashlib,struct
def sha(x):return hashlib.sha256(x).hexdigest()
def check_strap(root,x,y):
 d,a=x[:2];e,b=y[:2]
 assert d==e and len(a)==len(b)==153600 and sha(d)=='fab46957d6a4dfa3c366c66e382148fd29ea9a9d5f150350999b357711d90465'
 assert sha(a)=='8ae95553177ce4916839fc92a8d2fc77f6455775a3e5fc46437408a61b22b695'
 assert struct.unpack_from('>IHHH',d,4)==(14,640,480,1)
 with (root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 rects=[tuple(int(r[k]) for k in ('x0','y0','x1','y1')) for r in rows]
 assert rects==[(48,40,592,104),(312,320,608,424)] and len(rows)==2
 assert all(r['member']=='4' and r['EN']!=r['TR'] and r['TR'] for r in rows)
 count=[0,0]
 for j in range(4800):
  at=j*32
  if a[at:at+32]==b[at:at+32]:continue
  xx=j%80*8;yy=j//80*8
  hits=[i for i,(X,Y,x1,y1) in enumerate(rects) if X<=xx<x1 and Y<=yy<y1]
  assert len(hits)==1,(xx,yy)
  count[hits[0]]+=1
 assert all(count)
 print('CMPR safety: HATA 0;',count,'changed macroblocks in 2 areas, all other texture bytes identical')
 return count
