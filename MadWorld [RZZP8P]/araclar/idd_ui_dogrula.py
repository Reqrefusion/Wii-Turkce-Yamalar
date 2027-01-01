"""Independent IDD verifier. All nonlabel file bytes, palettes and texture metadata remain exact."""
import csv,hashlib,struct,json
from PIL import Image
from collections import defaultdict
def verify_idd(root,source,out):
 by=defaultdict(list)
 for r in csv.DictReader((root/'ceviri/idd_ui.csv').open(encoding='utf-8-sig',newline='')):by[r['file']].append(r)
 folder=root/'varliklar/ui_native';plan=json.loads((folder/'ui_plan.json').read_text(encoding='utf8'));assert len(plan['idd'])==24
 paths=[];total=0
 for f,rows in by.items():
  rel='files/subscr/'+f;src=(source/rel).read_bytes();dst=(out/rel).read_bytes()
  assert len(src)==len(dst) and all(hashlib.sha256(src).hexdigest()==r['sha'] for r in rows)
  allowed=set();path_count=0
  for r in rows:
   t=0x1000;magic,n,tab=struct.unpack_from('>III',src,t);i=int(r['texture']);assert magic==0x20af30 and 0<=i<n and tab==12
   h,p=struct.unpack_from('>II',src,t+tab+8*i)
   ht,w,fmt,off=struct.unpack_from('>HHII',src,t+h)
   np,_,pf,pp=struct.unpack_from('>HHII',src,t+p)
   assert (w,ht,fmt,np,pf)==(512,512,9,256,2)
   palette=struct.unpack_from('>256H',src,t+pp)
   alpha=lambda k:255 if palette[k]&32768 else ((palette[k]>>12)&7)*255//7
   x,y,X,Y=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
   addr=lambda xx,yy:t+off+((yy>>2)*64+(xx>>3))*32+(yy&3)*8+(xx&7)
   visible=[(xx,yy) for yy in range(y,Y) for xx in range(x,X) if alpha(src[addr(xx,yy)])]
   assert visible and r['EN']!=r['TR']
   a,b=min(q[0] for q in visible),min(q[1] for q in visible)
   c,d=max(q[0] for q in visible)+1,max(q[1] for q in visible)+1
   area={addr(xx,yy) for yy in range(b,d) for xx in range(a,c)}
   assert not area&allowed
   changes={k for k in area if src[k]!=dst[k]};assert changes and any(alpha(dst[k])==255 for k in changes)
   # Each newly visible texel is chosen exclusively from the native white palette entries.
   for k in changes:
    if alpha(dst[k]):assert palette[dst[k]]==0xffff or palette[dst[k]]&0xfff==0xfff
   g=plan['idd']['|'.join(r[k] for k in ('file','texture','x0','y0','x1','y1'))];assert g['source_sha256']==r['sha'] and g['roi']==[a,b,c,d] and g['atlas_offset']==t+off and bytes.fromhex(g['palette_raw_hex'])==src[t+pp:t+pp+512] and g['labels']=={k:r[k] for k in ('EN','TR','style')}
   assert hashlib.sha256(bytes(src[addr(xx,yy)] for yy in range(b,d) for xx in range(a,c))).hexdigest()==g['source_roi_sha256']
   with Image.open(folder/g['mask']) as im:
    assert im.format=='PNG' and im.mode=='P' and im.size==(c-a,d-b) and im.tobytes()==bytes(dst[addr(xx,yy)] for yy in range(b,d) for xx in range(a,c))
    assert bytes(im.info['transparency'])==bytes(alpha(k) for k in range(256))
   allowed.update(area);path_count+=len(changes)
  actual={k for k,(a,b) in enumerate(zip(src,dst)) if a!=b}
  assert actual<=allowed and len(actual)==path_count
  total+=path_count;paths.append(rel)
 print('IDD native UI',sum(map(len,by.values())),'labels',total,'changed CI8 indices',len(paths),'same-length targets')
 return paths
