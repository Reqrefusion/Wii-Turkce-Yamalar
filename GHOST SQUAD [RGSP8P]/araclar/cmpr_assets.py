"""Actual COMMON/strap CMPR native text blocks and editable decoded ROI masks."""
import csv,struct,hashlib,json
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image
import cmpr_menu as C
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/cmpr_native';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RGSP8P/files'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def texture(b,t):
 n,idx,c,sp=struct.unpack_from('>4I',b);o=idx+4*n+struct.unpack_from('>I',b,idx+4*t)[0];w,h=struct.unpack_from('>HH',b,o+28);assert b[o+27]==14;return o+32,w,h
def save_part(a,b,w,h,regions,fn):
 old=C.decode_texture(a,w,h);new=C.decode_texture(b,w,h);mask=np.zeros((h,w),bool);rr=[]
 for box in regions:
  x,y,X,Y=box;assert not mask[y:Y,x:X].any();mask[y:Y,x:X]=True
  q=new[y:Y,x:X];name=sha(q.tobytes()+struct.pack('>HH',X-x,Y-y))+'.png'
  if not (BASE/name).exists():Image.fromarray(q,'RGBA').save(BASE/name)
  rr.append(dict(roi=box,source_roi_sha=sha(old[y:Y,x:X].tobytes()),pixel_sha=sha(q.tobytes()),png=name))
 blocks=[];payload=bytearray()
 for y in range(0,h,4):
  for x in range(0,w,4):
   if not mask[y:y+4,x:x+4].any():continue
   o=C.off(w,x,y);blocks.append([x,y,sha(a[o:o+8])]);payload+=b[o:o+8]
 assert np.array_equal(old[~mask],new[~mask]);(BASE/fn).write_bytes(payload)
 return dict(source_sha=sha(a),target_sha=sha(b),dimensions=[w,h],regions=rr,blocks=blocks,block_file=fn,block_sha=sha(payload))
def apply_part(raw,r,check=False):
 w,h=r['dimensions'];assert sha(raw)==r['source_sha'];old=C.decode_texture(raw,w,h);target=old.copy();mask=np.zeros((h,w),bool);changed=False
 for q in r['regions']:
  x,y,X,Y=q['roi'];assert sha(old[y:Y,x:X].tobytes())==q['source_roi_sha']
  im=Image.open(BASE/q['png']);assert im.mode=='RGBA' and im.size==(X-x,Y-y);v=np.asarray(im)
  changed|=sha(v.tobytes())!=q['pixel_sha'];target[y:Y,x:X]=v;mask[y:Y,x:X]=True
 blocks=(BASE/r['block_file']).read_bytes();assert sha(blocks)==r['block_sha'];out=bytearray(raw);n=0
 for j,(x,y,ss) in enumerate(r['blocks']):
  off=C.off(w,x,y);src=raw[off:off+8];assert sha(src)==ss and mask[y:y+4,x:x+4].any();q=blocks[8*j:8*(j+1)]
  if changed:
   previous=C.decode_block(q)[0];m=mask[y:y+4,x:x+4];desired=target[y:y+4,x:x+4]
   if not np.array_equal(previous[m],desired[m]):
    q=C.block_encode(src,desired,m)
  out[off:off+8]=q;n+=src!=q
 if check:assert not changed and sha(out)==r['target_sha']
 decoded=C.decode_texture(out,w,h);assert np.array_equal(old[~mask],decoded[~mask])
 return bytes(out),n,int(mask.sum())
def common_rows(root=ROOT):
 rr=list(csv.DictReader((root/'ceviri/cmpr_labels.csv').open(encoding='utf8')));groups={}
 for r in rr:
  t=int(r['texture']);x,y,X,Y=map(int,[r['x'],r['y'],r['X'],r['Y']]);boxes=[[x,y,X,Y]] if r['style']=='plain' else [[x,y,x+75,Y],[x+95,y,X,Y]]
  groups.setdefault(t,[]).extend(boxes)
 return rr,groups
def export():
 import yama_uret as producer,strap
 BASE.mkdir(parents=True,exist_ok=True);p=dict(common={},strap={})
 a=(producer.SOURCE/'files/spr/COMMON.gvx').read_bytes();b=(OUT/'spr/COMMON.gvx').read_bytes();rr,groups=common_rows()
 for t,boxes in groups.items():
  o,w,h=texture(a,t);assert texture(b,t)==(o,w,h);n=w*h//2
  p['common'][str(t)]=save_part(a[o:o+n],b[o:o+n],w,h,boxes,f'common_{t}.cmpr')
 p['common_rows']=[dict(sprite=r['sprite'],translation=r['TR'],source_sha=r['source_sha256']) for r in rr]
 rows=strap.rows(ROOT)
 for t in 'AB':
  for i in (1,2):
   name=strap.name(t,i);a=(producer.SOURCE/'files'/name).read_bytes();b=(OUT/name).read_bytes();w,h=struct.unpack_from('>HH',a,28);start=0 if i==1 else 512;boxes=[]
   for r in rows:
    if r['screen']!=t:continue
    x,y,X,Y=map(int,r['roi'].split(','));x=max(0,x-start);X=min(w,X-start)
    if x<X:boxes.append([x,y,X,Y])
   p['strap'][name]=save_part(a[32:],b[32:],w,h,boxes,f'strap_{t}{i}.cmpr')
 p['strap_translations']=[r['TR'] for r in rows]
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def common(root,source):
 p=read();a=(source/'files/spr/COMMON.gvx').read_bytes();out=bytearray(a);rr,groups=common_rows(root)
 records=[{'sprite':int(r['sprite']),'TR':r['TR'],'source_sha256':r['source_sha256']} for r in rr]
 assert [dict(sprite=r['sprite'],translation=r['TR'],source_sha=r['source_sha256']) for r in rr]==p['common_rows']
 stats=[]
 for t,boxes in groups.items():
  r=p['common'][str(t)];assert [x['roi'] for x in r['regions']]==boxes;o,w,h=texture(a,t);n=w*h//2
  q,changed,pixels=apply_part(a[o:o+n],r);out[o:o+n]=q;stats.append({'texture':t,'changed_blocks':changed,'mask_pixels':pixels})
 dest=root/'yama/riivolution/RGSP8P/files/spr/COMMON.gvx';dest.write_bytes(out)
 return {'file':'COMMON.gvx','source_sha256':sha(a),'patched_sha256':sha(out),'csv_sha256':sha((root/'ceviri/cmpr_labels.csv').read_bytes()),'size':len(a),'records':records,'textures':stats}
def safety(root,source):
 import strap
 p=read();assert p['strap_translations']==[r['TR'] for r in strap.rows(root)];out={}
 for name,r in p['strap'].items():
  a=(source/'files'/name).read_bytes();q,_,_=apply_part(a[32:],r);b=a[:32]+q
  dest=root/'yama/riivolution/RGSP8P/files'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);out[name]=b
 return out
def verify():
 import yama_uret as producer
 a=(producer.SOURCE/'files/spr/COMMON.gvx').read_bytes();b=(OUT/'spr/COMMON.gvx').read_bytes()
 for t,r in read()['common'].items():
  o,w,h=texture(a,int(t));n=w*h//2;q,_,_=apply_part(a[o:o+n],r,True);assert q==b[o:o+n]
 for name,r in read()['strap'].items():
  a=(producer.SOURCE/'files'/name).read_bytes();b=(OUT/name).read_bytes();q,_,_=apply_part(a[32:],r,True);assert a[:32]+q==b
 print('CMPR ASSET HATA 0',len(read()['common']),'COMMON textures',len(read()['strap']),'strap tiles',len(list(BASE.glob('*.png'))),'PNG',sum(len(r['blocks']) for r in list(read()['common'].values())+list(read()['strap'].values())),'native blocks')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 verify()
