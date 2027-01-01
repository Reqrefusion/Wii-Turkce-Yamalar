"""Permanent source-scoped text-only working masks; export validates old payloads."""
from pathlib import Path
import hashlib,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DIR=ROOT/'varliklar/safety_work'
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
 import ui_safety as ui
 from opening_dogrula import S
 EXPORT=not check
 parts,count=ui.build(S.parent)
 assert count==11
 dest=ROOT/'yama/riivolution/R2VP01/files';proofs={}
 for n,off,b in parts:
  assert b==(dest/ui.filename(n)).read_bytes(),n
  proofs[n]={'offset':off,'length':len(b),'sha256':sha(b)}
 if check:
  saved=json.loads((DIR/'plan.json').read_text('utf-8'));assert proofs==saved['payload_sha256'] and len(saved['records'])==11;print('SAFETY WORK HATA 0',len(saved['records']),'masks',len(parts),'ranges',sum(len(b) for _,_,b in parts))
 else:
  (DIR/'plan.json').write_text(json.dumps({'records':RECORDS,'payload_sha256':proofs},ensure_ascii=False,indent=2)+'\n','utf-8')
  print('export',len(RECORDS),'masks',len(parts),'native parts')
if __name__=='__main__':
 import safety_work
 safety_work.run_export('--check' in __import__('sys').argv)
