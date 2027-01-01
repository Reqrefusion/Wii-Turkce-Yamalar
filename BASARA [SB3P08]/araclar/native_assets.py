"""Actual native text region crops from the existing Capcom patch."""
import json,struct,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from format import GAME,BASE,SOURCE,sources,arc,item
from texture_codec import meta,native_pixels,palette,tile,sha
A=GAME/'varliklar/native_textures';PLAN=A/'plan.json'
OUT=GAME/'yama/riivolution/SB3P08/files/nativeWii'
def rawbytes(v,f):return v.astype('<u2').tobytes() if f in (3,5) else v.astype('uint8').tobytes()
def save(v,f,pal):
 h,w=v.shape[:2];raw=rawbytes(v,f);key=sha(raw+struct.pack('>HHI',w,h,f)+(pal or b''));name=key+'.png'
 if not (A/name).exists():
  if f in (3,5):im=Image.frombytes('I;16',(w,h),raw)
  elif f==6:im=Image.frombytes('RGBA',(w,h),raw)
  else:
   im=Image.frombytes('P',(w,h),raw);pp=palette(pal);p=np.zeros((256,4),dtype='uint8');p[:len(pp)]=pp
   im.putpalette(p[:,:3].reshape(-1).tolist());im.info['transparency']=p[:,3].tobytes()
  im.save(A/name)
 return name
def load(r,f,pal):
 im=Image.open(A/r['png']);x,y,X,Y=r['roi'];assert im.size==(X-x,Y-y)
 if f in (3,5):assert im.mode in ('I;16','I');v=np.asarray(im,dtype=np.uint16)
 elif f==6:assert im.mode=='RGBA';v=np.asarray(im,dtype=np.uint8)
 else:
  assert im.mode=='P';pp=palette(pal);p=np.zeros((256,4),dtype='uint8');p[:len(pp)]=pp
  assert im.getpalette()==p[:,:3].reshape(-1).tolist() and im.info['transparency']==p[:,3].tobytes()
  v=np.asarray(im,dtype=np.uint8);assert int(v.max())<len(pp)
 return v
def get_record(raw,pal,new,rows):
 o,w,h,f,n=meta(raw);assert meta(new)==(o,w,h,f,n)
 old,_=native_pixels(raw,pal);v,_=native_pixels(new,pal);rr=[]
 for r in rows:
  x,y,X,Y=map(int,r['rect'].split(';'));a=old[y:Y,x:X];b=v[y:Y,x:X]
  rr.append(dict(roi=[x,y,X,Y],translation=r['TR'],source_crop_sha=sha(rawbytes(a,f)),native_sha=sha(rawbytes(b,f)),png=save(b,f,pal)))
 return dict(source_sha=sha(raw),palette_sha=sha(pal) if pal else '',target_sha=sha(new),format=f,dimensions=[w,h],rows=rr)
def apply(raw,pal,rows,record=None,check=False):
 r=record or read()['textures'][rows[0]['asset']]
 o,w,h,f,n=meta(raw)
 assert r['source_sha']==sha(raw) and r['palette_sha']==(sha(pal) if pal else '') and r['format']==f and r['dimensions']==[w,h]
 v,_=native_pixels(raw,pal);v=v.copy();mask=np.zeros((h,w),bool)
 assert len(rows)==len(r['rows'])
 for row,g in zip(rows,r['rows']):
  x,y,X,Y=g['roi'];assert list(map(int,row['rect'].split(';')))==g['roi'] and row['TR']==g['translation'] and not mask[y:Y,x:X].any()
  assert sha(rawbytes(v[y:Y,x:X],f))==g['source_crop_sha']
  q=load(g,f,pal)
  if check:assert sha(rawbytes(q,f))==g['native_sha']
  v[y:Y,x:X]=q;mask[y:Y,x:X]=True
 if f in (3,5):data=tile(v.astype('>u2'),w,h,4,4).tobytes()
 elif f==6:
  z=v.reshape(h//4,4,w//4,4,4).transpose(0,2,1,3,4).reshape(-1,16,4)
  data=np.concatenate((z[:,:,[3,0]].reshape(-1,32),z[:,:,[1,2]].reshape(-1,32)),axis=1).tobytes()
 elif f==8:
  z=tile(v,w,h,8,8);data=((z[::2]<<4)|z[1::2]).tobytes()
 else:data=tile(v,w,h,8,4).tobytes()
 assert len(data)==n
 out=raw[:o]+data+raw[o+n:]
 if check:assert sha(out)==r['target_sha']
 return out
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def inventory():
 import gfx_menu,strap_menu
 groups=gfx_menu.load()
 for path,p in sources():
  if not (OUT/path).exists():continue
  b=p.read_bytes()
  if b[:4]!=b'\0CRA':continue
  ee=arc(b);selected=[e for e in ee if e[1]==0x241f5deb and e[0] in groups]
  if not selected:continue
  new=(OUT/path).read_bytes();ne={e[5]:e for e in arc(new)}
  palettes={e[0]:e for e in ee if e[1]==0x619cf7e7}
  for e in selected:
   name=e[0];pal=item(b,palettes[name]) if name in palettes else None
   yield path,e[5],name,item(b,e),pal,item(new,ne[e[5]]),groups[name]
 b=(strap_menu.SOURCE/strap_menu.PATH).read_bytes();new=(OUT/strap_menu.PATH).read_bytes();ne={e[5]:e for e in arc(new)}
 for e in arc(b):
  rows=[r for r in strap_menu.rows() if r['asset']==e[0]]
  if rows:yield strap_menu.PATH,e[5],e[0],item(b,e),None,item(new,ne[e[5]]),rows
def export():
 A.mkdir(parents=True,exist_ok=True);p={'textures':{},'copies':[]}
 for path,index,name,raw,pal,new,rr in inventory():
  if name not in p['textures']:
   r=get_record(raw,pal,new,rr);p['textures'][name]=r;assert apply(raw,pal,rr,r,True)==new
  else:
   r=p['textures'][name];assert sha(raw)==r['source_sha'] and sha(new)==r['target_sha'] and (sha(pal) if pal else '')==r['palette_sha']
  p['copies'].append([path,index,name])
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def verify():
 p=read();copies=[];seen=set()
 for path,index,name,raw,pal,new,rr in inventory():
  r=p['textures'][name]
  if name not in seen:assert apply(raw,pal,rr,r,True)==new;seen.add(name)
  else:assert sha(raw)==r['source_sha'] and sha(new)==r['target_sha'] and (sha(pal) if pal else '')==r['palette_sha']
  copies.append([path,index,name])
 assert copies==p['copies'] and seen==p['textures'].keys()
 print('NATIVE TEX HATA 0',len(seen),'textures',len(copies),'physical',sum(len(r['rows']) for r in p['textures'].values()),'ROI',len(list(A.glob('*.png'))),'PNG')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 verify()
