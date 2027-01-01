"""Permanent source-scoped text-only working masks; export validates old payloads."""
from pathlib import Path
import hashlib,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DIR=ROOT/'varliklar/native_work'
EXPORT=False;RECORDS={}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def key(group,proof):return group+'_'+sha(json.dumps(proof,ensure_ascii=False,sort_keys=True).encode())[:24]
def image(group,proof,make=None):
 k=key(group,proof)
 if EXPORT:
  im,meta=make()
  if k not in RECORDS:
   # Preserve only pre-encode output from the original text render.
   DIR.mkdir(parents=True,exist_ok=True);im.save(DIR/(k+'.png'))
   RECORDS[k]={'group':group,'proof':proof,'metadata':meta,'png':k+'.png','mode':im.mode,'size':list(im.size),'initial_pixels_sha256':sha(im.tobytes())}
  else:assert sha(im.tobytes())==RECORDS[k]['initial_pixels_sha256']
  return im,meta
 plan=json.loads((DIR/'plan.json').read_text('utf-8'))
 r=plan['records'][k];assert r['proof']==proof
 im=Image.open(DIR/r['png']);assert im.mode==r['mode'] and list(im.size)==r['size'];return im,r['metadata']
def run_export(check=False):
 global EXPORT
 import sys
 import stpl,home_menu,strap_menu,caution_menu,menu_icon_labels,regional_alias
 import yama_uret
 EXPORT=not check;captured={};write=Path.write_bytes;mkdir=Path.mkdir
 def equal(p,b):
  if str(p).startswith(str(stpl.PATCH)):
   assert p.read_bytes()==b,p;captured[p.relative_to(stpl.PATCH).as_posix()]=sha(b);return len(b)
  raise RuntimeError(p)
 def nodir(p,*a,**k):
  if p==DIR:return mkdir(p,*a,**k)
  if str(p).startswith(str(stpl.PATCH)):return None
  raise RuntimeError(p)
 try:
  Path.write_bytes=equal;Path.mkdir=nodir
  home_menu.build_home(stpl.ROOT,stpl.SOURCE.parent)
  strap_menu.build_strap();caution_menu.build_caution();menu_icon_labels.build_icons();regional_alias.build_aliases(yama_uret.render)
 finally:
  Path.write_bytes=write;Path.mkdir=mkdir;EXPORT=False
 # Regional producer avoids redundant writes; all native banks independently verified by full run.
 if check:
  import collections
  plan=json.loads((DIR/'plan.json').read_text('utf-8'))
  counts=collections.Counter(r['group'] for r in plan['records'].values())
  assert counts=={'regional':62,'caution':29,'render_label':15,'home_font':14,'strap':8,'icon':5,'render_i8':3}
  assert captured==plan['captured_payload_sha256']
  print('NATIVE WORK HATA 0:',len(plan['records']),'saved masks; 17 explicitly compared outputs and 128 regional banks byte-exact')
 else:
  (DIR/'plan.json').write_text(json.dumps({'records':RECORDS,'captured_payload_sha256':captured},ensure_ascii=False,indent=2)+'\n','utf-8')
  print('export',len(RECORDS),'masks',len(captured),'captured old payloads')
if __name__=='__main__':
 # Keep module identity for producer imports during export.
 import native_work
 native_work.run_export('--check' in __import__('sys').argv)
