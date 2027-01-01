"""Editable native CI8 text/glyph crops. Original data is resolved from actual source identity."""
import json,hashlib,struct,csv
from pathlib import Path
from PIL import Image
import numpy as np
from ssf_codec import ROOT,S,entries
BASE=ROOT/'varliklar/native_ci8'
PLAN=BASE/'plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def palette(t,w,h):
 from font_native import pal,rgba
 return [rgba(x) for x in pal(t,w,h)]
def put_png(raw,w,h,P):
 key=sha(raw+bytes(v for c in P for v in c)+struct.pack('>HH',w,h))
 name=key+'.png'
 if not (BASE/name).exists():
  im=Image.frombytes('P',(w,h),raw)
  im.putpalette([v for c in P for v in c[:3]])
  im.info['transparency']=bytes(c[3] for c in P)
  im.save(BASE/name)
 return name
def load_png(name,w,h,P):
 im=Image.open(BASE/name)
 assert im.mode=='P' and im.size==(w,h)
 assert im.getpalette()==[v for c in P for v in c[:3]] and im.info['transparency']==bytes(c[3] for c in P)
 return im.tobytes()
def read():return json.loads(PLAN.read_text(encoding='utf-8'))
def fkey(m,t):return sha(m)+sha(t)
def crop(t,w,box):
 from font_native import glyph
 return bytes(v for row in glyph(t,w,box) for v in row)
def face_record(m,t,nm,nt):
 from font_native import dimensions,metric,metricbox
 w,h=dimensions(t);P=palette(t,w,h);rr=[]
 for c in range(32,256):
  q=0x34+(c-32)*36
  if m[q:q+36]==nm[q:q+36]:continue
  box=metricbox(nm,c,w,h);assert box
  x,y,X,Y=box;raw=crop(nt,w,box);old=crop(t,w,box)
  rr.append(dict(code=c,roi=list(box),old_metric=m[q:q+36].hex(),metric=nm[q:q+36].hex(),old_crop_sha=sha(old),png=put_png(raw,X-x,Y-y,P),native_sha=sha(raw)))
 return dict(metric_sha=sha(m),texture_sha=sha(t),target_metric_sha=sha(nm),target_texture_sha=sha(nt),dimensions=[w,h],glyphs=rr)
def face_apply(m,t,record=None,check=False):
 from font_native import dimensions,metricbox,address
 r=record or read()['faces'][fkey(m,t)]
 assert sha(m)==r['metric_sha'] and sha(t)==r['texture_sha']
 w,h=dimensions(t);assert [w,h]==r['dimensions'];P=palette(t,w,h)
 nm=bytearray(m);nt=bytearray(t);ch={};pixels={}
 for g in r['glyphs']:
  c=g['code'];q=0x34+(c-32)*36;box=tuple(g['roi']);x,y,X,Y=box
  assert m[q:q+36].hex()==g['old_metric'] and sha(crop(t,w,box))==g['old_crop_sha']
  nm[q:q+36]=bytes.fromhex(g['metric']);assert metricbox(nm,c,w,h)==box
  raw=load_png(g['png'],X-x,Y-y,P)
  if check:assert sha(raw)==g['native_sha']
  for k,b in enumerate(raw):
   off=address(w,x+k%(X-x),y+k//(X-x))
   assert off not in pixels or pixels[off]==b
   pixels[off]=b;nt[off]=b
  ch[c]=box
 if check:assert sha(nm)==r['target_metric_sha'] and sha(nt)==r['target_texture_sha']
 return bytes(nm),bytes(nt),ch
def raster_record(t,nt,r):
 from raster_native import dims,rect
 w,h=dims(t);box=rect(r);x,y,X,Y=box;raw=crop(nt,w,box)
 return dict(source_sha=sha(t),target_sha=sha(nt),roi=list(box),translation=r['TR'],old_crop_sha=sha(crop(t,w,box)),native_sha=sha(raw),png=put_png(raw,X-x,Y-y,palette(t,w,h)))
def raster_apply(t,r,record=None,check=False):
 from raster_native import dims,rect
 from font_native import address
 g=record or read()['rasters'][r['sha256']]
 w,h=dims(t);box=rect(r);x,y,X,Y=box
 assert g['roi']==list(box) and g['translation']==r['TR'] and sha(t)==g['source_sha'] and sha(crop(t,w,box))==g['old_crop_sha']
 raw=load_png(g['png'],X-x,Y-y,palette(t,w,h));out=bytearray(t)
 for k,b in enumerate(raw):out[address(w,x+k%(X-x),y+k//(X-x))]=b
 if check:assert sha(raw)==g['native_sha'] and sha(out)==g['target_sha']
 return bytes(out)
def get_member(d,i,j):
 _,o,l,_=entries(d)[i];q=d[o:o+l];_,p,n,_=entries(q)[j];return q[p:p+n],o+p
def pairs():
 import screen_native,font_native,xml.etree.ElementTree as ET
 out=ROOT/'yama/riivolution';files=out/'RKMP5D/files/art'
 d=(S/'gameart.ssf').read_bytes();nd=(files/'gameart.ssf').read_bytes()
 for j in font_native.FONT_IDS:
  m,_=get_member(d,0,j);t,_=get_member(d,0,j+20);nm,_=get_member(nd,0,j);nt,_=get_member(nd,0,j+20)
  yield f'gameart:0:{j}:{j+20}',m,t,nm,nt
 b=screen_native.SOURCE.read_bytes();assert sha(b)==screen_native.SHA
 nodes={int(n.get('offset'),0):out/n.get('external') for n in ET.parse(out/'RKMP5D.xml').findall('.//file[@disc="/art/screen_engine.ssf"]')}
 for r in screen_native.inventory('screen_fonts.csv'):
  i,j,k=map(int,(r['outer'],r['metric'],r['texture']));m,mo=get_member(b,i,j);t,to=get_member(b,i,k)
  assert sha(m)==r['metric_sha256'] and sha(t)==r['texture_sha256']
  yield f'screen:{i}:{j}:{k}',m,t,nodes[mo].read_bytes(),nodes[to].read_bytes()
def rasters():
 from raster_native import rows
 files=ROOT/'yama/riivolution/RKMP5D/files/art';cache={}
 for r in rows():
  name=r['file'];i,j=map(int,(r['outer'],r['inner']))
  if name not in cache:cache[name]=((S/name).read_bytes(),(files/name).read_bytes())
  old,new=cache[name];t,_=get_member(old,i,j);nt,_=get_member(new,i,j)
  assert sha(t)==r['sha256']
  yield r,t,nt
def export():
 BASE.mkdir(parents=True,exist_ok=True);plan={'faces':{},'physical':{},'rasters':{}}
 for n,m,t,nm,nt in pairs():
  key=fkey(m,t);plan['physical'][n]=key
  if key not in plan['faces']:plan['faces'][key]=face_record(m,t,nm,nt)
  assert face_apply(m,t,plan['faces'][key],True)[:2]==(nm,nt)
 for r,t,nt in rasters():
  rec=raster_record(t,nt,r);plan['rasters'][r['sha256']]=rec;assert raster_apply(t,r,rec,True)==nt
 PLAN.write_text(json.dumps(plan,ensure_ascii=False,indent=1),encoding='utf-8')
def verify():
 plan=read();found=set()
 for n,m,t,nm,nt in pairs():
  key=fkey(m,t);assert plan['physical'][n]==key
  assert face_apply(m,t,plan['faces'][key],True)[:2]==(nm,nt)
  found.add(n)
 assert found==set(plan['physical'])
 for r,t,nt in rasters():assert raster_apply(t,r,plan['rasters'][r['sha256']],True)==nt
 print('NATIVE ASSET HATA 0',len(found),'physical faces',len(plan['faces']),'unique faces',sum(len(f['glyphs']) for f in plan['faces'].values()),'unique metric entries',len(plan['rasters']),'raster ROI',len(list(BASE.glob('*.png'))),'PNG')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 verify()
