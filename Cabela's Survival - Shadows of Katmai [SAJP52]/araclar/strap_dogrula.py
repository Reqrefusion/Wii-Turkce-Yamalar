"""Independently verify native strap image extent and changed block scope."""
import csv,struct,hashlib
def verify_strap(root,src,changed):
 rr=list(csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf8',newline='')))
 expected=set();nblocks=0
 for t in ('A','B'):
  ns=[rf'TEXTURES\WII\!STRAP{t}_{v}.GCT' for v in ('ENGLISH','US')];expected.update(ns)
  a=src.read(ns[0]);b=changed[ns[0]]
  assert a==src.read(ns[1]) and b==changed[ns[1]] and a[:64]==b[:64] and len(a)==len(b)==153664
  boxes=[tuple(map(int,r['roi'].split(','))) for r in rr if r['screen']==t];assert len(boxes)==2
  counts=[0,0];vis=[0,0];i=64
  for y in range(0,480,8):
   for x in range(0,640,8):
    for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
     xx,yy=x+dx,y+dy
     roi=next((k for k,(u,v,U,V) in enumerate(boxes) if u<=xx<U and v<=yy<V),None)
     if a[i:i+8]!=b[i:i+8]:
      assert roi is not None
      c0,c1,flags=struct.unpack_from('>HHI',b,i);assert c0==65535 and c1<c0
      counts[roi]+=1;vis[roi]+=flags!=0
     i+=8
  assert all(c>100 for c in counts) and all(v>50 for v in vis)
  from font_varliklari import verify_strap_input
  verify_strap_input(a,b,[r for r in rr if r["screen"]==t])
  nblocks+=sum(counts)
  print('STRAP',t,'HATA 0',sum(counts),'native blocks changed, original art/headers untouched')
 print('STRAP HATA 0: 3 unique/8 physical text regions;',nblocks,'unique/',nblocks*2,'physical blocks')
 for ad in (r'ZAP_BH\{}\!ZAP_BH',r'ZAP_EX_BH\{}\!ZAP_EX_BHA',r'ZAP_EX_BH\{}\!ZAP_EX_BHB',r'ZAP_SH\{}\!ZAP_SH'):
  ns=['TEXTURES\\WII\\'+ad.format(v)+'_ENGLISH.GCT' for v in ('EU','US')];expected.update(ns)
  a=src.read(ns[0]);b=changed[ns[0]]
  assert a==src.read(ns[1]) and b==changed[ns[1]] and a!=b and a[:64]==b[:64] and len(a)==len(b)==153664
 print('ZAPPER HATA 0: 4 layouts/8 members, headers untouched')
 return expected
