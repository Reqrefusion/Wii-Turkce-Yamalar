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
 from home_menu import build_home
 from strap import build_strap
 from native import ROOT
 EXPORT=not check
 out={**build_home(),**build_strap()}
 dest=ROOT/'yama/riivolution/R2TP41/files'
 hashes={}
 for p,b in out.items():
  assert b==(dest/p).read_bytes(),p;hashes[p]=sha(b)
 if check:
  saved=json.loads((DIR/'plan.json').read_text('utf-8'));assert hashes==saved['payload_sha256'];print('NATIVE HATA 0',len(saved['records']),'masks',len(out),'native outputs',sum(map(len,out.values())))
 else:
  (DIR/'plan.json').write_text(json.dumps({'records':RECORDS,'payload_sha256':hashes},ensure_ascii=False,indent=2)+'\n','utf-8')
  print('export',len(RECORDS),'masks',len(out),'native outputs')
if __name__=='__main__':
 import native_work
 native_work.run_export('--check' in __import__('sys').argv)
