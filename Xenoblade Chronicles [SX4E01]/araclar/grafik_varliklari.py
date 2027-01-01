"""Editable translated-only tutorial CMPR and menu native ROI assets."""
import hashlib,json,os,struct
from pathlib import Path
from functools import lru_cache
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'varliklar/grafik'
sha=lambda b:hashlib.sha256(b).hexdigest()
def signature(r):return sha(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8'))
def key(r):return r['sha256']+'_'+r['roi'].replace(',','_')
def box(r):return tuple(map(int,r['roi'].split(',')))
@lru_cache(maxsize=None)
def plan(kind):
 return json.loads((BASE/kind/'plan.json').read_text(encoding='utf8'))
def record(kind,b,r):
 from menu_audit import tpl_header
 p=plan(kind)['rows'][key(r)]
 assert p['source_sha256']==sha(b)==r['sha256'] and p['roi']==list(box(r)) and p['geometry']==list(tpl_header(b))
 assert signature(r) in p['csv_row_signatures']
 assert p['path']==key(r)+'.png'
 return p
@lru_cache(maxsize=2048)
def tile_file(kind,name):
 with Image.open(BASE/kind/name) as im:return im.copy()
def tile_tutorial(b,r):
 p=record('tutorial',b,r);im=tile_file('tutorial',p['path']);x,y,X,Y=box(r)
 assert im.mode=='RGBA' and im.size==(X-x,Y-y) and im.getchannel('A').getextrema()==(255,255)
 return im
def tutorial_expected(a,b,r,decoded):
 from tutorial_labels import compress4,dialogue_background
 p=record('tutorial',a,r);image=tile_tutorial(a,r);x,y,X,Y=box(r)
 assert sha(decoded.crop((x,y,X,Y)).tobytes())==p['source_roi_sha256']
 w,h,fmt,data,pal=p['geometry'];assert fmt==14
 bg=dialogue_background(decoded,(x,y,X,Y)) if r['style']=='dialogue' else None
 for yy in range(y,Y,4):
  for xx in range(x,X,4):
   at=data+((yy//8)*((w+7)//8)+xx//8)*32+8*((yy%8//4)*2+xx%8//4)
   pixels=[image.getpixel((xx-x+i,yy-y+j)) for j in range(4) for i in range(4)]
   if bg is not None:
    near=lambda v:max(abs(v[i]-bg[i]) for i in range(3))<=10
    if all(near(v) for v in pixels) and all(near(decoded.getpixel((xx+i,yy+j))) for j in range(4) for i in range(4)):
     assert a[at:at+8]==b[at:at+8];continue
   assert b[at:at+8]==compress4(pixels),(r['sha256'],r['roi'],xx,yy)
def native_addresses(w,h,f,data,roi):
 x0,y0,x1,y1=roi
 tw,th,size={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),9:(8,4,32)}[f]
 for y in range(y0,y1):
  for x in range(x0,x1):
   tile=(y//th)*((w+tw-1)//tw)+x//tw; j=(y%th)*tw+x%tw
   at=data+tile*size
   yield at+j//2 if f==0 else at+2*j if f==3 else at+j, (4 if j%2==0 else 0) if f==0 else 0
def native_roi(b,r):
 from menu_audit import tpl_header
 w,h,f,d,pal=tpl_header(b);roi=box(r);x,y,X,Y=roi;pixels=[]
 for at,shift in native_addresses(w,h,f,d,roi):
  if f==0:pixels.append((b[at]>>shift)&15)
  elif f in (1,9):pixels.append(b[at])
  elif f==2:pixels.append((b[at]&15,b[at]>>4)) # LA: intensity low, alpha high
  else:pixels.append((b[at+1],b[at])) # LA: intensity,alpha
 im=Image.new('LA' if f in (2,3) else 'L',(X-x,Y-y));im.putdata(pixels);return im
def menu_install(b,r):
 p=record('menu',b,r);roi=box(r);x,y,X,Y=roi;w,h,f,d,pal=p['geometry'];im=tile_file('menu',p['path'])
 assert im.mode==('LA' if f in (2,3) else 'L') and im.size==(X-x,Y-y)
 assert sha(native_roi(b,r).tobytes())==p['source_roi_sha256'] and sha(b[:d])==p['header_palette_sha256']
 result=bytearray(b)
 if f==9:
  from menu_audit import palette
  palette_count=len(palette(b,pal))
 for (at,shift),v in zip(native_addresses(w,h,f,d,roi),im.getdata()):
  if f==0:
   assert 0<=v<=15;result[at]=(result[at]&~(15<<shift))|(v<<shift)
  elif f==2:
   assert all(0<=c<=15 for c in v);result[at]=(v[1]<<4)|v[0]
  elif f==3:result[at:at+2]=bytes((v[1],v[0]))
  else:
   if f==9:assert v<palette_count
   result[at]=v
 return bytes(result)
def verify_menu_asset(a,b,r):
 p=record('menu',a,r);im=tile_file('menu',p['path'])
 assert sha(native_roi(a,r).tobytes())==p['source_roi_sha256']
 assert sha(a[:p['geometry'][3]])==p['header_palette_sha256']
 assert native_roi(b,r).mode==im.mode and native_roi(b,r).size==im.size and native_roi(b,r).tobytes()==im.tobytes()
def export_tutorial():
 import tutorial_labels as T
 from menu_audit import decode_tpl,tpl_header
 source=(T.SOURCE/T.TARGET).read_bytes();patched=(ROOT/'yama/riivolution/SX4E01/files'/T.TARGET).read_bytes()
 o=BASE/'tutorial';o.mkdir(parents=True,exist_ok=True)
 rows={};seen=set()
 for s,off,b,rs in T.inventory(ROOT,source):
  target=patched[off:off+len(b)]
  if s not in seen:
   assert T.render(b,rs)==target
   im=decode_tpl(b);seen.add(s)
   for r in rs:
    k=key(r);assert k not in rows;mask=T.draw_region(im,r);path=k+'.png';mask.save(o/path)
    p={'source_sha256':s,'geometry':list(tpl_header(b)),'roi':list(box(r)),'csv_row_signatures':[signature(r)],'path':path,'source_roi_sha256':sha(im.crop(box(r)).tobytes()),'initial_mask_sha256':sha(mask.tobytes()),'physical_references':[]}
    rows[k]=p
  for r in rs:rows[key(r)]['physical_references'].append(off)
  if len(seen)%25==0:print('Tutorial masks',len(seen),len(rows),flush=True)
 assert len(seen)==247 and len(rows)==1040
 (o/'plan.json').write_text(json.dumps({'source_archive_sha256':sha(source),'previous_output_sha256':sha(patched),'rows':rows},indent=2)+'\n',encoding='utf8')
 print('Tutorial export:',len(rows),sum(p.stat().st_size for p in o.glob('*.png')),flush=True)
def export_menu():
 import menu_labels as M
 from menu_audit import tpl_header
 source=(M.SOURCE/M.TARGET).read_bytes();patched=(ROOT/'yama/riivolution/SX4E01/files'/M.TARGET).read_bytes();o=BASE/'menu';o.mkdir(parents=True,exist_ok=True)
 rows={}
 for r,off,b in M.inventory(ROOT,M.SOURCE):
  k=key(r);target=patched[off:off+len(b)];mask=native_roi(target,r);g=tpl_header(b)
  assert M.render_label(b,r)==target
  if k not in rows:
   path=k+'.png';mask.save(o/path)
   rows[k]={'source_sha256':sha(b),'geometry':list(g),'roi':list(box(r)),'csv_row_signatures':[],'path':path,'source_roi_sha256':sha(native_roi(b,r).tobytes()),'initial_mask_sha256':sha(mask.tobytes()),'header_palette_sha256':sha(b[:g[3]]),'physical_references':[]}
  p=rows[k];assert p['initial_mask_sha256']==sha(mask.tobytes());p['csv_row_signatures'].append(signature(r));p['physical_references'].append(off)
 assert len(rows)==95 and sum(len(p['physical_references']) for p in rows.values())==141
 (o/'plan.json').write_text(json.dumps({'source_archive_sha256':sha(source),'previous_output_sha256':sha(patched),'rows':rows},indent=2)+'\n',encoding='utf8')
 print('Menu export:',len(rows),sum(p.stat().st_size for p in o.glob('*.png')),flush=True)
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('kind',choices=['tutorial','menu']);a=ap.parse_args()
 os.environ['SX4E01_RENDER_GENERATED']='1'
 (export_tutorial if a.kind=='tutorial' else export_menu)()
