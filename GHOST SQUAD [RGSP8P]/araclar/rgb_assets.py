"""Native RGB5A3 text-only ROI masks, actual stored 16-bit words."""
import csv,struct,hashlib,json
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/rgb_native';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RGSP8P/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(v):return v.astype('<u2').tobytes()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def rois(row,w,h):
 s=row['style']
 if s.startswith('mixed@'):
  from mixed_menu import regions
  return [list(q[:4]) for q in regions(s)]
 if s=='bar_title':return [[0,0,w,20]]
 if s=='rank_badge':return [[0,0,87,h]]
 if s.startswith('credit_role_'):return [[0,0,int(s.rsplit('_',1)[1]),h]]
 return [[0,0,w,h]]
def key(file,row):return file+':'+row['sprite']
def get_crop(b,row):
 n,idx,count,sp=struct.unpack_from('>4I',b);i,t,x,y,X,Y=[int(row[k]) for k in ('sprite','texture','x','y','X','Y')]
 s=struct.unpack_from('>IIffffHHHH',b,sp+32*i);assert (t,x,y,X,Y)==(s[0],*s[-4:])
 o=idx+4*n+struct.unpack_from('>I',b,idx+4*t)[0];w,h=struct.unpack_from('>HH',b,o+28);assert b[o+27]==5
 a=np.frombuffer(b,dtype='>u2',offset=o+32,count=w*h).reshape(h//4,w//4,4,4).transpose(0,2,1,3).reshape(h,w)
 return a[y:Y,x:X].copy()
def apply(file,row,before,record=None,check=False):
 r=record or read()[key(file,row)];h,w=before.shape
 assert r['translation']==row['TR'] and r['style']==row['style'] and r['source_sha']==sha(raw(before)) and r['shape']==[w,h]
 out=before.copy();assert [x['roi'] for x in r['regions']]==rois(row,w,h)
 for q in r['regions']:
  x,y,X,Y=q['roi'];assert sha(raw(before[y:Y,x:X]))==q['source_roi_sha']
  im=Image.open(BASE/q['png']);assert im.size==(X-x,Y-y);v=np.asarray(im,dtype='uint16')
  if check:assert sha(raw(v))==q['native_sha']
  out[y:Y,x:X]=v
 if check:assert sha(raw(out))==r['target_sha']
 return out.astype('>u2')
def inventory():
 from yama_uret import SOURCE
 for table in ('mode_labels.csv','gvx_labels.csv'):
  rr=list(csv.DictReader((ROOT/'ceviri'/table).open(encoding='utf8')));cache={}
  for row in rr:
   file=row.get('file','MODE.gvx')
   if file not in cache:cache[file]=((SOURCE/'files/spr'/file).read_bytes(),(OUT/'spr'/file).read_bytes())
   a,b=cache[file];yield file,row,get_crop(a,row),get_crop(b,row),sha(a),sha(b)
def export():
 BASE.mkdir(parents=True,exist_ok=True);p={}
 for file,row,a,b,source,target in inventory():
  h,w=a.shape;rr=[]
  for x,y,X,Y in rois(row,w,h):
   pix=raw(b[y:Y,x:X]);fn=sha(pix+struct.pack('>HH',X-x,Y-y))+'.png'
   if not (BASE/fn).exists():Image.frombytes('I;16',(X-x,Y-y),pix).save(BASE/fn)
   rr.append(dict(roi=[x,y,X,Y],source_roi_sha=sha(raw(a[y:Y,x:X])),native_sha=sha(pix),png=fn))
  r=dict(translation=row['TR'],style=row['style'],source_sha=sha(raw(a)),target_sha=sha(raw(b)),source_file_sha=source,target_file_sha=target,shape=[w,h],texture=int(row['texture']),sprite_box=[int(row[k]) for k in ('x','y','X','Y')],regions=rr)
  p[key(file,row)]=r;assert np.array_equal(apply(file,row,a,r,True),b)
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def verify():
 n=0
 for file,row,a,b,source,target in inventory():
  r=read()[key(file,row)];assert source==r['source_file_sha'] and target==r['target_file_sha'];assert np.array_equal(apply(file,row,a,r,True),b);n+=1
 assert n==len(read());print('RGB ASSET HATA 0',n,'native labels',sum(len(r['regions']) for r in read().values()),'text ROI',len(list(BASE.glob('*.png'))),'PNG')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 verify()
